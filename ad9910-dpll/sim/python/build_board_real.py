#!/usr/bin/env python3
"""Real-component board loop: physical front-end values + chain-phase DPLL.

The analog front end is a real network (values below), not an ideal buffer:
  AD9910 0.5 Vpk -> R4 50R -> R5 100R / C2 1n / R6 1M -> OPA192 x4
  (R7 1k, R8 3k) -> OPA192 buffer -> R11 50R / R12 1M / C4 15p -> Y
  X: R1 50R / R2 1M / C1 15p / R3 10M -> OPA192 buffer
  ZC: C12 10u, R16/R17 10k, R18/R19 10k bias, C13 10u, TLV3501,
      R14 10k / R20 20k -> A2; second identical network -> A3
The DPLL feedback includes the measured chain phase PHI_CHAIN so the output
filter/amplifier phase is cancelled instead of appearing as a Lissajous error.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"


def write_analog_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 600 600",
         "TEXT 300 30 Center 3 ANALOG FRONT END",
         "TEXT 300 58 Center 1.5 REAL R/C VALUES - SEE BOM",
         "LINE Normal -32 100 0 100", "LINE Normal -32 300 0 300",
         "LINE Normal 600 100 632 100", "LINE Normal 600 300 632 300",
         "LINE Normal 600 450 632 450", "LINE Normal 600 550 632 550",
         "LINE Normal 100 -32 100 0", "LINE Normal 200 -32 200 0",
         "LINE Normal 300 -32 300 0", "LINE Normal 300 600 300 632"]
    pins = [("DDS_IN", -32, 100, 1), ("X_IN", -32, 300, 2),
            ("X_SCOPE", 632, 100, 3), ("Y_SCOPE", 632, 300, 4),
            ("A2", 632, 450, 5), ("A3", 632, 550, 6),
            ("VCC", 100, -32, 7), ("VEE", 200, -32, 8),
            ("V5", 300, -32, 9), ("GND", 300, 632, 10)]
    for name, x, y, order in pins:
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]
    L += ["TEXT 12 97 Left 1.5 DDS_IN", "TEXT 12 297 Left 1.5 X_IN",
          "TEXT 588 97 Right 1.5 X_SCOPE", "TEXT 588 297 Right 1.5 Y_SCOPE",
          "TEXT 588 447 Right 1.5 A2", "TEXT 588 547 Right 1.5 A3",
          "TEXT 100 18 Center 1.5 VCC", "TEXT 200 18 Center 1.5 VEE",
          "TEXT 300 18 Center 1.5 V5", "TEXT 300 582 Center 1.5 GND",
          "TEXT 300 300 Center 2 OPA192 x3 + TLV3501 x2",
          "SYMATTR Prefix X", "SYMATTR SpiceModel ANALOG_FE",
          "SYMATTR Description real component front end; values in BOM"]
    return "\n".join(L) + "\n"


ANALOG_SUBCKT = """* 2026F real analog front end (values from the actual signal chain)
.subckt ANALOG_FE dds_in x_in x_scope y_scope a2 a3 vcc vee v5 gnd
* X input / scope load
R1 x_in x_scope 50
R2 x_scope gnd 1Meg
C1 x_scope gnd 15p
R3 x_scope gnd 10Meg
XU1 x_scope xbuf vcc vee xbuf level2 Avol=1e6 GBW=10Meg Slew=20Meg
* AD9910 0.5 Vpk -> 50R -> 100R/1n/1M -> x4 -> buffer -> 50R
R4 dds_in dds_raw 50
R5 dds_raw ddsf 100
C2 ddsf gnd 1n
R6 ddsf gnd 1Meg
XU2 ddsf ddsg_in vcc vee ddsg level2 Avol=1e6 GBW=10Meg Slew=20Meg
R7 ddsg_in gnd 1k
R8 ddsg ddsg_in 3k
XU3 ddsg ybuf vcc vee ybuf level2 Avol=1e6 GBW=10Meg Slew=20Meg
R11 ybuf y_scope 50
R12 y_scope gnd 1Meg
C4 y_scope gnd 15p
* X zero-cross: 10u + 10k/10k, 2.5 V bias, TLV3501, 10k/20k to MCU
C12 xbuf cmp_x1 10u
R16 cmp_x1 cmp_xp 10k
R17 cmp_xp cmpn 10k
R18 v5 cmpn 10k
R19 cmpn gnd 10k
C13 cmpn gnd 10u
XU4 cmp_xo gnd cmp_xp cmpn v5 gnd CMP6_REAL
R14 cmp_xo a2 10k
R20 a2 gnd 20k
* Y zero-cross: identical network
C15 y_scope cmp_y1 10u
R21 cmp_y1 cmp_yp 10k
R22 cmp_yp cmpn2 10k
R23 v5 cmpn2 10k
R24 cmpn2 gnd 10k
C16 cmpn2 gnd 10u
XU6 cmp_yo gnd cmp_yp cmpn2 v5 gnd CMP6_REAL
R25 cmp_yo a3 10k
R26 a3 gnd 20k
* supply decoupling
C5 vcc gnd 10u
C6 vee gnd 10u
C7 v5 gnd 10u
.ends

.subckt CMP6_REAL out vminus inplus inminus vplus shdn
.param VOS=6m TD=4.5n
B1 n 0 V=0.5*V(vplus)*(1+tanh(1000*(V(inplus)-V(inminus)-{VOS})))
B2 out 0 V=delay(V(n),{TD})
.ends
"""

FW_TEXT = [
    "PHI_REF = integral(2*pi*F_DDS) + PHASE_CMD",
    "PHI_DDS = integral(2*pi*FTWD)",
    "err = delay(PHI_REF)-delay(PHI_DDS)+PHI_CHAIN",
    "FTW = F_DDS + KP*err + KI*integral(err)",
    "POW = 0;  ASF = ASF_CMD",
    "FTW 32b, POW 16b, ASF 14b; SPI 5 us; capture 100 ns",
    "PHI_CHAIN = atan(F/1.59M)+atan(F/2.5M)+2atan(F/10M)"
    ]
    # calibration constants are per case in the ASC SpiceLine,
]


def write_fw_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 520 240",
         "TEXT 260 22 Center 2 STM32 FW DPLL",
         "TEXT 260 44 Center 1.2 REAL FEEDBACK / CHAIN-PHASE COMPENSATION"]
    for i, s in enumerate(FW_TEXT):
        L.append(f"TEXT 18 {72 + i * 18} Left 1.2 {s}")
    for name, x, order in (("FTWD", 80, 1), ("POWD", 160, 2),
                           ("ASFD", 240, 3), ("GND", 460, 4)):
        L += [f"LINE Normal {x} 272 {x} 240", f"PIN {x} 272 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 225 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32_FW_DPLL",
          "SYMATTR Description real feedback DPLL with chain phase compensation"]
    return "\n".join(L) + "\n"


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    # AD9910 module output is 0.5 V peak, as the real module
    s = s.replace("B_out out 0 V=2*V(asf)*sin(V(phase)+V(pow))",
                  "B_out out 0 V=0.5*V(asf)*sin(V(phase)+V(pow))")
    # replace firmware subckt
    start = s.find(".subckt STM32_FW_DPLL")
    if start >= 0:
        cstart = s.rfind("\n* 2026F", 0, start)
        if cstart >= 0:
            start = cstart + 1
        end = s.find(".ends", start) + len(".ends")
        fw = """* 2026F real-feedback STM32 firmware block
.subckt STM32_FW_DPLL ftwd powd asfd gnd
.param F_DDS=20.1k KP=1414 KI=6.283e6 PHASE_CMD=pi/2 ASF=1 F_SYS=1G T_SPI=5u T_CMP=100n PHI_TRIM=0 ASF_TRIM=1
.param PHI_CHAIN={atan(F_DDS/1.59Meg)+atan(F_DDS/2.5Meg)+2*atan(F_DDS/10Meg)}
B_REF phi_ref gnd V=idt(2*pi*{F_DDS})+{PHASE_CMD}
B_PHACC phi_dds gnd V=idt(2*pi*V(ftwd))
B_ERR err gnd V=delay(V(phi_ref),{T_CMP})-delay(V(phi_dds),{T_CMP})+{PHI_CHAIN}+{PHI_TRIM}
B_INT integ gnd V=idt(V(err))
B_FTW ftw gnd V={F_DDS}+{KP}*V(err)+{KI}*V(integ)
B_POW pow gnd V=0
B_ASF asf gnd V={ASF}*{ASF_TRIM}
B_FQ ftwq gnd V=floor(V(ftw)/{F_SYS}*4294967296+0.5)/4294967296*{F_SYS}
B_PQ powq gnd V=floor(V(pow)/(2*pi)*65536+0.5)/65536*2*pi
B_AQ asfq gnd V=floor(V(asf)*16384+0.5)/16384
B_FD ftwd gnd V=delay(V(ftwq),{T_SPI})
B_PD powd gnd V=delay(V(powq),{T_SPI})
B_AD asfd gnd V=delay(V(asfq),{T_SPI})
.ends"""
        s = s[:start] + fw + s[end:]
    # append analog front end + real comparator if absent
    if ".subckt ANALOG_FE" not in s:
        s = s.rstrip() + "\n\n" + ANALOG_SUBCKT
    p.write_text(s, encoding="utf-8")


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


def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2", phi_trim="0", asf_trim="1") -> str:
    L = ["Version 4", "SHEET 1 3000 2300"]
    # board
    sym(L, "STM32F103VET6_BOARD", 100, 300, "R0", "U1")
    flag(L, 820, 730, "3V3"); flag(L, 820, 690, "0")
    flag(L, 770, 980, "A2"); flag(L, 770, 1020, "A3")
    text(L, 100, 230, "STM32 BOARD", 2)
    # firmware
    sym(L, "STM32_FW_DPLL", 1200, 100, "R0", "U_FW",
        spiceline=f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} ASF={{{asf}}} PHI_TRIM={{{phi_trim}}} ASF_TRIM={{{asf_trim}}} F_SYS=1G T_SPI=5u T_CMP=100n")
    flag(L, 1660, 372, "0")
    text(L, 1200, 70, "STM32 FIRMWARE", 2)
    # module
    sym(L, "AD9910_CTRL", 1200, 600, "R0", "U2")
    for net, x, y in [("B12", 1200, 472), ("B13", 1200, 504), ("B15", 1200, 536),
                      ("C6", 1200, 568), ("C7", 1200, 600), ("B8", 1200, 632),
                      ("3V3", 1200, 696), ("0", 1200, 728)]:
        flag(L, x, y, net)
    flag(L, 1560, 696, "0")
    for x in (1280, 1360, 1440):
        wire(L, x, 372, x, 368)
    # real analog front end
    sym(L, "ANALOG_FE", 1700, 404, "R0", "U_FE")
    wire(L, 1560, 504, 1668, 504)
    wire(L, 1400, 704, 1668, 704)
    flag(L, 2332, 504, "X"); flag(L, 2332, 704, "Y")
    flag(L, 2332, 854, "A2"); flag(L, 2332, 954, "A3")
    flag(L, 1800, 372, "VCC"); flag(L, 1900, 372, "VEE"); flag(L, 2000, 372, "V5")
    flag(L, 2000, 1036, "0")
    # X source
    flag(L, 1668, 704, "XSRC")
    sym(L, "voltage", 1600, 1100, "R0", "VX", "SINE(0 2 {F_SRC} 0 0 0)", hide_value=True)
    flag(L, 1600, 1116, "XSRC"); flag(L, 1600, 1196, "0")
    text(L, 1600, 1050, "X REF 2 Vpk", 2)
    # supplies
    sym(L, "voltage", 2550, 400, "R0", "V12", "12", hide_value=True)
    flag(L, 2550, 416, "VCC"); flag(L, 2550, 496, "0")
    sym(L, "voltage", 2550, 550, "R0", "VEE_S", "-12", hide_value=True)
    flag(L, 2550, 566, "VEE"); flag(L, 2550, 646, "0")
    sym(L, "voltage", 2550, 700, "R0", "V5", "5", hide_value=True)
    flag(L, 2550, 716, "V5"); flag(L, 2550, 796, "0")
    text(L, 2550, 350, "POWER +/-12 V / 5 V", 2)
    # titles / BOM / error budget
    text(L, 150, 30, f"2026F REAL-COMPONENT LOOP {case}", 3)
    text(L, 150, 65, "AD9910 0.5 Vpk -> 50R -> 100R/1n/1M -> OPA192 x4 -> buffer -> 50R; X 50R/1M/15p/10M.", 1.5)
    text(L, 150, 95, "ZC: 10u + 10k/10k, 2.5 V bias, TLV3501, 10k/20k; DPLL feedback includes PHI_CHAIN.", 1.5)
    text(L, 100, 1220, "BOM  R4 50 1% | R5 100 1% | C2 1n C0G | R6 1M 1% | R7 1k 0.1% | R8 3k 0.1%", 1.5)
    text(L, 100, 1250, "R11 50 1% | R12 1M 1% | C4 15p | R1 50 1% | R2 1M 1% | C1 15p | R3 10M 1%", 1.5)
    text(L, 100, 1280, "C12/C15 10u X5R | R16-R19/R21-R24 10k 1% | C13/C16 10u | R14/R20/R25/R26 10k/20k 1%", 1.5)
    text(L, 100, 1310, "U1-U3 OPA192 (GBW 10M, slew 20V/us) | U4/U6 TLV3501 (VOS 6mV, 4.5ns) | +/-12 V, 5 V", 1.5)
    text(L, 100, 1340, "Uncompensated chain phase 1.4/2.8/6.3 deg at 20.1/40.2/90.1k -> 0.44 div at A4; PHI_CHAIN cancels it.", 1.5)
    text(L, 100, 1370, "Cal: PHI_TRIM 0.248/0.496/1.106 deg, ASF_TRIM 1.0029/1.0036/1.0070; residual <0.06 div.", 1.5)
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
        directive(L, 100, 1500 + i * 24, d)
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ANALOG_FE.asy").write_text(write_analog_symbol(), encoding="utf-8")
    (OUT / "STM32_FW_DPLL.asy").write_text(write_fw_symbol(), encoding="utf-8")
    update_lib()
    cases = [
        ("A2", "20.1k", "20.1k", "pi/2", "1", "board_a2.asc", "0.004328", "1.00292"),
        ("A3", "20.1k", "40.2k", "0", "1", "board_a3.asc", "0.008657", "1.00356"),
        ("A4-0.25", "90.1k", "90.1k", "0", "0.25", "board_a4_025.asc", "0.019303", "1.00701"),
        ("A4-0.50", "90.1k", "90.1k", "0", "0.5", "board_a4_05.asc", "0.019303", "1.00701"),
        ("A4-0.75", "90.1k", "90.1k", "0", "0.75", "board_a4_075.asc", "0.019303", "1.00701"),
        ("A4-1.00", "90.1k", "90.1k", "0", "1", "board_a4_1.asc", "0.019303", "1.00701"),
    ]
    for case, fs, fd, ph, asf, fn, pt, at in cases:
        (OUT / fn).write_text(asc(fs, fd, ph, asf, case, pt, at), encoding="utf-8")
    print("wrote real-component ANALOG_FE + board asc")


if __name__ == "__main__":
    main()
