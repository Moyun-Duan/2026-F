#!/usr/bin/env python3
"""Board-level 2026F loop: STM32 board -> AD9910 -> comparators -> FW DPLL.

The board symbol carries the physical header nets.  The STM32 firmware is a
behavioural phase-domain block; its FTW/POW/ASF words pass through 32/16/14-bit
quantisers and a 5 us SPI/IO_UPDATE delay before reaching the AD9910 NCO.
A2/A3 are the physical zero-cross capture nets; the loop's phase estimate is
the same delayed phase (T_CMP = 100 ns).
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"


def sym(lines, kind, x, y, orient, inst, value=None, extra=None, hide_value=False):
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")
    if extra:
        for k, v in extra:
            lines.append(f"SYMATTR {k} {v}")


def flag(lines, x, y, net):
    lines.append(f"FLAG {x} {y} {net}")


def wire(lines, *pts):
    vals = list(pts)
    for i in range(0, len(vals) - 3, 2):
        lines.append(f"WIRE {vals[i]} {vals[i+1]} {vals[i+2]} {vals[i+3]}")


def text(lines, x, y, s, size=2, align="Left"):
    lines.append(f"TEXT {x} {y} {align} {size} {s}")


def directive(lines, x, y, s):
    lines.append(f"TEXT {x} {y} Left 2 !{s}")


def build_ctrl_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 -200 360 200",
         "TEXT 180 -180 Center 2 AD9910 MODULE",
         "TEXT 180 -160 Center 1.2 PHYSICAL SPI + DIGITAL CONTROL PORT"]
    left = [("CS", -128, 5), ("SCLK", -96, 3), ("SDIO", -64, 4),
            ("IO_UPDATE", -32, 6), ("RESET", 0, 7), ("PWR_DWN", 32, 8),
            ("VCC3V3", 96, 1), ("GND", 128, 2)]
    for name, y, order in left:
        L += [f"PIN 0 {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT 12 {y - 3} Left 1.2 {name}"]
    for name, y, order in [("OUT", -96, 9), ("GND2", 96, 10)]:
        L += [f"PIN 360 {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT 348 {y - 3} Right 1.2 {name}"]
    for name, x, order in [("FTW", 80, 11), ("POW", 160, 12), ("ASF", 240, 13)]:
        L += [f"LINE Normal {x} -232 {x} -200", f"PIN {x} -232 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} -218 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel AD9910_CTRL",
          "SYMATTR Description AD9910 module with behavioural NCO control port"]
    return "\n".join(L) + "\n"


CTRL_SUBCKT = """* 2026F board-level AD9910: physical SPI pins + behavioural NCO control port
.subckt AD9910_CTRL vcc3v3 gnd1 sclk sdio cs ioupdate reset pwr_down out gnd2 ftw pow asf
B_ph phase 0 V=idt(2*pi*V(ftw))
B_out out 0 V=2*V(asf)*sin(V(phase)+V(pow))
R1 sclk 0 100k
R2 sdio 0 100k
R3 cs 0 100k
R4 ioupdate 0 100k
R5 reset 0 100k
R6 pwr_down 0 100k
R7 gnd2 0 1
.ends
"""


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    marker = "* 2026F board-level AD9910"
    start = s.find(marker)
    if start >= 0:
        end = s.find(".ends", start)
        s = s[:start] + CTRL_SUBCKT.rstrip() + s[end + len(".ends"):]
    else:
        s = s.rstrip() + "\n\n" + CTRL_SUBCKT
    p.write_text(s, encoding="utf-8")


def build_asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2") -> str:
    L = ["Version 4", "SHEET 1 3600 2800"]
    # board
    sym(L, "STM32F103VET6_BOARD", 200, 200, "R0", "U1")
    bx, by = 200, 200
    board_flags = {
        "B12": (870, 430), "B13": (920, 430), "B15": (920, 470),
        "C6": (870, 510), "C7": (920, 510), "B8": (870, 550),
        "3V3": (920, 630), "5V": (870, 630),
        "A2": (870, 880), "A3": (870, 920),
    }
    flag(L, 920, 630, "3V3")
    flag(L, 920, 590, "0")
    # AD9910 module
    sym(L, "AD9910_CTRL", 1600, 500, "R0", "U2")
    mod_flags = {
        "B12": (1600, 372), "B13": (1600, 404), "B15": (1600, 436),
        "C6": (1600, 468), "C7": (1600, 500), "B8": (1600, 532),
        "3V3": (1600, 596), "0": (1600, 628),
        "FTWD": (1680, 268), "POWD": (1760, 268), "ASFD": (1840, 268),
    }
    for net, (x, y) in mod_flags.items():
        flag(L, x, y, net)
    # STM32 firmware DPLL
    sym(L, "STM32_DPLL", 1000, 1500, "R0", "X1")
    L.append("SYMATTR SpiceLine F_REF={F_DDS} KP={KP} KI={KI}")
    fw = [(828, 1400, "PHI_REF_D"), (828, 1460, "PHI_DDS_D"),
          (828, 1520, "PHASE_CMD"), (828, 1580, "ASF_CMD"),
          (1172, 1400, "FTW"), (1172, 1460, "POW"), (1172, 1520, "ASF")]
    for x, y, net in fw:
        flag(L, x, y, net)
    flag(L, 1000, 1692, "0")
    # phase sources
    sym(L, "bv", 400, 1500, "R0", "B_REF", hide_value=True)
    L.append("SYMATTR Value V=idt(2*pi*{F_DDS})")
    flag(L, 400, 1516, "PHI_REF"); flag(L, 400, 1596, "0")
    sym(L, "bv", 600, 1500, "R0", "B_PHACC", hide_value=True)
    L.append("SYMATTR Value V=idt(2*pi*V(FTWD))")
    flag(L, 600, 1516, "PHI_DDS"); flag(L, 600, 1596, "0")
    sym(L, "bv", 400, 1650, "R0", "B_REF_D", hide_value=True)
    L.append("SYMATTR Value V=delay(V(PHI_REF),{T_CMP})")
    flag(L, 400, 1666, "PHI_REF_D"); flag(L, 400, 1746, "0")
    sym(L, "bv", 600, 1650, "R0", "B_DDS_D", hide_value=True)
    L.append("SYMATTR Value V=delay(V(PHI_DDS),{T_CMP})")
    flag(L, 600, 1666, "PHI_DDS_D"); flag(L, 600, 1746, "0")
    # phase/asf command
    sym(L, "voltage", 400, 1800, "R0", "VPH", "{PHASE_CMD}", hide_value=True)
    flag(L, 400, 1816, "PHASE_CMD"); flag(L, 400, 1896, "0")
    sym(L, "voltage", 400, 1950, "R0", "VAS", "{ASF}", hide_value=True)
    flag(L, 400, 1966, "ASF_CMD"); flag(L, 400, 2046, "0")
    # quantisers / SPI delay
    for x, inst, expr in [
        (1400, "B_FQ", "V=floor(V(FTW)/{F_SYS}*4294967296+0.5)/4294967296*{F_SYS}"),
        (1500, "B_PQ", "V=floor(V(POW)/(2*pi)*65536+0.5)/65536*2*pi"),
        (1600, "B_AQ", "V=floor(V(ASF)*16384+0.5)/16384"),
    ]:
        sym(L, "bv", x, 1250, "R0", inst); L.append(f"SYMATTR Value {expr}")
    for x, y, inst, expr, net in [
        (1400, 1400, "B_FD", "V=delay(V(FTWQ),{T_SPI})", "FTWD"),
        (1500, 1400, "B_PD", "V=delay(V(POWQ),{T_SPI})", "POWD"),
        (1600, 1400, "B_AD", "V=delay(V(ASFQ),{T_SPI})", "ASFD"),
    ]:
        sym(L, "bv", x, y, "R0", inst); L.append(f"SYMATTR Value {expr}")
        flag(L, x, y + 16, net); flag(L, x, y + 96, "0")
    for x, net in [(1400, "FTWQ"), (1500, "POWQ"), (1600, "ASFQ")]:
        flag(L, x, 1266, net); flag(L, x, 1346, "0")
    # X reference and comparators
    sym(L, "voltage", 300, 2100, "R0", "VX", "SINE(0 2 {F_SRC} 0 0 0)", hide_value=True)
    flag(L, 300, 2116, "X"); flag(L, 300, 2196, "0")
    sym(L, "CMP6", 700, 2100, "R0", "U5")
    flag(L, 588, 2132, "X"); flag(L, 588, 2068, "0")
    flag(L, 700, 1988, "5V"); flag(L, 700, 2212, "0"); flag(L, 748, 2212, "0")
    flag(L, 812, 2100, "N_A2")
    sym(L, "bv", 950, 2100, "R0", "B_A2", hide_value=True)
    L.append("SYMATTR Value V=delay(V(N_A2),{T_CMP})")
    flag(L, 950, 2116, "A2"); flag(L, 950, 2196, "0")
    # module out -> buffer -> Y
    wire(L, 1960, 404, 2000, 404, 2000, 532, 2088, 532)
    sym(L, "OPA5", 2200, 500, "R0", "U3")
    wire(L, 2312, 500, 2312, 400, 2088, 400, 2088, 468)
    flag(L, 2200, 388, "+12"); flag(L, 2200, 612, "-12")
    wire(L, 2312, 500, 2440, 500)
    flag(L, 2360, 500, "Y")
    sym(L, "res", 2440, 484, "R0", "RLOAD", "50", hide_value=True)
    flag(L, 2440, 500, "Y"); flag(L, 2440, 580, "0")
    # Y comparator
    sym(L, "CMP6", 2200, 2100, "R0", "U6")
    flag(L, 2088, 2132, "Y"); flag(L, 2088, 2068, "0")
    flag(L, 2200, 1988, "5V"); flag(L, 2200, 2212, "0"); flag(L, 2248, 2212, "0")
    flag(L, 2312, 2100, "N_A3")
    sym(L, "bv", 2450, 2100, "R0", "B_A3", hide_value=True)
    L.append("SYMATTR Value V=delay(V(N_A3),{T_CMP})")
    flag(L, 2450, 2116, "A3"); flag(L, 2450, 2196, "0")
    # supplies
    sym(L, "voltage", 300, 2400, "R0", "V5", "5", hide_value=True)
    flag(L, 300, 2416, "5V"); flag(L, 300, 2496, "0")
    sym(L, "voltage", 2800, 1500, "R0", "V12", "12", hide_value=True)
    flag(L, 2800, 1516, "+12"); flag(L, 2800, 1596, "0")
    sym(L, "voltage", 2800, 1650, "R0", "VEE", "-12", hide_value=True)
    flag(L, 2800, 1666, "-12"); flag(L, 2800, 1746, "0")
    # title / notes
    text(L, 150, 100, f"2026F BOARD-LEVEL LOOP {case}: STM32 -> AD9910 -> COMPARATORS -> FW DPLL", 3)
    text(L, 150, 135, "SPI nets B12..B8 and A2/A3 connect by name; the FW block is the behavioural STM32 control law.", 1.5)
    text(L, 150, 165, "FTW/POW/ASF: 32/16/14-bit quantised, 5 us SPI latency; A2/A3 capture delay 100 ns.", 1.5)
    text(L, 100, 220, "BOARD PIN MAP: B12->CS  B13->SCLK  B15->SDIO  C6->IO_UPDATE  C7->RESET  B8->PWR_DWN", 1.5)
    text(L, 100, 250, "A2/A3 = X/Y zero-cross capture; 3V3/GND power. SPI nets connect to the module flags of the same name.", 1.5)
    text(L, 1380, 1600, "FW: FTW = F_DDS + KP*err + KI*integral(err); POW = PHASE_CMD; ASF = ASF_CMD.", 1.5)
    text(L, 1380, 1630, "err = PHI_REF_D - PHI_DDS_D; 32b FTW @1GS/s, 16b POW, 14b ASF; SPI 5us; capture 100ns.", 1.5)
    for i, d in enumerate([
        ".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
        f".param F_SRC={f_src} F_DDS={f_dds} PHASE_CMD={phase} ASF={asf}",
        ".param F_LOOP=1k ZETA=0.707",
        ".param KP={2*ZETA*F_LOOP} KI={2*pi*F_LOOP*F_LOOP}",
        ".param F_SYS=1G T_SPI=5u T_CMP=100n",
        ".tran 0 5m 4m 100n", ".options plotwinsize=0",
        ".save V(X) V(Y) V(PHI_REF) V(PHI_DDS) V(FTWD) V(POWD) V(ASFD) V(A2) V(A3)",
        ".four {F_DDS} V(Y)",
        ".meas TRAN VXPP PP V(X) FROM 0 TO 1m",
        ".meas TRAN VYPP PP V(Y) FROM 0 TO 1m",
    ]):
        directive(L, 150, 2550 + i * 24, d)
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_CTRL.asy").write_text(build_ctrl_symbol(), encoding="utf-8")
    update_lib()
    cases = [
        ("A2", "20.1k", "20.1k", "pi/2", "1", "board_a2.asc"),
        ("A3", "20.1k", "40.2k", "0", "1", "board_a3.asc"),
        ("A4-0.25", "90.1k", "90.1k", "0", "0.25", "board_a4_025.asc"),
        ("A4-0.50", "90.1k", "90.1k", "0", "0.5", "board_a4_05.asc"),
        ("A4-0.75", "90.1k", "90.1k", "0", "0.75", "board_a4_075.asc"),
        ("A4-1.00", "90.1k", "90.1k", "0", "1", "board_a4_1.asc"),
    ]
    for case, fs, fd, ph, asf, fn in cases:
        (OUT / fn).write_text(build_asc(fs, fd, ph, asf, case), encoding="utf-8")
    print("wrote AD9910_CTRL.asy, updated lib, wrote board_a2/a3/a4 asc")


if __name__ == "__main__":
    main()
