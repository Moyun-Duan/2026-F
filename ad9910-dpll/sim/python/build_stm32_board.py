"""Build the Wildfire Guide (STM32F103VET6) board-level LTspice package.

The symbol is deliberately board-level, not the bare LQFP-100: the user owns
the Wildfire Guide board and wires the AD9910 module to its headers.  Pin
names follow the official schematic (2021-03-31) and the IO allocation table.

Run:
    "D:/Anaconda/python.exe" build_stm32_board.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ltspice" / "req2_dds"
SRC = ROOT / "ltspice" / "req1_real_chain"
RESULTS = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)
RESULTS.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Pin table.  y is the local symbol coordinate (positive down in LTspice).
# order = SpiceOrder; name = subcircuit pin name; label = text in the symbol.
# ---------------------------------------------------------------------------
LEFT = [
    ("5V", "5V", "5V", 240, "power"),
    ("3V3", "3V3", "3V3", 200, "power"),
    ("GND", "GND", "GND", 160, "power"),
    ("PA0_KEY1", "PA0", "KEY1", 120, "key"),
    ("PA1_TPAD", "PA1", "TPAD", 80, "key"),
    ("PA2_ZC_IN", "PA2", "ZC_IN", 40, "in"),
    ("PA3_ZC_DDS", "PA3", "ZC_DDS", 0, "in"),
    ("PA4_DAC1", "PA4", "DAC1", -40, "io"),
    ("PA8_BEEP", "PA8", "BEEP", -80, "io"),
    ("PA9_USART1_TX", "PA9", "TX", -120, "uart"),
    ("PA10_USART1_RX", "PA10", "RX", -160, "uart"),
    ("PC13_KEY2", "PC13", "KEY2", -200, "key"),
]
RIGHT = [
    ("PB13_SPI2_SCK", "PB13", "SCK", 240, "spi"),
    ("PB15_SPI2_MOSI", "PB15", "MOSI", 200, "spi"),
    ("PB14_SPI2_MISO", "PB14", "MISO", 160, "spi"),
    ("PB12_SPI2_CS", "PB12", "CS", 120, "spi"),
    ("PC2_IO_UPDATE", "PC2", "IO_UPD", 80, "ctrl"),
    ("PC3_DDS_RESET", "PC3", "RST", 40, "ctrl"),
    ("PC4_PWR_DWN", "PC4", "PWR_DN", 0, "ctrl"),
    ("PB5_LED_R", "PB5", "LED", -40, "io"),
    ("PC5_MODE0", "PC5", "M0", -80, "mode"),
    ("PC6_MODE1", "PC6", "M1", -120, "mode"),
    ("GND2", "GND", "GND", -160, "power"),
]
PINS = [(name, label, y, group, -192) for name, _short, label, y, group in LEFT]
PINS += [(name, label, y, group, 192) for name, _short, label, y, group in RIGHT]


def write_board_asy() -> Path:
    path = OUT / "STM32F103VET6_BOARD.asy"
    lines = [
        "Version 4",
        "SymbolType CELL",
        "RECTANGLE Normal -160 -280 160 280",
    ]
    for _name, _label, y, _group, x in PINS:
        if x < 0:
            lines.append(f"LINE Normal -160 {y} -192 {y}")
        else:
            lines.append(f"LINE Normal 160 {y} 192 {y}")
    for order, (name, _label, y, _group, x) in enumerate(PINS, start=1):
        lines += [
            f"PIN {x} {y} NONE 0",
            f"PINATTR PinName {name}",
            f"PINATTR SpiceOrder {order}",
        ]
    lines += [
        "SYMATTR Prefix X",
        "SYMATTR SpiceModel STM32F103VET6_BOARD",
        "SYMATTR Description Wildfire Guide STM32F103VET6 board-level symbol",
        "TEXT 0 -310 Center 2 WILDFIRE GUIDE  (STM32F103VET6)",
        "TEXT 0 310 Center 2 board-level LTspice symbol - AD9910 / digital PLL",
    ]
    for order, (_name, label, y, _group, x) in enumerate(PINS, start=1):
        if x < 0:
            lines.append(f"TEXT -150 {y + 14} Left 2 {order} {label}")
        else:
            lines.append(f"TEXT 150 {y + 14} Right 2 {order} {label}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def write_lib() -> Path:
    path = OUT / "req2_dds.lib"
    pins = " ".join(name.lower() for name, _l, _y, _g, _x in PINS)
    lines = [
        "* 2026F requirement 2-4: Wildfire Guide + AD9910 digital PLL",
        "* Board symbol pin order follows STM32F103VET6_BOARD.asy SpiceOrder 1..23.",
        "",
        ".subckt STM32F103VET6_BOARD " + pins,
        "V33 3V3 gnd 3.3",
        "R5V 5V gnd 1G",
        "RKEY1 pa0_key1 gnd 1G",
        "RTPAD pa1_tpad gnd 1G",
        "RZCIN pa2_zc_in gnd 1G",
        "RZCDDS pa3_zc_dds gnd 1G",
        "RDAC pa4_dac1 gnd 1G",
        "RBEEP pa8_beep gnd 1G",
        "RTX pa9_tx gnd 1G",
        "RRX pa10_rx gnd 1G",
        "RKEY2 pc13_key2 gnd 1G",
        "RSCK pb13_sck gnd 1G",
        "RMOSI pb15_mosi gnd 1G",
        "RMISO pb14_miso gnd 1G",
        "RCS pb12_cs gnd 1G",
        "RIOUPD pc2_ioupd gnd 1G",
        "RRST pc3_reset gnd 1G",
        "RPWRDN pc4_pwrdn gnd 1G",
        "RLED pb5_led gnd 1G",
        "RMODE0 pc5_mode0 gnd 1G",
        "RMODE1 pc6_mode1 gnd 1G",
        "RGND gnd2 gnd 0.01",
        ".ends",
        "",
        "* AD9910 module, 2x5 header.  1=VCC3V3 2=GND 3=SCLK 4=SDIO 5=CS",
        "* 6=IO_UPDATE 7=RESET 8=PWR_DWN 9=OUT 10=GND",
        ".subckt AD9910_MOD vcc3v3 gnd1 sclk sdio cs ioupdate reset pwr_down out gnd2",
        "B1 out 0 V={A_DDS}*sin(2*pi*{F_DDS}*time+{PHI_DDS}*pi/180)",
        "R1 sclk 0 100k",
        "R2 sdio 0 100k",
        "R3 cs 0 100k",
        "R4 ioupdate 0 100k",
        "R5 reset 0 100k",
        "R6 pwr_down 0 100k",
        "R7 gnd2 0 1",
        ".ends",
        "",
        "* OPA5 pin order: 1=OUT, 2=V-, 3=IN+, 4=IN-, 5=V+",
        ".subckt OPA5 out vminus inplus inminus vplus",
        "X1 inplus inminus vplus vminus out level2",
        ".ends",
        "",
        "* CMP6 = TLV3501 SOT-23-6: 1=-IN, 2=V-, 3=+IN, 4=V+, 5=OUT, 6=SHDN",
        ".subckt CMP6 out vminus inplus inminus vplus shdn",
        "B1 out 0 V=0.5*V(vplus)*(1+tanh(1000*(V(inplus)-V(inminus))))",
        ".ends",
        "",
        "* Phase-domain digital PLL model of the STM32 firmware.",
        "* phi_ref/phi_dds in radians; ftw in Hz; pow in radians; asf 0..1.",
        "* Type-2 loop: wn and zeta are set by KP/KI in the schematic.",
        ".subckt STM32_DPLL phi_ref phi_dds phase_cmd asf_cmd ftw pow asf gnd",
        ".param F_REF=20.1k KP=1414 KI=6.283e6 KPP=0",
        "B_err err gnd V=V(phi_ref)-V(phi_dds)",
        "B_int integ gnd V=idt(V(err))",
        "B_ftw ftw gnd V={F_REF}+{KP}*V(err)+{KI}*V(integ)",
        "B_pow pow gnd V=V(phase_cmd)+{KPP}*V(err)",
        "B_asf asf gnd V=V(asf_cmd)",
        ".ends",
        "",
        "* Behavioral AD9910 NCO: ideal 32-bit FTW / 16-bit POW / 14-bit ASF.",
        ".subckt AD9910_NCO ftw pow asf phase out gnd",
        ".param A_FULL=2",
        "B_ph phase gnd V=idt(2*pi*V(ftw))",
        "B_out out gnd V={A_FULL}*V(asf)*sin(V(phase)+V(pow))",
        ".ends",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def copy_symbols() -> None:
    for name in ("OPA5.asy", "CMP6.asy", "AD9910_MOD.asy"):
        shutil.copyfile(SRC / name, OUT / name)


def sym(lines: list[str], kind: str, x: int, y: int, orient: str, inst: str,
        value: str | None = None, hide_value: bool = False) -> None:
    lines.append(f"SYMBOL {kind} {x} {y} {orient}")
    lines.append(f"SYMATTR InstName {inst}")
    if value is not None:
        lines.append(f"SYMATTR Value {value}")
    if hide_value:
        lines.append("WINDOW 3 24 96 Invisible 2")


def flag(lines: list[str], x: int, y: int, net: str) -> None:
    lines.append(f"FLAG {x} {y} {net}")


def wire(lines: list[str], *coords: int) -> None:
    lines.append("WIRE " + " ".join(str(c) for c in coords))


def text(lines: list[str], x: int, y: int, body: str, directive: bool = False) -> None:
    lines.append(f"TEXT {x} {y} Left 2 {'!' if directive else ';'}{body}")


def write_wiring_asc() -> Path:
    lines = ["Version 4", "SHEET 1 3000 2100"]
    # Board U1 at (700,800).  Absolute pin = (700 +/- 192, 800 + y).
    sym(lines, "STM32F103VET6_BOARD", 700, 800, "R0", "U1", hide_value=True)
    for order, (name, _label, y, _group, x) in enumerate(PINS, start=1):
        # net names for the board pins
        net = {
            "5V": "+5V", "3V3": "3V3", "GND": "0", "GND2": "0",
            "PA0_KEY1": "KEY1", "PA1_TPAD": "TPAD",
            "PA2_ZC_IN": "ZC_IN", "PA3_ZC_DDS": "ZC_DDS",
            "PA4_DAC1": "DAC1", "PA8_BEEP": "BEEP",
            "PA9_USART1_TX": "UART_TX", "PA10_USART1_RX": "UART_RX",
            "PC13_KEY2": "KEY2",
            "PB13_SPI2_SCK": "SCK", "PB15_SPI2_MOSI": "SDIO",
            "PB14_SPI2_MISO": "MISO", "PB12_SPI2_CS": "CS",
            "PC2_IO_UPDATE": "IO_UPD", "PC3_DDS_RESET": "DDS_RST",
            "PC4_PWR_DWN": "PWR_DWN", "PB5_LED_R": "LED",
            "PC5_MODE0": "MODE0", "PC6_MODE1": "MODE1",
        }[name]
        flag(lines, 700 + x, 800 + y, net)

    # AD9910 module J2 at (1600,800).
    sym(lines, "AD9910_MOD", 1600, 800, "R0", "J2", hide_value=True)
    mod = {
        "VCC3V3": (1408, 1010, "3V3"), "GND": (1408, 950, "0"),
        "SCLK": (1408, 890, "SCK"), "SDIO": (1408, 830, "SDIO"),
        "CS": (1408, 770, "CS"), "IO_UPDATE": (1408, 710, "IO_UPD"),
        "RESET": (1408, 650, "DDS_RST"), "PWR_DWN": (1408, 590, "PWR_DWN"),
        "OUT": (1792, 860, "DDS_OUT"), "GND2": (1792, 740, "0"),
    }
    for x, y, net in mod.values():
        flag(lines, x, y, net)

    # Input comparator U5 at (350,1400).
    sym(lines, "CMP6", 350, 1400, "R0", "U5", hide_value=True)
    flag(lines, 238, 1432, "SIG_IN")
    flag(lines, 238, 1368, "0")
    flag(lines, 350, 1288, "+5V")
    flag(lines, 350, 1512, "0")
    flag(lines, 398, 1512, "0")
    wire(lines, 462, 1400, 500, 1400)
    sym(lines, "res", 596, 1384, "R90", "R14", "10k")
    wire(lines, 580, 1400, 650, 1400)
    sym(lines, "res", 634, 1384, "R0", "R20", "20k")
    flag(lines, 650, 1400, "ZC_IN")
    flag(lines, 650, 1480, "0")

    # DDS output comparator U6 at (1150,1400).
    sym(lines, "CMP6", 1150, 1400, "R0", "U6", hide_value=True)
    flag(lines, 1038, 1432, "DDS_OUT")
    flag(lines, 1038, 1368, "0")
    flag(lines, 1150, 1288, "+5V")
    flag(lines, 1150, 1512, "0")
    flag(lines, 1198, 1512, "0")
    wire(lines, 1262, 1400, 1300, 1400)
    sym(lines, "res", 1396, 1384, "R90", "R15", "10k")
    wire(lines, 1380, 1400, 1450, 1400)
    sym(lines, "res", 1434, 1384, "R0", "R21", "20k")
    flag(lines, 1450, 1400, "ZC_DDS")
    flag(lines, 1450, 1480, "0")

    # Output buffer U7 at (2200,900), unity gain.
    sym(lines, "OPA5", 2200, 900, "R0", "U7", hide_value=True)
    flag(lines, 2088, 932, "DDS_OUT")
    wire(lines, 2312, 900, 2312, 840)
    wire(lines, 2312, 840, 2088, 840)
    wire(lines, 2088, 840, 2088, 868)
    flag(lines, 2200, 788, "+12")
    flag(lines, 2200, 1012, "-12")
    wire(lines, 2312, 900, 2400, 900)
    sym(lines, "res", 2496, 884, "R90", "R_V2", "50")
    flag(lines, 2480, 900, "Y")

    # Sources.
    sym(lines, "voltage", 150, 1384, "R0", "V1", "SINE(0 2 20.1k 0 0 0)")
    flag(lines, 150, 1400, "SIG_IN")
    flag(lines, 150, 1480, "0")
    sym(lines, "voltage", 2650, 1184, "R0", "V5", "5")
    flag(lines, 2650, 1200, "+5V")
    flag(lines, 2650, 1280, "0")
    sym(lines, "voltage", 2650, 1384, "R0", "V12", "12")
    flag(lines, 2650, 1400, "+12")
    flag(lines, 2650, 1480, "0")
    sym(lines, "voltage", 2650, 1584, "R0", "VEE", "-12")
    flag(lines, 2650, 1600, "-12")
    flag(lines, 2650, 1680, "0")

    text(lines, 200, 160, "REAL BOARD WIRING - Wildfire Guide (STM32F103VET6) + AD9910 module")
    text(lines, 200, 190, "Camera not used: PA2/PA3, PB12-PB15, PC2-PC6. PC1=pot, PB6/PB7=EEPROM, PA5-PA7/PC0=SPI flash.")
    text(lines, 200, 220, "SPI2: PB13 SCK, PB15 MOSI, PB12 CS; control: PC2 IO_UPDATE, PC3 RESET, PC4 PWR_DWN.")
    text(lines, 200, 250, "ZC_IN=PA2/TIM2_CH3, ZC_DDS=PA3/TIM2_CH4; 10k/20k divider to 3.3 V.")
    text(lines, 2000, 160, "3V3 from board 1117; check AD9910 module current (5 V/1 A adapter recommended).")
    text(lines, 2000, 190, "Analog: TLV3501 +5 V, OPA192 +/-12 V.  Module OUT is modeled as 2 V peak here.")
    text(lines, 2000, 220, "For the real 0.5 V peak module, add a x4 gain stage before J3.")
    text(lines, 200, 1800, "Simulation is a wiring sanity check (.tran); the closed-loop DPLL model is in the next sheet.")
    text(lines, 200, 1830, ".lib req2_dds.lib", directive=True)
    text(lines, 200, 1860, ".lib UniversalOpAmp2.lib", directive=True)
    text(lines, 200, 1890, ".param A_DDS=2 F_DDS=20.1k PHI_DDS=90", directive=True)
    text(lines, 200, 1920, ".tran 0 0.2m 0 100n", directive=True)
    text(lines, 200, 1950, ".options plotwinsize=0", directive=True)
    text(lines, 200, 1980, ".save V(SIG_IN) V(ZC_IN) V(DDS_OUT) V(ZC_DDS) V(Y)", directive=True)
    path = OUT / "stm32_board_wiring.asc"
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def write_pinmap_png() -> Path:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(16, 11), dpi=180)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 11)
    ax.axis("off")
    fig.patch.set_facecolor("#F7F8FA")

    ax.text(0.4, 10.35, "野火指南者 STM32F103VET6 — AD9910 / 数字 PLL 板级引脚图",
            fontsize=18, fontweight="bold", color="#16222A", ha="left")
    ax.text(0.4, 10.0, "板级封装块（非裸 LQFP-100）· 按官方原理图 2021-03-31 与 IO 分配表整理",
            fontsize=10.5, color="#4A5A66", ha="left")

    board = FancyBboxPatch((1.0, 1.15), 14.0, 8.35, boxstyle="round,pad=0.02,rounding_size=0.12",
                           linewidth=1.6, edgecolor="#16222A", facecolor="#FFFFFF")
    ax.add_patch(board)
    ax.text(8.0, 9.18, "WILDFIRE GUIDE  /  STM32F103VET6", fontsize=15,
            fontweight="bold", color="#16222A", ha="center")
    ax.text(8.0, 8.92, "board-level symbol  ·  rev A  ·  2026-10-30", fontsize=9,
            color="#6B7B86", ha="center")

    colors = {
        "power": "#C62828", "key": "#6A1B9A", "in": "#1565C0",
        "io": "#546E7A", "uart": "#00838F", "spi": "#2E7D32",
        "ctrl": "#EF6C00", "mode": "#8E24AA",
    }
    left_y = [8.55, 8.18, 7.81, 7.44, 7.07, 6.70, 6.33, 5.96, 5.59, 5.22, 4.85, 4.48]
    right_y = [8.55, 8.18, 7.81, 7.44, 7.07, 6.70, 6.33, 5.96, 5.59, 5.22, 4.85]

    def draw_pin(x, y, label, group, side):
        c = colors[group]
        if side == "L":
            ax.plot([0.72, 1.0], [y, y], color=c, lw=2.2, solid_capstyle="round")
            ax.add_patch(Rectangle((0.62, y - 0.075), 0.10, 0.15, color=c))
            ax.text(1.10, y, label, fontsize=8.8, color="#16222A", va="center", ha="left")
        else:
            ax.plot([15.0, 15.28], [y, y], color=c, lw=2.2, solid_capstyle="round")
            ax.add_patch(Rectangle((15.28, y - 0.075), 0.10, 0.15, color=c))
            ax.text(14.90, y, label, fontsize=8.8, color="#16222A", va="center", ha="right")

    for y, (name, _short, _label, _yy, group) in zip(left_y, LEFT):
        draw_pin(0.72, y, name, group, "L")
    for y, (name, _short, _label, _yy, group) in zip(right_y, RIGHT):
        draw_pin(15.28, y, name, group, "R")

    # connector labels / module mapping in the middle
    ax.text(8.0, 7.95, "AD9910 2×5 模块", fontsize=11.5, fontweight="bold",
            color="#16222A", ha="center")
    mod_lines = [
        ("VCC3V3", "3V3"), ("GND", "GND"), ("SCLK", "PB13 / SPI2_SCK"),
        ("SDIO", "PB15 / SPI2_MOSI"), ("CS", "PB12 / SPI2_CS"),
        ("IO_UPDATE", "PC2"), ("RESET", "PC3"), ("PWR_DWN", "PC4"),
        ("OUT", "比较器 / 缓冲"), ("GND", "GND"),
    ]
    for i, (a, b) in enumerate(mod_lines):
        yy = 7.55 - i * 0.30
        ax.text(6.20, yy, a, fontsize=8.6, color="#2E7D32", ha="left", fontweight="bold")
        ax.text(7.65, yy, "← " + b, fontsize=8.6, color="#37474F", ha="left")

    # legend
    legend = [("power", "电源"), ("key", "按键"), ("in", "输入捕获"),
              ("spi", "SPI2"), ("ctrl", "DDS 控制"), ("io", "通用/状态"),
              ("uart", "串口"), ("mode", "4046 备用")]
    for i, (g, label) in enumerate(legend):
        xx = 1.15 + i * 1.55
        ax.add_patch(Rectangle((xx, 4.15), 0.12, 0.12, color=colors[g]))
        ax.text(xx + 0.18, 4.21, label, fontsize=8.0, color="#37474F", va="center")

    # conflict notes
    notes = [
        "摄像头不使用：PA2/PA3（RRST/OE）、PB12–PB15（C_D4–C_D7）、PC2–PC6（HS/VS/WRST/RCLK/SCL）让给 ZC/SPI2/控制。",
        "PC1 = 板载滑动变阻器；PB6/PB7 = EEPROM I2C；PA5–PA7/PC0 = W25Q64；PB8–PB11 = WiFi/摄像头；PC8–PC12/PD2 = SD 卡；PD/PE = LCD/FSMC。",
        "若必须用板载摄像头：SPI2 不可用，改 SPI1（PA5/PA6/PA7，与 W25Q64 共用，CS 用 PA4），输入捕获改 PB6/PB7（TIM4_CH1/CH2）。",
        "供电：3V3 来自板载 1117-3.3；AD9910 模块电流实测，>300 mA 时单独 3.3 V LDO；建议 5 V/1 A 适配器，不只用 USB。",
        "模拟：TLV3501 用 +5 V；OPA192 用 ±12 V；模块 OUT 0.5 V peak 时加 ×4 增益级。",
    ]
    ax.text(0.95, 3.55, "冲突与替代", fontsize=11, fontweight="bold", color="#B71C1C")
    for i, note in enumerate(notes):
        ax.text(0.95, 3.22 - i * 0.42, note, fontsize=8.2, color="#37474F", ha="left")

    ax.text(0.95, 0.62, "官方资料：野火F103指南者开发板IO分配表.xls / 野火_指南者原理图_2021-3-31-01.pdf",
            fontsize=8.0, color="#78909C")

    path = RESULTS / "stm32_board_pinmap.png"
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def main() -> None:
    copy_symbols()
    print(write_board_asy())
    print(write_lib())
    print(write_wiring_asc())
    print(write_pinmap_png())


if __name__ == "__main__":
    main()
