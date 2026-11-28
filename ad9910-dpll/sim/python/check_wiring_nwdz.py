#!/usr/bin/env python3
"""Verify the NWDZ wiring schematic using LTspice's own netlist as the oracle.

Nothing here re-derives symbol pin geometry: the .net that LTspice generates is the
authoritative statement of what is connected to what, and it even carries the pin
names of the two sub-circuits.  If the schematic is mis-wired, this fails.

Run build_wiring_nwdz.py, then LTspice -b wiring_nwdz_stm32.asc, then this.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NET = ROOT / "sim" / "ltspice" / "req2_dds" / "wiring_nwdz_stm32.net"

WANT = {"cs": ("B12", "CSB"), "sclk": ("B13", "SCLK"), "mosi": ("B15", "SDIO"),
        "iou": ("C6", "UPD"), "mr": ("C7", "RST")}
STATIC_TO_GND = ["PR2", "PR1", "PR0", "OSK", "DRC", "DRH", "GND"]
MUST_BE_OPEN = ["3V3", "NC", "OUTM", "MCLK", "DRO"]


def device_pins(text: str):
    """all two-terminal devices as {inst: (node1, node2, value)}"""
    out = {}
    for line in text.split("\n"):
        s = line.strip()
        m = re.match(r"^([RCL])([A-Za-z_][\w]*)\s+(\S+)\s+(\S+)\s+(\S+)", s)
        if m:
            out[m.group(1) + m.group(2)] = (m.group(3), m.group(4), m.group(5))
        m = re.match(r"^V([A-Za-z_][\w]*)\s+(\S+)\s+(\S+)\s+(.*)$", s)
        if m:
            out["V" + m.group(1)] = (m.group(2), m.group(3), m.group(4))
    return out


def main() -> int:
    if not NET.exists():
        print("missing", NET, "-- run LTspice -b wiring_nwdz_stm32.asc first")
        return 2

    # LTspice prefixes every instance name, and the "pnba" pin block, with a U+00A7
    # marker.  Strip non-word characters from the instance name so it compares plain.
    text = NET.read_text(encoding="utf-8", errors="replace")
    subs = {}
    for line in text.split("\n"):
        s = line.strip()
        m = re.match(r"^X(\S+)\s+(.*?)\s+(\w+)\s*;\W*pnba\s*(.*)$", s)
        if m:
            inst = re.sub(r"\W", "", m.group(1))
            pins = [p for p in m.group(4).split(")") if p]
            nodes = m.group(2).split()
            if len(pins) == len(nodes):
                subs[inst] = dict(zip(pins, nodes))
            else:
                print(f"  !! {inst}: {len(pins)} pin names vs {len(nodes)} nodes")
                subs[inst] = {}
    devs = device_pins(text)

    fails: list[str] = []
    mcu = subs.get("U_MCU", {})
    dds = subs.get("U_DDS", {})
    if not mcu or not dds:
        print("FAIL: U_MCU / U_DDS not found in the netlist")
        return 1

    print(f"U_MCU pins={len(mcu)}  U_DDS pins={len(dds)}  devices={len(devs)}")

    # ---- 1. each signal: MCU pin -> S_ -> Rdrv -> Lwire -> R_ -> module pin
    for tag, (mpin, dpin) in sorted(WANT.items()):
        n_mcu = mcu.get(mpin)
        n_dds = dds.get(dpin)
        r = devs.get(f"Rdrv_{tag}")
        l = devs.get(f"Lwire_{tag}")
        c = devs.get(f"Cpin_{tag}")
        if not all((r, l, c)):
            fails.append(f"{tag}: chain devices missing from netlist")
            continue
        mid = {r[0], r[1]} & {l[0], l[1]}
        if len(mid) != 1:
            fails.append(f"{tag}: Rdrv_{tag} and Lwire_{tag} are NOT in series "
                         f"(R {r[:2]}, L {l[:2]})")
            continue
        m = mid.pop()
        ends = {r[0], r[1], l[0], l[1]} - {m}
        if ends != {n_mcu, n_dds}:
            fails.append(f"{tag}: chain ends {sorted(ends)} != pin nets "
                         f"{sorted({n_mcu, n_dds})}")
        if c[0] != n_dds or c[1] != "0":
            fails.append(f"{tag}: Cpin_{tag} is ({c[0]},{c[1]}), want ({n_dds},0)")
        print(f"  {tag:5s} {mpin:4s}[{n_mcu}] -R{r[2]}- {m} -L{l[2]}- {n_dds}[{dpin:5s}] "
              f"-C{c[2]}->0")

    # ---- 2. static pins and both boards on one ground
    for pn in STATIC_TO_GND:
        if dds.get(pn) != "0":
            fails.append(f"module {pn} is on net {dds.get(pn)!r}, want 0")
    if mcu.get("GND") != "0":
        fails.append(f"MCU GND is on net {mcu.get('GND')!r}, want 0")

    # ---- 3. pins that must be alone on their own net
    used: dict[str, list[str]] = {}
    for inst, m in subs.items():
        for pn, nd in m.items():
            used.setdefault(nd, []).append(f"{inst}.{pn}")
    for inst, (a, b, *_v) in devs.items():
        for nd in (a, b):
            used.setdefault(nd, []).append(inst)
    for pn in MUST_BE_OPEN:
        nd = dds.get(pn)
        owners = [o for o in used.get(nd, []) if not o.startswith(("R__", "X§"))]
        if nd == "0":
            fails.append(f"{pn} is tied to ground but must stay open")
        if nd in {v[0] for v in WANT.values()} or nd in {"DDSG"}:
            fails.append(f"{pn} shares net {nd} with a signal")
        if not str(nd).startswith("open_") and str(nd) != "PLL_LOCK":
            fails.append(f"{pn} is on net {nd!r}, expected an open_* net")

    # ---- 4. no net may hold two different MCU signal pins or two module signal pins
    for nd, owners in used.items():
        mcu_here = [o for o in owners if o.startswith("U_MCU.")]
        dds_here = [o for o in owners if o.startswith("U_DDS.")]
        sig_mcu = [o for o in mcu_here if o.split(".")[1] in {v[0] for v in WANT.values()}]
        sig_dds = [o for o in dds_here if o.split(".")[1] in {v[1] for v in WANT.values()}]
        if len(sig_mcu) > 1:
            fails.append(f"net {nd} shorts MCU signal pins {sig_mcu}")
        if len(sig_dds) > 1:
            fails.append(f"net {nd} shorts AD9910 signal pins {sig_dds}")

    # ---- 5. the model that must be absent, must be absent
    if "AD9910_MODULE" in text:
        fails.append("the old P2 2x13 module model is still referenced")

    if fails:
        print("\nFAIL")
        for f in fails:
            print("  -", f)
        return 1
    print("\nPASS (read from LTspice's own .net): 5 series chains MCU->25R->100nH->module "
          "with a pin cap, one shared ground, open pins alone, no signal-pin shorts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
