#!/usr/bin/env python3
"""800x860 Wildfire Guide symbol.

Right side: four independent blocks, top to bottom, in board order:
  VREF/SDIO (unused, small) -> I2S/SPI2 (full 2x6, original order)
  -> SPI1 (unused, small) -> I2C1/2 (full 2x6, A2/A3 used).
Useful header groups keep their original 2-column, 6-row arrangement.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"
W, H = 800, 860


def text(x, y, s, size=1.2, align="Left"):
    return f"TEXT {x} {y} {align} {size} {s}"


def rect(x1, y1, x2, y2):
    return f"RECTANGLE Normal {x1} {y1} {x2} {y2}"


def circle(x, y, r=7):
    return f"CIRCLE Normal {x-r} {y-r} {x+r} {y+r}"


I2S_L = ["B12", "B14", "C6", "B8", "B1", "5V"]
I2S_R = ["B13", "B15", "C7", "B9", "GND", "3V3"]
I2C_L = ["B6", "B5", "A2", "A3", "B10", "B11"]
I2C_R = ["B7", "A8", "A11", "A12", "URX", "UTX"]
I2S_ROWS = [230, 270, 310, 350, 390, 430]
I2C_ROWS = [600, 640, 680, 720, 760, 800]
USED_I2S = {("B12", 0), ("B13", 0), ("B15", 1), ("C6", 2), ("C7", 2),
            ("B8", 3), ("GND", 4), ("3V3", 5)}
USED_I2C = {("A2", 2), ("A3", 3)}


def build_symbol() -> str:
    L = [
        "Version 4", "SymbolType CELL",
        rect(0, 0, W, H),
        text(W // 2, -20, "WILDFIRE GUIDE STM32F103VET6 - SIGNAL HEADERS", 2.5, "Center"),
        text(W // 2, H + 16, "* = USED   |   RIGHT TOP->BOTTOM: VREF/SDIO, I2S/SPI2, SPI1, I2C1/2",
             1.2, "Center"),
        rect(40, 20, 160, 80), text(100, 36, "6CH ADC", 1.5, "Center"),
        rect(200, 20, 360, 80), text(280, 36, "CAMERA", 1.5, "Center"),
        rect(680, 20, 760, 60), text(720, 34, "TF", 1.5, "Center"),
        rect(220, 120, 400, 280),
        text(310, 190, "STM32F103VET6", 1.5, "Center"),
        text(310, 215, "WILDFIRE GUIDE", 1.5, "Center"),
        rect(40, 120, 120, 240), text(80, 136, "JTAG", 1.5, "Center"),
        rect(40, 260, 120, 380), text(80, 276, "USB", 1.5, "Center"),
        rect(40, 520, 140, 600), text(90, 536, "POWER", 1.5, "Center"),
        # right block 1: unused VREF/SDIO
        rect(510, 120, 780, 180),
        text(645, 134, "VREF / SDIO", 1.5, "Center"),
        text(645, 150, "UNUSED", 1.2, "Center"),
        # right block 2: I2S/SPI2 full 2x6
        rect(510, 200, 780, 470),
        text(645, 214, "I2S/SPI2", 2, "Center"),
        # right block 3: unused SPI1
        rect(510, 490, 780, 550),
        text(645, 504, "SPI1", 1.5, "Center"),
        text(645, 520, "UNUSED", 1.2, "Center"),
        # right block 4: I2C full 2x6
        rect(510, 570, 780, 840),
        text(645, 584, "I2C1/2-USART2/3", 1.5, "Center"),
    ]
    for r, (y, a, b) in enumerate(zip(I2S_ROWS, I2S_L, I2S_R)):
        L += [circle(560, y), circle(610, y)]
        L.append(text(548, y + 3, ("*" if (a, r) in USED_I2S else "") + a, 1.2, "Right"))
        L.append(text(626, y + 3, ("*" if (b, r) in USED_I2S else "") + b, 1.2, "Left"))
    for r, (y, a, b) in enumerate(zip(I2C_ROWS, I2C_L, I2C_R)):
        L += [circle(560, y), circle(610, y)]
        L.append(text(548, y + 3, ("*" if (a, r) in USED_I2C else "") + a, 1.2, "Right"))
        L.append(text(626, y + 3, ("*" if (b, r) in USED_I2C else "") + b, 1.2, "Left"))

    # ONBOARD
    L += [rect(200, 320, 480, 510), text(340, 334, "ONBOARD", 2, "Center")]
    for y, lab in ((360, "KEY1"), (400, "KEY2"), (440, "TPAD")):
        L += [f"LINE Normal 176 {y} 200 {y}", text(212, y - 4, lab, 1.5, "Left")]
    for y, lab in ((360, "LED"), (400, "BEEP"), (440, "TX"), (480, "RX")):
        L += [f"LINE Normal 480 {y} 496 {y}", text(468, y - 4, lab, 1.5, "Right")]

    L += [rect(200, 520, 500, 600), text(350, 536, "JP8", 1.5, "Center")]
    L += [rect(200, 620, 400, 700), text(300, 636, "LCD", 1.5, "Center")]

    pins = [
        ("B12", 560, 230), ("B13", 610, 230), ("B15", 610, 270),
        ("C6", 560, 310), ("C7", 610, 310), ("B8", 560, 350),
        ("GND", 610, 390), ("5V", 560, 430), ("3V3", 610, 430),
        ("A2", 560, 680), ("A3", 560, 720),
        ("KEY1", 176, 360), ("KEY2", 176, 400), ("TPAD", 176, 440),
        ("LED", 496, 360), ("BEEP", 496, 400), ("TX", 496, 440), ("RX", 496, 480),
    ]
    for order, (name, x, y) in enumerate(pins, start=1):
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description 800x860: VREF/SDIO, full I2S, SPI1, full I2C stacked",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F four-column Wildfire Guide symbol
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
            "Version 4", "SHEET 1 1700 1600",
            "SYMBOL STM32F103VET6_BOARD 420 350 R0",
            "SYMATTR InstName U1",
            "TEXT 80 40 Left 1.5 ;800 x 860 / FOUR STACKED BLOCKS",
            "TEXT 80 1520 Left 1.5 !.lib req2_dds.lib",
        ]) + "\n"
    return "\n".join([
        "Version 4", "SHEET 1 2300 1800",
        "SYMBOL STM32F103VET6_BOARD 300 350 R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 1450 1000 R0",
        "SYMATTR InstName J2",
        "TEXT 80 40 Left 1.5 ;800 x 860 / FOUR STACKED BLOCKS + AD9910",
        "TEXT 80 1720 Left 1.5 !.lib req2_dds.lib",
        "TEXT 80 1750 Left 1.5 !.param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
        "TEXT 80 1780 Left 1.5 !.tran 0 0.2m 0 100n",
    ]) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STM32F103VET6_BOARD.asy").write_text(build_symbol(), encoding="utf-8")
    (OUT / "stm32_board_symbol_only.asc").write_text(asc(True), encoding="utf-8")
    (OUT / "stm32_board_wiring.asc").write_text(asc(False), encoding="utf-8")
    update_lib()
    print("wrote 800x860 stacked-column STM32F103VET6_BOARD.asy")


if __name__ == "__main__":
    main()
