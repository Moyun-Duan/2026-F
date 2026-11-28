"""Full Wildfire Guide top-view symbol: all external headers in PCB order.

Sources for the interface list:
  official schematic page 5 (JP1..JP8) and the PCB dimension drawing.
Right edge, top -> bottom: JP1 NRF, JP2 SDIO, JP3 SPI2/I2S, JP4 SPI1,
JP5 I2C1/2-USART2/3.  Top-left: 6-channel ADC.  Top: JP7 camera.
Bottom: JP8 expansion.  Right-bottom: LCD.  Left: JTAG/USB.  Top-right: TF.

Only the pins used by the AD9910 interface are electrical:
  JP3: CS/CLK/MOSI + IO1/IO2/IO3 + GND/5V/3V3
  JP5: IO5=PA2, IO7=PA3 (input capture)
  onboard: KEY1/KEY2/TPAD/LED/BEEP/USART1
All other header holes are drawn and labelled exactly as on the board.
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
JP7_TOP = ["PC7", "PC6", "PB15", "PB14", "PB13", "PB12", "PB11", "PB10",
           "PB9", "PB8"]
JP7_BOT = ["GND", "PC5", "PD3", "PC4", "PC3", "PA8", "PC2", "PA2",
           "PA3", "3V3"]

# (key, title, x0, ytop, cols, step, rowgap, top labels, bottom labels, block)
HEADERS = [
    ("adc", "6CH ADC", -370, -520, 4, 30, 30,
     ["VR", "3V3", "A0", "A1"], ["A2", "A3", "A4", "A5"],
     (-390, -545, -270, -465)),
    ("nrf", "NRF24L01 JP1", 300, -480, 4, 30, 30,
     ["GND", "CE", "CS", "MOSI"], ["3V3", "IRQ", "SCK", "MISO"],
     (280, -505, 400, -425)),
    ("cam", "CAMERA JP7", -130, -530, 10, 28, 28,
     JP7_TOP, JP7_BOT, (-150, -555, 150, -475)),
    ("sdio", "SDIO JP2", 275, -380, 6, 30, 30,
     ["IO1", "IO3", "IO5", "IO7", "IO9", "5V"],
     ["IO2", "IO4", "IO6", "IO8", "GND", "3V3"],
     (255, -405, 425, -325)),
    ("spi2", "SPI2/I2S JP3", 275, -255, 6, 30, 30,
     ["CS", "MI", "IO1", "IO3", "IO5", "5V"],
     ["CLK", "MO", "IO2", "IO4", "GND", "3V3"],
     (255, -280, 425, -200)),
    ("spi1", "SPI1 JP4", 275, -125, 6, 30, 30,
     ["CS", "MI", "IO1", "IO3", "IO5", "5V"],
     ["CLK", "MO", "IO2", "IO4", "GND", "3V3"],
     (255, -150, 425, -70)),
    ("i2c", "I2C1/2-USART2/3 JP5", 275, 0, 6, 30, 30,
     ["IO1", "IO3", "IO5", "IO7", "IO9", "IO11"],
     ["IO2", "IO4", "IO6", "IO8", "IO10", "IO12"],
     (255, -25, 425, 55)),
    ("exp", "EXPANSION JP8", -210, 500, 16, 28, 28,
     JP8_TOP, JP8_BOT, (-230, 475, 230, 545)),
]

# used electrical pins: (subckt name, label, header key, row, col)
USED = [
    ("JP3_CS", "*CS", "spi2", "top", 0),
    ("JP3_CLK", "*CLK", "spi2", "bot", 0),
    ("JP3_MOSI", "*MO", "spi2", "bot", 1),
    ("JP3_IO1", "*IO1", "spi2", "top", 2),
    ("JP3_IO2", "*IO2", "spi2", "bot", 2),
    ("JP3_IO3", "*IO3", "spi2", "top", 3),
    ("JP3_GND", "*GND", "spi2", "bot", 4),
    ("JP3_5V", "*5V", "spi2", "top", 5),
    ("JP3_3V3", "*3V3", "spi2", "bot", 5),
    ("JP5_PA2", "*IO5", "i2c", "top", 2),
    ("JP5_PA3", "*IO7", "i2c", "top", 3),
    ("ON_KEY1", "KEY1", "on", "left", 250),
    ("ON_KEY2", "KEY2", "on", "left", 290),
    ("ON_TPAD", "TPAD", "on", "left", 330),
    ("ON_LED", "LED", "on", "right", 250),
    ("ON_BEEP", "BEEP", "on", "right", 290),
    ("ON_TX", "TX", "on", "right", 330),
    ("ON_RX", "RX", "on", "right", 370),
]
USED_HEADER = {"spi2": {("top", 0), ("bot", 0), ("bot", 1), ("top", 2),
                        ("bot", 2), ("top", 3), ("bot", 4), ("top", 5), ("bot", 5)},
               "i2c": {("top", 2), ("top", 3)}}


def header(key):
    for h in HEADERS:
        if h[0] == key:
            return h
    raise KeyError(key)


def pin_xy(pin):
    _name, _label, key, row, col = pin
    if key == "on":
        return (-250 if row == "left" else 250), col
    _k, _t, x0, ytop, _cols, step, rowgap, _top, _bot, _block = header(key)
    x = x0 + col * step
    y = ytop if row == "top" else ytop + rowgap
    return x, y


def write_headers_asy(lines: list[str]) -> None:
    for h in HEADERS:
        key, title, x0, ytop, cols, step, rowgap, top, bot, block = h
        x1, y1, x2, y2 = block
        lines.append(f"RECTANGLE Normal {x1} {y1} {x2} {y2}")
        lines.append(f"TEXT {(x1+x2)//2} {y1-12} Center 2 {title}")
        for i in range(cols):
            x = x0 + i * step
            for row, y, lab in (("top", ytop, top[i]), ("bot", ytop + rowgap, bot[i])):
                lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
                used = (row, i) in USED_HEADER.get(key, set())
                lines.append(f"TEXT {x} {y-12} Center 2 {'*' if used else ''}{lab}")


def write_asy() -> Path:
    p = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -440 -577 440 577",
        "RECTANGLE Normal -110 -110 110 110",
        "TEXT 0 -40 Center 2 STM32F103VET6",
        "TEXT 0 0 Center 2 WILDFIRE GUIDE",
        # right-bottom LCD, left JTAG/USB, top-right TF, bottom-left power/keys
        "RECTANGLE Normal 150 120 410 320",
        "TEXT 280 220 Center 2 LCD 2x16",
        "RECTANGLE Normal -430 -420 -330 -160",
        "TEXT -380 -290 Center 2 J4",
        "TEXT -380 -270 Center 2 JTAG 2x10",
        "RECTANGLE Normal -430 -120 -330 80",
        "TEXT -380 -20 Center 2 USB",
        "TEXT -380 0 Center 2 CH340",
        "RECTANGLE Normal 200 -570 350 -530",
        "TEXT 275 -550 Center 2 TF CARD",
        "RECTANGLE Normal -430 350 -250 540",
        "TEXT -340 445 Center 2 POWER",
        "TEXT -340 470 Center 2 KEYS/LED/BEEP",
        "RECTANGLE Normal -220 220 220 400",
        "TEXT 0 245 Center 2 ONBOARD",
        "TEXT 0 -610 Center 2 WILDFIRE GUIDE (STM32F103VET6) - FULL EXTERNAL HEADERS",
        "TEXT 0 610 Center 2 right: JP1 NRF / JP2 SDIO / JP3 SPI2 / JP4 SPI1 / JP5 I2C-USART",
    ]
    write_headers_asy(lines)
    for order, pin in enumerate(USED, start=1):
        name, _label, _key, _row, _col = pin
        x, y = pin_xy(pin)
        if _key == "on":
            lines.append(f"LINE Normal {(-220 if _row == 'left' else 220)} {y} {x} {y}")
        lines += [
            f"PIN {x} {y} NONE 0",
            f"PINATTR PinName {name}",
            f"PINATTR SpiceOrder {order}",
        ]
    # onboard labels
    for name, label, _key, row, y in [p for p in USED if p[2] == "on"]:
        if row == "left":
            lines.append(f"TEXT -210 {y+14} Left 2 {label}")
        else:
            lines.append(f"TEXT 210 {y+14} Right 2 {label}")
    lines += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description Wildfire Guide full external-header map, JP1..JP8",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="ascii")
    return p


def write_lib() -> Path:
    p = OUT / "req2_dds.lib"
    old = (PHYS / "req2_dds.lib").read_text(encoding="ascii")
    tail = old[old.index("* AD9910 module, 2x5 header."):]
    pins = " ".join(name.lower() for name, *_ in USED)
    lines = [
        "* 2026F requirement 2-4: Wildfire Guide full external-header map",
        "* Electrical pins: JP3 SPI2/control/power, JP5 PA2/PA3, onboard keys/UART.",
        "",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 jp3_3v3 jp3_gnd 3.3",
        "R5 jp3_5v jp3_gnd 1G",
        "Rcs jp3_cs jp3_gnd 1G",
        "Rclk jp3_clk jp3_gnd 1G",
        "Rmo jp3_mosi jp3_gnd 1G",
        "Rio1 jp3_io1 jp3_gnd 1G",
        "Rio2 jp3_io2 jp3_gnd 1G",
        "Rio3 jp3_io3 jp3_gnd 1G",
        "Rz1 jp5_pa2 jp3_gnd 1G",
        "Rz2 jp5_pa3 jp3_gnd 1G",
        "Rk1 on_key1 jp3_gnd 1G",
        "Rk2 on_key2 jp3_gnd 1G",
        "Rtp on_tpad jp3_gnd 1G",
        "Rled on_led jp3_gnd 1G",
        "Rbeep on_beep jp3_gnd 1G",
        "Rtx on_tx jp3_gnd 1G",
        "Rrx on_rx jp3_gnd 1G",
        ".ends",
        "",
        tail,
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


def wire(lines, *coords):
    lines.append("WIRE " + " ".join(str(c) for c in coords))


def text(lines, x, y, body, directive=False):
    lines.append(f"TEXT {x} {y} Left 2 {'!' if directive else ';'}{body}")


def write_asc() -> Path:
    lines = ["Version 4", "SHEET 1 3400 3000"]
    bx, by = 900, 1300
    sym(lines, "STM32F103VET6_BOARD", bx, by, "R0", "U1", hide_value=True)
    nets = {
        "JP3_CS": "CS", "JP3_CLK": "SCK", "JP3_MOSI": "SDIO",
        "JP3_IO1": "IO_UPD", "JP3_IO2": "DDS_RST", "JP3_IO3": "PWR_DWN",
        "JP3_GND": "0", "JP3_5V": "+5V", "JP3_3V3": "3V3",
        "JP5_PA2": "ZC_IN", "JP5_PA3": "ZC_DDS",
        "ON_KEY1": "KEY1", "ON_KEY2": "KEY2", "ON_TPAD": "TPAD",
        "ON_LED": "LED", "ON_BEEP": "BEEP", "ON_TX": "UART_TX", "ON_RX": "UART_RX",
    }
    for pin in USED:
        x, y = pin_xy(pin)
        flag(lines, bx + x, by + y, nets[pin[0]])

    mx, my = 2400, 1200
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

    # input comparator
    sym(lines, "CMP6", 600, 2500, "R0", "U5", hide_value=True)
    flag(lines, 488, 2532, "SIG_IN")
    flag(lines, 488, 2468, "0")
    flag(lines, 600, 2388, "+5V")
    flag(lines, 600, 2612, "0")
    flag(lines, 648, 2612, "0")
    wire(lines, 712, 2500, 750, 2500)
    sym(lines, "res", 846, 2484, "R90", "R14", "10k")
    wire(lines, 830, 2500, 900, 2500)
    sym(lines, "res", 884, 2484, "R0", "R20", "20k")
    flag(lines, 900, 2500, "ZC_IN")
    flag(lines, 900, 2580, "0")

    # DDS comparator
    sym(lines, "CMP6", 1400, 2500, "R0", "U6", hide_value=True)
    flag(lines, 1288, 2532, "DDS_OUT")
    flag(lines, 1288, 2468, "0")
    flag(lines, 1400, 2388, "+5V")
    flag(lines, 1400, 2612, "0")
    flag(lines, 1448, 2612, "0")
    wire(lines, 1512, 2500, 1550, 2500)
    sym(lines, "res", 1646, 2484, "R90", "R15", "10k")
    wire(lines, 1630, 2500, 1700, 2500)
    sym(lines, "res", 1684, 2484, "R0", "R21", "20k")
    flag(lines, 1700, 2500, "ZC_DDS")
    flag(lines, 1700, 2580, "0")

    # output buffer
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
    sym(lines, "voltage", 350, 2484, "R0", "V1", "SINE(0 2 20.1k 0 0 0)")
    flag(lines, 350, 2500, "SIG_IN")
    flag(lines, 350, 2580, "0")
    sym(lines, "voltage", 3000, 2084, "R0", "V5", "5")
    flag(lines, 3000, 2100, "+5V")
    flag(lines, 3000, 2180, "0")
    sym(lines, "voltage", 3000, 2284, "R0", "V12", "12")
    flag(lines, 3000, 2300, "+12")
    flag(lines, 3000, 2380, "0")
    sym(lines, "voltage", 3000, 2484, "R0", "VEE", "-12")
    flag(lines, 3000, 2500, "-12")
    flag(lines, 3000, 2580, "0")

    text(lines, 150, 120, "FULL EXTERNAL HEADER MAP - Wildfire Guide (STM32F103VET6)")
    text(lines, 150, 150, "Right: JP1 NRF, JP2 SDIO, JP3 SPI2/I2S, JP4 SPI1, JP5 I2C1/2-USART2/3.  Top-left: 6-ch ADC.  Top: JP7 camera.  Bottom: JP8 expansion.")
    text(lines, 150, 180, "AD9910 on JP3: CS=PB12, CLK=PB13, MOSI=PB15, IO_UPDATE=PC6, RESET=PC7, PWR_DWN=PB8, 3V3/5V/GND on JP3.  ZC_IN/ ZC_DDS = JP5 PA2/PA3.")
    text(lines, 150, 210, "JP7 camera, JP1 NRF, JP2 SDIO, JP4 SPI1, JP8 expansion, 6-ch ADC, LCD/JTAG/USB/TF are shown at their PCB positions; unused here.")
    text(lines, 150, 240, "Comparator IN- = 0 is behavior-level; real bias per 01A.  Module OUT modeled 2 V peak; real 0.5 V peak needs x4 gain.")
    text(lines, 150, 2700, "Wiring sanity check (.tran); the closed-loop DPLL model is the next sheet.")
    text(lines, 150, 2730, ".lib req2_dds.lib", directive=True)
    text(lines, 150, 2760, ".lib UniversalOpAmp2.lib", directive=True)
    text(lines, 150, 2790, ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90", directive=True)
    text(lines, 150, 2820, ".tran 0 0.2m 0 100n", directive=True)
    text(lines, 150, 2850, ".options plotwinsize=0", directive=True)
    text(lines, 150, 2880, ".save V(SIG_IN) V(ZC_IN) V(DDS_OUT) V(ZC_DDS) V(Y)", directive=True)
    p = OUT / "stm32_board_wiring.asc"
    p.write_text("\n".join(lines) + "\n", encoding="ascii")
    return p


def write_png() -> Path:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(15, 19), dpi=180)
    ax.set_xlim(-520, 520)
    ax.set_ylim(700, -700)
    ax.axis("off")
    fig.patch.set_facecolor("#F7F8FA")

    ax.text(-500, -660, "野火指南者 STM32F103VET6 — 完整外置接口位置图", fontsize=20,
            fontweight="bold", color="#16222A", ha="left")
    ax.text(-500, -630, "右侧 JP1–JP5 / 左上 6 路 ADC / 顶部 JP7 / 底部 JP8 / 右下 LCD / 左侧 JTAG·USB / 右上 TF",
            fontsize=10, color="#4A5A66", ha="left")
    board = FancyBboxPatch((-440, -577), 880, 1154, boxstyle="round,pad=0.02,rounding_size=14",
                           linewidth=1.8, edgecolor="#16222A", facecolor="#FFFFFF")
    ax.add_patch(board)
    ax.text(0, -50, "STM32F103VET6", fontsize=13, fontweight="bold",
            color="#16222A", ha="center")
    ax.text(0, -20, "WILDFIRE GUIDE", fontsize=8, color="#607D8B", ha="center")

    colors = {"in": "#1565C0", "spi": "#2E7D32", "ctrl": "#EF6C00", "power": "#C62828"}
    # gray blocks
    for x1, y1, x2, y2 in [(-430, -420, -330, -160), (-430, -120, -330, 80),
                            (200, -570, 350, -530), (-430, 350, -250, 540),
                            (150, 120, 410, 320)]:
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1, facecolor="#ECEFF1",
                               edgecolor="#B0BEC5", lw=1))
    labels = [(-380, -290, "J4\nJTAG 2×10"), (-380, -20, "USB\nCH340"),
              (275, -550, "TF CARD"), (-340, 445, "POWER\nKEYS/LED/BEEP"),
              (280, 220, "LCD 2×16")]
    for x, y, t in labels:
        ax.text(x, y, t, fontsize=7.8, color="#607D8B", ha="center", va="center")

    ax.add_patch(FancyBboxPatch((-220, 220), 440, 180, boxstyle="round,pad=0.02,rounding_size=10",
                                linewidth=1.2, edgecolor="#6A1B9A", facecolor="#F8F2FB"))
    ax.text(0, 245, "ONBOARD", fontsize=9.5, fontweight="bold", color="#6A1B9A", ha="center")
    on = [("KEY1", "PA0", 275), ("KEY2", "PC13", 310), ("T-PAD", "PA1", 345),
          ("LED", "PB5", 275), ("BEEP", "PA8", 310), ("USART1", "PA9/PA10", 345)]
    for i, (a, b, y) in enumerate(on):
        if i < 3:
            ax.text(-180, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(-110, y, b, fontsize=8, color="#37474F", ha="left")
        else:
            ax.text(40, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(110, y, b, fontsize=8, color="#37474F", ha="left")

    # headers
    for key, title, x0, ytop, cols, step, rowgap, top, bot, block in HEADERS:
        x1, y1, x2, y2 = block
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1, facecolor="#F1F8F1" if key in ("spi2", "i2c") else "#EEF3F6",
                               edgecolor="#2E7D32" if key in ("spi2", "i2c") else "#90A4AE", lw=1.4))
        ax.text((x1+x2)/2, y1-5, title, fontsize=8.2, fontweight="bold",
                color="#1B5E20" if key in ("spi2", "i2c") else "#37474F", ha="center", va="bottom")
        for i in range(cols):
            x = x0 + i*step
            for row, y, lab in (("top", ytop, top[i]), ("bot", ytop+rowgap, bot[i])):
                used = (row, i) in USED_HEADER.get(key, set())
                c = "#2E7D32" if key == "spi2" else ("#1565C0" if key == "i2c" else "#546E7A")
                ax.add_patch(Circle((x, y), 4.5, facecolor=c if used else "#FFFFFF",
                                    edgecolor=c if used else "#78909C", lw=0.9, zorder=4))
                ax.text(x, y-7, ("*" if used else "") + lab, fontsize=6.6,
                        color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#78909C"),
                        ha="center", va="bottom", fontweight="bold" if used else "normal", zorder=5)

    # legend / module mapping
    ax.text(-500, 600, "AD9910 on JP3 + JP5:", fontsize=8.5, fontweight="bold", color="#1B5E20", ha="left")
    ax.text(-500, 620, "JP3: CS PB12 / CLK PB13 / MOSI PB15 / IO1 PC6 / IO2 PC7 / IO3 PB8 / 3V3 / 5V / GND.", fontsize=7.6, color="#37474F", ha="left")
    ax.text(-500, 640, "JP5: IO5 = PA2 (ZC_IN) / IO7 = PA3 (ZC_DDS).  Camera/WiFi/SD/LCD/expansion unused.", fontsize=7.6, color="#37474F", ha="left")
    ax.text(-500, 660, "JP8 expansion: PB/PD/PE, 5V/3V3/GND. 6-ch ADC: VR/3V3/A0–A5. JP1 NRF, JP2 SDIO, JP4 SPI1 shown for reference.", fontsize=7.6, color="#37474F", ha="left")
    ax.text(-500, 680, "供电：3V3 来自板载 1117；模块电流实测，>300 mA 单独 3.3 V LDO；建议 5 V/1 A。", fontsize=7.6, color="#37474F", ha="left")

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
