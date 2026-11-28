#!/usr/bin/env python3
"""Clean board-level ASC: physical blocks + a text box of firmware equations."""

from __future__ import annotations

import build_board_sim as base

OUT = base.OUT


def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2") -> str:
    L = ["Version 4", "SHEET 1 3600 2800"]
    # board
    base.sym(L, "STM32F103VET6_BOARD", 200, 300, "R0", "U1")
    base.flag(L, 920, 730, "3V3")
    base.flag(L, 920, 690, "0")
    # module
    base.sym(L, "AD9910_CTRL", 1600, 500, "R0", "U2")
    for net, x, y in [
        ("B12", 1600, 372), ("B13", 1600, 404), ("B15", 1600, 436),
        ("C6", 1600, 468), ("C7", 1600, 500), ("B8", 1600, 532),
        ("3V3", 1600, 596), ("0", 1600, 628),
        ("FTWD", 1680, 268), ("POWD", 1760, 268), ("ASFD", 1840, 268),
    ]:
        base.flag(L, x, y, net)
    # firmware block
    base.sym(L, "STM32_DPLL", 1000, 1500, "R0", "X1")
    L.append("SYMATTR SpiceLine F_REF={F_DDS} KP={KP} KI={KI}")
    for x, y, net in [
        (828, 1400, "PHI_REF_D"), (828, 1460, "PHI_DDS_D"),
        (828, 1520, "PHASE_CMD"), (828, 1580, "ASF_CMD"),
        (1172, 1400, "FTW"), (1172, 1460, "POW"), (1172, 1520, "ASF"),
    ]:
        base.flag(L, x, y, net)
    base.flag(L, 1000, 1692, "0")
    # command sources
    base.sym(L, "voltage", 400, 1800, "R0", "VPH", "{PHASE_CMD}", hide_value=True)
    base.flag(L, 400, 1816, "PHASE_CMD"); base.flag(L, 400, 1896, "0")
    base.sym(L, "voltage", 400, 1950, "R0", "VAS", "{ASF}", hide_value=True)
    base.flag(L, 400, 1966, "ASF_CMD"); base.flag(L, 400, 2046, "0")
    # firmware / control equations as a text box
    L += ["RECTANGLE Normal 1350 1150 2750 1480",
          f"TEXT 1360 1125 Left 2 FIRMWARE / CONTROL MODEL (B-SOURCES)"]
    eqs = [
        "B_REF PHI_REF 0 V=idt(2*pi*{F_DDS})",
        "B_PHACC PHI_DDS 0 V=idt(2*pi*V(FTWD))",
        "B_REF_D PHI_REF_D 0 V=delay(V(PHI_REF),{T_CMP})",
        "B_DDS_D PHI_DDS_D 0 V=delay(V(PHI_DDS),{T_CMP})",
        "B_FQ FTWQ 0 V=floor(V(FTW)/{F_SYS}*4294967296+0.5)/4294967296*{F_SYS}",
        "B_PQ POWQ 0 V=floor(V(POW)/(2*pi)*65536+0.5)/65536*2*pi",
        "B_AQ ASFQ 0 V=floor(V(ASF)*16384+0.5)/16384",
        "B_FD FTWD 0 V=delay(V(FTWQ),{T_SPI})",
        "B_PD POWD 0 V=delay(V(POWQ),{T_SPI})",
        "B_AD ASFD 0 V=delay(V(ASFQ),{T_SPI})",
        "B_A2 A2 0 V=delay(V(N_A2),{T_CMP})",
        "B_A3 A3 0 V=delay(V(N_A3),{T_CMP})",
    ]
    for i, eq in enumerate(eqs):
        L.append(f"TEXT 1360 {1180 + i * 24} Left 1.5 !{eq}")
    # board A2/A3 capture nets
    base.flag(L, 870, 980, "A2"); base.flag(L, 870, 1020, "A3")
    # X source / comparator
    base.sym(L, "voltage", 300, 2100, "R0", "VX", "SINE(0 2 {F_SRC} 0 0 0)", hide_value=True)
    base.flag(L, 300, 2116, "X"); base.flag(L, 300, 2196, "0")
    base.sym(L, "CMP6", 700, 2100, "R0", "U5")
    base.flag(L, 588, 2132, "X"); base.flag(L, 588, 2068, "0")
    base.flag(L, 700, 1988, "5V"); base.flag(L, 700, 2212, "0"); base.flag(L, 748, 2212, "0")
    base.flag(L, 812, 2100, "N_A2")
    # module -> buffer -> Y
    base.wire(L, 1960, 404, 2000, 404, 2000, 532, 2088, 532)
    base.sym(L, "OPA5", 2200, 500, "R0", "U3")
    base.wire(L, 2312, 500, 2312, 400, 2088, 400, 2088, 468)
    base.flag(L, 2200, 388, "+12"); base.flag(L, 2200, 612, "-12")
    base.wire(L, 2312, 500, 2440, 500)
    base.flag(L, 2360, 500, "Y")
    base.sym(L, "res", 2440, 484, "R0", "RLOAD", "50", hide_value=True)
    base.flag(L, 2440, 500, "Y"); base.flag(L, 2440, 580, "0")
    # Y comparator
    base.sym(L, "CMP6", 2200, 2100, "R0", "U6")
    base.flag(L, 2088, 2132, "Y"); base.flag(L, 2088, 2068, "0")
    base.flag(L, 2200, 1988, "5V"); base.flag(L, 2200, 2212, "0"); base.flag(L, 2248, 2212, "0")
    base.flag(L, 2312, 2100, "N_A3")
    # supplies
    base.sym(L, "voltage", 300, 2400, "R0", "V5", "5", hide_value=True)
    base.flag(L, 300, 2416, "5V"); base.flag(L, 300, 2496, "0")
    base.sym(L, "voltage", 2800, 1500, "R0", "V12", "12", hide_value=True)
    base.flag(L, 2800, 1516, "+12"); base.flag(L, 2800, 1596, "0")
    base.sym(L, "voltage", 2800, 1650, "R0", "VEE", "-12", hide_value=True)
    base.flag(L, 2800, 1666, "-12"); base.flag(L, 2800, 1746, "0")
    # titles / pin map
    base.text(L, 150, 100, f"2026F BOARD LOOP {case}: STM32 -> AD9910 -> COMPARATORS -> FW DPLL", 3)
    base.text(L, 150, 135, "Board-level closed loop with 32/16/14-bit control, 5 us SPI hold and 100 ns capture delay.", 1.5)
    base.text(L, 80, 1200, "BOARD MAP: the * pins are electrical; B12..B8 drive the AD9910 SPI port, A2/A3 receive the two zero-cross outputs.", 1.5)
    base.text(L, 80, 1230, "The FW block is behavioural; its equations are listed in the box. The board symbol remains the physical connector.", 1.5)
    base.text(L, 1360, 1500, "Loop: F_LOOP=1 kHz, zeta=0.707; FTW 32b, POW 16b, ASF 14b; SPI 5 us; capture 100 ns.", 1.5)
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
        base.directive(L, 150, 2550 + i * 24, d)
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_CTRL.asy").write_text(base.build_ctrl_symbol(), encoding="utf-8")
    base.update_lib()
    cases = [
        ("A2", "20.1k", "20.1k", "pi/2", "1", "board_a2.asc"),
        ("A3", "20.1k", "40.2k", "0", "1", "board_a3.asc"),
        ("A4-0.25", "90.1k", "90.1k", "0", "0.25", "board_a4_025.asc"),
        ("A4-0.50", "90.1k", "90.1k", "0", "0.5", "board_a4_05.asc"),
        ("A4-0.75", "90.1k", "90.1k", "0", "0.75", "board_a4_075.asc"),
        ("A4-1.00", "90.1k", "90.1k", "0", "1", "board_a4_1.asc"),
    ]
    for case, fs, fd, ph, asf, fn in cases:
        (OUT / fn).write_text(asc(fs, fd, ph, asf, case), encoding="utf-8")
    print("wrote clean board_a2/a3/a4 asc")


if __name__ == "__main__":
    main()
