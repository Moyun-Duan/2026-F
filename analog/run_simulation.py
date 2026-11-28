"""Run real LTspice transients and summarize the analog behavioral prototype.

Usage: python analog/run_simulation.py [--ltspice PATH] [--quick]
Python 3.10+, numpy, matplotlib. No third-party SPICE reader is required.
All generated raw/log/deck files stay in analog/results/<case>/.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
CASES = [
    ("low_1k", 1000., 1000., 1100., 1., 1.),
    ("nominal_10k", 10000., 10000., 12000., 1., 1.),
    ("mid_37k6", 40000., 37600., 38100., 1., 1.),
    ("high_100k", 100000., 99900., 100000., 1., 1.),
    ("amp_2div", 10000., 10000., 12000., .25, 1.),
    ("amp_4div", 10000., 10000., 12000., .50, 1.),
    ("amp_6div", 10000., 10000., 12000., .75, 1.),
    ("filter_detuned_2pct", 10000., 10000., 12000., 1., 1.02),
]


def find_ltspice(explicit: str | None) -> Path:
    choices = [explicit, os.environ.get("LTSPICE_EXE"),
               "E:/program/LTspice/LTspice.exe",
               "C:/Program Files/ADI/LTspice/LTspice.exe",
               "C:/Program Files/LTC/LTspiceXVII/XVIIx64.exe"]
    for item in choices:
        if item and Path(item).is_file():
            return Path(item).resolve()
    raise FileNotFoundError("Pass --ltspice PATH or set LTSPICE_EXE.")


def read_raw(path: Path) -> dict[str, np.ndarray]:
    """Read LTspice real, point-major binary transient data with UTF-16 header."""
    content = path.read_bytes()
    marker = "Binary:\n".encode("utf-16-le")
    start = content.index(marker) + len(marker)
    header = content[:start].decode("utf-16-le")
    if "FastAccess" in header or "complex" in header:
        raise ValueError("Only point-major real transient files are supported.")
    nvars = int(re.search(r"No. Variables:\s*(\d+)", header)[1])
    npoints = int(re.search(r"No. Points:\s*(\d+)", header)[1])
    names = re.findall(r"^\s*\d+\s+(\S+)\s+\S+\s*$", header, re.M)
    if len(names) != nvars:
        raise ValueError("Variable table does not match the RAW header.")
    dtype = np.dtype([("time", "<f8"), ("values", "<f4", (nvars-1,))])
    if len(content)-start != npoints*dtype.itemsize:
        raise ValueError("Unexpected RAW size; do not enable Fast Access conversion.")
    data = np.frombuffer(content, dtype=dtype, offset=start, count=npoints)
    offset_match = re.search(r"^Offset:\s*([^\s]+)", header, re.M)
    time_offset = float(offset_match[1]) if offset_match else 0.
    # LTspice 26 writes time relative to Tstart, with Tstart in the RAW Offset.
    values = {"time": data["time"].copy() + time_offset}
    values.update({name.lower(): data["values"][:, i-1].astype(float)
                   for i, name in enumerate(names) if i})
    return values


def rising_edges(t: np.ndarray, y: np.ndarray, threshold: float = 0.) -> np.ndarray:
    indices = np.flatnonzero((y[:-1] < threshold) & (y[1:] >= threshold))
    return t[indices] + (threshold-y[indices])/(y[indices+1]-y[indices])*(t[indices+1]-t[indices])


def wrap_deg(value: float | np.ndarray):
    return (value+180.) % 360. - 180.


def tone_fit(t: np.ndarray, y: np.ndarray, frequency: float) -> dict:
    columns = [np.ones(len(t))]
    for harmonic in range(1, 10):
        columns.extend([np.sin(2*np.pi*frequency*harmonic*t),
                        np.cos(2*np.pi*frequency*harmonic*t)])
    coef, *_ = np.linalg.lstsq(np.column_stack(columns), y, rcond=None)
    amplitudes = np.hypot(coef[1::2], coef[2::2])
    return {"phase_deg": float(np.rad2deg(np.arctan2(coef[2], coef[1]))),
            "fundamental_peak_v": float(amplitudes[0]),
            "thd_2_to_9_pct": float(100*np.linalg.norm(amplitudes[1:])/amplitudes[0])}


def summarize(data: dict, case: tuple) -> dict:
    name, base, f0, f1, scale, tracking = case
    t = data["time"]
    # Fit exactly 32 final cycles, uniformly resampled from real SPICE output.
    sample_t = np.linspace(t[-1]-32/f1, t[-1], 8192, endpoint=False)
    signal = lambda key: np.interp(sample_t, t, data[f"v({key})"])
    x_fit = tone_fit(sample_t, signal("x"), f1)
    result = {"case": name, "fin_initial_hz": f0, "fin_final_hz": f1,
              "amplitude_scale": scale, "filter_tracking_scale": tracking,
              "scope": "behavioral wired PLL; not device or hardware validation"}
    for node, multiple in [("yi", 1), ("yq", 1), ("y2", 2)]:
        y = signal(node)
        fit = tone_fit(sample_t, y, f1*multiple)
        edges = rising_edges(sample_t, y)
        fit.update({"frequency_hz": float(1/np.median(np.diff(edges))),
                    "vpp_v": float(np.ptp(y)),
                    "height_div": float(np.ptp(y)/.5),
                    "height_error_div": float(np.ptp(y)/.5 - 8*scale),
                    "phase_relative_deg": float(wrap_deg(fit["phase_deg"]-multiple*x_fit["phase_deg"]))})
        result[node] = fit
    # Explicit electrical locking diagnostic, not the official visual-time metric.
    x_edges = rising_edges(t, data["v(x)"])
    q_edges = rising_edges(t, data["v(qa)"], 2.5)
    valid = x_edges[(x_edges > 200/base) & (x_edges < t[-1]-1/f1)]
    pos = np.searchsorted(q_edges, valid)
    before = q_edges[np.maximum(pos-1, 0)]
    after = q_edges[np.minimum(pos, len(q_edges)-1)]
    near = np.where(abs(before-valid) < abs(after-valid), before, after)
    phase = wrap_deg((near-valid)*f1*360.)
    freq = np.interp(valid, t, data["v(fmon)"])/4
    bad = (abs(phase)>2.) | (abs(freq/f1-1)>0.001)
    if len(valid) >= 20 and not np.any(bad[-20:]):
        elapsed = max(0., float(valid[np.flatnonzero(bad)[-1]]+1/f1-200/base)) if bad.any() else 0.
        result["electrical_relock_ms"] = elapsed*1000
    else:
        result["electrical_relock_ms"] = None
    # Only ideal tracking cases are expected to meet the prototype phase goals.
    result["prototype_pass"] = bool(
        tracking == 1 and
        max(abs(result[n]["height_error_div"]) for n in ["yi", "yq", "y2"]) <= .2 and
        abs(result["yi"]["phase_relative_deg"]) < 2 and
        abs(abs(result["yq"]["phase_relative_deg"])-90) < 2 and
        abs(wrap_deg(result["y2"]["phase_relative_deg"]*2))/2 < 2 and
        result["electrical_relock_ms"] is not None)
    return result


def plots(data: dict, result: dict, folder: Path) -> None:
    f1 = result["fin_final_hz"]
    t = data["time"]
    sample_t = np.linspace(t[-1]-3/f1, t[-1], 1800)
    x = np.interp(sample_t, t, data["v(x)"])/.5
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), constrained_layout=True)
    for ax, node, title in zip(axes, ["ydirect", "yq", "y2"],
                               ["Direct analog path", "Quadrature output", "Coherent doubled output"]):
        y = np.interp(sample_t, t, data[f"v({node})"])/.5
        ax.plot(x, y, lw=1.6, color="#147d92")
        ax.set(xlim=(-4.5,4.5), ylim=(-4.5,4.5), xlabel="X (div)", ylabel="Y (div)", title=title)
        ax.set_xticks(np.arange(-4,5,1)); ax.set_yticks(np.arange(-4,5,1))
        ax.grid(alpha=.3); ax.set_aspect("equal")
    fig.suptitle(f"LTspice behavioral model | {result['case']} | input {f1:g} Hz")
    fig.savefig(folder/"xy.png", dpi=160); plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(11, 7), constrained_layout=True)
    stride = max(1, len(t)//10000)
    axes[0].plot(t[::stride]*1000, data["v(fmon)"][::stride]/4000, color="#147d92")
    axes[0].axhline(f1/1000, ls="--", color="#b55b36", label="final reference")
    axes[0].set(ylabel="VCO / 4 (kHz)", title="Acquisition and frequency-step response")
    axes[0].legend()
    axes[1].plot(t[::stride]*1000, data["v(ctrl)"][::stride], color="#7354a2")
    axes[1].set(ylabel="Loop control (V)", xlabel="Time (ms)")
    for node, label in [("x", "X input"), ("yq", "Y quadrature"), ("y2", "Y doubled")]:
        axes[2].plot((sample_t-sample_t[0])*1e6, np.interp(sample_t,t,data[f"v({node})"]), label=label)
    axes[2].set(xlabel="Final steady-state interval (us)", ylabel="Voltage (V)")
    axes[2].legend(loc="upper right")
    for ax in axes: ax.grid(alpha=.25)
    fig.savefig(folder/"transient.png", dpi=150); plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ltspice")
    parser.add_argument("--quick", action="store_true", help="Only the 10k -> 12k case")
    args = parser.parse_args()
    exe = find_ltspice(args.ltspice)
    source = (ROOT/"pll_analog.cir").read_text(encoding="utf-8")
    results = []
    for case in CASES:
        name, base, f0, f1, scale, tracking = case
        if args.quick and name != "nominal_10k":
            continue
        folder = RESULTS/name
        folder.mkdir(parents=True, exist_ok=True)
        text = source.replace(".include pll_models.lib", '.include "../../pll_models.lib"')
        text = re.sub(r"(?m)^\.param FBASE=.*$", f".param FBASE={base:g} FIN0={f0:g} FIN1={f1:g}", text)
        text = re.sub(r"(?m)^\.param AMP_SCALE=.*$", f".param AMP_SCALE={scale:g} TRACK_SCALE={tracking:g}", text)
        deck = folder/"case.cir"
        deck.write_text(text, encoding="ascii")
        # A previous successful RAW must never mask a failed or cancelled rerun.
        for suffix in (".raw", ".log", ".db"):
            deck.with_suffix(suffix).unlink(missing_ok=True)
        run = subprocess.run([str(exe), "-b", str(deck)], cwd=folder,
                             capture_output=True, timeout=180,
                             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        log_path = deck.with_suffix(".log")
        log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        if run.returncode or not deck.with_suffix(".raw").exists() or "Total elapsed time:" not in log:
            raise RuntimeError(f"LTspice did not complete {name}:\n{log}\n{run.stderr!r}")
        data = read_raw(deck.with_suffix(".raw"))
        result = summarize(data, case)
        (folder/"metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        plots(data, result, folder)
        results.append(result)
        print(f"{name}: phase Q={result['yq']['phase_relative_deg']:.3f} deg; "
              f"phase 2f={result['y2']['phase_relative_deg']:.3f} deg; "
              f"Vpp Q={result['yq']['vpp_v']:.5f}; prototype_pass={result['prototype_pass']}", flush=True)
    (RESULTS/"summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    columns = ["case","fin_final_hz","amplitude_scale","filter_tracking_scale",
               "frequency_q_hz","frequency_2_hz","q_vpp_v","double_vpp_v",
               "q_phase_deg","double_phase_deg","q_thd_pct","electrical_relock_ms","prototype_pass"]
    with (RESULTS/"summary.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns); writer.writeheader()
        for item in results:
            writer.writerow(dict(zip(columns, [item["case"],item["fin_final_hz"],item["amplitude_scale"],
                item["filter_tracking_scale"],item["yq"]["frequency_hz"],item["y2"]["frequency_hz"],
                item["yq"]["vpp_v"],item["y2"]["vpp_v"],item["yq"]["phase_relative_deg"],
                item["y2"]["phase_relative_deg"],item["yq"]["thd_2_to_9_pct"],
                item["electrical_relock_ms"],item["prototype_pass"]])))
    failed = [r["case"] for r in results if r["filter_tracking_scale"]==1 and not r["prototype_pass"]]
    if failed:
        raise SystemExit(f"Prototype checks failed: {failed}")


if __name__ == "__main__":
    main()
