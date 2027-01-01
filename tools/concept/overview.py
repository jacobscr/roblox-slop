"""One sheet with all animals of a place: portraits, and a line-up to true scale in black next to the player.

python overview.py dunes   (places: see overview_order.py, without a name: meadow)
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ink import Drawing
from overview_order import PLACES, animals
from sheet import OUT, RARITY, make, person, png, text

PLACE = sys.argv[1] if len(sys.argv) > 1 else "meadow"
TITLE, FILE, _ = PLACES[PLACE]
ORDER = animals(PLACE)
W, TW, TH, TOP = 2400, 600, 560, 130
ROWS = -(-len(ORDER) // 4)
FULL = TOP + ROWS * TH + 470
LAST = {1: [(0, 2400)], 2: [(0, 1100), (1100, 1300)], 3: [(0, 600), (600, 800), (1400, 1000)], 4: [(0, 600), (600, 600), (1200, 600), (1800, 600)]}[len(ORDER) - 4 * (ROWS - 1)]
S = 2
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {FULL}" width="{W}" height="{FULL}"><defs>',
     f'<filter id="glowbig" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="{18 * S}"/></filter><filter id="glowsmall" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="{5 * S}"/></filter>',
     '<filter id="soft" x="-40%" y="-80%" width="180%" height="260%"><feGaussianBlur stdDeviation="9"/></filter></defs>',
     f'<rect width="{W}" height="{FULL}" fill="#e7e5dd"/>', text(50, 86, TITLE, 50, 700)]
line, widths = [], []
for i, n in enumerate(ORDER):
    m = importlib.import_module("species." + n)
    I = m.INFO
    a = make(m, "hero")
    # The last row shares the full width: legendary and mythic get more room.
    col, row = i % 4, i // 4
    x, y, w = col * TW, TOP + row * TH, TW
    if row == ROWS - 1:
        x, w = LAST[col]
    c = I["air"]
    o.append(f'<defs><radialGradient id="a{i}" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="{c[0]}"/><stop offset=".55" stop-color="{c[1]}"/><stop offset="1" stop-color="{c[2]}"/></radialGradient></defs><rect x="{x}" y="{y}" width="{w}" height="{TH}" fill="url(#a{i})"/>')
    v = dict(yaw=36, pitch=10, eye=14)
    v.update(I.get("hero", {}))
    p = Drawing(a, **v, scale=40, ss=1)
    s = min((w - 70) / (p.w - 52), (TH - 150) / (p.h - 52)) * 40
    d = Drawing(a, **v, scale=s, ss=S, night=I.get("night", 0), rim=float(bool(I.get("dark"))), line=0.9)
    gy = y + TH - 84
    o.append(f'<ellipse cx="{x + w / 2}" cy="{gy - 6}" rx="{d.w / S * .36:.0f}" ry="16" fill="#0c0d14" opacity=".5" filter="url(#soft)"/>')
    o.append(f'<g transform="translate({x + w / 2 - d.w / S / 2:.1f} {gy - d.h / S + 26 - (16 if I.get("float") else 0):.1f}) scale({1 / S})">{d.svg(n, ink="#0d0d12" if I.get("dark") else "#1b1a20")}</g>')
    o.append(f'<rect x="{x}" y="{y + TH - 58}" width="{w}" height="58" fill="#14151b" opacity=".82"/><rect x="{x}" y="{y + TH - 58}" width="10" height="58" fill="{RARITY[I["rarity"]]}"/>')
    o.append(text(x + 28, y + TH - 19, I["name"], 31, 700, "#f3efe2") + text(x + w - 20, y + TH - 20, I["rarity"], 23, 600, "#cfcab9", "end"))
    b = make(m, "rest")
    lo, hi = b.bounds()
    line.append((Drawing(b, yaw=90 if hi[2] - lo[2] > hi[0] - lo[0] else 0, scale=60, ss=3), I, hi - lo))
gy = FULL - 92
span = 4.2 + sum(max(v[0], v[2]) for _, _, v in line)
k = min(60, (W - 100 - 18 * (len(ORDER) + 1)) / span)      # never so large that the player reaches the headline
gap = (W - 100 - k * span) / (len(ORDER) + 1)
o.append(text(50, TOP + ROWS * TH + 52, "Umriss im gleichen Maßstab, links der Spieler mit 5 Studs", 27, 700) + f'<path d="M40 {gy}H{W - 40}" stroke="#77776e" stroke-width="3"/>')
x = 50 + 2.1 * k
o.append(person(x, gy, k, "#a9a89d"))
x += 2.1 * k + gap
for d, I, v in line:
    ww = max(v[0], v[2]) * k
    q = k / 60 / 3
    o.append(f'<g transform="translate({x - 78 * q:.1f} {gy - (d.h - 78) * q - I.get("float", 0) * k:.1f}) scale({q:.5f})">{d.black()}</g>' + text(x + ww / 2, gy + 36, I["name"], 20, 600, "#44453f", "middle"))
    x += ww + gap
o.append("</svg>")
f = os.path.join(OUT, FILE)
open(f + ".svg", "w").write("".join(o))
png(f + ".svg", f + ".png", W, FULL)
