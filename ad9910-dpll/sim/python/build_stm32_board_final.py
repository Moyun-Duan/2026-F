"""Large, readable PCB-silkscreen board symbol.

Footprint names are used directly as pin names: B12, B13, B15, C6, C7, B8,
A2, A3, 3V3, 5V, GND.  No JP3_/PA2/PB12 aliases appear on the symbol.

Right edge vertical 2-column headers (top -> bottom):
  VREF, SDIO, I2S/SPI2, SPI1, I2C1/2-USART2/3
Top-left: 6路ADC (VR/3V3/C0-C5).  Top: CAMERA.  Bottom: JP8.
Right-bottom: LCD.  Left: JTAG/USB.  Top-right: TF.  Bottom-left: POWER/KEYS.

Space: headers on a 1800x3800 board, 80-100 unit pin pitch, so LTspice text
does not overlap.  The same layout is used for the full silkscreen PNG.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ltspice" / "req2_dds"
RESULTS = ROOT / "results"
PHYS = OUT / "phys_jp78"

JP8_TOP = ["GND", "PD10", "PD8", "PB14", "PB12", "PB10", "PB8", "PD1",
           "PD15", "PD4", "PD11", "PE0", "PE2", "PE4", "5V", "3V3"]
JP8_BOT = ["PE1", "PD9", "PB15", "PB13", "PB11", "PE9", "PE7", "PD0",
           "PD14", "PD5", "PD7", "PD13", "PE3", "BK", "GND", "GND"]
CAM_TOP = ["PC7", "PC6", "PB15", "PB14", "PB13", "PB12", "PB11", "PB10", "PB9", "PB8"]
CAM_BOT = ["GND", "PC5", "PD3", "PC4", "PC3", "PA8", "PC2", "PA2", "PA3", "3V3"]

# key, title, x0, y0, cols, rows, step, orient, first, second, block
HEADERS = [
    ("adc", "6路ADC", -820, -1800, 4, 2, 100, "h",
     ["VR", "3V3", "C0", "C5"], ["C1", "C3", "C4", "C2"],
     (-880, -1880, -500, -1420)),
    ("cam", "CAMERA", -400, -1800, 10, 2, 100, "h",
     CAM_TOP, CAM_BOT, (-480, -1880, 520, -1420)),
    ("vref", "VREF", 620, -1800, 2, 4, 100, "v",
     ["GND", "C5", "A5", "A6"], ["3V3", "C6", "A7", "C4"],
     (560, -1880, 820, -1420)),
    ("sdio", "SDIO", 620, -1350, 2, 6, 100, "v",
     ["C8", "C9", "C10", "C11", "B8", "B9"],
     ["D2", "C12", "C6", "C7", "GND", "3V3"],
     (560, -1430, 820, -770)),
    ("spi2", "I2S/SPI2", 620, -700, 2, 6, 100, "v",
     ["B12", "B14", "C6", "B8", "B1", "5V"],
     ["B13", "B15", "C7", "B9", "GND", "3V3"],
     (560, -780, 820, -120)),
    ("spi1", "SPI1", 620, -50, 2, 6, 100, "v",
     ["A4", "A6", "E5", "C13", "B0", "5V"],
     ["A5", "A7", "E6", "C4", "GND", "3V3"],
     (560, -130, 820, 530)),
    ("i2c", "I2C1/2-USART2/3", 620, 600, 2, 6, 100, "v",
     ["B6", "B5", "A2", "A3", "B10", "B11"],
     ["B7", "A8", "A11", "A12", "URX", "UTX"],
     (560, 520, 820, 1180)),
    ("exp", "JP8", -640, 1700, 16, 2, 80, "h",
     JP8_TOP, JP8_BOT, (-700, 1620, 700, 1780)),
]

# Footprint-name electrical pins only.
USED = [
    ("B12", "B12", "spi2", "left", 0),
    ("B13", "B13", "spi2", "right", 0),
    ("B15", "B15", "spi2", "right", 1),
    ("C6", "C6", "spi2", "left", 2),
    ("C7", "C7", "spi2", "right", 2),
    ("B8", "B8", "spi2", "left", 3),
    ("GND", "GND", "spi2", "right", 4),
    ("5V", "5V", "spi2", "left", 5),
    ("3V3", "3V3", "spi2", "right", 5),
    ("A2", "A2", "i2c", "left", 2),
    ("A3", "A3", "i2c", "left", 3),
    ("KEY1", "KEY1", "on", "left", 600),
    ("KEY2", "KEY2", "on", "left", 700),
    ("TPAD", "TPAD", "on", "left", 800),
    ("LED", "LED", "on", "right", 600),
    ("BEEP", "BEEP", "on", "right", 700),
    ("TX", "TX", "on", "right", 800),
    ("RX", "RX", "on", "right", 900),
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
    _name, _label, key, side, idx = pin
    if key == "on":
        return (-650 if side == "left" else -150), idx
    _k, _t, x0, y0, _cols, _rows, step, orient, _a, _b, _block = hdr(key)
    if orient == "v":
        return x0 + (step if side == "right" else 0), y0 + idx * step
    return x0 + idx * step, y0 if side == "top" else y0 + step


def write_headers(lines, full=True):
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        x1, y1, x2, y2 = block
        lines.append(f"RECTANGLE Normal {x1} {y1} {x2} {y2}")
        lines.append(f"TEXT {(x1+x2)//2} {y1+25} Center 2 {title}")
        if orient == "v":
            for r in range(rows):
                y = y0 + r * step
                for side, x, lab in (("left", x0, first[r]), ("right", x0+step, second[r])):
                    lines.append(f"CIRCLE Normal {x-7} {y-7} {x+7} {y+7}")
                    used = (side, r) in USED_HEADER.get(key, set())
                    if full or used:
                        lab2 = ("*" if used else "") + lab
                        if side == "left":
                            lines.append(f"TEXT {x-20} {y+5} Right 2 {lab2}")
                        else:
                            lines.append(f"TEXT {x+20} {y+5} Left 2 {lab2}")
        else:
            for c in range(cols):
                x = x0 + c*step
                for side, y, lab in (("top", y0, first[c]), ("bot", y0+step, second[c])):
                    lines.append(f"CIRCLE Normal {x-7} {y-7} {x+7} {y+7}")
                    if full:
                        lines.append(f"TEXT {x} {y-18} Center 2 {lab}")


def write_asy():
    p = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -900 -1900 900 1900",
        "RECTANGLE Normal -250 -200 250 200",
        "TEXT 0 -70 Center 2 STM32F103VET6",
        "TEXT 0 0 Center 2 WILDFIRE GUIDE",
        # support blocks / interfaces
        "RECTANGLE Normal -880 -1200 -720 -700", "TEXT -800 -950 Center 2 J4",
        "TEXT -800 -920 Center 2 JTAG",
        "RECTANGLE Normal -880 -500 -720 -100", "TEXT -800 -300 Center 2 USB",
        "TEXT -800 -270 Center 2 CH340",
        "RECTANGLE Normal 850 -1880 900 -1830", "TEXT 875 -1855 Center 2 TF",
        "RECTANGLE Normal -880 1100 -600 1500", "TEXT -740 1250 Center 2 POWER",
        "TEXT -740 1290 Center 2 KEYS/LED/BEEP",
        "RECTANGLE Normal 450 1300 850 1550", "TEXT 650 1425 Center 2 LCD",
        "RECTANGLE Normal -600 500 -100 950", "TEXT -350 530 Center 2 ONBOARD",
        "TEXT 0 -1980 Center 2 WILDFIRE GUIDE (STM32F103VET6) - PCB SILKSCREEN",
        "TEXT 0 1980 Center 2 footprint names on pins; full map: stm32_board_pinmap.png",
    ]
    write_headers(lines, full=True)
    # electrical pins; names are exactly the footprint labels
    for order, pin in enumerate(USED, start=1):
        name, _label, key, side, _idx = pin
        x, y = pin_xy(pin)
        if key == "on":
            lines.append(f"LINE Normal {(-600 if side == 'left' else -100)} {y} {x} {y}")
        lines += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}",
                  f"PINATTR SpiceOrder {order}"]
    for _name, label, key, side, y in [p for p in USED if p[2] == "on"]:
        if side == "left":
            lines.append(f"TEXT -620 {y+14} Left 2 {label}")
        else:
            lines.append(f"TEXT -130 {y+14} Right 2 {label}")
    lines += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32F103VET6_BOARD",
              "SYMATTR Description PCB footprint names B12/C6/A2..., 1800x3800 layout"]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_lib():
    p = OUT / "req2_dds.lib"
    old = (PHYS / "req2_dds.lib").read_text(encoding="ascii")
    tail = old[old.index("* AD9910 module, 2x5 header."):]
    pins = " ".join(name.lower() for name, *_ in USED)
    lines = [
        "* 2026F AD9910 PLL: footprint-name pins (B12, C6, A2...)",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 3v3 gnd 3.3",
        "R5 5v gnd 1G",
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


def wire(lines, *c):
    lines.append("WIRE " + " ".join(str(v) for v in c))


def text(lines, x, y, body, directive=False):
    lines.append(f"TEXT {x} {y} Left 2 {'!' if directive else ';'}{body}")


def write_asc():
    lines = ["Version 4", "SHEET 1 6400 5600"]
    bx, by = 1500, 2000
    sym(lines, "STM32F103VET6_BOARD", bx, by, "R0", "U1", hide_value=True)
    for pin in USED:
        x, y = pin_xy(pin)
        flag(lines, bx + x, by + y, "0" if pin[0] == "GND" else pin[0])
    mx, my = 3800, 2000
    sym(lines, "AD9910_MOD", mx, my, "R0", "J2", hide_value=True)
    # module pins carry the footprint net names
    for x, y, net in {
        "VCC3V3": (mx-192, my+210, "3V3"), "GND": (mx-192, my+150, "0"),
        "SCLK": (mx-192, my+90, "B13"), "SDIO": (mx-192, my+30, "B15"),
        "CS": (mx-192, my-30, "B12"), "IO_UPDATE": (mx-192, my-90, "C6"),
        "RESET": (mx-192, my-150, "C7"), "PWR_DWN": (mx-192, my-210, "B8"),
        "OUT": (mx+192, my+60, "Y"), "GND2": (mx+192, my-60, "0"),
    }.values():
        flag(lines, x, y, net)
    # comparators: board A2/A3 directly
    sym(lines, "CMP6", 1200, 4400, "R0", "U5", hide_value=True)
    flag(lines, 1088, 4432, "SIG_IN"); flag(lines, 1088, 4368, "0")
    flag(lines, 1200, 4288, "5V"); flag(lines, 1200, 4512, "0"); flag(lines, 1248, 4512, "0")
    wire(lines, 1312, 4400, 1350, 4400)
    sym(lines, "res", 1446, 4384, "R90", "R14", "10k")
    wire(lines, 1430, 4400, 1500, 4400)
    sym(lines, "res", 1484, 4384, "R0", "R20", "20k")
    flag(lines, 1500, 4400, "A2"); flag(lines, 1500, 4480, "0")
    sym(lines, "CMP6", 2400, 4400, "R0", "U6", hide_value=True)
    flag(lines, 2288, 4432, "Y"); flag(lines, 2288, 4368, "0")
    flag(lines, 2400, 4288, "5V"); flag(lines, 2400, 4512, "0"); flag(lines, 2448, 4512, "0")
    wire(lines, 2512, 4400, 2550, 4400)
    sym(lines, "res", 2646, 4384, "R90", "R15", "10k")
    wire(lines, 2630, 4400, 2700, 4400)
    sym(lines, "res", 2684, 4384, "R0", "R21", "20k")
    flag(lines, 2700, 4400, "A3"); flag(lines, 2700, 4480, "0")
    # output buffer
    sym(lines, "OPA5", 4400, 2000, "R0", "U7", hide_value=True)
    flag(lines, 4288, 2032, "Y")
    wire(lines, 4512, 2000, 4512, 1940); wire(lines, 4512, 1940, 4288, 1940)
    wire(lines, 4288, 1940, 4288, 1968)
    flag(lines, 4400, 1888, "+12"); flag(lines, 4400, 2112, "-12")
    wire(lines, 4512, 2000, 4600, 2000)
    sym(lines, "res", 4696, 1984, "R90", "R_V2", "50")
    flag(lines, 4680, 2000, "Y_OUT")
    # sources
    sym(lines, "voltage", 950, 4384, "R0", "V1", "SINE(0 2 20.1k 0 0 0)")
    flag(lines, 950, 4400, "SIG_IN"); flag(lines, 950, 4480, "0")
    sym(lines, "voltage", 5000, 3884, "R0", "V5", "5")
    flag(lines, 5000, 3900, "5V"); flag(lines, 5000, 3980, "0")
    sym(lines, "voltage", 5000, 4084, "R0", "V12", "12")
    flag(lines, 5000, 4100, "+12"); flag(lines, 5000, 4180, "0")
    sym(lines, "voltage", 5000, 4284, "R0", "VEE", "-12")
    flag(lines, 5000, 4300, "-12"); flag(lines, 5000, 4380, "0")
    text(lines, 200, 160, "PCB SILKSCREEN - footprint names on pins (B12, C6, A2, 3V3, 5V, GND)")
    text(lines, 200, 190, "I2S/SPI2: B12=CS, B13=SCLK, B15=SDIO, C6=IO_UPDATE, C7=RESET, B8=PWR_DWN, 3V3/5V/GND.")
    text(lines, 200, 220, "I2C1/2-USART2/3: A2=ZC_IN, A3=ZC_DDS. VREF/SDIO/SPI1/6路ADC/CAMERA/JP8/LCD/JTAG/USB/TF unused.")
    text(lines, 200, 250, "No JP3_/PA2/PB12 aliases; board pins and module nets use the footprint names.")
    for i, d in enumerate([".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
                           ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
                           ".tran 0 0.2m 0 100n", ".options plotwinsize=0",
                           ".save V(SIG_IN) V(A2) V(Y) V(A3) V(Y_OUT)"]):
        text(lines, 200, 5200 + i*30, d, directive=True)
    p = OUT / "stm32_board_wiring.asc"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_png():
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(18, 34), dpi=160)
    ax.set_xlim(-1000, 1000); ax.set_ylim(2160, -2050); ax.axis("off")
    fig.patch.set_facecolor("#F7F8FA")
    ax.text(-950, -2015, "野火指南者 STM32F103VET6 — PCB 丝印逐孔对照图", fontsize=22,
            fontweight="bold", color="#16222A", ha="left")
    ax.text(-950, -1975, "脚名 = 板上丝印（B12/C6/A2/VR/…）；右侧 VREF / SDIO / I2S·SPI2 / SPI1 / I2C1·2-USART2·3；左上 6路ADC",
            fontsize=10, color="#4A5A66", ha="left")
    ax.add_patch(FancyBboxPatch((-900, -1900), 1800, 3800, boxstyle="round,pad=0.02,rounding_size=18",
                                linewidth=2, edgecolor="#16222A", facecolor="#FFFFFF"))
    ax.text(0, -70, "STM32F103VET6", fontsize=14, fontweight="bold", color="#16222A", ha="center")
    ax.text(0, 0, "WILDFIRE GUIDE", fontsize=8, color="#607D8B", ha="center")
    for x1, y1, x2, y2 in [(-880, -1200, -720, -700), (-880, -500, -720, -100),
                            (850, -1880, 900, -1830), (-880, 1100, -600, 1500),
                            (450, 1300, 850, 1550)]:
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1, fc="#ECEFF1", ec="#B0BEC5", lw=1))
    for x, y, t in [(-800, -950, "J4\nJTAG"), (-800, -300, "USB\nCH340"),
                    (875, -1855, "TF"), (-740, 1250, "POWER\nKEYS/LED/BEEP"),
                    (650, 1425, "LCD")]:
        ax.text(x, y, t, fontsize=8, color="#607D8B", ha="center", va="center")
    ax.add_patch(FancyBboxPatch((-600, 500), 500, 450, boxstyle="round,pad=0.02,rounding_size=14",
                                lw=1.2, ec="#6A1B9A", fc="#F8F2FB"))
    ax.text(-350, 530, "ONBOARD", fontsize=10, fontweight="bold", color="#6A1B9A", ha="center")
    for a, b, y, left in [("KEY1", "PA0", 620, True), ("KEY2", "PC13", 720, True),
                          ("T-PAD", "PA1", 820, True), ("LED", "PB5", 620, False),
                          ("BEEP", "PA8", 720, False), ("USART1", "PA9/PA10", 820, False)]:
        if left:
            ax.text(-570, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(-470, y, b, fontsize=8, color="#37474F", ha="left")
        else:
            ax.text(-340, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(-250, y, b, fontsize=8, color="#37474F", ha="left")
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        x1, y1, x2, y2 = block
        hot = key in ("spi2", "i2c")
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1,
                               fc="#F1F8F1" if hot else "#EEF3F6",
                               ec="#2E7D32" if hot else "#90A4AE", lw=1.4))
        ax.text((x1+x2)/2, y1+20, title, fontsize=8.4 if orient == "h" else 7.8,
                fontweight="bold", color="#1B5E20" if hot else "#37474F",
                ha="center", va="bottom", rotation=90 if orient == "v" else 0,
                rotation_mode="anchor" if orient == "v" else None)
        if orient == "v":
            for r in range(rows):
                y = y0 + r*step
                for side, x, lab in (("left", x0, first[r]), ("right", x0+step, second[r])):
                    used = (side, r) in USED_HEADER.get(key, set())
                    c = "#2E7D32" if key == "spi2" else ("#1565C0" if key == "i2c" else "#546E7A")
                    ax.add_patch(Circle((x, y), 6, fc=c if used else "#FFF",
                                        ec=c if used else "#78909C", lw=0.9, zorder=4))
                    if side == "left":
                        ax.text(x-10, y, ("*" if used else "")+lab, fontsize=7.2,
                                color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#607D8B"),
                                ha="right", va="center", fontweight="bold" if used else "normal", zorder=5)
                    else:
                        ax.text(x+10, y, ("*" if used else "")+lab, fontsize=7.2,
                                color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#607D8B"),
                                ha="left", va="center", fontweight="bold" if used else "normal", zorder=5)
        else:
            for c in range(cols):
                x = x0 + c*step
                for side, y, lab in (("top", y0, first[c]), ("bot", y0+step, second[c])):
                    ax.add_patch(Circle((x, y), 6, fc="#FFF", ec="#78909C", lw=0.9, zorder=4))
                    ax.text(x, y-10, lab, fontsize=7.2, color="#607D8B", ha="center", va="bottom", zorder=5)
    notes = [
        "右侧 5 个 JP 竖排，和 PCB 一致：VREF / SDIO / I2S·SPI2 / SPI1 / I2C1·2-USART2·3。",
        "脚名是 PCB 孔旁丝印网络名：B12/B13/B15/C6/C7/B8/A2/A3/3V3/5V/GND；不是原理图 IO1/CS/CE。",
        "AD9910：I2S·SPI2 的 B12=CS、B13=SCLK、B15=SDIO、C6=IO_UPDATE、C7=RESET、B8=PWR_DWN，3V3/5V/GND 同排针。",
        "输入捕获：I2C1·2-USART2·3 的 A2=ZC_IN、A3=ZC_DDS。6路ADC 的 VR/3V3/C0–C5 只保留位置。",
        "摄像头/WiFi/SD/LCD/JP8 不用；3V3 来自板载 1117，模块电流实测，>300 mA 单独 3.3 V LDO。",
    ]
    for i, n in enumerate(notes):
        ax.text(60, 1970 + i*26, n, fontsize=8.2, color="#37474F", ha="left")
    ax.text(60, 2110, "依据：野火_指南者原理图_2021-3-31-01.pdf 第5页 + 尺寸图/F103-指南者-尺寸图.jpg PCB 丝印",
            fontsize=7.8, color="#78909C", ha="left")
    p = RESULTS / "stm32_board_pinmap.png"
    fig.savefig(p, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main():
    print(write_asy()); print(write_lib()); print(write_asc()); print(write_png())


if __name__ == "__main__":
    main()
