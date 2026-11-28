"""Draw the real signal chain for 2026F requirement 1.

The schematic matches sim/ltspice/req1_real_chain/req1_real_chain.cir.
Output: sim/results/req1_real/req1_real_schematic.png / .svg
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

ACTIVE = "#1565C0"
INACTIVE = "#9E9E9E"
CONTROL = "#37474F"
TEXT = "#212121"
FILL_DDS = "#E3F2FD"
FILL_MCU = "#F5F5F5"
FILL_SCOPE = "#FAFAFA"

fig, ax = plt.subplots(figsize=(16, 9), dpi=200)
ax.set_xlim(-0.4, 17.6)
ax.set_ylim(-7.6, 3.6)
ax.set_aspect("equal")
ax.axis("off")
fig.patch.set_facecolor("white")


def wire(points, color=ACTIVE, lw=1.8, ls="-", z=2):
    xs, ys = zip(*points)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round", zorder=z)


def dot(x, y, color=ACTIVE):
    ax.add_patch(Circle((x, y), 0.06, facecolor=color, edgecolor=color, zorder=8))


def label(x, y, text, size=8, color=TEXT, ha="center", va="center", weight="normal"):
    ax.text(x, y, text, fontsize=size, color=color, ha=ha, va=va, fontweight=weight, zorder=10)


def ground(x, y, color=ACTIVE):
    wire([(x, y), (x, y - 0.14)], color=color, lw=1.4)
    ax.plot([x - 0.20, x + 0.20], [y - 0.14, y - 0.14], color=color, lw=1.4, zorder=4)
    ax.plot([x - 0.13, x + 0.13], [y - 0.22, y - 0.22], color=color, lw=1.4, zorder=4)
    ax.plot([x - 0.06, x + 0.06], [y - 0.30, y - 0.30], color=color, lw=1.4, zorder=4)


def resistor_h(x, y, text, color=ACTIVE):
    ax.add_patch(
        Rectangle((x - 0.42, y - 0.14), 0.84, 0.28, facecolor="white", edgecolor=color, lw=1.6, zorder=5)
    )
    label(x, y + 0.34, text, 7.5, color)


def resistor_v(x, y, text, color=ACTIVE, side="right"):
    ax.add_patch(
        Rectangle((x - 0.14, y - 0.42), 0.28, 0.84, facecolor="white", edgecolor=color, lw=1.6, zorder=5)
    )
    if side == "right":
        label(x + 0.30, y, text, 7.2, color, ha="left")
    else:
        label(x - 0.30, y, text, 7.2, color, ha="right")


def opamp(x, y, name, color=ACTIVE, feedback=True, name_y=None):
    tri = Polygon(
        [(x, y - 0.55), (x, y + 0.55), (x + 1.20, y)],
        closed=True,
        facecolor="white",
        edgecolor=color,
        lw=1.7,
        zorder=5,
    )
    ax.add_patch(tri)
    label(x + 0.22, y + 0.26, "+", 10, color)
    label(x + 0.22, y - 0.26, "-", 10, color)
    label(x + 0.60, name_y if name_y is not None else y + 1.10, name, 8, color)
    if feedback:
        wire(
            [(x + 1.20, y), (x + 1.20, y + 0.74), (x - 0.28, y + 0.74), (x - 0.28, y - 0.22), (x, y - 0.22)],
            color=color,
            lw=1.4,
        )
    return x + 1.20


def switch(x, y, text, closed=True, color=ACTIVE, text_y=None):
    wire([(x, y), (x + 0.14, y)], color=color, lw=1.8)
    wire([(x + 0.66, y), (x + 0.80, y)], color=color, lw=1.8)
    if closed:
        wire([(x + 0.14, y), (x + 0.66, y + 0.18)], color=color, lw=1.8)
    else:
        wire([(x + 0.14, y), (x + 0.52, y + 0.30)], color=color, lw=1.8)
    dot(x + 0.14, y, color)
    dot(x + 0.66, y, color)
    label(x + 0.40, text_y if text_y is not None else y + 0.52, text, 7.5, color)


def block(x, y, w, h, text, facecolor, edgecolor, textsize=8):
    ax.add_patch(
        Rectangle((x - w / 2, y - h / 2), w, h, facecolor=facecolor, edgecolor=edgecolor, lw=1.5, zorder=4)
    )
    label(x, y, text, textsize, TEXT)


def arrow(x1, y1, x2, y2, color=CONTROL, ls="--"):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="-|>",
            mutation_scale=10,
            color=color,
            lw=1.0,
            linestyle=ls,
            zorder=6,
        )
    )


# Title and legend
label(8.5, 3.25, "2026F 要求 1：真实信号链仿真原理图（行为级）", 13, TEXT, weight="bold")
label(
    8.5,
    2.92,
    "直通路径用于要求 1；AD9910 路径为要求 2–5 预留，本图按 MODE=0（S1 闭合、S2 断开）绘制",
    8.5,
    "#555555",
)

legend_x, legend_y = 13.7, 2.32
wire([(legend_x, legend_y), (legend_x + 0.7, legend_y)], ACTIVE, 2.2)
label(legend_x + 0.8, legend_y, "直通路径（实际使用）", 7.5, TEXT, ha="left")
wire([(legend_x, legend_y - 0.32), (legend_x + 0.7, legend_y - 0.32)], INACTIVE, 1.4, "--")
label(legend_x + 0.8, legend_y - 0.32, "AD9910 路径（待机）", 7.5, TEXT, ha="left")
wire([(legend_x, legend_y - 0.64), (legend_x + 0.7, legend_y - 0.64)], CONTROL, 1.0, "--")
label(legend_x + 0.8, legend_y - 0.64, "控制/测量", 7.5, TEXT, ha="left")

# ---------------------------------------------------------------------------
# Main direct-through path (y = 0)
# ---------------------------------------------------------------------------
ax.add_patch(Circle((0.9, 0.0), 0.34, facecolor="white", edgecolor=ACTIVE, lw=1.7, zorder=5))
ax.plot([0.72, 1.08], [0.10, 0.10], color=ACTIVE, lw=1.6, zorder=6)
ax.plot([0.76, 1.04], [-0.06, 0.26], color=ACTIVE, lw=1.6, zorder=6)
label(0.9, 0.72, "V1 信号源\n2 V peak / 1 kHz", 7.5, TEXT)
ground(0.9, -0.34, ACTIVE)

wire([(1.24, 0.0), (1.68, 0.0)])
resistor_h(2.10, 0.0, "R1 50 Ω")
wire([(2.52, 0.0), (3.30, 0.0)])
dot(3.30, 0.0)
label(3.30, 0.30, "X", 10, ACTIVE, weight="bold")

wire([(3.30, 0.0), (3.30, -1.00)], ACTIVE)
block(3.30, -1.55, 2.05, 0.95, "示波器 X 输入\n1 MΩ ∥ 15 pF\n0.5 V/div", FILL_SCOPE, ACTIVE, 7.2)
wire([(3.30, -2.03), (3.30, -2.30)], ACTIVE)
ground(3.30, -2.30, ACTIVE)

wire([(3.30, 0.0), (3.85, 0.0), (3.85, 0.22), (4.40, 0.22)], ACTIVE)
opamp(4.40, 0.0, "U1 输入缓冲\n单位增益")
wire([(5.60, 0.0), (6.20, 0.0)])
dot(6.20, 0.0)
label(6.20, 0.35, "BUF", 8, ACTIVE)

wire([(6.20, 0.0), (6.90, 0.0)])
switch(6.90, 0.0, "S1 直通\n闭合（MODE=0）", closed=True, color=ACTIVE, text_y=-0.58)
wire([(7.70, 0.0), (8.60, 0.0)])
dot(8.60, 0.0)
label(8.60, 0.30, "SEL", 8, ACTIVE)

wire([(8.60, 0.0), (9.00, 0.0), (9.00, -0.30)], ACTIVE)
resistor_v(9.00, -0.72, "R10\n1 MΩ", ACTIVE)
wire([(9.00, -1.14), (9.00, -1.30)], ACTIVE)
ground(9.00, -1.30, ACTIVE)

wire([(8.60, 0.0), (9.60, 0.0), (9.60, 0.22), (9.90, 0.22)], ACTIVE)
opamp(9.90, 0.0, "U3 输出缓冲\n单位增益")
wire([(11.10, 0.0), (11.55, 0.0)])
resistor_h(11.97, 0.0, "R11 50 Ω")
wire([(12.39, 0.0), (12.95, 0.0)])
dot(12.95, 0.0)
label(12.95, 0.30, "Y", 10, ACTIVE, weight="bold")

wire([(12.95, 0.0), (12.95, -1.00)], ACTIVE)
block(12.95, -1.55, 2.05, 0.95, "示波器 Y 输入\n1 MΩ ∥ 15 pF\n0.5 V/div", FILL_SCOPE, ACTIVE, 7.2)
wire([(12.95, -2.03), (12.95, -2.30)], ACTIVE)
ground(12.95, -2.30, ACTIVE)

# ---------------------------------------------------------------------------
# AD9910 path (y = -3.1, standby)
# ---------------------------------------------------------------------------
block(1.55, -3.10, 2.55, 1.40, "AD9910 DDS\n行为级模型\n0.5 V peak\nf、φ、ASF 由 MCU 设置", FILL_DDS, INACTIVE, 7.2)
wire([(2.83, -3.10), (3.45, -3.10)], INACTIVE, 1.4, "--")
block(4.55, -3.10, 2.15, 1.10, "R4 50 Ω\nR5 100 Ω + C2 1 nF\nR6 1 MΩ（RC 滤波）", "white", INACTIVE, 6.8)
wire([(5.63, -3.10), (5.95, -3.10), (5.95, -2.88), (6.20, -2.88)], INACTIVE, 1.4, "--")

opamp(6.20, -3.10, "U2 输出放大 ×4", INACTIVE, feedback=False, name_y=-1.55)
wire([(6.20, -3.32), (6.20, -3.62)], INACTIVE, 1.4, "--")
resistor_v(6.20, -4.02, "R7\n1 kΩ", INACTIVE, side="left")
wire([(6.20, -4.44), (6.20, -4.60)], INACTIVE, 1.4, "--")
ground(6.20, -4.60, INACTIVE)
wire([(6.20, -3.32), (6.20, -2.30), (7.40, -2.30), (7.40, -3.10)], INACTIVE, 1.2, "--")
resistor_h(6.90, -2.30, "R8 3 kΩ", INACTIVE)
wire([(7.40, -3.10), (7.90, -3.10)], INACTIVE, 1.4, "--")

switch(7.90, -3.10, "S2 DDS\n断开（MODE=0）", closed=False, color=INACTIVE, text_y=-3.78)
wire([(8.70, -3.10), (8.70, -0.30), (8.60, -0.30), (8.60, 0.0)], INACTIVE, 1.4, "--")

# ---------------------------------------------------------------------------
# Control blocks
# ---------------------------------------------------------------------------
block(5.20, -6.15, 2.45, 1.10, "STM32F103VE\n控制 / 测量\nBUF → 过零比较", FILL_MCU, CONTROL, 7.5)
arrow(4.50, -5.62, 2.10, -3.85, CONTROL, "--")
label(3.10, -4.80, "SPI：f、φ、ASF", 7.2, CONTROL)

block(8.70, -5.10, 1.15, 0.72, "MODE\n0 / 1", FILL_MCU, CONTROL, 7.2)
arrow(6.45, -5.85, 8.10, -5.10, CONTROL, "--")
label(7.30, -5.42, "MODE → S1 / S2", 7.0, CONTROL)

label(1.55, -4.25, "AD9910 模块：3.3 V\n运放：±12 V", 7.0, "#555555")

# Bottom note
label(
    8.5,
    -7.25,
    "说明：AD9910 用行为级正弦源等效；R4=50 Ω、R5/C2 为重建滤波、U2 增益 4 倍，使 0.5 V peak 达到 2 V peak。"
    "实际模块的时钟、滤波器和输出幅度以实测为准。",
    7.2,
    "#555555",
)

out_dir = Path(__file__).resolve().parents[1] / "results" / "req1_real"
out_dir.mkdir(parents=True, exist_ok=True)
fig.savefig(out_dir / "req1_real_schematic.png", bbox_inches="tight", facecolor="white")
fig.savefig(out_dir / "req1_real_schematic.svg", bbox_inches="tight", facecolor="white")
plt.close(fig)
print(out_dir / "req1_real_schematic.png")
