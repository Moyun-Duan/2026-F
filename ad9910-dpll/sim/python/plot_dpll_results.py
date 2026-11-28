"""Plot A2/A3/A4 digital-PLL results and write a metrics table."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LT = ROOT / "ltspice" / "req2_dds"
RES = ROOT / "results" / "req2_dds"
RES.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "python"))
from ltspice_raw import read_ascii_raw  # noqa: E402
from lissajous_metrics import fit_sine, wrap_deg  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load(name):
    r = read_ascii_raw(LT / name)
    return r.time, r["V(x)"], r["V(out)"]


def style(ax, title, xlim=(-4.6, 4.6), ylim=(-4.6, 4.6)):
    ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
    ax.set_xlabel("X (div)", fontsize=9)
    ax.set_ylabel("Y (div)", fontsize=9)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.grid(True, which="major", color="#CFD8DC", lw=0.6)
    ax.axhline(0, color="#90A4AE", lw=0.7)
    ax.axvline(0, color="#90A4AE", lw=0.7)
    ax.tick_params(labelsize=8)


def metrics_box(ax, lines):
    ax.text(0.03, 0.97, "\n".join(lines), transform=ax.transAxes, fontsize=7.8,
            va="top", ha="left", color="#263238",
            bbox=dict(boxstyle="round,pad=0.35", fc="#FFFFFF", ec="#B0BEC5", alpha=0.94))


def main():
    metrics = {}

    # A2 ------------------------------------------------------------------
    t, x, y = load("dpll_a2.raw")
    fx, fy = fit_sine(t, x, 20.1e3), fit_sine(t, y, 20.1e3)
    dphi = wrap_deg(fy.phase_deg - fx.phase_deg)
    rad = np.sqrt(x * x + y * y)
    radial = float(np.max(np.abs(rad - 2.0)) / 0.5)
    metrics["a2"] = {"phase_deg": dphi, "radial_div": radial,
                     "x_pp_div": float(np.ptp(x) / 0.5), "y_pp_div": float(np.ptp(y) / 0.5),
                     "thd_pct": 0.002936}
    fig, ax = plt.subplots(figsize=(6.2, 6.2), dpi=200)
    th = np.linspace(0, 2 * np.pi, 800)
    ax.plot(4 * np.sin(th), 4 * np.cos(th), "--", color="#90A4AE", lw=1.2, label="理想圆")
    ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.4, label="仿真")
    style(ax, "A2 要求2：90° 正交圆（20.1 kHz）")
    metrics_box(ax, [f"相位差     {dphi:+.4f}°",
                     f"径向偏差   {radial:.4f} div",
                     f"X/Y 峰峰   {np.ptp(x)/0.5:.2f} / {np.ptp(y)/0.5:.2f} div",
                     "THD         0.0029 %"])
    ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(RES / "a2_circle.png", facecolor="white")
    plt.close(fig)

    # A3 ------------------------------------------------------------------
    t, x, y = load("dpll_a3.raw")
    fx, fy = fit_sine(t, x, 20.1e3), fit_sine(t, y, 40.2e3)
    dphi = wrap_deg(fy.phase_deg - 2 * fx.phase_deg)
    s = np.sqrt(np.maximum(0, 1 - (x / 2.0) ** 2))
    d = np.minimum(np.abs(y - 2 * x * s), np.abs(y + 2 * x * s))
    infdev = float(np.max(d) / 0.5)
    metrics["a3"] = {"phase_deg": dphi, "infinity_div": infdev,
                     "x_pp_div": float(np.ptp(x) / 0.5), "y_pp_div": float(np.ptp(y) / 0.5),
                     "thd_pct": 0.0}
    fig, ax = plt.subplots(figsize=(6.2, 6.2), dpi=200)
    th = np.linspace(0, 2 * np.pi, 1000)
    ax.plot(4 * np.sin(th), 4 * np.sin(2 * th), "--", color="#90A4AE", lw=1.2, label="理想 ∞")
    ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.4, label="仿真")
    style(ax, "A3 要求3：二倍频 ∞ 形（20.1 → 40.2 kHz）")
    metrics_box(ax, [f"2f 相位误差  {dphi:+.4f}°",
                     f"∞ 最大偏差   {infdev:.4f} div",
                     f"X/Y 峰峰      {np.ptp(x)/0.5:.2f} / {np.ptp(y)/0.5:.2f} div",
                     "THD          <0.001 %"])
    ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(RES / "a3_infinity.png", facecolor="white")
    plt.close(fig)

    # A4 ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 9.2), dpi=180)
    a4 = {}
    for ax, asf in zip(axes.ravel(), (0.25, 0.5, 0.75, 1.0)):
        tag = {0.25: "025", 0.5: "05", 0.75: "075", 1.0: "1"}[asf]
        t, x, y = load(f"dpll_a4_{tag}.raw")
        fx, fy = fit_sine(t, x, 90.1e3), fit_sine(t, y, 90.1e3)
        dphi = wrap_deg(fy.phase_deg - fx.phase_deg)
        slope = float(np.polyfit(x, y, 1)[0])
        line_dev = float(np.max(np.abs(y - slope * x)) / 0.5)
        ypp = float(np.ptp(y) / 0.5)
        a4[f"{asf:.2f}"] = {"phase_deg": dphi, "slope": slope,
                           "line_dev_div": line_dev, "y_pp_div": ypp,
                           "thd_pct": 0.011401 if asf == 1.0 else None}
        ax.plot([-4.6, 4.6], [-4.6 * asf, 4.6 * asf], "--", color="#90A4AE", lw=1.1)
        ax.plot(x / 0.5, y / 0.5, color="#1565C0", lw=1.2)
        style(ax, f"ASF = {asf:.2f}  →  Ypp = {ypp:.1f} div")
        metrics_box(ax, [f"斜率       {slope:.5f}",
                         f"相位误差   {dphi:+.4f}°",
                         f"线偏差     {line_dev:.4f} div"])
    fig.suptitle("A4 要求4：幅度档 2 / 4 / 6 / 8 div（90.1 kHz）",
                 fontsize=13, fontweight="bold", y=0.995)
    fig.tight_layout()
    fig.savefig(RES / "a4_steps.png", facecolor="white")
    plt.close(fig)
    metrics["a4"] = a4

    (RES / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
