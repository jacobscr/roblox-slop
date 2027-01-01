"""Sheets for the animals of the Starsea. Uses ink.py and sheet.py as they are and only swaps what differs in space:
no ground and no shadow, stars behind the animal, cover made of dust, boulders, ice and light, and the ship as a ruler for the large ones.

python starsea.py sheet twinkip moofin     writes the sheets
python starsea.py look twinkip [hero]      quick look: four views and black outlines -> /tmp/look_<id>.png
python starsea.py overview                 one page with all of them
"""
import importlib
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cover
import sheet
from cover import poly
from ink import Drawing, hexa, lerp, noise, rgb, tone
from sheet import FULL, H, OUT, RARITY, W, make, png, text

SHIP = open(os.path.join(HERE, "scout_outline.txt")).read()     # side view of the Scout, 13.1 studs long, feet at 0
SHIP_LONG = 13.1
X0, HW = 1380, W - 1380


def ship(x, ground, s, fill="#a9a89d"):
    return f'<path transform="translate({x:.1f} {ground:.1f}) scale({s:.3f})" d="{SHIP}" fill="{fill}" fill-rule="evenodd"/>'


# Cover in space ------------------------------------------------------------
#       sky top, sky bottom, layer colours back to front, shape, light edge
KINDS = {
    "staub": ("#2a2436", "#4a2c30", ["#4d3038", "#6e3b36", "#8f4a3b", "#a85a42"], "wolke", "#f0a878"),          # Rust Nebula
    "petrol": ("#151d33", "#1d3a46", ["#1f3c4a", "#28505a", "#33666a", "#3f7c7a"], "wolke", "#a8e0d2"),          # dust in bloom
    "brocken": ("#0e1730", "#232a40", ["#3a3a42", "#55504a", "#6b6257", "#7a6c5e"], "fels", "#cdbb9c"),          # Boulder Drift
    "eis": ("#0f1c34", "#24405a", ["#3c5d78", "#5b86a0", "#86b2c6", "#bfe4f2"], "eis", "#f4fdff"),               # Comet Trail
    "licht": ("#0c1526", "#12303a", ["#17463f", "#1f6650", "#2c8a68", "#3cae80"], "vorhang", "#c9ffd9"),          # Aurora Veil
    "mond": ("#080d1a", "#1a2136", ["#55544e", "#6e6c62", "#8a877a", "#a3a08f"], "krater", "#e6e2cf"),            # Lost Moon
    "hafen": ("#0e1730", "#2b2f45", ["#343b4b", "#4a5058", "#5d646c", "#737a80"], "gitter", "#ffc27a"),           # Lantern Harbour
    "insel": ("#101a30", "#2c3a4c", ["#4c4a38", "#6a5d41", "#7f7048", "#5f4b38"], "insel", "#c9c08a"),            # drifting root islands
    "glimmer": ("#120f28", "#2a2150", ["#2b2450", "#3a3069", "#4a3f84", "#5d509c"], "wolke", "#c9bcff"),          # Glimmer Orbit
    "tiefe": ("#04060d", "#0c1226", ["#0b1020", "#10172c", "#151e39", "#1b2547"], "wolke", "#5b6db4"),            # The Quiet Deep
}


def stars(x, y, w, h, n, rng, dim=1.0):
    o = []
    for _ in range(n):
        r = 0.7 + 2.0 * rng.random() ** 4
        c = ["#ffffff", "#dfe8ff", "#ffe9c9"][rng.integers(3)]
        o.append(f'<circle cx="{x + rng.uniform(0, w):.0f}" cy="{y + rng.uniform(0, h):.0f}" r="{r:.1f}" fill="{c}" opacity="{dim * rng.uniform(.35, .95):.2f}"/>')
    return "".join(o)


def puff(x, y, w, h, c, edge, rng, sw=2.2):
    """Dust bank: overlapping swells that run out flat at both flanks, lit along the crest."""
    xs = np.linspace(x - w * 1.5, x + w * 1.5, 150)
    t = (xs - x) / (w * 1.5)
    hull = np.clip(1 - t ** 2, 0, 1) ** 0.75
    ys = np.full(150, 0.0)
    for c0 in np.linspace(-0.86, 0.86, 9):
        r = rng.uniform(0.15, 0.22)
        top = np.clip(1 - c0 ** 2, 0, 1) ** 0.75 * rng.uniform(0.86, 1.10)
        ys = np.maximum(ys, top - r * 0.9 + r * 0.9 * np.sqrt(np.clip(1 - ((t - c0) / r) ** 2, 0, 1)) * (np.abs(t - c0) < r) - 9 * (np.abs(t - c0) >= r))
    ys = y - h * np.maximum(ys, 0) + 40 * (1 - hull) ** 3
    line = np.stack([xs, ys], -1)
    base = [[xs[-1], y + 400], [xs[0], y + 400]]
    o = poly(np.concatenate([line, base]), c, 0)
    for k in range(3):
        sh = np.stack([xs, ys + h * (0.26 + 0.22 * k) * hull + 12 * np.sin(xs * 0.028 + k * 2)], -1)
        o += poly(np.concatenate([sh, base]), hexa(tone(rgb(c), 2 - min(k, 2))), 0, 0.55)
    o += poly(np.concatenate([line, np.stack([xs + 9, ys + 13 + 9 * np.sin(xs * 0.05)], -1)[::-1]]), edge, 0, 0.55)
    return o + '<path d="M' + "L".join(f"{p:.1f} {q:.1f}" for p, q in line) + f'" fill="none" stroke="#15161f" stroke-width="{sw}" stroke-linejoin="round"/>'


def chunk(x, y, r, c, edge, rng, sides=10, flat=0.82, craters=2, cut=False):
    """A free boulder (or ice block): flat broken faces, lit from the upper left."""
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False) + rng.uniform(0, 1)
    rr = r * rng.uniform(0.80, 1.10, sides)
    p = np.stack([x + np.cos(a) * rr, y + np.sin(a) * rr * flat], -1)
    mid = np.array([x - r * 0.10, y - r * 0.12])
    inner = mid + (p - [x, y]) * rng.uniform(0.50, 0.68, (sides, 1))
    o = poly(p, hexa(tone(rgb(c), 2)), 2.6, ink="#15161f")
    for i in range(sides):
        j = (i + 1) % sides
        n = unit2((p[i] + p[j]) / 2 - [x, y])
        l = n @ np.array([-0.62, -0.78])
        k = 5 if l > 0.72 else 4 if l > 0.25 else 3 if l > -0.2 else 1 if l > -0.7 else 0
        o += poly([p[i], p[j], inner[j], inner[i]], hexa(tone(rgb(c), k)), 1.2, ink=hexa(tone(rgb(c), 0)))
    o += poly(inner, hexa(tone(rgb(c), 3)), 1.2, ink=hexa(tone(rgb(c), 1)))
    for _ in range(craters):
        q = mid + rng.uniform(-0.34, 0.34, 2) * r
        s = r * rng.uniform(0.10, 0.20)
        o += f'<ellipse cx="{q[0]:.0f}" cy="{q[1]:.0f}" rx="{s:.0f}" ry="{s * .72:.0f}" fill="{hexa(tone(rgb(c), 0))}" stroke="{hexa(tone(rgb(c), 5))}" stroke-width="2"/><ellipse cx="{q[0] + s * .15:.0f}" cy="{q[1] + s * .18:.0f}" rx="{s * .7:.0f}" ry="{s * .45:.0f}" fill="{hexa(tone(rgb(c), 2))}"/>'
    return o


def unit2(v):
    return np.asarray(v) / (np.linalg.norm(v) + 1e-9)


def shard(x, y, L, lean, c, edge):
    """Ice blade: three flat faces."""
    w = L * 0.20
    d, s = unit2([lean, -1]), None
    s = np.array([-d[1], d[0]])
    b, t = np.array([x, y]), np.array([x, y]) + d * L
    sh = b + d * L * 0.72
    return (poly([b - s * w, sh - s * w * 0.9, t, sh + s * w, b + s * w], c, 2.4, ink="#15161f") + poly([b - s * w, sh - s * w * 0.9, t, sh - s * w * 0.2, b - s * w * 0.2], hexa(tone(rgb(c), 5)), 0)
            + poly([b + s * w * 0.35, sh + s * w * 0.3, t, sh + s * w, b + s * w], hexa(tone(rgb(c), 1)), 0))


def curtain(x, y, w, h, c, edge, rng, op=0.9):
    """A hanging sheet of light in soft pleats."""
    xs = np.linspace(x - w, x + w, 60)
    ph = rng.uniform(0, 6)
    top = y - h * (0.92 + 0.10 * np.sin(xs * 0.011 + ph))
    o = ""
    f = np.sin(xs * 0.060 + ph + 1.3 * np.sin(xs * 0.016))
    for i in range(59):
        k = 4 if f[i] > 0.55 else 3 if f[i] > -0.1 else 2 if f[i] > -0.7 else 1
        o += poly([(xs[i], top[i]), (xs[i + 1] + 1, top[i + 1]), (xs[i + 1] + 1, y + 300), (xs[i], y + 300)], hexa(tone(rgb(c), k)), 0, op)
    return o + f'<polyline points="{" ".join(f"{a:.0f},{b:.0f}" for a, b in zip(xs, top))}" fill="none" stroke="{edge}" stroke-width="4" opacity=".7"/>'


def layer(shape, cols, edge, x, w, y, h, rng, gap, which):
    """One layer of cover. which 0 = far, 1 = behind the animal, 2 = in front of it."""
    o = ""
    low = lambda px: lerp(gap[2], 1, min(1, abs(px - gap[0]) / gap[1]) ** 1.4) if gap else 1
    if shape == "wolke":
        for i in rng.permutation(5 if which else 4):
            px = x + w * (i + rng.uniform(0.25, 0.75)) / (5 if which else 4)
            o += puff(px, y, w * rng.uniform(0.15, 0.20), h * low(px) * rng.uniform(0.8, 1.05), cols[which + rng.integers(2)], edge, rng)
    elif shape in ("fels", "eis"):
        n = (9, 7, 7)[which]
        for i in range(n):
            px = x + w * (i + rng.uniform(0.2, 0.8)) / n
            r = h * rng.uniform(0.20, 0.34) * (0.6, 0.95, 1.25)[which]
            py = y - h * rng.uniform(0.05, 0.95) * low(px) if which < 2 else y - h * low(px) * 0.55 + r * 0.25
            c = cols[min(3, which + rng.integers(2))]
            if shape == "eis" and rng.random() < 0.55:
                o += shard(px, py + r, r * 2.3, rng.uniform(-0.6, 0.6), c, edge)
            else:
                o += chunk(px, py, r, c, edge, rng, sides=7 if shape == "eis" else 10, craters=0 if shape == "eis" else 2)
    elif shape == "vorhang":
        for i in range(3):
            px = x + w * (i + rng.uniform(0.3, 0.7)) / 3
            o += curtain(px, y, w * rng.uniform(0.16, 0.24), h * low(px) * rng.uniform(0.85, 1.1), cols[min(3, which + rng.integers(2))], edge, rng, 0.55 if which < 2 else 0.88)
    elif shape == "krater":
        xs = np.linspace(x, x + w, 80)
        t = (xs - x) / w
        hh = h * (0.55 + 0.10 * np.sin(t * 9 + which * 2) + 0.05 * np.sin(t * 23 + which)) * np.array([low(q) for q in xs])
        top = np.stack([xs, y - hh + 3 * np.sin(xs * 0.3)], -1)
        c = cols[which + 1]
        o += poly(np.concatenate([top, [[x + w, y + 400], [x, y + 400]]]), c, 2.6, ink="#15161f")
        o += poly(np.concatenate([top, (top + [0, 15])[::-1]]), hexa(tone(rgb(c), 5)), 0)
        for _ in range(7):
            a = rng.uniform(0, w)
            s = rng.uniform(16, 52)
            b = y - np.interp(x + a, xs, hh) + rng.uniform(36, 130)
            o += f'<ellipse cx="{x + a:.0f}" cy="{b:.0f}" rx="{s:.0f}" ry="{s * .34:.0f}" fill="{hexa(tone(rgb(c), 0))}" stroke="{hexa(tone(rgb(c), 5))}" stroke-width="2.6"/>'
        for _ in range(4):
            a = rng.uniform(0, w)
            if gap is None or abs(x + a - gap[0]) > gap[1] * 0.8:
                o += chunk(x + a, y - np.interp(x + a, xs, hh), rng.uniform(14, 34), c, edge, rng, craters=0)
    elif shape == "gitter":
        # Struts of the harbour with lanterns on cables.
        for i in range((3, 2, 2)[which]):
            yy = y - h * ((0.95, 0.62, 0.30)[which] - 0.16 * i)
            tilt = rng.uniform(-0.07, 0.07)
            c = cols[min(3, which + 1)]
            b = (16, 26, 38)[which]
            A = lambda q, off=0: (x + w * q, yy + tilt * w * (q - 0.5) + off)
            for q in np.arange(0, 1.0, (0.035, 0.05, 0.07)[which]):
                d = (0.035, 0.05, 0.07)[which]
                o += f'<path d="M{A(q)[0]:.0f} {A(q)[1]:.0f}L{A(q + d / 2)[0]:.0f} {A(q + d / 2, b)[1]:.0f}L{A(q + d)[0]:.0f} {A(q + d)[1]:.0f}" stroke="#15161f" stroke-width="{b * .24 + 4:.0f}" fill="none"/><path d="M{A(q)[0]:.0f} {A(q)[1]:.0f}L{A(q + d / 2)[0]:.0f} {A(q + d / 2, b)[1]:.0f}L{A(q + d)[0]:.0f} {A(q + d)[1]:.0f}" stroke="{hexa(tone(rgb(c), 2))}" stroke-width="{b * .24:.0f}" fill="none"/>'
            for off in (0, b):
                o += poly([A(0, off - b * .16), A(1, off - b * .16), A(1, off + b * .16), A(0, off + b * .16)], c, 2.2, ink="#15161f") + poly([A(0, off - b * .16), A(1, off - b * .16), A(1, off - b * .04), A(0, off - b * .04)], hexa(tone(rgb(c), 5)), 0)
            for q in rng.uniform(0.04, 0.96, 3):
                px, py = A(q, b + (22, 34, 50)[which])
                if gap and abs(px - gap[0]) < gap[1] * 0.7:
                    continue
                r = (5, 8, 12)[which]
                o += f'<path d="M{px:.0f} {py:.0f}V{A(q, b)[1]:.0f}" stroke="#15161f" stroke-width="3"/><circle cx="{px:.0f}" cy="{py:.0f}" r="{r * 2.8}" fill="{edge}" opacity=".25"/><circle cx="{px:.0f}" cy="{py:.0f}" r="{r}" fill="#ffe2b0" stroke="#15161f" stroke-width="2.4"/>'
    elif shape == "insel":
        for i in range((4, 3, 3)[which]):
            n = (4, 3, 3)[which]
            px = x + w * (i + rng.uniform(0.3, 0.7)) / n
            r = h * (0.26, 0.40, 0.55)[which] * rng.uniform(0.8, 1.15)
            py = y - h * low(px) * (0.9, 0.62, 0.42)[which] + r * 0.3
            soil, turf = cols[3], cols[min(2, which)]
            a = np.linspace(0, math.pi, 12)
            under = [(px + math.cos(t) * r * 1.5 * rng.uniform(.9, 1.05), py + math.sin(t) * r * rng.uniform(0.75, 1.15)) for t in a]
            o += poly(under + [(px - r * 1.5, py - 8), (px + r * 1.5, py - 8)], soil, 2.4, ink="#15161f")
            for j in range(7):
                sx = px + rng.uniform(-1.1, 1.1) * r
                o += f'<path d="M{sx:.0f} {py + r * .5:.0f}q{rng.uniform(-20, 20):.0f} {r * .5:.0f} {rng.uniform(-30, 30):.0f} {r * rng.uniform(.6, 1.1):.0f}" stroke="#15161f" stroke-width="6" fill="none"/><path d="M{sx:.0f} {py + r * .5:.0f}q4 {r * .5:.0f} 0 {r * .7:.0f}" stroke="{hexa(tone(rgb(soil), 4))}" stroke-width="2" fill="none"/>'
            for j in rng.permutation(int(r * 0.42)):
                sx = px + (j / (r * 0.42) - 0.5) * r * 2.9
                o += cover.blade(sx, py + 6, r * rng.uniform(0.45, 0.85) * (1 if which < 2 else 0.8), rng.uniform(-0.5, 0.5), rng.uniform(5, 9), [turf, cols[1], edge][rng.integers(3)], sw=1.8)
    return o


def scene(mod, a, x, y, w, h, ss=3):
    """Same call as cover.scene, for covers that exist only in space."""
    C = mod.INFO["catch"]
    if C["cover"] not in KINDS:
        return _scene(mod, a, x, y, w, h, ss)
    top, bot, cols, shape, edge = KINDS[C["cover"]]
    rng = np.random.default_rng(C.get("seed", 3))
    base = y + h - 50
    cx = x + w * C.get("at", 0.5)
    o = [f'<defs><clipPath id="scene"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><linearGradient id="scenesky" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient><radialGradient id="halo"><stop stop-color="{edge}"/><stop offset=".45" stop-color="{edge}" stop-opacity=".5"/><stop offset="1" stop-color="{edge}" stop-opacity="0"/></radialGradient></defs>',
         f'<g clip-path="url(#scene)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#scenesky)"/>', stars(x, y, w, h * 0.8, 70, rng)]
    o.append(f'<g opacity=".65">{layer(shape, cols, edge, x - 40, w + 80, base - h * .10, h * .74, rng, None, 0)}</g>')
    o.append(f'<g opacity=".92">{layer(shape, cols, edge, x - 40, w + 80, base + 10, h * .74, rng, (cx, w * .26, C.get("behind", .45)), 1)}</g>')
    v = dict(yaw=C.get("yaw", 30), pitch=C.get("pitch", 6), eye=mod.INFO.get("hero", {}).get("eye", 14))
    probe = Drawing(a, **v, scale=20, ss=1)
    size = min(h * 0.86 * C.get("size", 1.0) / (probe.h - 52), w * 0.72 * C.get("size", 1.0) / (probe.w - 52)) * 20
    d = Drawing(a, **v, scale=size, ss=ss, night=C.get("night", 0.3), rim=1.0)
    line = base - h * C.get("edge", 0.34)
    ty = line - (d.h / ss - 52) * (1 - C.get("sink", 0.35)) - 26
    over = y + 14 - (ty + 26)
    if over > 0:                        # the top of the animal stays in the picture, it sinks deeper into its cover instead
        ty += over
    ident = f'translate({cx - d.w / ss / 2 + C.get("dx", 0):.1f} {ty:.1f}) scale({1 / ss:.5f})'
    back = f'<ellipse cx="{cx:.0f}" cy="{ty + d.h / ss * .45:.0f}" rx="{d.w / ss * .85:.0f}" ry="{d.h / ss * .80:.0f}" fill="url(#halo)" opacity="{C.get("halo", .30)}"/>'
    o.append(back + f'<g transform="{ident}">{d.svg("peek", ink="#0d0d12")}</g>')
    o.append(layer(shape, cols, edge, x - 40, w + 80, base + 40, h * C.get("edge", 0.34) * 1.75, rng, (cx, w * .24, C.get("gap", .55)), 2))
    o.append("</g>")
    return "".join(o)


_scene, cover.scene = cover.scene, scene


# One sheet -----------------------------------------------------------------
def draw_sheet(ident, ss=3):
    mod = importlib.import_module("species." + ident)
    I = mod.INFO
    mark = I.pop("mark", None)          # the caption is set here, so that the big picture can use the full height
    I.setdefault("dark", True)
    I["float"] = 0.004
    hero, rest = make(mod, "hero"), make(mod, "rest")
    view = {**dict(yaw=36, pitch=10, eye=14), **I.get("hero", {})}
    top = 110 if mark else 40
    I["headroom"] = top + 130
    p = Drawing(hero, **{**view, "scale": 40}, ss=1)
    fit = min((HW - 110) / (p.w - 52), (H - I["headroom"]) / (p.h - 52), I.get("maxscale", 9e9) / 40)
    I["floor"] = (H - top - (p.h - 52) * fit) / 2
    s = sheet.sheet(ident, ss)
    rng = np.random.default_rng(sum(map(ord, ident)))
    s = re.sub(r'<ellipse [^>]*fill="#08080d"[^>]*/>', "", s, count=1)                     # nothing casts a shadow out here
    s = s.replace('fill="url(#air)"/>', 'fill="url(#air)"/>' + stars(X0, 0, HW, H, 110, rng, 0.8), 1)
    s = s.replace("Maße in Studs, stehend", "Maße in Studs, in Ruhe")
    s = re.sub(r'<circle cx="([\d.]+)"[^>]*/>', lambda q: "" if float(q[1]) < X0 + 6 else q[0], s)
    a, b = s.index("<text", s.index(">Umriss</text>") - 260), s.index("<text", s.index(">Farben</text>") - 260)
    a = s.rindex("<text", 0, s.index(">Umriss</text>"))
    b = s.rindex("<text", 0, s.index(">Farben</text>"))
    s = s[:a] + outlines(mod, rest, hero, view, ss) + s[b:]
    if mark:
        import textwrap
        I["mark"] = mark
        lines = textwrap.wrap("Merkmal: " + mark, 82)
        s = s[:-6] + f'<rect x="{X0}" width="{HW}" height="{24 + 33 * len(lines)}" fill="#14151b" opacity=".82"/>' + "".join(text(X0 + 30, 40 + 33 * i, q, 23, 600, "#f3efe2") for i, q in enumerate(lines)) + "</svg>"
    return s


def outlines(mod, rest, hero, view, ss):
    """Black outlines (front first and largest), two as small as from 60 studs, and the size next to ship or player."""
    lo, hi = rest.bounds()
    wide, tall, deep = hi - lo
    by, o = 1200, [text(70, 930, "Umriss", 25, 700)]
    far = max(wide, deep)
    if mod.INFO.get("ship"):
        ps = min(430 / (SHIP_LONG + 1 + far), 225 / max(7.6, tall))
        left = X0 - 90 - (SHIP_LONG + 1 + far) * ps
        o.append(text(X0 - 90, 930, "neben der Rakete Scout (13 Studs lang)", 21, 600, "#66665d", "end"))
        o.append(ship(left, by, ps))
        who = 0
    else:
        ps = min(43, 225 / max(5.2, tall), 260 / far)
        left = X0 - 90 - (4.4 + far) * ps
        o.append(text(X0 - 90, 930, "neben dem Spieler (5 Studs)", 21, 600, "#66665d", "end"))
        o.append(sheet.person(left + 2 * ps, by, ps, "#a9a89d"))
    d = Drawing(rest, yaw=0 if wide > deep else 90, scale=60, ss=ss)
    kk = ps / 60
    raise_ = (max(7.6 if mod.INFO.get("ship") else 5, tall) - tall) * ps * 0.45
    o.append(f'<g transform="translate({X0 - 90 - (d.w / ss - 26) * kk:.1f} {by - raise_ - (d.h / ss - 26) * kk:.1f}) scale({kk / ss:.5f})">{d.black("#33343a")}</g>')
    views = [Drawing(rest, yaw=0, scale=90, ss=ss), Drawing(rest, yaw=90, scale=90, ss=ss), Drawing(hero, **{**view, "scale": 90}, ss=ss)]
    room = left - 70 - 50 - 150
    ks = [1.0, 0.86, 0.86]
    k = min(225 / max((v.h / ss - 52) * q for v, q in zip(views, ks)), (room - 68) / sum((v.w / ss - 52) * q for v, q in zip(views, ks)))
    x = 70
    for v, q in zip(views, ks):
        q *= k
        o.append(f'<g transform="translate({x - 26 * q:.1f} {by - (v.h / ss - 26) * q:.1f}) scale({q / ss:.5f})">{v.black()}</g>')
        x += (v.w / ss - 52) * q + 34
    for v in (views[0], views[2]):
        q = min(44 / (v.h / ss - 52), 66 / (v.w / ss - 52))
        o.append(f'<g transform="translate({x - 26 * q:.1f} {by - (v.h / ss - 26) * q:.1f}) scale({q / ss:.5f})">{v.black()}</g>')
        x += (v.w / ss - 52) * q + 18
    return "".join(o)


def look(ident, pose="rest"):
    m = importlib.import_module("species." + ident)
    a, b = make(m, pose), make(m, "hero")
    lo, hi = a.bounds()
    v = {**dict(yaw=36, pitch=10, eye=14), **m.INFO.get("hero", {})}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="2100" height="1150"><defs><filter id="glowbig" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="36"/></filter><filter id="glowsmall"><feGaussianBlur stdDeviation="9"/></filter></defs><rect width="2100" height="1150" fill="#e7e5dd"/>'
           f'<rect x="1000" width="1100" height="1150" fill="{m.INFO["air"][1]}"/>']
    s = min(330 / (hi[1] - lo[1]), 440 / max(hi[0] - lo[0], hi[2] - lo[2]))
    for i, (yaw, cx, cy) in enumerate(((0, 250, 190), (90, 740, 190), (180, 250, 560))):
        d = Drawing(a, yaw=yaw, scale=s, ss=2)
        out.append(f'<g transform="translate({cx - d.w / 4} {cy - d.h / 4}) scale(.5)">{d.svg("v%d" % i)}</g>')
        if yaw < 180:
            x, k = ((220, .44), (540, .30))[i]
            out.append(f'<g transform="translate({x - d.w * k / 2} {930 - d.h * k / 2}) scale({k})">{d.black()}</g>')
            k = 64 / (d.h - 104)
            out.append(f'<g transform="translate({700 + 120 * i - d.w * k / 2} {1080 - d.h * k / 2}) scale({k})">{d.black()}</g>')
    p = Drawing(b, **v, scale=40, ss=1)
    d = Drawing(b, **{**v, "scale": min(1020 / (p.w - 52), 1070 / (p.h - 52)) * 40}, ss=2, rim=1.0, night=m.INFO.get("night", 0), line=1.1)
    out.append(f'<g transform="translate({1550 - d.w / 4} {575 - d.h / 4}) scale(.5)">{d.svg("h", ink="#0d0d12")}</g>')
    k = 0.5 * 300 / max(d.w / 2, d.h / 2)
    out.append(f'<g transform="translate({780 - d.w * k / 2} {900 - d.h * k / 2}) scale({k})">{d.black()}</g>')
    f = f"/tmp/look_{ident}"
    open(f + ".svg", "w").write("".join(out) + "</svg>")
    png(f + ".svg", f + ".png", 2100, 1150)
    print(ident, "size w h l", (hi - lo).round(2), "triangles", sum(len(p["mesh"].f) for p in a.parts))


def overview():
    from overview_order import PLACES, animals
    title, name, _ = PLACES["starsea"]
    order = animals("starsea")
    TW, TH, TOP, S = 600, 560, 130, 2
    rows = -(-len(order) // 4)
    full = TOP + rows * TH + 980
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {full}" width="{W}" height="{full}"><defs>',
         f'<filter id="glowbig" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="{18 * S}"/></filter><filter id="glowsmall" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="{5 * S}"/></filter></defs>',
         f'<rect width="{W}" height="{full}" fill="#e7e5dd"/>', text(50, 86, "Starsea: alle 20 Arten des Weltraums", 50, 700)]
    line = []
    for i, n in enumerate(order):
        m = importlib.import_module("species." + n)
        I, a = m.INFO, make(m, "hero")
        x, y, w, c = i % 4 * TW, TOP + i // 4 * TH, TW, I["air"]
        o.append(f'<defs><radialGradient id="a{i}" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="{c[0]}"/><stop offset=".55" stop-color="{c[1]}"/><stop offset="1" stop-color="{c[2]}"/></radialGradient></defs><rect x="{x}" y="{y}" width="{w}" height="{TH}" fill="url(#a{i})"/>' + stars(x + 5, y + 5, w - 10, TH - 70, 34, np.random.default_rng(i), 0.7))
        v = {**dict(yaw=36, pitch=10, eye=14), **I.get("hero", {})}
        p = Drawing(a, **v, scale=40, ss=1)
        s = min((w - 60) / (p.w - 52), (TH - 110) / (p.h - 52)) * 40
        d = Drawing(a, **{**v, "scale": s}, ss=S, night=I.get("night", 0), rim=1.0, line=0.9)
        o.append(f'<g transform="translate({x + w / 2 - d.w / S / 2:.1f} {y + (TH - 58) / 2 - d.h / S / 2:.1f}) scale({1 / S})">{d.svg(n, ink="#0d0d12")}</g>')
        o.append(f'<rect x="{x}" y="{y + TH - 58}" width="{w}" height="58" fill="#14151b" opacity=".82"/><rect x="{x}" y="{y + TH - 58}" width="10" height="58" fill="{RARITY[I["rarity"]]}"/>')
        o.append(text(x + 28, y + TH - 19, I["name"], 31, 700, "#f3efe2") + text(x + w - 20, y + TH - 20, I["rarity"], 23, 600, "#cfcab9", "end"))
        b = make(m, "rest")
        lo, hi = b.bounds()
        line.append((Drawing(b, yaw=90 if hi[2] - lo[2] > hi[0] - lo[0] else 0, scale=60, ss=3), I, hi - lo))
    y0 = TOP + rows * TH
    o.append(text(50, y0 + 52, "Umriss im gleichen Maßstab, links die Rakete Scout (13 Studs lang) und der Spieler (5 Studs)", 27, 700))
    # Two rows in the same scale: small and large animals.
    small, large = [q for q in line if not q[1].get("ship")], [q for q in line if q[1].get("ship")]
    span = lambda group, extra: extra + sum(max(v[0], v[2]) for _, _, v in group)
    k = min((W - 100 - 24 * (len(small) + 2)) / span(small, SHIP_LONG + 4.4), (W - 100 - 24 * len(large)) / span(large, 0))
    k = min(k, 360 / max(v[1] for _, _, v in large))
    for group, gy in ((small, y0 + 400), (large, y0 + 870)):
        x = 50
        if group is small:
            o.append(ship(x, gy, k) + text(x + SHIP_LONG * k / 2, gy + 44, "Scout", 20, 600, "#77776e", "middle"))
            x += SHIP_LONG * k + 30
            o.append(sheet.person(x + 2 * k, gy, k, "#a9a89d") + text(x + 2 * k, gy + 44, "Spieler", 20, 600, "#77776e", "middle"))
            x += 4 * k + 30
        gap = (W - 50 - x - sum(max(v[0], v[2]) * k for _, _, v in group)) / max(1, len(group) - 1)
        for d, I, v in group:
            ww, q = max(v[0], v[2]) * k, k / 60 / 3
            o.append(f'<g transform="translate({x - 78 * q:.1f} {gy - (d.h - 78) * q:.1f}) scale({q:.5f})">{d.black()}</g>' + text(x + ww / 2, gy + 44, I["name"], 20, 600, "#44453f", "middle"))
            x += ww + gap
    o.append("</svg>")
    f = os.path.join(OUT, name)
    open(f + ".svg", "w").write("".join(o))
    png(f + ".svg", f + ".png", W, full)


if __name__ == "__main__":
    what, rest_ = sys.argv[1], sys.argv[2:]
    if what == "overview":
        overview()
    elif what == "look":
        pose = "hero" if "hero" in rest_ else "rest"
        for n in rest_:
            if n != "hero":
                look(n, pose)
    else:
        for n in rest_:
            s = draw_sheet(n)
            f = os.path.join(OUT, n)
            open(f + ".svg", "w").write(s)
            png(f + ".svg", f + ".png")
            print(n, len(s) // 1024, "KB")
