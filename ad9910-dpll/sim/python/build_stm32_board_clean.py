"""Readable LTspice symbol + full silkscreen reference PNG.

Symbol: only the used pins get labels.  Unused headers are boxes with their
PCB silkscreen titles; their holes are dots without text.  This prevents the
text pile-up seen when every silkscreen label is drawn in LTspice.

PNG: the full per-hole silkscreen map, for looking at the real board.

Right edge, top->bottom (vertical 2-column): VREF, SDIO, I2S/SPI2, SPI1,
I2C1/2-USART2/3.  Top-left: 6路ADC.  Top: CAMERA.  Bottom: JP8.
Right-bottom: LCD.  Left: JTAG/USB.  Top-right: TF.  Bottom-left: POWER/KEYS.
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
    ("adc", "6路ADC", -420, -900, 4, 2, 60, "h",
     ["VR", "3V3", "C0", "C5"], ["C1", "C3", "C4", "C2"],
     (-440, -930, -180, -830)),
    ("cam", "CAMERA", -300, -900, 10, 2, 60, "h",
     CAM_TOP, CAM_BOT, (-320, -930, 320, -830)),
    ("vref", "VREF", 270, -750, 2, 4, 40, "v",
     ["GND", "C5", "A5", "A6"], ["3V3", "C6", "A7", "C4"],
     (250, -790, 430, -650)),
    ("sdio", "SDIO", 270, -550, 2, 6, 40, "v",
     ["C8", "C9", "C10", "C11", "B8", "B9"],
     ["D2", "C12", "C6", "C7", "GND", "3V3"],
     (250, -590, 430, -330)),
    ("spi2", "I2S/SPI2", 270, -250, 2, 6, 40, "v",
     ["B12", "B14", "C6", "B8", "B1", "5V"],
     ["B13", "B15", "C7", "B9", "GND", "3V3"],
     (250, -290, 430, -30)),
    ("spi1", "SPI1", 270, 50, 2, 6, 40, "v",
     ["A4", "A6", "E5", "C13", "B0", "5V"],
     ["A5", "A7", "E6", "C4", "GND", "3V3"],
     (250, 10, 430, 270)),
    ("i2c", "I2C1/2-USART2/3", 270, 350, 2, 6, 40, "v",
     ["B6", "B5", "A2", "A3", "B10", "B11"],
     ["B7", "A8", "A11", "A12", "URX", "UTX"],
     (250, 310, 430, 570)),
    ("exp", "JP8", -420, 850, 16, 2, 50, "h",
     JP8_TOP, JP8_BOT, (-440, 830, 440, 930)),
]

USED = [
    ("JP3_B12", "*B12", "spi2", "left", 0),
    ("JP3_B13", "*B13", "spi2", "right", 0),
    ("JP3_B15", "*B15", "spi2", "right", 1),
    ("JP3_C6", "*C6", "spi2", "left", 2),
    ("JP3_C7", "*C7", "spi2", "right", 2),
    ("JP3_B8", "*B8", "spi2", "left", 3),
    ("JP3_GND", "*GND", "spi2", "right", 4),
    ("JP3_5V", "*5V", "spi2", "left", 5),
    ("JP3_3V3", "*3V3", "spi2", "right", 5),
    ("JP5_A2", "*A2", "i2c", "left", 2),
    ("JP5_A3", "*A3", "i2c", "left", 3),
    ("ON_KEY1", "KEY1", "on", "left", 250),
    ("ON_KEY2", "KEY2", "on", "left", 290),
    ("ON_TPAD", "TPAD", "on", "left", 330),
    ("ON_LED", "LED", "on", "right", 250),
    ("ON_BEEP", "BEEP", "on", "right", 290),
    ("ON_TX", "TX", "on", "right", 330),
    ("ON_RX", "RX", "on", "right", 370),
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
        return (-430 if side == "left" else -20), idx
    _k, _t, x0, y0, _cols, _rows, step, orient, _a, _b, _block = hdr(key)
    if orient == "v":
        return x0 + (step if side == "right" else 0), y0 + idx * step
    return x0 + idx * step, y0 if side == "top" else y0 + step


def write_asy():
    p = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -440 -950 440 950",
        "RECTANGLE Normal -150 -150 150 150",
        "TEXT 0 -40 Center 2 STM32F103VET6",
        "TEXT 0 0 Center 2 WILDFIRE GUIDE",
        # boxes with silk titles, no pin labels (full map is the PNG)
        "RECTANGLE Normal -430 -800 -330 -500", "TEXT -380 -650 Center 2 J4",
        "TEXT -380 -630 Center 2 JTAG",
        "RECTANGLE Normal -430 -300 -330 -100", "TEXT -380 -200 Center 2 USB",
        "TEXT -380 -180 Center 2 CH340",
        "RECTANGLE Normal 350 -940 430 -900", "TEXT 390 -920 Center 2 TF",
        "RECTANGLE Normal -430 450 -250 650", "TEXT -340 530 Center 2 POWER",
        "TEXT -340 555 Center 2 KEYS/LED/BEEP",
        "RECTANGLE Normal 250 620 430 820", "TEXT 340 720 Center 2 LCD",
        # onboard block
        "RECTANGLE Normal -400 200 -50 400", "TEXT -225 225 Center 2 ONBOARD",
        # right header boxes/titles; only used labels are drawn below
        "RECTANGLE Normal 250 -790 430 -650", "TEXT 340 -800 Center 2 VREF",
        "RECTANGLE Normal 250 -590 430 -330", "TEXT 340 -600 Center 2 SDIO",
        "RECTANGLE Normal 250 -290 430 -30", "TEXT 340 -300 Center 2 I2S/SPI2",
        "RECTANGLE Normal 250 10 430 270", "TEXT 340 0 Center 2 SPI1",
        "RECTANGLE Normal 250 310 430 570", "TEXT 340 300 Center 2 I2C1/2-USART2/3",
        "RECTANGLE Normal -440 -930 -180 -830", "TEXT -310 -940 Center 2 6路ADC",
        "RECTANGLE Normal -320 -930 320 -830", "TEXT 0 -940 Center 2 CAMERA",
        "RECTANGLE Normal -440 830 440 930", "TEXT 0 820 Center 2 JP8",
        "TEXT 0 -980 Center 2 WILDFIRE GUIDE (STM32F103VET6) - USED PINS ONLY",
        "TEXT 0 980 Center 2 full silkscreen per hole: stm32_board_pinmap.png",
    ]
    # header holes; only used labels
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        if orient == "v":
            for r in range(rows):
                y = y0 + r * step
                for side, x, lab in (("left", x0, first[r]), ("right", x0 + step, second[r])):
                    lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
                    if (side, r) in USED_HEADER.get(key, set()):
                        if side == "left":
                            lines.append(f"TEXT {x-12} {y+4} Right 2 *{lab}")
                        else:
                            lines.append(f"TEXT {x+12} {y+4} Left 2 *{lab}")
        else:
            for c in range(cols):
                x = x0 + c * step
                for side, y in (("top", y0), ("bot", y0 + step)):
                    lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
    # electrical pins + onboard labels
    for order, pin in enumerate(USED, start=1):
        name, _label, key, side, _idx = pin
        x, y = pin_xy(pin)
        if key == "on":
            lines.append(f"LINE Normal {(-400 if side == 'left' else -50)} {y} {x} {y}")
        lines += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}",
                  f"PINATTR SpiceOrder {order}"]
    for _name, label, key, side, y in [p for p in USED if p[2] == "on"]:
        if side == "left":
            lines.append(f"TEXT -420 {y+14} Left 2 {label}")
        else:
            lines.append(f"TEXT -40 {y+14} Right 2 {label}")
    lines += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32F103VET6_BOARD",
              "SYMATTR Description PCB silkscreen headers, used pins only"]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_lib():
    p = OUT / "req2_dds.lib"
    old = (PHYS / "req2_dds.lib").read_text(encoding="ascii")
    tail = old[old.index("* AD9910 module, 2x5 header."):]
    pins = " ".join(name.lower() for name, *_ in USED)
    lines = [
        "* 2026F AD9910 PLL: PCB silkscreen header map (used pins only)",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 jp3_3v3 jp3_gnd 3.3",
        "R5 jp3_5v jp3_gnd 1G",
        "Rb12 jp3_b12 jp3_gnd 1G", "Rb13 jp3_b13 jp3_gnd 1G",
        "Rb15 jp3_b15 jp3_gnd 1G", "Rc6 jp3_c6 jp3_gnd 1G",
        "Rc7 jp3_c7 jp3_gnd 1G", "Rb8 jp3_b8 jp3_gnd 1G",
        "Ra2 jp5_a2 jp3_gnd 1G", "Ra3 jp5_a3 jp3_gnd 1G",
        "Rk1 on_key1 jp3_gnd 1G", "Rk2 on_key2 jp3_gnd 1G",
        "Rtp on_tpad jp3_gnd 1G", "Rled on_led jp3_gnd 1G",
        "Rbeep on_beep jp3_gnd 1G", "Rtx on_tx jp3_gnd 1G",
        "Rrx on_rx jp3_gnd 1G", ".ends", "", tail,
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
    lines = ["Version 4", "SHEET 1 5200 4600"]
    bx, by = 1000, 1600
    sym(lines, "STM32F103VET6_BOARD", bx, by, "R0", "U1", hide_value=True)
    nets = {
        "JP3_B12": "CS", "JP3_B13": "SCK", "JP3_B15": "SDIO",
        "JP3_C6": "IO_UPD", "JP3_C7": "DDS_RST", "JP3_B8": "PWR_DWN",
        "JP3_GND": "0", "JP3_5V": "+5V", "JP3_3V3": "3V3",
        "JP5_A2": "ZC_IN", "JP5_A3": "ZC_DDS",
        "ON_KEY1": "KEY1", "ON_KEY2": "KEY2", "ON_TPAD": "TPAD",
        "ON_LED": "LED", "ON_BEEP": "BEEP", "ON_TX": "UART_TX", "ON_RX": "UART_RX",
    }
    for pin in USED:
        x, y = pin_xy(pin)
        flag(lines, bx + x, by + y, nets[pin[0]])
    mx, my = 3000, 1600
    sym(lines, "AD9910_MOD", mx, my, "R0", "J2", hide_value=True)
    for x, y, net in {
        "VCC3V3": (mx-192, my+210, "3V3"), "GND": (mx-192, my+150, "0"),
        "SCLK": (mx-192, my+90, "SCK"), "SDIO": (mx-192, my+30, "SDIO"),
        "CS": (mx-192, my-30, "CS"), "IO_UPDATE": (mx-192, my-90, "IO_UPD"),
        "RESET": (mx-192, my-150, "DDS_RST"), "PWR_DWN": (mx-192, my-210, "PWR_DWN"),
        "OUT": (mx+192, my+60, "DDS_OUT"), "GND2": (mx+192, my-60, "0"),
    }.values():
        flag(lines, x, y, net)
    # comparators
    sym(lines, "CMP6", 900, 3600, "R0", "U5", hide_value=True)
    flag(lines, 788, 3632, "SIG_IN"); flag(lines, 788, 3568, "0")
    flag(lines, 900, 3488, "+5V"); flag(lines, 900, 3712, "0"); flag(lines, 948, 3712, "0")
    wire(lines, 1012, 3600, 1050, 3600)
    sym(lines, "res", 1146, 3584, "R90", "R14", "10k")
    wire(lines, 1130, 3600, 1200, 3600)
    sym(lines, "res", 1184, 3584, "R0", "R20", "20k")
    flag(lines, 1200, 3600, "ZC_IN"); flag(lines, 1200, 3680, "0")
    sym(lines, "CMP6", 1900, 3600, "R0", "U6", hide_value=True)
    flag(lines, 1788, 3632, "DDS_OUT"); flag(lines, 1788, 3568, "0")
    flag(lines, 1900, 3488, "+5V"); flag(lines, 1900, 3712, "0"); flag(lines, 1948, 3712, "0")
    wire(lines, 2012, 3600, 2050, 3600)
    sym(lines, "res", 2146, 3584, "R90", "R15", "10k")
    wire(lines, 2130, 3600, 2200, 3600)
    sym(lines, "res", 2184, 3584, "R0", "R21", "20k")
    flag(lines, 2200, 3600, "ZC_DDS"); flag(lines, 2200, 3680, "0")
    # output buffer
    sym(lines, "OPA5", 3400, 1600, "R0", "U7", hide_value=True)
    flag(lines, 3288, 1632, "DDS_OUT")
    wire(lines, 3512, 1600, 3512, 1540); wire(lines, 3512, 1540, 3288, 1540)
    wire(lines, 3288, 1540, 3288, 1568)
    flag(lines, 3400, 1488, "+12"); flag(lines, 3400, 1712, "-12")
    wire(lines, 3512, 1600, 3600, 1600)
    sym(lines, "res", 3696, 1584, "R90", "R_V2", "50")
    flag(lines, 3680, 1600, "Y")
    # sources
    sym(lines, "voltage", 650, 3584, "R0", "V1", "SINE(0 2 20.1k 0 0 0)")
    flag(lines, 650, 3600, "SIG_IN"); flag(lines, 650, 3680, "0")
    sym(lines, "voltage", 4000, 3184, "R0", "V5", "5")
    flag(lines, 4000, 3200, "+5V"); flag(lines, 4000, 3280, "0")
    sym(lines, "voltage", 4000, 3384, "R0", "V12", "12")
    flag(lines, 4000, 3400, "+12"); flag(lines, 4000, 3480, "0")
    sym(lines, "voltage", 4000, 3584, "R0", "VEE", "-12")
    flag(lines, 4000, 3600, "-12"); flag(lines, 4000, 3680, "0")
    text(lines, 200, 160, "PCB SILKSCREEN - USED PINS ONLY (full per-hole labels: stm32_board_pinmap.png)")
    text(lines, 200, 190, "I2S/SPI2: B12=CS, B13=SCLK, B15=SDIO, C6=IO_UPDATE, C7=RESET, B8=PWR_DWN, 3V3/5V/GND.")
    text(lines, 200, 220, "I2C1/2-USART2/3: A2=ZC_IN, A3=ZC_DDS.  VREF/SDIO/SPI1/6路ADC/CAMERA/JP8/LCD/JTAG/USB/TF unused.")
    text(lines, 200, 250, "Only the used header holes and the ONBOARD pins are electrical; unused headers are drawn as boxes.")
    for i, d in enumerate([".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
                           ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
                           ".tran 0 0.2m 0 100n", ".options plotwinsize=0",
                           ".save V(SIG_IN) V(ZC_IN) V(DDS_OUT) V(ZC_DDS) V(Y)"]):
        text(lines, 200, 4300 + i*30, d, directive=True)
    p = OUT / "stm32_board_wiring.asc"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_png():
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(16, 22), dpi=180)
    ax.set_xlim(-520, 520); ax.set_ylim(1100, -1050); ax.axis("off")
    fig.patch.set_facecolor("#F7F8FA")
    ax.text(-500, -1020, "野火指南者 STM32F103VET6 — PCB 丝印逐孔对照图", fontsize=20,
            fontweight="bold", color="#16222A", ha="left")
    ax.text(-500, -985, "右侧竖排 VREF / SDIO / I2S·SPI2 / SPI1 / I2C1·2-USART2·3；左上 6路ADC；顶部 CAMERA；底部 JP8；右下 LCD",
            fontsize=9.5, color="#4A5A66", ha="left")
    ax.add_patch(FancyBboxPatch((-440, -950), 880, 1900, boxstyle="round,pad=0.02,rounding_size=14",
                                linewidth=1.8, edgecolor="#16222A", facecolor="#FFFFFF"))
    ax.text(0, -50, "STM32F103VET6", fontsize=13, fontweight="bold", color="#16222A", ha="center")
    ax.text(0, -20, "WILDFIRE GUIDE", fontsize=8, color="#607D8B", ha="center")
    # gray blocks
    for x1, y1, x2, y2 in [(-430, -800, -330, -500), (-430, -300, -330, -100),
                            (350, -940, 430, -900), (-430, 450, -250, 650),
                            (250, 620, 430, 820)]:
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1, fc="#ECEFF1", ec="#B0BEC5", lw=1))
    for x, y, t in [(-380, -650, "J4\nJTAG"), (-380, -200, "USB\nCH340"),
                    (390, -920, "TF"), (-340, 530, "POWER\nKEYS/LED/BEEP"),
                    (340, 750, "LCD")]:
        ax.text(x, y, t, fontsize=7.8, color="#607D8B", ha="center", va="center")
    # onboard
    ax.add_patch(FancyBboxPatch((-400, 200), 350, 200, boxstyle="round,pad=0.02,rounding_size=10",
                                lw=1.2, ec="#6A1B9A", fc="#F8F2FB"))
    ax.text(-225, 225, "ONBOARD", fontsize=9.5, fontweight="bold", color="#6A1B9A", ha="center")
    for a, b, y, left in [("KEY1", "PA0", 255, True), ("KEY2", "PC13", 300, True),
                          ("T-PAD", "PA1", 345, True), ("LED", "PB5", 255, False),
                          ("BEEP", "PA8", 300, False), ("USART1", "PA9/PA10", 345, False)]:
        if left:
            ax.text(-380, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(-300, y, b, fontsize=8, color="#37474F", ha="left")
        else:
            ax.text(-160, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(-95, y, b, fontsize=8, color="#37474F", ha="left")
    # headers full labels
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        x1, y1, x2, y2 = block
        hot = key in ("spi2", "i2c")
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1,
                               fc="#F1F8F1" if hot else "#EEF3F6",
                               ec="#2E7D32" if hot else "#90A4AE", lw=1.4))
        ax.text((x1+x2)/2, y1-6, title, fontsize=8.2 if orient == "h" else 7.6,
                fontweight="bold", color="#1B5E20" if hot else "#37474F",
                ha="center", va="bottom", rotation=90 if orient == "v" else 0,
                rotation_mode="anchor" if orient == "v" else None)
        if orient == "v":
            for r in range(rows):
                y = y0 + r*step
                for side, x, lab in (("left", x0, first[r]), ("right", x0+step, second[r])):
                    used = (side, r) in USED_HEADER.get(key, set())
                    c = "#2E7D32" if key == "spi2" else ("#1565C0" if key == "i2c" else "#546E7A")
                    ax.add_patch(Circle((x, y), 4.5, fc=c if used else "#FFF",
                                        ec=c if used else "#78909C", lw=0.9, zorder=4))
                    if side == "left":
                        ax.text(x-8, y, ("*" if used else "")+lab, fontsize=6.8,
                                color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#607D8B"),
                                ha="right", va="center", fontweight="bold" if used else "normal", zorder=5)
                    else:
                        ax.text(x+8, y, ("*" if used else "")+lab, fontsize=6.8,
                                color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#607D8B"),
                                ha="left", va="center", fontweight="bold" if used else "normal", zorder=5)
        else:
            for c in range(cols):
                x = x0 + c*step
                for side, y, lab in (("top", y0, first[c]), ("bot", y0+step, second[c])):
                    used = (side, c) in USED_HEADER.get(key, set())
                    ax.add_patch(Circle((x, y), 4.5, fc="#FFF", ec="#78909C", lw=0.9, zorder=4))
                    ax.text(x, y-8, ("*" if used else "")+lab, fontsize=6.8,
                            color="#0D47A1" if used else "#607D8B", ha="center", va="bottom", zorder=5)
    notes = [
        "右侧 5 个 JP 竖排，和 PCB 一致：VREF / SDIO / I2S·SPI2 / SPI1 / I2C1·2-USART2·3。",
        "脚名是 PCB 孔旁丝印网络名，不是原理图的 IO1/CS/CE。",
        "AD9910：I2S·SPI2 的 B12=CS、B13=SCLK、B15=SDIO、C6=IO_UPDATE、C7=RESET、B8=PWR_DWN，3V3/5V/GND 同排针。",
        "输入捕获：I2C1·2-USART2·3 的 A2=ZC_IN、A3=ZC_DDS。6路ADC 的 VR/3V3/C0–C5 只保留位置。",
        "摄像头/WiFi/SD/LCD/JP8 不用；3V3 来自板载 1117，模块电流实测，>300 mA 单独 3.3 V LDO。",
    ]
    for i, n in enumerate(notes):
        ax.text(60, 1000 + i*24, n, fontsize=8.0, color="#37474F", ha="left")
    ax.text(60, 1150, "依据：野火_指南者原理图_2021-3-31-01.pdf 第5页 + 尺寸图/F103-指南者-尺寸图.jpg PCB 丝印",
            fontsize=7.6, color="#78909C", ha="left")
    p = RESULTS / "stm32_board_pinmap.png"
    fig.savefig(p, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main():
    print(write_asy()); print(write_lib()); print(write_asc()); print(write_png())


if __name__ == "__main__":
    main()
