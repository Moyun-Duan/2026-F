"""Rebuild the Wildfire Guide board symbol in the real header order.

Physical layout taken from the official PCB drawing:
  JP8 = bottom 2x16 expansion header
  JP7 = top 2x10 camera header
The symbol draws every header hole and labels it with the silkscreen name;
only the pins used by the AD9910 interface are electrical.  This keeps the
schematic readable when the user is looking at the real board.

Run:
    "D:/Anaconda/python.exe" build_stm32_board_phys.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ltspice" / "req2_dds"
SRC = ROOT / "ltspice" / "req1_real_chain"
LOGICAL = OUT / "logical"
RESULTS = ROOT / "results"

# ---------------------------------------------------------------------------
# Silkscreen order, left -> right, exactly as on the PCB drawing.
# ---------------------------------------------------------------------------
JP8_TOP = ["GND", "PD10", "PD8", "PB14", "PB12", "PB10", "PB8", "PD1",
           "PD15", "PD4", "PD11", "PE0", "PE2", "PE4", "5V", "3V3"]
JP8_BOT = ["PE1", "PD9", "PB15", "PB13", "PB11", "PE9", "PE7", "PD0",
           "PD14", "PD5", "PD7", "PD13", "PE3", "BK", "GND", "GND"]
JP7_TOP = ["PC7", "PC6", "PB15", "PB14", "PB13", "PB12", "PB11", "PB10",
           "PB9", "PB8"]
JP7_BOT = ["GND", "PC5", "PD3", "PC4", "PC3", "PA8", "PC2", "PA2",
           "PA3", "3V3"]

# electrical pins: (subckt pin name, header label, group)
# JP8 coordinates: top row y=610, bottom row y=650, x=-520 + col*65
# JP7 coordinates: top row y=-650, bottom y=-610, x=-290 + col*65
# Onboard block: left x=-270, right x=270
PINS = [
    ("JP8_5V", "5V", "power", "jp8", "top", 14),
    ("JP8_3V3", "3V3", "power", "jp8", "top", 15),
    ("JP8_GND", "GND", "power", "jp8", "top", 0),
    ("JP8_GND2", "GND", "power", "jp8", "bot", 14),
    ("JP8_CS", "*PB12", "spi", "jp8", "top", 4),
    ("JP8_SCK", "*PB13", "spi", "jp8", "bot", 3),
    ("JP8_MOSI", "*PB15", "spi", "jp8", "bot", 2),
    ("JP8_IOUPD", "*PB8", "ctrl", "jp8", "top", 6),
    ("JP8_RST", "*PB10", "ctrl", "jp8", "top", 5),
    ("JP8_PWRDN", "*PB11", "ctrl", "jp8", "bot", 4),
    ("JP7_ZCIN", "*PA2", "in", "jp7", "bot", 7),
    ("JP7_ZCDDS", "*PA3", "in", "jp7", "bot", 8),
    ("ON_KEY1", "KEY1", "key", "on", "left", -120),
    ("ON_KEY2", "KEY2", "key", "on", "left", -40),
    ("ON_TPAD", "TPAD", "key", "on", "left", 40),
    ("ON_LED", "LED", "io", "on", "right", -120),
    ("ON_BEEP", "BEEP", "io", "on", "right", -40),
    ("ON_UART_TX", "TX", "uart", "on", "right", 40),
    ("ON_UART_RX", "RX", "uart", "on", "right", 120),
]

COLORS = {
    "power": "#C62828", "spi": "#2E7D32", "ctrl": "#EF6C00",
    "in": "#1565C0", "key": "#6A1B9A", "io": "#546E7A", "uart": "#00838F",
}


def pin_xy(pin):
    _name, _label, _group, block, row, idx = pin
    if block == "jp8":
        x = -520 + idx * 65
        y = 610 if row == "top" else 650
        return x, y
    if block == "jp7":
        x = -290 + idx * 65
        y = -650 if row == "top" else -610
        return x, y
    if block == "on":
        return (-270 if row == "left" else 270), idx
    raise ValueError(pin)


def write_asy() -> Path:
    path = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -560 -760 560 760",
        "RECTANGLE Normal -540 580 540 680",
        "RECTANGLE Normal -340 -680 340 -580",
        "RECTANGLE Normal -230 -230 230 230",
        "RECTANGLE Normal -540 -250 -460 -50",
        "RECTANGLE Normal -540 50 -460 250",
        "RECTANGLE Normal 460 -250 540 -50",
        "RECTANGLE Normal 460 50 540 250",
    ]
    # header holes
    for i in range(16):
        x = -520 + i * 65
        for y in (610, 650):
            lines.append(f"CIRCLE Normal {x-6} {y-6} {x+6} {y+6}")
    for i in range(10):
        x = -290 + i * 65
        for y in (-650, -610):
            lines.append(f"CIRCLE Normal {x-6} {y-6} {x+6} {y+6}")
    # electrical pins
    for order, pin in enumerate(PINS, start=1):
        name, _label, _group, block, row, _idx = pin
        x, y = pin_xy(pin)
        if block == "on":
            xline = -230 if row == "left" else 230
            lines.append(f"LINE Normal {xline} {y} {x} {y}")
        lines += [
            f"PIN {x} {y} NONE 0",
            f"PINATTR PinName {name}",
            f"PINATTR SpiceOrder {order}",
        ]
    lines += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description Wildfire Guide STM32F103VET6, physical JP7/JP8 header order",
        "TEXT 0 -735 Center 2 WILDFIRE GUIDE  (STM32F103VET6) - PHYSICAL HEADER MAP",
        "TEXT 0 735 Center 2 JP8 bottom 2x16 expansion  /  JP7 top 2x10 camera  /  * = used",
        "TEXT 0 -555 Center 2 JP7 CAMERA 2x10",
        "TEXT 0 555 Center 2 JP8 EXPANSION 2x16",
        "TEXT 0 -200 Center 2 ONBOARD",
        "TEXT -500 -150 Center 2 SWD", "TEXT -500 -130 Center 2 JTAG",
        "TEXT -500 150 Center 2 USB", "TEXT -500 170 Center 2 CH340",
        "TEXT 500 -150 Center 2 SD", "TEXT 500 150 Center 2 LCD",
        "TEXT 500 170 Center 2 FSMC",
    ]
    # labels for all holes (used ones get a star)
    for i, label in enumerate(JP8_TOP):
        used = any(p[3] == "jp8" and p[4] == "top" and p[5] == i for p in PINS)
        lines.append(f"TEXT {-520 + i * 65} 592 Center 2 {'*' if used else ''}{label}")
    for i, label in enumerate(JP8_BOT):
        used = any(p[3] == "jp8" and p[4] == "bot" and p[5] == i for p in PINS)
        lines.append(f"TEXT {-520 + i * 65} 668 Center 2 {'*' if used else ''}{label}")
    for i, label in enumerate(JP7_TOP):
        used = any(p[3] == "jp7" and p[4] == "top" and p[5] == i for p in PINS)
        lines.append(f"TEXT {-290 + i * 65} -668 Center 2 {'*' if used else ''}{label}")
    for i, label in enumerate(JP7_BOT):
        used = any(p[3] == "jp7" and p[4] == "bot" and p[5] == i for p in PINS)
        lines.append(f"TEXT {-290 + i * 65} -592 Center 2 {'*' if used else ''}{label}")
    # onboard labels
    for pin in PINS:
        _name, label, _group, block, row, _idx = pin
        x, y = pin_xy(pin)
        if block == "on":
            if row == "left":
                lines.append(f"TEXT -220 {y + 14} Left 2 {label}")
            else:
                lines.append(f"TEXT 220 {y + 14} Right 2 {label}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def write_lib() -> Path:
    path = OUT / "req2_dds.lib"
    old = (LOGICAL / "req2_dds.lib").read_text(encoding="ascii")
    tail_marker = "* AD9910 module, 2x5 header."
    tail = old[old.index(tail_marker):]
    pins = " ".join(name.lower() for name, *_ in PINS)
    lines = [
        "* 2026F requirement 2-4: Wildfire Guide (physical JP7/JP8) + AD9910",
        "* Electrical pins are the used header positions; unused holes are drawn only.",
        "",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 jp8_3v3 jp8_gnd 3.3",
        "Rg2 jp8_gnd2 jp8_gnd 0.01",
        "R5 jp8_5v jp8_gnd 1G",
        "Rcs jp8_cs jp8_gnd 1G",
        "Rsck jp8_sck jp8_gnd 1G",
        "Rmosi jp8_mosi jp8_gnd 1G",
        "Riou jp8_ioupd jp8_gnd 1G",
        "Rrst jp8_rst jp8_gnd 1G",
        "Rpwr jp8_pwrdn jp8_gnd 1G",
        "Rzci jp7_zcin jp8_gnd 1G",
        "Rzcd jp7_zcdds jp8_gnd 1G",
        "Rk1 on_key1 jp8_gnd 1G",
        "Rk2 on_key2 jp8_gnd 1G",
        "Rtp on_tpad jp8_gnd 1G",
        "Rled on_led jp8_gnd 1G",
        "Rbeep on_beep jp8_gnd 1G",
        "Rtx on_uart_tx jp8_gnd 1G",
        "Rrx on_uart_rx jp8_gnd 1G",
        ".ends",
        "",
        tail,
    ]
    path.write_text("\n".join(lines), encoding="ascii")
    return path


def sym(lines, kind, x, y, orient, inst, value=None, hide_value=False):
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")


def flag(lines, x, y, net):
    lines.append(f"FLAG {x} {y} {net}")


def wire(lines, *coords):
    lines.append("WIRE " + " ".join(str(c) for c in coords))


def text(lines, x, y, body, directive=False):
    lines.append(f"TEXT {x} {y} Left 2 {'!' if directive else ';'}{body}")


def write_asc() -> Path:
    lines = ["Version 4", "SHEET 1 3400 3000"]
    bx, by = 900, 1100
    # board instance; flags at the physical used pins
    sym(lines, "STM32F103VET6_BOARD", bx, by, "R0", "U1", hide_value=True)
    nets = {
        "JP8_5V": "+5V", "JP8_3V3": "3V3", "JP8_GND": "0", "JP8_GND2": "0",
        "JP8_CS": "CS", "JP8_SCK": "SCK", "JP8_MOSI": "SDIO",
        "JP8_IOUPD": "IO_UPD", "JP8_RST": "DDS_RST", "JP8_PWRDN": "PWR_DWN",
        "JP7_ZCIN": "ZC_IN", "JP7_ZCDDS": "ZC_DDS",
        "ON_KEY1": "KEY1", "ON_KEY2": "KEY2", "ON_TPAD": "TPAD",
        "ON_LED": "LED", "ON_BEEP": "BEEP",
        "ON_UART_TX": "UART_TX", "ON_UART_RX": "UART_RX",
    }
    for pin in PINS:
        name = pin[0]
        x, y = pin_xy(pin)
        flag(lines, bx + x, by + y, nets[name])

    # AD9910 module J2
    mx, my = 2200, 1200
    sym(lines, "AD9910_MOD", mx, my, "R0", "J2", hide_value=True)
    mod = {
        "VCC3V3": (mx - 192, my + 210, "3V3"),
        "GND": (mx - 192, my + 150, "0"),
        "SCLK": (mx - 192, my + 90, "SCK"),
        "SDIO": (mx - 192, my + 30, "SDIO"),
        "CS": (mx - 192, my - 30, "CS"),
        "IO_UPDATE": (mx - 192, my - 90, "IO_UPD"),
        "RESET": (mx - 192, my - 150, "DDS_RST"),
        "PWR_DWN": (mx - 192, my - 210, "PWR_DWN"),
        "OUT": (mx + 192, my + 60, "DDS_OUT"),
        "GND2": (mx + 192, my - 60, "0"),
    }
    for x, y, net in mod.values():
        flag(lines, x, y, net)

    # input comparator U5
    sym(lines, "CMP6", 350, 2400, "R0", "U5", hide_value=True)
    flag(lines, 238, 2432, "SIG_IN")
    flag(lines, 238, 2368, "0")
    flag(lines, 350, 2288, "+5V")
    flag(lines, 350, 2512, "0")
    flag(lines, 398, 2512, "0")
    wire(lines, 462, 2400, 500, 2400)
    sym(lines, "res", 596, 2384, "R90", "R14", "10k")
    wire(lines, 580, 2400, 650, 2400)
    sym(lines, "res", 634, 2384, "R0", "R20", "20k")
    flag(lines, 650, 2400, "ZC_IN")
    flag(lines, 650, 2480, "0")

    # DDS comparator U6
    sym(lines, "CMP6", 1150, 2400, "R0", "U6", hide_value=True)
    flag(lines, 1038, 2432, "DDS_OUT")
    flag(lines, 1038, 2368, "0")
    flag(lines, 1150, 2288, "+5V")
    flag(lines, 1150, 2512, "0")
    flag(lines, 1198, 2512, "0")
    wire(lines, 1262, 2400, 1300, 2400)
    sym(lines, "res", 1396, 2384, "R90", "R15", "10k")
    wire(lines, 1380, 2400, 1450, 2400)
    sym(lines, "res", 1434, 2384, "R0", "R21", "20k")
    flag(lines, 1450, 2400, "ZC_DDS")
    flag(lines, 1450, 2480, "0")

    # output buffer U7
    sym(lines, "OPA5", 2800, 1200, "R0", "U7", hide_value=True)
    flag(lines, 2688, 1232, "DDS_OUT")
    wire(lines, 2912, 1200, 2912, 1140)
    wire(lines, 2912, 1140, 2688, 1140)
    wire(lines, 2688, 1140, 2688, 1168)
    flag(lines, 2800, 1088, "+12")
    flag(lines, 2800, 1312, "-12")
    wire(lines, 2912, 1200, 3000, 1200)
    sym(lines, "res", 3096, 1184, "R90", "R_V2", "50")
    flag(lines, 3080, 1200, "Y")

    # sources
    sym(lines, "voltage", 150, 2384, "R0", "V1", "SINE(0 2 20.1k 0 0 0)")
    flag(lines, 150, 2400, "SIG_IN")
    flag(lines, 150, 2480, "0")
    sym(lines, "voltage", 3000, 2084, "R0", "V5", "5")
    flag(lines, 3000, 2100, "+5V")
    flag(lines, 3000, 2180, "0")
    sym(lines, "voltage", 3000, 2284, "R0", "V12", "12")
    flag(lines, 3000, 2300, "+12")
    flag(lines, 3000, 2380, "0")
    sym(lines, "voltage", 3000, 2484, "R0", "VEE", "-12")
    flag(lines, 3000, 2500, "-12")
    flag(lines, 3000, 2580, "0")

    text(lines, 150, 150, "PHYSICAL HEADER MAP - Wildfire Guide (STM32F103VET6)")
    text(lines, 150, 180, "JP8 bottom 2x16: PB12 CS, PB13 SCK, PB15 MOSI, PB8 IO_UPDATE, PB10 RESET, PB11 PWR_DWN, 5V/3V3/GND.")
    text(lines, 150, 210, "JP7 top 2x10: PA2 ZC_IN, PA3 ZC_DDS. Camera not used; PB8/PB10/PB11 and PB12-PB15 are camera/WiFi nets.")
    text(lines, 150, 240, "Onboard: KEY1/KEY2/T-PAD, LED, BEEP, USART1 (CH340). PC1 pot, PB6/PB7 EEPROM, PA5-PA7/PC0 flash, PD/PE LCD.")
    text(lines, 150, 270, "JP8 is the main expansion header; wire the AD9910 module here. PA2/PA3 are on the camera header JP7.")
    text(lines, 2000, 150, "3V3 from board 1117; module current check; 5V/1A adapter recommended.")
    text(lines, 2000, 180, "Analog: TLV3501 +5V, OPA192 +/-12V. Comparator IN- = 0 is behavior-level; real bias per 01A.")
    text(lines, 2000, 210, "Module OUT modeled 2V peak; real 0.5V peak needs x4 gain stage.")
    text(lines, 150, 2700, "Simulation is a wiring sanity check (.tran); closed-loop DPLL model is the next sheet.")
    text(lines, 150, 2730, ".lib req2_dds.lib", directive=True)
    text(lines, 150, 2760, ".lib UniversalOpAmp2.lib", directive=True)
    text(lines, 150, 2790, ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90", directive=True)
    text(lines, 150, 2820, ".tran 0 0.2m 0 100n", directive=True)
    text(lines, 150, 2850, ".options plotwinsize=0", directive=True)
    text(lines, 150, 2880, ".save V(SIG_IN) V(ZC_IN) V(DDS_OUT) V(ZC_DDS) V(Y)", directive=True)
    path = OUT / "stm32_board_wiring.asc"
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def write_png() -> Path:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(15, 18), dpi=180)
    ax.set_xlim(0, 1200)
    ax.set_ylim(1720, 0)
    ax.axis("off")
    fig.patch.set_facecolor("#F7F8FA")

    ax.text(60, 55, "野火指南者 STM32F103VET6 — 实物排针封装", fontsize=21,
            fontweight="bold", color="#16222A", ha="left")
    ax.text(60, 88, "JP8 底部 2×16 扩展排针 / JP7 顶部 2×10 摄像头排针；* = 本项目使用",
            fontsize=10.5, color="#4A5A66", ha="left")

    # board body
    board = FancyBboxPatch((55, 115), 1090, 1370, boxstyle="round,pad=0.02,rounding_size=14",
                           linewidth=1.8, edgecolor="#16222A", facecolor="#FFFFFF")
    ax.add_patch(board)

    # header blocks
    jp7 = Rectangle((185, 150), 830, 65, facecolor="#EEF3F6", edgecolor="#90A4AE", lw=1.2)
    jp8 = Rectangle((75, 1320), 1050, 65, facecolor="#EEF3F6", edgecolor="#90A4AE", lw=1.2)
    ax.add_patch(jp7); ax.add_patch(jp8)
    ax.text(600, 142, "JP7  CAMERA 2×10", fontsize=11, fontweight="bold",
            color="#37474F", ha="center")
    ax.text(600, 1312, "JP8  EXPANSION 2×16", fontsize=11, fontweight="bold",
            color="#37474F", ha="center")

    # left/right side blocks
    for x, label in ((70, "SWD/JTAG"), (1070, "USB/CH340"), (70, "SD"), (1070, "LCD/FSMC")):
        pass
    side = [
        (70, 430, 60, 150, "SWD\nJTAG"),
        (70, 720, 60, 150, "USB\nCH340"),
        (1070, 430, 60, 150, "SD"),
        (1070, 720, 60, 150, "LCD\nFSMC"),
    ]
    for x, y, w, h, label in side:
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#ECEFF1", edgecolor="#B0BEC5", lw=1))
        ax.text(x + w/2, y + h/2, label, fontsize=7.5, color="#607D8B",
                ha="center", va="center")

    # onboard block
    ax.add_patch(FancyBboxPatch((420, 570), 360, 380, boxstyle="round,pad=0.02,rounding_size=10",
                                linewidth=1.2, edgecolor="#6A1B9A", facecolor="#F8F2FB"))
    ax.text(600, 600, "ONBOARD", fontsize=10, fontweight="bold", color="#6A1B9A", ha="center")
    onboard = [
        ("KEY1", "PA0", 640), ("KEY2", "PC13", 690), ("T-PAD", "PA1", 740),
        ("LED", "PB5", 790), ("BEEP", "PA8", 840), ("USART1", "PA9/PA10", 890),
    ]
    for i, (a, b, y) in enumerate(onboard):
        ax.text(445, y, a, fontsize=8.5, color="#4A148C", fontweight="bold", ha="left")
        ax.text(555, y, b, fontsize=8.5, color="#37474F", ha="left")

    # AD9910 mapping
    ax.add_patch(FancyBboxPatch((430, 1010), 340, 260, boxstyle="round,pad=0.02,rounding_size=10",
                                linewidth=1.2, edgecolor="#2E7D32", facecolor="#F1F8F1"))
    ax.text(600, 1040, "AD9910 2×5 → JP8", fontsize=10, fontweight="bold",
            color="#2E7D32", ha="center")
    mp = [
        ("VCC3V3", "3V3  (JP8-T16)"), ("GND", "GND  (JP8-T1/B15)"),
        ("SCLK", "PB13 (JP8-B4)"), ("SDIO", "PB15 (JP8-B3)"),
        ("CS", "PB12 (JP8-T5)"), ("IO_UPDATE", "PB8  (JP8-T7)"),
        ("RESET", "PB10 (JP8-T6)"), ("PWR_DWN", "PB11 (JP8-B5)"),
        ("OUT", "比较器 / 缓冲"),
    ]
    for i, (a, b) in enumerate(mp):
        y = 1075 + i * 20
        ax.text(445, y, a, fontsize=7.8, color="#1B5E20", fontweight="bold", ha="left")
        ax.text(550, y, b, fontsize=7.8, color="#37474F", ha="left")

    # header holes + labels
    def draw_header(top, bot, x0, ytop, ybot, step, used_top, used_bot):
        for i, label in enumerate(top):
            x = x0 + i * step
            ax.add_patch(Circle((x, ytop), 5, facecolor="#FFFFFF", edgecolor="#546E7A", lw=0.8))
            used = i in used_top
            ax.text(x, ytop - 12, ("*" if used else "") + label, fontsize=7.2,
                    color="#37474F" if used else "#78909C", ha="center", va="bottom",
                    fontweight="bold" if used else "normal")
        for i, label in enumerate(bot):
            x = x0 + i * step
            ax.add_patch(Circle((x, ybot), 5, facecolor="#FFFFFF", edgecolor="#546E7A", lw=0.8))
            used = i in used_bot
            ax.text(x, ybot + 12, ("*" if used else "") + label, fontsize=7.2,
                    color="#37474F" if used else "#78909C", ha="center", va="top",
                    fontweight="bold" if used else "normal")

    # JP7 top row at y=170, bottom row at y=200
    draw_header(JP7_TOP, JP7_BOT, 215, 170, 200, 80,
                set(), {7, 8})
    # JP8 top row at y=1345, bottom at y=1375
    draw_header(JP8_TOP, JP8_BOT, 95, 1345, 1375, 64,
                {0, 4, 5, 6, 14, 15}, {2, 3, 4, 14})

    # re-color the used JP8 pins by group (the generic draw used SPI green)
    def recolor(x, y, color):
        ax.add_patch(Circle((x, y), 5, facecolor=color, edgecolor=color, lw=0.8))
    # JP8 used: PB12 top4, PB10 top5, PB8 top6, PB13 bot3, PB15 bot2, PB11 bot4
    recolor(95 + 4*64, 1345, COLORS["spi"])
    recolor(95 + 5*64, 1345, COLORS["ctrl"])
    recolor(95 + 6*64, 1345, COLORS["ctrl"])
    recolor(95 + 3*64, 1375, COLORS["spi"])
    recolor(95 + 2*64, 1375, COLORS["spi"])
    recolor(95 + 4*64, 1375, COLORS["ctrl"])
    # JP8 power pins: GND top, 5V, 3V3, GND bottom
    recolor(95 + 0*64, 1345, COLORS["power"])
    recolor(95 + 14*64, 1345, COLORS["power"])
    recolor(95 + 15*64, 1345, COLORS["power"])
    recolor(95 + 14*64, 1375, COLORS["power"])
    # JP7 PA2/PA3
    recolor(215 + 7*80, 200, COLORS["in"])
    recolor(215 + 8*80, 200, COLORS["in"])

    # legend
    legend = [("in", "输入捕获"), ("spi", "SPI2"), ("ctrl", "DDS 控制"),
              ("power", "电源"), ("key", "按键/板载")]
    for i, (g, label) in enumerate(legend):
        x = 70 + i * 200
        ax.add_patch(Rectangle((x, 1500), 12, 12, color=COLORS.get(g, "#546E7A")))
        ax.text(x + 18, 1506, label, fontsize=8, color="#37474F", va="center")
    ax.text(1070, 1506, "* = used", fontsize=8, color="#37474F", ha="right")

    # notes
    notes = [
        "JP8 主扩展排针（底部）：PB12/PB13/PB15 = SPI2，PB8/PB10/PB11 = 控制，5V/3V3/GND；AD9910 全部接这里。",
        "JP7 摄像头排针（顶部）：只取 PA2/PA3 作 TIM2_CH3/CH4 输入捕获；摄像头不接，PB8–PB15/PC2–PC7 让出。",
        "板载：KEY1 PA0、KEY2 PC13、T-PAD PA1、LED PB5、BEEP PA8、USART1 PA9/PA10（CH340）。",
        "未用：PC1 电位器、PB6/PB7 EEPROM、PA5–PA7/PC0 W25Q64、PC8–PC12/PD2 SD、PD/PE LCD/FSMC、板载摄像头/WiFi。",
        "供电：3V3 来自板载 1117；模块电流实测，>300 mA 单独 3.3V LDO；建议 5V/1A 适配器。",
    ]
    for i, n in enumerate(notes):
        ax.text(60, 1540 + i * 24, n, fontsize=8.0, color="#37474F", ha="left")
    ax.text(60, 1690, "官方资料：野火F103指南者开发板IO分配表.xls / 野火_指南者原理图_2021-3-31-01.pdf / 尺寸图/F103-指南者-尺寸图.jpg",
            fontsize=7.6, color="#78909C", ha="left")

    path = RESULTS / "stm32_board_pinmap.png"
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def main():
    print(write_asy())
    print(write_lib())
    print(write_asc())
    print(write_png())


if __name__ == "__main__":
    main()
