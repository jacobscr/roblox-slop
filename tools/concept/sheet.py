"""Puts one animal on one sheet: front, side, back, a big angled view, black outlines, colours and the short profile."""
import importlib
import os
import subprocess
import sys
import textwrap

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ink
import cover
from ink import Drawing, hexa, lerp, rgb

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "../../docs/konzept-art"))
W, H, FULL = 2400, 1500, 1900   # H = height of the big picture
RARITY = {"gewöhnlich": "#7d8577", "ungewöhnlich": "#4f8a5b", "selten": "#3f74b5", "episch": "#8a55b8", "legendär": "#c98a1e", "mythisch": "#b23a2a"}
FONT = "font-family=\"Inter,'Open Sans','Carlito','DejaVu Sans',sans-serif\""
INK = "#22232a"


def text(x, y, s, size=24, weight=400, fill=INK, anchor="start", extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text x="{x:.0f}" y="{y:.0f}" {FONT} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'


def put(d, body, x, ground, feet):
    """Places a drawing so that its point `feet` stands at (x, ground)."""
    px, py = d.place(feet)
    k = 1 / d.ss
    return f'<g transform="translate({x - px * k:.1f} {ground - py * k:.1f}) scale({k:.5f})">{body}</g>'


def person(x, ground, s, fill):
    """Player figure, five studs tall, for size."""
    r = lambda a, b, w, h, q=0.12: f'<rect x="{x + a * s:.1f}" y="{ground - (b + h) * s:.1f}" width="{w * s:.1f}" height="{h * s:.1f}" rx="{q * s:.1f}"/>'
    return f'<g fill="{fill}">' + r(-0.98, 0, 0.94, 2) + r(0.04, 0, 0.94, 2) + r(-1, 2, 2, 2) + r(-2, 2, 0.94, 2) + r(1.06, 2, 0.94, 2) + r(-0.6, 4.05, 1.2, 1.1, 0.35) + "</g>"


def make(mod, pose):
    """The animal at the height given in INFO (measured standing still)."""
    lo, hi = mod.build("rest").bounds()
    axis, want = mod.INFO["fit"]
    return mod.build(pose).scaled(want / (hi - lo)[axis])


num = lambda x: ("%.1f" % x).replace(".", ",")


def sheet(ident, ss=3):
    mod = importlib.import_module("species." + ident)
    I = mod.INFO
    dark = I.get("dark", False)
    rest, hero = make(mod, "rest"), make(mod, "hero")
    lo, hi = rest.bounds()
    whole = hi - lo
    floats = I.get("float", 0.0)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {FULL}" width="{W}" height="{FULL}">',
         '<defs><filter id="glowbig" x="-60%%" y="-60%%" width="220%%" height="220%%"><feGaussianBlur stdDeviation="%d"/></filter>' % (26 * ss),
         '<filter id="glowsmall" x="-40%%" y="-40%%" width="180%%" height="180%%"><feGaussianBlur stdDeviation="%d"/></filter>' % (7 * ss),
         '<filter id="soft" x="-40%" y="-80%" width="180%" height="260%"><feGaussianBlur stdDeviation="16"/></filter>',
         '<radialGradient id="air" cx="46%%" cy="44%%" r="78%%"><stop offset="0" stop-color="%s"/><stop offset=".55" stop-color="%s"/><stop offset="1" stop-color="%s"/></radialGradient></defs>' % tuple(I["air"]),
         f'<rect width="{W}" height="{FULL}" fill="#e7e5dd"/>']
    # Big picture on the right.
    X0, HW = 1380, W - 1380
    o.append(f'<rect x="{X0}" width="{HW}" height="{H}" fill="url(#air)"/>')
    view = dict(yaw=36, pitch=10, eye=14, scale=300)
    view.update(I.get("hero", {}))
    probe = Drawing(hero, **{**view, "scale": 40}, ss=1)
    fit = min((HW - 110) / (probe.w - 52), (H - max(I.get("headroom", 330), (I.get("floor", 150) + 150 + (90 if floats else 0)) if I.get("mark") else 0)) / (probe.h - 52)) * 40
    view["scale"] = min(fit, I.get("maxscale", 9e9))
    d = Drawing(hero, **view, ss=ss, night=I.get("night", 0.0), line=1.25, rim=1.0 if dark else 0.0)
    gy = H - I.get("floor", 150)
    low = d.h / ss - 26 - 8  # lowest pixel of the animal
    px, _ = d.place((0, 0, 0))
    cx = X0 + HW / 2 - d.w / ss / 2 + I.get("shift", 0)
    lift = min(90, floats * view["scale"] * 0.5) if floats else 0
    hl, hh = hero.bounds()
    foot = np.array([(x, z) for p in hero.parts for x, z in p["mesh"].v[p["mesh"].v[:, 1] < (0.16 if not floats else 9e9)][::7][:, [0, 2]]])
    c, half = (foot.max(0) + foot.min(0)) / 2, (foot.max(0) - foot.min(0)) / 2 * (1.12 if not floats else 0.8)
    ring = [d.place((c[0] + half[0] * np.cos(t), min(0, hl[1]) * (0 if floats else 1), c[1] + half[1] * np.sin(t))) for t in np.linspace(0, 2 * np.pi, 40)]
    pts = " ".join(f"{cx + p[0] / ss:.0f},{gy - low + p[1] / ss:.0f}" for p in ring)
    if floats:
        o.append(f'<ellipse cx="{X0 + HW / 2}" cy="{gy}" rx="{d.w / ss * .30:.0f}" ry="26" fill="#08080d" opacity=".75" filter="url(#soft)"/>')
    else:
        o.append(f'<polygon points="{pts}" fill="#0c0d14" opacity="{.6 if dark else .5}" filter="url(#soft)"/>')
    o.append(f'<g transform="translate({cx:.1f} {gy - low - lift:.1f}) scale({1 / ss:.5f})">{d.svg("hero", ink="#0d0d12" if dark else "#1b1a20")}</g>')
    for m in hero.motes:
        p = d.place(m[0])
        x, y, r = cx + p[0] / ss, gy - low - lift + p[1] / ss, m[1] * view["scale"]
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.4:.1f}" fill="{hero.glow}" opacity=".28"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{hexa(lerp(rgb(hero.glow), np.ones(3), .4))}"/>')
    # Title.
    rc = RARITY[I["rarity"]]
    o.append(text(70, 118, I["name"], 84, 700))
    bw = 30 + 15.4 * len(I["rarity"])
    o.append(f'<rect x="70" y="146" width="{bw:.0f}" height="40" rx="6" fill="{rc}"/>' + text(70 + bw / 2, 175, I["rarity"], 25, 700, "#fff", "middle"))
    o.append(text(88 + bw, 175, I["kind"] + " · " + " × ".join(num(x) for x in whole) + " Studs", 25, 400, "#55564f"))
    y = 240
    for line in textwrap.wrap(" ".join(I["profile"]), 98):
        o.append(text(70, y, line, 24.5))
        y += 34
    # Views to scale.
    wide, deep, tall = hi[0] - lo[0], hi[2] - lo[2], hi[1] - min(0, lo[1]) + floats
    s = min((X0 - 300) / (2 * wide + deep), (800 - y) / tall)
    gy = 826
    gap = (X0 - 130 - (2 * wide + deep) * s) / 3
    o.append(f'<g stroke="#bdbbb0" stroke-width="1.5">' + "".join(f'<path d="M70 {gy - i * s:.1f}H{X0 - 60}"/>' for i in range(0, int(tall) + 1)) + f'</g><path d="M70 {gy}H{X0 - 60}" stroke="#77776e" stroke-width="3"/>')
    for i in range(0, int(tall) + 1):
        o.append(text(64, gy - i * s + 7, str(i), 19, 400, "#8a897f", "end"))
    mid = (lo + hi) / 2
    x = 70 + gap / 2
    shapes = []
    for name, yaw, w, c in (("vorn", 0, wide, mid[0]), ("Seite", 90, deep, -mid[2]), ("hinten", 180, wide, -mid[0])):
        v = Drawing(rest, yaw=yaw, scale=s, ss=ss, line=0.85)
        X = x + w * s / 2
        feet = {0: (mid[0], 0, 0), 90: (0, 0, mid[2]), 180: (mid[0], 0, 0)}[yaw]
        o.append(put(v, v.svg(name), X, gy - floats * s, feet))
        o.append(text(X, gy + 42, name, 23, 600, "#66665d", "middle"))
        shapes.append(v)
        x += w * s + gap
    o.append(text(X0 - 60, gy + 66, "1 Linie = 1 Stud", 19, 400, "#8a897f", "end"))
    # Black outlines: near, and as small as from 60 studs.
    by = 1200
    o.append(text(70, 930, "Umriss", 25, 700))
    # Size next to the player.
    ps = min(43, 225 / max(5.2, tall), 200 / max(deep, 1))
    v, far = (shapes[0], wide) if wide > deep else (shapes[1], deep)
    px = X0 - 110 - far * ps
    o.append(person(px - 2.5 * ps - 20, by, ps, "#a9a89d"))
    kk = ps / s
    fx, fy = v.place((hi[0], 0, lo[2]))
    o.append(f'<g transform="translate({X0 - 90 - fx / ss * kk:.1f} {by - floats * ps - fy / ss * kk:.1f}) scale({kk / ss:.5f})">{v.black("#33343a")}</g>')
    o.append(text(X0 - 90, 930, "neben dem Spieler", 21, 600, "#66665d", "end"))
    dark_views = [(shapes[0], 1), (shapes[1], 1), (Drawing(hero, **{**view, "scale": s}, ss=ss), 1)]
    total = sum(v.w / ss - 52 for v, _ in dark_views)
    k = min(225 / max(v.h / ss - 52 for v, _ in dark_views), (px - 4.7 * ps - 130 - 5.2 * 44) / total)
    x = 70
    for v, _ in dark_views:
        ww = (v.w / ss - 52) * k
        o.append(f'<g transform="translate({x - 26 * k:.1f} {by - (v.h / ss - 26) * k:.1f}) scale({k / ss:.5f})">{v.black()}</g>')
        x += ww + 34
    x += 4
    for v, _ in dark_views[1:]:
        kk = 44 / (v.h / ss - 52)
        o.append(f'<g transform="translate({x:.1f} {by - (v.h / ss - 26) * kk:.1f}) scale({kk / ss:.5f})">{v.black()}</g>')
        x += (v.w / ss - 52) * kk + 22
    # Colours.
    o.append(text(70, 1285, "Farben", 25, 700))
    x = 70
    chips = list(rest.palette.items()) + ([("glow", rest.glow)] if rest.glow else [])
    cw = min(196, (X0 - 130) / len(chips) - 12)
    for n, c in chips:
        if n == "glow":
            o.append(f'<rect x="{x}" y="1306" width="{cw:.0f}" height="74" rx="8" fill="{c}" filter="url(#soft)" opacity=".8"/>')
        o.append(f'<rect x="{x}" y="1306" width="{cw:.0f}" height="74" rx="8" fill="{c}" stroke="#22232a" stroke-width="2.5"/>')
        o.append(text(x, 1408, I["labels"][n], 20, 600) + text(x, 1434, c.lower(), 18, 400, "#77776e"))
        x += cw + 14
    # How it moves, and sizes for the first rough model.
    o.append(f'<path d="M70 1484H{X0 - 60}" stroke="#bdbbb0" stroke-width="2"/>')
    o.append(text(70, 1532, "Bewegung", 25, 700))
    y = 1572
    for part, what in I["motion"]:
        o.append(text(70, y, part, 22, 700))
        y += 30
        for line in textwrap.wrap(what, 58):
            o.append(text(70, y, line, 22, 400, "#44453f"))
            y += 29
        y += 12
    tx = 800
    o.append(text(tx, 1532, "Maße in Studs, stehend", 25, 700))
    for c, n in ((330, "Breite"), (420, "Höhe"), (510, "Länge")):
        o.append(text(tx + c, 1570, n, 19, 600, "#77776e", "end"))
    y = 1604
    for name, v in [("Ganzes Tier", whole)] + I["sizes"]:
        if isinstance(v, str):
            v = rest.size(v)
        else:
            name = name if name == "Ganzes Tier" else "ca. " + name
        o.append(f'<path d="M{tx} {y + 9}h510" stroke="#cfcdc2" stroke-width="1.5"/>' + text(tx, y, name, 22, 600))
        for c, n in zip((330, 420, 510), v):
            o.append(text(tx + c, y, ("%.2f" % n).replace(".", ","), 22, 400, INK, "end"))
        y += 38
    # How it is found.
    o.append(cover.scene(mod, make(mod, I["catch"].get("pose", "hero")), X0, H, HW, FULL - H, ss))
    o.append(f'<path d="M{X0} {H}H{W}" stroke="#1d1e24" stroke-width="5"/>')
    label = textwrap.wrap("So zeigt es sich beim Fang: " + I["catch"]["text"], 82)
    o.append(f'<rect x="{X0}" y="{FULL - 22 - 32 * len(label)}" width="{HW}" height="{22 + 32 * len(label)}" fill="#14151b" opacity=".82"/>')
    for i, line in enumerate(label):
        o.append(text(X0 + 30, FULL - 32 * len(label) + 12 + 32 * i, line, 23, 600, "#f3efe2"))
    if I.get("mark"):
        lines = textwrap.wrap("Merkmal: " + I["mark"], 82)
        o.append(f'<rect x="{X0}" width="{HW}" height="{24 + 33 * len(lines)}" fill="#14151b" opacity=".82"/>')
        for i, line in enumerate(lines):
            o.append(text(X0 + 30, 40 + 33 * i, line, 23, 600, "#f3efe2"))
    o.append("</svg>")
    return "".join(o)


def png(svg, out, w=W, h=FULL, scale=1):
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:%d,height:%d},deviceScaleFactor:%s});"
          "await p.setContent('<style>*{margin:0}img{display:block}</style>'+require('fs').readFileSync(process.argv[1],'utf8'));await p.screenshot({path:process.argv[2]});await b.close()})()") % (w, h, scale)
    subprocess.run(["node", "-e", js, svg, out], check=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:]:
        s = sheet(name)
        f = os.path.join(OUT, name)
        open(f + ".svg", "w").write(s)
        png(f + ".svg", f + ".png")
        print(name, len(s) // 1024, "KB")
