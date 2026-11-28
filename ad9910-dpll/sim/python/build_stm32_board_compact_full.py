#!/usr/bin/env python3
"""Compact full-board Wildfire Guide symbol, overlap-free.

Keeps the layout the user liked (JTAG/USB left, MCU + ONBOARD centre, right
2-column headers, 6-ch ADC / camera / TF top, JP8 + power + LCD bottom) and
only fixes text placement.  Labels use the PCB silkscreen names; * marks the
pins that are electrical in this design.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"

W, H = 1120, 1700
XL, XR = 896, 944  # right-header pad columns
LBL_L, LBL_R = 880, 960

HEADERS = [
    # title, rows, left labels, right labels, block top, block bottom
    ("VREF", [240, 288, 336, 384],
     ["GND", "C5", "A5", "A6"], ["3V3", "C6", "A7", "C4"], 216, 408),
    ("SDIO", [432, 480, 528, 576, 624, 672],
     ["C8", "C9", "C10", "C11", "B8", "B9"],
     ["D2", "C12", "C6", "C7", "GND", "3V3"], 408, 696),
    ("I2S/SPI2", [720, 768, 816, 864, 912, 960],
     ["B12", "B14", "C6", "B8", "B1", "5V"],
     ["B13", "B15", "C7", "B9", "GND", "3V3"], 696, 984),
    ("SPI1", [1008, 1056, 1104, 1152, 1200, 1248],
     ["A4", "A6", "E5", "C13", "B0", "5V"],
     ["A5", "A7", "E6", "C4", "GND", "3V3"], 984, 1272),
    ("I2C1/2-USART2/3", [1296, 1344, 1392, 1440, 1488, 1536],
     ["B6", "B5", "A2", "A3", "B10", "B11"],
     ["B7", "A8", "A11", "A12", "URX", "UTX"], 1272, 1560),
]

USED = {
    (896, 720), (944, 720), (944, 768), (896, 816), (944, 816),
    (896, 864), (944, 912), (896, 960), (944, 960),
    (896, 1392), (896, 1440),
}

CAM_TOP = ["PC7", "PC6", "PB15", "PB14", "PB13", "PB12", "PB11", "PB10", "PB9", "PB8"]
CAM_BOT = ["GND", "PC5", "PD3", "PC4", "PC3", "PA8", "PC2", "PA2", "PA3", "3V3"]
JP8_TOP = ["GND", "PD10", "PD8", "PB14", "PB12", "PB10", "PB8", "PD1",
           "PD15", "PD4", "PD11", "PE0", "PE2", "PE4", "5V", "3V3"]
JP8_BOT = ["PE1", "PD9", "PB15", "PB13", "PB11", "PE9", "PE7", "PD0",
           "PD14", "PD5", "PD7", "PD13", "PE3", "BK", "GND", "GND"]


def text(x, y, s, size=1.5, align="Left"):
    return f"TEXT {x} {y} {align} {size} {s}"


def rect(x1, y1, x2, y2):
    return f"RECTANGLE Normal {x1} {y1} {x2} {y2}"


def circle(x, y, r=7):
    return f"CIRCLE Normal {x-r} {y-r} {x+r} {y+r}"


def label_v(x, y, s, size=1.5, align="Left"):
    # text is anchored at its baseline; put the baseline just below the row
    dy = {1: 2, 1.5: 3, 2: 4}[size]
    return text(x, y + dy, s, size, align)


def build_symbol() -> str:
    L = [
        "Version 4",
        "SymbolType CELL",
        rect(0, 0, W, H),
        text(W // 2, -34, "WILDFIRE GUIDE STM32F103VET6 - FULL HEADER MAP", 2.5, "Center"),
        text(W // 2, H + 18, "PIN NAMES = PCB SILKSCREEN   |   * = USED HERE   |   PHYSICAL DETAIL: PCB_HEADER_MAP.asy", 2, "Center"),
        # centre blocks
        rect(420, 480, 660, 760),
        text(540, 600, "STM32F103VET6", 2, "Center"),
        text(540, 630, "WILDFIRE GUIDE", 1.5, "Center"),
        rect(300, 900, 720, 1160),
        text(510, 925, "ONBOARD", 2, "Center"),
        # left blocks
        rect(40, 240, 160, 520),
        text(100, 270, "J4", 2, "Center"),
        text(100, 295, "JTAG", 2, "Center"),
        rect(40, 580, 160, 800),
        text(100, 610, "USB", 2, "Center"),
        text(100, 635, "CH340", 2, "Center"),
        rect(40, 1180, 260, 1420),
        text(150, 1210, "POWER", 2, "Center"),
        text(150, 1235, "KEYS/LED/BEEP", 1.5, "Center"),
        # right-bottom blocks
        rect(260, 1560, 900, 1680),
        text(240, 1620, "JP8", 2, "Right"),
        rect(940, 1580, 1120, 1680),
        text(1030, 1600, "LCD", 2.5, "Center"),
        rect(980, 40, 1080, 110),
        text(1030, 60, "TF", 2.5, "Center"),
    ]

    # top headers
    L += [rect(60, 40, 260, 190), text(160, 24, "6CH ADC", 2, "Center")]
    for i, x in enumerate((100, 140, 180, 220)):
        L += [circle(x, 90), circle(x, 150)]
        L += [text(x, 70, ["VR", "3V3", "C0", "C5"][i], 1.5, "Center")]
        L += [text(x, 172, ["C1", "C3", "C4", "C2"][i], 1.5, "Center")]
    L += [rect(300, 40, 740, 190), text(520, 24, "CAMERA", 2, "Center")]
    for i in range(10):
        x = 330 + 44 * i
        L += [circle(x, 90), circle(x, 150)]
        L += [text(x, 74, CAM_TOP[i], 1, "Center")]
        L += [text(x, 170, CAM_BOT[i], 1, "Center")]

    # right 2-column headers
    for title, rows, left, right, top, bot in HEADERS:
        L.append(rect(800, top, 1080, bot))
        L.append(text(940, top + 12, title, 1.5, "Center"))
        for y, a, b in zip(rows, left, right):
            L += [circle(XL, y), circle(XR, y)]
            for x, lab, align in ((LBL_L, a, "Right"), (LBL_R, b, "Left")):
                used = (x == LBL_L and (XL, y) in USED) or (x == LBL_R and (XR, y) in USED)
                L.append(label_v(x, y, ("*" if used else "") + lab, 1.5, align))

    # JP8
    for i in range(16):
        x = 280 + 40 * i
        L += [circle(x, 1590), circle(x, 1650)]
        L += [text(x, 1574, JP8_TOP[i], 1, "Center")]
        L += [text(x, 1670, JP8_BOT[i], 1, "Center")]
    L.append(text(290, 1620, "JP8", 1.5, "Right"))

    # ONBOARD labels inside the block
    for y, lab in ((960, "KEY1"), (1008, "KEY2"), (1056, "TPAD")):
        L += [f"LINE Normal 272 {y} 300 {y}", label_v(312, y, lab, 1.5, "Left")]
    for y, lab in ((960, "LED"), (1008, "BEEP"), (1056, "TX"), (1104, "RX")):
        L += [f"LINE Normal 720 {y} 784 {y}", label_v(704, y, lab, 1.5, "Right")]

    # electrical pins: I2S/SPI2, A2/A3, onboard UI
    pins = [
        ("B12", 896, 720), ("B13", 944, 720), ("B15", 944, 768),
        ("C6", 896, 816), ("C7", 944, 816), ("B8", 896, 864),
        ("GND", 944, 912), ("5V", 896, 960), ("3V3", 944, 960),
        ("A2", 896, 1392), ("A3", 896, 1440),
        ("KEY1", 272, 960), ("KEY2", 272, 1008), ("TPAD", 272, 1056),
        ("LED", 784, 960), ("BEEP", 784, 1008), ("TX", 784, 1056), ("RX", 784, 1104),
    ]
    for order, (name, x, y) in enumerate(pins, start=1):
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description Compact full-board symbol; PCB silkscreen names; grid-friendly pins",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F compact full-board Wildfire Guide symbol
.subckt STM32F103VET6_BOARD b12 b13 b15 c6 c7 b8 gnd 5v 3v3 a2 a3 key1 key2 tpad led beep tx rx
V33 3v3 gnd 3.3
R5 5v gnd 1G
Rb12 b12 gnd 1G
Rb13 b13 gnd 1G
Rb15 b15 gnd 1G
Rc6 c6 gnd 1G
Rc7 c7 gnd 1G
Rb8 b8 gnd 1G
Ra2 a2 gnd 1G
Ra3 a3 gnd 1G
Rk1 key1 gnd 1G
Rk2 key2 gnd 1G
Rtp tpad gnd 1G
Rled led gnd 1G
Rbeep beep gnd 1G
Rtx tx gnd 1G
Rrx rx gnd 1G
.ends
"""


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    start = s.find("* 2026F")
    end = s.find(".ends", start)
    if start < 0 or end < 0:
        raise RuntimeError("board subckt not found")
    end += len(".ends")
    s = s[:start] + SUBCKT.rstrip() + s[end:]
    p.write_text(s, encoding="utf-8")


def build_symbol_asc() -> str:
    return "\n".join([
        "Version 4", "SHEET 1 2200 2400",
        "SYMBOL STM32F103VET6_BOARD 450 300 R0",
        "SYMATTR InstName U1",
        "TEXT 100 40 Left 2 ;COMPACT FULL-BOARD SYMBOL - PCB SILKSCREEN NAMES",
    ]) + "\n"


def build_wiring_asc() -> str:
    bx, by = 600, 400
    L = [
        "Version 4", "SHEET 1 3600 2800",
        f"SYMBOL STM32F103VET6_BOARD {bx} {by} R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 1950 1120 R0",
        "SYMATTR InstName J2",
        "TEXT 120 80 Left 2 ;COMPACT BOARD SYMBOL + AD9910 ON I2S/SPI2",
        "TEXT 120 110 Left 1.5 ;Board pins and wires are on the 16-unit grid; * pins are electrical.",
    ]
    for name, x, y in [
        ("B12", 896, 720), ("B13", 944, 720), ("B15", 944, 768),
        ("C6", 896, 816), ("C7", 944, 816), ("B8", 896, 864),
        ("3V3", 944, 960), ("GND", 944, 912),
    ]:
        L.append(f"FLAG {bx + x} {by + y} {name}")
    # AD9910_IF pins are drawn in header order at 32-unit pitch
    for y, net in [(-224, "B12"), (-192, "B13"), (-160, "B15"),
                   (-128, "C6"), (-96, "C7"), (-64, "B8"),
                   (0, "3V3"), (32, "GND")]:
        L.append(f"FLAG {1950} {1120 + y + 96} {net}")
    L += [
        f"FLAG {bx + 896} {by + 960} 5V",
        "TEXT 120 2500 Left 2 !.lib req2_dds.lib",
        "TEXT 120 2530 Left 2 !.param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
        "TEXT 120 2560 Left 2 !.tran 0 0.2m 0 100n",
        "TEXT 120 2590 Left 2 !.options plotwinsize=0",
    ]
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STM32F103VET6_BOARD.asy").write_text(build_symbol(), encoding="utf-8")
    (OUT / "stm32_board_symbol_only.asc").write_text(build_symbol_asc(), encoding="utf-8")
    (OUT / "stm32_board_wiring.asc").write_text(build_wiring_asc(), encoding="utf-8")
    update_lib()
    print("wrote compact STM32F103VET6_BOARD.asy + symbol/wiring asc; updated lib")


if __name__ == "__main__":
    main()
