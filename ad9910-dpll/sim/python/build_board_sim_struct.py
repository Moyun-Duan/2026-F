#!/usr/bin/env python3
"""Structured board-level schematic: board -> FW -> DDS -> buffer -> comparators."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"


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


def fw_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 400 220",
         "TEXT 200 22 Center 2 STM32 FW DPLL",
         "TEXT 200 44 Center 1.2 BEHAVIOURAL CONTROL LAW"]
    body = [
        "PHI_REF = integral(2*pi*F_DDS)",
        "PHI_DDS = integral(2*pi*FTWD)",
        "err = delay(PHI_REF) - delay(PHI_DDS)",
        "FTW = F_DDS + KP*err + KI*integral(err)",
        "POW = PHASE_CMD     ASF = ASF_CMD",
        "FTW 32b @1GS/s, POW 16b, ASF 14b",
        "SPI hold 5 us; capture 100 ns",
    ]
    for i, s in enumerate(body):
        L.append(f"TEXT 18 {72 + i * 18} Left 1.2 {s}")
    for name, x, order in (("FTWD", 80, 1), ("POWD", 160, 2),
                           ("ASFD", 240, 3), ("GND", 340, 4)):
        L += [f"LINE Normal {x} 252 {x} 220", f"PIN {x} 252 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 205 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32_FW_DPLL",
          "SYMATTR Description STM32 firmware: phase detector, PI, 32/16/14-bit, SPI hold"]
    return "\n".join(L) + "\n"


FW_SUBCKT = """* 2026F structured STM32 firmware block
.subckt STM32_FW_DPLL ftwd powd asfd gnd
.param F_DDS=20.1k KP=1414 KI=6.283e6 PHASE_CMD=pi/2 ASF=1 F_SYS=1G T_SPI=5u T_CMP=100n
B_REF phi_ref gnd V=idt(2*pi*{F_DDS})
B_PHACC phi_dds gnd V=idt(2*pi*V(ftwd))
B_ERR err gnd V=delay(V(phi_ref),{T_CMP})-delay(V(phi_dds),{T_CMP})
B_INT integ gnd V=idt(V(err))
B_FTW ftw gnd V={F_DDS}+{KP}*V(err)+{KI}*V(integ)
B_POW pow gnd V={PHASE_CMD}
B_ASF asf gnd V={ASF}
B_FQ ftwq gnd V=floor(V(ftw)/{F_SYS}*4294967296+0.5)/4294967296*{F_SYS}
B_PQ powq gnd V=floor(V(pow)/(2*pi)*65536+0.5)/65536*2*pi
B_AQ asfq gnd V=floor(V(asf)*16384+0.5)/16384
B_FD ftwd gnd V=delay(V(ftwq),{T_SPI})
B_PD powd gnd V=delay(V(powq),{T_SPI})
B_AD asfd gnd V=delay(V(asfq),{T_SPI})
.ends
"""


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    marker = "* 2026F structured STM32 firmware block"
    start = s.find(marker)
    if start >= 0:
        end = s.find(".ends", start)
        s = s[:start] + FW_SUBCKT.rstrip() + s[end + len(".ends"):]
    else:
        s = s.rstrip() + "\n\n" + FW_SUBCKT
    p.write_text(s, encoding="utf-8")


def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2") -> str:
    L = ["Version 4", "SHEET 1 3300 2800"]
    # ---- STM32 board, left column
    sym(L, "STM32F103VET6_BOARD", 200, 400, "R0", "U1")
    flag(L, 920, 830, "3V3"); flag(L, 920, 790, "0")
    flag(L, 870, 1080, "A2"); flag(L, 870, 1120, "A3")
    text(L, 200, 360, "STM32 BOARD (physical header nets)", 2)
    # ---- FW block, above the module
    sym(L, "STM32_FW_DPLL", 1600, 100, "R0", "U_FW",
        spiceline=f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} ASF={{{asf}}} F_SYS=1G T_SPI=5u T_CMP=100n")
    flag(L, 1568, 170, "A2"); flag(L, 1568, 230, "A3")
    flag(L, 1940, 352, "0")
    text(L, 1600, 60, "STM32 FIRMWARE (behavioural)", 2)
    # ---- AD9910 module, middle
    sym(L, "AD9910_CTRL", 1600, 600, "R0", "U2")
    for net, x, y in [
        ("B12", 1600, 472), ("B13", 1600, 504), ("B15", 1600, 536),
        ("C6", 1600, 568), ("C7", 1600, 600), ("B8", 1600, 632),
        ("3V3", 1600, 696), ("0", 1600, 728),
    ]:
        flag(L, x, y, net)
    for x in (1680, 1760, 1840):
        wire(L, x, 352, x, 368)
    text(L, 2010, 420, "AD9910 DDS", 2)
    # ---- output buffer
    wire(L, 1960, 504, 2000, 504, 2000, 536, 2188, 536)
    sym(L, "OPA5", 2300, 504, "R0", "U3")
    wire(L, 2412, 504, 2412, 400, 2188, 400, 2188, 472)
    flag(L, 2300, 392, "+12"); flag(L, 2300, 616, "-12")
    wire(L, 2412, 504, 2520, 504)
    flag(L, 2460, 504, "Y")
    sym(L, "res", 2520, 488, "R0", "RLOAD", "50", hide_value=True)
    flag(L, 2520, 504, "Y"); flag(L, 2520, 584, "0")
    # ---- analog front end
    text(L, 1900, 1450, "ANALOG FRONT END", 2)
    sym(L, "voltage", 1900, 1600, "R0", "VX", "SINE(0 2 {F_SRC} 0 0 0)", hide_value=True)
    flag(L, 1900, 1616, "X"); flag(L, 1900, 1696, "0")
    sym(L, "CMP6", 2300, 1600, "R0", "U5")
    flag(L, 2188, 1632, "X"); flag(L, 2188, 1568, "0")
    flag(L, 2300, 1488, "5V"); flag(L, 2300, 1712, "0"); flag(L, 2348, 1712, "0")
    flag(L, 2412, 1600, "A2")
    sym(L, "CMP6", 2300, 1900, "R0", "U6")
    flag(L, 2188, 1932, "Y"); flag(L, 2188, 1868, "0")
    flag(L, 2300, 1788, "5V"); flag(L, 2300, 2012, "0"); flag(L, 2348, 2012, "0")
    flag(L, 2412, 1900, "A3")
    # ---- supplies
    sym(L, "voltage", 1900, 2200, "R0", "V5", "5", hide_value=True)
    flag(L, 1900, 2216, "5V"); flag(L, 1900, 2296, "0")
    text(L, 1900, 2150, "5 V", 2)
    sym(L, "voltage", 2900, 600, "R0", "V12", "12", hide_value=True)
    flag(L, 2900, 616, "+12"); flag(L, 2900, 696, "0")
    sym(L, "voltage", 2900, 750, "R0", "VEE", "-12", hide_value=True)
    flag(L, 2900, 766, "-12"); flag(L, 2900, 846, "0")
    text(L, 2900, 550, "±12 V", 2)
    # ---- titles / notes
    text(L, 150, 30, f"2026F BOARD-LEVEL LOOP {case}: BOARD -> FW -> AD9910 -> COMPARATORS", 3)
    text(L, 150, 65, "32/16/14-bit control, 5 us SPI hold, 100 ns capture; A2/A3 = zero-cross capture.", 1.5)
    text(L, 150, 1300, "BOARD PIN MAP: B12->CS, B13->SCLK, B15->SDIO, C6->IO_UPDATE, C7->RESET, B8->PWR_DWN;", 1.5)
    text(L, 150, 1330, "A2/A3 are the two zero-cross capture nets; 3V3/GND supply the module. Same-name module flags connect them.", 1.5)
    text(L, 1900, 2380, "The FW block contains the phase detector, PI loop, quantisers and the 5 us / 100 ns delays.", 1.5)
    for i, d in enumerate([
        ".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
        f".param F_SRC={f_src} F_DDS={f_dds} PHASE_CMD={phase} ASF={asf}",
        ".param F_LOOP=1k ZETA=0.707",
        ".param KP={2*ZETA*F_LOOP} KI={2*pi*F_LOOP*F_LOOP}",
        ".tran 0 5m 4m 100n", ".options plotwinsize=0",
        ".save V(X) V(Y) V(PHI_REF) V(PHI_DDS) V(FTWD) V(POWD) V(ASFD) V(A2) V(A3)",
        ".four {F_DDS} V(Y)",
        ".meas TRAN VXPP PP V(X) FROM 0 TO 1m",
        ".meas TRAN VYPP PP V(Y) FROM 0 TO 1m",
    ]):
        directive(L, 150, 2440 + i * 24, d)
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STM32_FW_DPLL.asy").write_text(fw_symbol(), encoding="utf-8")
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
        (OUT / fn).write_text(asc(fs, fd, ph, asf, case), encoding="utf-8")
    print("wrote structured STM32_FW_DPLL.asy + board asc")


if __name__ == "__main__":
    main()
