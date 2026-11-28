#!/usr/bin/env python3
"""Functional Wildfire Guide board symbol for LTspice.

Not a PCB replica: a usable custom component.  Every pin sits on the 16-unit
schematic grid, carries the PCB silkscreen name (B12, C6, A2, ...) and has a
short function annotation inside the body.  PCB-only items (camera, TF, LCD,
board outline) are left to PCB_HEADER_MAP.asy.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2026F" / "sim" / "ltspice" / "req2_dds"

LEFT = [
    ("A2", "TIM2_CH3 (ZC_IN)", -224),
    ("A3", "TIM2_CH4 (ZC_DDS)", -192),
    ("C0", "ADC12_IN10", -128),
    ("C1", "ADC12_IN11", -96),
    ("C2", "ADC12_IN12", -64),
    ("C3", "ADC12_IN13", -32),
    ("C4", "ADC12_IN14", 0),
    ("C5", "ADC12_IN15", 32),
    ("KEY1", "BUTTON", 96),
    ("KEY2", "BUTTON", 128),
    ("LED", "LED", 160),
    ("BEEP", "BEEPER", 192),
    ("TX", "USART1_TX", 256),
    ("RX", "USART1_RX", 288),
]

RIGHT = [
    ("B12", "CS", -224),
    ("B13", "SCLK", -192),
    ("B15", "SDIO", -160),
    ("C6", "IO_UPDATE", -128),
    ("C7", "RESET", -96),
    ("B8", "PWR_DWN", -64),
    ("5V", "5V (IN)", -32),
    ("3V3", "3V3 (OUT)", 0),
    ("GND", "GND", 32),
]


def label(x, y, s, size=1.5, align="Left"):
    # symbol text is anchored at its top edge
    return f"TEXT {x} {y - 3} {align} {size} {s}"


def build_symbol() -> str:
    L = [
        "Version 4",
        "SymbolType CELL",
        "RECTANGLE Normal -320 -320 320 320",
        label(0, -300, "WILDFIRE GUIDE STM32F103VET6", 2.5, "Center"),
        label(0, -278, "CUSTOM LTspice SYMBOL - PCB SILKSCREEN PIN NAMES", 1.5, "Center"),
        label(-316, -250, "CAPTURE INPUTS", 2, "Left"),
        label(-316, -166, "ADC6 HEADER", 2, "Left"),
        label(-316, 58, "ONBOARD UI", 2, "Left"),
        label(-316, 218, "USB-UART", 2, "Left"),
        label(316, -250, "I2S/SPI2 HEADER", 2, "Right"),
    ]

    order = 1
    for name, func, y in LEFT:
        L += [
            f"LINE Normal -352 {y} -320 {y}",
            f"PIN -352 {y} NONE 0",
            f"PINATTR PinName {name}",
            f"PINATTR SpiceOrder {order}",
            label(-308, y, name, 2, "Left"),
            label(-190, y, func, 1.5, "Left"),
        ]
        order += 1
    for name, func, y in RIGHT:
        L += [
            f"LINE Normal 320 {y} 352 {y}",
            f"PIN 352 {y} NONE 0",
            f"PINATTR PinName {name}",
            f"PINATTR SpiceOrder {order}",
            label(308, y, name, 2, "Right"),
            label(190, y, func, 1.5, "Right"),
        ]
        order += 1

    for y, s in [
        (72, "NOTES"),
        (96, "B14 / B9 / B1 = NC"),
        (128, "PIN NAMES = PCB SILKSCREEN"),
        (160, "PHYSICAL MAP: PCB_HEADER_MAP.asy"),
    ]:
        L.append(label(200, y, s, 1.5, "Right"))

    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description Functional board symbol: physical header names, grid pins, 3V3 source",
    ]
    return "\n".join(L) + "\n"


def build_ad9910_if() -> str:
    L = [
        "Version 4",
        "SymbolType CELL",
        "RECTANGLE Normal 0 -200 304 160",
        label(152, -185, "AD9910 DDS MODULE", 2, "Center"),
        label(152, -165, "SPI = BOARD HEADER NETS", 1.5, "Center"),
        
    ]
    pins = [
        ("CS", -128, 5),
        ("SCLK", -96, 3),
        ("SDIO", -64, 4),
        ("IO_UPDATE", -32, 6),
        ("RESET", 0, 7),
        ("PWR_DWN", 32, 8),
        ("VCC3V3", 96, 1),
        ("GND", 128, 2),
    ]
    for name, y, order in pins:
        L += [f"PIN 0 {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              label(12, y, name, 2, "Left")]
    for name, y, order in [("OUT", -96, 9), ("GND2", 96, 10)]:
        L += [f"PIN 304 {y} NONE 0", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {order}",
              label(292, y, name, 2, "Right")]
    L += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel AD9910_MOD",
        "SYMATTR Description AD9910 module: SPI pins aligned to board rows, supplies separated",
    ]
    return "\n".join(L) + "\n"


def build_test_asc() -> str:
    bx, by = 608, 400
    mx, my = 1312, 304
    L = [
        "Version 4",
        "SHEET 1 2000 1000",
        f"SYMBOL STM32F103VET6_BOARD {bx} {by} R0",
        "SYMATTR InstName U1",
        f"SYMBOL AD9910_IF {mx} {my} R0",
        "SYMATTR InstName J2",
        "TEXT 100 40 Left 2 ;FUNCTIONAL BOARD SYMBOL TEST - DDS ON I2S/SPI2",
        "TEXT 100 70 Left 1.5 ;Pins are on the 16-unit grid; all signal wires are horizontal.",
    ]
    for name, func, y in LEFT:
        L.append(f"WIRE {bx - 352} {by + y} {bx - 416} {by + y}")
        L.append(f"FLAG {bx - 416} {by + y} {name}")
    for y in (-224, -192, -160, -128, -96, -64, 0, 32):
        L.append(f"WIRE {bx + 352} {by + y} {mx} {my + 96 + y}")
    L += [
        f"WIRE {bx + 352} {by - 32} {bx + 448} {by - 32}",
        f"FLAG {bx + 448} {by - 32} 5V",
        f"WIRE {bx + 352} {by + 32} {bx + 448} {by + 32}",
        f"FLAG {bx + 448} {by + 32} 0",
        f"WIRE {mx + 304} {my - 96} {mx + 384} {my - 96}",
        f"FLAG {mx + 384} {my - 96} Y",
        f"WIRE {mx + 304} {my + 96} {mx + 384} {my + 96}",
        f"FLAG {mx + 384} {my + 96} 0",
        "TEXT 100 900 Left 2 !.lib req2_dds.lib",
        "TEXT 100 930 Left 2 !.param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
        "TEXT 100 960 Left 2 !.tran 0 0.2m 0 100n",
        "TEXT 100 990 Left 2 !.options plotwinsize=0",
        "TEXT 100 1020 Left 2 !.save V(Y)",
    ]
    return "\n".join(L) + "\n"


SUBCKT = """* 2026F functional Wildfire Guide board: physical header names, 3V3 source
.subckt STM32F103VET6_BOARD a2 a3 c0 c1 c2 c3 c4 c5 key1 key2 led beep tx rx b12 b13 b15 c6 c7 b8 5v 3v3 gnd
V33 3v3 gnd 3.3
R5 5v gnd 1G
Ra2 a2 gnd 1G
Ra3 a3 gnd 1G
Rc0 c0 gnd 1G
Rc1 c1 gnd 1G
Rc2 c2 gnd 1G
Rc3 c3 gnd 1G
Rc4 c4 gnd 1G
Rc5 c5 gnd 1G
Rk1 key1 gnd 1G
Rk2 key2 gnd 1G
Rled led gnd 1G
Rbeep beep gnd 1G
Rtx tx gnd 1G
Rrx rx gnd 1G
Rb12 b12 gnd 1G
Rb13 b13 gnd 1G
Rb15 b15 gnd 1G
Rc6 c6 gnd 1G
Rc7 c7 gnd 1G
Rb8 b8 gnd 1G
.ends
"""


def update_lib() -> None:
    p = OUT / "req2_dds.lib"
    s = p.read_text(encoding="utf-8")
    start = s.find("* 2026F")
    end = s.find(".ends", start)
    if start < 0 or end < 0:
        raise RuntimeError("STM32F103VET6_BOARD block not found")
    end += len(".ends")
    s = s[:start] + SUBCKT.rstrip() + s[end:]
    p.write_text(s, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STM32F103VET6_BOARD.asy").write_text(build_symbol(), encoding="utf-8")
    (OUT / "AD9910_IF.asy").write_text(build_ad9910_if(), encoding="utf-8")
    (OUT / "stm32_board_v2_test.asc").write_text(build_test_asc(), encoding="utf-8")
    update_lib()
    print("wrote STM32F103VET6_BOARD.asy AD9910_IF.asy stm32_board_v2_test.asc; updated req2_dds.lib")


if __name__ == "__main__":
    main()
