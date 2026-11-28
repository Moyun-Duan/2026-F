"""Full board symbol using PCB silkscreen labels only.

Right edge, vertical 2-column headers (top -> bottom):
  VREF
  SDIO
  I2S/SPI2
  SPI1
  I2C1/2-USART2/3
Top-left: 6路ADC (VR/3V3/C0..C5)
Top: CAMERA
Bottom: JP8
Right-bottom: LCD
Left: JTAG / USB ; top-right: TF ; bottom-left: POWER/KEYS

The labels are the net names printed next to the holes on the PCB, e.g.
B12/B13/B15/C6/C7/B8/A2/A3, not schematic pin names like IO1/CS/CE.
Only the used pins are electrical: I2S/SPI2 (SPI2 + control + power),
I2C1/2-USART2/3 (A2/A3 input capture), and the onboard keys/LED/BEEP/USART.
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

# key, title, x0, y0, cols, rows, step, orientation, first labels, second labels, block
HEADERS = [
    ("adc", "6路ADC", -370, -520, 4, 2, 30, "h",
     ["VR", "3V3", "C0", "C5"], ["C1", "C3", "C4", "C2"],
     (-390, -545, -250, -465)),
    ("cam", "CAMERA", -130, -540, 10, 2, 28, "h",
     CAM_TOP, CAM_BOT, (-150, -565, 150, -485)),
    ("vref", "VREF", 270, -750, 2, 4, 40, "v",
     ["GND", "C5", "A5", "A6"], ["3V3", "C6", "A7", "C4"],
     (250, -780, 420, -650)),
    ("sdio", "SDIO", 270, -550, 2, 6, 40, "v",
     ["C8", "C9", "C10", "C11", "B8", "B9"],
     ["D2", "C12", "C6", "C7", "GND", "3V3"],
     (250, -580, 420, -350)),
    ("spi2", "I2S/SPI2", 270, -250, 2, 6, 40, "v",
     ["B12", "B14", "C6", "B8", "B1", "5V"],
     ["B13", "B15", "C7", "B9", "GND", "3V3"],
     (250, -280, 420, -50)),
    ("spi1", "SPI1", 270, 50, 2, 6, 40, "v",
     ["A4", "A6", "E5", "C13", "B0", "5V"],
     ["A5", "A7", "E6", "C4", "GND", "3V3"],
     (250, 20, 420, 250)),
    ("i2c", "I2C1/2-USART2/3", 270, 350, 2, 6, 40, "v",
     ["B6", "B5", "A2", "A3", "B10", "B11"],
     ["B7", "A8", "A11", "A12", "URX", "UTX"],
     (250, 320, 420, 550)),
    ("exp", "JP8", -210, 500, 16, 2, 28, "h",
     JP8_TOP, JP8_BOT, (-230, 475, 230, 545)),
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


def write_headers_asy(lines):
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        x1, y1, x2, y2 = block
        lines.append(f"RECTANGLE Normal {x1} {y1} {x2} {y2}")
        lines.append(f"TEXT {(x1+x2)//2} {y1-12} Center 2 {title}")
        if orient == "v":
            for r in range(rows):
                y = y0 + r * step
                for side, x, lab in (("left", x0, first[r]), ("right", x0+step, second[r])):
                    lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
                    used = (side, r) in USED_HEADER.get(key, set())
                    if used and side == "left":
                        lines.append(f"TEXT {x-10} {y+4} Right 2 *{lab}")
                    elif used:
                        lines.append(f"TEXT {x+10} {y+4} Left 2 *{lab}")
        else:
            for c in range(cols):
                x = x0 + c * step
                for side, y, lab in (("top", y0, first[c]), ("bot", y0+step, second[c])):
                    lines.append(f"CIRCLE Normal {x-5} {y-5} {x+5} {y+5}")
                    used = (side, c) in USED_HEADER.get(key, set())
                    if used:
                        lines.append(f"TEXT {x} {y-12} Center 2 *{lab}")


def write_asy():
    p = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -440 -950 440 950",
        "RECTANGLE Normal -110 -110 110 110",
        "TEXT 0 -40 Center 2 STM32F103VET6",
        "TEXT 0 0 Center 2 WILDFIRE GUIDE",
        "RECTANGLE Normal 150 600 410 800",
        "TEXT 280 700 Center 2 LCD",
        "RECTANGLE Normal -430 -420 -330 -160",
        "TEXT -380 -290 Center 2 J4",
        "TEXT -380 -270 Center 2 JTAG",
        "RECTANGLE Normal -430 -120 -330 80",
        "TEXT -380 -20 Center 2 USB",
        "TEXT -380 0 Center 2 CH340",
        "RECTANGLE Normal 200 -570 350 -530",
        "TEXT 275 -550 Center 2 TF",
        "RECTANGLE Normal -430 450 -250 560",
        "TEXT -340 495 Center 2 POWER",
        "TEXT -340 520 Center 2 KEYS/LED/BEEP",
        "RECTANGLE Normal -400 220 -50 400",
        "TEXT -225 245 Center 2 ONBOARD",
        "TEXT 0 -610 Center 2 WILDFIRE GUIDE (STM32F103VET6) - PCB SILKSCREEN MAP",
        "TEXT 0 610 Center 2 right: VREF / SDIO / I2S-SPI2 / SPI1 / I2C1-2-USART2-3  (full labels in stm32_board_pinmap.png)",
    ]
    write_headers_asy(lines)
    for order, pin in enumerate(USED, start=1):
        name, _label, key, side, _idx = pin
        x, y = pin_xy(pin)
        if key == "on":
            lines.append(f"LINE Normal {(-400 if side == 'left' else -50)} {y} {x} {y}")
        lines += [f"PIN {x} {y} NONE 0", f"PINATTR PinName {name}",
                  f"PINATTR SpiceOrder {order}"]
    for name, label, key, side, y in [p for p in USED if p[2] == "on"]:
        if side == "left":
            lines.append(f"TEXT -420 {y+14} Left 2 {label}")
        else:
            lines.append(f"TEXT -40 {y+14} Right 2 {label}")
    lines += ["SYMATTR Prefix X", "SYMATTR SpiceModel STM32F103VET6_BOARD",
              "SYMATTR Description Wildfire Guide PCB silkscreen map"]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_lib():
    p = OUT / "req2_dds.lib"
    old = (PHYS / "req2_dds.lib").read_text(encoding="utf-8")
    tail = old[old.index("* AD9910 module, 2x5 header."):]
    pins = " ".join(name.lower() for name, *_ in USED)
    lines = [
        "* 2026F AD9910 PLL: PCB silkscreen header map",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 jp3_3v3 jp3_gnd 3.3",
        "R5 jp3_5v jp3_gnd 1G",
        "Rb12 jp3_b12 jp3_gnd 1G",
        "Rb13 jp3_b13 jp3_gnd 1G",
        "Rb15 jp3_b15 jp3_gnd 1G",
        "Rc6 jp3_c6 jp3_gnd 1G",
        "Rc7 jp3_c7 jp3_gnd 1G",
        "Rb8 jp3_b8 jp3_gnd 1G",
        "Ra2 jp5_a2 jp3_gnd 1G",
        "Ra3 jp5_a3 jp3_gnd 1G",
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
    p.write_text("\n".join(lines), encoding="utf-8")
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
    lines = ["Version 4", "SHEET 1 3400 3000"]
    bx, by = 900, 1300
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
    mx, my = 2400, 1200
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
    sym(lines, "CMP6", 600, 2500, "R0", "U5", hide_value=True)
    flag(lines, 488, 2532, "SIG_IN"); flag(lines, 488, 2468, "0")
    flag(lines, 600, 2388, "+5V"); flag(lines, 600, 2612, "0"); flag(lines, 648, 2612, "0")
    wire(lines, 712, 2500, 750, 2500)
    sym(lines, "res", 846, 2484, "R90", "R14", "10k")
    wire(lines, 830, 2500, 900, 2500)
    sym(lines, "res", 884, 2484, "R0", "R20", "20k")
    flag(lines, 900, 2500, "ZC_IN"); flag(lines, 900, 2580, "0")
    sym(lines, "CMP6", 1400, 2500, "R0", "U6", hide_value=True)
    flag(lines, 1288, 2532, "DDS_OUT"); flag(lines, 1288, 2468, "0")
    flag(lines, 1400, 2388, "+5V"); flag(lines, 1400, 2612, "0"); flag(lines, 1448, 2612, "0")
    wire(lines, 1512, 2500, 1550, 2500)
    sym(lines, "res", 1646, 2484, "R90", "R15", "10k")
    wire(lines, 1630, 2500, 1700, 2500)
    sym(lines, "res", 1684, 2484, "R0", "R21", "20k")
    flag(lines, 1700, 2500, "ZC_DDS"); flag(lines, 1700, 2580, "0")
    # output buffer
    sym(lines, "OPA5", 2800, 1200, "R0", "U7", hide_value=True)
    flag(lines, 2688, 1232, "DDS_OUT")
    wire(lines, 2912, 1200, 2912, 1140); wire(lines, 2912, 1140, 2688, 1140)
    wire(lines, 2688, 1140, 2688, 1168)
    flag(lines, 2800, 1088, "+12"); flag(lines, 2800, 1312, "-12")
    wire(lines, 2912, 1200, 3000, 1200)
    sym(lines, "res", 3096, 1184, "R90", "R_V2", "50")
    flag(lines, 3080, 1200, "Y")
    # sources
    sym(lines, "voltage", 350, 2484, "R0", "V1", "SINE(0 2 20.1k 0 0 0)")
    flag(lines, 350, 2500, "SIG_IN"); flag(lines, 350, 2580, "0")
    sym(lines, "voltage", 3000, 2084, "R0", "V5", "5")
    flag(lines, 3000, 2100, "+5V"); flag(lines, 3000, 2180, "0")
    sym(lines, "voltage", 3000, 2284, "R0", "V12", "12")
    flag(lines, 3000, 2300, "+12"); flag(lines, 3000, 2380, "0")
    sym(lines, "voltage", 3000, 2484, "R0", "VEE", "-12")
    flag(lines, 3000, 2500, "-12"); flag(lines, 3000, 2580, "0")
    text(lines, 150, 120, "PCB SILKSCREEN MAP - Wildfire Guide (STM32F103VET6)")
    text(lines, 150, 150, "Right vertical headers: VREF / SDIO / I2S-SPI2 / SPI1 / I2C1-2-USART2-3. Top-left: 6路ADC (VR/3V3/C0-C5). Top: CAMERA. Bottom: JP8. Right-bottom: LCD. Left: JTAG/USB. Top-right: TF.")
    text(lines, 150, 180, "AD9910 on I2S/SPI2: B12=CS, B13=SCLK, B15=SDIO, C6=IO_UPDATE, C7=RESET, B8=PWR_DWN, 3V3/5V/GND. ZC_IN/ZC_DDS = I2C1/2-USART2/3 A2/A3.")
    text(lines, 150, 210, "Labels are the PCB net names printed beside the holes, not schematic IO1/CS/CE names. Camera/WiFi/SD/LCD/expansion not used.")
    text(lines, 150, 240, "Comparator IN- = 0 is behavior-level; real bias per 01A. Module OUT modeled 2 V peak; real 0.5 V peak needs x4 gain.")
    text(lines, 150, 2700, "Wiring sanity check (.tran); closed-loop DPLL model is the next sheet.")
    for i, d in enumerate([".lib req2_dds.lib", ".lib UniversalOpAmp2.lib",
                           ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90",
                           ".tran 0 0.2m 0 100n", ".options plotwinsize=0",
                           ".save V(SIG_IN) V(ZC_IN) V(DDS_OUT) V(ZC_DDS) V(Y)"]):
        text(lines, 150, 2730 + i*30, d, directive=True)
    p = OUT / "stm32_board_wiring.asc"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_png():
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(15, 19), dpi=180)
    ax.set_xlim(-520, 520); ax.set_ylim(700, -700); ax.axis("off")
    fig.patch.set_facecolor("#F7F8FA")
    ax.text(-500, -660, "野火指南者 STM32F103VET6 — PCB 丝印外置接口图", fontsize=20,
            fontweight="bold", color="#16222A", ha="left")
    ax.text(-500, -630, "右侧竖排 VREF / SDIO / I2S·SPI2 / SPI1 / I2C1·2-USART2·3；左上 6路ADC；顶部 CAMERA；底部 JP8；右下 LCD",
            fontsize=9.5, color="#4A5A66", ha="left")
    ax.add_patch(FancyBboxPatch((-440, -577), 880, 1154, boxstyle="round,pad=0.02,rounding_size=14",
                                linewidth=1.8, edgecolor="#16222A", facecolor="#FFFFFF"))
    ax.text(0, -50, "STM32F103VET6", fontsize=13, fontweight="bold", color="#16222A", ha="center")
    ax.text(0, -20, "WILDFIRE GUIDE", fontsize=8, color="#607D8B", ha="center")
    # gray blocks
    for x1, y1, x2, y2 in [(-430, -420, -330, -160), (-430, -120, -330, 80),
                            (200, -570, 350, -530), (-430, 350, -250, 540),
                            (150, 460, 410, 560)]:
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1, fc="#ECEFF1", ec="#B0BEC5", lw=1))
    for x, y, t in [(-380, -290, "J4\nJTAG"), (-380, -20, "USB\nCH340"),
                    (275, -550, "TF"), (-340, 445, "POWER\nKEYS/LED/BEEP"),
                    (280, 510, "LCD")]:
        ax.text(x, y, t, fontsize=7.8, color="#607D8B", ha="center", va="center")
    # onboard
    ax.add_patch(FancyBboxPatch((-220, 220), 440, 180, boxstyle="round,pad=0.02,rounding_size=10",
                                lw=1.2, ec="#6A1B9A", fc="#F8F2FB"))
    ax.text(0, 245, "ONBOARD", fontsize=9.5, fontweight="bold", color="#6A1B9A", ha="center")
    for a, b, y, left in [("KEY1", "PA0", 275, True), ("KEY2", "PC13", 310, True),
                          ("T-PAD", "PA1", 345, True), ("LED", "PB5", 275, False),
                          ("BEEP", "PA8", 310, False), ("USART1", "PA9/PA10", 345, False)]:
        if left:
            ax.text(-180, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(-110, y, b, fontsize=8, color="#37474F", ha="left")
        else:
            ax.text(40, y, a, fontsize=8, color="#4A148C", fontweight="bold", ha="left")
            ax.text(110, y, b, fontsize=8, color="#37474F", ha="left")
    # headers
    for key, title, x0, y0, cols, rows, step, orient, first, second, block in HEADERS:
        x1, y1, x2, y2 = block
        hot = key in ("spi2", "i2c")
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1,
                               fc="#F1F8F1" if hot else "#EEF3F6",
                               ec="#2E7D32" if hot else "#90A4AE", lw=1.4))
        cx, cy = (x1+x2)/2, y1-6
        if orient == "v":
            ax.text(cx + 32, cy, title, fontsize=8, fontweight="bold",
                    color="#1B5E20" if hot else "#37474F", ha="center", va="bottom",
                    rotation=90, rotation_mode="anchor")
        else:
            ax.text(cx, cy, title, fontsize=8.2, fontweight="bold",
                    color="#1B5E20" if hot else "#37474F", ha="center", va="bottom")
        if orient == "v":
            for r in range(rows):
                y = y0 + r*step
                for side, x, lab in (("left", x0, first[r]), ("right", x0+step, second[r])):
                    used = (side, r) in USED_HEADER.get(key, set())
                    c = "#2E7D32" if key == "spi2" else ("#1565C0" if key == "i2c" else "#546E7A")
                    ax.add_patch(Circle((x, y), 4.5, fc=c if used else "#FFF",
                                        ec=c if used else "#78909C", lw=0.9, zorder=4))
                    if side == "left":
                        ax.text(x-8, y, ("*" if used else "")+lab, fontsize=6.6,
                                color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#78909C"),
                                ha="right", va="center", fontweight="bold" if used else "normal", zorder=5)
                    else:
                        ax.text(x+8, y, ("*" if used else "")+lab, fontsize=6.6,
                                color="#1B5E20" if used and key == "spi2" else ("#0D47A1" if used else "#78909C"),
                                ha="left", va="center", fontweight="bold" if used else "normal", zorder=5)
        else:
            for c in range(cols):
                x = x0 + c*step
                for side, y, lab in (("top", y0, first[c]), ("bot", y0+step, second[c])):
                    ax.add_patch(Circle((x, y), 4.5, fc="#FFF", ec="#78909C", lw=0.9, zorder=4))
                    ax.text(x, y-7, lab, fontsize=6.6, color="#78909C", ha="center", va="bottom", zorder=5)
    # notes
    notes = [
        "右侧 5 个 JP 竖排，和 PCB 一致：VREF / SDIO / I2S·SPI2 / SPI1 / I2C1·2-USART2·3。",
        "脚名是 PCB 孔旁丝印：B12/B13/B15/C6/C7/B8/A2/A3/3V3/5V/GND，不是原理图的 IO1/CS/CE。",
        "AD9910：I2S·SPI2 的 B12=CS、B13=SCLK、B15=SDIO、C6=IO_UPDATE、C7=RESET、B8=PWR_DWN，3V3/5V/GND 同排针。",
        "输入捕获：I2C1·2-USART2·3 的 A2=ZC_IN、A3=ZC_DDS。6路ADC 的 VR/3V3/C0–C5 只保留位置。",
        "摄像头/WiFi/SD/LCD/JP8 不用；3V3 来自板载 1117，模块电流实测，>300 mA 单独 3.3 V LDO。",
    ]
    for i, n in enumerate(notes):
        ax.text(60, 1540 + i*24, n, fontsize=8.0, color="#37474F", ha="left")
    ax.text(60, 1690, "依据：野火_指南者原理图_2021-3-31-01.pdf 第5页 + 尺寸图/F103-指南者-尺寸图.jpg PCB 丝印",
            fontsize=7.6, color="#78909C", ha="left")
    p = RESULTS / "stm32_board_pinmap.png"
    fig.savefig(p, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main():
    print(write_asy()); print(write_lib()); print(write_asc()); print(write_png())


if __name__ == "__main__":
    main()
