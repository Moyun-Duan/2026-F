"""Build the real-chip 2026F A2/A3/A4 schematic.

Chips: CD4046 (PLL), 74HC74 (divide-by-4), 74HC86 (quadrature/2f),
ADG1409 (4:1 select), OPA192 x4 (X buffer, Sallen-Key, VGA, all-pass),
TLV3501 (zero-cross comparator), MCP41010 (VGA gain).
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "ltspice" / "req2_pll_chip" / "req2_pll_chip.asc"
PINS = OUT.with_suffix(".pins.json")

lines: list[str] = ["Version 4", "SHEET 1 5200 3800"]
pins: dict[str, dict[str, tuple[int, int]]] = {}


def wire(*coords: int) -> None:
    pts = list(coords)
    for i in range(0, len(pts) - 3, 2):
        lines.append("WIRE " + " ".join(str(c) for c in pts[i:i + 4]))


def flag(x: int, y: int, net: str) -> None:
    lines.append(f"FLAG {x} {y} {net}")


def sym(kind: str, x: int, y: int, orient: str, inst: str, value: str | None = None,
        hide_value: bool = False, hide_ref: bool = False) -> None:
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if hide_ref:
        lines.append("WINDOW 0 24 96 Invisible 2")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")


def text(x: int, y: int, body: str, directive: bool = False, size: int = 2) -> None:
    lines.append(f"TEXT {x} {y} Left {size} {'!' if directive else ';'}{body}")


def res_h(left_x: int, y: int, inst: str, value: str, hide_ref: bool = False, hide_value: bool = False):
    sym("res", left_x + 96, y - 16, "R90", inst, value, hide_ref=hide_ref, hide_value=hide_value)
    pins[inst] = {"A": (left_x, y), "B": (left_x + 80, y)}
    return pins[inst]["A"], pins[inst]["B"]


def res_v(x: int, top_y: int, inst: str, value: str, hide_ref: bool = False, hide_value: bool = False):
    sym("res", x - 16, top_y - 16, "R0", inst, value, hide_ref=hide_ref, hide_value=hide_value)
    pins[inst] = {"A": (x, top_y), "B": (x, top_y + 80)}
    return pins[inst]["A"], pins[inst]["B"]


def cap_h(left_x: int, y: int, inst: str, value: str, hide_ref: bool = False, hide_value: bool = False):
    sym("cap", left_x + 64, y - 16, "R90", inst, value, hide_ref=hide_ref, hide_value=hide_value)
    pins[inst] = {"A": (left_x, y), "B": (left_x + 64, y)}
    return pins[inst]["A"], pins[inst]["B"]


def cap_v(x: int, top_y: int, inst: str, value: str, hide_ref: bool = False, hide_value: bool = False):
    sym("cap", x - 16, top_y, "R0", inst, value, hide_ref=hide_ref, hide_value=hide_value)
    pins[inst] = {"A": (x, top_y), "B": (x, top_y + 64)}
    return pins[inst]["A"], pins[inst]["B"]


def src_v(x: int, top_y: int, inst: str, value: str, hide_value: bool = False,
          hide_ref: bool = False):
    sym("voltage", x, top_y - 16, "R0", inst, value, hide_value=hide_value, hide_ref=hide_ref)
    pins[inst] = {"A": (x, top_y), "B": (x, top_y + 80)}
    return pins[inst]["A"], pins[inst]["B"]


def opa5(x: int, y: int, inst: str, kind: str = "OPA5"):
    sym(kind, x, y, "R0", inst, hide_value=True)
    pins[inst] = {
        "OUT": (x + 112, y), "V-": (x, y + 112), "IN+": (x - 112, y + 32),
        "IN-": (x - 112, y - 32), "V+": (x, y - 112),
    }
    if kind == "CMP6":
        pins[inst]["SHDN"] = (x + 48, y + 112)
    return pins[inst]


def cd4046(x: int, y: int, inst: str):
    sym("CD4046", x, y, "R0", inst, hide_value=True)
    p = {
        "SIG_IN": (x - 152, y - 180), "COMP": (x - 152, y - 140),
        "VCO_IN": (x - 152, y - 100), "C1A": (x - 152, y - 60),
        "C1B": (x - 152, y - 20), "R1": (x - 152, y + 20),
        "R2": (x - 152, y + 60), "INH": (x - 152, y + 100),
        "PCP": (x - 152, y + 140), "PC1": (x - 152, y + 180),
        "VCO_OUT": (x + 152, y - 150), "PC2_OUT": (x + 152, y - 90),
        "DEMOD": (x + 152, y - 30), "ZENER": (x + 152, y + 30),
        "VDD": (x + 152, y + 90), "VSS": (x + 152, y + 150),
    }
    pins[inst] = p
    return p


def hc74(x: int, y: int, inst: str):
    sym("74HC74", x, y, "R0", inst, hide_value=True)
    p = {
        "CLR1": (x - 152, y - 175), "D1": (x - 152, y - 125),
        "CLK1": (x - 152, y - 75), "PRE1": (x - 152, y - 25),
        "CLR2": (x - 152, y + 25), "D2": (x - 152, y + 75),
        "CLK2": (x - 152, y + 125), "PRE2": (x - 152, y + 175),
        "Q1": (x + 152, y - 150), "Q1B": (x + 152, y - 90),
        "Q2": (x + 152, y - 30), "Q2B": (x + 152, y + 30),
        "VCC": (x + 152, y + 90), "GND": (x + 152, y + 150),
    }
    pins[inst] = p
    return p


def hc86(x: int, y: int, inst: str):
    sym("74HC86", x, y, "R0", inst, hide_value=True)
    p = {
        "1A": (x - 152, y - 175), "1B": (x - 152, y - 125),
        "2A": (x - 152, y - 75), "2B": (x - 152, y - 25),
        "3A": (x - 152, y + 25), "3B": (x - 152, y + 75),
        "4A": (x - 152, y + 125), "4B": (x - 152, y + 175),
        "1Y": (x + 152, y - 150), "2Y": (x + 152, y - 90),
        "3Y": (x + 152, y - 30), "4Y": (x + 152, y + 30),
        "VCC": (x + 152, y + 90), "GND": (x + 152, y + 150),
    }
    pins[inst] = p
    return p


def adg1409(x: int, y: int, inst: str):
    sym("ADG1409", x, y, "R0", inst, hide_value=True)
    p = {
        "A0": (x - 152, y - 150), "A1": (x - 152, y - 100),
        "EN": (x - 152, y - 50), "S1": (x - 152, y),
        "S2": (x - 152, y + 50), "S3": (x - 152, y + 100),
        "S4": (x - 152, y + 150), "D": (x + 152, y - 120),
        "VDD": (x + 152, y - 40), "VSS": (x + 152, y + 40),
        "GND": (x + 152, y + 120),
    }
    pins[inst] = p
    return p


def mcp41010(x: int, y: int, inst: str):
    sym("MCP41010", x, y, "R0", inst, hide_value=True)
    p = {
        "CS": (x - 112, y - 80), "SCK": (x - 112, y - 40),
        "SI": (x - 112, y), "VSS": (x - 112, y + 40),
        "VDD": (x + 112, y - 80), "PA": (x + 112, y - 40),
        "PW": (x + 112, y), "PB": (x + 112, y + 40),
    }
    pins[inst] = p
    return p


def conn2(x: int, y: int, inst: str, left: bool = False):
    kind = "CONN_2_L" if left else "CONN_2"
    sym(kind, x, y, "R0", inst)
    sx = -82 if left else 82
    p = {"SIG": (x + sx, y + 32), "GND": (x + sx, y - 32)}
    pins[inst] = p
    return p


def conn5(x: int, y: int, inst: str, kind: str = "CONN_5"):
    sym(kind, x, y, "R0", inst)
    p = {
        "1": (x + 82, y + 128), "2": (x + 82, y + 64), "3": (x + 82, y),
        "4": (x + 82, y - 64), "5": (x + 82, y - 128),
    }
    pins[inst] = p
    return p


def stub(pin: tuple[int, int], dx: int, dy: int, net: str) -> None:
    x, y = pin
    wire(x, y, x + dx, y + dy)
    flag(x + dx, y + dy, net)


# ---------------------------------------------------------------------------
# X input / monitor, y = 600
# ---------------------------------------------------------------------------
src_v(130, 560, "V1", "SINE(0 {A_SRC} {F_SRC} 0 0 0)", hide_value=True, hide_ref=True)
wire(130, 560, 130, 520)
flag(130, 520, "SIG_IN")
wire(130, 640, 130, 670)
flag(130, 670, "0")

j1 = conn2(300, 600, "J1")
wire(*j1["SIG"], 382, 600, 480, 600)
flag(382, 600, "SIG_IN")
wire(382, 568, 382, 538)
flag(382, 538, "0")
r1a, r1b = res_h(480, 600, "R1", "50")
wire(560, 600, 700, 600)
wire(700, 600, 800, 600, 900, 600)
r2a, r2b = res_v(700, 600, "R2", "1Meg")
c1a, c1b = cap_v(800, 600, "C1", "15p")
r3a, r3b = res_v(900, 600, "R3", "10Meg")
for p in (r2b, c1b, r3b):
    wire(p[0], p[1], p[0], p[1] + 30)
    flag(p[0], p[1] + 30, "0")
wire(900, 600, 1038, 600, 1038, 632)
u1 = opa5(1150, 600, "U1")
wire(*u1["OUT"], 1400, 600)
wire(1400, 600, 1400, 400, 1038, 400, 1038, 568)
wire(1400, 600, 1450, 600)
r4a, r4b = res_h(1450, 600, "R4", "50")
wire(1530, 600, 1668, 600)
j2 = conn2(1750, 568, "J2", left=True)
wire(1668, 536, 1668, 506)
flag(1668, 506, "0")
flag(700, 600, "X")
flag(1400, 600, "BUF")
wire(1150, 488, 1150, 430, 1200, 430)
flag(1200, 430, "VCC")
wire(1150, 712, 1150, 770, 1100, 770)
flag(1100, 770, "VEE")

# ---------------------------------------------------------------------------
# TLV3501 zero-cross comparator, U5 at (1550,1100)
# ---------------------------------------------------------------------------
# AC-coupled 0.5x divider and 2.5 V bias, aligned with U5 inputs
wire(1400, 600, 1400, 760, 1200, 760)
c12a, c12b = cap_v(1200, 760, "C12", "10u")
r16a, r16b = res_v(1200, 864, "R16", "10k")
wire(1200, 824, 1200, 864)
wire(1200, 944, 1200, 1068)
r17a, r17b = res_v(1200, 1068, "R17", "10k")
wire(1200, 1148, 1200, 1160)
r18a, r18b = res_v(1100, 1068, "R18", "10k")
wire(1100, 1068, 1100, 1038)
flag(1100, 1038, "+5V")
wire(1100, 1148, 1100, 1160, 1200, 1160)
r19a, r19b = res_v(1200, 1180, "R19", "10k")
wire(1200, 1160, 1200, 1180)
wire(1200, 1260, 1200, 1290)
flag(1200, 1290, "0")
c13a, c13b = cap_v(1300, 1180, "C13", "10u")
wire(1300, 1160, 1300, 1180)
wire(1300, 1244, 1300, 1274)
flag(1300, 1274, "0")

u5 = opa5(1550, 1100, "U5", kind="CMP6")
wire(1200, 1068, 1438, 1068)
wire(1200, 1160, 1400, 1160, 1400, 1132, 1438, 1132)
wire(1662, 1100, 1750, 1100)
r14a, r14b = res_h(1750, 1100, "R14", "10k")
wire(1830, 1100, 2000, 1100, 2000, 1200, 2448, 1200)
r20a, r20b = res_v(1900, 1100, "R20", "20k")
wire(1900, 1100, 1900, 1180, 1900, 1200)
flag(1900, 1200, "0")
flag(1900, 1100, "ZC")
wire(1550, 988, 1550, 930)
wire(1550, 930, 1600, 930)
flag(1600, 930, "+5V")
wire(1550, 1212, 1550, 1270)
flag(1550, 1270, "0")
wire(1598, 1212, 1598, 1250)
flag(1598, 1250, "0")

# ---------------------------------------------------------------------------
# CD4046, U6 at (2600,1380)
# ---------------------------------------------------------------------------
u6 = cd4046(2600, 1380, "U6")
for pin, dx, dy, net in [
    ("COMP", -50, 0, "Q2"), ("VCO_IN", -50, 0, "PLL_CTRL"),
    ("C1A", -50, 0, "C1A"), ("C1B", -50, 0, "C1B"),
    ("R1", -50, 0, "R1"), ("R2", -50, 0, "R2"),
    ("INH", -50, 0, "0"), ("PCP", -50, 0, "0"), ("PC1", -50, 0, "0"),
    ("PC2_OUT", 50, 0, "PLL_CP"),
    ("DEMOD", 50, 0, "DEM"), ("ZENER", 50, 0, "ZEN"),
    ("VDD", 50, 0, "+5V"), ("VSS", 50, 0, "0"),
]:
    stub(u6[pin], dx, dy, net)

# Timing components at U6 left, short labels
wire(2050, 1720, 2050, 1750)
flag(2050, 1720, "C1A")
c_t = cap_v(2050, 1750, "C1T", "1n")
wire(2050, 1814, 2050, 1844)
flag(2050, 1844, "C1B")
wire(2200, 1720, 2200, 1750)
flag(2200, 1720, "R1")
r_t1 = res_v(2200, 1750, "R1ext", "31.1k")
wire(2200, 1830, 2200, 1860)
flag(2200, 1860, "0")
wire(2300, 1720, 2300, 1750)
flag(2300, 1720, "R2")
r_t2 = res_v(2300, 1750, "R2ext", "100k")
wire(2300, 1830, 2300, 1860)
flag(2300, 1860, "0")

# Loop filter: CP -> Rzero -> CTRL, Cmain/Cripple/Rleak shunts (no U-turn)
wire(2500, 1670, 2500, 1700)
flag(2500, 1670, "PLL_CP")
r_z = res_v(2500, 1700, "Rzero", "4.7k")
wire(2500, 1780, 2600, 1780, 2850, 1780)
flag(2850, 1780, "PLL_CTRL")
c_m = cap_v(2500, 1780, "Cmain", "220n")
wire(2500, 1844, 2500, 1874)
flag(2500, 1874, "0")
wire(2400, 1670, 2400, 1700)
flag(2400, 1670, "PLL_CP")
c_cr = cap_v(2400, 1700, "Cripple", "4.7n")
wire(2400, 1764, 2400, 1794)
flag(2400, 1794, "0")
r_lk = res_v(2600, 1780, "Rleak", "1G")
wire(2600, 1860, 2600, 1890)
flag(2600, 1890, "0")
wire(2700, 1910, 2700, 1940)
flag(2700, 1910, "DEM")
r_dem = res_v(2700, 1940, "Rdem", "100k")
wire(2700, 2020, 2700, 2050)
flag(2700, 2050, "0")
wire(2800, 1910, 2800, 1940)
flag(2800, 1910, "ZEN")
r_zen = res_v(2800, 1940, "Rzen", "100k")
wire(2800, 2020, 2800, 2050)
flag(2800, 2050, "0")

text(2200, 1620, "Loop filter / timing", directive=False)

# ---------------------------------------------------------------------------
# 74HC74 divide-by-4, U7 at (3700,1305)
# ---------------------------------------------------------------------------
u7 = hc74(3300, 1380, "U7")
for pin, dx, net in [
    ("CLR1", -50, "RST"), ("CLR2", -50, "RST"),
    ("PRE1", -50, "0"), ("PRE2", -50, "0"),
    ("D1", -50, "Q1B"), ("D2", -50, "Q2B"),
    ("CLK2", -50, "Q1"),
    ("Q1", 50, "Q1"), ("Q1B", 50, "Q1B"),
    ("Q2", 50, "Q2"), ("Q2B", 50, "Q2B"),
    ("VCC", 50, "+5V"), ("GND", 50, "0"),
]:
    stub(u7[pin], dx, 0, net)

# Direct PLL interconnect (VCO -> CLK1, Q1/Q1B/Q2 -> XOR inputs)
wire(2752, 1230, 3000, 1230, 3000, 1305, 3148, 1305)
wire(3502, 1230, 3650, 1230, 3650, 1255, 3798, 1255)
wire(3502, 1350, 3550, 1350, 3550, 1420, 3800, 1420, 3800, 1205, 3798, 1205)
wire(3550, 1350, 3700, 1350, 3700, 1305, 3798, 1305)

# Power-on reset: C from +5 to RST, R from RST to ground (single vertical)
wire(3000, 1470, 3000, 1500)
flag(3000, 1470, "+5V")
c_rst = cap_v(3000, 1500, "C_RST", "100n")
wire(3000, 1564, 3060, 1564)
flag(3060, 1564, "RST")
r_rst = res_v(3000, 1564, "R_RST", "10k")
wire(3000, 1644, 3000, 1674)
flag(3000, 1674, "0")
text(2850, 1440, "Power-on reset", directive=False)

# ---------------------------------------------------------------------------
# 74HC86 quadrature / 2f, U8 at (4350,1305)
# ---------------------------------------------------------------------------
u8 = hc86(3950, 1380, "U8")
for pin, dx, net in [
    ("2B", -50, "Y90"),
    ("3A", -50, "0"), ("3B", -50, "0"), ("4A", -50, "0"), ("4B", -50, "0"),
    ("1Y", 50, "Y90"), ("2Y", 50, "Y2"),
    ("3Y", 50, "SP3"), ("4Y", 50, "SP4"),
    ("VCC", 50, "+5V"), ("GND", 50, "0"),
]:
    stub(u8[pin], dx, 0, net)
wire(4850, 1275, 4850, 1305)
flag(4850, 1275, "SP3")
r_sp3 = res_v(4850, 1305, "R_SP3", "100k")
wire(4850, 1385, 4850, 1415)
flag(4850, 1415, "0")
wire(4950, 1335, 4950, 1365)
flag(4950, 1335, "SP4")
r_sp4 = res_v(4950, 1365, "R_SP4", "100k")
wire(4950, 1445, 4950, 1475)
flag(4950, 1475, "0")

# ---------------------------------------------------------------------------
# All-pass 90 deg for A3, U4 at (4250,1900)
# ---------------------------------------------------------------------------
u4 = opa5(4700, 1800, "U4")
flag(3900, 1700, "Y2")
wire(3900, 1700, 3950, 1700)
c_ap = cap_h(3950, 1700, "C_AP", "100n")
wire(4014, 1700, 4080, 1700)
r_ap1 = res_h(4080, 1700, "R_AP1", "10k")
wire(4160, 1700, 4220, 1700, 4220, 1768, 4588, 1768)
r_ap2 = res_h(4520, 1580, "R_AP2", "10k")
wire(4588, 1768, 4588, 1720, 4520, 1720, 4520, 1580)
wire(4600, 1580, 4812, 1580, 4812, 1800)
wire(4080, 1700, 4080, 1832, 4360, 1832)
c_ap1 = cap_h(4360, 1832, "C_AP1", "390p")
wire(4424, 1832, 4588, 1832)
r_ap3 = res_v(4500, 1832, "R_AP3", "10k")
wire(4500, 1912, 4500, 1942)
flag(4500, 1942, "0")
wire(4700, 1688, 4700, 1640, 4750, 1640)
flag(4750, 1640, "+12V")
wire(4700, 1912, 4700, 1950, 4750, 1950)
flag(4750, 1950, "-12V")
flag(4812, 1800, "Y2_AP")

# ---------------------------------------------------------------------------
# ADG1409 selector, U9 at (2900,2350)
# ---------------------------------------------------------------------------
u9 = adg1409(2900, 2350, "U9")
for pin, dx, net in [
    ("A0", -50, "A0"), ("A1", -50, "A1"), ("EN", -50, "+3V3"),
    ("S1", -50, "Q2"), ("S2", -50, "Y90"), ("S3", -50, "Y2_AP"), ("S4", -50, "Y2"),
    ("VDD", 50, "+12V"), ("VSS", 50, "-12V"), ("GND", 50, "0"),
]:
    stub(u9[pin], dx, 0, net)
# D is wired to the reconstruction filter below

# ---------------------------------------------------------------------------
# Sallen-Key reconstruction filter, U2 at (3700,2800)
wire(3052, 2230, 3050, 2230, 3050, 2600, 3100, 2600)
c_f0 = cap_h(3100, 2600, "C_F0", "1u")
wire(3164, 2600, 3220, 2600)
wire(3164, 2600, 3164, 2700)
r_f0 = res_v(3164, 2700, "R_F0", "1k")
wire(3164, 2780, 3164, 2810)
flag(3164, 2810, "0")
r_f1 = res_h(3220, 2600, "R_F1", "10k")
wire(3300, 2600, 3320, 2600)
r_f2 = res_h(3320, 2600, "R_F2", "10k")
wire(3400, 2600, 3420, 2600)
c_f2 = cap_v(3420, 2600, "C_F2", "560p")
wire(3420, 2664, 3420, 2694)
flag(3420, 2694, "0")
# C1 from A to OUT, routed above the op-amp
wire(3320, 2600, 3320, 2500, 3384, 2500)
c_f1 = cap_h(3384, 2500, "C_F1", "1.1n")
wire(3448, 2500, 3812, 2500, 3812, 2800)
# B -> IN+ (avoid C_F2 body)
wire(3420, 2600, 3520, 2600, 3520, 2832, 3588, 2832)
# IN- -> OUT
wire(3588, 2768, 3550, 2768, 3550, 2600, 3812, 2600)
u2 = opa5(3700, 2800, "U2")
wire(3700, 2688, 3700, 2630, 3750, 2630)
flag(3750, 2630, "+12V")
wire(3700, 2912, 3700, 2960, 3800, 2960)
flag(3800, 2960, "-12V")
flag(3812, 2800, "FILT")

# MCP41010 VGA, U3 at (4300,2800), pot U10 at (3900,2250)
u10 = mcp41010(3900, 2250, "U10")
lines.append("SYMATTR SpiceLine POS=38")
for pin, dx, net in [
    ("CS", -50, "CS"), ("SCK", -50, "SCK"), ("SI", -50, "SI"), ("VSS", -50, "0"),
    ("VDD", 50, "+5V"), ("PA", 50, "VGA_OUT"), ("PW", 50, "VGA_SUM"),
]:
    stub(u10[pin], dx, 0, net)
wire(4012, 2250, 4012, 2290)
wire(4012, 2290, 4062, 2290)
flag(4062, 2290, "VGA_SUM")

wire(3812, 2800, 3900, 2800)
r_v1 = res_h(3900, 2800, "R_V1", "10k")
wire(3980, 2800, 4100, 2800, 4100, 2768, 4188, 2768)
wire(4000, 2768, 4100, 2768)
flag(4000, 2768, "VGA_SUM")
u3 = opa5(4300, 2800, "U3")
wire(4188, 2832, 4130, 2832, 4130, 2900)
flag(4130, 2900, "0")
wire(4300, 2688, 4300, 2630, 4400, 2630)
flag(4400, 2630, "+12V")
wire(4300, 2912, 4300, 2960, 4400, 2960)
flag(4400, 2960, "-12V")
wire(4412, 2800, 4412, 2730, 4462, 2730)
flag(4462, 2730, "VGA_OUT")
wire(4412, 2800, 4470, 2800)
r_v2 = res_h(4470, 2800, "R_V2", "50")
wire(4550, 2800, 4560, 2800)
r_v3 = res_v(4560, 2800, "R_V3", "1Meg")
wire(4560, 2880, 4560, 2910)
flag(4560, 2910, "0")
c_v = cap_v(4620, 2800, "C_V", "15p")
wire(4620, 2864, 4620, 2894)
flag(4620, 2894, "0")
wire(4560, 2800, 4668, 2800)
j3 = conn2(4750, 2768, "J3", left=True)
wire(4668, 2800, *j3["SIG"])
wire(4668, 2736, 4668, 2706)
flag(4668, 2706, "0")
flag(4560, 2800, "Y")

# ---------------------------------------------------------------------------
# Power / control connectors, y = 3100
# ---------------------------------------------------------------------------
j4 = conn5(300, 3100, "J4")
for pin, net in [("1", "+12V"), ("2", "-12V"), ("3", "+5V"), ("4", "+3V3"), ("5", "0")]:
    stub(j4[pin], 50, 0, net)

j5 = conn5(800, 3100, "J5", kind="CONN_5S")
for pin, net in [("1", "A0"), ("2", "A1"), ("3", "EN"), ("4", "CS"), ("5", "SCK")]:
    stub(j5[pin], 50, 0, net)

j6 = conn5(1200, 3100, "J6", kind="CONN_5S")
for pin, net in [("1", "SI"), ("2", "ZC"), ("3", "RST"), ("4", "+3V3"), ("5", "0")]:
    stub(j6[pin], 50, 0, net)

# Simulation power sources
src_v(1700, 3100, "VCC", "12", hide_value=True, hide_ref=True)
wire(1700, 3100, 1700, 3070)
flag(1700, 3070, "+12V")
wire(1700, 3180, 1700, 3210)
flag(1700, 3210, "0")
src_v(1850, 3100, "VEE", "-12", hide_value=True, hide_ref=True)
wire(1850, 3100, 1850, 3070)
flag(1850, 3070, "-12V")
wire(1850, 3180, 1850, 3210)
flag(1850, 3210, "0")
src_v(2000, 3100, "V5", "5", hide_value=True, hide_ref=True)
wire(2000, 3100, 2000, 3070)
flag(2000, 3070, "+5V")
wire(2000, 3180, 2000, 3210)
flag(2000, 3210, "0")
src_v(2150, 3100, "V33", "3.3", hide_value=True, hide_ref=True)
wire(2150, 3100, 2150, 3070)
flag(2150, 3070, "+3V3")
wire(2150, 3180, 2150, 3210)
flag(2150, 3210, "0")

# Mode-select sources (MCU stand-ins for simulation)
src_v(2800, 3100, "V_A0", "{3.3*SEL_A0}", hide_value=True, hide_ref=True)
wire(2800, 3100, 2800, 3070)
flag(2800, 3070, "A0")
wire(2800, 3180, 2800, 3210)
flag(2800, 3210, "0")
src_v(2950, 3100, "V_A1", "{3.3*SEL_A1}", hide_value=True, hide_ref=True)
wire(2950, 3100, 2950, 3070)
flag(2950, 3070, "A1")
wire(2950, 3180, 2950, 3210)
flag(2950, 3210, "0")

# Bulk/decoupling caps
for x, net, inst in [(2350, "+12V", "C5"), (2450, "-12V", "C6"),
                     (2550, "+5V", "C7"), (2650, "+3V3", "C8")]:
    wire(x, 3070, x, 3100)
    flag(x, 3070, net)
    cap_v(x, 3100, inst, "100n")
    wire(x, 3164, x, 3194)
    flag(x, 3194, "0")

# ---------------------------------------------------------------------------
# Directives
# ---------------------------------------------------------------------------
text(3000, 3260, "2026F A2/A3/A4 real-chip PLL", directive=False)
for i, body in enumerate([
    ".param F_SRC=20.1k",
    ".param A_SRC=2",
    ".param R1VAL=31.1k",
    ".param C1VAL=1n",
    ".param ICP=100u",
    ".param FN=20.1k",
    ".param SEL_A0=1",
    ".param SEL_A1=0",
    ".param POS=0",
    ".lib chip_models.lib",
    ".lib UniversalOpAmp2.lib",
    ".ic V(PLL_CTRL)=2.5",
    ".options plotwinsize=0",
    ".tran 0 20m 0 20n",
    ".save V(SIG_IN) V(X) V(BUF) V(ZC) V(VCO) V(Q1) V(Q2) V(Y90) V(Y2)",
    ".save V(Y2_AP) V(FILT) V(VGA_OUT) V(VGA_SUM) V(Y) V(PLL_CTRL) V(PLL_CP)",
    ".meas TRAN VX_PP PP V(X) FROM 15m TO 20m",
    ".meas TRAN VY_PP PP V(Y) FROM 15m TO 20m",
    ".meas TRAN VCTRL AVG V(PLL_CTRL) FROM 15m TO 20m",
    ".meas TRAN VFILT_PP PP V(FILT) FROM 15m TO 20m",
    ".meas TRAN VY90_PP PP V(Y90) FROM 15m TO 20m",
    ".meas TRAN VY2_PP PP V(Y2) FROM 15m TO 20m",
    ".meas TRAN VQ2_PP PP V(Q2) FROM 15m TO 20m",
    ".meas TRAN VQ2_AVG AVG V(Q2) FROM 15m TO 20m",
    ".meas TRAN VY90_AVG AVG V(Y90) FROM 15m TO 20m",
    ".meas TRAN VY2_AVG AVG V(Y2) FROM 15m TO 20m",
    ".meas TRAN TX WHEN V(X)=0 RISE=300",
    ".meas TRAN TY WHEN V(Y)=0 RISE=300",
    ".meas TRAN VY_AVG AVG V(Y) FROM 15m TO 20m",
    ".four 20.1k V(Y)",
]):
    text(3000, 3300 + i * 24, body, directive=True)

# Block notes (kept short)
for x, y, s in [
    (700, 500, "X input / monitor"),
    (1500, 860, "TLV3501 zero-cross"),
    (2600, 1050, "CD4046 PLL 4x"),
    (3700, 1030, "74HC74 /4"),
    (4350, 1030, "74HC86 quad / 2f"),
    (2900, 2140, "ADG1409 select"),
    (3200, 2450, "Sallen-Key sine shaper"),
    (3900, 2050, "MCP41010 VGA"),
    (4700, 1520, "All-pass 90 deg (A3)"),
    (800, 2920, "Power / MCU"),
]:
    text(x, y, s, directive=False)

def horizontalize_vertical_flags() -> None:
    """Move flags that sit only on vertical wires onto a short horizontal stub."""
    wire_segs = []
    flag_idx = []
    for k, ln in enumerate(lines):
        q = ln.split()
        if q and q[0] == "WIRE":
            wire_segs.append(tuple(int(v) for v in q[1:5]))
        elif q and q[0] == "FLAG":
            flag_idx.append((k, int(q[1]), int(q[2]), q[3]))

    right = {"Y2_AP", "MUX_OUT", "FILT_IN", "VGA_SUM", "SP4"}
    for k, x, y, net in flag_idx:
        if net == "0":
            continue
        dirs = set()
        for x1, y1, x2, y2 in wire_segs:
            if min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2):
                dx, dy = abs(x2 - x1), abs(y2 - y1)
                if dx > 0 and dy == 0:
                    dirs.add("H")
                elif dy > 0 and dx == 0:
                    dirs.add("V")
        if dirs != {"V"}:
            continue
        nx = x + 60 if net in right else x - 60
        lines.append(f"WIRE {x} {y} {nx} {y}")
        lines[k] = f"FLAG {nx} {y} {net}"


horizontalize_vertical_flags()

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
PINS.write_text(json.dumps(pins, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {OUT} ({len(lines)} lines), {len(pins)} symbols")
