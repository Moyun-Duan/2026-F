#!/usr/bin/env python3
"""800x620 Wildfire Guide symbol with four independent right-hand blocks."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"
W, H = 800, 620


def text(x, y, s, size=1.2, align="Left"):
    return f"TEXT {x} {y} {align} {size} {s}"


def rect(x1, y1, x2, y2):
    return f"RECTANGLE Normal {x1} {y1} {x2} {y2}"


def circle(x, y, r=7):
    return f"CIRCLE Normal {x-r} {y-r} {x+r} {y+r}"


PINS = [
    ("B12", 540, 180), ("B13", 590, 180), ("B15", 640, 180),
    ("C6", 540, 250), ("C7", 590, 250), ("B8", 640, 250),
    ("5V", 720, 180), ("3V3", 720, 220), ("GND", 720, 260),
    ("A2", 560, 380), ("A3", 600, 380),
    ("KEY1", 176, 360), ("KEY2", 176, 400), ("TPAD", 176, 440),
    ("LED", 496, 360), ("BEEP", 496, 400), ("TX", 496, 440), ("RX", 496, 480),
]


def build_symbol() -> str:
    L = [
        "Version 4", "SymbolType CELL",
        rect(0, 0, W, H),
        text(W // 2, -20, "WILDFIRE GUIDE STM32F103VET6 - SIGNAL HEADERS", 2.5, "Center"),
        text(W // 2, H + 16, "* = USED   |   RIGHT: SPI / PWR / CAPTURE / NC   |   SMALL BOXES = UNUSED HEADERS",
             1.2, "Center"),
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
        # ---- right block 1: SPI signals
        rect(510, 130, 660, 300),
        text(585, 120, "I2S/SPI2", 1.5, "Center"),
        # ---- right block 2: power
        rect(670, 130, 780, 300),
        text(725, 120, "PWR", 1.5, "Center"),
        # ---- right block 3: capture
        rect(510, 320, 660, 430),
        text(585, 310, "I2C A2/A3", 1.5, "Center"),
        # ---- right block 4: NC
        rect(670, 320, 780, 430),
        text(725, 310, "NC", 1.5, "Center"),
    ]
    # SPI labels above pads
    for lab, x, y in PINS[:6]:
        L += [circle(x, y), text(x, y - 16, "*" + lab, 1.2, "Center")]
    # power labels left of pads
    for lab, x, y in PINS[6:9]:
        star = "" if lab == "5V" else "*"
        L += [circle(x, y), text(704, y + 3, star + lab, 1.2, "Right")]
    # capture labels above pads
    for lab, x, y in PINS[9:11]:
        L += [circle(x, y), text(x, y - 16, "*" + lab, 1.2, "Center")]
    L += [text(560, 405, "ZC", 1.2, "Center"), text(600, 405, "ZC", 1.2, "Center")]
    # NC block text only
    for y, lab in ((352, "B14"), (382, "B9"), (412, "B1")):
        L.append(text(725, y, lab, 1.5, "Center"))

    # ONBOARD
    L += [rect(200, 320, 480, 510), text(340, 334, "ONBOARD", 2, "Center")]
    for y, lab in ((360, "KEY1"), (400, "KEY2"), (440, "TPAD")):
        L += [f"LINE Normal 176 {y} 200 {y}", text(212, y - 4, lab, 1.5, "Left")]
    for y, lab in ((360, "LED"), (400, "BEEP"), (440, "TX"), (480, "RX")):
        L += [f"LINE Normal 480 {y} 496 {y}", text(468, y - 4, lab, 1.5, "Right")]

    L += [rect(200, 520, 500, 600), text(350, 536, "JP8", 1.5, "Center")]
    L += [rect(520, 470, 700, 550), text(610, 486, "LCD", 1.5, "Center")]

    for order, (name, x, y) in enumerate(PINS, start=1):
        L += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}"]

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description 800x620 board, four right blocks: SPI / PWR / CAPTURE / NC",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F 800x620 four-block Wildfire Guide symbol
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
            "TEXT 80 40 Left 1.5 ;800 x 620 / FOUR RIGHT BLOCKS",
            "TEXT 80 1230 Left 1.5 !.lib req2_dds.lib",
        ]) + "\n"
    return "\n".join([
        "Version 4", "SHEET 1 2200 1500",
        "SYMBOL STM32F103VET6_BOARD 300 300 R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 1400 850 R0",
        "SYMATTR InstName J2",
        "TEXT 80 40 Left 1.5 ;800 x 620 / FOUR RIGHT BLOCKS + AD9910",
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
    print("wrote 800x620 four-block STM32F103VET6_BOARD.asy")


if __name__ == "__main__":
    main()
