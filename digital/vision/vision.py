"""Read only the graticule area of a photographed oscilloscope display."""

from __future__ import annotations

import argparse
from contextlib import closing, nullcontext
from dataclasses import asdict
import json
from pathlib import Path
import re
import time

import cv2
import numpy as np

from optical_trace import Grid, Shape, contour_distance, measure_geometry, measure_ramp, trace_mask, vision_frame
from tracking import OpticalTrack, Status


def input_frames(args: argparse.Namespace):
    if args.image is not None:
        # imdecode preserves Unicode paths on Windows.
        frame = cv2.imdecode(np.frombuffer(args.image.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError(f"cannot decode {args.image}")
        yield frame
        return
    capture = cv2.VideoCapture(args.camera if args.camera is not None else str(args.video))
    try:
        if not capture.isOpened():
            raise OSError("cannot open camera or video")
        if args.camera is not None:
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            if args.camera_width:
                capture.set(cv2.CAP_PROP_FRAME_WIDTH, args.camera_width)
            if args.camera_height:
                capture.set(cv2.CAP_PROP_FRAME_HEIGHT, args.camera_height)
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            yield frame
    finally:
        capture.release()


def pick_corners(frame: np.ndarray) -> list[tuple[float, float]]:
    height, width = frame.shape[:2]
    scale = min(1.0, 1200 / width, 850 / height)
    preview = cv2.resize(frame, (int(width * scale), int(height * scale)))
    picked = []
    title = "Click TL TR BR BL; R reset; Enter save; Esc exit"

    def pick(event, x, y, _flags, _param):
        if event == cv2.EVENT_LBUTTONDOWN and len(picked) < 4:
            picked.append((x, y))

    cv2.namedWindow(title)
    cv2.setMouseCallback(title, pick)
    try:
        while True:
            image = preview.copy()
            for i, point in enumerate(picked):
                cv2.circle(image, point, 4, (0, 255, 255), -1)
                cv2.putText(image, str(i + 1), (point[0] + 8, point[1]),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
            cv2.imshow(title, image)
            key = cv2.waitKey(30) & 0xFF
            if key == ord("r"):
                picked.clear()
            elif key in (10, 13) and len(picked) == 4:
                return [(x / scale, y / scale) for x, y in picked]
            elif key == 27:
                raise ValueError("calibration cancelled")
    finally:
        cv2.destroyWindow(title)


def calibrate(args: argparse.Namespace) -> None:
    with closing(input_frames(args)) as frames:
        frame = next(frames, None)
    if frame is None:
        raise OSError("input has no frame")
    corners = (tuple(tuple(map(float, point.split(","))) for point in args.corners.split(";"))
               if args.corners else tuple(pick_corners(frame)))
    grid = Grid(corners, args.columns, args.rows, args.pixels_per_div)
    grid.rectify(frame)
    args.output.write_text(json.dumps(asdict(grid), indent=2) + "\n", encoding="utf-8")


def connect_serial(args: argparse.Namespace):
    if args.serial is None:
        return nullcontext(None)
    if args.camera is None:
        raise ValueError("only a live camera source can feed the board; analyze recordings offline")
    try:
        import serial
    except ImportError as exc:
        raise ValueError("install pyserial to use --serial") from exc
    return serial.Serial(args.serial, 115200, timeout=0, write_timeout=0.15)


def observe(args: argparse.Namespace) -> None:
    grid = Grid.load(args.grid)
    requested = Shape[args.shape.upper()]
    track = OpticalTrack() if args.command == "track" else None
    if track is not None and (args.serial is None or args.camera is None):
        raise ValueError("track requires a live --camera and --serial")
    anchor = None
    received = b""
    last_report = -1.0
    seen_frame = False

    with connect_serial(args) as uart, closing(input_frames(args)) as frames:
        for i, frame in enumerate(frames):
            seen_frame = True
            now = time.monotonic()
            if uart is not None and uart.in_waiting:
                received += uart.read(min(1024, uart.in_waiting))
                lines = received.split(b"\n")
                received = lines.pop()[-1024:]
                for line in lines:
                    if track is not None:
                        new_status = Status.parse(line, now)
                        if new_status is not None:
                            track.receive_status(new_status)
                    match = re.search(rb"\bshape=([012])\b", line)
                    if match:
                        shape = Shape(int(match[1]))
                        if shape != requested:
                            anchor = None
                        requested = shape

            image = grid.rectify(frame)
            mask = trace_mask(image, args.hue_min, args.hue_max, args.saturation_min, args.value_min)
            frame_id = int(now * 1000) & 0xFFFFFFFF
            stage = track.stage(now) if track is not None else args.command
            result = {"stage": stage}
            sample = None
            geometry = None
            drift = 0.0
            reference = 0.0
            if stage != "observe":
                anchor = None
            if stage == "probe":
                sample = measure_ramp(mask, grid, args.start_div, args.end_div,
                                      args.duration_us, args.scale_ppm)
                if track is not None:
                    track.confirm_ramp(now, sample)
                elif sample and sample.usable:
                    reference = float(np.clip(sample.frequency_hz, 1000, 100000))
                result["ramp"] = asdict(sample) if sample else None
            elif stage == "observe":
                geometry = measure_geometry(mask, grid, requested)
                if anchor is None and geometry.valid and geometry.fit_div <= 0.2:
                    anchor = mask.copy()
                drift = contour_distance(anchor, mask, grid.pixels_per_div) if anchor is not None else 0.0
                result["geometry"] = asdict(geometry)
                result["drift_div"] = drift if np.isfinite(drift) else None
                if track is not None and not track.keep_geometry(now, geometry, drift):
                    geometry = None

            if track is not None:
                reference = track.reference_hz
            wire = vision_frame(frame_id, geometry.shape if geometry else requested,
                                reference_hz=reference, geometry=geometry, drift_div=drift)

            if args.camera is None or now - last_report >= args.interval:
                last_report = now
                if uart is not None:
                    uart.write(wire)
                result["frame"] = frame_id
                result["packet"] = wire.decode("ascii").strip()
                print(json.dumps(result, allow_nan=False), flush=True)
            if args.show:
                cv2.imshow("Selected optical trace", 255 * mask)
                if (cv2.waitKey(1) & 0xFF) == 27:
                    break
            if args.frames and i + 1 >= args.frames:
                break
    if not seen_frame:
        raise OSError("no camera frame decoded")


def add_source_options(parser: argparse.ArgumentParser) -> None:
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--camera", type=int, help="UVC device index, for example 0")
    source.add_argument("--video", type=Path)
    source.add_argument("--image", type=Path)
    parser.add_argument("--camera-width", type=int)
    parser.add_argument("--camera-height", type=int)


def add_measurement_options(parser: argparse.ArgumentParser) -> None:
    add_source_options(parser)
    parser.add_argument("--grid", type=Path, required=True)
    parser.add_argument("--shape", choices=("line", "circle", "infinity"), default="circle")
    parser.add_argument("--hue-min", type=int, default=15)
    parser.add_argument("--hue-max", type=int, default=95)
    parser.add_argument("--saturation-min", type=int, default=75)
    parser.add_argument("--value-min", type=int, default=90)
    parser.add_argument("--interval", type=float, default=0.045, help="minimum seconds between reports")
    parser.add_argument("--frames", type=int, default=0, help="0 to read until stopped or input ends")
    parser.add_argument("--serial", help="115200 baud CH340 COM port, live-camera use only")
    parser.add_argument("--show", action="store_true", help="preview selected trace; Esc exits")


def add_ramp_options(probe: argparse.ArgumentParser) -> None:
    probe.add_argument("--start-div", type=float, required=True)
    probe.add_argument("--end-div", type=float, required=True)
    probe.add_argument("--duration-us", type=float, required=True)
    probe.add_argument("--scale-ppm", type=float, required=True,
                       help="uncertainty of measured ramp slope plus camera calibration")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("calibrate", help="calibrate against four graticule corners")
    add_source_options(setup)
    setup.add_argument("--corners", help='optional "TLx,TLy;TRx,TRy;BRx,BRy;BLx,BLy"')
    setup.add_argument("--columns", type=int, default=10)
    setup.add_argument("--rows", type=int, default=8)
    setup.add_argument("--pixels-per-div", type=int, default=80)
    setup.add_argument("--output", type=Path, required=True)

    add_measurement_options(commands.add_parser("observe", help="measure target shape and drift"))
    probe = commands.add_parser("probe", help="estimate frequency from a single visible, calibrated Y ramp")
    add_measurement_options(probe)
    add_ramp_options(probe)
    track = commands.add_parser("track", help="seed automatic tracking with a live optical ramp")
    add_measurement_options(track)
    add_ramp_options(track)

    args = parser.parse_args()
    try:
        if args.command == "calibrate":
            calibrate(args)
        else:
            if not (0 <= args.hue_min <= 179 and 0 <= args.hue_max <= 179
                    and 0 <= args.saturation_min <= 255 and 0 <= args.value_min <= 255
                    and 0.02 <= args.interval <= 10 and args.frames >= 0):
                raise ValueError("invalid HSV thresholds, report interval, or frame count")
            observe(args)
    except (OSError, ValueError, cv2.error) as exc:
        parser.exit(2, f"{exc}\n")
    finally:
        if args.command != "calibrate" and args.show:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
