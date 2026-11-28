#!/usr/bin/env python3
"""850x860 Wildfire Guide symbol: narrow right blocks, roomy left side."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"
W, H = 850, 860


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
        rect(60, 20, 220, 80), text(140, 36, "6CH ADC", 1.5, "Center"),
        rect(280, 20, 560, 80), text(420, 36, "CAMERA", 1.5, "Center"),
        rect(720, 20, 800, 60), text(760, 34, "TF", 1.5, "Center"),
        # MCU
        rect(220, 120, 480, 300),
        text(350, 200, "STM32F103VET6", 1.5, "Center"),
        text(350, 225, "WILDFIRE GUIDE", 1.5, "Center"),
        # left boxes
        rect(40, 120, 160, 300), text(100, 136, "JTAG", 1.5, "Center"),
        rect(40, 340, 160, 480), text(100, 356, "USB", 1.5, "Center"),
        rect(40, 600, 180, 720), text(110, 616, "POWER", 1.5, "Center"),
        # right block 1
        rect(620, 120, 800, 180),
        text(710, 134, "VREF / SDIO", 1.5, "Center"),
        text(710, 152, "UNUSED", 1.2, "Center"),
        # right block 2: full I2S
        rect(620, 200, 800, 470),
        text(710, 214, "I2S/SPI2", 2, "Center"),
        # right block 3
        rect(620, 490, 800, 550),
        text(710, 504, "SPI1", 1.5, "Center"),
        text(710, 522, "UNUSED", 1.2, "Center"),
        # right block 4: full I2C
        rect(620, 570, 800, 840),
        text(710, 584, "I2C1/2-USART2/3", 1.5, "Center"),
    ]
    for r, (y, a, b) in enumerate(zip(I2S_ROWS, I2S_L, I2S_R)):
        L += [circle(670, y), circle(720, y)]
        L.append(text(658, y + 3, ("*" if (a, r) in USED_I2S else "") + a, 1.2, "Right"))
        L.append(text(736, y + 3, ("*" if (b, r) in USED_I2S else "") + b, 1.2, "Left"))
    for r, (y, a, b) in enumerate(zip(I2C_ROWS, I2C_L, I2C_R)):
        L += [circle(670, y), circle(720, y)]
        L.append(text(658, y + 3, ("*" if (a, r) in USED_I2C else "") + a, 1.2, "Right"))
        L.append(text(736, y + 3, ("*" if (b, r) in USED_I2C else "") + b, 1.2, "Left"))

    # ONBOARD
    L += [rect(200, 360, 560, 560), text(380, 374, "ONBOARD", 2, "Center")]
    for y, lab in ((400, "KEY1"), (440, "KEY2"), (480, "TPAD")):
        L += [f"LINE Normal 176 {y} 200 {y}", text(212, y - 4, lab, 1.5, "Left")]
    for y, lab in ((400, "LED"), (440, "BEEP"), (480, "TX"), (520, "RX")):
        L += [f"LINE Normal 560 {y} 576 {y}", text(544, y - 4, lab, 1.5, "Right")]

    L += [rect(220, 600, 560, 700), text(390, 616, "JP8", 1.5, "Center")]
    L += [rect(220, 740, 500, 820), text(360, 756, "LCD", 1.5, "Center")]

    pins = [
        ("B12", 670, 230), ("B13", 720, 230), ("B15", 720, 270),
        ("C6", 670, 310), ("C7", 720, 310), ("B8", 670, 350),
        ("GND", 720, 390), ("5V", 670, 430), ("3V3", 720, 430),
        ("A2", 670, 680), ("A3", 670, 720),
        ("KEY1", 176, 400), ("KEY2", 176, 440), ("TPAD", 176, 480),
        ("LED", 576, 400), ("BEEP", 576, 440), ("TX", 576, 480), ("RX", 576, 520),
    ]
    for order, (name, x, y) in enumerate(pins, start=1):
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description 850x860: narrow right blocks, roomy left, full I2S/I2C",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F wide-left Wildfire Guide symbol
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
            "Version 4", "SHEET 1 1800 1600",
            "SYMBOL STM32F103VET6_BOARD 450 350 R0",
            "SYMATTR InstName U1",
            "TEXT 80 40 Left 1.5 ;850 x 860 / NARROW RIGHT BLOCKS",
            "TEXT 80 1520 Left 1.5 !.lib req2_dds.lib",
        ]) + "\n"
    return "\n".join([
        "Version 4", "SHEET 1 2400 1800",
        "SYMBOL STM32F103VET6_BOARD 300 350 R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 1550 1000 R0",
        "SYMATTR InstName J2",
        "TEXT 80 40 Left 1.5 ;850 x 860 / NARROW RIGHT BLOCKS + AD9910",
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
    print("wrote 850x860 wide-left STM32F103VET6_BOARD.asy")


if __name__ == "__main__":
    main()
