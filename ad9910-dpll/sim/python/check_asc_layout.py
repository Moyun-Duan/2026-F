"""Geometric self-check for the generated real-chip ASC."""

from __future__ import annotations

import sys
from pathlib import Path

ASC = Path(__file__).resolve().parents[1] / "ltspice" / "req2_pll_chip" / "req2_pll_chip.asc"
LTSPICE_SYM = Path(r"C:/Users/李东城/AppData/Local/LTspice/lib/sym")

# body half-sizes (w/2, h/2) for symbols drawn as boxes
BOX = {
    "OPA5": (80, 100), "CMP6": (80, 100), "CD4046": (120, 220),
    "74HC74": (120, 200), "74HC86": (120, 220), "ADG1409": (120, 180),
    "MCP41010": (100, 110), "CONN_2": (50, 80), "CONN_2_L": (50, 80),
    "CONN_5": (50, 160), "CONN_5S": (50, 160),
}

wires: list[tuple[int, int, int, int]] = []
flags: list[tuple[int, int, str]] = []
texts: list[tuple[int, int, str]] = []
symbols: list[tuple] = []  # kind,x,y,orient,inst,value,hide_ref,hide_value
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
    elif p[0] == "FLAG":
        flags.append((int(p[1]), int(p[2]), p[3]))
    elif p[0] == "TEXT":
        size = int(p[4]) if len(p) > 4 else 2
        body = " ".join(p[5:]) if len(p) > 5 else ""
        texts.append((int(p[1]), int(p[2]), body.lstrip("!;"), size))
    elif p[0] == "SYMBOL":
        if cur:
            symbols.append((cur["kind"], int(cur["x"]), int(cur["y"]), cur["orient"], cur["inst"], cur["value"], cur["hide_ref"], cur["hide_value"]))
        cur = {"kind": p[1], "x": p[2], "y": p[3], "orient": p[4], "inst": "", "value": "", "hide_ref": False, "hide_value": False}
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
    symbols.append((cur["kind"], int(cur["x"]), int(cur["y"]), cur["orient"], cur["inst"], cur["value"], cur["hide_ref"], cur["hide_value"]))

def load_offsets(kind: str):
    for folder in (ASC.parent, LTSPICE_SYM):
        f = folder / f"{kind}.asy"
        if not f.exists():
            continue
        pins = []
        name = ""
        pending = None
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            q = line.split()
            if not q:
                continue
            if q[0] == "PIN":
                if pending is not None and name:
                    pins.append((name, pending[0], pending[1]))
                pending = (int(q[1]), int(q[2]))
                name = ""
            elif q[0] == "PINATTR" and q[1] == "PinName":
                name = q[2]
        if pending is not None and name:
            pins.append((name, pending[0], pending[1]))
        return pins
    return []


def xform(dx: int, dy: int, orient: str):
    if orient == "R90":
        return -dy, dx
    if orient == "R180":
        return -dx, -dy
    if orient == "R270":
        return dy, -dx
    if orient == "M0":
        return -dx, dy
    if orient == "M90":
        return -dy, -dx
    if orient == "M180":
        return dx, -dy
    if orient == "M270":
        return dy, dx
    return dx, dy


off_cache = {}
pin_list = []
for kind, x, y, orient, inst, _value, _hr, _hv in symbols:
    if kind not in off_cache:
        off_cache[kind] = load_offsets(kind)
    for name, dx, dy in off_cache[kind]:
        tx, ty = xform(dx, dy, orient)
        pin_list.append((inst, name, x + tx, y + ty))
pin_points = {(x, y) for _, _, x, y in pin_list}
flag_points = {(x, y) for x, y, _ in flags}
endpoints: dict[tuple[int, int], int] = {}
for x1, y1, x2, y2 in wires:
    for pt in ((x1, y1), (x2, y2)):
        endpoints[pt] = endpoints.get(pt, 0) + 1


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on_seg(p, a, b):
    return cross(a, b, p) == 0 and min(a[0], b[0]) - 1e-9 <= p[0] <= max(a[0], b[0]) + 1e-9 and min(a[1], b[1]) - 1e-9 <= p[1] <= max(a[1], b[1]) + 1e-9


def seg_cross(s1, s2):
    a, b = (s1[0], s1[1]), (s1[2], s1[3])
    c, d = (s2[0], s2[1]), (s2[2], s2[3])
    r = cross(a, b, c)
    s = cross(a, b, d)
    t = cross(c, d, a)
    u = cross(c, d, b)
    if r == 0 and s == 0:
        # collinear: overlap?
        pts = [p for p in (a, b, c, d) if on_seg(p, a, b) and on_seg(p, c, d)]
        if len(pts) >= 2:
            pts = sorted(set(pts))
            if len(pts) >= 2 and (pts[0] != pts[-1]):
                return ("overlap", pts[0], pts[-1])
        return None
    if ((r > 0) != (s > 0)) and ((t > 0) != (u > 0)):
        den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
        if den == 0:
            return None
        tt = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
        uu = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
        if 1e-6 < tt < 1 - 1e-6 and 1e-6 < uu < 1 - 1e-6:
            return ("cross", round(a[0] + tt * (b[0] - a[0]), 3), round(a[1] + tt * (b[1] - a[1]), 3))
    return None


crossings = []
t_junctions = set()
overlaps = []
for i in range(len(wires)):
    for j in range(i + 1, len(wires)):
        s1, s2 = wires[i], wires[j]
        # endpoints of one on the interior of the other -> T
        for p in ((s1[0], s1[1]), (s1[2], s1[3])):
            if on_seg(p, (s2[0], s2[1]), (s2[2], s2[3])) and p not in ((s2[0], s2[1]), (s2[2], s2[3])):
                t_junctions.add(p)
        for p in ((s2[0], s2[1]), (s2[2], s2[3])):
            if on_seg(p, (s1[0], s1[1]), (s1[2], s1[3])) and p not in ((s1[0], s1[1]), (s1[2], s1[3])):
                t_junctions.add(p)
        hit = seg_cross(s1, s2)
        if not hit:
            continue
        if hit[0] == "overlap":
            overlaps.append((s1, s2, hit[1], hit[2]))
        elif hit[0] == "cross":
            crossings.append((s1, s2, hit[1], hit[2]))

# dangling endpoints
dangling = []
for pt, n in endpoints.items():
    if pt in pin_points or pt in flag_points or n >= 2:
        continue
    connected = False
    x, y = pt
    for s in wires:
        a = (s[0], s[1]); b = (s[2], s[3])
        if pt in (a, b):
            continue
        if on_seg(pt, a, b):
            connected = True
            break
    if not connected:
        dangling.append(pt)

# pin coverage
missing_pins = []
for inst, name, x, y in pin_list:
    pt = (x, y)
    if pt in endpoints or pt in flag_points:
        continue
    # wire interior through pin also counts (T at pin)
    if any(on_seg(pt, (s[0], s[1]), (s[2], s[3])) for s in wires):
        continue
    missing_pins.append((inst, name, x, y))

# body intrusion and flag/text inside body
body_bad = []
flags_bad = []
texts_bad = []
for kind, x, y, orient, inst, _value, _hr, _hv in symbols:
    if kind not in BOX:
        continue
    hw, hh = BOX[kind]
    x0, x1 = x - hw, x + hw
    y0, y1 = y - hh, y + hh
    for s in wires:
        a = (s[0], s[1]); b = (s[2], s[3])
        # sample interior
        n = max(2, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) // 4))
        inside = False
        for k in range(1, n):
            px = a[0] + (b[0] - a[0]) * k / n
            py = a[1] + (b[1] - a[1]) * k / n
            if x0 + 2 < px < x1 - 2 and y0 + 2 < py < y1 - 2:
                inside = True
                break
        if inside:
            body_bad.append((inst, s))
    for fx, fy, net in flags:
        if x0 + 2 < fx < x1 - 2 and y0 + 2 < fy < y1 - 2:
            flags_bad.append((inst, net, fx, fy))
    for tx, ty, body, _sz in texts:
        if x0 + 2 < tx < x1 - 2 and y0 + 2 < ty < y1 - 2:
            texts_bad.append((inst, body, tx, ty))

print(f"wires={len(wires)} symbols={len(symbols)} pins={len(pin_list)} flags={len(flags)}")
print(f"interior crossings={len(crossings)}")
for c in crossings[:20]:
    print("  CROSS", c[2], c[3], c[0], c[1])
print(f"T junctions={len(t_junctions)}: {sorted(t_junctions)[:30]}")
print(f"collinear overlaps={len(overlaps)}")
for o in overlaps[:10]:
    print("  OVERLAP", o)
print(f"dangling endpoints={len(dangling)}: {dangling[:20]}")
print(f"missing pin connections={len(missing_pins)}")
for m in missing_pins[:30]:
    print("  PIN", m)
print(f"wires through symbol bodies={len(body_bad)}")
for b in body_bad[:20]:
    print("  BODY", b)
print(f"flags inside bodies={len(flags_bad)}")
for f in flags_bad[:20]:
    print("  FLAG", f)
print(f"texts inside bodies={len(texts_bad)}")
for t in texts_bad[:20]:
    print("  TEXT", t)

# flag text orientation and overlap (LTspice draws vertical-wire flags rotated)
def flag_dirs(fx, fy):
    dirs = set()
    for s in wires:
        if on_seg((fx, fy), (s[0], s[1]), (s[2], s[3])):
            dx = abs(s[2] - s[0]); dy = abs(s[3] - s[1])
            if dx > 0 and dy == 0:
                dirs.add("H")
            elif dy > 0 and dx == 0:
                dirs.add("V")
    return dirs

vertical_flags = []
at_pin_flags = []
flag_boxes = []
for fx, fy, net in flags:
    if net == "0":
        continue
    dirs = flag_dirs(fx, fy)
    if dirs == {"V"}:
        vertical_flags.append((net, fx, fy))
    elif not dirs:
        at_pin_flags.append((net, fx, fy))
    w = 8 * len(net); h = 18
    if dirs == {"V"}:
        w, h = h, w
    flag_boxes.append((net, fx, fy, w, h))

flag_overlaps = []
for i in range(len(flag_boxes)):
    n1, x1, y1, w1, h1 = flag_boxes[i]
    for j in range(i + 1, len(flag_boxes)):
        n2, x2, y2, w2, h2 = flag_boxes[j]
        if abs(x1 - x2) * 2 < (w1 + w2) and abs(y1 - y2) * 2 < (h1 + h2):
            flag_overlaps.append((n1, n2, x1, y1, x2, y2))

print(f"vertical-wire flags={len(vertical_flags)}: {vertical_flags[:30]}")
orphan_flags = []
for fx, fy, net in flags:
    if net == "0":
        continue
    if not flag_dirs(fx, fy) and (fx, fy) not in pin_points:
        orphan_flags.append((net, fx, fy))
print(f"flags at pins (no wire)={len(at_pin_flags)}: {at_pin_flags[:30]}")
print(f"orphan flags={len(orphan_flags)}: {orphan_flags[:30]}")
print(f"flag text overlaps={len(flag_overlaps)}")
for o in flag_overlaps[:20]:
    print("  FLAGBOX", o)

# text vs text / text vs wire collisions
SYM_LABELS = {
    "OPA5": [("3 IN+", -70, 44, "left"), ("4 IN-", -70, -20, "left"),
             ("5 V+", -30, -80, "left"), ("2 V-", -30, 76, "left"),
             ("1 OUT", 74, 12, "right"), ("OPA192", 0, -50, "center")],
    "CMP6": [("3 IN+", -70, -20, "left"), ("1 IN-", -70, 44, "left"),
             ("4 V+", -30, -80, "left"), ("2 V-", -60, 84, "left"),
             ("5 OUT", 74, 12, "right"), ("6 SHDN", 25, 84, "left"),
             ("TLV3501", 0, -50, "center")],
}


def text_box(x, y, body, size=2, flag=False):
    if flag:
        w = 9 * len(body); h = 20
        return (x, y - h - 2, w, h)
    w = (8 if size >= 2 else 5) * len(body)
    h = 20 if size >= 2 else 12
    return (x, y - h, w, h)


def box_overlap(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return ax < bx + bw - 1 and bx < ax + aw - 1 and ay < by + bh - 1 and by < ay + ah - 1


def seg_box_overlap(s, box):
    x1, y1, x2, y2 = s
    bx, by, bw, bh = box
    n = max(2, int(max(abs(x2 - x1), abs(y2 - y1)) // 4))
    for k in range(n + 1):
        px = x1 + (x2 - x1) * k / n
        py = y1 + (y2 - y1) * k / n
        if bx + 1 < px < bx + bw - 1 and by + 1 < py < by + bh - 1:
            return True
    return False


text_boxes = []
for fx, fy, net in flags:
    if net != "0":
        text_boxes.append((f"FLAG {net}", text_box(fx, fy, net, flag=True)))
for tx, ty, body, sz in texts:
    if body:
        text_boxes.append((f"TEXT {body[:20]}", text_box(tx, ty, body, size=sz)))
for kind, x, y, orient, inst, _value, _hr, _hv in symbols:
    if kind in SYM_LABELS:
        for label, dx, dy, align in SYM_LABELS[kind]:
            w = 9 * len(label); h = 20
            if align == "right":
                bx = x + dx - w
            elif align == "center":
                bx = x + dx - w // 2
            else:
                bx = x + dx
            by = y + dy - h // 2
            text_boxes.append((f"{inst}:{label}", (bx, by, w, h)))

# passive ref/value text boxes (LTspice default placement approximation)
for kind, x, y, orient, inst, value, hr, hv in symbols:
    if kind not in ("res", "cap"):
        continue
    if kind == "res" and orient == "R0":
        items = [((x + 30, y + 48), inst, "left", hr), ((x + 30, y + 68), value, "left", hv)]
    elif kind == "res":
        items = [((x - 56, y - 4), inst, "center", hr), ((x - 56, y + 40), value, "center", hv)]
    elif orient == "R0":
        items = [((x + 40, y + 18), inst, "left", hr), ((x + 40, y + 50), value, "left", hv)]
    else:
        items = [((x - 32, y - 4), inst, "center", hr), ((x - 32, y + 40), value, "center", hv)]
    for (tx, ty), body, align, hidden in items:
        if hidden or not body:
            continue
        w = 8 * len(body); h = 20
        if align == "center":
            bx = tx - w // 2
        elif align == "right":
            bx = tx - w
        else:
            bx = tx
        text_boxes.append((f"{inst}:{body}", (bx, ty - h // 2, w, h)))

# chip names at symbol centre
for kind, x, y, orient, inst, value, hr, hv in symbols:
    if kind in ("CD4046", "74HC74", "74HC86", "ADG1409", "MCP41010"):
        name = {"CD4046": "CD4046", "74HC74": "74HC74", "74HC86": "74HC86",
                "ADG1409": "ADG1409", "MCP41010": "MCP41010"}[kind]
        w = 8 * len(name); h = 20
        text_boxes.append((f"{inst}:name", (x - w // 2, y - h // 2, w, h)))

text_text = []
for i in range(len(text_boxes)):
    n1, b1 = text_boxes[i]
    for j in range(i + 1, len(text_boxes)):
        n2, b2 = text_boxes[j]
        if box_overlap(b1, b2):
            text_text.append((n1, n2))

text_wire = []
for name, box in text_boxes:
    for s in wires:
        if seg_box_overlap(s, box):
            text_wire.append((name, s))
            break

print(f"text boxes={len(text_boxes)}")
print(f"text-text overlaps={len(text_text)}")
for t in text_text[:30]:
    print("  TT", t)
print(f"text-wire overlaps={len(text_wire)}")
for t in text_wire[:30]:
    print("  TW", t)
