#!/usr/bin/env python3
"""Final structured board-level schematic, compact 2300x1900 layout."""

from __future__ import annotations

import build_board_sim as b1
import build_board_sim_struct as b2

OUT = b1.OUT


def sym(lines, kind, x, y, orient, inst, value=None, hide_value=False, spiceline=None):
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if spiceline:
        lines.append(f"SYMATTR SpiceLine {spiceline}")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")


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


def cmp_clean_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal -80 -100 80 100",
         "LINE Normal 80 0 112 0", "LINE Normal 0 100 0 112",
         "LINE Normal -80 32 -112 32", "LINE Normal -80 -32 -112 -32",
         "LINE Normal 0 -100 0 -112", "LINE Normal 48 100 48 112"]
    for name, x, y, order in [("OUT", 112, 0, 1), ("V-", 0, 112, 2),
                              ("IN+", -112, 32, 3), ("IN-", -112, -32, 4),
                              ("V+", 0, -112, 5), ("SHDN", 48, 112, 6)]:
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]
    L += ["TEXT -70 44 Left 1.5 IN+", "TEXT -70 -20 Left 1.5 IN-",
          "TEXT -30 -80 Left 1.5 V+", "TEXT -30 76 Left 1.5 V-",
          "TEXT 74 12 Right 1.5 OUT", "TEXT 20 84 Left 1.5 SHDN",
          "TEXT 0 -50 Center 1.5 TLV3501",
          "SYMATTR Prefix X", "SYMATTR SpiceModel CMP6",
          "SYMATTR Description clean TLV3501 comparator symbol"]
    return "\n".join(L) + "\n"


def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2") -> str:
    L = ["Version 4", "SHEET 1 2300 1900"]
    # left: board
    sym(L, "STM32F103VET6_BOARD", 100, 250, "R0", "U1")
    flag(L, 820, 680, "3V3"); flag(L, 820, 640, "0")
    text(L, 100, 180, "STM32 BOARD", 2)
    # firmware above module
    sym(L, "STM32_FW_DPLL", 1200, 80, "R0", "U_FW",
        spiceline=f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} ASF={{{asf}}} F_SYS=1G T_SPI=5u T_CMP=100n")
    flag(L, 1540, 332, "0")
    text(L, 1200, 55, "STM32 FIRMWARE", 2)
    # module
    sym(L, "AD9910_CTRL", 1200, 600, "R0", "U2")
    for net, x, y in [
        ("B12", 1200, 472), ("B13", 1200, 504), ("B15", 1200, 536),
        ("C6", 1200, 568), ("C7", 1200, 600), ("B8", 1200, 632),
        ("3V3", 1200, 696), ("0", 1200, 728),
    ]:
        flag(L, x, y, net)
    flag(L, 1560, 696, "0")
    for x in (1280, 1360, 1440):
        wire(L, x, 332, x, 368)
    # buffer
    wire(L, 1560, 504, 1600, 504, 1600, 536, 1638, 536)
    sym(L, "OPA5", 1750, 504, "R0", "U3")
    wire(L, 1862, 504, 1862, 400, 1638, 400, 1638, 472)
    flag(L, 1750, 392, "+12"); flag(L, 1750, 616, "-12")
    wire(L, 1862, 504, 1910, 504)
    flag(L, 1910, 504, "Y")
    wire(L, 1910, 504, 1910, 616)
    sym(L, "res", 1910, 600, "R0", "RLOAD", "50", hide_value=True)
    flag(L, 1910, 696, "0")
    # analog front end, below
    text(L, 1350, 820, "ANALOG FRONT END", 2)
    sym(L, "voltage", 1350, 1150, "R0", "VX", "SINE(0 2 {F_SRC} 0 0 0)", hide_value=True)
    flag(L, 1350, 1166, "X"); flag(L, 1350, 1246, "0")
    sym(L, "CMP6_CLEAN", 1750, 900, "R0", "U6")
    flag(L, 1638, 932, "Y"); wire(L, 1638, 868, 1600, 868); flag(L, 1600, 868, "0")
    flag(L, 1750, 788, "5V"); flag(L, 1750, 1012, "0"); flag(L, 1798, 1012, "0")
    flag(L, 1862, 900, "A3")
    sym(L, "CMP6_CLEAN", 1750, 1150, "R0", "U5")
    flag(L, 1638, 1182, "X"); wire(L, 1638, 1118, 1600, 1118); flag(L, 1600, 1118, "0")
    flag(L, 1750, 1038, "5V"); flag(L, 1750, 1262, "0"); flag(L, 1798, 1262, "0")
    flag(L, 1862, 1150, "A2")
    # supplies
    sym(L, "voltage", 2150, 400, "R0", "V12", "12", hide_value=True)
    flag(L, 2150, 416, "+12"); flag(L, 2150, 496, "0")
    sym(L, "voltage", 2150, 550, "R0", "VEE", "-12", hide_value=True)
    flag(L, 2150, 566, "-12"); flag(L, 2150, 646, "0")
    text(L, 2150, 350, "+/-12 V", 2)
    sym(L, "voltage", 2050, 1050, "R0", "V5", "5", hide_value=True)
    flag(L, 2050, 1066, "5V"); flag(L, 2050, 1146, "0")
    text(L, 2050, 1000, "POWER 5 V", 2)
    # titles / notes
    text(L, 150, 30, f"2026F BOARD LOOP {case}: STM32 -> FW -> AD9910 -> ANALOG", 3)
    text(L, 150, 65, "32/16/14-bit control, 5 us SPI hold, 100 ns capture; A2/A3 = zero-cross.", 1.5)
    text(L, 100, 1170, "BOARD MAP: B12->CS  B13->SCLK  B15->SDIO  C6->IO_UPDATE  C7->RESET  B8->PWR_DWN", 1.5)
    text(L, 100, 1200, "A2/A3 = zero-cross capture (comparator outputs); the FW timing equivalent is T_CMP. 3V3/GND supply.", 1.5)
    text(L, 1350, 1320, "FW block: phase detector + PI + 32/16/14-bit quantisers + 5 us SPI + 100 ns capture.", 1.5)
    for i, d in enumerate([
        ".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
        f".param F_SRC={f_src} F_DDS={f_dds} PHASE_CMD={phase} ASF={asf}",
        ".param F_LOOP=1k ZETA=0.707",
        ".param KP={2*ZETA*F_LOOP} KI={2*pi*F_LOOP*F_LOOP}",
        ".tran 0 5m 4m 100n", ".options plotwinsize=0",
        ".save V(X) V(Y) V(A2) V(A3)",
        ".four {F_DDS} V(Y)",
        ".meas TRAN VXPP PP V(X) FROM 0 TO 1m",
        ".meas TRAN VYPP PP V(Y) FROM 0 TO 1m",
    ]):
        directive(L, 150, 1600 + i * 24, d)
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_CTRL.asy").write_text(b1.build_ctrl_symbol(), encoding="utf-8")
    (OUT / "STM32_FW_DPLL.asy").write_text(b2.fw_symbol(), encoding="utf-8")
    (OUT / "CMP6_CLEAN.asy").write_text(cmp_clean_symbol(), encoding="utf-8")
    b1.update_lib()
    b2.update_lib()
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
    print("wrote final structured board asc")


if __name__ == "__main__":
    main()
