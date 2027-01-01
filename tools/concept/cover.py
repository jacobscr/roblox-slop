"""Small sketch: how the animal looks out of its cover when it is found. Plants and rocks here are only stage props."""
import math

import numpy as np

from ink import Drawing, hexa, lerp, oklab, rgb, tone

KINDS = {  # sky top, sky bottom, plant colours back to front, and optionally whose shapes to use (see row)
    "gras": ("#b9c6a2", "#7d9468", ["#6f8757", "#5f7a41", "#73893f", "#55702f"]),
    "schilf": ("#b4c6bd", "#6f8f8a", ["#7d9576", "#6b8757", "#7f8f4a", "#54733f"]),
    "bluete": ("#c8cba6", "#8a9a66", ["#7c9060", "#6a8349", "#7a8c3e", "#587235"]),
    "farn": ("#3b4a4c", "#1f2d30", ["#31504a", "#3a614c", "#2f5a3f", "#27493a"]),
    "wasser": ("#a9c4c2", "#5d8d90", ["#7d9576", "#6b8757", "#7f8f4a", "#54733f"]),
    "bach": ("#a3b9b4", "#4f7f84", ["#6f7a78", "#5d6a6b", "#788583", "#4c5a5c"]),
    "geroell": ("#d0b594", "#8f7a66", ["#8a7d6e", "#76695d", "#9a8a75", "#655a52"]),
    "hoehle": ("#2c3240", "#12151d", ["#323a48", "#3b4452", "#2b3340", "#232a36"]),
    "basalt": ("#3b2a38", "#15111a", ["#2b2530", "#332a33", "#231e27", "#1c181f"]),
    "sand": ("#e6cfb4", "#d9a586", ["#d9a288", "#cf9372", "#e0a98a", "#c98563"]),
    "sandnacht": ("#4a3a52", "#2a2133", ["#6a4a50", "#5c4149", "#73525a", "#4f3841"], "sand"),
    "trockengras": ("#e6cfb4", "#cf9f7c", ["#c9a765", "#b08d4e", "#d2b272", "#9c7a44"], "gras"),
    "sandfels": ("#e3c8a8", "#b98a6c", ["#b9805f", "#9a5a44", "#cf9a74", "#8a5a50"], "geroell"),
    "sandsaeulen": ("#e3c8a8", "#c08a6c", ["#57494a", "#4a3f41", "#64545a", "#3a3234"], "basalt"),
}
INK = "#1d1e24"


def poly(pts, fill, sw=2.2, op=1, ink=INK):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round" opacity="{op}"/>'


def blade(x, y, L, lean, w, c, tip=None, sw=2.0):
    t = np.linspace(0, 1, 12)
    cx, cy = x + lean * L * t ** 2, y - L * t * (1 - 0.18 * abs(lean) * t)
    ww = w * np.sqrt(np.clip(np.sin(np.pi * (0.25 + 0.75 * t)), 0, 1)) * (1 - t ** 3)
    left, right = np.stack([cx - ww, cy], -1), np.stack([cx + ww, cy], -1)
    o = poly(np.concatenate([left, right[::-1]]), c, sw)
    return o + poly(np.concatenate([np.stack([cx, cy], -1), right[::-1]]), hexa(tone(rgb(c), 1)), 0, 0.75)


def rock(x, y, w, h, c, rng, sides=9):
    a = np.linspace(math.pi, 2 * math.pi, sides)
    r = rng.uniform(0.84, 1.06, sides)
    p = np.stack([x + np.cos(a) * w * r, y + np.sin(a) * h * r], -1)
    p = np.concatenate([p, [[x + w, y + 60], [x - w, y + 60]]])
    k = sides // 2 + rng.integers(0, 2)
    mid = np.array([x + w * 0.12, y - h * 0.38])
    return (poly(p, c, 2.4) + poly(np.concatenate([p[1:k + 1], [mid]]), hexa(tone(rgb(c), 4)), 0, 0.9)
            + poly(np.concatenate([p[k:sides], [[x + w, y + 60], mid + [w * 0.15, h]], [mid]]), hexa(tone(rgb(c), 1)), 0, 0.8)
            + f'<path d="M{p[k][0]:.0f} {p[k][1]:.0f}L{mid[0]:.0f} {mid[1]:.0f}l{w * .1:.0f} {h * .5:.0f}" stroke="{INK}" stroke-width="1.6" fill="none" opacity=".7"/>')


def frond(x, y, L, lean, c, rng):
    t = np.linspace(0, 1, 15)
    cx, cy = x + lean * L * t ** 1.7, y - L * (t - 0.42 * abs(lean) * t ** 2.4)
    o = ""
    for i in range(1, 15):
        l = L * 0.23 * math.sin(math.pi * (0.12 + 0.86 * t[i])) + 3
        dx, dy = cx[i] - cx[i - 1], cy[i] - cy[i - 1]
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        for s, col in ((-1, c), (1, hexa(tone(rgb(c), 1)))):
            ex, ey = cx[i] + (s * -dy * 0.9 + dx * 0.45) * l, cy[i] + (s * dx * 0.9 + dy * 0.45) * l + 3
            mx, my = (cx[i] + ex) / 2, (cy[i] + ey) / 2
            w = 5.5 * L / 200
            o += poly([(cx[i], cy[i]), (mx - dx * w, my - dy * w), (ex, ey), (mx + dx * w, my + dy * w)], col, 1.4)
    return o + f'<polyline points="{" ".join(f"{a:.0f},{b:.0f}" for a, b in zip(cx, cy))}" fill="none" stroke="{INK}" stroke-width="2.6"/>'


def flower(x, y, L, lean, c, rng, head):
    tx, ty = x + lean * L, y - L
    o = f'<path d="M{x:.0f} {y:.0f}Q{x:.0f} {y - L * .6:.0f} {tx:.0f} {ty:.0f}" stroke="{INK}" stroke-width="7" fill="none"/><path d="M{x:.0f} {y:.0f}Q{x:.0f} {y - L * .6:.0f} {tx:.0f} {ty:.0f}" stroke="{c}" stroke-width="3.4" fill="none"/>'
    r = rng.uniform(13, 19)
    for i in range(6):      # hanging bells, five ragged lobes
        a = math.pi * (0.08 + 0.168 * i)
        o += poly([(tx, ty), (tx + math.cos(a) * r * 1.1 - 6, ty - 2 + math.sin(a) * r * 0.7), (tx + math.cos(a) * r * 1.7, ty + 3 + math.sin(a) * r * 1.5), (tx + math.cos(a) * r * 1.1 + 6, ty - 2 + math.sin(a) * r * 0.7)], head, 1.6)
    return o


def dune(x, w, y, h, c, rng, gap=None):
    """Sand ridge with a sharp crest, wind ripples and a few dry tufts that hold it."""
    px = np.linspace(x, x + w, 60)
    a, b = rng.uniform(0, 6, 2)
    t = (px - x) / w
    hh = h * (0.62 + 0.24 * np.sin(t * 5.1 + a) + 0.12 * np.sin(t * 11 + b))
    if gap:
        hh = hh * (gap[2] + (1 - gap[2]) * np.minimum(1, np.abs(px - gap[0]) / gap[1]) ** 1.5)
    top = np.stack([px, y - hh], -1)
    o = poly(np.concatenate([top, [[x + w, y + 90], [x, y + 90]]]), c, 2.4)
    o += poly(np.concatenate([top, (top + [0, h * 0.16])[::-1]]), hexa(tone(rgb(c), 4)), 0, 0.9)
    for i in range(1, 7):       # ripples follow the crest and break off
        q = top + np.stack([np.zeros(60), 10 + i * h * 0.13 + 4 * np.sin(t * 40 + i * 2)], -1)
        for k in range(int(rng.integers(0, 9)), 60, 15):
            e = q[k:k + int(rng.integers(6, 12))]
            if len(e) > 2:
                o += f'<polyline points="{" ".join(f"{m:.0f},{n:.0f}" for m, n in e)}" fill="none" stroke="{hexa(tone(rgb(c), 1))}" stroke-width="3.4" stroke-linecap="round" opacity=".8"/>'
    for k in rng.integers(2, 58, 5):
        if gap and abs(px[k] - gap[0]) < gap[1] * 0.8:
            continue
        for j in range(7):
            o += blade(px[k] + (j - 3) * 4, top[k][1] + 8, h * rng.uniform(0.3, 0.55), (j - 3) * 0.16, 4.5, ["#c9a765", "#b08d4e"][j % 2], sw=1.6)
    return o


def row(kind, cols, x, w, y, hgt, n, rng, gap=None):
    """One row of cover. gap = (centre, half width, factor): lower where the animal looks out."""
    if kind == "sand":
        return dune(x, w, y, hgt, cols[rng.integers(len(cols))], rng, gap)
    o = ""
    xs = x + (np.arange(n) + rng.uniform(0.1, 0.9, n)) / n * w
    for px in rng.permutation(xs):
        h = hgt * rng.uniform(0.7, 1.12)
        if gap:
            h *= lerp(gap[2], 1, min(1, abs(px - gap[0]) / gap[1]) ** 1.5)
        c = cols[rng.integers(len(cols))]
        lean = rng.uniform(-0.32, 0.32)
        if kind in ("gras",):
            o += blade(px, y, h, lean, rng.uniform(7, 12), c)
        elif kind in ("schilf", "wasser"):
            if rng.random() < 0.22:
                o += f'<path d="M{px:.0f} {y:.0f}L{px + lean * 30:.0f} {y - h * 1.1:.0f}" stroke="{INK}" stroke-width="6"/><path d="M{px:.0f} {y:.0f}L{px + lean * 30:.0f} {y - h * 1.1:.0f}" stroke="{c}" stroke-width="2.6"/>'
                o += f'<rect x="{px + lean * 30 - 7:.0f}" y="{y - h * 1.12:.0f}" width="14" height="{h * .24:.0f}" rx="7" fill="#7a5433" stroke="{INK}" stroke-width="2.2"/>'
            else:
                o += blade(px, y, h * 1.05, lean * 0.45, rng.uniform(6, 9), c)
        elif kind == "farn":
            if rng.random() < 0.6:
                o += frond(px, y, h * 1.05, lean * 2.1, c, rng)
        elif kind == "bluete":
            o += flower(px, y, h * 1.02, lean * 0.4, c, rng, ["#d9a23a", "#e0b456", "#c9803a"][rng.integers(3)]) if rng.random() < 0.42 else blade(px, y, h * 0.85, lean, rng.uniform(8, 13), c)
        elif kind == "basalt":
            ww = rng.uniform(20, 32)
            top = y - h
            o += poly([(px - ww, y + 60), (px - ww, top + 9), (px - ww * 0.3, top), (px + ww, top + 12), (px + ww, y + 60)], c, 2.4)
            o += poly([(px + ww * 0.25, y + 60), (px + ww * 0.25, top + 22), (px + ww, top + 12), (px + ww, y + 60)], hexa(tone(rgb(c), 1)), 0) + poly([(px - ww, top + 9), (px - ww * 0.3, top), (px + ww, top + 12), (px + ww * 0.25, top + 22)], hexa(tone(rgb(c), 5)), 1.6)
        else:
            o += rock(px, y, h * rng.uniform(0.6, 0.95), h * 0.8, c, rng)
    return o


def scene(mod, a, x, y, w, h, ss=3):
    C = mod.INFO["catch"]
    kind = C["cover"]
    top, bot, cols = KINDS[kind][:3]
    night = kind in ("farn", "hoehle", "basalt", "sandnacht")
    kind = KINDS[kind][3] if len(KINDS[kind]) > 3 else kind
    rng = np.random.default_rng(C.get("seed", 3))
    ident = "scene"
    base = y + h - 46      # the caption covers the lowest strip
    o = [f'<defs><clipPath id="{ident}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><linearGradient id="{ident}sky" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient></defs>',
         f'<g clip-path="url(#{ident})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{ident}sky)"/>']
    dark = night
    wet = kind in ("wasser", "bach")
    stone = kind in ("geroell", "hoehle", "bach")
    n = {"gras": 46, "schilf": 40, "bluete": 40, "farn": 26, "wasser": 24, "basalt": 22}.get(kind, 15)
    k = {"gras": 1.0, "schilf": 1.05, "bluete": 0.95, "farn": 1.05, "wasser": 0.9, "basalt": 0.95}.get(kind, 0.62)
    far = [hexa(lerp(rgb(c), rgb(top), 0.45)) for c in cols]
    o.append(f'<g opacity=".8">{row(kind, far, x - 30, w + 60, base - h * .22, h * .62 * k, n, rng)}</g>')
    o.append(row(kind, [cols[0], hexa(lerp(rgb(cols[1]), rgb(top), 0.2))], x - 30, w + 60, base - h * 0.08, h * 0.66 * k, n, rng, (x + w * C.get("at", 0.5), w * 0.24, 0.55)))
    cx = x + w * C.get("at", 0.5)
    if not C.get("hidden"):
        v = dict(yaw=C.get("yaw", 30), pitch=C.get("pitch", 6), eye=14)
        lo, hi = a.bounds()
        size = h * 0.88 * C.get("size", 1.0) / (hi[1] - lo[1])
        d = Drawing(a, **v, scale=size, ss=ss, night=0.5 if dark else 0.0, rim=1.0 if dark else 0.0)
        # The share `sink` of the animal stays below the edge of the cover.
        ty = base - h * C.get("edge", 0.42) - (d.h / ss) * (1 - C.get("sink", 0.45)) + 26
        o.append(f'<g transform="translate({cx - d.w / ss / 2 + C.get("dx", 0):.1f} {ty:.1f}) scale({1 / ss:.5f})">{d.svg("peek")}</g>')
    line = base - h * C.get("edge", 0.42)
    if wet:
        o.append(f'<rect x="{x}" y="{line:.0f}" width="{w}" height="{h}" fill="#3f7579" opacity=".86"/><rect x="{x}" y="{line:.0f}" width="{w}" height="{h * .10:.0f}" fill="#8fbfbd" opacity=".35"/>')
        for i in range(4):
            o.append(f'<ellipse cx="{cx:.0f}" cy="{line + 5 + 9 * i:.0f}" rx="{w * (.15 + .075 * i):.0f}" ry="{6 + 5 * i}" fill="none" stroke="#dcefe9" stroke-width="{3.2 - .6 * i:.1f}" opacity="{.85 - .18 * i:.2f}"/>')
        for i in range(9):
            a0 = x + rng.uniform(0, w)
            yy = line + rng.uniform(0.12, 0.4) * h
            o.append(f'<path d="M{a0:.0f} {yy:.0f}h{rng.uniform(30, 90):.0f}" stroke="#dcefe9" stroke-width="2.4" opacity=".45" stroke-linecap="round"/>')
    if C.get("heat"):       # only air and stones move
        g = a.glow
        o.append(f'<ellipse cx="{cx}" cy="{line + 16}" rx="{w * .15}" ry="{h * .13}" fill="{g}" opacity=".95" filter="url(#soft)"/>')
        for i in range(-3, 4):
            hh = h * (0.40 - 0.05 * abs(i))
            o.append(f'<path d="M{cx + i * 40:.0f} {line:.0f}c-16 -{hh * .25:.0f} 16 -{hh * .35:.0f} 0 -{hh * .55:.0f}s14 -{hh * .3:.0f} 2 -{hh * .45:.0f}" stroke="#fff1cf" stroke-width="5" fill="none" opacity=".75" stroke-linecap="round"/>')
        for dx, dy, r in ((-150, 60, 17), (-70, 104, 11), (30, 84, 20), (118, 118, 12), (172, 66, 15)):
            o.append(f'<g transform="translate({cx + dx} {line - dy}) rotate({dx})">' + poly([(-r, 2), (-r * .5, -r * .8), (r * .6, -r * .7), (r, .1 * r), (r * .3, r * .75), (-r * .6, r * .6)], cols[2], 2.2) + "</g>")
    front = (x + w * C.get("at", 0.5), w * 0.26, C.get("gap", 0.62))
    lift = h * C.get("edge", 0.42)
    if wet and kind == "wasser":
        o.append(row("schilf", cols, x - 30, w * 0.24, base + 6, h * 0.95, 11, rng) + row("schilf", cols, x + w * 0.82, w * 0.24, base + 6, h * 0.85, 10, rng))
    elif kind == "bach":
        o.append(row(kind, cols[2:], x - 40, w * 0.34, base + 4, h * 0.52, 5, rng) + row(kind, cols[2:], x + w * 0.74, w * 0.32, base + 4, h * 0.46, 5, rng))
    else:
        o.append(row(kind, cols[1:], x - 30, w + 60, base + 30, lift * 1.25 * (1 if not stone else 0.95), int(n * 0.95), rng, front))
        o.append(row(kind, cols[2:], x - 30, w + 60, base + 60, lift * 0.95, int(n * 0.8), rng, front))
    o.append("</g>")
    return "".join(o)
