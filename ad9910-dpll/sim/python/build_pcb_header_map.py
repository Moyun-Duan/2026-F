#!/usr/bin/env python3
"""Build the Wildfire Guide board-header locator for LTspice.

All coordinates are pixels of the official 985x857 top-view drawing
(F103-指南者-尺寸图.jpg).  The LTspice symbol keeps those proportions; the
schematic only scales them uniformly (S units per pixel) and flips Y.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"
S = 2.4
IMG_H = 857
BOARD = (212, 83, 786, 810)


def X(px: float) -> int:
    return int(round(px * S))


def Y(py: float) -> int:
    return int(round(py * S))


def rect(x0, y0, x1, y1):
    return f"RECTANGLE Normal {X(min(x0, x1))} {Y(max(y0, y1))} {X(max(x0, x1))} {Y(min(y0, y1))}"


def line(x0, y0, x1, y1):
    return f"LINE Normal {X(x0)} {Y(y0)} {X(x1)} {Y(y1)}"


def circle(cx, cy, r):
    return f"CIRCLE Normal {X(cx - r)} {Y(cy - r)} {X(cx + r)} {Y(cy + r)}"


def text(px, py, s, size=2, align="Left"):
    # LTspice text grows upward from its anchor; shift by half a line so the
    # anchor lands on the visual centre of the row.
    dy = {1: 3, 1.5: 4, 2: 5, 2.5: 6, 3: 7}.get(size, 5)
    return f"TEXT {X(px)} {Y(py) + dy} {align} {size} {s}"


def pad(cx, cy, w=20, h=6):
    return rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


RIGHT_HEADERS = [
    ("VREF", [133, 147, 162, 177],
     ["GND", "C5", "A5", "A6"], ["3V3", "C6", "A7", "C4"]),
    ("SDIO", [214, 229, 244, 259, 274, 289],
     ["C8", "C9", "C10", "C11", "B8", "B9"],
     ["D2", "C12", "C6", "C7", "GND", "3V3"]),
    ("I2S/SPI2", [319, 334, 349, 364, 379, 394],
     ["B12", "B14", "C6", "B8", "B1", "5V"],
     ["B13", "B15", "C7", "B9", "GND", "3V3"]),
    ("SPI1", [424, 439, 454, 469, 484, 499],
     ["A4", "A6", "E5", "C13", "B0", "5V"],
     ["A5", "A7", "E6", "C4", "GND", "3V3"]),
    ("I2C1/2-USART2/3", [529, 544, 559, 574, 589, 604],
     ["B6", "B5", "A2", "A3", "B10", "B11"],
     ["B7", "A8", "A11", "A12", "URX", "UTX"]),
]

USED = {
    (722, 319), (757, 319), (757, 334), (722, 349), (757, 349),
    (722, 364), (757, 379), (757, 394), (722, 559), (722, 574),
}

CAMERA_TOP = ["PC7", "PC6", "PB15", "PB14", "PB13", "PB12", "PB11", "PB10", "PB9", "PB8"]
CAMERA_BOT = ["GND", "PC5", "PD3", "PC4", "PC3", "PA8", "PC2", "PA2", "PA3", "3V3"]
JP8_TOP = ["GND", "PD10", "PD8", "PB14", "PB12", "PB10", "PB8", "PD1",
           "PD15", "PD4", "PD11", "PE0", "PE2", "PE4", "5V", "3V3"]
JP8_BOT = ["PE1", "PD9", "PB15", "PB13", "PB11", "PE9", "PE7", "PD0",
           "PD14", "PD5", "PD7", "PD13", "PE3", "BK", "GND", "GND"]


def build_symbol() -> str:
    L: list[str] = ["Version 4", "SymbolType CELL"]
    L.append(text(495, 55, "WILDFIRE GUIDE STM32F103VET6", 3, "Center"))
    L.append(text(495, 70, "BOARD HEADER LOCATOR - 1:1 FROM OFFICIAL PCB DRAWING", 2, "Center"))
    L.append(rect(*BOARD))

    # ---- right-hand headers -------------------------------------------------
    for name, rows, left, right in RIGHT_HEADERS:
        top, bot = rows[0] - 8, rows[-1] + 8
        L.append(rect(670, top, 775, bot))
        L.append(text(665, (rows[0] + rows[-1]) / 2, name, 2, "Right"))
        for py, la, ra in zip(rows, left, right):
            L.append(pad(722, py))
            L.append(pad(757, py))
            for cx in (722, 757):
                if (cx, py) in USED:
                    L.append(rect(cx - 12, py - 5, cx + 12, py + 5))
            L.append(text(676, py, la, 1, "Left"))
            L.append(text(699, py, ra, 1, "Left"))

    # ---- 6-channel ADC ------------------------------------------------------
    L.append(rect(325, 93, 386, 170))
    L.append(text(325, 88, "ADC6", 2, "Left"))
    for i, cx in enumerate([333, 347, 363, 377]):
        L.append(pad(cx, 113, 7, 20))
        L.append(pad(cx, 148, 7, 20))
        L.append(text(cx, 99, ["VR", "3V3", "C0", "C5"][i], 1, "Center"))
        L.append(text(cx, 162, ["C1", "C3", "C4", "C2"][i], 1, "Center"))

    # ---- camera -------------------------------------------------------------
    L.append(rect(498, 96, 658, 146))
    L.append(text(578, 156, "CAMERA", 2, "Center"))
    for i in range(10):
        cx = 512 + 15 * i
        L.append(pad(cx, 113, 10, 9))
        L.append(pad(cx, 128, 10, 9))
        L.append(text(cx, 102, CAMERA_TOP[i], 1, "Center"))
        L.append(text(cx, 141, CAMERA_BOT[i], 1, "Center"))

    # ---- JP8 ---------------------------------------------------------------
    L.append(rect(375, 660, 621, 712))
    L.append(text(370, 684, "JP8", 2.5, "Right"))
    for i in range(16):
        cx = 385 + 15 * i
        L.append(pad(cx, 677, 10, 9))
        L.append(pad(cx, 692, 10, 9))
        L.append(text(cx, 666, JP8_TOP[i], 1, "Center"))
        L.append(text(cx, 705, JP8_BOT[i], 1, "Center"))

    # ---- left-hand connectors ----------------------------------------------
    L.append(rect(265, 138, 305, 297))
    L.append(text(285, 130, "JTAG", 2.5, "Center"))
    for i in range(10):
        py = 150 + 15 * i
        L.append(pad(277, py, 10, 10))
        L.append(pad(292, py, 10, 10))

    L.append(rect(245, 322, 310, 408))
    L.append(text(277, 314, "SWD", 2.5, "Center"))
    for py in (335, 350, 366, 381, 396):
        L.append(pad(260, py, 10, 10))

    L.append(rect(225, 414, 300, 500))
    L.append(text(262, 420, "USB-UART", 1.5, "Center"))
    for py in (427, 442, 457, 472, 487):
        L.append(pad(242, py))
        L.append(pad(277, py))

    L.append(rect(225, 505, 300, 610))
    L.append(text(262, 550, "USB", 3.0, "Center"))
    L.append(text(262, 575, "DEVICE", 2.5, "Center"))

    # ---- power / keys / display / storage ----------------------------------
    L.append(rect(212, 108, 242, 132))
    L.append(text(227, 101, "DC5V", 2, "Center"))

    L.append(rect(212, 620, 260, 712))
    L.append(text(236, 652, "POWER", 2, "Center"))
    L.append(text(236, 675, "ON", 1.5, "Center"))
    L.append(text(236, 690, "OFF", 1.5, "Center"))

    L.append(rect(212, 730, 260, 795))
    L.append(text(236, 755, "DC IN", 2, "Center"))

    for cx, label in ((343, "RESET"), (419, "K1"), (496, "K2")):
        L.append(circle(cx, 777, 18))
        L.append(text(cx, 802, label, 2, "Center"))

    L.append(rect(655, 630, 735, 730))
    L.append(text(695, 680, "TF", 3, "Center"))

    L.append(rect(310, 575, 435, 615))
    L.append(text(372, 595, "LCD", 2.5, "Center"))

    L.append(rect(505, 400, 595, 495))
    L.append(text(550, 447, "STM32F103VET6", 2, "Center"))

    L.append(circle(400, 255, 45))
    L.append(text(400, 200, "BUZZER", 2, "Center"))

    # ---- used-pin exit brackets --------------------------------------------
    exits = [319, 319 + 15, 319 + 30, 319 + 45, 319 + 60,
             319 + 75, 319 + 90, 319 + 105]
    L.append(line(780, min(exits), 780, max(exits)))
    for py in exits:
        L.append(line(780, py, 786, py))
    L.append(text(789, 290, "I2S/SPI2 8 NETS -> AD9910", 2, "Left"))

    L.append(line(780, 559, 780, 574))
    for py in (559, 574):
        L.append(line(780, py, 786, py))
    L.append(text(789, 540, "A2/A3 -> COMPARATOR", 2, "Left"))

    # ---- bottom legend ------------------------------------------------------
    L.append(text(495, 828, "97.0 x 123.0 mm   |   1 px = 0.169 mm   |   DOUBLE FRAME = PIN USED",
                  1.5, "Center"))
    L.append("SYMATTR Description Wildfire Guide header locator, official PCB proportions")
    return "\n".join(L) + "\n"


def build_ad9910_if() -> str:
    L: list[str] = [
        "Version 4",
        "SymbolType CELL",
        "RECTANGLE Normal 0 -160 300 160",
        "TEXT 150 150 Center 2 AD9910 INTERFACE",
        "TEXT 150 120 Center 1.5 AD9910 DDS MODULE",
        "TEXT 120 -50 Left 1 PHYSICAL 2x5 HEADER:",
        "TEXT 120 -70 Left 1 1 VCC3V3   2 GND",
        "TEXT 120 -90 Left 1 3 SCLK   4 SDIO   5 CS",
        "TEXT 120 -110 Left 1 6 IO_UPDATE   7 RESET",
        "TEXT 120 -130 Left 1 8 PWR_DWN   9 OUT   10 GND",
    ]
    pins = [
        ("CS", -126, 5),
        ("SCLK", -90, 3),
        ("SDIO", -54, 4),
        ("IO_UPDATE", -18, 6),
        ("RESET", 18, 7),
        ("PWR_DWN", 54, 8),
        ("GND", 90, 2),
        ("VCC3V3", 126, 1),
    ]
    for name, py, order in pins:
        L.append(f"PIN 0 {py} NONE 0")
        L.append(f"PINATTR PinName {name}")
        L.append(f"PINATTR SpiceOrder {order}")
    for name, py, order in [("OUT", -90, 9), ("GND2", 90, 10)]:
        L.append(f"PIN 300 {py} NONE 0")
        L.append(f"PINATTR PinName {name}")
        L.append(f"PINATTR SpiceOrder {order}")
    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel AD9910_MOD",
        "SYMATTR Description AD9910 module drawn in header-net order",
    ]
    return "\n".join(L) + "\n"


def build_map_asc() -> str:
    return "\n".join([
        "Version 4",
        "SHEET 1 3400 2200",
        "SYMBOL PCB_HEADER_MAP 0 0 R0",
        "SYMATTR InstName U1",
    ]) + "\n"


def build_wiring_asc() -> str:
    L = [
        "Version 4",
        "SHEET 1 3400 2200",
        "SYMBOL PCB_HEADER_MAP 0 0 R0",
        "SYMATTR InstName U1",
        "SYMBOL AD9910_IF 2050 892 R0",
        "SYMATTR InstName J2",
    ]
    nets = [
        ("B12", 766),
        ("B13", 802),
        ("B15", 838),
        ("C6", 874),
        ("C7", 910),
        ("B8", 946),
        ("GND", 982),
        ("3V3", 1018),
    ]
    for name, y in nets:
        L.append(f"WIRE 1886 {y} 2050 {y}")
        L.append(f"FLAG 1980 {y} {name}")
    for name, y in (("A2", 1342), ("A3", 1378)):
        L.append(f"WIRE 1886 {y} 1980 {y}")
        L.append(f"FLAG 1980 {y} {name}")
    L += [
        "WIRE 2350 802 2420 802",
        "FLAG 2420 1255 Y",
        "WIRE 2350 982 2420 982",
        "FLAG 2420 1075 0",
        "TEXT 2450 1500 Left 3 AD9910 INTERFACE",
        "TEXT 2450 1450 Left 2 MODULE DRAWN IN HEADER-NET ORDER; PHYSICAL 2x5 PINOUT IS INSIDE.",
        "TEXT 2450 1410 Left 2 B12 -> CS      B13 -> SCLK      B15 -> SDIO",
        "TEXT 2450 1380 Left 2 C6 -> IO_UPDATE   C7 -> RESET   B8 -> PWR_DWN",
        "TEXT 2450 1350 Left 2 GND -> GND       3V3 -> VCC3V3   5V NOT USED",
        "TEXT 2450 1320 Left 2 A2/A3 = ZERO-CROSS COMPARATOR OUTPUTS (TIM2_CH3/CH4)",
        "TEXT 2450 1290 Left 2 OUT -> OPA192 BUFFER -> Y",
        "TEXT 2450 1750 Left 2 !.lib req2_dds.lib",
        "TEXT 2450 1720 Left 2 !.param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
        "TEXT 2450 1690 Left 2 !.tran 0 0.2m 0 100n",
        "TEXT 2450 1660 Left 2 !.options plotwinsize=0",
        "TEXT 2450 1630 Left 2 !.save V(B12) V(B13) V(B15) V(C6) V(C7) V(B8) V(3V3) V(Y)",
    ]
    return "\n".join(L) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "PCB_HEADER_MAP.asy").write_text(build_symbol(), encoding="utf-8")
    (OUT / "AD9910_IF.asy").write_text(build_ad9910_if(), encoding="utf-8")
    (OUT / "pcb_header_map.asc").write_text(build_map_asc(), encoding="utf-8")
    (OUT / "pcb_header_wiring.asc").write_text(build_wiring_asc(), encoding="utf-8")
    print("wrote PCB_HEADER_MAP.asy AD9910_IF.asy pcb_header_map.asc pcb_header_wiring.asc")


if __name__ == "__main__":
    main()
