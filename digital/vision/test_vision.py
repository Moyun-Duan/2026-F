import unittest
from binascii import crc_hqx

import cv2
import numpy as np

from optical_trace import (Geometry, Grid, RampEstimate, Shape, contour_distance,
                           measure_geometry, measure_ramp, trace_mask, vision_frame)
from tracking import OpticalTrack, Status


GRID = Grid(((0, 0), (880, 0), (880, 880), (0, 880)), 11, 11, 80)


def raster(xs, ys, *, grid=GRID, closed=False, thickness=2):
    w, h = grid.size
    points = np.rint(np.column_stack([w / 2 + xs * grid.pixels_per_div,
                                      h / 2 - ys * grid.pixels_per_div])).astype(np.int32)
    image = np.zeros((h, w, 3), dtype=np.uint8)
    cv2.polylines(image, [points], closed, (0, 255, 0), thickness)
    return image


def extract(image):
    return trace_mask(image, 15, 95, 75, 90)


class OpticalTests(unittest.TestCase):
    def test_shapes_amplitude_and_colored_trace(self):
        t = np.linspace(0, 2 * np.pi, 5000)
        for kind, y in [(Shape.LINE, np.sin(t)), (Shape.CIRCLE, np.cos(t)),
                        (Shape.INFINITY, np.sin(2 * t))]:
            with self.subTest(kind=kind):
                image = raster(4 * np.sin(t), 4 * y, closed=True)
                # White graticule/reflection and stray bright pixel.
                image[5:18, :, :] = 235
                image[35, 2] = (0, 255, 0)
                measurement = measure_geometry(extract(GRID.rectify(image)), GRID, kind)
                self.assertTrue(measurement.valid)
                self.assertEqual(measurement.shape, kind)
                self.assertLess(abs(measurement.height_div - 8), 0.05)
                self.assertLess(measurement.fit_div, 0.07)
                self.assertLess(measurement.phase_error_deg, 2)

    def test_perspective_corrects_foreshortening(self):
        t = np.linspace(0, 2 * np.pi, 4000)
        physical = raster(4 * np.sin(t), 4 * np.cos(t), closed=True)
        corners = ((111, 86), (621, 34), (665, 590), (25, 613))
        mount = cv2.getPerspectiveTransform(np.float32(GRID.corners), np.float32(corners))
        photo = cv2.warpPerspective(physical, mount, (720, 680))
        tilted = Grid(corners, GRID.columns, GRID.rows, GRID.pixels_per_div)
        measurement = measure_geometry(extract(tilted.rectify(photo)), tilted, Shape.CIRCLE)
        self.assertTrue(measurement.valid)
        self.assertAlmostEqual(measurement.height_div, 8, delta=0.08)

    def test_wrong_and_incomplete_frames(self):
        t = np.linspace(0, 2 * np.pi, 5000)
        observed = measure_geometry(extract(raster(4 * np.sin(t), 3.5 * np.sin(t))), GRID, Shape.CIRCLE)
        self.assertEqual(observed.shape, Shape.LINE)
        self.assertLess(abs(observed.height_div - 7), 0.05)
        half = np.linspace(0, np.pi / 2, 1500)
        cropped = measure_geometry(extract(raster(4 * np.sin(half), 4 * np.cos(half))), GRID, Shape.CIRCLE)
        self.assertFalse(cropped.valid)

    def test_offset_and_shape_drift(self):
        t = np.linspace(0, 2 * np.pi, 5000)
        static = extract(raster(4 * np.sin(t), 4 * np.cos(t)))
        shifted = extract(raster(4 * np.sin(t), 1.25 + 4 * np.cos(t)))
        self.assertGreater(contour_distance(static, shifted, GRID.pixels_per_div), 1)
        self.assertEqual(contour_distance(static, static, GRID.pixels_per_div), 0)

    def test_ramp_input(self):
        for f, duration in [(1000, 4000), (1100, 4000), (10000, 4000), (14500, 4000),
                            (15000, 320), (37600, 320), (99900, 320), (100000, 320)]:
            with self.subTest(f=f):
                time_axis = np.linspace(0, duration * 1e-6, 16000)
                y = np.linspace(-4.5, 4.5, time_axis.size)
                x = 4 * np.sin(2 * np.pi * f * time_axis + 0.19)
                for observed_y in (y, -y):
                    image = raster(x, observed_y, thickness=1)
                    ramp = measure_ramp(extract(image), GRID, observed_y[0], observed_y[-1], duration, 50)
                    self.assertIsNotNone(ramp)
                    self.assertTrue(ramp.usable, ramp)
                    self.assertEqual(ramp.nominal_hz, f)
                    self.assertAlmostEqual(ramp.frequency_hz, f, delta=22)

    def test_ramp_unusable_when_filled_or_vertical_sampling_too_low(self):
        image = np.zeros((GRID.size[1], GRID.size[0]), dtype=np.uint8)
        image[:, 100:740] = 1
        self.assertIsNone(measure_ramp(image, GRID, -4.5, 4.5, 320, 50))
        small = Grid(((0, 0), (130, 0), (130, 100), (0, 100)), 11, 11)
        t = np.linspace(0, 320e-6, 16000)
        trace = extract(raster(4 * np.sin(2 * np.pi * 100000 * t), np.linspace(-4.5, 4.5, t.size)))
        self.assertIsNone(measure_ramp(trace, small, -4.5, 4.5, 320, 50))

    def test_packets_mark_static_geometry_and_frequency_separately(self):
        t = np.linspace(0, 2 * np.pi, 5000)
        geometry = measure_geometry(extract(raster(4 * np.sin(t), 4 * np.cos(t))), GRID, Shape.CIRCLE)
        body, crc = vision_frame(7, Shape.CIRCLE, geometry=geometry).strip()[1:].split(b"*")
        self.assertEqual(crc, f"{crc_hqx(body, 0xFFFF):04X}".encode())
        fields = body.split(b",")
        self.assertEqual(fields[0:3], [b"V", b"7", b"0"])
        self.assertEqual(fields[8:], [b"1", b"2"])
        frequency_only = vision_frame(8, Shape.CIRCLE, reference_hz=37600)
        self.assertIn(b",37600000,", frequency_only)
        self.assertIn(b",1,1*", frequency_only)

    def test_wrong_x_width_preserves_diagnostics_but_cannot_qualify(self):
        geometry = Geometry(Shape.CIRCLE, 8, 6, 0.01, 0, 950, True)
        packet = vision_frame(9, Shape.CIRCLE, reference_hz=37600, geometry=geometry)
        fields = packet.split(b"*")[0].split(b",")
        self.assertEqual(fields[4], b"8000")
        self.assertEqual(fields[-1], b"1")


class TrackingTests(unittest.TestCase):
    ramp = RampEstimate(37599.8, 37600, 6, 0.02, 11, 1, True)
    ellipse = Geometry(Shape.CIRCLE, 8, 8, 0.1, 1.5, 950, True)

    def status(self, track, now, tick, run=30, *, n=0, state="AUTO_ACQUIRE", disconnected=True):
        line = f"t={tick} state={state} shape=1 disc={int(disconnected)} run={run} fy_mHz={n}".encode()
        report = Status.parse(line, now)
        self.assertIsNotNone(report)
        track.receive_status(report)
        return track.stage(now)

    def seed(self, track, now=10.0, tick=1000, run=30):
        self.assertEqual(self.status(track, now, tick, run), "probe")
        track.confirm_ramp(now + 0.01, self.ramp)
        self.assertEqual(track.reference_hz, 0)
        track.confirm_ramp(now + 0.05, self.ramp)
        self.assertAlmostEqual(track.reference_hz, 37599.8)
        self.assertEqual(track.stage(now + 0.06), "wait_output")

    def test_requires_current_ramp_and_validates_output_acknowledgement(self):
        track = OpticalTrack()
        self.assertEqual(track.stage(0), "idle")
        self.seed(track)
        self.assertEqual(self.status(track, 10.25, 1250, n=37599800), "observe")
        self.assertTrue(track.keep_geometry(10.3, self.ellipse, 0.1))
        self.assertAlmostEqual(track.reference_hz, 37599.8)
        self.assertEqual(self.status(track, 10.5, 1500, n=35000000), "wait_probe")
        self.assertEqual(track.reference_hz, 0)

    def test_invalidates_on_bad_trace_mode_end_or_staleness(self):
        track = OpticalTrack()
        self.seed(track)
        self.status(track, 10.25, 1250, n=37599800)
        self.assertTrue(track.keep_geometry(10.4, self.ellipse, 0.1))
        self.assertFalse(track.keep_geometry(10.71, self.ellipse, 1.2))
        self.assertEqual(track.reference_hz, 0)
        self.assertEqual(self.status(track, 10.75, 1750, n=0), "probe")
        self.assertEqual(track.stage(11.46), "idle")
        self.assertEqual(self.status(track, 11.5, 2500, disconnected=False), "idle")

    def test_rollover_and_new_same_shape_run_clear_rules(self):
        track = OpticalTrack()
        self.seed(track, tick=0xFFFFFF00, run=0xFFFFF000)
        self.assertEqual(self.status(track, 10.25, 0xFFFFFFFA, 0xFFFFF000, n=37599800), "observe")
        self.assertEqual(self.status(track, 10.5, 244, 0xFFFFF000, n=37599800), "observe")
        self.assertEqual(self.status(track, 10.75, 500, 300, n=0), "probe")
        self.assertEqual(track.reference_hz, 0)

    def test_old_reference_expires_and_duplicate_telemetry_does_not_extend_it(self):
        track = OpticalTrack()
        self.seed(track)
        self.status(track, 10.25, 1250, n=37599800)
        self.status(track, 10.9, 1250, n=37599800)
        self.assertEqual(track.stage(10.96), "idle")
        self.seed(track, now=20.0, tick=2000)
        self.assertEqual(self.status(track, 20.25, 2250, n=37599800), "observe")
        self.assertEqual(self.status(track, 28.1, 10100, n=37599800), "wait_probe")
        self.assertEqual(track.reference_hz, 0)


if __name__ == "__main__":
    unittest.main()
