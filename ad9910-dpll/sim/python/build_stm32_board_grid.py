"""Compact header grid: no board outline, no empty support blocks.

Panel 1000x700.  Top: 6路ADC + CAMERA.  Middle: VREF/SDIO/I2S on one row,
SPI1/I2C on the next, ONBOARD at the right.  Bottom: JP8.  Pin names are
footprint names (B12/C6/A2/3V3/5V/GND).  Full physical map stays in PNG.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ltspice" / "req2_dds"
PHYS = OUT / "phys_jp78"

JP8_TOP = ["GND", "PD10", "PD8", "PB14", "PB12", "PB10", "PB8", "PD1",
           "PD15", "PD4", "PD11", "PE0", "PE2", "PE4", "5V", "3V3"]
JP8_BOT = ["PE1", "PD9", "PB15", "PB13", "PB11", "PE9", "PE7", "PD0",
           "PD14", "PD5", "PD7", "PD13", "PE3", "BK", "GND", "GND"]
CAM_TOP = ["PC7", "PC6", "PB15", "PB14", "PB13", "PB12", "PB11", "PB10", "PB9", "PB8"]
CAM_BOT = ["GND", "PC5", "PD3", "PC4", "PC3", "PA8", "PC2", "PA2", "PA3", "3V3"]

# key, title, x0, y0, cols, rows, step, orient, first, second, block
HEADERS = [
    ("adc", "6路ADC", -460, -330, 4, 2, 50, "h",
     ["VR", "3V3", "C0", "C5"], ["C1", "C3", "C4", "C2"],
     (-500, -350, -280, -270)),
    ("cam", "CAMERA", -240, -330, 10, 2, 60, "h",
     CAM_TOP, CAM_BOT, (-260, -350, 480, -270)),
    ("vref", "VREF", -460, -220, 2, 4, 40, "v",
     ["GND", "C5", "A5", "A6"], ["3V3", "C6", "A7", "C4"],
     (-480, -240, -320, -80)),
    ("sdio", "SDIO", -280, -220, 2, 6, 40, "v",
     ["C8", "C9", "C10", "C11", "B8", "B9"],
     ["D2", "C12", "C6", "C7", "GND", "3V3"],
     (-300, -240, -140, 20)),
    ("spi2", "I2S/SPI2", -100, -220, 2, 6, 40, "v",
     ["B12", "B14", "C6", "B8", "B1", "5V"],
     ["B13", "B15", "C7", "B9", "GND", "3V3"],
     (-120, -240, 40, 20)),
    ("spi1", "SPI1", -460, 40, 2, 6, 40, "v",
     ["A4", "A6", "E5", "C13", "B0", "5V"],
     ["A5", "A7", "E6", "C4", "GND", "3V3"],
     (-480, 20, -320, 280)),
    ("i2c", "I2C1/2-USART2/3", -280, 40, 2, 6, 40, "v",
     ["B6", "B5", "A2", "A3", "B10", "B11"],
     ["B7", "A8", "A11", "A12", "URX", "UTX"],
     (-300, 20, -140, 280)),
    ("exp", "JP8", -420, 300, 16, 2, 45, "h",
     JP8_TOP, JP8_BOT, (-470, 280, 470, 350)),
]

USED = [
    ("B12", "spi2", "left", 0), ("B13", "spi2", "right", 0),
    ("B15", "spi2", "right", 1), ("C6", "spi2", "left", 2),
    ("C7", "spi2", "right", 2), ("B8", "spi2", "left", 3),
    ("GND", "spi2", "right", 4), ("5V", "spi2", "left", 5),
    ("3V3", "spi2", "right", 5),
    ("A2", "i2c", "left", 2), ("A3", "i2c", "left", 3),
    ("KEY1", "on", "left", 100), ("KEY2", "on", "left", 140),
    ("TPAD", "on", "left", 180), ("LED", "on", "right", 100),
    ("BEEP", "on", "right", 140), ("TX", "on", "right", 180),
    ("RX", "on", "right", 220),
]
USED_HEADER = {
    "spi2": {("left", 0), ("right", 0), ("right", 1), ("left", 2),
             ("right", 2), ("left", 3), ("right", 4), ("left", 5), ("right", 5)},
    "i2c": {("left", 2), ("left", 3)},
}


def hdr(key):
    for h in HEADERS:
        if h[0] == key:
            return h
    raise KeyError(key)


def pin_xy(pin):
    name, key, side, idx = pin
    if key == "on":
        return (120 if side == "left" else 480), idx
    _k, _t, x0, y0, _cols, _rows, step, orient, _a, _b, _block = hdr(key)
    if orient == "v":
        return x0 + (step if side == "right" else 0), y0 + idx * step
    return x0 + idx * step, y0 if side == "top" else y0 + step


def write_asy():
    p = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -500 -350 500 350",
        "TEXT 0 -365 Center 2 WILDFIRE GUIDE HEADER PANEL",
        "TEXT 0 365 Center 2 JTAG/USB/POWER/LCD/TF not shown; full per-hole map: stm32_board_pinmap.png",
        "RECTANGLE Normal 120 20 480 280", "TEXT 300 40 Center 2 ONBOARD",
    ]
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        x1, y1, x2, y2 = block
        lines.append(f"RECTANGLE Normal {x1} {y1} {x2} {y2}")
        lines.append(f"TEXT {(x1+x2)//2} {y1+18} Center 2 {title}")
        if orient == "v":
            for r in range(rows):
                y = y0 + r * step
                for side, x, lab in (("left", x0, first[r]), ("right", x0 + step, second[r])):
                    lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
                    used = (side, r) in USED_HEADER.get(key, set())
                    lab2 = ("*" if used else "") + lab
                    if side == "left":
                        lines.append(f"TEXT {x-10} {y+4} Right 2 {lab2}")
                    else:
                        lines.append(f"TEXT {x+10} {y+4} Left 2 {lab2}")
        else:
            for c in range(cols):
                x = x0 + c * step
                for side, y, lab in (("top", y0, first[c]), ("bot", y0 + step, second[c])):
                    lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
                    lines.append(f"TEXT {x} {y-10} Center 2 {lab}")
    for order, pin in enumerate(USED, start=1):
        x, y = pin_xy(pin)
        if pin[1] == "on":
            lines.append(f"LINE Normal {(120 if pin[2] == 'left' else 480)} {y} {x} {y}")
        lines += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {pin[0]}",
                  f"PINATTR SpiceOrder {order}"]
    for name, key, side, y in [p for p in USED if p[1] == "on"]:
        if side == "left":
            lines.append(f"TEXT 140 {y+12} Left 2 {name}")
        else:
            lines.append(f"TEXT 460 {y+12} Right 2 {name}")
    lines += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32F103VET6_BOARD",
              "SYMATTR Description compact header grid; footprint names on pins"]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_lib():
    p = OUT / "req2_dds.lib"
    old = (PHYS / "req2_dds.lib").read_text(encoding="ascii")
    tail = old[old.index("* AD9910 module, 2x5 header."):]
    pins = " ".join(name.lower() for name, *_ in USED)
    lines = [
        "* 2026F AD9910 PLL: compact header grid, footprint-name pins",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 3v3 gnd 3.3", "R5 5v gnd 1G",
        "Rb12 b12 gnd 1G", "Rb13 b13 gnd 1G", "Rb15 b15 gnd 1G",
        "Rc6 c6 gnd 1G", "Rc7 c7 gnd 1G", "Rb8 b8 gnd 1G",
        "Ra2 a2 gnd 1G", "Ra3 a3 gnd 1G",
        "Rk1 key1 gnd 1G", "Rk2 key2 gnd 1G", "Rtp tpad gnd 1G",
        "Rled led gnd 1G", "Rbeep beep gnd 1G", "Rtx tx gnd 1G", "Rrx rx gnd 1G",
        ".ends", "", tail,
    ]
    p.write_text("\n".join(lines), encoding="ascii")
    return p


def sym(lines, kind, x, y, orient, inst, value=None, hide_value=False):
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")


def flag(lines, x, y, net):
    lines.append(f"FLAG {x} {y} {net}")


def text(lines, x, y, body, directive=False):
    lines.append(f"TEXT {x} {y} Left 2 {'!' if directive else ';'}{body}")


def write_asc():
    lines = ["Version 4", "SHEET 1 3000 2200"]
    bx, by = 1000, 600
    sym(lines, "STM32F103VET6_BOARD", bx, by, "R0", "U1", hide_value=True)
    for pin in USED:
        x, y = pin_xy(pin)
        flag(lines, bx + x, by + y, "0" if pin[0] == "GND" else pin[0])
    mx, my = 2200, 600
    sym(lines, "AD9910_MOD", mx, my, "R0", "J2", hide_value=True)
    for x, y, net in {
        "VCC3V3": (mx-192, my+210, "3V3"), "GND": (mx-192, my+150, "0"),
        "SCLK": (mx-192, my+90, "B13"), "SDIO": (mx-192, my+30, "B15"),
        "CS": (mx-192, my-30, "B12"), "IO_UPDATE": (mx-192, my-90, "C6"),
        "RESET": (mx-192, my-150, "C7"), "PWR_DWN": (mx-192, my-210, "B8"),
        "OUT": (mx+192, my+60, "Y"), "GND2": (mx+192, my-60, "0"),
    }.values():
        flag(lines, x, y, net)
    text(lines, 120, 120, "HEADER GRID WIRING CHECK - footprint names B12/B13/B15/C6/C7/B8/A2/A3/3V3/5V/GND")
    text(lines, 120, 150, "I2S/SPI2: B12=CS, B13=SCLK, B15=SDIO, C6=IO_UPDATE, C7=RESET, B8=PWR_DWN, 3V3/5V/GND.")
    text(lines, 120, 180, "I2C1/2-USART2/3: A2=ZC_IN, A3=ZC_DDS. Other headers shown by footprint name only.")
    for i, d in enumerate([".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
                           ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
                           ".tran 0 0.2m 0 100n", ".options plotwinsize=0",
                           ".save V(B12) V(B13) V(B15) V(C6) V(C7) V(B8) V(3V3) V(Y)"]):
        text(lines, 120, 1900 + i*30, d, directive=True)
    p = OUT / "stm32_board_wiring.asc"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def main():
    print(write_asy()); print(write_lib()); print(write_asc())


if __name__ == "__main__":
    main()
