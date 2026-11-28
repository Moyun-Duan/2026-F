"""Build the compact PCB-oriented LTspice schematic for 2026F requirement 1.

Sheet density is close to ref_pII (2400x1400) while keeping the larger
SOT-23-5 and 2x5 module symbols: 3200x2300, rows at y=300/1000/1800.
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "ltspice" / "req1_real_chain" / "req1_real_chain.asc"

lines: list[str] = ["Version 4", "SHEET 1 3200 2300"]


def wire(*coords: int) -> None:
    lines.append("WIRE " + " ".join(str(c) for c in coords))


def flag(x: int, y: int, net: str) -> None:
    lines.append(f"FLAG {x} {y} {net}")


def sym(kind: str, x: int, y: int, orient: str, inst: str, value: str | None = None, hide_value: bool = False, hide_ref: bool = False) -> None:
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if hide_ref:
        lines.append("WINDOW 0 24 96 Invisible 2")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")


def text(x: int, y: int, body: str, directive: bool = False) -> None:
    lines.append(f"TEXT {x} {y} Left 2 {'!' if directive else ';'}{body}")


def res_h(left_x: int, y: int, inst: str, value: str):
    sym("res", left_x + 96, y - 16, "R90", inst, value)
    return (left_x, y), (left_x + 80, y)


def res_v(x: int, top_y: int, inst: str, value: str):
    sym("res", x - 16, top_y - 16, "R0", inst, value)
    return (x, top_y), (x, top_y + 80)


def cap_v(x: int, top_y: int, inst: str, value: str):
    sym("cap", x - 16, top_y, "R0", inst, value)
    return (x, top_y), (x, top_y + 64)


def src_v(x: int, top_y: int, inst: str, value: str, hide_value: bool = False, hide_ref: bool = False):
    sym("voltage", x, top_y - 16, "R0", inst, value, hide_value=hide_value, hide_ref=hide_ref)
    return (x, top_y), (x, top_y + 80)


def sw_h(left_x: int, y: int, inst: str):
    sym("sw", left_x + 96, y, "R90", inst, "SWMOD", hide_value=True)
    return (left_x, y), (left_x + 80, y), (left_x + 16, y - 48), (left_x + 64, y - 48)


def opa5(x: int, y: int, inst: str, kind: str = "OPA5"):
    sym(kind, x, y, "R0", inst, hide_value=True)
    return {
        "out": (x + 112, y),
        "vm": (x, y + 112),
        "inp": (x - 112, y + 32),
        "inn": (x - 112, y - 32),
        "vp": (x, y - 112),
        "shdn": (x + 48, y + 112),
    }


def adg419(x: int, y: int, inst: str):
    sym("ADG419", x, y, "R0", inst, hide_value=True)
    return {
        "d": (x + 112, y),
        "s1": (x - 112, y + 64),
        "s2": (x - 112, y),
        "inn": (x - 112, y - 64),
        "vdd": (x + 48, y - 112),
        "vl": (x - 48, y - 112),
        "vss": (x - 48, y + 112),
        "gnd": (x + 48, y + 112),
    }


# ---------------------------------------------------------------------------
# MAIN row, y = 300
# ---------------------------------------------------------------------------
src_v(130, 80, "V1", "SINE(0 {A_SRC} {F_SRC} 0 0 0)", hide_value=True)
wire(130, 80, 130, 50)
sym("CONN_2", 200, 268, "R0", "J1")
r1l, r1r = res_h(400, 300, "R1", "50")
r2t, r2b = res_v(550, 330, "R2", "1Meg")
c1t, c1b = cap_v(680, 330, "C1", "15p")
r3t, r3b = res_v(770, 330, "R3", "10Meg")

u1 = opa5(950, 300, "U1")
r10t, r10b = res_v(1300, 332, "R10", "1Meg")
u3 = opa5(1500, 300, "U3")
r11l, r11r = res_h(1750, 300, "R11", "50")
r12t, r12b = res_v(1950, 330, "R12", "1Meg")
c4t, c4b = cap_v(2050, 330, "C4", "15p")
r13t, r13b = res_v(1850, 330, "R13", "10Meg")
sym("CONN_2_L", 2200, 268, "R0", "J3")

# J1 SIG -> R1; V1 drives the same SIG_IN net.
wire(282, 300, *r1l)
wire(*r1r, 550, 300)
wire(550, 300, 680, 300)
wire(680, 300, 838, 300)
wire(550, 300, 550, 330)
wire(680, 300, 680, 330)
wire(770, 300, 770, 330)
wire(838, 300, *u1["inp"])
wire(*u1["out"], 1130, 300)
wire(1130, 300, 1130, 60)
wire(1130, 60, 850, 60)
wire(850, 60, 850, 268)
wire(850, 268, *u1["inn"])
wire(1300, 332, *u3["inp"])
wire(*u3["out"], 1690, 300)
wire(1690, 300, 1690, 60)
wire(1690, 60, 1330, 60)
wire(1330, 60, 1330, 268)
wire(1330, 268, *u3["inn"])
wire(*u3["out"], *r11l)
wire(*r11r, 1950, 300)
wire(1950, 300, 1950, 330)
wire(1950, 300, 2050, 300)
wire(2050, 300, 2050, 330)
wire(2050, 300, 2118, 300)
wire(1850, 300, 1850, 330)
wire(1850, 410, 1850, 440)
wire(282, 236, 282, 206)
wire(2118, 236, 2118, 206)

# Op-amp power and S1 control labels.
wire(*u1["vp"], 950, 120)
wire(950, 120, 1000, 120)
wire(*u1["vm"], 950, 480)
wire(950, 480, 1000, 480)
wire(*u3["vp"], 1500, 120)
wire(1500, 120, 1550, 120)
wire(*u3["vm"], 1500, 480)
wire(1500, 480, 1550, 480)

# ---------------------------------------------------------------------------
# AD9910 row, y = 1000
# ---------------------------------------------------------------------------
sym("AD9910_MOD", 350, 1000, "R0", "J2", hide_value=True)
j2 = {
    "vcc": (158, 1210), "gnd": (158, 1150), "sclk": (158, 1090),
    "sdio": (158, 1030), "cs": (158, 970), "ioupd": (158, 910),
    "reset": (158, 850), "pwrdn": (158, 790),
    "out": (542, 1060), "gnd2": (542, 940),
}
r4l, r4r = res_h(800, 1000, "R4", "50")
r5l, r5r = res_h(1000, 1000, "R5", "100")
c2t, c2b = cap_v(1200, 1030, "C2", "1n")
r6t, r6b = res_v(1280, 1030, "R6", "1Meg")
u2 = opa5(1550, 1000, "U2")
r7l, r7r = res_h(1330, 880, "R7", "1k")
r8l, r8r = res_h(1450, 780, "R8", "3k")
u5 = adg419(1950, 1000, "U5")

wire(*j2["vcc"], 100, 1210)
wire(*j2["gnd"], 100, 1150)
wire(*j2["sclk"], 100, 1090)
wire(*j2["sdio"], 100, 1030)
wire(*j2["cs"], 100, 970)
wire(*j2["ioupd"], 100, 910)
wire(*j2["reset"], 100, 850)
wire(*j2["pwrdn"], 100, 790)
wire(*j2["out"], 600, 1060)
wire(600, 1060, 600, 1000)
wire(600, 1000, *r4l)
wire(*j2["gnd2"], 600, 940)
wire(*r4r, *r5l)
wire(*r5r, 1200, 1000)
wire(1200, 1000, 1280, 1000)
wire(1200, 1000, 1200, 1030)
wire(1280, 1000, 1280, 1030)
wire(1280, 1000, 1320, 1000)
wire(1320, 1000, 1320, 1032)
wire(1320, 1032, *u2["inp"])
wire(*r7r, 1438, 880)
wire(*r7l, 1300, 880)
wire(*u2["inn"], 1438, 780)
wire(1438, 780, *r8l)
wire(*r8r, 1700, 780)
wire(1700, 780, 1700, 1000)
wire(*u2["out"], 1838, 1000)

wire(*u2["vp"], 1550, 858)
wire(*u2["vm"], 1550, 1142)

# ADG419 to the right of U2: D=SEL, S1=BUF, S2=DDSG, IN=MODE.
wire(*u5["s1"], 1780, 1064)
wire(*u5["d"], 2120, 1000)
wire(*u5["inn"], 1780, 936)
wire(*u5["vdd"], 1998, 828)
wire(*u5["vl"], 1902, 828)
wire(*u5["vss"], 1902, 1172)
wire(*u5["gnd"], 1998, 1172)
flag(100, 1210, "+3V3")
flag(100, 1150, "0")
flag(100, 1090, "SPI_SCLK")
flag(100, 1030, "SPI_SDIO")
flag(100, 970, "DDS_CS")
flag(100, 910, "DDS_IO_UPD")
flag(100, 850, "DDS_RESET")
flag(100, 790, "DDS_PWR_DWN")
flag(600, 940, "0")

# ---------------------------------------------------------------------------
# POWER / CONTROL row, y = 1800
# ---------------------------------------------------------------------------
sym("CONN_5", 200, 1800, "R0", "J4")
for y in (1928, 1864, 1800, 1736, 1672):
    wire(282, y, 332, y)
src_v(450, 1800, "VCC", "12")
cap_v(550, 1800, "C5", "10u")
cap_v(650, 1800, "C6", "100n")
src_v(800, 1800, "VEE", "-12")
cap_v(900, 1800, "C7", "10u")
cap_v(1000, 1800, "C8", "100n")
src_v(1150, 1800, "V33", "3.3")
cap_v(1250, 1800, "C9", "10u")
cap_v(1350, 1800, "C10", "100n")
src_v(1450, 1800, "V5", "5")
cap_v(1550, 1800, "C11", "100n")
src_v(1650, 1800, "V2", "{3.3*MODE}", hide_value=True, hide_ref=True)
r15t, r15b = res_v(1680, 1760, "R15", "100k")

# Local power rails: each group is one net; capacitors are in parallel.
# The rail is offset from the component pins, with a short stub at every port.
wire(450, 1760, 650, 1760)
wire(800, 1760, 1000, 1760)
wire(1150, 1760, 1350, 1760)
wire(1450, 1760, 1550, 1760)
for x in (450, 550, 650, 800, 900, 1000, 1150, 1250, 1350, 1450, 1550):
    wire(x, 1800, x, 1760)
wire(1650, 1800, 1650, 1760)
wire(1650, 1760, 1680, 1760)
wire(1680, 1840, 1680, 1870)

# Ground-side stubs so no component pin sits directly on a ground flag.
for x, y in [
    (450, 1880), (550, 1864), (650, 1864),
    (800, 1880), (900, 1864), (1000, 1864),
    (1150, 1880), (1250, 1864), (1350, 1864),
    (1450, 1880), (1550, 1864), (1650, 1880),
]:
    wire(x, y, x, y + 30)

u4 = opa5(1950, 1800, "U4", kind="CMP6")
r14l, r14r = res_h(2150, 1800, "R14", "10k")
r20t, r20b = res_v(2300, 1800, "R20", "20k")
wire(*u4["out"], *r14l)
wire(*r14r, 2300, 1800)
wire(2300, 1880, 2300, 1910)
wire(*u4["inp"], 1810, 1832)
wire(*u4["inn"], 1810, 1768)
wire(*u4["vp"], 1950, 1688)
wire(1950, 1688, 1950, 1620)
wire(1950, 1620, 2050, 1620)
wire(2050, 1620, 2150, 1620)
cap_v(2150, 1620, "C14", "100n")
wire(2150, 1684, 2150, 1714)
wire(*u4["vm"], 1950, 1912)
wire(1950, 1912, 1950, 1980)
wire(1950, 1980, 2050, 1980)
wire(*u4["shdn"], 1998, 1942)
flag(1998, 1942, "0")

# ---------------------------------------------------------------------------
# Net labels
# ---------------------------------------------------------------------------
flag(130, 50, "SIG_IN")
flag(350, 300, "SIG_IN")
flag(282, 206, "0")
flag(2118, 206, "0")
flag(1850, 440, "0")
flag(550, 300, "X")
flag(1080, 300, "BUF")
flag(1340, 332, "SEL")
flag(1950, 300, "Y")

flag(600, 1000, "AD9910_OUT")
flag(940, 1000, "DDS_RAW")
flag(1160, 1000, "DDSF")
flag(1720, 1000, "DDSG")
flag(1780, 1064, "BUF")
flag(1780, 936, "MODE")
flag(2120, 1000, "SEL")
flag(1998, 828, "VCC")
flag(1902, 828, "+5V")
flag(1902, 1172, "VEE")
flag(1998, 1172, "0")

flag(1000, 120, "VCC")
flag(1000, 480, "VEE")
flag(1550, 120, "VCC")
flag(1550, 480, "VEE")
flag(1550, 858, "VCC")
flag(1550, 1142, "VEE")
flag(1300, 880, "0")

flag(332, 1928, "VCC")
flag(332, 1864, "VEE")
flag(332, 1800, "+5V")
flag(332, 1736, "+3V3")
flag(332, 1672, "0")
flag(450, 1760, "VCC")
flag(800, 1760, "VEE")
flag(1150, 1760, "+3V3")
flag(450, 1910, "0")
flag(550, 1894, "0")
flag(650, 1894, "0")
flag(800, 1910, "0")
flag(900, 1894, "0")
flag(1000, 1894, "0")
flag(1150, 1910, "0")
flag(1250, 1894, "0")
flag(1350, 1894, "0")
flag(1450, 1760, "+5V")
flag(1450, 1910, "0")
flag(1550, 1894, "0")
flag(1650, 1760, "MODE")
flag(1650, 1910, "0")
flag(1680, 1870, "0")

flag(1810, 1832, "CMPP")
flag(1810, 1768, "CMPN")
flag(2050, 1620, "+5V")
flag(2050, 1980, "0")
flag(2150, 1714, "0")
flag(2300, 1800, "ZC")
flag(2300, 1910, "0")

# U4 input conditioning: AC-coupled 0.5x divider, 2.5 V bias.
c12t, c12b = cap_v(2500, 1490, "C12", "10u")
r16t, r16b = res_v(2500, 1590, "R16", "10k")
r17t, r17b = res_v(2500, 1690, "R17", "10k")
r18t, r18b = res_v(2600, 1490, "R18", "10k")
r19t, r19b = res_v(2600, 1590, "R19", "10k")
c13t, c13b = cap_v(2680, 1580, "C13", "10u")
wire(2500, 1450, 2500, 1490)
wire(2500, 1554, 2500, 1590)
wire(2500, 1670, 2500, 1690)
wire(2500, 1770, 2500, 1790)
wire(2600, 1450, 2600, 1490)
wire(2600, 1570, 2600, 1590)
wire(2600, 1580, 2680, 1580)
wire(2600, 1670, 2600, 1700)
wire(2680, 1644, 2680, 1674)
flag(2500, 1450, "BUF")
wire(2500, 1680, 2440, 1680)
flag(2440, 1680, "CMPP")
wire(2500, 1790, 2440, 1790)
flag(2440, 1790, "CMPN")
flag(2600, 1450, "+5V")
wire(2600, 1580, 2540, 1580)
flag(2540, 1580, "CMPN")
flag(2600, 1700, "0")
flag(2680, 1674, "0")

for x, y in [
    (130, 160),    # V1
    (550, 410),    # R2
    (680, 394),    # C1
    (770, 410),    # R3
    (1300, 412),   # R10
    (1950, 410),   # R12
    (2050, 394),   # C4
    (1200, 1094),  # C2
    (1280, 1110),  # R6
]:
    wire(x, y, x, y + 30)
    flag(x, y + 30, "0")

# ---------------------------------------------------------------------------
# Directives
# ---------------------------------------------------------------------------
text(2400, 100, ".param F_SRC=1k", True)
text(2400, 140, ".param A_SRC=2", True)
text(2400, 180, ".param F_DDS=1k", True)
text(2400, 220, ".param PHI_DDS=0", True)
text(2400, 260, ".param A_DDS=0.5", True)
text(2400, 300, ".param MODE=0", True)
text(2400, 340, ".ic V(CMPP)=2.5 V(CMPN)=2.5", True)
text(2400, 380, ".options plotwinsize=0", True)
text(2400, 420, ".save V(X) V(Y) V(BUF) V(DDSG) V(SEL) V(ZC) V(CMPP) V(CMPN)", True)
text(2400, 460, ".tran 0 5m 0 1u", True)
text(2400, 500, ".meas TRAN Vx_PP PP V(X) FROM 1m TO 5m", True)
text(2400, 540, ".meas TRAN Vy_PP PP V(Y) FROM 1m TO 5m", True)
text(2400, 580, ".meas TRAN Vbuf_PP PP V(BUF) FROM 1m TO 5m", True)
text(2400, 620, ".meas TRAN Vddsg_PP PP V(DDSG) FROM 1m TO 5m", True)
text(2400, 660, ".lib UniversalOpAmp2.lib", True)
text(2400, 740, ".lib req1_models.lib", True)

OUT.write_text("\n".join(lines) + "\n", encoding="ascii")
print(OUT)
