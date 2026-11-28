"""Render the generated ASC with passives, flags and symbol text.

This is a visual companion to check_asc_layout.py; it draws resistor/capacitor
bodies, ground symbols and the CMP6/OPA5 internal labels so label/orientation
defects are visible before opening LTspice.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

ASC = Path(__file__).resolve().parents[1] / "ltspice" / "req2_pll_chip" / "req2_pll_chip.asc"

OUT = Path(__file__).resolve().parents[1] / "results" / "req2_pll_chip_layout.png"

BOX = {
    "OPA5": (80, 100), "CMP6": (80, 100), "CD4046": (120, 220),
    "74HC74": (120, 200), "74HC86": (120, 220), "ADG1409": (120, 180),
    "MCP41010": (100, 110), "CONN_2": (50, 80), "CONN_2_L": (50, 80),
    "CONN_5": (50, 160), "CONN_5S": (50, 160),
}
LABEL = {
    "OPA5": "OPA192", "CMP6": "TLV3501", "CD4046": "CD4046",
    "74HC74": "74HC74", "74HC86": "74HC86", "ADG1409": "ADG1409",
    "MCP41010": "MCP41010", "CONN_2": "J", "CONN_2_L": "J",
    "CONN_5": "J", "CONN_5S": "J",
}
SYM_TEXT = {
    "OPA5": [("3 IN+", -70, 44, "left"), ("4 IN-", -70, -20, "left"),
             ("5 V+", -30, -80, "left"), ("2 V-", -30, 76, "left"),
             ("1 OUT", 74, 12, "right"), ("OPA192", 0, -50, "center")],
    "CMP6": [("3 IN+", -70, -20, "left"), ("1 IN-", -70, 44, "left"),
             ("4 V+", -30, -80, "left"), ("2 V-", -60, 84, "left"),
             ("5 OUT", 74, 12, "right"), ("6 SHDN", 25, 84, "left")],
}

wires, flags, texts, symbols, lines = [], [], [], [], []
cur: dict[str, object] = {}
try:
    _asc_text = ASC.read_text(encoding="utf-8")
except UnicodeDecodeError:
    _asc_text = ASC.read_text(encoding="latin-1")
for raw in _asc_text.splitlines():
    p = raw.split()
    if not p:
        continue
    if p[0] == "WIRE":
        wires.append(tuple(int(v) for v in p[1:5]))
    elif p[0] == "LINE" and len(p) >= 6 and p[1] == "Normal":
        lines.append(tuple(int(v) for v in p[2:6]))
    elif p[0] == "FLAG":
        flags.append((int(p[1]), int(p[2]), p[3]))
    elif p[0] == "TEXT":
        body = " ".join(p[5:]) if len(p) > 5 else ""
        texts.append((int(p[1]), int(p[2]), body.lstrip("!;")))
    elif p[0] == "SYMBOL":
        if cur:
            symbols.append(cur)
        cur = {"kind": p[1], "x": int(p[2]), "y": int(p[3]), "orient": p[4],
               "inst": "", "value": "", "hide_ref": False, "hide_value": False}
    elif p[0] == "SYMATTR":
        if p[1] == "InstName":
            cur["inst"] = p[2]
        elif p[1] == "Value":
            cur["value"] = " ".join(p[2:])
    elif p[0] == "WINDOW":
        if p[1] == "0" and "Invisible" in p:
            cur["hide_ref"] = True
        elif p[1] == "3" and "Invisible" in p:
            cur["hide_value"] = True
if cur:
    symbols.append(cur)



fig, ax = plt.subplots(figsize=(26, 18), dpi=170)
ax.set_xlim(0, 5300)
ax.set_ylim(3850, 0)
ax.set_aspect("equal")
ax.axis("off")
fig.patch.set_facecolor("white")

for x1, y1, x2, y2 in lines:
    ax.plot([x1, x2], [y1, y2], color="#90A4AE", lw=1.2, ls=(0, (6, 6)), zorder=1)
for x1, y1, x2, y2 in wires:
    ax.plot([x1, x2], [y1, y2], color="#1565C0", lw=1.2, solid_capstyle="round", zorder=2)


def dirs_at(x: int, y: int):
    d = set()
    for x1, y1, x2, y2 in wires:
        if min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2):
            dx, dy = abs(x2 - x1), abs(y2 - y1)
            if dx > 0 and dy == 0:
                d.add("H")
            elif dy > 0 and dx == 0:
                d.add("V")
    return d


def passive(sym):
    kind, x, y, orient = sym["kind"], int(sym["x"]), int(sym["y"]), sym["orient"]
    inst, value = sym["inst"], sym["value"]
    if kind == "res":
        if orient == "R0":
            ax.plot([x + 16, x + 16], [y + 16, y + 32], color="#1565C0", lw=1.2)
            ax.plot([x + 16, x + 16], [y + 80, y + 96], color="#1565C0", lw=1.2)
            ax.plot([x + 8, x + 24, x + 8, x + 24], [y + 32, y + 48, y + 64, y + 80],
                    color="#1565C0", lw=1.2)
            if not sym["hide_ref"]:
                ax.text(x + 30, y + 48, inst, fontsize=6.2, color="#212121", va="center")
            if not sym["hide_value"]:
                ax.text(x + 30, y + 68, value, fontsize=6.0, color="#212121", va="center")
        else:
            ax.plot([x - 96, x - 80], [y + 16, y + 16], color="#1565C0", lw=1.2)
            ax.plot([x - 32, x - 16], [y + 16, y + 16], color="#1565C0", lw=1.2)
            ax.plot([x - 80, x - 64, x - 48, x - 32], [y + 8, y + 24, y + 8, y + 24],
                    color="#1565C0", lw=1.2)
            if not sym["hide_ref"]:
                ax.text(x - 56, y - 4, inst, fontsize=6.2, color="#212121", ha="center", va="bottom")
            if not sym["hide_value"]:
                ax.text(x - 56, y + 40, value, fontsize=6.0, color="#212121", ha="center", va="top")
    elif kind == "cap":
        if orient == "R0":
            ax.plot([x + 16, x + 16], [y, y + 28], color="#1565C0", lw=1.2)
            ax.plot([x + 16, x + 16], [y + 36, y + 64], color="#1565C0", lw=1.2)
            ax.plot([x, x + 32], [y + 28, y + 28], color="#1565C0", lw=1.4)
            ax.plot([x, x + 32], [y + 36, y + 36], color="#1565C0", lw=1.4)
            if not sym["hide_ref"]:
                ax.text(x + 40, y + 18, inst, fontsize=6.2, color="#212121", va="center")
            if not sym["hide_value"]:
                ax.text(x + 40, y + 50, value, fontsize=6.0, color="#212121", va="center")
        else:
            ax.plot([x - 64, x - 40], [y + 16, y + 16], color="#1565C0", lw=1.2)
            ax.plot([x - 24, x], [y + 16, y + 16], color="#1565C0", lw=1.2)
            ax.plot([x - 40, x - 40], [y, y + 32], color="#1565C0", lw=1.4)
            ax.plot([x - 24, x - 24], [y, y + 32], color="#1565C0", lw=1.4)
            if not sym["hide_ref"]:
                ax.text(x - 32, y - 4, inst, fontsize=6.2, color="#212121", ha="center", va="bottom")
            if not sym["hide_value"]:
                ax.text(x - 32, y + 40, value, fontsize=6.0, color="#212121", ha="center", va="top")
    elif kind == "voltage":
        ax.add_patch(Circle((x, y + 48), 20, facecolor="white", edgecolor="#1565C0", lw=1.2, zorder=4))
        ax.plot([x, x], [y + 16, y + 28], color="#1565C0", lw=1.2)
        ax.plot([x, x], [y + 68, y + 96], color="#1565C0", lw=1.2)
        if not sym["hide_ref"]:
            ax.text(x + 26, y + 40, inst, fontsize=5.8, color="#212121")
        if not sym["hide_value"]:
            ax.text(x + 26, y + 60, value, fontsize=5.6, color="#212121")


for s in symbols:
    kind = s["kind"]
    if kind in ("res", "cap", "voltage"):
        passive(s)
    elif kind in BOX:
        x, y = int(s["x"]), int(s["y"])
        hw, hh = BOX[kind]
        ax.add_patch(Rectangle((x - hw, y - hh), 2 * hw, 2 * hh,
                               facecolor="#FFFDE7", edgecolor="#37474F", lw=1.4, zorder=3))
        if kind in SYM_TEXT:
            for label, dx, dy, ha in SYM_TEXT[kind]:
                ax.text(x + dx, y + dy, label, fontsize=5.8, color="#212121",
                        ha=ha, va="center", zorder=6)
        else:
            ax.text(x, y - hh + 16, f"{LABEL.get(kind, kind)} {s['inst']}",
                    fontsize=7.0, ha="center", va="top", color="#212121", zorder=6)

for x, y, net in flags:
    if net == "0":
        ax.plot([x, x], [y, y + 10], color="#1565C0", lw=1.1)
        ax.plot([x - 10, x + 10], [y + 10, y + 10], color="#1565C0", lw=1.2)
        ax.plot([x - 6, x + 6], [y + 15, y + 15], color="#1565C0", lw=1.2)
        ax.plot([x - 2, x + 2], [y + 20, y + 20], color="#1565C0", lw=1.2)
        continue
    d = dirs_at(x, y)
    rot = 90 if d == {"V"} else 0
    ax.text(x, y - 2, net, fontsize=5.4, color="#B71C1C", ha="left", va="bottom",
            rotation=rot, rotation_mode="anchor", zorder=7)

for x, y, body in texts:
    ax.text(x, y, body, fontsize=6.2, color="#424242", ha="left", va="bottom", zorder=7)

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print(OUT)
