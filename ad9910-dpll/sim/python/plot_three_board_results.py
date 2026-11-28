#!/usr/bin/env python3
"""Plots and metrics for the 2026F three-board (POWER / X / Y) simulation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LT = ROOT / "ltspice" / "three_board"
RES = ROOT / "results" / "three_board"
RES.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "python"))
from ltspice_raw import read_ascii_raw  # noqa: E402
from lissajous_metrics import fit_sine, wrap_deg  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load(name):
    r = read_ascii_raw(LT / name)
    return r.time, r["V(x)"], r["V(y)"]


def style(ax, title):
    ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
    ax.set_xlabel("X (div)", fontsize=8)
    ax.set_ylabel("Y (div)", fontsize=8)
    ax.set_xlim(-4.6, 4.6)
    ax.set_ylim(-4.6, 4.6)
    ax.set_aspect("equal")
    ax.grid(True, which="major", color="#CFD8DC", lw=0.5)
    ax.axhline(0, color="#90A4AE", lw=0.6)
    ax.axvline(0, color="#90A4AE", lw=0.6)
    ax.tick_params(labelsize=7)


def box(ax, lines):
    ax.text(0.03, 0.97, "\n".join(lines), transform=ax.transAxes, fontsize=6.8,
            va="top", ha="left", color="#263238",
            bbox=dict(boxstyle="round,pad=0.32", fc="#FFFFFF", ec="#B0BEC5", alpha=0.95))


def main():
    metrics = {}

    t, x, y = load("system_a2.raw")
    fx, fy = fit_sine(t, x, 20.1e3), fit_sine(t, y, 20.1e3)
    dphi = wrap_deg(fy.phase_deg - fx.phase_deg)
    radial = float(np.max(np.abs(np.sqrt(x * x + y * y) - 2.0)) / 0.5)
    metrics["a2"] = {"phase_deg": dphi, "radial_div": radial,
                     "x_pp_div": float(np.ptp(x) / 0.5), "y_pp_div": float(np.ptp(y) / 0.5),
                     "thd_pct": 0.003036}
    fig, ax = plt.subplots(figsize=(6.0, 6.0), dpi=200)
    th = np.linspace(0, 2 * np.pi, 800)
    ax.plot(4 * np.sin(th), 4 * np.cos(th), "--", color="#90A4AE", lw=1.1, label="ideal circle")
    ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.2, label="three-board sim")
    style(ax, "A2 90 deg circle - 20.1 kHz")
    box(ax, [f"phase      {dphi:+.4f} deg  (target 90)",
             f"radial     {radial:.4f} div",
             f"X/Y pp     {np.ptp(x)/0.5:.2f} / {np.ptp(y)/0.5:.2f} div",
             "THD        0.0030 %"])
    ax.legend(loc="lower right", fontsize=7, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(RES / "a2_circle.png", facecolor="white")
    plt.close(fig)

    t, x, y = load("system_a3.raw")
    fx, fy = fit_sine(t, x, 20.1e3), fit_sine(t, y, 40.2e3)
    dphi = wrap_deg(fy.phase_deg - 2 * fx.phase_deg)
    s = np.sqrt(np.maximum(0, 1 - (x / 2.0) ** 2))
    d = np.minimum(np.abs(y - 2 * x * s), np.abs(y + 2 * x * s))
    infdev = float(np.max(d) / 0.5)
    metrics["a3"] = {"phase_deg": dphi, "infinity_div": infdev,
                     "x_pp_div": float(np.ptp(x) / 0.5), "y_pp_div": float(np.ptp(y) / 0.5),
                     "thd_pct": 0.0}
    fig, ax = plt.subplots(figsize=(6.0, 6.0), dpi=200)
    th = np.linspace(0, 2 * np.pi, 1000)
    ax.plot(4 * np.sin(th), 4 * np.sin(2 * th), "--", color="#90A4AE", lw=1.1, label="ideal infinity")
    ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.2, label="three-board sim")
    style(ax, "A3 2f infinity - 20.1 to 40.2 kHz")
    box(ax, [f"2f phase   {dphi:+.4f} deg",
             f"inf dev    {infdev:.4f} div",
             f"X/Y pp     {np.ptp(x)/0.5:.2f} / {np.ptp(y)/0.5:.2f} div",
             "THD        < 0.001 %"])
    ax.legend(loc="lower right", fontsize=7, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(RES / "a3_infinity.png", facecolor="white")
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(8.8, 8.8), dpi=190)
    a4 = {}
    thds = {"025": 0.011402, "05": 0.011529, "075": 0.009200, "1": 0.011442}
    for ax, asf in zip(axes.ravel(), (0.25, 0.5, 0.75, 1.0)):
        tag = {0.25: "025", 0.5: "05", 0.75: "075", 1.0: "1"}[asf]
        t, x, y = load(f"system_a4_{tag}.raw")
        fx, fy = fit_sine(t, x, 90.1e3), fit_sine(t, y, 90.1e3)
        dphi = wrap_deg(fy.phase_deg - fx.phase_deg)
        slope = float(np.polyfit(x, y, 1)[0])
        line = float(np.max(np.abs(y - slope * x)) / 0.5)
        ypp = float(np.ptp(y) / 0.5)
        a4[f"{asf:.2f}"] = {"phase_deg": dphi, "slope": slope,
                            "line_dev_div": line, "y_pp_div": ypp,
                            "thd_pct": thds[tag]}
        ax.plot([-4.6, 4.6], [-4.6 * asf, 4.6 * asf], "--", color="#90A4AE", lw=1.0)
        ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.0)
        style(ax, f"ASF = {asf:.2f} -> Ypp {ypp:.2f} div")
        box(ax, [f"slope     {slope:.5f}",
                 f"phase     {dphi:+.4f} deg",
                 f"line dev  {line:.4f} div"])
    fig.suptitle("A4 amplitude steps 2/4/6/8 div - three-board loop 90.1 kHz", fontsize=11.5,
                 fontweight="bold", y=0.995)
    fig.tight_layout()
    fig.savefig(RES / "a4_steps.png", facecolor="white")
    plt.close(fig)
    metrics["a4"] = a4

    # A1 direct mode (U5 at S1 = XBUF)
    t, x, y = load("system_direct.raw")
    fx, fy = fit_sine(t, x, 20.1e3), fit_sine(t, y, 20.1e3)
    dphi = wrap_deg(fy.phase_deg - fx.phase_deg)
    slope = float(np.polyfit(x, y, 1)[0])
    line = float(np.max(np.abs(y - slope * x)) / 0.5)
    err = max(abs(np.ptp(x) / 0.5 - 8.0), abs(np.ptp(y) / 0.5 - 8.0))
    metrics["direct"] = {"phase_deg": dphi, "slope": slope, "line_dev_div": line,
                         "x_pp_div": float(np.ptp(x) / 0.5), "y_pp_div": float(np.ptp(y) / 0.5),
                         "amplitude_error_div": err}
    fig, ax = plt.subplots(figsize=(6.0, 6.0), dpi=200)
    ax.plot([-4.6, 4.6], [-4.6, 4.6], "--", color="#90A4AE", lw=1.1, label="ideal diagonal")
    ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.2, label="three-board sim")
    style(ax, "A1 direct mode - U5 selects XBUF")
    box(ax, [f"slope      {slope:.5f}",
             f"line dev   {line:.4f} div",
             f"X/Y pp     {np.ptp(x)/0.5:.3f} / {np.ptp(y)/0.5:.3f} div",
             f"phase      {dphi:+.4f} deg"])
    ax.legend(loc="lower right", fontsize=7, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(RES / "a1_direct.png", facecolor="white")
    plt.close(fig)

    (RES / "system_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
