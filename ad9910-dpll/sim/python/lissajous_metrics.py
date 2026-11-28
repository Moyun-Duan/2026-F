"""Measurement helpers for Lissajous figures.

All lengths are in oscilloscope divisions unless stated otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SineFit:
    frequency_hz: float
    amplitude: float
    phase_deg: float
    offset: float
    rms_residual: float


@dataclass
class LineFit:
    slope: float
    intercept: float
    rms_residual: float
    max_abs_residual: float


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def fit_sine(time_s: np.ndarray, voltage: np.ndarray, frequency_hz: float) -> SineFit:
    """Least-squares fit of v(t) = A*sin(2*pi*f*t + phi) + offset."""
    omega = 2.0 * np.pi * frequency_hz
    design = np.column_stack(
        [np.sin(omega * time_s), np.cos(omega * time_s), np.ones_like(time_s)]
    )
    coef, *_ = np.linalg.lstsq(design, voltage, rcond=None)
    sin_coef, cos_coef, offset = coef
    amplitude = float(np.hypot(sin_coef, cos_coef))
    phase_deg = float(np.degrees(np.arctan2(cos_coef, sin_coef)))
    residual = voltage - design @ coef
    return SineFit(
        frequency_hz=frequency_hz,
        amplitude=amplitude,
        phase_deg=wrap_deg(phase_deg),
        offset=float(offset),
        rms_residual=float(np.sqrt(np.mean(residual**2))),
    )


def phase_difference_deg(
    time_s: np.ndarray,
    x_voltage: np.ndarray,
    y_voltage: np.ndarray,
    frequency_hz: float,
) -> float:
    fx = fit_sine(time_s, x_voltage, frequency_hz)
    fy = fit_sine(time_s, y_voltage, frequency_hz)
    return wrap_deg(fy.phase_deg - fx.phase_deg)


def fit_line(x: np.ndarray, y: np.ndarray) -> LineFit:
    slope, intercept = np.polyfit(x, y, 1)
    residual = y - (slope * x + intercept)
    return LineFit(
        slope=float(slope),
        intercept=float(intercept),
        rms_residual=float(np.sqrt(np.mean(residual**2))),
        max_abs_residual=float(np.max(np.abs(residual))),
    )


def max_distance_to_identity_line(x: np.ndarray, y: np.ndarray) -> float:
    """Maximum perpendicular distance from samples to the ideal line y = x."""
    return float(np.max(np.abs(y - x)) / np.sqrt(2.0))


def peak_to_peak_div(voltage: np.ndarray, volts_per_div: float) -> float:
    return float(np.ptp(voltage) / volts_per_div)


def peak_div(voltage: np.ndarray, volts_per_div: float) -> float:
    return float(np.max(np.abs(voltage)) / volts_per_div)
