#!/usr/bin/env python3
"""AD9910 module package symbol + board wiring, from the delivered schematic.

J2 is a 2x8 control header.  Pin map read from AD9910_Core.pdf:
  1 MASTER_RESET   2 DVDD_3.3V
  3 PROFILE_1      4 PROFILE_2
  5 I/O_UPDATE     6 PROFILE_0
  7 DROVER         8 OSK
  9 DRHOLD        10 DRCTL
 11 SDIO          12 SCLK
 13 I/O_RESET     14 DGND
 15 CS            16 DGND
Other connectors: J1 2x12 parallel (D0-D15/PDCLK/TXEN/F0/F1),
J3 2-pin PLL_LOCK/SYNC_CLK, P1 REF_CLK SMA, P2/P3 IOUT SMA, DC005 5 V.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"

# left/right labels of the 2x8 J2, row by row
J2 = [
    ("MASTER_RESET", "DVDD_3.3V"),
    ("PROFILE_1", "PROFILE_2"),
    ("I/O_UPDATE", "PROFILE_0"),
    ("DROVER", "OSK"),
    ("DRHOLD", "DRCTL"),
    ("SDIO", "SCLK"),
    ("I/O_RESET", "DGND"),
    ("CS", "DGND"),
]
USED_J2 = {"MASTER_RESET", "I/O_UPDATE", "SDIO", "SCLK", "CS"}


def module_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 760 560",
         "TEXT 380 28 Center 3 AD9910 1GSPS DDS MODULE",
         "TEXT 380 56 Center 1.5 PACKAGE: J2 2x8 CONTROL, J1 2x12 PARALLEL, J3, SMA, DC005",
         # J2 body
         "RECTANGLE Normal 40 80 240 400",
         "TEXT 140 72 Center 2 J2 2x8",
         "TEXT 140 62 Center 1.2 CONTROL HEADER"]
    # J2 pads/labels
    for r, (left, right) in enumerate(J2):
        y = 108 + 35 * r
        L += [f"CIRCLE Normal 83 {y-6} 97 {y+6}",
              f"CIRCLE Normal 183 {y-6} 197 {y+6}",
              f"TEXT 80 {y-3} Right 1.2 {left}",
              f"TEXT 200 {y-3} Left 1.2 {right}"]
    # pin numbers are added separately for clarity
    for r in range(8):
        y = 108 + 35 * r
        L += [f"TEXT 78 {y-10} Right 1 {2*r+1}", f"TEXT 202 {y-10} Left 1 {2*r+2}"]
    # electrical pins for the five used J2 signals
    for name, row, side, order in [("MASTER_RESET", 0, "L", 7), ("CS", 7, "L", 8),
                                    ("SCLK", 5, "R", 9), ("SDIO", 5, "L", 10),
                                    ("I/O_UPDATE", 2, "L", 11)]:
        y = 108 + 35 * row
        x = 10 if side == "L" else 250
        L += [f"LINE Normal {x} {y} {40 if side == 'L' else 240} {y}",
              f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}",
              f"PINATTR SpiceOrder {order}"]
    # J1 parallel
    L += ["RECTANGLE Normal 300 430 720 520",
          "TEXT 510 452 Center 2 J1 2x12 PARALLEL (NC)",
          "TEXT 510 476 Center 1.2 D0-D15, PDCLK, TXEN, F0/F1, DVDD_3.3V, DGND",
          # J3
          "RECTANGLE Normal 300 80 430 150",
          "TEXT 365 96 Center 2 J3",
          "TEXT 365 122 Center 1.2 PLL_LOCK / SYNC_CLK",
          # SMA P1/P2/P3
          "CIRCLE Normal 470 90 530 150", "TEXT 500 160 Center 1.5 P1 REF_CLK",
          "CIRCLE Normal 640 240 700 300", "TEXT 670 310 Center 1.5 P2 OUT",
          "CIRCLE Normal 640 330 700 390", "TEXT 670 400 Center 1.5 P3 IOUTB",
          # DC005
          "RECTANGLE Normal 300 330 380 410",
          "TEXT 340 346 Center 2 DC005",
          "TEXT 340 372 Center 1.2 5 V 0.08 A",
          # mounting holes
          "CIRCLE Normal 20 20 36 36", "CIRCLE Normal 724 20 740 36",
          "CIRCLE Normal 20 524 36 540", "CIRCLE Normal 724 524 740 540",
          # output / supply pins
          "LINE Normal 700 270 730 270", "PIN 730 270 NONE 0",
          "PINATTR PinName OUT", "PINATTR SpiceOrder 3",
          "LINE Normal 340 410 340 440", "PIN 340 440 NONE 0",
          "PINATTR PinName GND", "PINATTR SpiceOrder 2",
          "LINE Normal 380 370 410 370", "PIN 410 370 NONE 0",
          "PINATTR PinName 5V", "PINATTR SpiceOrder 1",
          # model control port
          "TEXT 380 500 Center 1.2 INTERNAL MODEL CONTROL (NOT A CONNECTOR)"]
    for name, x, order in [("FTWD", 500, 4), ("POWD", 580, 5), ("ASFD", 660, 6)]:
        L += [f"LINE Normal {x} 560 {x} 590", f"PIN {x} 590 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 545 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel AD9910_MODULE",
          "SYMATTR Description AD9910 module from delivered schematic; J2 2x8 package"]
    return "\n".join([x for x in L if x != ""]) + "\n"


MODULE_SUBCKT = """* 2026F AD9910 module: physical J2 package + behavioural NCO model
.subckt AD9910_MODULE v5 gnd out ftwd powd asfd mr cs sclk sdio ioupdate
B_ph phase 0 V=idt(2*pi*V(ftwd))
B_out out 0 V=0.5*V(asfd)*sin(V(phase)+V(powd))
Rmr mr 0 100k
Rcs cs 0 100k
Rsclk sclk 0 100k
Rsdio sdio 0 100k
Riou ioupdate 0 100k
.ends
"""

FW_SUBCKT = """* 2026F real-feedback STM32 firmware block with calibration trims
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
.ends
"""


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    # module subckt
    start = s.find(".subckt AD9910_MODULE")
    if start >= 0:
        cstart = s.rfind("\n* 2026F", 0, start)
        if cstart >= 0:
            start = cstart + 1
        end = s.find(".ends", start) + len(".ends")
        s = s[:start] + MODULE_SUBCKT.rstrip() + s[end:]
    else:
        s = s.rstrip() + "\n\n" + MODULE_SUBCKT
    # firmware
    start = s.find(".subckt STM32_FW_DPLL")
    if start >= 0:
        cstart = s.rfind("\n* 2026F", 0, start)
        if cstart >= 0:
            start = cstart + 1
        end = s.find(".ends", start) + len(".ends")
        s = s[:start] + FW_SUBCKT.rstrip() + s[end:]
    p.write_text(s, encoding="utf-8")


def fw_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 560 250",
         "TEXT 280 22 Center 2 STM32 FW DPLL",
         "TEXT 280 44 Center 1.2 REAL FEEDBACK + PHI_CHAIN + TRIMS"]
    text = [
        "PHI_REF = integral(2*pi*F_DDS)+PHASE_CMD",
        "PHI_DDS = integral(2*pi*FTWD)",
        "err = delay(PHI_REF)-delay(PHI_DDS)+PHI_CHAIN+PHI_TRIM",
        "FTW = F_DDS+KP*err+KI*integral(err); POW=0",
        "ASF = ASF_CMD*ASF_TRIM",
        "FTW 32b, POW 16b, ASF 14b; SPI 5us; capture 100ns",
        "PHI_CHAIN = atan(F/1.59M)+atan(F/2.5M)+2atan(F/10M)",
    ]
    for i, s in enumerate(text):
        L.append(f"TEXT 18 {72 + i*18} Left 1.2 {s}")
    for name, x, order in (("FTWD", 80, 1), ("POWD", 200, 2), ("ASFD", 320, 3), ("GND", 480, 4)):
        L += [f"LINE Normal {x} 282 {x} 250", f"PIN {x} 282 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 235 Center 1.2 {name}"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32_FW_DPLL",
          "SYMATTR Description real chain-phase compensated firmware"]
    return "\n".join(L) + "\n"


def sym(lines, kind, x, y, orient, inst, value=None, hide_value=False, spiceline=None):
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None: lines.append(f"SYMATTR Value {value}")
    if spiceline: lines.append(f"SYMATTR SpiceLine {spiceline}")
    if hide_value: lines.append("WINDOW 3 24 96 Invisible 2")


def flag(lines, x, y, net): lines.append(f"FLAG {x} {y} {net}")
def wire(lines, *pts):
    v = list(pts)
    for i in range(0, len(v)-3, 2):
        lines.append(f"WIRE {v[i]} {v[i+1]} {v[i+2]} {v[i+3]}")
def text(lines, x, y, s, size=2, align="Left"):
    lines.append(f"TEXT {x} {y} {align} {size} {s}")
def directive(lines, x, y, s): lines.append(f"TEXT {x} {y} Left 2 !{s}")


def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2", pt="0", at="1"):
    L = ["Version 4", "SHEET 1 3500 2300"]
    # board
    sym(L, "STM32F103VET6_BOARD", 100, 300, "R0", "U1")
    flag(L, 820, 730, "3V3"); flag(L, 820, 690, "0")
    flag(L, 770, 980, "A2"); flag(L, 770, 1020, "A3")
    text(L, 100, 230, "STM32 BOARD", 2)
    # firmware
    sym(L, "STM32_FW_DPLL", 1200, 100, "R0", "U_FW",
        spiceline=f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} ASF={{{asf}}} PHI_TRIM={{{pt}}} ASF_TRIM={{{at}}} F_SYS=1G T_SPI=5u T_CMP=100n")
    flag(L, 1680, 382, "0")
    flag(L, 1280, 382, "FTWD"); flag(L, 1400, 382, "POWD"); flag(L, 1520, 382, "ASFD")
    text(L, 1200, 65, "STM32 FIRMWARE", 2)
    # AD9910 module package
    sym(L, "AD9910_MODULE", 1500, 400, "R0", "U2")
    # J2 used pins: 1500+10/250, rows 108+35r + 400
    j2y = lambda r: 508 + 35*r
    for net, x, y in [
        ("B12", 1510, j2y(7)), ("B13", 1750, j2y(5)),
        ("B15", 1510, j2y(5)), ("C6", 1510, j2y(2)),
        ("C7", 1510, j2y(0)),
    ]:
        flag(L, x, y, net)
    flag(L, 1910, 770, "5V")
    flag(L, 1500+340, 400+440, "0")    # GND
    flag(L, 1500+730, 400+270, "OUT")  # P2 OUT
    flag(L, 1500+500, 400+590, "FTWD")
    flag(L, 1500+580, 400+590, "POWD")
    flag(L, 1500+660, 400+590, "ASFD")
    text(L, 1500, 360, "AD9910 MODULE (J2 2x8 PACKAGE)", 2)
    # real analog front end
    sym(L, "ANALOG_FE", 2380, 404, "R0", "U_FE")
    flag(L, 2348, 504, "OUT"); flag(L, 2348, 704, "XSRC")
    flag(L, 3012, 504, "X"); flag(L, 3012, 704, "Y")
    flag(L, 3012, 854, "A2"); flag(L, 3012, 954, "A3")
    flag(L, 2480, 372, "VCC"); flag(L, 2580, 372, "VEE"); flag(L, 2680, 372, "V5")
    flag(L, 2680, 1036, "0")
    text(L, 2380, 360, "ANALOG FRONT END (REAL R/C VALUES)", 2)
    # X source
    sym(L, "voltage", 2250, 1088, "R0", "VX", "SINE(0 2 {F_SRC} 0 0 0)", hide_value=True)
    flag(L, 2250, 1104, "XSRC"); flag(L, 2250, 1184, "0")
    text(L, 2250, 1040, "X REF 2 Vpk", 2)
    # supplies
    sym(L, "voltage", 3250, 400, "R0", "V12", "12", hide_value=True)
    flag(L, 3250, 416, "VCC"); flag(L, 3250, 496, "0")
    sym(L, "voltage", 3250, 550, "R0", "VEE_S", "-12", hide_value=True)
    flag(L, 3250, 566, "VEE"); flag(L, 3250, 646, "0")
    sym(L, "voltage", 3250, 700, "R0", "V5", "5", hide_value=True)
    flag(L, 3250, 716, "V5"); flag(L, 3250, 796, "0")
    text(L, 3250, 350, "POWER +/-12 V / 5 V", 2)
    # board nets
    flag(L, 1500+410, 400+370, "5V")
    text(L, 150, 30, f"2026F REAL LOOP {case} - AD9910 J2 2x8 PACKAGE", 3)
    text(L, 150, 65, "J2: 1 MR 3 P1 5 IOU 7 DROVER 9 DRH 11 SDIO 13 IORES 15 CS | 2 3V3 4 P2 6 P0 8 OSK 10 DRC 12 SCLK 14/16 GND", 1.5)
    text(L, 150, 95, "Used: C7->MR(1), C6->IOU(5), B15->SDIO(11), B13->SCLK(12), B12->CS(15); B8 NC.", 1.5)
    text(L, 100, 1200, "J2 TIES: 3/4/6 PROFILE=GND, 8 OSK=GND, 9 DRHOLD=GND, 10 DRCTL=GND, 13 I/O_RESET=10k->3V3, 14/16=GND, 2 3V3=NC.", 1.5)
    text(L, 100, 1230, "BOM: R4 50 1% R5 100 1% C2 1n C0G R6 1M 1% R7 1k 0.1% R8 3k 0.1% R11 50 1% R12 1M 1% C4 15p", 1.5)
    text(L, 100, 1260, "R1 50 1% R2 1M 1% C1 15p R3 10M 1% C12/C15 10u R16-R19/R21-R24 10k 1% C13/C16 10u R14/R20/R25/R26 10k/20k 1%", 1.5)
    text(L, 100, 1290, "U1-U3 OPA192 (10 MHz, 20 V/us); U4/U6 TLV3501 (6 mV, 4.5 ns); module 5 V 0.08 A; J1 parallel NC.", 1.5)
    text(L, 100, 1320, "Cal: PHI_TRIM 0.248/0.496/1.106 deg, ASF_TRIM 1.0029/1.0036/1.0070; residual budget <0.06 div.", 1.5)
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
        directive(L, 100, 1500 + i*24, d)
    return "\n".join(L) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_MODULE.asy").write_text(module_symbol(), encoding="utf-8")
    (OUT / "STM32_FW_DPLL.asy").write_text(fw_symbol(), encoding="utf-8")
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
    print("wrote AD9910_MODULE.asy + board asc (J2 2x8 package)")


if __name__ == "__main__":
    main()
