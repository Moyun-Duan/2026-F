#!/usr/bin/env python3
"""Emit AD9910_NWDZ.asy and wiring_nwdz_stm32.asc for the arrived NWDZ V1.1 board.

Pin names are the board silkscreen read off the 2026-11-21 photo.  The physical
hole order of J2 is NOT asserted (the photo angle makes it unmeasurable) -- the
schematic says so and docs/仿真教程/05 gives the on-board check.

Each signal is one named net on the MCU side, one on the module side, joined by an
explicit 25R + 2x100nH + 10pF path.  check_wiring_nwdz.py proves the topology from
LTspice's own netlist, so nothing here relies on how the wires are drawn.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "sim" / "ltspice" / "req2_dds"

# ------------------------------------------------------------------ symbol body
BL, BR, BT, BB = 40, 1060, 40, 2100

# 220 px row pitch: the chain and its rotated labels cannot reach a neighbour
LEFT = [("CSB", 120), ("SCLK", 340), ("SDIO", 560), ("UPD", 780), ("RST", 1000),
        ("PR2", 1180), ("PR1", 1240), ("PR0", 1300), ("OSK", 1360), ("DRC", 1420),
        ("DRH", 1480), ("DRO", 1540), ("PLL", 1600), ("NC", 1660), ("GND", 1720)]
RIGHT = [("3V3", 120), ("5V", 400), ("MCLK", 680), ("OUTM", 960), ("OUTP", 1240)]
TOP = [("FTWD", 400), ("POWD", 550), ("ASFD", 700)]
TITLE_Y = 1120          # inside the body, in the gap between the RST and PR2 rows


def make_asy() -> str:
    o = ["Version 4", "SymbolType CELL",
         f"RECTANGLE Normal {BL} {BT} {BR} {BB}",
         "TEXT 70 1120 Left 2 AD9910 EVAL BD NWDZ DDS V1.1",
         "TEXT 70 1146 Left 0 pin names = board silkscreen, not header pin numbers"]
    order = 1
    for name, y in LEFT:
        o += [f"LINE Normal {BL} {y} {BL - 40} {y}",
              f"PIN {BL - 40} {y} NONE 0", f"PINATTR PinName {name}",
              f"PINATTR SpiceOrder {order}", f"TEXT {BL + 12} {y - 10} Left 1 {name}"]
        order += 1
    for name, y in RIGHT:
        o += [f"LINE Normal {BR} {y} {BR + 40} {y}",
              f"PIN {BR + 40} {y} NONE 0", f"PINATTR PinName {name}",
              f"PINATTR SpiceOrder {order}", f"TEXT {BR - 12} {y - 10} Right 1 {name}"]
        order += 1
    for name, x in TOP:
        o += [f"LINE Normal {x} {BT} {x} {BT - 40}",
              f"PIN {x} {BT - 40} NONE 0", f"PINATTR PinName {name}",
              f"PINATTR SpiceOrder {order}", f"TEXT {x - 24} {BT + 20} Left 0 {name}"]
        order += 1

    o += [f"RECTANGLE Normal {BL + 20} 1820 {BR - 20} 2080",
          f"TEXT {(BL + BR) // 2} 1836 Center 1 J2 SILKSCREEN ROWS - hole order unverified",
          "TEXT 70 1864 Left 1 top: GND  3V3  PR2  PR0  OSK  DRC  NC  SCLK  GND",
          "TEXT 70 1884 Left 1 bot: GND  RST  PR1  UPD  DRO  DRH  SDIO  CSB",
          "TEXT 70 1910 Left 0 J3 2p: GND / PLL",
          "TEXT 70 1930 Left 0 J4 SYNC 5p: CK O- O+ I- I+   (unused here)",
          "TEXT 70 1950 Left 0 J1 2x12 parallel: 3V3 GND RSO D15..D0 F1 F0 PDCLK TXEN (unused)",
          "TEXT 70 1970 Left 0 right edge 3p headers: MCLK, OUT-, OUT+ (OUT+ carries the SMA)",
          "TEXT 70 1990 Left 0 power: DC5V barrel jack, plan 1 A. 3V3 pin is a board output.",
          "TEXT 70 2010 Left 0 FTWD/POWD/ASFD are behaviour-model inputs, not board pins",
          "SYMATTR Prefix X",
          "SYMATTR SpiceModel AD9910_NWDZ",
          "SYMATTR Description AD9910 EVAL BD NWDZ DDS V1.1, silkscreen-named pins"]
    return "\n".join(o) + "\n"


SUBCKT = """
* ---- AD9910 EVAL BD NWDZ DDS V1.1 : wiring stub ------------------------------
* Pin order matches AD9910_NWDZ.asy SpiceOrder 1..23.  The 1Meg loads hang off an
* internal node so pins deliberately tied to 0 (PR2/PR1/PR0/OSK/DRC/DRH) do not
* become shorted resistors.  The SPI bit-stream and the DAC output are NOT modelled
* here -- see AD9910_MODULE and board_a2,a3,a4.asc for the behavioural chain.
.subckt AD9910_NWDZ csb sclk sdio upd rst pr2 pr1 pr0 osk drc drh dro pll nc gnd n3v3 n5v mclk outm outp ftwd powd asfd
Rref stub_ng gnd 1Meg
R__csb csb stub_ng 1Meg
R__sclk sclk stub_ng 1Meg
R__sdio sdio stub_ng 1Meg
R__upd upd stub_ng 1Meg
R__rst rst stub_ng 1Meg
R__pr2 pr2 stub_ng 1Meg
R__pr1 pr1 stub_ng 1Meg
R__pr0 pr0 stub_ng 1Meg
R__osk osk stub_ng 1Meg
R__drc drc stub_ng 1Meg
R__drh drh stub_ng 1Meg
R__pll pll stub_ng 1Meg
R__nc nc stub_ng 1Meg
R__3v3 n3v3 stub_ng 1Meg
R__mclk mclk stub_ng 1Meg
R__outm outm stub_ng 1Meg
R__outp outp stub_ng 1Meg
R__ftwd ftwd stub_ng 1Meg
R__powd powd stub_ng 1Meg
R__asfd asfd stub_ng 1Meg
R__idle n5v gnd 1k
.ends
"""


def ensure_subckt() -> None:
    lib = DIR / "req2_dds.lib"
    txt = lib.read_text(encoding="utf-8", errors="replace")
    if "subckt ad9910_nwdz" in txt.lower():
        return
    lib.write_text(txt.rstrip() + "\n" + SUBCKT, encoding="utf-8")
    print("appended .subckt AD9910_NWDZ to", lib.name)


# ---------------------------------------------------------------- schematic grid
MCU_X, MCU_Y = 100, 200
MOD_X, MOD_Y = 1900, 200

MPIN = {n: (MOD_X + BL - 40, MOD_Y + y) for n, y in LEFT}
MPIN.update({n: (MOD_X + BR + 40, MOD_Y + y) for n, y in RIGHT})

LANES = [("cs", "B12", "CSB", "PULSE(0 3.3 0 1n 1n 200n 400n)"),
         ("sclk", "B13", "SCLK", "PULSE(0 3.3 0 1n 1n 27.78n 55.56n)"),
         ("mosi", "B15", "SDIO", "PULSE(0 3.3 0 1n 1n 80n 160n)"),
         ("iou", "C6", "UPD", "PULSE(0 3.3 0 1n 1n 500n 1u)"),
         ("mr", "C7", "RST", "PULSE(0 3.3 0 1n 1n 1m 2m)")]

SRC_X = 1260
CHAIN_X = 1420
R_END = CHAIN_X + 80
NODE_X = R_END + 80
LABEL_X = 1000          # the column where every MCU-side label sits
GND_RAIL = 2150

# MCU pins are a 2-column header, so B12 and C6 cannot run straight right (B13 and
# C7 sit in the same row).  Each label gets its own 40 px row in the LABEL_X column.
MCU_ROUTE = {
    "B12": [(770, 430), (750, 430), (750, 380), (LABEL_X, 380)],
    "B13": [(820, 430), (890, 430), (890, 420), (LABEL_X, 420)],
    "B15": [(820, 470), (910, 470), (910, 460), (LABEL_X, 460)],
    "C6":  [(770, 510), (740, 510), (740, 500), (LABEL_X, 500)],
    "C7":  [(820, 510), (930, 510), (930, 540), (LABEL_X, 540)],
    "GND": [(820, 590), (880, 590), (880, 580), (LABEL_X, 580)],
    "5V":  [(770, 630), (730, 630), (730, 620), (LABEL_X, 620)],
    "3V3": [(820, 630), (940, 630), (940, 660), (LABEL_X, 660)],
}


def make_asc() -> str:
    wires: list[tuple[int, int, int, int]] = []
    flags: list[tuple[int, int, str]] = []
    syms: list[str] = []

    def wire(a, b, c, d):
        wires.append((a, b, c, d))

    def poly(pts):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            wire(a, b, c, d)

    # instance names of the chain parts are hidden: LTspice rotates them with the
    # body and they cut straight through the neighbouring label.  Values stay.
    HIDE = "\nWINDOW 0 24 96 Invisible 2"

    def res_h(x, y, name, val):
        """pins at (x,y) and (x+80,y); R90 maps (lx,ly)->(-ly,lx) so place +96"""
        syms.append(f"SYMBOL res {x + 96} {y - 16} R90\nSYMATTR InstName {name}"
                    f"\nSYMATTR Value {val}{HIDE}")

    def res_v(x, y, name, val):
        """pins at (x,y) and (x,y+80)"""
        syms.append(f"SYMBOL res {x - 16} {y - 16} R0\nSYMATTR InstName {name}"
                    f"\nSYMATTR Value {val}{HIDE}")

    def ind_h(x, y, name, val):
        syms.append(f"SYMBOL ind {x + 96} {y - 16} R90\nSYMATTR InstName {name}"
                    f"\nSYMATTR Value {val}{HIDE}")

    def cap_down(x, y, name, val):
        syms.append(f"SYMBOL cap {x - 16} {y} R0\nSYMATTR InstName {name}"
                    f"\nSYMATTR Value {val}{HIDE}")

    def src(x, y, name, val):
        syms.append(f"SYMBOL voltage {x} {y - 16} R0\nSYMATTR InstName {name}"
                    f"\nSYMATTR Value {val}\nWINDOW 0 24 96 Invisible 2"
                    f"\nWINDOW 3 24 96 Invisible 2")

    syms.append(f"SYMBOL STM32F103VET6_BOARD {MCU_X} {MCU_Y} R0\nSYMATTR InstName U_MCU"
                "\nWINDOW 0 24 96 Invisible 2\nWINDOW 3 24 96 Invisible 2")
    syms.append(f"SYMBOL AD9910_NWDZ {MOD_X} {MOD_Y} R0\nSYMATTR InstName U_DDS"
                "\nWINDOW 0 24 96 Invisible 2\nWINDOW 3 24 96 Invisible 2")

    # ---- five chains
    for tag, mpin, npin, stim in LANES:
        poly(MCU_ROUTE[mpin])
        flags.append((LABEL_X, MCU_ROUTE[mpin][-1][1], f"S_{tag}"))
        y = MPIN[npin][1]
        src(SRC_X, y, f"Vv_{tag}", stim)
        wire(SRC_X, y, CHAIN_X, y)
        flags.append((CHAIN_X - 20, y, f"S_{tag}"))
        res_h(CHAIN_X, y, f"Rdrv_{tag}", "25")
        ind_h(R_END, y, f"Lwire_{tag}", "100n")
        cap_down(NODE_X, y, f"Cpin_{tag}", "10p")
        wire(NODE_X, y + 64, NODE_X, y + 96)
        flags.append((NODE_X, y + 96, "0"))
        wire(NODE_X, y, MPIN[npin][0], y)
        flags.append((NODE_X + 30, y, f"R_{tag}"))

    # ---- ground: one label per stub end, all merged by the name "0"
    poly(MCU_ROUTE["GND"])
    flags.append((LABEL_X, 580, "0"))
    for pn in ("PR2", "PR1", "PR0", "OSK", "DRC", "DRH", "GND"):
        x, y = MPIN[pn]
        wire(x - 26, y, x, y)
        flags.append((x - 26, y, "0"))

    # ---- MCU 5V / 3V3 are NOT wired to the module
    poly(MCU_ROUTE["5V"])
    flags.append((LABEL_X, 620, "open_mcu5v"))
    poly(MCU_ROUTE["3V3"])
    flags.append((LABEL_X, 660, "open_mcu3v3"))

    # ---- module pins left open (label sits 40 px right of the pin, clear of the
    # pin name which is drawn right-aligned inside the body)
    for pn in ("3V3", "MCLK", "OUTM"):
        x, y = MPIN[pn]
        wire(x, y, x + 40, y)
        flags.append((x + 40, y, f"open_{pn}"))
    for pn, nm in (("DRO", "open_DRO"), ("NC", "open_NC"), ("PLL", "PLL_LOCK")):
        x, y = MPIN[pn]
        wire(x - 26, y, x, y)
        flags.append((x - 26, y, nm))

    # ---- module power: its own 5 V rail, never paralleled with the dev board
    x5, y5 = MPIN["5V"]
    wire(x5, y5, x5 + 80, y5)
    src(x5 + 80, y5, "V5", "5")
    wire(x5 + 80, y5 + 80, x5 + 80, GND_RAIL)
    flags.append((x5 + 80, GND_RAIL, "0"))

    # ---- output: DDSG on the pin, VDDS stands in for the DAC, RL50 is the load
    ox, oy = MPIN["OUTP"]
    wire(ox, oy, ox + 80, oy)
    flags.append((ox + 40, oy, "DDSG"))
    src(ox + 80, oy, "VDDS", "SINE(0 {V8/2} {FOUT} 0 0 {PH})")
    wire(ox + 80, oy + 80, ox + 80, GND_RAIL)
    flags.append((ox + 80, GND_RAIL, "0"))
    wire(ox, oy, ox + 240, oy)
    res_v(ox + 240, oy, "RL50", "50")
    wire(ox + 240, oy + 80, ox + 240, GND_RAIL)
    flags.append((ox + 240, GND_RAIL, "0"))

    out = ["Version 4", "SHEET 1 3600 2400"]
    out += [f"WIRE {a} {b} {c} {d}" for a, b, c, d in wires]
    out += [f"FLAG {x} {y} {n}" for x, y, n in flags if n]
    out += syms
    out += [
        "TEXT 100 120 Left 2 AD9910 NWDZ V1.1  <->  STM32F103 Guide: wiring + line model",
        "TEXT 100 150 Left 1 Each signal = MCU pin, 25R driver, 2x100nH wire, 10pF pin, module pin",
        "TEXT 100 175 Left 1 B12-CSB   B13-SCLK   B15-SDIO   C6-UPD   C7-RST",
        "TEXT 100 200 Left 1 PR2 PR1 PR0 OSK DRC DRH + both GND -> 0 (common ground)",
        "TEXT 100 225 Left 1 3V3 pin NOT connected. NC / DRO / OUTM / MCLK open. PLL separate.",
        "TEXT 100 250 Left 1 HOLE ORDER OF J2 IS NOT ASSERTED - verify it on the board first",
        "TEXT 1250 120 Left 1 Path model = 25R driver + 2x100nH (about 20 cm DuPont) + 10pF pin",
        "TEXT 1250 145 Left 1 SCLK 18 MHz bit time 55.6 ns vs line TD about 1.3 ns: not a line",
        "TEXT 1250 170 Left 1 V8 = measured full-scale Vpp at OUT+; back-fill after first bring-up",
        "TEXT 1250 195 Left 1 VDDS stands in for the DAC; the output network is not modelled",
        "TEXT 100 2200 Left 1 !.lib req2_dds.lib",
        "TEXT 100 2225 Left 1 !.param V8=1 FOUT=10k PH=0",
        "TEXT 100 2250 Left 1 !.tran 0 3u 0 2n",
    ]
    return "\n".join(out) + "\n"


def main() -> None:
    (DIR / "AD9910_NWDZ.asy").write_text(make_asy(), encoding="utf-8")
    (DIR / "wiring_nwdz_stm32.asc").write_text(make_asc(), encoding="utf-8")
    ensure_subckt()
    print("wrote", DIR / "AD9910_NWDZ.asy")
    print("wrote", DIR / "wiring_nwdz_stm32.asc")


if __name__ == "__main__":
    main()
