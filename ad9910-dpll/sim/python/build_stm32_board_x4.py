#!/usr/bin/env python3
"""800x620 Wildfire Guide symbol: I2S header folded into 4 columns x 3 rows."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"
W, H = 800, 620


def text(x, y, s, size=1.5, align="Left"):
    return f"TEXT {x} {y} {align} {size} {s}"


def rect(x1, y1, x2, y2):
    return f"RECTANGLE Normal {x1} {y1} {x2} {y2}"


def circle(x, y, r=7):
    return f"CIRCLE Normal {x-r} {y-r} {x+r} {y+r}"


I2S_COLS = [560, 620, 680, 740]
I2S_ROWS = [160, 220, 280]
I2S_LABELS = [
    ["B12", "B13", "B15", "C6"],
    ["C7", "B8", "GND", "3V3"],
    ["5V", "B14", "B9", "B1"],
]
USED = {"B12", "B13", "B15", "C6", "C7", "B8", "GND", "3V3"}

PINS = [
    ("B12", 560, 160), ("B13", 620, 160), ("B15", 680, 160), ("C6", 740, 160),
    ("C7", 560, 220), ("B8", 620, 220), ("GND", 680, 220), ("3V3", 740, 220),
    ("5V", 560, 280),
    ("A2", 600, 350), ("A3", 660, 350),
    ("KEY1", 176, 350), ("KEY2", 176, 390), ("TPAD", 176, 430),
    ("LED", 496, 350), ("BEEP", 496, 390), ("TX", 496, 430), ("RX", 496, 470),
]


def build_symbol() -> str:
    L = [
        "Version 4", "SymbolType CELL",
        rect(0, 0, W, H),
        text(W // 2, -20, "WILDFIRE GUIDE STM32F103VET6 - SIGNAL HEADERS", 2.5, "Center"),
        text(W // 2, H + 16, "* = USED   |   I2S/SPI2 = 4 COLUMNS x 3 ROWS   |   SMALL BOXES = UNUSED HEADERS",
             1.5, "Center"),
        # top small boxes
        rect(40, 20, 160, 80), text(100, 36, "6CH ADC", 1.5, "Center"),
        rect(200, 20, 360, 80), text(280, 36, "CAMERA", 1.5, "Center"),
        rect(680, 20, 760, 60), text(720, 34, "TF", 1.5, "Center"),
        # MCU
        rect(220, 120, 400, 280),
        text(310, 190, "STM32F103VET6", 1.5, "Center"),
        text(310, 215, "WILDFIRE GUIDE", 1.5, "Center"),
        # left boxes
        rect(40, 120, 120, 240), text(80, 136, "JTAG", 1.5, "Center"),
        rect(40, 260, 120, 380), text(80, 276, "USB", 1.5, "Center"),
        rect(40, 520, 140, 600), text(90, 536, "POWER", 1.5, "Center"),
        # I2S 4x3
        rect(520, 130, 780, 300),
        text(650, 120, "I2S/SPI2", 2, "Center"),
    ]
    for r, y in enumerate(I2S_ROWS):
        for c, x in enumerate(I2S_COLS):
            lab = I2S_LABELS[r][c]
            L.append(circle(x, y))
            L.append(text(x, y - 16, ("*" if lab in USED else "") + lab, 1.5, "Center"))
    # I2C A2/A3
    L += [rect(520, 320, 780, 400), text(650, 310, "I2C1/2-USART2/3", 1.5, "Center")]
    for x, lab in ((600, "A2"), (660, "A3")):
        L += [circle(x, 350), text(x, 334, "*" + lab, 1.5, "Center")]
    L += [text(600, 375, "ZC", 1.5, "Center"), text(660, 375, "ZC", 1.5, "Center")]

    # ONBOARD
    L += [rect(200, 320, 480, 510), text(340, 334, "ONBOARD", 2, "Center")]
    for y, lab in ((360, "KEY1"), (400, "KEY2"), (440, "TPAD")):
        L += [f"LINE Normal 176 {y} 200 {y}", text(212, y - 4, lab, 1.5, "Left")]
    for y, lab in ((360, "LED"), (400, "BEEP"), (440, "TX"), (480, "RX")):
        L += [f"LINE Normal 480 {y} 496 {y}", text(468, y - 4, lab, 1.5, "Right")]

    # bottom small boxes
    L += [rect(200, 520, 500, 600), text(350, 536, "JP8", 1.5, "Center")]
    L += [rect(520, 420, 700, 500), text(610, 436, "LCD", 1.5, "Center")]

    for order, (name, x, y) in enumerate(PINS, start=1):
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description 800x620 board: I2S 4x3, A2/A3, onboard UI; unused headers boxed",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F 800x620 Wildfire Guide symbol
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
    p.write_text(s[:start] + SUBCKT.rstrip() + s[end:], encoding="utf-8")


def asc(only: bool) -> str:
    if only:
        return "\n".join([
            "Version 4", "SHEET 1 1600 1300",
            "SYMBOL STM32F103VET6_BOARD 400 300 R0",
            "SYMATTR InstName U1",
            "TEXT 80 40 Left 1.5 ;800 x 620 BOARD SYMBOL",
            "TEXT 80 1230 Left 1.5 !.lib req2_dds.lib",
        ]) + "\n"
    return "\n".join([
        "Version 4", "SHEET 1 2200 1500",
        "SYMBOL STM32F103VET6_BOARD 300 300 R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 1400 850 R0",
        "SYMATTR InstName J2",
        "TEXT 80 40 Left 1.5 ;800 x 620 BOARD + AD9910",
        "TEXT 80 1420 Left 1.5 !.lib req2_dds.lib",
        "TEXT 80 1450 Left 1.5 !.param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
        "TEXT 80 1480 Left 1.5 !.tran 0 0.2m 0 100n",
    ]) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STM32F103VET6_BOARD.asy").write_text(build_symbol(), encoding="utf-8")
    (OUT / "stm32_board_symbol_only.asc").write_text(asc(True), encoding="utf-8")
    (OUT / "stm32_board_wiring.asc").write_text(asc(False), encoding="utf-8")
    update_lib()
    print("wrote 800x620 STM32F103VET6_BOARD.asy")


if __name__ == "__main__":
    main()
