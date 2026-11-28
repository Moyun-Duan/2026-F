#!/usr/bin/env python3
"""Spacious 2026F schematic: normal AD9910 module + discrete front end."""
from __future__ import annotations
from pathlib import Path
import build_board_discrete as base

OUT = base.OUT
HIDE0 = base.HIDE0
HIDE3 = base.HIDE3
FS = 1.5
P2 = base.P2
P2_PIN_NAME = base.P2_PIN_NAME
P2_ORDER = base.P2_ORDER


def module_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 1200 1000",
         "TEXT 600 30 Center 2.5 AD9910 1GSPS DDS MODULE (NORMAL VERSION)"]
    for cx, cy in ((22, 22), (1178, 22), (22, 978), (1178, 978)):
        L.append(f"CIRCLE Normal {cx-9} {cy-9} {cx+9} {cy+9}")
    L += ["RECTANGLE Normal 20 50 620 960",
          "TEXT 320 72 Center 1.5 P2 2x13 CONTROL HEADER (PCB BOTTOM EDGE)",
          "TEXT 320 95 Center 1.0 * = WIRED   G = TIED TO GND   - = NC"]
    for pin, name, kind in P2:
        y = 120 + 31 * (pin - 1)
        L.append(f"CIRCLE Normal 53 {y-7} 67 {y+7}")
        L.append(f"TEXT 78 {y+5} Left 1.1 {pin}")
        L.append(f"TEXT 108 {y+5} Left 1.5 {name}")
        mark = {"wire": "*", "tie": "G", "nc": "-", "gnd": "G"}[kind]
        L.append(f"TEXT 600 {y+5} Right 1.2 {mark}")
        if pin in P2_PIN_NAME:
            L.append(f"LINE Normal 46 {y} 10 {y}")
            L.append(f"PIN 10 {y} NONE 0")
            L.append(f"PINATTR PinName {P2_PIN_NAME[pin]}")
            L.append(f"PINATTR SpiceOrder {P2_ORDER[pin]}")
    L += ["TEXT 320 945 Center 1.1 P2-2 = EXT_PWR_DWN (0 = RUN)   |   MODULE 5 V / 1 A"]
    L += ["TEXT 850 60 Center 1.2 MODEL CONTROL (NOT CONNECTORS)"]
    for name, x, order in (("FTWD", 700, 4), ("POWD", 850, 5), ("ASFD", 1000, 6)):
        L += [f"LINE Normal {x} 0 {x} -30", f"PIN {x} -30 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 90 Center 1.5 {name}"]
    L += ["LINE Normal 1180 0 1180 -30", "PIN 1180 -30 NONE 0",
          "PINATTR PinName 5V", "PINATTR SpiceOrder 1",
          "TEXT 1170 90 Right 1.5 5V"]
    L += ["RECTANGLE Normal 680 120 980 260",
          "TEXT 830 146 Center 1.5 J1 KLD-0202-B / JP1 POWER",
          "TEXT 830 174 Center 1.3 5 V DC INPUT, 1 A",
          "TEXT 830 202 Center 1.3 D1 SS24 / F1 FUSE / D2 LED",
          "TEXT 830 230 Center 1.3 U1-U3 AX1117: 1V8, 3V3, 1V8"]
    L += ["RECTANGLE Normal 1020 120 1160 200",
          "TEXT 1090 146 Center 1.3 P1 SYNC 5P",
          "TEXT 1090 174 Center 1.1 (NC)",
          "RECTANGLE Normal 1020 220 1160 320",
          "TEXT 1090 246 Center 1.3 J2 40M SMA",
          "TEXT 1090 274 Center 1.1 40 MHz x25 = 1 GSPS",
          "TEXT 1090 300 Center 1.1 (NC)"]
    L += ["RECTANGLE Normal 680 300 980 500",
          "TEXT 830 328 Center 1.5 AD9910 + 40 MHz TCXO",
          "TEXT 830 358 Center 1.2 32b FTW / 16b POW / 14b ASF",
          "TEXT 830 386 Center 1.2 CFR3: 40 MHz x25",
          "TEXT 830 414 Center 1.2 SYNC_IN/OUT, PLL_LOCK, RAM",
          "TEXT 830 442 Center 1.2 100R series on P2/P3",
          "TEXT 830 470 Center 1.2 DGND plane"]
    L += ["RECTANGLE Normal 1020 350 1160 520",
          "TEXT 1090 376 Center 1.3 J3 OUT SMA",
          "TEXT 1090 404 Center 1.1 0.5 Vpk",
          "TEXT 1090 452 Center 1.3 J4 /IOUT SMA",
          "TEXT 1090 480 Center 1.1 (NC)",
          "LINE Normal 1200 430 1230 430", "PIN 1230 430 NONE 0",
          "PINATTR PinName OUT", "PINATTR SpiceOrder 3",
          "TEXT 1192 416 Right 1.5 OUT"]
    L += ["RECTANGLE Normal 680 540 980 660",
          "TEXT 830 566 Center 1.3 U1-U3 AX1117 + L1-L3",
          "TEXT 830 594 Center 1.2 AVDD-1V8 / AVDD-3V3",
          "TEXT 830 622 Center 1.2 DVDD-1V8 / DVDD-3V3",
          "RECTANGLE Normal 680 700 980 900",
          "TEXT 830 726 Center 1.3 P3 2x10 PARALLEL (NC)",
          "TEXT 830 754 Center 1.2 D0-D15, F1/F2",
          "TEXT 830 782 Center 1.2 PDCLK, TXENABLE",
          "TEXT 830 810 Center 1.2 100R series",
          "TEXT 830 860 Center 1.2 DGND"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel AD9910_MODULE",
          "SYMATTR Description AD9910 normal-version module, P2 2x13"]
    return "\n".join(L) + "\n"


def fw_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 1200 250",
         "TEXT 600 24 Center 2 STM32 FW DPLL",
         "TEXT 600 48 Center 1.2 REAL FEEDBACK + PHI_CHAIN + TRIMS"]
    text = [
        "PHI_REF = integral(2*pi*F_DDS) + PHASE_CMD",
        "PHI_DDS = integral(2*pi*FTWD)",
        "err = delay(PHI_REF) - delay(PHI_DDS) + PHI_CHAIN + PHI_TRIM",
        "FTW = F_DDS + KP*err + KI*integral(err);   POW = 0",
        "ASF = ASF_CMD * ASF_TRIM",
        "FTW 32b / POW 16b / ASF 14b;  SPI 5us;  capture 100ns",
        "PHI_CHAIN = atan(F/1.59M) + atan(F/2.5M) + 2*atan(F/10M)",
    ]
    for i, s in enumerate(text):
        L.append(f"TEXT 22 {78 + i * 20} Left 1.2 {s}")
    for name, x, order in (("FTWD", 700, 1), ("POWD", 850, 2),
                           ("ASFD", 1000, 3), ("GND", 1100, 4)):
        L += [f"LINE Normal {x} 282 {x} 250", f"PIN {x} 282 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 238 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32_FW_DPLL",
          "SYMATTR Description real chain-phase compensated firmware"]
    return "\n".join(L) + "\n"


def opa_symbol() -> str:
    return """Version 4
SymbolType CELL
RECTANGLE Normal -60 -80 60 80
LINE Normal -90 32 -60 32
LINE Normal -90 -32 -60 -32
LINE Normal 0 -110 0 -80
LINE Normal 0 80 0 110
LINE Normal 60 0 90 0
PIN 90 0 NONE 0
PINATTR PinName OUT
PINATTR SpiceOrder 1
PIN 0 110 NONE 0
PINATTR PinName V-
PINATTR SpiceOrder 2
PIN -90 32 NONE 0
PINATTR PinName IN+
PINATTR SpiceOrder 3
PIN -90 -32 NONE 0
PINATTR PinName IN-
PINATTR SpiceOrder 4
PIN 0 -110 NONE 0
PINATTR PinName V+
PINATTR SpiceOrder 5
TEXT -52 38 Left 1.5 +
TEXT -52 -26 Left 1.5 -
TEXT 0 0 Center 1.2 OPA192
SYMATTR Prefix X
SYMATTR SpiceModel OPA5
SYMATTR Description OPA192, 5 pins, 10 MHz / 20 V/us
"""


def tlv_symbol() -> str:
    return """Version 4
SymbolType CELL
RECTANGLE Normal -60 -80 60 80
LINE Normal -90 32 -60 32
LINE Normal -90 -32 -60 -32
LINE Normal 0 -110 0 -80
LINE Normal 0 80 0 110
LINE Normal 60 0 90 0
LINE Normal 40 80 40 110
PIN 90 0 NONE 0
PINATTR PinName OUT
PINATTR SpiceOrder 1
PIN 0 110 NONE 0
PINATTR PinName V-
PINATTR SpiceOrder 2
PIN -90 32 NONE 0
PINATTR PinName IN+
PINATTR SpiceOrder 3
PIN -90 -32 NONE 0
PINATTR PinName IN-
PINATTR SpiceOrder 4
PIN 0 -110 NONE 0
PINATTR PinName V+
PINATTR SpiceOrder 5
PIN 40 110 NONE 0
PINATTR PinName SHDN
PINATTR SpiceOrder 6
TEXT -52 38 Left 1.5 +
TEXT -52 -26 Left 1.5 -
TEXT 0 0 Center 1.2 TLV3501
SYMATTR Prefix X
SYMATTR SpiceModel CMP6_REAL
SYMATTR Description TLV3501, 6 mV offset, 4.5 ns delay
"""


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
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def rv(L, ref, val, x, y1, y2, lab):
    sym(L, "res", x - 16, y1 - 16, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def ch(L, ref, val, x1, y, x2, lab):
    sym(L, "cap", x2, y - 16, "R90", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def cv(L, ref, val, x, y1, y2, lab):
    assert y2 - y1 == 64, (ref, y1, y2)
    sym(L, "cap", x - 16, y1, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def opa(L, ref, xin, yin, lab):
    sym(L, "OPA192", xin + 90, yin - 32, "R0", ref)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.5 {ref}")


def cmp_(L, ref, xin, yin, lab):
    sym(L, "TLV3501", xin + 90, yin - 32, "R0", ref)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} 1.5 {ref}")


def vsrc(L, ref, val, x, ytop, lab):
    sym(L, "voltage", x, ytop - 16, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {lab[3]}")


def w(L, *pts):
    for i in range(0, len(pts) - 2, 2):
        L.append(f"WIRE {pts[i]} {pts[i+1]} {pts[i+2]} {pts[i+3]}")


def F(L, x, y, net):
    L.append(f"FLAG {x} {y} {net}")


def T(L, x, y, align, s, size=1.3):
    L.append(f"TEXT {x} {y} {align} {size} {s}")


def directive(L, x, y, s):
    L.append(f"TEXT {x} {y} Left 1.5 !{s}")


def supply_stub(L, x, y, up, net):
    if up:
        w(L, x, y, x, y - 30)
        w(L, x, y - 30, x - 40, y - 30)
        F(L, x - 40, y - 30, net)
    else:
        w(L, x, y, x, y + 30)
        w(L, x, y + 30, x + 40, y + 30)
        F(L, x + 40, y + 30, net)


def front_end(L):
    # X INPUT + BUFFER
    F(L, 3000, 500, "XSRC")
    rh(L, "R1", "50", 3000, 500, 3080, (3040, 455, "Center"))
    w(L, 3080, 500, 3160, 500)
    w(L, 3160, 500, 3280, 500)
    w(L, 3280, 500, 3400, 500)
    w(L, 3400, 500, 3560, 500)
    F(L, 3080, 500, "X")
    T(L, 3000, 590, "Left", "X_SCOPE (CH1)", 1.3)
    rv(L, "R2", "1Meg", 3160, 500, 580, (3160, 612, "Center"))
    F(L, 3160, 580, "0")
    cv(L, "C1", "15p", 3280, 500, 564, (3280, 590, "Center"))
    F(L, 3280, 564, "0")
    rv(L, "R3", "10Meg", 3400, 500, 580, (3400, 612, "Center"))
    F(L, 3400, 580, "0")
    opa(L, "U1", 3560, 500, (3598, 445, "Left"))
    w(L, 3560, 436, 3520, 436)
    F(L, 3520, 436, "XBUF")
    F(L, 3740, 468, "XBUF")
    supply_stub(L, 3650, 358, True, "VCC")
    supply_stub(L, 3650, 578, False, "VEE")
    T(L, 3000, 660, "Left", "X_SCOPE load: R2 1Meg // C1 15p // R3 10Meg; U1 buffers XBUF for the zero-cross", 1.3)

    # Y: DDS x4 + BUFFER
    F(L, 3000, 1200, "OUT")
    rh(L, "R4", "50", 3000, 1200, 3080, (3040, 1155, "Center"))
    rh(L, "R5", "100", 3080, 1200, 3160, (3120, 1155, "Center"))
    w(L, 3160, 1200, 3240, 1200)
    w(L, 3240, 1200, 3360, 1200)
    w(L, 3360, 1200, 3520, 1200)
    cv(L, "C2", "1n", 3240, 1200, 1264, (3240, 1300, "Center"))
    F(L, 3240, 1264, "0")
    rv(L, "R6", "1Meg", 3360, 1200, 1280, (3405, 1240, "Left"))
    F(L, 3360, 1280, "0")
    opa(L, "U2", 3520, 1200, (3558, 1145, "Left"))
    w(L, 3520, 1136, 3480, 1136)
    F(L, 3480, 1136, "FB")
    supply_stub(L, 3610, 1058, True, "VCC")
    supply_stub(L, 3610, 1278, False, "VEE")
    w(L, 3700, 1168, 3760, 1168)
    w(L, 3700, 1168, 3860, 1168)
    w(L, 3760, 1168, 3760, 1210)
    rv(L, "R8", "3k", 3760, 1210, 1290, (3805, 1250, "Left"))
    rv(L, "R7", "1k", 3760, 1290, 1370, (3805, 1330, "Left"))
    w(L, 3760, 1290, 3720, 1290)
    F(L, 3720, 1290, "FB")
    F(L, 3760, 1370, "0")
    # U5 ADG409BNZ: S1=BUF, S2=DDSG, D=SEL -> U3; A0=MODE, EN=+5 V, A1=GND
    sym(L, "ADG409_SPDT", 3400, 1350, "R0", "U5")
    w(L, 3512, 1350, 3480, 1350)
    w(L, 3480, 1350, 3480, 1750)
    w(L, 3480, 1750, 3200, 1750)
    w(L, 3200, 1750, 3200, 1620)
    w(L, 3288, 1414, 3248, 1414)
    F(L, 3248, 1414, "XBUF")
    w(L, 3288, 1350, 3248, 1350)
    F(L, 3248, 1350, "DDSG")
    w(L, 3288, 1286, 3248, 1286)
    F(L, 3248, 1286, "MODE")
    w(L, 3352, 1238, 3352, 1208)
    F(L, 3352, 1208, "5V")
    w(L, 3448, 1238, 3448, 1208)
    F(L, 3448, 1208, "VCC")
    w(L, 3352, 1462, 3352, 1492)
    F(L, 3352, 1492, "VEE")
    w(L, 3448, 1462, 3448, 1492)
    F(L, 3448, 1492, "0")
    w(L, 3700, 1168, 3700, 1200)
    F(L, 3700, 1200, "DDSG")
    opa(L, "U3", 3200, 1620, (3240, 1565, "Left"))
    w(L, 3200, 1556, 3160, 1556)
    F(L, 3160, 1556, "YBUF")
    supply_stub(L, 3290, 1478, True, "VCC")
    supply_stub(L, 3290, 1698, False, "VEE")
    rh(L, "R11", "50", 3380, 1588, 3460, (3420, 1540, "Center"))
    w(L, 3380, 1588, 3380, 1630)
    w(L, 3380, 1630, 3410, 1630)
    F(L, 3410, 1630, "YBUF")
    F(L, 3460, 1588, "Y")
    w(L, 3460, 1588, 3520, 1588)
    w(L, 3520, 1588, 3580, 1588)
    rv(L, "R12", "1Meg", 3520, 1588, 1668, (3520, 1540, "Center"))
    F(L, 3520, 1668, "0")
    cv(L, "C4", "15p", 3580, 1588, 1652, (3580, 1540, "Center"))
    F(L, 3580, 1652, "0")
    T(L, 3460, 1710, "Left", "Y_SCOPE (CH2)", 1.3)
    T(L, 2400, 1300, "Left", "Y: DDS 0.5 Vpk -> R4/R5 -> C2/R6 -> U2 x4 -> U5 -> U3 -> Y", 1.3)
    T(L, 2400, 1330, "Left", "ASF 0.25..1 -> Ypp 2/4/6/8 div; MODE: 0=BUF, 1=DDSG", 1.3)

    # X ZERO CROSS
    F(L, 3000, 1900, "XBUF")
    ch(L, "C12", "10u", 3000, 1900, 3064, (3032, 1855, "Center"))
    rh(L, "R16", "10k", 3064, 1900, 3144, (3104, 1855, "Center"))
    w(L, 3144, 1900, 3144, 1932)
    w(L, 3144, 1932, 3200, 1932)
    rv(L, "R17", "10k", 3144, 1932, 2012, (3105, 1972, "Right"))
    w(L, 3144, 2012, 3144, 2040)
    w(L, 3144, 2040, 3104, 2040)
    F(L, 3104, 2040, "CMPN")
    cmp_(L, "U4", 3200, 1932, (3238, 1877, "Left"))
    w(L, 3200, 1868, 3200, 1830)
    w(L, 3200, 1830, 3000, 1830)
    F(L, 3000, 1830, "CMPN")
    supply_stub(L, 3290, 1790, True, "5V")
    w(L, 3290, 2010, 3330, 2010)
    w(L, 3310, 2010, 3310, 2040)
    w(L, 3310, 2040, 3340, 2040)
    F(L, 3340, 2040, "0")
    rh(L, "R14", "10k", 3380, 1900, 3460, (3420, 1855, "Center"))
    w(L, 3460, 1900, 3500, 1900)
    F(L, 3500, 1900, "A2")
    T(L, 3500, 1855, "Left", "A2 -> MCU", 1.3)
    rv(L, "R20", "20k", 3460, 1900, 1980, (3505, 1940, "Left"))
    F(L, 3460, 1980, "0")
    rv(L, "R18", "10k", 3050, 2100, 2180, (3095, 2140, "Left"))
    w(L, 3050, 2100, 3050, 2070)
    w(L, 3050, 2070, 2995, 2070)
    F(L, 2995, 2070, "5V")
    rv(L, "R19", "10k", 3050, 2180, 2260, (3095, 2220, "Left"))
    F(L, 3050, 2260, "0")
    cv(L, "C13", "10u", 3220, 2180, 2244, (3265, 2212, "Left"))
    F(L, 3220, 2244, "0")
    w(L, 3050, 2180, 3220, 2180)
    w(L, 3050, 2180, 3010, 2180)
    F(L, 3010, 2180, "CMPN")
    T(L, 3000, 2280, "Left", "X zero-cross: C12 10u, R16/R17 10k, CMPN = 2.5 V from R18/R19, TLV3501 U4", 1.3)
    T(L, 3000, 2310, "Left", "R14 10k / R20 20k converts 0-5 V to 0-3.3 V for the STM32 capture pin", 1.3)

    # Y ZERO CROSS
    F(L, 3000, 2600, "Y")
    ch(L, "C15", "10u", 3000, 2600, 3064, (3032, 2555, "Center"))
    rh(L, "R21", "10k", 3064, 2600, 3144, (3104, 2555, "Center"))
    w(L, 3144, 2600, 3144, 2632)
    w(L, 3144, 2632, 3200, 2632)
    rv(L, "R22", "10k", 3144, 2632, 2712, (3105, 2672, "Right"))
    w(L, 3144, 2712, 3144, 2740)
    w(L, 3144, 2740, 3104, 2740)
    F(L, 3104, 2740, "CMPN2")
    cmp_(L, "U6", 3200, 2632, (3238, 2577, "Left"))
    w(L, 3200, 2568, 3200, 2530)
    w(L, 3200, 2530, 3000, 2530)
    F(L, 3000, 2530, "CMPN2")
    supply_stub(L, 3290, 2490, True, "5V")
    w(L, 3290, 2710, 3330, 2710)
    w(L, 3310, 2710, 3310, 2740)
    w(L, 3310, 2740, 3340, 2740)
    F(L, 3340, 2740, "0")
    rh(L, "R25", "10k", 3380, 2600, 3460, (3420, 2555, "Center"))
    w(L, 3460, 2600, 3500, 2600)
    F(L, 3500, 2600, "A3")
    T(L, 3500, 2555, "Left", "A3 -> MCU", 1.3)
    rv(L, "R26", "20k", 3460, 2600, 2680, (3505, 2640, "Left"))
    F(L, 3460, 2680, "0")
    rv(L, "R23", "10k", 3050, 2800, 2880, (3095, 2840, "Left"))
    w(L, 3050, 2800, 3050, 2770)
    w(L, 3050, 2770, 2995, 2770)
    F(L, 2995, 2770, "5V")
    rv(L, "R24", "10k", 3050, 2880, 2960, (3095, 2920, "Left"))
    F(L, 3050, 2960, "0")
    cv(L, "C16", "10u", 3220, 2880, 2944, (3265, 2912, "Left"))
    F(L, 3220, 2944, "0")
    w(L, 3050, 2880, 3220, 2880)
    w(L, 3050, 2880, 3010, 2880)
    F(L, 3010, 2880, "CMPN2")
    T(L, 3000, 3060, "Left", "Y zero-cross: C15 10u, R21/R22 10k, CMPN2 = 2.5 V from R23/R24, TLV3501 U6", 1.3)

    # SUPPLIES
    vsrc(L, "V12", "12", 500, 2600, (500, 2535, "Center", "+12 V"))
    supply_stub(L, 500, 2600, True, "VCC")
    supply_stub(L, 500, 2680, False, "0")
    vsrc(L, "VEE", "-12", 600, 2600, (600, 2535, "Center", "-12 V"))
    supply_stub(L, 600, 2600, True, "VEE")
    supply_stub(L, 600, 2680, False, "0")
    vsrc(L, "V5", "5", 700, 2600, (700, 2535, "Center", "+5 V"))
    supply_stub(L, 700, 2600, True, "5V")
    supply_stub(L, 700, 2680, False, "0")
    cv(L, "C5", "10u", 800, 2600, 2664, (800, 2700, "Center"))
    supply_stub(L, 800, 2600, True, "VCC")
    supply_stub(L, 800, 2664, False, "0")
    cv(L, "C6", "10u", 860, 2600, 2664, (860, 2700, "Center"))
    supply_stub(L, 860, 2600, True, "VEE")
    supply_stub(L, 860, 2664, False, "0")
    cv(L, "C7", "10u", 920, 2600, 2664, (920, 2700, "Center"))
    supply_stub(L, 920, 2600, True, "5V")
    supply_stub(L, 920, 2664, False, "0")
    vsrc(L, "VMODE", "{3.3*MODE}", 1000, 2600, (1000, 2535, "Center", "MODE 3.3"))
    F(L, 1000, 2600, "MODE")
    F(L, 1000, 2680, "0")
    rv(L, "R15", "100k", 1100, 2600, 2680, (1125, 2640, "Left"))
    F(L, 1100, 2600, "MODE")
    F(L, 1100, 2680, "0")
    T(L, 500, 2760, "Left", "SUPPLIES: VCC +12 V / VEE -12 V for U1-U3; 5 V for U4/U6 and the module (1 A)", 1.3)
    T(L, 500, 2792, "Left", "C5/C6/C7 10u at the front-end supply entry; common ground with the STM32 board", 1.3)

    # X SOURCE
    vsrc(L, "VX", "SINE(0 2 {F_SRC} 0 0 0)", 2800, 450, (2800, 390, "Center", "2 Vpk"))
    w(L, 2800, 450, 2800, 420)
    w(L, 2800, 420, 2770, 420)
    F(L, 2770, 420, "XSRC")
    w(L, 2800, 530, 2800, 560)
    w(L, 2800, 560, 2830, 560)
    F(L, 2830, 560, "0")
    T(L, 2800, 600, "Center", "X REF 20.1k / 90.1k", 1.3)
def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2",
        pt="0", at="1"):
    L = ["Version 4", "SHEET 1 5200 3600"]
    sym(L, "STM32F103VET6_BOARD", 100, 700, "R0", "U_MCU")
    F(L, 820, 1090, "0")
    T(L, 100, 1605, "Left", "USED: B12 CS / B13 SCK / B15 SDIO / C6 IOU / C7 MR / A2,A3 CAPTURE", 1.3)
    T(L, 100, 1635, "Left", "VENDOR DEMO (F103RCT6): SDIO PA5, SCLK PA2, CS PB10, MR PA6, IOU PC3, PWR PC13", 1.3)
    T(L, 100, 1665, "Left", "THIS BUILD: SDIO B15, SCLK B13, CS B12, MR C7, IOU C6, P2-2 PWR = GND (RUN)", 1.3)

    sym(L, "STM32_FW_DPLL", 1400, 300, "R0", "U_FW",
        spiceline=(f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} "
                   f"ASF={{{asf}}} PHI_TRIM={{{pt}}} ASF_TRIM={{{at}}} "
                   "F_SYS=1G T_SPI=5u T_CMP=100n"))
    F(L, 2500, 582, "0")
    T(L, 1400, 270, "Left", "STM32 FIRMWARE MODEL", 1.5)

    sym(L, "AD9910_MODULE", 1400, 650, "R0", "U_DDS")
    nets = {1: "C7", 2: "0", 5: "0", 6: "0", 7: "0", 8: "0", 9: "0",
            11: "C6", 12: "0", 13: "0", 14: "0", 15: "0", 16: "B15",
            20: "B13", 22: "B12", 23: "0"}
    for pin, net in nets.items():
        y = 650 + 120 + 31 * (pin - 1)
        w(L, 1410, y, 1300, y)
        F(L, 1300, y, net)
    for x in (2100, 2250, 2400):
        w(L, x, 582, x, 620)
    w(L, 2580, 620, 2580, 590)
    w(L, 2580, 590, 2550, 590)
    F(L, 2550, 590, "5V")
    F(L, 2630, 1080, "OUT")
    T(L, 2660, 1040, "Left", "DDS OUT 0.5 Vpk", 1.3)

    T(L, 1000, 740, "Left", "P2 CONTROL LINK", 1.5)
    for i, s in enumerate([
        "B12 -> P2-22 CSB", "B13 -> P2-20 SCLK", "B15 -> P2-16 SDIO",
        "C6  -> P2-11 IOUP", "C7  -> P2-1  RESET", "GND -> P2-23..26",
        "P2-2 PWR = 0 (RUN)", "P2-3/4/10/18 NC", "P2-5..9/12..15 = GND",
        "A2/A3 <- U4/U6 (MCU capture)",
    ]):
        T(L, 1000, 772 + 22 * i, "Left", s, 1.1)

    T(L, 3000, 140, "Left", "ANALOG FRONT END - DISCRETE COMPONENTS", 3)
    T(L, 3000, 182, "Left", "standard R/C/OPA192/TLV3501 circuit; BOM at lower left", 1.5)
    front_end(L)

    T(L, 100, 1700, "Left", "FRONT-END BOM", 2)
    bom = [
        "R1 50 1%    R2 1Meg 1%   C1 15p C0G    R3 10Meg 1%",
        "R4 50 1%    R5 100 1%    C2 1n C0G     R6 1Meg 1%",
        "R7 1k 0.1%  R8 3k 0.1%   C4 15p C0G    R11 50 1%   R12 1Meg 1%",
        "R16 10k 1%  R17 10k 1%   R18 10k 1%    R19 10k 1%  C12 10u  C13 10u",
        "R14 10k 1%  R20 20k 1%   R21 10k 1%    R22 10k 1%  C15 10u  C16 10u",
        "R23 10k 1%  R24 10k 1%   R25 10k 1%    R26 20k 1%",
        "U1 U2 U3 OPA192 (10 MHz, 20 V/us);  U4 U6 TLV3501 (6 mV, 4.5 ns)",
        "C5 C6 C7 10u supply decoupling;  module 5 V 1 A;  VCC/VEE +/-12 V",
    ]
    for i, s in enumerate(bom):
        T(L, 100, 1740 + 28 * i, "Left", s, 1.3)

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
        directive(L, 100, 2300 + 34 * i, d)

    T(L, 100, 100, "Left", f"2026F REAL LOOP {case} - NORMAL AD9910 + DISCRETE FRONT END", 3)
    T(L, 100, 200, "Left", "All front-end parts are drawn explicitly; module is the delivered normal version", 1.5)
    return "\n".join(L) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_MODULE.asy").write_text(module_symbol(), encoding="utf-8")
    (OUT / "STM32_FW_DPLL.asy").write_text(fw_symbol(), encoding="utf-8")
    (OUT / "OPA192.asy").write_text(opa_symbol(), encoding="utf-8")
    (OUT / "TLV3501.asy").write_text(tlv_symbol(), encoding="utf-8")
    base.update_lib()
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
    print("wrote spacious discrete front-end schematics")


if __name__ == "__main__":
    main()
