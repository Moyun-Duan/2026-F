#!/usr/bin/env python3
"""Compact 2026F schematic: landscape normal-version module with a 2x13 P2."""
from __future__ import annotations
from pathlib import Path
import build_board_discrete as base
import build_board_v2 as v2

OUT = base.OUT
HIDE0 = base.HIDE0
HIDE3 = base.HIDE3
FS = 1.5

TOP = [
    (2, "PWR*"), (4, "RSO-"), (6, "TEN G"), (8, "PF1 G"), (10, "SYC-"),
    (12, "OSK G"), (14, "DRC G"), (16, "SDIO*"), (18, "SDO-"),
    (20, "SCK*"), (22, "CSB*"), (24, "GND G"), (26, "GND G"),
]
BOT = [
    (1, "RST*"), (3, "PLL-"), (5, "PD G"), (7, "PF2 G"), (9, "PF0 G"),
    (11, "IOUP*"), (13, "DRO G"), (15, "DPH G"), (17, "X-"),
    (19, "X-"), (21, "X-"), (23, "GND G"), (25, "GND G"),
]


def module_symbol() -> str:
    L = ["Version 4", "SymbolType CELL",
         "RECTANGLE Normal 0 0 1200 560",
         "TEXT 750 22 Center 2.2 AD9910 1GSPS DDS MODULE (NORMAL VERSION)"]
    for cx, cy in ((22, 22), (1178, 22), (22, 538), (1178, 538)):
        L.append(f"CIRCLE Normal {cx-8} {cy-8} {cx+8} {cy+8}")
    # top control + 5 V
    L += ["TEXT 850 55 Center 1.0 MODEL CONTROL"]
    for name, x, order in (("FTWD", 700, 4), ("POWD", 850, 5), ("ASFD", 1000, 6)):
        L += [f"LINE Normal {x} 0 {x} -30", f"PIN {x} -30 NONE 0",
              f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              f"TEXT {x} 70 Center 1.1 {name}"]
    L += ["LINE Normal 1180 0 1180 -30", "PIN 1180 -30 NONE 0",
          "PINATTR PinName 5V", "PINATTR SpiceOrder 1",
          "TEXT 1170 70 Right 1.1 5V"]
    # P2 2x13: 13 rows, odd left / even right
    L += ["RECTANGLE Normal 30 85 460 470",
          "TEXT 245 58 Center 1.3 P2 2x13 CONTROL (PCB BOTTOM EDGE)",
          "TEXT 245 76 Center 0.9 * WIRED   G TIE GND   - NC"]
    for r in range(13):
        y = 100 + 30 * r
        pin_l, name_l = BOT[r]
        pin_r, name_r = TOP[r]
        L += [f"CIRCLE Normal 54 {y-5} 66 {y+5}",
              f"CIRCLE Normal 294 {y-5} 306 {y+5}",
              f"TEXT 50 {y+4} Right 0.9 {pin_l}",
              f"TEXT 80 {y+4} Left 1.2 {name_l}",
              f"TEXT 290 {y+4} Right 0.9 {pin_r}",
              f"TEXT 250 {y+4} Right 1.2 {name_r}"]
    for y, pin, order, pname, left in [
        (100, 1, 7, "P2_1_RST", True), (250, 11, 9, "P2_11_IOU", True),
        (430, 23, 2, "P2_23_GND", True), (100, 2, 8, "P2_2_PWRD", False),
        (310, 16, 10, "P2_16_SDIO", False), (370, 20, 11, "P2_20_SCLK", False),
        (400, 22, 12, "P2_22_CSB", False),
    ]:
        x0, x1 = (60, 10) if left else (300, 490)
        L += [f"LINE Normal {x0} {y} {x1} {y}", f"PIN {x1} {y} NONE 0",
              f"PINATTR PinName {pname}", f"PINATTR SpiceOrder {order}"]
    # right side blocks
    L += ["RECTANGLE Normal 540 80 820 190",
          "TEXT 680 104 Center 1.2 J1 KLD-0202-B / JP1",
          "TEXT 680 130 Center 1.0 5 V DC INPUT, 1 A",
          "TEXT 680 156 Center 1.0 D1 SS24 / F1 / D2 LED",
          "RECTANGLE Normal 850 80 1160 190",
          "TEXT 1005 104 Center 1.1 P1 SYNC 5P (NC)",
          "TEXT 1005 142 Center 1.1 J2 40M SMA / 40 MHz x25",
          "TEXT 1005 168 Center 1.0 (NC)",
          "RECTANGLE Normal 540 220 820 380",
          "TEXT 680 244 Center 1.2 AD9910 + 40 MHz TCXO",
          "TEXT 680 272 Center 1.0 32b FTW / 16b POW / 14b ASF",
          "TEXT 680 300 Center 1.0 CFR3: 40 MHz x25",
          "TEXT 680 328 Center 1.0 SYNC/PLL_LOCK/RAM",
          "TEXT 680 356 Center 1.0 DGND plane",
          "RECTANGLE Normal 850 210 1160 380",
          "TEXT 1005 234 Center 1.2 J3 OUT SMA",
          "TEXT 1005 262 Center 1.0 0.5 Vpk",
          "TEXT 1005 310 Center 1.2 J4 /IOUT SMA",
          "TEXT 1005 338 Center 1.0 (NC)",
          "LINE Normal 1160 300 1180 300", "PIN 1180 300 NONE 0",
          "PINATTR PinName OUT", "PINATTR SpiceOrder 3",
          "TEXT 1170 286 Right 1.1 OUT",
          "RECTANGLE Normal 540 400 820 500",
          "TEXT 680 424 Center 1.1 U1-U3 AX1117 + L1-L3",
          "TEXT 680 452 Center 1.0 AVDD-1V8 / AVDD-3V3",
          "TEXT 680 480 Center 1.0 DVDD-1V8 / DVDD-3V3",
          "RECTANGLE Normal 850 400 1160 500",
          "TEXT 1005 424 Center 1.1 P3 2x10 PARALLEL (NC)",
          "TEXT 1005 452 Center 1.0 D0-D15, F1/F2",
          "TEXT 1005 480 Center 1.0 PDCLK, TXENABLE, 100R"]
    L += ["SYMATTR Prefix X", "SYMATTR SpiceModel AD9910_MODULE",
          "SYMATTR Description AD9910 normal-version, P2 2x13 rows, landscape"]
    return "\n".join(L) + "\n"


NEW_SUBCKT = """* 2026F AD9910 normal-version module: P2 2x13, used controls only
.subckt AD9910_MODULE v5 gnd out ftwd powd asfd reset pwrd ioupdate sdio sclk csb
B_ph phase 0 V=idt(2*pi*V(ftwd))
B_out out 0 V=0.5*V(asfd)*sin(V(phase)+V(powd))
Rreset reset 0 1Meg
Rpwrd pwrd 0 1Meg
Riou ioupdate 0 1Meg
Rsdio sdio 0 1Meg
Rsclk sclk 0 1Meg
Rcsb csb 0 1Meg
.ends
"""


def update_lib() -> None:
    base.MODULE_SUBCKT = NEW_SUBCKT
    base.update_lib()


def shift_fe(lines, dx=-400):
    out = []
    for line in lines:
        t = line.split()
        if not t:
            out.append(line)
        elif t[0] == "WIRE":
            out.append(f"WIRE {int(t[1])+dx} {t[2]} {int(t[3])+dx} {t[4]}")
        elif t[0] == "FLAG":
            out.append(f"FLAG {int(t[1])+dx} {t[2]} {t[3]}")
        elif t[0] == "TEXT":
            out.append(f"TEXT {int(t[1])+dx} {t[2]} {t[3]} {t[4]} {' '.join(t[5:])}")
        elif t[0] == "SYMBOL":
            out.append(f"SYMBOL {t[1]} {int(t[2])+dx} {t[3]} {t[4]}")
        else:
            out.append(line)
    return out


def zc_sections(lines):
    ix = next(i for i, l in enumerate(lines) if l.strip() == "FLAG 3000 1900 XBUF")
    iy = next(i for i, l in enumerate(lines) if l.strip() == "FLAG 3000 2600 Y")
    isup = next(i for i, l in enumerate(lines[iy:], start=iy)
                if l.startswith("SYMBOL voltage"))

    def sh(seg, dx, dy):
        out = []
        for line in seg:
            t = line.split()
            if not t:
                out.append(line)
            elif t[0] == "WIRE":
                x1, y1, x2, y2 = map(int, t[1:5])
                out.append(f"WIRE {x1+dx} {y1+dy} {x2+dx} {y2+dy}")
            elif t[0] == "FLAG":
                x, y = map(int, t[1:3])
                out.append(f"FLAG {x+dx} {y+dy} {t[3]}")
            elif t[0] == "TEXT":
                x, y = int(t[1]), int(t[2])
                out.append(f"TEXT {x+dx} {y+dy} {t[3]} {t[4]} {' '.join(t[5:])}")
            elif t[0] == "SYMBOL":
                x, y = int(t[2]), int(t[3])
                out.append(f"SYMBOL {t[1]} {x+dx} {y+dy} {t[4]}")
            else:
                out.append(line)
        return out

    return (lines[:ix] + sh(lines[ix:iy], -200, 0)
            + sh(lines[iy:isup], 400, -700) + lines[isup:])


def asc(f_src="20.1k", f_dds="20.1k", phase="pi/2", asf="1", case="A2",
        pt="0", at="1"):
    L = ["Version 4", "SHEET 1 3500 3500"]
    # board
    v2.sym(L, "STM32F103VET6_BOARD", 100, 450, "R0", "U_MCU")
    v2.F(L, 820, 840, "0")
    v2.T(L, 100, 1355, "Left", "USED: B12 CS / B13 SCK / B15 SDIO / C6 IOU / C7 MR / A2,A3 CAPTURE", 1.3)
    v2.T(L, 100, 1382, "Left", "VENDOR DEMO (F103RCT6): SDIO PA5, SCLK PA2, CS PB10, MR PA6, IOU PC3, PWR PC13", 1.3)
    v2.T(L, 100, 1409, "Left", "THIS BUILD: SDIO B15, SCLK B13, CS B12, MR C7, IOU C6, P2-2 PWR = GND (RUN)", 1.3)
    # firmware
    v2.sym(L, "STM32_FW_DPLL", 1050, 100, "R0", "U_FW",
           spiceline=(f"F_DDS={{{f_dds}}} KP={{KP}} KI={{KI}} PHASE_CMD={{{phase}}} "
                      f"ASF={{{asf}}} PHI_TRIM={{{pt}}} ASF_TRIM={{{at}}} "
                      "F_SYS=1G T_SPI=5u T_CMP=100n"))
    v2.F(L, 2150, 382, "0")
    v2.T(L, 1050, 70, "Left", "STM32 FIRMWARE MODEL", 1.4)
    # module
    v2.sym(L, "AD9910_MODULE", 1050, 450, "R0", "U_DDS")
    for x, y, net in [
        (1060, 550, "C7"), (1060, 700, "C6"), (1060, 880, "0"),
        (1540, 550, "0"), (1540, 760, "B15"), (1540, 820, "B13"),
        (1540, 850, "B12"),
    ]:
        v2.F(L, x, y, net)
    for x in (1750, 1900, 2050):
        v2.w(L, x, 382, x, 420)
    v2.F(L, 2230, 420, "5V")
    v2.F(L, 2230, 750, "OUT")
    v2.T(L, 2260, 750, "Left", "DDS OUT 0.5 Vpk", 1.3)
    # digital link table
    v2.T(L, 1000, 1040, "Left", "P2 CONTROL LINK", 1.4)
    for i, s in enumerate([
        "B12 -> P2-22 CSB", "B13 -> P2-20 SCK", "B15 -> P2-16 SDIO",
        "C6  -> P2-11 IOUP", "C7  -> P2-1  RST", "GND -> P2-23..26",
        "P2-2 PWR = 0 (RUN)", "P2-3/4/10/18 NC", "P2-5..9/12..15 = GND",
        "A2/A3 <- U4/U6 (MCU capture)",
    ]):
        v2.T(L, 1000, 1070 + 22 * i, "Left", s, 1.0)
    # front end, shifted left 400
    FE = []
    v2.front_end(FE)
    FE = zc_sections(FE)
    L += shift_fe(FE, -400)
    v2.T(L, 2600, 140, "Left", "ANALOG FRONT END - DISCRETE COMPONENTS", 2.8)
    v2.T(L, 2600, 182, "Left", "standard R/C/OPA192/TLV3501 circuit; BOM at lower left", 1.4)
    # BOM
    v2.T(L, 100, 1520, "Left", "FRONT-END BOM", 2)
    bom = [
        "R1 50 1%    R2 1Meg 1%   C1 15p C0G    R3 10Meg 1%",
        "R4 50 1%    R5 100 1%    C2 1n C0G     R6 1Meg 1%",
        "R7 1k 0.1%  R8 3k 0.1%   C4 15p C0G    R11 50 1%   R12 1Meg 1%",
        "R16 10k 1%  R17 10k 1%   R18 10k 1%    R19 10k 1%  C12 10u  C13 10u",
        "R14 10k 1%  R20 20k 1%   R21 10k 1%    R22 10k 1%  C15 10u  C16 10u",
        "R23 10k 1%  R24 10k 1%   R25 10k 1%    R26 20k 1%",
        "U1 U2 U3 OPA192; U4 U6 TLV3501; U5 ADG409BNZ (A/B parallel SPDT); R15 100k",
        "C5 C6 C7 10u supply decoupling;  module 5 V 1 A;  VCC/VEE +/-12 V",
        "Ratings: 50R 1/4W; R7/R8 0.1%; C1/C2/C4 C0G 50V; C12/C13/C15/C16 10u 16V X7R; C5/C6 25V; C7 16V",
        "System: AD9910 normal module 5V/1A; STM32 Guide board; U5 ADG409BNZ; 5V/1A adapter; SMA/BNC cables; P2 2x13 socket",
    ]
    for i, s in enumerate(bom):
        v2.T(L, 100, 1560 + 28 * i, "Left", s, 1.3)
    # directives
    dirs = [
        ".lib req2_dds.lib",
        ".lib UniversalOpAmp2.lib",
        f".param F_SRC={f_src} F_DDS={f_dds} PHASE_CMD={phase} ASF={asf} MODE=1",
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
        v2.directive(L, 100, 1850 + 34 * i, d)
    v2.T(L, 100, 2400, "Left", "P2 STATIC TIES ON INTERFACE BOARD: 2/5/6/7/8/9/12/13/14/15 -> GND; 3/4/10/18 NC; 23..26 GND", 1.2)
    v2.T(L, 100, 2430, "Left", "MODULE POWER: J1 KLD-0202-B / JP1, 5 V 1 A; BOARD FROM USB; COMMON GND", 1.2)
    v2.T(L, 100, 2460, "Left", "P2 ROW ORDER: TOP = EVEN 2..26, BOTTOM = ODD 1..25 (PCB SILKSCREEN)", 1.2)
    v2.T(L, 100, 2490, "Left", "U5 MODE: 0=BUF DIRECT, 1=DDSG; R15 100k pulldown; EN=+5 V; A1=GND", 1.2)
    v2.T(L, 100, 100, "Left", f"2026F FULL CHAIN {case} - A1 DIRECT + A2-A4 DDS", 2.8)
    v2.T(L, 100, 175, "Left", "One board: BUF/DDS selector U5 (ADG409BNZ), normal AD9910 P2 2x13, discrete FE", 1.4)
    return "\n".join(L) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "AD9910_MODULE.asy").write_text(module_symbol(), encoding="utf-8")
    (OUT / "STM32_FW_DPLL.asy").write_text(v2.fw_symbol(), encoding="utf-8")
    (OUT / "OPA192.asy").write_text(v2.opa_symbol(), encoding="utf-8")
    (OUT / "TLV3501.asy").write_text(v2.tlv_symbol(), encoding="utf-8")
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
    print("wrote compact landscape-module schematics")


if __name__ == "__main__":
    main()
