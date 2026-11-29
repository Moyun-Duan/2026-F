"""Track the origin and freshness of an optically seeded reference."""

from __future__ import annotations

from dataclasses import dataclass

from optical_trace import Geometry, RampEstimate, Shape


@dataclass(frozen=True)
class Status:
    received_at: float
    tick: int
    run: int
    shape: Shape
    state: str
    disconnected: bool
    output_millihz: int

    @classmethod
    def parse(cls, line: bytes, now: float) -> Status | None:
        fields = dict(word.split(b"=", 1) for word in line.split() if b"=" in word)
        try:
            tick = int(fields[b"t"])
            run = int(fields[b"run"])
            output_millihz = int(fields[b"fy_mHz"])
            if not (0 <= tick <= 0xFFFFFFFF and 0 <= run <= 0xFFFFFFFF and
                    0 <= output_millihz <= 200000000):
                return None
            return cls(now, tick, run, Shape(int(fields[b"shape"])),
                       fields[b"state"].decode("ascii"), fields[b"disc"] == b"1",
                       output_millihz)
        except (ValueError, UnicodeError, KeyError):
            return None


class OpticalTrack:
    """Acquire two ramp confirmations, then associate fresh geometry with that seed."""

    TELEMETRY_AGE_S = 0.70
    RAMP_CONFIRM_S = 0.20
    OUTPUT_ACK_S = 0.65
    GEOMETRY_SETTLE_S = 0.45
    REFERENCE_AGE_S = 8.0
    AUTO_STATES = ("AUTO_ACQUIRE", "AUTO_VERIFY", "AUTO_HOLD")

    def __init__(self) -> None:
        self.status: Status | None = None
        self.session: tuple[int, Shape] | None = None
        self.clear_reference()

    def clear_reference(self) -> None:
        self.pending_ramp: tuple[RampEstimate, float] | None = None
        self.reference_hz = 0.0
        self.acquired_at = 0.0
        self.output_seen_at: float | None = None

    def receive_status(self, status: Status) -> None:
        if self.status is not None:
            elapsed = (status.tick - self.status.tick) & 0xFFFFFFFF
            if elapsed == 0:
                return
            if elapsed >= 0x80000000:
                self.session = None
                self.clear_reference()
        if (not status.disconnected or status.state not in self.AUTO_STATES or
                self.session != (status.run, status.shape)):
            self.session = None
            self.clear_reference()
        self.status = status

    def stage(self, now: float) -> str:
        status = self.status
        if (status is None or now - status.received_at > self.TELEMETRY_AGE_S or
                not status.disconnected or status.state not in self.AUTO_STATES):
            self.session = None
            self.clear_reference()
            return "idle"

        session = (status.run, status.shape)
        if self.session != session:
            self.session = session
            self.clear_reference()
        if self.reference_hz and now - self.acquired_at > self.REFERENCE_AGE_S:
            self.clear_reference()

        if status.output_millihz == 0:
            if self.output_seen_at is not None or (self.reference_hz and now - self.acquired_at > self.OUTPUT_ACK_S):
                self.clear_reference()
            return "wait_output" if self.reference_hz else "probe"

        if self.reference_hz:
            n = 2 if status.shape == Shape.INFINITY else 1
            if abs(status.output_millihz - n * self.reference_hz * 1000) <= 25000:
                if self.output_seen_at is None:
                    self.output_seen_at = now
                return "observe"
        self.clear_reference()
        return "wait_probe"

    def confirm_ramp(self, now: float, ramp: RampEstimate | None) -> None:
        if ramp is None or not ramp.usable:
            self.pending_ramp = None
            return
        previous = self.pending_ramp
        if (previous is not None and now - previous[1] <= self.RAMP_CONFIRM_S and
                previous[0].nominal_hz == ramp.nominal_hz and
                abs(previous[0].frequency_hz - ramp.frequency_hz) <= 25):
            average = (previous[0].frequency_hz + ramp.frequency_hz) / 2
            self.reference_hz = min(100000.0, max(1000.0, average))
            self.acquired_at = now
            self.pending_ramp = None
        else:
            self.pending_ramp = (ramp, now)

    def keep_geometry(self, now: float, geometry: Geometry, drift_div: float) -> bool:
        if (self.session is not None and geometry.valid and geometry.shape == self.session[1] and
                geometry.fit_div <= 0.30 and drift_div < 1.0):
            return True
        if self.output_seen_at is None or now - self.output_seen_at > self.GEOMETRY_SETTLE_S:
            self.clear_reference()
        return False
