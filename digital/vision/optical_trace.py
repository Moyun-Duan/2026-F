"""Measurements from graticule-calibrated X-Y photographs."""

from __future__ import annotations

from dataclasses import dataclass
from binascii import crc_hqx
from enum import IntEnum
import json
from pathlib import Path

import cv2
import numpy as np


class Shape(IntEnum):
    LINE = 0
    CIRCLE = 1
    INFINITY = 2


@dataclass(frozen=True)
class Grid:
    # Source corners TL, TR, BR, BL, at known graticule intersections.
    corners: tuple[tuple[float, float], ...]
    columns: int
    rows: int
    pixels_per_div: int = 80

    def __post_init__(self) -> None:
        points = np.asarray(self.corners, dtype=np.float32)
        if (points.shape != (4, 2) or not np.isfinite(points).all() or
                not cv2.isContourConvex(points) or cv2.contourArea(points, oriented=True) < 100):
            raise ValueError("grid corners must be ordered TL, TR, BR, BL")
        if (not 1 <= self.columns <= 20 or not 1 <= self.rows <= 20 or
                not 16 <= self.pixels_per_div <= 120):
            raise ValueError("invalid graticule dimensions")

    @property
    def size(self) -> tuple[int, int]:
        return (self.columns * self.pixels_per_div + 1,
                self.rows * self.pixels_per_div + 1)

    @property
    def source_height_px(self) -> float:
        points = np.asarray(self.corners)
        return float(min(np.linalg.norm(points[0] - points[3]),
                         np.linalg.norm(points[1] - points[2])))

    def rectify(self, frame: np.ndarray) -> np.ndarray:
        points = np.asarray(self.corners, dtype=np.float32)
        height, width = frame.shape[:2]
        if (np.any(points < 0) or np.any(points[:, 0] >= width) or
                np.any(points[:, 1] >= height)):
            raise ValueError("grid corners are outside the frame; use the calibration resolution")
        w, h = self.size
        target = np.float32([(0, 0), (w - 1, 0), (w - 1, h - 1), (0, h - 1)])
        transform = cv2.getPerspectiveTransform(points, target)
        return cv2.warpPerspective(frame, transform, (w, h))

    @classmethod
    def load(cls, path: Path) -> Grid:
        return cls(**json.loads(path.read_text(encoding="utf-8")))


def trace_mask(image: np.ndarray, hue_min: int, hue_max: int,
               saturation_min: int, value_min: int) -> np.ndarray:
    hue, saturation, value = cv2.split(cv2.cvtColor(image, cv2.COLOR_BGR2HSV))
    if hue_min <= hue_max:
        hue_ok = (hue >= hue_min) & (hue <= hue_max)
    else:
        hue_ok = (hue >= hue_min) | (hue <= hue_max)
    raw = (hue_ok & (saturation >= saturation_min) & (value >= value_min)).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(raw, connectivity=8)
    keep = np.zeros(count, dtype=np.uint8)
    if count > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        # Keep disjoint portions of a dotted trace, and discard tiny isolated pixels.
        keep[1:] = areas >= max(4, int(areas.max()) // 200)
    return keep[labels]


@dataclass(frozen=True)
class Geometry:
    shape: Shape
    height_div: float
    width_div: float
    fit_div: float
    phase_error_deg: float
    confidence_permille: int
    valid: bool


def _distance(mask: np.ndarray) -> np.ndarray:
    return cv2.distanceTransform(1 - mask, cv2.DIST_L2, cv2.DIST_MASK_5)


def contour_distance(left: np.ndarray, right: np.ndarray, pixels_per_div: int) -> float:
    """Bidirectional 90th percentile distance, preserving the absolute position."""
    if not np.any(left) or not np.any(right):
        return float("inf")
    a = float(np.percentile(_distance(right)[left != 0], 90))
    b = float(np.percentile(_distance(left)[right != 0], 90))
    return max(a, b) / pixels_per_div


def _phase_error(shape: Shape, u: np.ndarray, v: np.ndarray) -> float:
    if shape == Shape.INFINITY:
        # At fixed x, the centres of the two branches fall on sin(phi)*(1-2*x^2).
        centers = []
        for at in np.linspace(-0.9, 0.9, 36):
            selected = v[np.abs(u - at) < 0.026]
            if len(selected) >= 8:
                low, high = np.percentile(selected, [8, 92])
                centers.append((1 - 2 * at**2, (low + high) / 2))
        if len(centers) < 18:
            return 180.0
        predictor, signal = np.asarray(centers).T
        scale = float(np.dot(predictor, signal) / np.dot(predictor, predictor))
        return abs(float(np.degrees(np.arcsin(np.clip(scale, -1.0, 1.0)))))

    # For 1:1, x^2 + y^2 - 2*x*y*cos(phi) = 1 - cos(phi)^2.
    xy = u * v
    xy -= np.mean(xy)
    radius = u * u + v * v
    denominator = 2 * np.dot(xy, xy)
    if denominator < 1e-6:
        return 180.0
    cosine = float(np.dot(xy, radius - np.mean(radius)) / denominator)
    phase = float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))
    # Near a thin in-phase line, the algebraic fit is sensitive to stroke width.
    # Orthogonal error yields a more stable small-angle estimate in this region.
    if shape == Shape.LINE and phase < 12:
        width = float(np.percentile(np.abs(v - u), 90))
        return float(np.degrees(2 * np.arcsin(np.clip(width / 2, 0, 1))))
    return abs(phase - (90 if shape == Shape.CIRCLE else 0))


def measure_geometry(mask: np.ndarray, grid: Grid, requested: Shape) -> Geometry:
    ys, xs = np.nonzero(mask)
    unit = grid.pixels_per_div
    if len(xs) < unit * 2:
        return Geometry(requested, 0, 0, 0, 0, 0, False)
    x0, x1 = np.percentile(xs, [0.25, 99.75])
    y0, y1 = np.percentile(ys, [0.25, 99.75])
    width, height = (x1 - x0) / unit, (y1 - y0) / unit
    if min(width, height) < 1:
        return Geometry(requested, float(height), float(width), 0, 0, 0, False)

    t = np.linspace(0, 2 * np.pi, max(512, unit * 16), endpoint=False)
    targets = (np.sin(t), np.cos(t), np.sin(2 * t))
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    xt = cx + np.sin(t) * (x1 - x0) / 2
    observed_distance = _distance(mask)
    distances = []
    for yt in targets:
        ideal = np.zeros_like(mask)
        vertices = np.rint(np.column_stack([xt, cy - yt * (y1 - y0) / 2])).astype(np.int32)
        cv2.polylines(ideal, [vertices], True, 1, 1)
        d1 = float(np.percentile(_distance(ideal)[mask != 0], 90))
        d2 = float(np.percentile(observed_distance[ideal != 0], 90))
        distances.append(max(d1, d2) / unit)

    kind = Shape(int(np.argmin(distances)))
    fit = distances[kind]
    separation = sorted(distances)[1] - fit
    enough_coverage = separation > 0.15 and fit <= 0.6
    confidence = 950 if enough_coverage else 450
    u, v = (xs - cx) / ((x1 - x0) / 2), (cy - ys) / ((y1 - y0) / 2)
    phase = _phase_error(kind, u, v) if enough_coverage else 180.0
    return Geometry(kind, float(height), float(width), float(fit), phase,
                    confidence, enough_coverage)


@dataclass(frozen=True)
class RampEstimate:
    frequency_hz: float
    nominal_hz: int
    uncertainty_hz: float
    residual_div: float
    cycles: float
    row_coverage: float
    usable: bool


def _sinusoid(t: np.ndarray, xs: np.ndarray, frequency: float) -> tuple[float, np.ndarray]:
    phase = 2 * np.pi * frequency * t
    basis = np.column_stack((np.sin(phase), np.cos(phase), np.ones_like(t)))
    coefficients, *_ = np.linalg.lstsq(basis, xs, rcond=None)
    residual = xs - basis @ coefficients
    return float(np.sqrt(np.mean(residual**2))), coefficients


def measure_ramp(mask: np.ndarray, grid: Grid, y_start_div: float, y_end_div: float,
                 duration_us: float, ramp_scale_ppm: float) -> RampEstimate | None:
    """Fit x(y(t)) on one visible monotonic Y ramp. Return None on unresolved traces."""
    if (not np.isfinite([y_start_div, y_end_div, duration_us, ramp_scale_ppm]).all() or
            not 0 < duration_us <= 100000 or ramp_scale_ppm < 0 or
            min(y_start_div, y_end_div) < -grid.rows / 2 or
            max(y_start_div, y_end_div) > grid.rows / 2 or abs(y_end_div - y_start_div) < 2):
        raise ValueError("invalid calibrated ramp: provide two distinct Y levels and a known duration")

    duration = duration_us * 1e-6
    lo, hi = sorted((y_start_div, y_end_div))
    y_div = grid.rows / 2 - np.arange(mask.shape[0]) / grid.pixels_per_div
    relevant = (y_div >= lo + 0.05 * (hi - lo)) & (y_div <= hi - 0.05 * (hi - lo))
    trace_rows = np.flatnonzero(relevant & np.any(mask, axis=1))
    covered = len(trace_rows) / int(np.sum(relevant))
    if len(trace_rows) < 64 or covered < 0.88:
        return None

    unit = grid.pixels_per_div
    t = (y_div[trace_rows] - y_start_div) / (y_end_div - y_start_div) * duration
    order = np.argsort(t)
    xs = np.asarray([(np.median(np.flatnonzero(mask[i])) / unit) - grid.columns / 2
                     for i in trace_rows])[order]
    t = t[order]
    span = t[-1] - t[0]
    native_rows = grid.source_height_px * (hi - lo) / grid.rows * (span / duration)
    cycles_max = min(64, len(t) / 10, native_rows / 10)
    f_min, f_max = max(950, 3.0 / span), min(100050, cycles_max / span)
    # Require the first possible alias of any in-range input to fall outside
    # the fitted band. Rectification cannot create independent camera rows.
    if (f_min >= f_max or native_rows / span <= 100000 + f_max or
            np.max(np.diff(t)) * f_min > 0.4):
        return None

    uniform_t = np.linspace(t[0], t[-1], len(t))
    uniform_x = np.interp(uniform_t, t, xs)
    window = np.hanning(len(t))
    spectrum = np.abs(np.fft.rfft(window * (uniform_x - np.mean(uniform_x)), n=32768))
    freqs = np.fft.rfftfreq(32768, uniform_t[1] - uniform_t[0])
    choices = np.flatnonzero((freqs >= f_min) & (freqs <= f_max))
    if not len(choices):
        return None
    peak = choices[int(np.argmax(spectrum[choices]))]
    alternatives = choices[np.abs(freqs[choices] - freqs[peak]) > 2.5 / span]
    if alternatives.size and spectrum[alternatives].max() >= 0.70 * spectrum[peak]:
        return None

    left, right = max(f_min, freqs[peak] - 0.7 / span), min(f_max, freqs[peak] + 0.7 / span)
    for _ in range(20):
        a = (2 * left + right) / 3
        b = (left + 2 * right) / 3
        if _sinusoid(t, xs, a)[0] < _sinusoid(t, xs, b)[0]:
            right = b
        else:
            left = a
    frequency = (left + right) / 2
    residual, coef = _sinusoid(t, xs, frequency)
    amplitude = float(np.hypot(coef[0], coef[1]))
    if amplitude < 1 or residual > min(0.18, 0.07 * amplitude):
        return None
    if float(np.max(np.diff(t))) * frequency > 0.35:
        return None

    # Conservative two-sided indicator, with a low effective independent row count
    # and an explicit allowance for measured ramp slope calibration error.
    independent = max(8.0, 2 * frequency * span)
    uncertainty = (8 * residual / (amplitude * span * np.sqrt(independent)) +
                   frequency * ramp_scale_ppm / 1e6)
    nominal = 100 * round(frequency / 100)
    usable = 1000 <= nominal <= 100000 and abs(frequency - nominal) + uncertainty < 50
    return RampEstimate(frequency, nominal, float(uncertainty), residual,
                        frequency * span, float(covered), bool(usable))


def vision_frame(seq: int, shape: Shape, reference_hz: float = 0,
                 geometry: Geometry | None = None, drift_div: float = 0) -> bytes:
    """CRC-16/CCITT-FALSE, with no signed phase flag from a static trace."""
    frequency_valid = 1000 <= reference_hz <= 100000
    geometry_valid = geometry is not None and geometry.valid and abs(geometry.width_div - 8) <= 0.2
    flags = int(frequency_valid) | (2 if geometry_valid else 0)
    phase = min(180000, round(geometry.phase_error_deg * 1000)) if geometry else 0
    height = min(65535, round(geometry.height_div * 1000)) if geometry else 0
    fit = min(65535, round(geometry.fit_div * 1000)) if geometry else 0
    drift = min(65535, round(drift_div * 1000)) if np.isfinite(drift_div) else 65535
    confidence = geometry.confidence_permille if geometry else (900 if frequency_valid else 0)
    body = (f"V,{seq & 0xFFFFFFFF},{round(reference_hz*1000) if frequency_valid else 0},"
            f"{phase},{height},{fit},{drift},{confidence},{int(shape)},{flags}").encode("ascii")
    return b"@" + body + f"*{crc_hqx(body, 0xFFFF):04X}\n".encode("ascii")
