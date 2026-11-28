r"""Plot an LTspice transient result in oscilloscope X-Y coordinates.

Example:
    python plot_xy.py ..\ltspice\req1_diagonal\req1_diagonal.raw ^
        --xvar V(x) --yvar V(y) --freq 1k ^
        --tmin 1m --tmax 2m --out ..\results\req1\req1_diagonal_xy.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from lissajous_metrics import (
    fit_line,
    fit_sine,
    max_distance_to_identity_line,
    peak_div,
    peak_to_peak_div,
    phase_difference_deg,
)
from ltspice_raw import read_ascii_raw


def parse_frequency(text: str) -> float:
    text = text.strip().lower().replace("hz", "")
    multiplier = 1.0
    if text.endswith("k"):
        multiplier = 1e3
        text = text[:-1]
    elif text.endswith("m"):
        multiplier = 1e-3
        text = text[:-1]
    return float(text) * multiplier


def parse_time(text: str) -> float:
    return parse_frequency(text)


def select_window(time_s: np.ndarray, tmin: float | None, tmax: float | None) -> np.ndarray:
    mask = np.ones_like(time_s, dtype=bool)
    if tmin is not None:
        mask &= time_s >= tmin
    if tmax is not None:
        mask &= time_s <= tmax
    if not np.any(mask):
        raise ValueError("selected time window contains no samples")
    return mask


def plot_xy(
    raw_path: Path,
    xvar: str,
    yvar: str,
    volts_per_div: float,
    frequency_hz: float | None,
    tmin: float | None,
    tmax: float | None,
    out_path: Path,
    title: str,
) -> dict:
    raw = read_ascii_raw(raw_path)
    time_s = raw.time
    mask = select_window(time_s, tmin, tmax)
    t = time_s[mask]
    x_v = raw[xvar][mask]
    y_v = raw[yvar][mask]
    x = x_v / volts_per_div
    y = y_v / volts_per_div

    line = fit_line(x, y)
    metrics = {
        "raw": str(raw_path),
        "xvar": xvar,
        "yvar": yvar,
        "volts_per_div": volts_per_div,
        "window_s": [float(t[0]), float(t[-1])],
        "x_peak_div": peak_div(x_v, volts_per_div),
        "y_peak_div": peak_div(y_v, volts_per_div),
        "x_pp_div": peak_to_peak_div(x_v, volts_per_div),
        "y_pp_div": peak_to_peak_div(y_v, volts_per_div),
        "slope": line.slope,
        "intercept_div": line.intercept,
        "line_rms_residual_div": line.rms_residual,
        "max_distance_to_y_eq_x_div": max_distance_to_identity_line(x, y),
    }
    if frequency_hz is not None:
        fx = fit_sine(t, x_v, frequency_hz)
        fy = fit_sine(t, y_v, frequency_hz)
        metrics.update(
            {
                "frequency_hz": frequency_hz,
                "x_amplitude_v": fx.amplitude,
                "y_amplitude_v": fy.amplitude,
                "x_phase_deg": fx.phase_deg,
                "y_phase_deg": fy.phase_deg,
                "phase_difference_deg": phase_difference_deg(t, x_v, y_v, frequency_hz),
                "sine_fit_rms_residual_v": max(fx.rms_residual, fy.rms_residual),
            }
        )

    fig, ax = plt.subplots(figsize=(6.6, 6.6), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FAFAFA")

    ax.add_patch(
        Rectangle(
            (-4.0, -4.0),
            8.0,
            8.0,
            fill=False,
            edgecolor="#1565C0",
            linewidth=1.0,
            linestyle="--",
            label="8 x 8 div target",
        )
    )
    ax.plot([-4.0, 4.0], [-4.0, 4.0], color="#9E9E9E", linewidth=0.8, linestyle=":", label="ideal y = x")
    ax.plot(x, y, color="#D32F2F", linewidth=1.4, label="simulation")

    ax.set_xlim(-5.0, 5.0)
    ax.set_ylim(-5.0, 5.0)
    ax.set_aspect("equal", adjustable="box")
    ax.xaxis.set_major_locator(MultipleLocator(1.0))
    ax.yaxis.set_major_locator(MultipleLocator(1.0))
    ax.xaxis.set_minor_locator(MultipleLocator(0.2))
    ax.yaxis.set_minor_locator(MultipleLocator(0.2))
    ax.grid(which="major", color="#C8C8C8", linewidth=0.6)
    ax.grid(which="minor", color="#E8E8E8", linewidth=0.3)
    ax.axhline(0.0, color="#616161", linewidth=0.8)
    ax.axvline(0.0, color="#616161", linewidth=0.8)
    ax.set_xlabel("X channel (div)")
    ax.set_ylabel("Y channel (div)")
    ax.set_title(title)
    ax.legend(loc="upper left", fontsize=8, frameon=False)

    info = (
        f"Xpp = {metrics['x_pp_div']:.3f} div   Ypp = {metrics['y_pp_div']:.3f} div\n"
        f"slope = {metrics['slope']:.4f}   max dev to y=x = "
        f"{metrics['max_distance_to_y_eq_x_div']:.4f} div"
    )
    if "phase_difference_deg" in metrics:
        info += f"\nphase difference = {metrics['phase_difference_deg']:.3f} deg"
    ax.text(
        0.02,
        0.02,
        info,
        transform=ax.transAxes,
        fontsize=8,
        va="bottom",
        ha="left",
        bbox={"facecolor": "white", "edgecolor": "#BDBDBD", "boxstyle": "round,pad=0.3"},
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, facecolor=fig.get_facecolor())
    plt.close(fig)

    metrics["plot"] = str(out_path)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw")
    parser.add_argument("--xvar", default="V(x)")
    parser.add_argument("--yvar", default="V(y)")
    parser.add_argument("--v-per-div", type=float, default=0.5)
    parser.add_argument("--freq", default=None, help="fundamental frequency, e.g. 1k")
    parser.add_argument("--tmin", default=None)
    parser.add_argument("--tmax", default=None)
    parser.add_argument("--out", required=True)
    parser.add_argument("--title", default="Oscilloscope X-Y simulation")
    parser.add_argument("--metrics-out", default=None)
    args = parser.parse_args()

    metrics = plot_xy(
        raw_path=Path(args.raw),
        xvar=args.xvar,
        yvar=args.yvar,
        volts_per_div=args.v_per_div,
        frequency_hz=parse_frequency(args.freq) if args.freq else None,
        tmin=parse_time(args.tmin) if args.tmin else None,
        tmax=parse_time(args.tmax) if args.tmax else None,
        out_path=Path(args.out),
        title=args.title,
    )
    print(json.dumps(metrics, indent=2))
    if args.metrics_out:
        Path(args.metrics_out).write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
