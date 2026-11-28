#!/usr/bin/env python3
"""2026F board-level schematic: STM32 Guide + AD9910 normal-version module +
discrete analog front end (all BOM parts drawn explicitly).

The AD9910 module stays a behavioural black box by design; its P2 2x13
normal-version header and J1/JP1 5 V input are drawn from AD9910普通版.pdf.
Everything after the module output is a standard component-level circuit.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"

HIDE0 = "WINDOW 0 24 96 Invisible 2"
HIDE3 = "WINDOW 3 24 96 Invisible 2"

# ---------------------------------------------------------------- symbols
P2 = [
    (1, "RESET", "wire"), (2, "PWR", "tie"), (3, "PLL-LOCK", "nc"),
    (4, "RSO", "nc"), (5, "PDCLK", "tie"), (6, "TXENABLE", "tie"),
    (7, "PF2", "tie"), (8, "PF1", "tie"), (9, "PF0", "tie"),
    (10, "SYNC-CLK", "nc"), (11, "IO_UPDATE", "wire"), (12, "OSK", "tie"),
    (13, "DROVER", "tie"), (14, "DRCTL", "tie"), (15, "DRHOLD", "tie"),
    (16, "SDIO", "wire"), (17, "NC", "nc"), (18, "SDO", "nc"),
    (19, "NC", "nc"), (20, "SCLK", "wire"), (21, "NC", "nc"),
    (22, "CSB", "wire"), (23, "GND", "gnd"), (24, "GND", "gnd"),
    (25, "GND", "gnd"), (26, "GND", "gnd"),
]
P2_PIN_NAME = {
    1: "P2_1_RESET", 2: "P2_2_PWRD", 5: "P2_5_PDCLK", 6: "P2_6_TXEN",
    7: "P2_7_PF2", 8: "P2_8_PF1", 9: "P2_9_PF0", 11: "P2_11_IOU",
    12: "P2_12_OSK", 13: "P2_13_DROVER", 14: "P2_14_DRCTL",
    15: "P2_15_DRHOLD", 16: "P2_16_SDIO", 20: "P2_20_SCLK",
    22: "P2_22_CSB", 23: "P2_23_GND",
}
P2_ORDER = {
    1: 7, 2: 8, 5: 9, 6: 10, 7: 11, 8: 12, 9: 13, 11: 14, 12: 15,
    13: 16, 14: 17, 15: 18, 16: 19, 20: 20, 22: 21, 23: 2,
}


def module_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 900 820",
         "TEXT 450 24 Center 2.5 AD9910 1GSPS DDS MODULE (NORMAL VERSION)"]
    # mounting holes
    for cx, cy in ((22, 22), (878, 22), (22, 798), (878, 798)):
        L.append(f"CIRCLE Normal {cx-9} {cy-9} {cx+9} {cy+9}")
    # ---------------- P2 2x13 table
    L += ["RECTANGLE Normal 20 80 400 742",
          "TEXT 210 76 Center 1.5 P2 2x13 CONTROL HEADER (PCB BOTTOM EDGE)"]
    for pin, name, kind in P2:
        y = 95 + 25 * (pin - 1)
        L.append(f"CIRCLE Normal 43 {y-7} 57 {y+7}")
        L.append(f"TEXT 65 {y+4} Left 1.0 {pin}")
        L.append(f"TEXT 92 {y+4} Left 1.2 {name}")
        mark = {"wire": "*", "tie": "G", "nc": "-", "gnd": "G"}[kind]
        L.append(f"TEXT 386 {y+4} Right 1.0 {mark}")
        if pin in P2_PIN_NAME:
            L.append(f"LINE Normal 36 {y} 10 {y}")
            L.append(f"PIN 10 {y} NONE 0")
            L.append(f"PINATTR PinName {P2_PIN_NAME[pin]}")
            L.append(f"PINATTR SpiceOrder {P2_ORDER[pin]}")
    L += ["TEXT 386 88 Right 1.0 * WIRED  G TIE  - NC",
          "TEXT 210 762 Center 1.0 P2-2 = EXT_PWR_DWN (0 = RUN)   |   5 V 1 A"]
    # ---------------- power input / regulators
    L += ["RECTANGLE Normal 430 80 700 180",
          "TEXT 565 100 Center 1.5 J1 KLD-0202-B / JP1 POWER",
          "TEXT 565 124 Center 1.2 5 V DC INPUT, 1 A",
          "TEXT 565 146 Center 1.2 D1 SS24 / F1 FUSE / D2 LED",
          "TEXT 565 168 Center 1.2 U1-U3 AX1117: 1V8, 3V3, 1V8 + L1-L3"]
    # 5V pin top-right
    L += ["LINE Normal 850 0 850 -30", "PIN 850 -30 NONE 0",
          "PINATTR PinName 5V", "PINATTR SpiceOrder 1",
          "TEXT 842 20 Right 1.2 5V"]
    # ---------------- 40 MHz and sync connectors
    L += ["RECTANGLE Normal 430 200 700 330",
          "TEXT 565 224 Center 1.5 AD9910 + 40 MHz TCXO",
          "TEXT 565 250 Center 1.2 32b FTW / 16b POW / 14b ASF",
          "TEXT 565 274 Center 1.2 CFR3: 40 MHz x25 = 1 GSPS",
          "TEXT 565 298 Center 1.2 SYNC_IN/OUT, PLL_LOCK, RAM",
          "RECTANGLE Normal 730 80 880 150",
          "TEXT 805 104 Center 1.2 P1 SYNC 5P",
          "TEXT 805 128 Center 1.0 (NC)",
          "RECTANGLE Normal 730 170 880 240",
          "TEXT 805 194 Center 1.2 J2 40M SMA",
          "TEXT 805 218 Center 1.0 (NC)"]
    # ---------------- outputs
    L += ["RECTANGLE Normal 730 270 880 400",
          "TEXT 805 294 Center 1.2 J3 OUT SMA",
          "TEXT 805 318 Center 1.0 0.5 Vpk",
          "TEXT 805 360 Center 1.2 J4 /IOUT SMA",
          "TEXT 805 384 Center 1.0 (NC)",
          "LINE Normal 900 320 930 320", "PIN 930 320 NONE 0",
          "PINATTR PinName OUT", "PINATTR SpiceOrder 3",
          "TEXT 892 310 Right 1.2 OUT"]
    # ---------------- parallel port
    L += ["RECTANGLE Normal 430 430 700 600",
          "TEXT 565 454 Center 1.5 P3 2x10 PARALLEL (NC)",
          "TEXT 565 480 Center 1.2 D0-D15, F1/F2",
          "TEXT 565 504 Center 1.2 PDCLK, TXENABLE",
          "TEXT 565 528 Center 1.2 100R series on module",
          "TEXT 565 570 Center 1.2 DGND"]
    # ---------------- model control on top
    L += ["TEXT 300 52 Center 1.0 MODEL CONTROL (NOT CONNECTORS)"]
    for name, x, order in (("FTWD", 100, 4), ("POWD", 300, 5), ("ASFD", 500, 6)):
        L += [f"LINE Normal {x} 0 {x} -30", f"PIN {x} -30 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 74 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel AD9910_MODULE",
          "SYMATTR Description AD9910 normal-version module, P2 2x13"]
    return "\n".join(L) + "\n"


def fw_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 800 250",
         "TEXT 400 22 Center 2 STM32 FW DPLL",
         "TEXT 400 44 Center 1.2 REAL FEEDBACK + PHI_CHAIN + TRIMS"]
    text = [
        "PHI_REF = integral(2*pi*F_DDS)+PHASE_CMD",
        "PHI_DDS = integral(2*pi*FTWD)",
        "err = delay(PHI_REF)-delay(PHI_DDS)+PHI_CHAIN+PHI_TRIM",
        "FTW = F_DDS+KP*err+KI*integral(err);  POW = 0",
        "ASF = ASF_CMD*ASF_TRIM",
        "FTW 32b, POW 16b, ASF 14b; SPI 5us; capture 100ns",
        "PHI_CHAIN = atan(F/1.59M)+atan(F/2.5M)+2atan(F/10M)",
    ]
    for i, s in enumerate(text):
        L.append(f"TEXT 18 {72 + i * 18} Left 1.2 {s}")
    for name, x, order in (("FTWD", 100, 1), ("POWD", 300, 2),
                           ("ASFD", 500, 3), ("GND", 700, 4)):
        L += [f"LINE Normal {x} 282 {x} 250", f"PIN {x} 282 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 235 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32_FW_DPLL",
          "SYMATTR Description real chain-phase compensated firmware"]
    return "\n".join(L) + "\n"


def tlv_symbol() -> str:
    return """Version 4
SymbolType CELL
RECTANGLE Normal -80 -100 80 100
LINE Normal 80 0 112 0
LINE Normal 0 100 0 112
LINE Normal -80 32 -112 32
LINE Normal -80 -32 -112 -32
LINE Normal 0 -100 0 -112
LINE Normal 48 100 48 112
PIN 112 0 NONE 0
PINATTR PinName OUT
PINATTR SpiceOrder 1
PIN 0 112 NONE 0
PINATTR PinName V-
PINATTR SpiceOrder 2
PIN -112 32 NONE 0
PINATTR PinName IN+
PINATTR SpiceOrder 3
PIN -112 -32 NONE 0
PINATTR PinName IN-
PINATTR SpiceOrder 4
PIN 0 -112 NONE 0
PINATTR PinName V+
PINATTR SpiceOrder 5
PIN 48 112 NONE 0
PINATTR PinName SHDN
PINATTR SpiceOrder 6
TEXT -70 44 Left 1.5 IN+
TEXT -70 -20 Left 1.5 IN-
TEXT -30 -80 Left 1.5 V+
TEXT -30 76 Left 1.5 V-
TEXT 74 12 Right 1.5 OUT
TEXT 20 84 Left 1.5 SHDN
TEXT 0 -50 Center 1.5 TLV3501
SYMATTR Prefix X
SYMATTR SpiceModel CMP6_REAL
SYMATTR Description TLV3501 with 6 mV offset and 4.5 ns delay
"""


MODULE_SUBCKT = """* 2026F AD9910 normal-version module: P2 2x13 package + behavioural NCO
.subckt AD9910_MODULE v5 gnd out ftwd powd asfd reset pwrd pdclk txen pf2 pf1 pf0 ioupdate osk drover drctl drhold sdio sclk csb
B_ph phase 0 V=idt(2*pi*V(ftwd))
B_out out 0 V=0.5*V(asfd)*sin(V(phase)+V(powd))
Rreset reset 0 1Meg
Rpwrd pwrd 0 1Meg
Rpdclk pdclk 0 1Meg
Rtxen txen 0 1Meg
Rpf2 pf2 0 1Meg
Rpf1 pf1 0 1Meg
Rpf0 pf0 0 1Meg
Riou ioupdate 0 1Meg
Rosk osk 0 1Meg
Rdrover drover 0 1Meg
Rdrctl drctl 0 1Meg
Rdrhold drhold 0 1Meg
Rsdio sdio 0 1Meg
Rsclk sclk 0 1Meg
Rcsb csb 0 1Meg
.ends
"""


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    # OPA192-equivalent 5-pin opamp
    start = s.find(".subckt OPA5")
    if start >= 0:
        cstart = s.rfind("\n*", 0, start)
        start = cstart + 1 if cstart >= 0 else start
        end = s.find(".ends", start) + len(".ends")
        s = s[:start] + """* OPA192-equivalent 5-pin opamp
.subckt OPA5 out vminus inplus inminus vplus
X1 inplus inminus vplus vminus out level2 Avol=1e6 GBW=10Meg Slew=20Meg
.ends""" + s[end:]
    # module
    start = s.find(".subckt AD9910_MODULE")
    if start >= 0:
        cstart = s.rfind("\n* 2026F", 0, start)
        start = cstart + 1 if cstart >= 0 else start
        end = s.find(".ends", start) + len(".ends")
        s = s[:start] + MODULE_SUBCKT.rstrip() + s[end:]
    else:
        s = s.rstrip() + "\n\n" + MODULE_SUBCKT
    p.write_text(s, encoding="utf-8")


# ---------------------------------------------------------------- asc helpers
def sym(L, kind, x, y, orient, inst, value=None, spiceline=None):
    L.append(f"SYMBOL {kind} {x} {y} {orient}")
    L.append(f"SYMATTR InstName {inst}")
    if value is not None:
        L.append(f"SYMATTR Value {value}")
    if spiceline:
        L.append(f"SYMATTR SpiceLine {spiceline}")
    L += [HIDE0, HIDE3]


def rh(L, ref, val, x1, y, x2, lab):
    sym(L, "res", x1 + 96, y - 16, "R90", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} {val}")


def rv(L, ref, val, x, y1, y2, lab):
    sym(L, "res", x - 16, y1 - 16, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} {val}")


def ch(L, ref, val, x1, y, x2, lab):
    sym(L, "cap", x2, y - 16, "R90", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} {val}")


def cv(L, ref, val, x, y1, y2, lab):
    sym(L, "cap", x - 16, y1, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} {val}")


def opa(L, ref, xin, yin, lab):
    sym(L, "OPA5", xin + 112, yin - 32, "R0", ref)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} OPA192")


def cmp_(L, ref, xin, yin, lab):
    sym(L, "TLV3501", xin + 112, yin - 32, "R0", ref)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} TLV3501")


def vsrc(L, ref, val, x, ytop, lab):
    sym(L, "voltage", x, ytop - 16, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.2 {ref} {val}")


def w(L, *pts):
    for i in range(0, len(pts) - 2, 2):
        L.append(f"WIRE {pts[i]} {pts[i+1]} {pts[i+2]} {pts[i+3]}")


def F(L, x, y, net):
    L.append(f"FLAG {x} {y} {net}")


def T(L, x, y, align, s, size=1.2):
    L.append(f"TEXT {x} {y} {align} {size} {s}")


def directive(L, x, y, s):
    L.append(f"TEXT {x} {y} Left 2 !{s}")


# ---------------------------------------------------------------- front end
def front_end(L):
    # ================= X INPUT + BUFFER (row y=350)
    F(L, 2400, 350, "XSRC")
    rh(L, "R1", "50", 2400, 350, 2480, (2440, 326, "Center"))
    w(L, 2480, 350, 2520, 350)
    w(L, 2520, 350, 2590, 350)
    w(L, 2590, 350, 2660, 350)
    w(L, 2660, 350, 2760, 350)
    F(L, 2480, 350, "X")
    rv(L, "R2", "1Meg", 2520, 350, 430, (2542, 390, "Left"))
    F(L, 2520, 430, "0")
    cv(L, "C1", "15p", 2590, 350, 414, (2612, 382, "Left"))
    F(L, 2590, 414, "0")
    rv(L, "R3", "10Meg", 2660, 350, 430, (2682, 390, "Left"))
    F(L, 2660, 430, "0")
    opa(L, "U1", 2760, 350, (2872, 218, "Center"))
    w(L, 2760, 286, 2720, 286)
    w(L, 2720, 286, 2720, 420)
    w(L, 2720, 420, 2984, 420)
    w(L, 2984, 420, 2984, 318)
    F(L, 2872, 206, "VCC")
    F(L, 2872, 430, "VEE")
    F(L, 2984, 318, "XBUF")
    T(L, 2400, 500, "Left", "X: 2 Vpk source -> R1 50 -> X_SCOPE (CH1); U1 buffers for the zero-cross")
    T(L, 2400, 530, "Left", "X_SCOPE load: R2 1M // C1 15p // R3 10M; 0.5 V/div, 8 div")

    # ================= Y: DDS 0.5 Vpk -> x4 -> scope (row y=750)
    F(L, 2400, 750, "OUT")
    rh(L, "R4", "50", 2400, 750, 2480, (2440, 726, "Center"))
    rh(L, "R5", "100", 2480, 750, 2560, (2520, 726, "Center"))
    w(L, 2560, 750, 2600, 750)
    w(L, 2600, 750, 2660, 750)
    w(L, 2660, 750, 2760, 750)
    cv(L, "C2", "1n", 2600, 750, 814, (2622, 782, "Left"))
    F(L, 2600, 814, "0")
    rv(L, "R6", "1Meg", 2660, 750, 830, (2682, 790, "Left"))
    F(L, 2660, 830, "0")
    opa(L, "U2", 2760, 750, (2872, 618, "Center"))
    w(L, 2760, 686, 2720, 686)
    F(L, 2720, 686, "FB")
    F(L, 2872, 606, "VCC")
    F(L, 2872, 830, "VEE")
    w(L, 2984, 718, 3060, 718)
    rv(L, "R8", "3k", 3060, 718, 798, (3082, 758, "Left"))
    rv(L, "R7", "1k", 3060, 798, 878, (3082, 838, "Left"))
    F(L, 3060, 798, "FB")
    F(L, 3060, 878, "0")
    opa(L, "U3", 3260, 750, (3372, 618, "Center"))
    w(L, 3060, 718, 3120, 718)
    w(L, 3120, 718, 3120, 750)
    w(L, 3120, 750, 3260, 750)
    w(L, 3260, 686, 3220, 686)
    w(L, 3220, 686, 3220, 570)
    w(L, 3220, 570, 3484, 570)
    w(L, 3484, 570, 3484, 718)
    F(L, 3372, 606, "VCC")
    F(L, 3372, 830, "VEE")
    rh(L, "R11", "50", 3484, 718, 3564, (3524, 694, "Center"))
    F(L, 3564, 718, "Y")
    w(L, 3564, 718, 3604, 718)
    w(L, 3604, 718, 3664, 718)
    rv(L, "R12", "1Meg", 3604, 718, 798, (3626, 758, "Left"))
    F(L, 3604, 798, "0")
    cv(L, "C4", "15p", 3664, 718, 782, (3686, 750, "Left"))
    F(L, 3664, 782, "0")
    T(L, 2400, 930, "Left", "Y: DDS 0.5 Vpk -> R4 50 -> R5 100 -> C2/R6 -> U2 x4 -> U3 -> R11 50 -> Y_SCOPE (CH2)")
    T(L, 2400, 960, "Left", "Y_SCOPE load: R12 1M // C4 15p; ASF 0.25/0.5/0.75/1 -> 2/4/6/8 div")

    # ================= X ZERO CROSS -> A2 (row y=1250)
    F(L, 2400, 1250, "XBUF")
    ch(L, "C12", "10u", 2400, 1250, 2464, (2432, 1226, "Center"))
    rh(L, "R16", "10k", 2464, 1250, 2544, (2504, 1226, "Center"))
    w(L, 2544, 1250, 2544, 1282)
    w(L, 2544, 1282, 2600, 1282)
    rv(L, "R17", "10k", 2544, 1282, 1362, (2566, 1322, "Left"))
    F(L, 2544, 1362, "CMPN")
    cmp_(L, "U4", 2600, 1282, (2820, 1150, "Left"))
    w(L, 2600, 1218, 2320, 1218)
    F(L, 2320, 1218, "CMPN")
    F(L, 2712, 1138, "5V")
    F(L, 2712, 1362, "0")
    F(L, 2760, 1362, "0")
    rh(L, "R14", "10k", 2824, 1250, 2904, (2864, 1226, "Center"))
    F(L, 2904, 1250, "A2")
    rv(L, "R20", "20k", 2904, 1250, 1330, (2926, 1290, "Left"))
    F(L, 2904, 1330, "0")
    T(L, 2950, 1200, "Left", "A2 -> STM32 capture")
    # 2.5 V reference CMPN
    rv(L, "R18", "10k", 2450, 1450, 1530, (2472, 1488, "Left"))
    F(L, 2450, 1450, "5V")
    rv(L, "R19", "10k", 2450, 1530, 1610, (2472, 1568, "Left"))
    F(L, 2450, 1610, "0")
    cv(L, "C13", "10u", 2510, 1530, 1594, (2532, 1560, "Left"))
    F(L, 2510, 1594, "0")
    w(L, 2450, 1530, 2510, 1530)
    F(L, 2450, 1530, "CMPN")
    T(L, 2400, 1680, "Left", "TLV3501: 2.5 V bias, 6 mV offset, 4.5 ns; 10k/20k -> 0-3.3 V logic")

    # ================= Y ZERO CROSS -> A3 (row y=1800)
    F(L, 2400, 1800, "Y")
    ch(L, "C15", "10u", 2400, 1800, 2464, (2432, 1776, "Center"))
    rh(L, "R21", "10k", 2464, 1800, 2544, (2504, 1776, "Center"))
    w(L, 2544, 1800, 2544, 1832)
    w(L, 2544, 1832, 2600, 1832)
    rv(L, "R22", "10k", 2544, 1832, 1912, (2566, 1872, "Left"))
    F(L, 2544, 1912, "CMPN2")
    cmp_(L, "U6", 2600, 1832, (2820, 1700, "Left"))
    w(L, 2600, 1768, 2320, 1768)
    F(L, 2320, 1768, "CMPN2")
    F(L, 2712, 1688, "5V")
    F(L, 2712, 1912, "0")
    F(L, 2760, 1912, "0")
    rh(L, "R25", "10k", 2824, 1800, 2904, (2864, 1776, "Center"))
    F(L, 2904, 1800, "A3")
    rv(L, "R26", "20k", 2904, 1800, 1880, (2926, 1840, "Left"))
    F(L, 2904, 1880, "0")
    T(L, 2950, 1750, "Left", "A3 -> STM32 capture")
    # 2.5 V reference CMPN2
    rv(L, "R23", "10k", 2450, 2000, 2080, (2472, 2038, "Left"))
    F(L, 2450, 2000, "5V")
    rv(L, "R24", "10k", 2450, 2080, 2160, (2472, 2118, "Left"))
    F(L, 2450, 2160, "0")
    cv(L, "C16", "10u", 2510, 2080, 2144, (2532, 2110, "Left"))
    F(L, 2510, 2144, "0")
    w(L, 2450, 2080, 2510, 2080)
    F(L, 2450, 2080, "CMPN2")

    # ================= supplies (y=2250)
    vsrc(L, "V12", "12", 2400, 2250, (2400, 2224, "Center"))
    F(L, 2400, 2250, "VCC")
    F(L, 2400, 2330, "0")
    vsrc(L, "VEE", "-12", 2500, 2250, (2500, 2224, "Center"))
    F(L, 2500, 2250, "VEE")
    F(L, 2500, 2330, "0")
    vsrc(L, "V5", "5", 2600, 2250, (2600, 2224, "Center"))
    F(L, 2600, 2250, "5V")
    F(L, 2600, 2330, "0")
    cv(L, "C5", "10u", 2700, 2250, 2314, (2722, 2288, "Left"))
    F(L, 2700, 2250, "VCC")
    F(L, 2700, 2314, "0")
    cv(L, "C6", "10u", 2760, 2250, 2314, (2782, 2288, "Left"))
    F(L, 2760, 2250, "VEE")
    F(L, 2760, 2314, "0")
    cv(L, "C7", "10u", 2820, 2250, 2314, (2842, 2288, "Left"))
    F(L, 2820, 2250, "5V")
    F(L, 2820, 2314, "0")
    T(L, 2400, 2400, "Left", "SUPPLIES: VCC +12 V / VEE -12 V for OPA192; 5 V for TLV3501 and module (1 A)")
    T(L, 2400, 2430, "Left", "C5/C6/C7 10u decoupling at the front-end supply entry")

    # ================= X source
    vsrc(L, "VX", "SINE(0 2 {F_SRC} 0 0 0)", 2200, 150, (2200, 124, "Center"))
    F(L, 2200, 150, "XSRC")
    F(L, 2200, 230, "0")
    T(L, 2200, 276, "Left", "X REF 2 Vpk")
    T(L, 2200, 300, "Left", "20.1 kHz / 90.1 kHz")


# ---------------------------------------------------------------- asc builder
def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2",
        pt="0", at="1"):
    L = ["Version 4", "SHEET 1 4000 2600"]
    # board
    sym(L, "STM32F103VET6_BOARD", 100, 850, "R0", "U_MCU")
    F(L, 820, 1280, "3V3")
    F(L, 820, 1240, "0")
    F(L, 770, 1530, "A2")
    F(L, 770, 1570, "A3")
    T(L, 100, 810, "Left", "STM32F103VET6 GUIDE BOARD (PHYSICAL HEADER NAMES)", 2)
    T(L, 100, 1760, "Left", "USED: B12 CS / B13 SCK / B15 SDIO / C6 IOU / C7 MR / A2,A3 CAPTURE", 1.2)
    T(L, 100, 1788, "Left", "VENDOR DEMO (F103RCT6): SDIO PA5, SCLK PA2, CS PB10, MR PA6, IOU PC3, PWR PC13", 1.2)
    T(L, 100, 1816, "Left", "THIS BUILD: SDIO B15, SCLK B13, CS B12, MR C7, IOU C6, P2-2 PWR = GND (RUN)", 1.2)

    # firmware
    sym(L, "STM32_FW_DPLL", 1150, 300, "R0", "U_FW",
        spiceline=(f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} "
                   f"ASF={{{asf}}} PHI_TRIM={{{pt}}} ASF_TRIM={{{at}}} "
                   "F_SYS=1G T_SPI=5u T_CMP=100n"))
    F(L, 1850, 582, "0")
    T(L, 1150, 270, "Left", "STM32 FIRMWARE MODEL", 1.5)

    # module
    sym(L, "AD9910_MODULE", 1150, 640, "R0", "U_DDS")
    # P2 wires/flags
    nets = {1: "C7", 2: "0", 5: "0", 6: "0", 7: "0", 8: "0", 9: "0",
            11: "C6", 12: "0", 13: "0", 14: "0", 15: "0", 16: "B15",
            20: "B13", 22: "B12", 23: "0"}
    for pin, net in nets.items():
        y = 640 + 95 + 25 * (pin - 1)
        w(L, 1160, y, 1130, y)
        F(L, 1130, y, net)
    # model control -> firmware
    for x in (1250, 1450, 1650):
        w(L, x, 582, x, 610)
    # 5V / OUT
    F(L, 2000, 610, "5V")
    F(L, 2080, 960, "OUT")
    T(L, 2110, 960, "Left", "DDS OUT 0.5 Vpk", 1.2)
    T(L, 1150, 600, "Left", "AD9910 MODULE (NORMAL VERSION, P2 2x13)", 1.5)

    # board-module link table
    T(L, 980, 900, "Left", "P2 CONTROL LINK", 1.5)
    for i, s in enumerate([
        "B12 -> P2-22 CSB", "B13 -> P2-20 SCLK", "B15 -> P2-16 SDIO",
        "C6  -> P2-11 IOUP", "C7  -> P2-1  RESET", "GND -> P2-23..26",
        "P2-2 PWR = 0 (RUN)", "P2-3/4/10/18 NC", "P2-5..9/12..15 = GND",
    ]):
        T(L, 980, 928 + 20 * i, "Left", s, 1.0)

    # discrete front end
    T(L, 2400, 280, "Left", "ANALOG FRONT END - DISCRETE COMPONENTS (BOM BELOW)", 2.5)
    T(L, 2400, 312, "Left", "AD9910 OUT -> x4 -> 8 div; X 2 Vpk -> 8 div; TLV3501 zero-cross -> A2/A3", 1.2)
    front_end(L)

    # BOM
    T(L, 100, 1880, "Left", "FRONT-END BOM", 2)
    bom = [
        "R1 50 1%    R2 1M 1%    C1 15p C0G    R3 10M 1%",
        "R4 50 1%    R5 100 1%   C2 1n C0G     R6 1M 1%",
        "R7 1k 0.1%  R8 3k 0.1%  C4 15p C0G    R11 50 1%  R12 1M 1%",
        "R16 10k 1%  R17 10k 1%  R18 10k 1%    R19 10k 1%  C12 10u  C13 10u",
        "R14 10k 1%  R20 20k 1%  R21 10k 1%    R22 10k 1%  C15 10u  C16 10u",
        "R23 10k 1%  R24 10k 1%  R25 10k 1%    R26 20k 1%",
        "U1 U2 U3 OPA192 (10 MHz, 20 V/us);  U4 U6 TLV3501 (6 mV, 4.5 ns)",
        "C5 C6 C7 10u supply decoupling;  module 5 V 1 A;  VCC/VEE +/-12 V",
    ]
    for i, s in enumerate(bom):
        T(L, 100, 1916 + 24 * i, "Left", s, 1.2)

    # directives
    dirs = [
        ".lib req2_dds.lib",
        ".lib UniversalOpAmp2.lib",
        f".param F_SRC={f_src} F_DDS={f_dds} PHASE_CMD={phase} ASF={asf}",
        ".param F_LOOP=1k ZETA=0.707",
        ".param KP={2*ZETA*F_LOOP} KI={2*pi*F_LOOP*F_LOOP}",
        ".tran 0 5m 4m 100n",
        ".options plotwinsize=0",
        ".save V(X) V(Y) V(A2) V(A3)",
        ".four {F_DDS} V(Y)",
        ".meas TRAN VXPP PP V(X) FROM 0 TO 1m",
        ".meas TRAN VYPP PP V(Y) FROM 0 TO 1m",
    ]
    for i, d in enumerate(dirs):
        directive(L, 100, 2260 + 24 * i, d)

    T(L, 100, 120, "Left", f"2026F REAL LOOP {case} - NORMAL AD9910 + DISCRETE FRONT END", 3)
    T(L, 100, 155, "Left", "Module P2 2x13; front end drawn as standard R/C/OPA192/TLV3501 circuit", 1.5)
    return "\n".join(L) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_MODULE.asy").write_text(module_symbol(), encoding="utf-8")
    (OUT / "STM32_FW_DPLL.asy").write_text(fw_symbol(), encoding="utf-8")
    (OUT / "TLV3501.asy").write_text(tlv_symbol(), encoding="utf-8")
    update_lib()
    cases = [
        ("A2", "20.1k", "20.1k", "pi/2", "1", "0.004328", "1.00292", "board_a2.asc"),
        ("A3", "20.1k", "40.2k", "0", "1", "0.008657", "1.00356", "board_a3.asc"),
        ("A4-0.25", "90.1k", "90.1k", "0", "0.25", "0.019303", "1.00701", "board_a4_025.asc"),
        ("A4-0.50", "90.1k", "90.1k", "0", "0.5", "0.019303", "1.00701", "board_a4_05.asc"),
        ("A4-0.75", "90.1k", "90.1k", "0", "0.75", "0.019303", "1.00701", "board_a4_075.asc"),
        ("A4-1.00", "90.1k", "90.1k", "0", "1", "0.019303", "1.00701", "board_a4_1.asc"),
    ]
    for case, fs, fd, ph, asf, pt, at, fn in cases:
        (OUT / fn).write_text(asc(fs, fd, ph, asf, case, pt, at), encoding="utf-8")
    print("wrote discrete front-end schematics + normal-version module")


if __name__ == "__main__":
    main()
