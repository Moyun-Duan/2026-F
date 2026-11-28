#!/usr/bin/env python3
"""2026F three-board LTspice project.

Boards
  POWER : 12 V DC in -> +12 V (pass), +5 V/2 A (LM2596-ADJ), -12 V (MC34063)
  X     : X input buffer + X zero-cross comparator -> A2
  Y     : AD9910 module + x4 + U5 ADG409 + U3 buffer + Y zero-cross -> A3

The analog blocks are the validated req2_dds front end, split and translated;
the module stays the delivered normal-version P2 2x13 package.  Board-to-board
links are net labels at the connector pins (NET MAP in each drawing).
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "three_board"
SRC = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"
PY = ROOT / "2026F" / "sim" / "python"
sys.path.insert(0, str(PY))

import build_board_v2 as v2  # noqa: E402
import build_board_discrete as base  # noqa: E402

HIDE0 = base.HIDE0
HIDE3 = base.HIDE3
FS = 1.5


# ---------------------------------------------------------------- symbols
def conn_symbol(name: str, w: int, h: int, pins: list[tuple[int, str]], title: str) -> str:
    L = ["Version 4", "SymbolType CELL", f"RECTANGLE Normal 0 0 {w} {h}",
         f"TEXT {w//2} 20 Center 1.1 {title}"]
    for i, (y, label) in enumerate(pins):
        L += [f"TEXT {w-24} {y+5} Right 1.1 {label}",
              f"LINE Normal {w-20} {y} {w} {y}",
              f"PIN {w} {y} NONE 0",
              f"PINATTR PinName {label}",
              f"PINATTR SpiceOrder {i+1}"]
    L += [f"SYMATTR Prefix X", f"SYMATTR SpiceModel {name}",
          f"SYMATTR Description 2026F board connector {title}",
          "WINDOW 0 0 -20 Left 1.6", "WINDOW 3 0 -40 Left 1.2"]
    return "\n".join(L) + "\n"


def bnc_symbol() -> str:
    return """Version 4
SymbolType CELL
RECTANGLE Normal 0 0 100 100
CIRCLE Normal 20 20 80 80
CIRCLE Normal 44 44 56 56
LINE Normal 80 50 120 50
LINE Normal 80 100 120 100
TEXT 50 12 Center 1.1 BNC
TEXT 8 62 Left 1.0 SIG
TEXT 58 92 Right 1.0 GND
PIN 120 50 NONE 0
PINATTR PinName SIG
PINATTR SpiceOrder 1
PIN 120 100 NONE 0
PINATTR PinName GND
PINATTR SpiceOrder 2
SYMATTR Prefix X
SYMATTR SpiceModel BNC
SYMATTR Description 2026F BNC/SMA coax connector (signal + shell)
WINDOW 0 0 -20 Left 1.6
WINDOW 3 0 -40 Left 1.2
"""


def pwr_block_symbol() -> str:
    L = ["Version 4", "SymbolType CELL", "RECTANGLE Normal 0 0 360 240",
         "TEXT 180 30 Center 1.6 POWER BOARD",
         "TEXT 180 58 Center 1.0 LM2596 +5 V / MC34063 -12 V",
         "TEXT 180 82 Center 1.0 see power_board.asc"]
    for y, name in ((60, "VCC +12"), (120, "VEE -12"), (180, "5V"), (240, "GND")):
        L += [f"TEXT 340 {y-10} Right 1.1 {name}",
              f"PIN 360 {y} NONE 0",
              f"PINATTR PinName {name.split()[0]}",
              f"PINATTR SpiceOrder {y//60}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel PWR_BLOCK",
          "SYMATTR Description ideal rail block for the system simulation",
          "WINDOW 0 0 -20 Left 1.6", "WINDOW 3 0 -40 Left 1.2"]
    return "\n".join(L) + "\n"


def lm2596_symbol() -> str:
    return """Version 4
SymbolType CELL
RECTANGLE Normal 0 0 300 260
TEXT 150 40 Center 1.6 LM2596-ADJ
TEXT 150 70 Center 1.0 AVERAGE MODEL
TEXT 10 66 Left 1.2 VIN
TEXT 290 46 Right 1.2 SW
TEXT 290 146 Right 1.2 FB
TEXT 100 246 Left 1.2 GND
TEXT 200 246 Left 1.2 ON/OFF
LINE Normal 0 60 0 60
PIN 0 60 NONE 0
PINATTR PinName VIN
PINATTR SpiceOrder 1
LINE Normal 300 60 300 60
PIN 300 60 NONE 0
PINATTR PinName SW
PINATTR SpiceOrder 2
LINE Normal 300 140 300 140
PIN 300 140 NONE 0
PINATTR PinName FB
PINATTR SpiceOrder 3
PIN 100 260 NONE 0
PINATTR PinName GND
PINATTR SpiceOrder 4
PIN 200 260 NONE 0
PINATTR PinName ONOFF
PINATTR SpiceOrder 5
SYMATTR Prefix X
SYMATTR SpiceModel LM2596_AVG
SYMATTR Description LM2596-ADJ large-signal average switch model
WINDOW 0 0 -20 Left 1.6
WINDOW 3 0 -40 Left 1.2
"""


def mc34063_symbol() -> str:
    return """Version 4
SymbolType CELL
RECTANGLE Normal 0 0 300 300
TEXT 150 40 Center 1.6 MC34063
TEXT 150 70 Center 1.0 INVERTING / AVERAGE
TEXT 10 66 Left 1.2 VIN
TEXT 290 46 Right 1.2 SW
TEXT 290 146 Right 1.2 FB
TEXT 100 286 Left 1.2 VEE (IC GND)
TEXT 200 286 Left 1.2 CT
PIN 0 60 NONE 0
PINATTR PinName VIN
PINATTR SpiceOrder 1
PIN 300 60 NONE 0
PINATTR PinName SW
PINATTR SpiceOrder 2
PIN 300 140 NONE 0
PINATTR PinName FB
PINATTR SpiceOrder 3
PIN 100 300 NONE 0
PINATTR PinName VEE
PINATTR SpiceOrder 4
PIN 200 300 NONE 0
PINATTR PinName CT
PINATTR SpiceOrder 5
PIN 300 300 NONE 0
PINATTR PinName LX
PINATTR SpiceOrder 6
TEXT 300 286 Right 1.2 LX
SYMATTR Prefix X
SYMATTR SpiceModel MC34063_INV_AVG
SYMATTR Description MC34063 inverting converter, averaged switch model
WINDOW 0 0 -20 Left 1.6
WINDOW 3 0 -40 Left 1.2
"""


def sch_symbol(up: bool) -> str:
    # up=False: anode top / cathode bottom; up=True: cathode top / anode bottom
    tri = ("LINE Normal 0 80 30 40" if not up else "LINE Normal 0 0 30 40")
    tri2 = ("LINE Normal 30 40 0 0" if not up else "LINE Normal 30 40 0 80")
    bar = ("LINE Normal 0 80 30 80" if not up else "LINE Normal 0 0 30 0")
    top = "K" if up else "A"
    bot = "A" if up else "K"
    o_top = 2 if up else 1
    o_bot = 1 if up else 2
    return f"""Version 4
SymbolType CELL
LINE Normal 15 0 15 40
LINE Normal 15 40 15 80
{bar}
{tri}
{tri2}
TEXT 36 28 Left 1.0 {top}
TEXT 36 72 Left 1.0 {bot}
PIN 15 0 NONE 0
PINATTR PinName {top}
PINATTR SpiceOrder {o_top}
PIN 15 80 NONE 0
PINATTR PinName {bot}
PINATTR SpiceOrder {o_bot}
SYMATTR Prefix D
SYMATTR Value 1N5822
SYMATTR Description Schottky diode, 2026F power board
WINDOW 0 55 16 Left 1.5
WINDOW 3 55 56 Left 1.5
"""


SYMBOLS = {
    "CONN2.asy": conn_symbol("CONN2", 80, 200, [(50, "1"), (150, "2")], "CONN 2"),
    "CONN3.asy": conn_symbol("CONN3", 80, 300, [(50, "1"), (150, "2"), (250, "3")], "CONN 3"),
    "CONN4.asy": conn_symbol("CONN4", 120, 400,
                             [(50, "+12"), (150, "-12"), (250, "+5"), (350, "GND")], "PWR 4"),
    "CONN6.asy": conn_symbol("CONN6", 120, 600,
                             [(50, "1"), (150, "2"), (250, "3"), (350, "4"),
                              (450, "5"), (550, "6")], "CONN 6"),
    "BNC.asy": bnc_symbol(),
    "PWR_BLOCK.asy": pwr_block_symbol(),
    "LM2596_AVG.asy": lm2596_symbol(),
    "MC34063_INV_AVG.asy": mc34063_symbol(),
    "SCH_D.asy": sch_symbol(False),
    "SCH_U.asy": sch_symbol(True),
}


def lib_extra() -> str:
    return r'''
* ---------------------------------------------------------------- 2026F connectors
.subckt CONN2 p1 p2
R1 p1 0 1G
R2 p2 0 1G
.ends
.subckt CONN3 p1 p2 p3
R1 p1 0 1G
R2 p2 0 1G
R3 p3 0 1G
.ends
.subckt CONN4 p1 p2 p3 p4
R1 p1 0 1G
R2 p2 0 1G
R3 p3 0 1G
R4 p4 0 1G
.ends
.subckt CONN6 p1 p2 p3 p4 p5 p6
R1 p1 0 1G
R2 p2 0 1G
R3 p3 0 1G
R4 p4 0 1G
R5 p5 0 1G
R6 p6 0 1G
.ends
.subckt BNC s g
Rs s 0 1G
Rg g 0 1G
.ends

* ---------------------------------------------------------------- power board blocks
.model 1N5822 D(Is=5e-5 N=1.05 Rs=0.02 Cjo=300p Vj=0.45 M=0.4)
.model LEDP D(Is=1e-18 N=1.7 Rs=8 Cjo=20p Vj=1.9 M=0.3)

.subckt PWR_BLOCK vcc vee v5 gnd
V1 vcci gnd 12
R1 vcci vcc 0.05
V2 vee gnd -12
V3 v5i gnd 5
R3 v5i v5 0.05
.ends

* LM2596-ADJ: large-signal averaged buck.  External L/C/D and the FB
* divider are the real circuit; D is the switch duty.
.subckt LM2596_AVG vin sw fb gnd onoff
Rfb fb gnd 1G
Roff onoff gnd 1G
Bref ref gnd V=1.23*(1-exp(-time/2m))
Beraw eraw gnd V=20*(V(ref)-V(fb))
Rerr eraw err 10k
Cerr err gnd 1u
Bd d gnd V=limit(V(err),0.02,0.90)
Bsw swx gnd V=V(vin)*V(d)
Rsw swx sw 0.05
.ends

* MC34063 inverting: functional negative-rail model.  The real L/D/C and
* the MC34063 power stage are drawn on the board; this model only enforces
* the -12.1 V rail with a 0.35 ohm output resistance for the load test.
.subckt MC34063_INV_AVG vin sw fb vee ct lx
Vsns lx 0 0
Rct ct vee 1G
Rfb fb vee 1G
Rsw sw 0 1G
Bsrc veei 0 V=-12.1*(1-exp(-time/5m))
Rout veei vee 0.35
.ends
'''


# ---------------------------------------------------------------- asc helpers
def sym(L, kind, x, y, orient, inst, value=None, spiceline=None):
    L.append(f"SYMBOL {kind} {x} {y} {orient}")
    L.append(f"SYMATTR InstName {inst}")
    if value is not None:
        L.append(f"SYMATTR Value {value}")
    if spiceline:
        L.append(f"SYMATTR SpiceLine {spiceline}")


def source(L, kind, ref, val, x, ytop):
    sym(L, kind, x, ytop - 16, "R0", ref, val)


def rh(L, ref, val, x1, y, x2, lab):
    sym(L, "res", x1 + 96, y - 16, "R90", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def rv(L, ref, val, x, y1, y2, lab):
    sym(L, "res", x - 16, y1 - 16, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def cv(L, ref, val, x, y1, y2, lab):
    assert y2 - y1 == 64, (ref, y1, y2)
    sym(L, "cap", x - 16, y1, "R0", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


def ch(L, ref, val, x1, y, x2, lab):
    assert x2 - x1 == 64, (ref, x1, x2)
    sym(L, "cap", x2, y - 16, "R90", ref, val)
    L.append(f"TEXT {lab[0]} {lab[1]} {lab[2]} {FS} {ref} {val}")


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


def tx(lines, dx, dy):
    out = []
    for line in lines:
        t = line.split()
        if not t:
            out.append(line)
        elif t[0] == "WIRE":
            out.append(f"WIRE {int(t[1])+dx} {int(t[2])+dy} {int(t[3])+dx} {int(t[4])+dy}")
        elif t[0] == "FLAG":
            out.append(f"FLAG {int(t[1])+dx} {int(t[2])+dy} {' '.join(t[3:])}")
        elif t[0] == "TEXT":
            out.append(f"TEXT {int(t[1])+dx} {int(t[2])+dy} {t[3]} {t[4]} {' '.join(t[5:])}")
        elif t[0] == "SYMBOL":
            out.append(f"SYMBOL {t[1]} {int(t[2])+dx} {int(t[3])+dy} {t[4]}")
        elif t[0] in ("RECTANGLE", "LINE", "CIRCLE", "ARC"):
            vals = []
            for v in t[1:]:
                try:
                    vals.append(str(int(v) + dx) if len(vals) % 2 == 0 else str(int(v) + dy))
                except ValueError:
                    vals.append(v)
            out.append(" ".join([t[0]] + vals))
        else:
            out.append(line)
    return out


def prefix_inst(lines, pfx):
    if not pfx:
        return lines
    out = []
    for line in lines:
        if line.startswith("SYMATTR InstName "):
            out.append("SYMATTR InstName " + pfx + line[len("SYMATTR InstName "):])
        else:
            out.append(line)
    return out


REF_RE = re.compile(r"^(?:R|C|L|U|D|Q|J|F|FB|I)(?:_[A-Z0-9]+)?[0-9]+[A-Z]?$")


def strip_component_text(lines):
    """Use the symbol Ref/Value fields instead of separate explanatory TEXT labels."""
    out = []
    for line in lines:
        if line.strip() in ("WINDOW 0 24 96 Invisible 2", "WINDOW 3 24 96 Invisible 2"):
            continue
        if line.startswith("TEXT"):
            t = line.split()
            if len(t) >= 6 and REF_RE.match(t[5]):
                continue
        out.append(line)
    return out


def strip_notes(lines):
    out = []
    for line in lines:
        if line.startswith("TEXT"):
            t = line.split()
            if t and t[-1] in {"U1", "U2", "U3", "U4", "U5", "U6"}:
                continue
            if any(k in line for k in ("X_SCOPE", "X zero-cross", "Y zero-cross",
                                       "Y_SCOPE", "Y: DDS", "ASF 0.25", "R14 10k / R20")):
                continue
        out.append(line)
    return out


def connector(L, kind, ref, x, y, nets, labels, title):
    sym(L, kind, x, y, "R0", ref)
    # pin coordinates by symbol kind
    geom = {"CONN2": (80, [50, 150]), "CONN3": (80, [50, 150, 250]),
            "CONN4": (120, [50, 150, 250, 350]),
            "CONN6": (120, [50, 150, 250, 350, 450, 550]),
            "BNC": (120, [50, 100])}[kind]
    wpx, ys = geom
    for yy, net in zip(ys, nets):
        px, py = x + wpx, y + yy
        w(L, px, py, px + 50, py)
        F(L, px + 50, py, net)
    T(L, x, y - 18, "Left", f"{ref}  {title}", 1.3)


# ---------------------------------------------------------------- validated FE sections
FE = []
v2.front_end(FE)


def _idx(marker):
    for i, line in enumerate(FE):
        if line.strip() == marker:
            return i
    raise ValueError(marker)


i_x = _idx("FLAG 3000 500 XSRC")
i_y = _idx("FLAG 3000 1200 OUT")
i_adg = _idx("SYMBOL ADG409_SPDT 3400 1350 R0")
i_xzc = _idx("FLAG 3000 1900 XBUF")
i_yzc = _idx("FLAG 3000 2600 Y")
i_sup = next(i for i, l in enumerate(FE) if i > i_yzc and l.startswith("SYMBOL voltage"))

X_CHAIN = [ln for ln in FE[i_x:i_y] if ln.strip() != "FLAG 3000 500 XSRC"]
Y_CHAIN = [l for l in FE[i_y:i_adg]]
U5_BLOCK = [l for l in FE[i_adg:i_xzc]
            if not l.startswith("TEXT 2400 1300") and not l.startswith("TEXT 2400 1330")]
X_ZC = FE[i_xzc:i_yzc]
Y_ZC = FE[i_yzc:i_sup]


# ---------------------------------------------------------------- X board
def x_board(ox=0, oy=0, notes=True, refpfx="", frame=True):
    L = []
    if frame:
        L.append("RECTANGLE Normal 100 250 1400 1750")
    T(L, 120, 200, "Left", "2026F X SIGNAL BOARD", 2.4)
    T(L, 120, 234, "Left", "X buffer + zero-cross comparator; OPA192 / TLV3501; power from POWER board", 1.3)

    connector(L, "CONN4", "J1", 150, 280, ["VCC", "VEE", "5V", "0"],
              ["+12 V", "-12 V", "+5 V", "GND"], "POWER IN")
    connector(L, "BNC", "J2", 150, 760, ["XSRC", "0"], ["X IN", "GND"], "X INPUT")
    connector(L, "BNC", "J3", 150, 980, ["X", "0"], ["X MON", "GND"], "X SCOPE")
    connector(L, "CONN2", "J4", 150, 1200, ["XBUF", "0"], ["XBUF", "GND"], "TO Y BOARD")
    connector(L, "CONN2", "J5", 150, 1450, ["A2", "0"], ["A2", "GND"], "TO MCU")
    # J2 signal to the X input network
    w(L, 320, 810, 360, 810)
    w(L, 360, 810, 360, 700)
    w(L, 360, 700, 400, 700)

    # local decoupling at the power entry
    T(L, 1050, 270, "Left", "RAIL DECOUPLING at J1", 1.2)
    dec = [(400, "VCC", "10u", "C21"), (480, "VEE", "10u", "C22"),
           (560, "5V", "10u", "C23"), (640, "VCC", "100n", "C24"),
           (720, "VEE", "100n", "C25"), (800, "5V", "100n", "C26")]
    for x, net, val, ref in dec:
        cv(L, ref, val, x, 320, 384, (x, 440, "Center"))
        F(L, x, 320, net)
        F(L, x, 384, "0")

    # validated X input chain, translated
    L += strip_notes(tx(X_CHAIN, -2600, 200))
    # validated X comparator, translated
    L += strip_notes(tx(X_ZC, -2600, -700))

    T(L, 900, 590, "Left", "U1 OPA192", 1.5)
    T(L, 450, 1090, "Left", "U4 TLV3501", 1.5)
    # comparator / buffer local decoupling
    cv(L, "C7", "100n", 1250, 640, 704, (1280, 680, "Left"))
    F(L, 1250, 640, "VCC"); F(L, 1250, 704, "0")
    cv(L, "C8", "100n", 1250, 760, 824, (1280, 800, "Left"))
    F(L, 1250, 760, "VEE"); F(L, 1250, 824, "0")
    cv(L, "C9", "100n", 1000, 1090, 1154, (1030, 1130, "Left"))
    F(L, 1000, 1090, "5V"); F(L, 1000, 1154, "0")

    if notes:
        T(L, 400, 1620, "Left", "NET MAP  J1: 1 +12 / 2 -12 / 3 +5 / 4 GND;  J2 XSRC;  J3 X;  J4 XBUF;  J5 A2", 1.3)
        T(L, 400, 1649, "Left", "U1 OPA192: X 2 Vpk -> R1 50 -> R2 1Meg // C1 15p // R3 10Meg -> XBUF", 1.3)
        T(L, 400, 1678, "Left", "U4 TLV3501: XBUF -> C12 10u / R16 10k;  CMPN 2.5 V;  R14 10k / R20 20k -> A2", 1.3)
    L = strip_component_text(tx(L, ox, oy))
    return prefix_inst(L, refpfx)


# ---------------------------------------------------------------- Y board
def y_board(ox=0, oy=0, notes=True, refpfx="", frame=True):
    L = []
    if frame:
        L.append("RECTANGLE Normal 100 250 2850 2550")
    T(L, 120, 200, "Left", "2026F Y SIGNAL BOARD", 2.4)
    T(L, 120, 234, "Left", "AD9910 module + x4 + ADG409 selector + Y buffer + zero-cross comparator", 1.3)

    connector(L, "CONN4", "J1", 150, 280, ["VCC", "VEE", "5V", "0"],
              ["+12 V", "-12 V", "+5 V", "GND"], "POWER IN")
    connector(L, "CONN6", "J2", 150, 760, ["B12", "B13", "B15", "C6", "C7", "0"],
              ["CS B12", "SCK B13", "SDIO B15", "IOU C6", "RST C7", "GND"], "SPI TO MCU")
    connector(L, "CONN2", "J3", 150, 1450, ["XBUF", "0"], ["XBUF", "GND"], "FROM X BOARD")
    connector(L, "CONN3", "J4", 150, 1720, ["5V", "MODE", "0"],
              ["+5 V", "MODE", "GND"], "MODE JP")
    connector(L, "CONN2", "J5", 150, 2100, ["A3", "0"], ["A3", "GND"], "TO MCU")
    connector(L, "BNC", "J6", 150, 2380, ["Y", "0"], ["Y OUT", "GND"], "Y SCOPE")

    # AD9910 normal-version module (delivered board)
    sym(L, "AD9910_MODULE", 650, 400, "R0", "U_DDS")
    # P2 used pins
    w(L, 660, 500, 620, 500); F(L, 620, 500, "C7")
    w(L, 660, 650, 620, 650); F(L, 620, 650, "C6")
    w(L, 660, 830, 620, 830); F(L, 620, 830, "0")
    w(L, 1140, 500, 1170, 500); F(L, 1170, 500, "0")
    w(L, 1140, 710, 1170, 710); F(L, 1170, 710, "B15")
    w(L, 1140, 770, 1170, 770); F(L, 1170, 770, "B13")
    w(L, 1140, 800, 1170, 800); F(L, 1170, 800, "B12")
    # model control pins (not physical connectors)
    for x, net in ((1350, "FTWD"), (1500, "POWD"), (1650, "ASFD")):
        F(L, x, 370, net)
    # 5 V input: ferrite + local bulk
    rh(L, "FB1", "0", 1700, 370, 1780, (1740, 345, "Center"))
    w(L, 1660, 370, 1700, 370)
    F(L, 1660, 370, "5V")
    w(L, 1780, 370, 1830, 370)
    cv(L, "C10", "100u", 1950, 250, 314, (1950, 336, "Center"))
    F(L, 1950, 250, "5V"); F(L, 1950, 314, "0")
    cv(L, "C11", "100n", 2030, 250, 314, (2030, 336, "Center"))
    F(L, 2030, 250, "5V"); F(L, 2030, 314, "0")

    # validated DDS x4 chain and U5/U3 block, translated
    L += strip_notes(tx(Y_CHAIN, -1100, -500))
    u5 = strip_notes(tx(U5_BLOCK, -900, -300))
    u5 = [ln for ln in u5 if not ln.startswith("WIRE 2800 868")
          and not ln.startswith("FLAG 2800 900")
          and "R12 1Meg" not in ln and "C4 15p" not in ln]
    L += u5
    T(L, 2640, 1400, "Left", "R12 1Meg", 1.3)
    T(L, 2700, 1375, "Left", "C4 15p", 1.3)
    yzc = strip_notes(tx(Y_ZC, -2350, -990))
    yzc = [ln.replace("850 1578 850 1540", "850 1578 850 1490")
              .replace("850 1540 650 1540", "850 1490 650 1490")
              .replace("650 1540 CMPN2", "650 1490 CMPN2")
           for ln in yzc]
    L += yzc
    w(L, 1830, 700, 1900, 700)
    w(L, 2600, 668, 2600, 700)
    F(L, 2600, 700, "DDSG")

    # local rail decoupling
    T(L, 1500, 975, "Left", "RAIL DECOUPLING at J1", 1.2)
    dec = [(1500, "VCC", "10u", "C21"), (1580, "VEE", "10u", "C22"),
           (1660, "5V", "10u", "C23"), (1740, "VCC", "100n", "C24"),
           (1820, "VEE", "100n", "C25"), (1900, "5V", "100n", "C26")]
    for x, net, val, ref in dec:
        cv(L, ref, val, x, 1000, 1064, (x, 1120, "Center"))
        F(L, x, 1000, net); F(L, x, 1064, "0")

    cv(L, "C18", "100n", 2700, 600, 664, (2720, 640, "Left"))
    F(L, 2700, 600, "VCC"); F(L, 2700, 664, "0")
    cv(L, "C19", "100n", 2700, 1000, 1064, (2720, 1040, "Left"))
    F(L, 2700, 1000, "VEE"); F(L, 2700, 1064, "0")
    cv(L, "C20", "100n", 1000, 1450, 1514, (1030, 1490, "Left"))
    F(L, 1000, 1450, "5V"); F(L, 1000, 1514, "0")

    # MODE pulldown (JP1 1-2 = DDS, 2-3 = buffer)
    rv(L, "R15", "100k", 500, 1850, 1930, (530, 1890, "Left"))
    F(L, 500, 1850, "MODE"); F(L, 500, 1930, "0")
    T(L, 650, 985, "Left", "P2 STATIC TIES: 2 PWRD=GND; 5..9,12..15,23..26=GND; 3/4/10/18 NC", 1.2)
    T(L, 2350, 595, "Left", "U2 OPA192 x4", 1.5)
    T(L, 2400, 925, "Left", "U5 ADG409", 1.5)
    T(L, 2240, 1220, "Left", "U3 OPA192", 1.5)
    T(L, 600, 1640, "Left", "U6 TLV3501", 1.5)

    if notes:
        T(L, 800, 2190, "Left", "NET MAP  J1: 1 +12 / 2 -12 / 3 +5 / 4 GND;  J2: 1 B12 CS / 2 B13 SCK / 3 B15 SDIO", 1.3)
        T(L, 800, 2219, "Left", "J2: 4 C6 IOU / 5 C7 RST / 6 GND;  J3 XBUF;  J4 MODE 1-2=DDS 2-3=BUF;  J5 A3;  J6 Y", 1.3)
        T(L, 800, 2248, "Left", "U2 OPA192 x4 (R7 1k, R8 3k);  U5 ADG409BNZ A/B parallel (Ron ~50);  U3 OPA192 buffer", 1.3)
        T(L, 800, 2277, "Left", "U6 TLV3501: CMPN2 2.5 V (R23/R24);  R25 10k / R26 20k -> A3;  module 5 V 1 A via FB1", 1.3)
    L = strip_component_text(tx(L, ox, oy))
    return prefix_inst(L, refpfx)


# ---------------------------------------------------------------- power block for the system sheet
def pwr_block(ox=0, oy=0):
    L = []
    sym(L, "PWR_BLOCK", ox, oy, "R0", "U_PWR")
    for dy, net in ((60, "VCC"), (120, "VEE"), (180, "5V"), (240, "0")):
        w(L, ox + 360, oy + dy, ox + 410, oy + dy)
        F(L, ox + 410, oy + dy, net)
    return L


# ---------------------------------------------------------------- MCU block
def mcu_block(ox=0, oy=0):
    L = []
    sym(L, "STM32F103VET6_BOARD", ox, oy, "R0", "U_MCU")
    T(L, ox, oy - 62, "Left", "STM32F103VET6 WILDFIRE GUIDE (physical header names)", 1.4)
    pins = {
        "B12": (670, 230, "L"), "B13": (720, 230, "R"), "B15": (720, 270, "R"),
        "C6": (670, 310, "L"), "C7": (720, 310, "R"), "GND": (720, 390, "R"),
        "5V": (670, 430, "L"), "3V3": (720, 430, "R"),
        "A2": (670, 680, "L"), "A3": (720, 720, "R"),
    }
    for net, (x, y, side) in pins.items():
        px, py = ox + x, oy + y
        dx = -50 if side == "L" else 50
        w(L, px, py, px + dx, py)
        F(L, px + dx, py, net)
    T(L, ox, oy + 900, "Left", "MCU: B12 CS / B13 SCK / B15 SDIO / C6 IOU / C7 RST; A2/A3 capture; 5 V from power board", 1.2)
    return L


def fw_block(ox=0, oy=0):
    L = []
    sym(L, "STM32_FW_DPLL", ox, oy, "R0", "U_FW")
    T(L, ox, oy - 30, "Left", "STM32 FIRMWARE MODEL (DPLL / DDS profiles)", 1.4)
    for x, net in ((ox + 700, "FTWD"), (ox + 850, "POWD"), (ox + 1000, "ASFD")):
        w(L, x, oy + 282, x, oy + 312)
        F(L, x, oy + 312, net)
    w(L, ox + 1100, oy + 282, ox + 1100, oy + 312)
    F(L, ox + 1100, oy + 312, "0")
    return L


# ---------------------------------------------------------------- power board
def power_board():
    L = []
    L.append("RECTANGLE Normal 100 250 2550 1800")
    T(L, 120, 190, "Left", "2026F POWER BOARD", 2.2)
    T(L, 120, 224, "Left", "12 V DC in -> +12 V pass / +5 V 2 A buck / -12 V 100 mA inverter", 1.3)

    connector(L, "CONN2", "J1", 180, 330, ["VIN12", "0"], ["+12 IN", "GND"], "DC INPUT")
    sym(L, "res", 436, 364, "R90", "F1", "0.05")
    T(L, 380, 330, "Center", "F1 2 A / 0.05", 1.1)
    w(L, 260, 380, 310, 380)
    w(L, 310, 380, 340, 380)
    w(L, 420, 380, 500, 380)
    w(L, 500, 380, 500, 430)
    sym(L, "SCH_D", 485, 430, "R0", "D1")
    w(L, 500, 510, 500, 560)
    T(L, 560, 470, "Left", "D1 1N5822", 1.1)
    w(L, 500, 560, 680, 560)
    w(L, 760, 560, 880, 560)
    cv(L, "C1", "470u", 600, 560, 624, (600, 654, "Center"))
    F(L, 600, 560, "VIN12"); F(L, 600, 624, "0")
    sym(L, "ind", 776, 544, "R90", "L1", "1u", "Rser=0.05")
    T(L, 720, 532, "Center", "L1 ferrite", 1.0)
    cv(L, "C2", "10u", 820, 560, 624, (820, 654, "Center"))
    F(L, 820, 560, "VCC"); F(L, 820, 624, "0")
    F(L, 880, 560, "VCC")

    # LM2596 buck
    sym(L, "LM2596_AVG", 950, 680, "R0", "U1")
    w(L, 880, 560, 880, 740)
    w(L, 880, 740, 950, 740)
    cv(L, "C3", "220u", 880, 740, 804, (850, 824, "Left"))
    F(L, 880, 740, "VCC"); F(L, 880, 804, "0")
    sym(L, "ind", 1346, 724, "R90", "L2", "33u", "Rser=0.05")
    T(L, 1290, 716, "Center", "L2 33u", 1.0)
    sym(L, "SCH_U", 1265, 740, "R0", "D2")
    L += ["WINDOW 0 55 16 Left 1.5", "WINDOW 3 55 56 Left 1.5"]
    w(L, 1280, 820, 1280, 860)
    F(L, 1280, 860, "0")
    T(L, 1320, 850, "Left", "D2 1N5822", 1.0)
    w(L, 1330, 740, 1720, 740)
    cv(L, "C4", "470u", 1580, 740, 804, (1580, 830, "Center"))
    F(L, 1580, 740, "5V")
    rv(L, "R_ESR1", "0.1", 1580, 804, 884, (1605, 894, "Left"))
    F(L, 1580, 884, "0")
    cv(L, "C5", "100n", 1680, 740, 804, (1680, 830, "Center"))
    F(L, 1680, 740, "5V"); F(L, 1680, 804, "0")
    F(L, 1720, 740, "5V")
    rv(L, "R2", "3.09k", 1450, 740, 820, (1480, 780, "Left"))
    rv(L, "R1", "1k", 1450, 880, 960, (1480, 920, "Left"))
    w(L, 1450, 820, 1450, 880)
    F(L, 1450, 960, "0")
    w(L, 1250, 820, 1250, 880)
    w(L, 1250, 880, 1450, 880)
    w(L, 1050, 940, 1050, 980); F(L, 1050, 980, "0")
    w(L, 1150, 940, 1150, 980); F(L, 1150, 980, "0")
    T(L, 900, 1030, "Left", "U1 LM2596-ADJ 150 kHz, average switch model", 1.1)
    T(L, 900, 1056, "Left", "L2 33uH, D2 1N5822, Cout 470u; R2/R1 = 3.09k/1k -> 5.03 V", 1.1)

    # raw +12 branch to the inverter
    w(L, 500, 560, 500, 1200)
    w(L, 500, 1200, 650, 1200)
    F(L, 500, 1100, "VIN12")
    cv(L, "C6", "100u", 600, 1200, 1264, (600, 1294, "Center"))
    F(L, 600, 1200, "VIN12"); F(L, 600, 1264, "0")
    rh(L, "R3", "0.33", 650, 1210, 730, (690, 1184, "Center"))
    w(L, 730, 1210, 900, 1210)
    T(L, 650, 1300, "Left", "R3 Ipk 0.33", 1.0)

    # MC34063 inverting
    sym(L, "MC34063_INV_AVG", 900, 1150, "R0", "U2")
    w(L, 1200, 1210, 1250, 1210)
    sym(L, "ind", 1234, 1194, "R0", "L4", "220u", "Rser=0.10")
    T(L, 1205, 1330, "Left", "L4 220u", 1.0)
    w(L, 1250, 1290, 1250, 1430)
    w(L, 1250, 1430, 1200, 1430)
    w(L, 1200, 1430, 1200, 1450)
    sym(L, "SCH_U", 1295, 1210, "R0", "D3")
    L += ["WINDOW 0 55 16 Left 1.5", "WINDOW 3 55 56 Left 1.5"]
    w(L, 1200, 1210, 1310, 1210)
    w(L, 1310, 1290, 1310, 1600)
    T(L, 1340, 1270, "Left", "D3 1N5822", 1.0)
    w(L, 1000, 1450, 1000, 1600)
    w(L, 1000, 1600, 1550, 1600)
    F(L, 1000, 1450, "VEE")
    w(L, 1000, 1450, 1036, 1450)
    ch(L, "C8", "1n", 1036, 1450, 1100, (1068, 1420, "Center"))
    cv(L, "C7", "470u", 1480, 1456, 1520, (1480, 1440, "Center"))
    F(L, 1480, 1456, "0")
    rv(L, "R_ESR2", "0.5", 1480, 1520, 1600, (1510, 1560, "Left"))
    F(L, 1480, 1600, "VEE")
    # feedback R4 86.6k (0 to FB), R5 10k (FB to VEE)
    rv(L, "R4", "86.6k", 1390, 1310, 1390, (1420, 1350, "Left"))
    rv(L, "R5", "10k", 1390, 1390, 1470, (1420, 1430, "Left"))
    F(L, 1390, 1310, "0")
    w(L, 1200, 1310, 1340, 1310)
    w(L, 1340, 1310, 1340, 1390)
    w(L, 1340, 1390, 1390, 1390)
    w(L, 1390, 1470, 1390, 1600)
    F(L, 1390, 1600, "VEE")
    T(L, 950, 1660, "Left", "U2 MC34063 inverting, functional -12 V model", 1.1)
    T(L, 950, 1686, "Left", "L4 220uH, D3 1N5822, Cout 470u; R4/R5 = 86.6k/10k -> -12.1 V", 1.1)

    # output connector
    connector(L, "CONN4", "J2", 1950, 330, ["VCC", "VEE", "5V", "0"],
              ["+12 V", "-12 V", "+5 V", "GND"], "TO X / Y")
    T(L, 1950, 760, "Left", "J2: 1 VCC, 2 VEE, 3 5V, 4 GND", 1.1)

    # test loads (bench only)
    T(L, 2640, 350, "Left", "TEST LOAD (bench)", 1.2)
    rv(L, "R6", "120", 2700, 400, 480, (2720, 440, "Left"))
    F(L, 2700, 400, "VCC"); F(L, 2700, 480, "0")
    rv(L, "R7", "120", 2700, 560, 640, (2720, 600, "Left"))
    F(L, 2700, 560, "0"); F(L, 2700, 640, "VEE")
    rv(L, "R8", "5", 2700, 720, 800, (2720, 760, "Left"))
    F(L, 2700, 720, "5V"); F(L, 2700, 800, "0")
    source(L, "current", "I1", "PWL(0 0 14m 0 15m 1 30m 1)", 2820, 720)
    F(L, 2820, 720, "5V"); F(L, 2820, 800, "0")
    T(L, 2820, 840, "Left", "I1 5 V step 1 A", 1.0)

    source(L, "voltage", "VIN", "12", 2850, 1300)
    F(L, 2850, 1300, "VIN12"); F(L, 2850, 1380, "0")
    T(L, 2760, 1240, "Left", "12 V / 2 A ADAPTER", 1.2)

    # notes / BOM in the open right area
    T(L, 1650, 938, "Left", "NOTE U1 average-switch model; U2 functional -12 V model for the load test. External L/C/D,", 1.15)
    T(L, 1650, 965, "Left", "NOTE feedback and loads are the real circuit; switching ripple is a hardware check.", 1.15)
    return strip_component_text(L)


# ---------------------------------------------------------------- .asc writers
def sheet(lines, w=1400, h=2000):
    return "\n".join(["Version 4", f"SHEET 1 {w} {h}"] + lines) + "\n"


def x_asc():
    L = x_board(0, 0)
    source(L, "voltage", "VX", "SINE(0 2 {F_SRC} 0 0 0)", 1500, 900)
    F(L, 1500, 900, "XSRC"); F(L, 1500, 980, "0")
    T(L, 1430, 850, "Left", "BENCH X", 1.1)
    T(L, 1430, 1020, "Left", "not on PCB", 1.0)
    # rails
    for i, (ref, val, net) in enumerate([("V12", "12", "VCC"), ("VN12", "-12", "VEE"), ("V5", "5", "5V")]):
        x = 300 + 200 * i
        source(L, "voltage", ref, val, x, 2100)
        F(L, x, 2100, net); F(L, x, 2180, "0")
    L += [f"TEXT {900} {2280} Left 1.5 !.lib three_board.lib",
          "TEXT 900 2310 Left 1.5 !.lib UniversalOpAmp2.lib",
          "TEXT 900 2340 Left 1.5 !.param F_SRC=20.1k",
          "TEXT 900 2370 Left 1.5 !.tran 0 2m 0 100n",
          "TEXT 900 2400 Left 1.5 !.options plotwinsize=0",
          "TEXT 900 2430 Left 1.5 !.save V(X) V(XBUF) V(A2)",
          "TEXT 900 2460 Left 1.5 !.four {F_SRC} V(X)",
          "TEXT 900 2490 Left 1.5 !.meas TRAN VXPP PP V(X) FROM 1m TO 2m",
          "TEXT 900 2520 Left 1.5 !.meas TRAN VAPPP PP V(A2) FROM 1m TO 2m"]
    return sheet(L, 1900, 2600)


def y_asc():
    L = y_board(0, 0)
    # bench drive for the DDS model (right of the board outline)
    for y, ref, net, val in ((400, "VF", "FTWD", "{F_DDS}"),
                             (620, "VP", "POWD", "{PHASE_CMD}"),
                             (840, "VA", "ASFD", "{ASF}")):
        source(L, "voltage", ref, val, 2970, y)
        F(L, 2970, y, net); F(L, 2970, y + 80, "0")
    source(L, "voltage", "VX", "SINE(0 2 {F_SRC} 0 0 0)", 2970, 1120)
    F(L, 2970, 1120, "XBUF"); F(L, 2970, 1200, "0")
    T(L, 2900, 1070, "Left", "BENCH XBUF", 1.0)
    source(L, "voltage", "VM", "{5*MODE}", 2970, 1420)
    F(L, 2970, 1420, "MODE"); F(L, 2970, 1500, "0")
    T(L, 2900, 1370, "Left", "MODE JUMPER", 1.0)
    for i, (ref, val, net) in enumerate([("V12", "12", "VCC"), ("VN12", "-12", "VEE"), ("V5", "5", "5V")]):
        x = 300 + 200 * i
        source(L, "voltage", ref, val, x, 2850)
        F(L, x, 2850, net); F(L, x, 2930, "0")
    L += ["TEXT 900 3000 Left 1.5 !.lib three_board.lib",
          "TEXT 900 3030 Left 1.5 !.lib UniversalOpAmp2.lib",
          "TEXT 900 3060 Left 1.5 !.param F_SRC=20.1k F_DDS=20.1k PHASE_CMD=0 ASF=1 MODE=1",
          "TEXT 900 3090 Left 1.5 !.tran 0 2m 0 100n",
          "TEXT 900 3120 Left 1.5 !.options plotwinsize=0",
          "TEXT 900 3150 Left 1.5 !.save V(Y) V(A3) V(DDSG)",
          "TEXT 900 3180 Left 1.5 !.four {F_DDS} V(Y)",
          "TEXT 900 3210 Left 1.5 !.meas TRAN VYPP PP V(Y) FROM 1m TO 2m"]
    return sheet(L, 3350, 3300)


def power_asc():
    L = power_board()
    L += ["TEXT 120 2260 Left 1.5 !.lib three_board.lib",
          "TEXT 120 2290 Left 1.5 !.lib UniversalOpAmp2.lib",
          "TEXT 120 2320 Left 1.5 !.tran 0 30m 0 1u",
          "TEXT 120 2350 Left 1.5 !.options plotwinsize=0",
          "TEXT 120 2380 Left 1.5 !.save V(VCC) V(VEE) V(5V) V(VIN12)",
          "TEXT 120 2410 Left 1.5 !.meas TRAN VCC_AVG AVG V(VCC) FROM 20m TO 25m",
          "TEXT 120 2440 Left 1.5 !.meas TRAN V5_AVG AVG V(5V) FROM 20m TO 25m",
          "TEXT 120 2470 Left 1.5 !.meas TRAN VEE_AVG AVG V(VEE) FROM 20m TO 25m",
          "TEXT 120 2500 Left 1.5 !.meas TRAN V5_LO MIN V(5V) FROM 15m TO 30m",
          "TEXT 120 2530 Left 1.5 !.meas TRAN V5_HI MAX V(5V) FROM 15m TO 30m"]
    return sheet(L, 3000, 2600)


def system_asc(case, f_src, f_dds, phase, asf, pt, at, mode="1", fn="system_a2.asc"):
    L = []
    T(L, 120, 80, "Left", f"2026F THREE-BOARD SYSTEM - {case}", 2.8)
    T(L, 120, 118, "Left", "POWER board + X board + Y board + STM32 Guide + AD9910 module; net-label backplane", 1.4)
    # MCU and firmware
    L += mcu_block(100, 300)
    L += fw_block(1150, 100)
    # boards
    L += x_board(1400, 600, notes=False, refpfx="X_", frame=False)
    L += y_board(3200, 600, notes=False, refpfx="Y_", frame=False)
    L += pwr_block(2820, 2530)
    T(L, 2600, 2820, "Left", "POWER BUS: VCC / VEE / 5V / GND -> X J1, Y J1; 5V -> MCU", 1.3)
    # X source and mode source
    source(L, "voltage", "VX", "SINE(0 2 {F_SRC} 0 0 0)", 900, 1300)
    F(L, 900, 1300, "XSRC"); F(L, 900, 1380, "0")
    source(L, "voltage", "VM", "{5*MODE}", 900, 1550)
    F(L, 900, 1550, "MODE"); F(L, 900, 1630, "0")
    # cable map
    cable = [
        "INTER-BOARD CABLE MAP",
        "POWER J2 -> X J1 / Y J1: 1 +12 VCC, 2 -12 VEE, 3 +5 V, 4 GND",
        "X J4 XBUF -> Y J3 XBUF (short coax + GND return)",
        "X J5 A2 -> STM32 A2;  Y J5 A3 -> STM32 A3",
        "STM32 B12/B13/B15/C6/C7/GND -> Y J2 (P2-22/20/16/11/1/23..26)",
        "Y J4 MODE jumper: 1-2 = DDS (MODE=1), 2-3 = direct buffer (MODE=0)",
        "STM32 5 V <- POWER J2-3; all GND returns star at the power board",
        "X J2 <- function generator CH1;  X J3 -> scope CH1;  Y J6 -> scope CH2",
        "AD9910 module 5 V 1 A <- Y board J1 via FB1; module is mounted on Y",
    ]
    for i, s in enumerate(cable):
        T(L, 140, 1800 + 30 * i, "Left", s, 1.5 if i == 0 else 1.35)
    # directives
    dirs = [
        ".lib three_board.lib",
        ".lib UniversalOpAmp2.lib",
        f".param F_SRC={f_src} F_DDS={f_dds} PHASE_CMD={phase} ASF={asf} MODE={mode}",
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
        directive(L, 120, 2750 + 32 * i, d)
    # firmware params on the symbol
    for line in L:
        pass
    # patch U_FW SpiceLine after writing: handled by inserting attributes at the symbol
    text = sheet(L, 6400, 3500)
    text = text.replace(
        "SYMATTR InstName U_FW\n",
        "SYMATTR InstName U_FW\n"
        f"SYMATTR SpiceLine F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} "
        f"ASF={{{asf}}} PHI_TRIM={{{pt}}} ASF_TRIM={{{at}}} F_SYS=1G T_SPI=5u T_CMP=100n\n",
        1,
    )
    return text


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in SYMBOLS.items():
        (OUT / name).write_text(body, encoding="utf-8")
    # refresh shared symbols from the validated project
    for f in ["STM32F103VET6_BOARD.asy", "STM32_FW_DPLL.asy", "AD9910_MODULE.asy",
              "OPA192.asy", "TLV3501.asy", "ADG409_SPDT.asy"]:
        shutil.copy2(SRC / f, OUT / f)
        q = OUT / f
        txt = q.read_text(encoding="utf-8")
        if "WINDOW 0" not in txt:
            if f in ("OPA192.asy", "TLV3501.asy"):
                txt = txt.rstrip() + "\nWINDOW 0 70 -95 Left 1.8\nWINDOW 3 0 -120 Invisible 2\n"
            elif f == "ADG409_SPDT.asy":
                txt = txt.rstrip() + "\nWINDOW 0 0 -140 Center 1.8\nWINDOW 3 0 -160 Invisible 2\n"
            elif f == "STM32F103VET6_BOARD.asy":
                txt = txt.rstrip() + "\nWINDOW 0 0 -45 Left 1.6\nWINDOW 3 0 -65 Invisible 2\n"
            else:
                txt = txt.rstrip() + "\nWINDOW 0 0 -20 Left 1.6\nWINDOW 3 0 -40 Invisible 2\n"
            q.write_text(txt, encoding="utf-8")
    lib = (SRC / "req2_dds.lib").read_text(encoding="utf-8")
    marker = "* ADG409BNZ as SPDT"
    lib = lib.split(marker)[0] + lib[lib.find(marker):]
    # remove a previous appended block, then append fresh
    cut = lib.find("* ---------------------------------------------------------------- 2026F connectors")
    if cut >= 0:
        lib = lib[:cut]
    lib = lib.rstrip() + "\n" + lib_extra()
    (OUT / "three_board.lib").write_text(lib, encoding="utf-8")

    (OUT / "x_board.asc").write_text(x_asc(), encoding="utf-8")
    (OUT / "y_board.asc").write_text(y_asc(), encoding="utf-8")
    (OUT / "power_board.asc").write_text(power_asc(), encoding="utf-8")
    cases = [
        ("A2 90 deg circle", "20.1k", "20.1k", "pi/2", "1", "0.004328", "1.00292", "1", "system_a2.asc"),
        ("A3 2f infinity", "20.1k", "40.2k", "0", "1", "0.008657", "1.00356", "1", "system_a3.asc"),
        ("A4 0.25", "90.1k", "90.1k", "0", "0.25", "0.019303", "1.00701", "1", "system_a4_025.asc"),
        ("A4 0.50", "90.1k", "90.1k", "0", "0.5", "0.019303", "1.00701", "1", "system_a4_05.asc"),
        ("A4 0.75", "90.1k", "90.1k", "0", "0.75", "0.019303", "1.00701", "1", "system_a4_075.asc"),
        ("A4 1.00", "90.1k", "90.1k", "0", "1", "0.019303", "1.00701", "1", "system_a4_1.asc"),
        ("A1 direct", "20.1k", "20.1k", "0", "1", "0", "1", "0", "system_direct.asc"),
    ]
    for case, fs, fd, ph, asf, pt, at, mode, fn in cases:
        (OUT / fn).write_text(system_asc(case, fs, fd, ph, asf, pt, at, mode, fn), encoding="utf-8")
    print(f"wrote three-board project to {OUT}")


if __name__ == "__main__":
    main()
