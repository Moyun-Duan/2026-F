#!/usr/bin/env python3
"""Small functional Wildfire Guide symbol, 800x1000.

Only the headers that actually leave the board keep their pins:
  I2S/SPI2 (all 12 holes), I2C A2/A3, ONBOARD keys/LED/beeper/UART.
Everything else is shrunk to a labelled box, which frees space for the two
main header groups.  Text anchors in LTspice symbols are baselines.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"

W, H = 800, 1000

I2S_ROWS = [200, 248, 296, 344, 392, 440]
I2S_L = ["B12", "B14", "C6", "B8", "B1", "5V"]
I2S_R = ["B13", "B15", "C7", "B9", "GND", "3V3"]
I2C_ROWS = [536, 584]
I2C_L = ["A2", "A3"]
USED_I2S = {(592, 200), (640, 200), (640, 248), (592, 296), (640, 296),
            (592, 344), (640, 392), (592, 440), (640, 440)}


def text(x, y, s, size=1.5, align="Left"):
    return f"TEXT {x} {y} {align} {size} {s}"


def rect(x1, y1, x2, y2):
    return f"RECTANGLE Normal {x1} {y1} {x2} {y2}"


def circle(x, y, r=7):
    return f"CIRCLE Normal {x-r} {y-r} {x+r} {y+r}"


def row_label(x, y, s, size=1.5, align="Left"):
    dy = {1: 2, 1.5: 3, 2: 4}[size]
    return text(x, y + dy, s, size, align)


def build_symbol() -> str:
    L = [
        "Version 4", "SymbolType CELL",
        rect(0, 0, W, H),
        text(W // 2, -34, "WILDFIRE GUIDE STM32F103VET6 - SIGNAL HEADERS", 2.5, "Center"),
        text(W // 2, H + 16, "* = USED HERE   |   SMALL BOXES = UNUSED HEADERS, PINS OMITTED", 1.5, "Center"),
        # MCU
        rect(240, 300, 440, 500),
        text(340, 390, "STM32F103VET6", 2, "Center"),
        text(340, 420, "WILDFIRE GUIDE", 1.5, "Center"),
        # unused headers, boxes only
        rect(40, 40, 160, 100), text(100, 56, "6CH ADC", 1.5, "Center"),
        rect(200, 40, 360, 100), text(280, 56, "CAMERA", 1.5, "Center"),
        rect(680, 40, 760, 80), text(720, 54, "TF", 1.5, "Center"),
        rect(40, 160, 120, 280), text(80, 176, "JTAG", 1.5, "Center"),
        rect(40, 320, 120, 440), text(80, 336, "USB", 1.5, "Center"),
        rect(40, 900, 160, 980), text(100, 916, "POWER", 1.5, "Center"),
        rect(200, 880, 500, 960), text(350, 896, "JP8", 1.5, "Center"),
        rect(520, 880, 700, 960), text(610, 896, "LCD", 1.5, "Center"),
        # I2S/SPI2 full header
        rect(520, 160, 780, 480),
        text(650, 178, "I2S/SPI2", 2, "Center"),
    ]
    for y, a, b in zip(I2S_ROWS, I2S_L, I2S_R):
        L += [circle(592, y), circle(640, y)]
        for x, lab, align in ((576, a, "Right"), (656, b, "Left")):
            used = (x == 576 and (592, y) in USED_I2S) or (x == 656 and (640, y) in USED_I2S)
            L.append(row_label(x, y, ("*" if used else "") + lab, 1.5, align))
    # I2C A2/A3
    L += [rect(520, 500, 780, 660), text(650, 518, "I2C1/2-USART2/3", 2, "Center")]
    for y, lab in zip(I2C_ROWS, I2C_L):
        L += [circle(592, y), row_label(576, y, "*" + lab, 1.5, "Right")]
    L.append(text(656, 536, "ZC CAPTURE", 1.5, "Left"))
    L.append(text(656, 584, "ZC CAPTURE", 1.5, "Left"))

    # ONBOARD block
    L += [rect(200, 660, 480, 860), text(340, 674, "ONBOARD", 2, "Center")]
    for y, lab in ((704, "KEY1"), (752, "KEY2"), (800, "TPAD")):
        L += [f"LINE Normal 176 {y} 200 {y}", row_label(212, y, lab, 1.5, "Left")]
    for y, lab in ((704, "LED"), (752, "BEEP"), (800, "TX"), (848, "RX")):
        L += [f"LINE Normal 480 {y} 496 {y}", row_label(468, y, lab, 1.5, "Right")]

    pins = [
        ("B12", 592, 200), ("B13", 640, 200), ("B15", 640, 248),
        ("C6", 592, 296), ("C7", 640, 296), ("B8", 592, 344),
        ("GND", 640, 392), ("5V", 592, 440), ("3V3", 640, 440),
        ("A2", 592, 536), ("A3", 592, 584),
        ("KEY1", 176, 704), ("KEY2", 176, 752), ("TPAD", 176, 800),
        ("LED", 496, 704), ("BEEP", 496, 752), ("TX", 496, 800), ("RX", 496, 848),
    ]
    for order, (name, x, y) in enumerate(pins, start=1):
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description Small functional board: I2S/SPI2 + A2/A3 + onboard UI; unused headers boxed",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F small Wildfire Guide symbol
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


def build_asc(only: bool) -> str:
    if only:
        return "\n".join([
            "Version 4", "SHEET 1 1800 2000",
            "SYMBOL STM32F103VET6_BOARD 450 350 R0",
            "SYMATTR InstName U1",
            "TEXT 100 40 Left 1.5 ;SMALL BOARD SYMBOL - 800 x 1000",
            "TEXT 100 1900 Left 1.5 !.lib req2_dds.lib",
        ]) + "\n"
    return "\n".join([
        "Version 4", "SHEET 1 2400 2000",
        "SYMBOL STM32F103VET6_BOARD 300 300 R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 1500 940 R0",
        "SYMATTR InstName J2",
        "TEXT 100 60 Left 1.5 ;SMALL BOARD + AD9910",
        "TEXT 100 1900 Left 1.5 !.lib req2_dds.lib",
        "TEXT 100 1930 Left 1.5 !.param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
        "TEXT 100 1960 Left 1.5 !.tran 0 0.2m 0 100n",
    ]) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STM32F103VET6_BOARD.asy").write_text(build_symbol(), encoding="utf-8")
    (OUT / "stm32_board_symbol_only.asc").write_text(build_asc(True), encoding="utf-8")
    (OUT / "stm32_board_wiring.asc").write_text(build_asc(False), encoding="utf-8")
    update_lib()
    print("wrote small STM32F103VET6_BOARD.asy + asc; updated lib")


if __name__ == "__main__":
    main()
