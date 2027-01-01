"""Extra tools for the animals of Crystal Hollow and Frost Lake: crystals, cut skins, eyes, and their own hiding places.

Importing this file adds five kinds of cover (kristall, pilz, eisloch, schnee, quelle) to cover.py without changing it."""
import math

import numpy as np

import cover
from cover import INK, blade, frond, poly, rock
from ink import Drawing, Mesh, V, hexa, lerp, loft, look, rgb, rot, tone, unit, skin


# Shapes --------------------------------------------------------------------
def gem(base, tip, r, sides=6, shoulder=0.72, seed=0, foot=0.8, lean=0.35, flat=1.0, up=(0.3, 0.1, 1.0)):
    """Grown crystal: uneven straight sides and a slanted point. uv: u around, v along (shoulder = v 1, point = v 2)."""
    base, tip = V(*base), V(*tip)
    t = unit(tip - base)
    L = np.linalg.norm(tip - base)
    s = unit(np.cross(t, V(*up)))
    o = np.cross(s, t)
    rng = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False) + rng.uniform(-0.16, 0.16, sides) + rng.uniform(0, 1)
    ring = np.cos(a)[:, None] * s + np.sin(a)[:, None] * o * flat
    lo = base + ring * r * foot
    tilt = rng.uniform(0, 2 * np.pi)
    hi = base + t * L * shoulder + ring * r + t * (r * 0.75 * np.cos(a - tilt) * (1 - shoulder) / 0.28)[:, None]
    top = tip + (s * math.cos(tilt) + o * math.sin(tilt) * flat) * r * lean
    v, uv, f, n = [], [], [], 0
    for i in range(sides):
        j = (i + 1) % sides
        for tri, q in (((lo[i], lo[j], hi[j]), ((0, 0), (1, 0), (1, 1))), ((lo[i], hi[j], hi[i]), ((0, 0), (1, 1), (0, 1))),
                       ((hi[i], hi[j], top), ((0, 1), (1, 1), (0.5, 2))), ((lo[j], lo[i], base - t * 0.02), ((1, 0), (0, 0), (0.5, 0)))):
            v += tri; uv += [(x + i, y) for x, y in q]; f.append((n, n + 1, n + 2)); n += 3
    m = Mesh(np.array(v), np.array(f), uv=np.array(uv, float))
    m.tag[:] = rng.random()
    return m


def facets(points, tris, seed=0):
    """Flat cut body. uv = place inside the triangle, so that min(u, v, 1-u-v) is the distance to its edges. tag = one number per facet."""
    p = np.array(points, float)
    v = p[np.array(tris)].reshape(-1, 3)
    n = len(tris)
    rng = np.random.default_rng(seed)
    m = Mesh(v, np.arange(3 * n).reshape(-1, 3), uv=np.tile([[1.0, 0], [0, 1.0], [0, 0]], (n, 1)), tag=np.repeat(rng.random(n), 3))
    return m


def rim(P):
    return np.minimum(np.minimum(P.u, P.v), 1 - P.u - P.v)


def icy(body, edge, glow=None, tip=1.35, line=0.055):
    """Paint for gem(): light edges, a few inner cracks, a shining point."""
    def f(P):
        x = P.u % 1
        out = P.full(body)
        band = (x < line) | (x > 1 - line) | (np.abs(P.v - 1) < line * 0.55)
        P.pick(out, band & (P.v < 2), edge)
        k = (P.u.astype(int) * 7 + (P.tag * 50).astype(int)) % 5
        P.pick(out, (k == 1) & (np.abs(x - 0.34 - 0.30 * P.v) < 0.045) & (P.v > 0.18) & (P.v < 0.86), edge)
        if glow:
            y = P.v - 1 + 0.5 * np.abs(x - 0.5)
            P.pick(out, (P.v > tip) & ~band, glow)
        return out
    return f


def cut(mesh, keep):
    """Keeps only the faces whose middle passes keep(u, v)."""
    uv = mesh.uv[mesh.f].mean(1)
    m = Mesh(mesh.v, mesh.f[keep(uv[:, 0], uv[:, 1])], mesh.n, mesh.uv, mesh.tag)
    m.rest = mesh.rest
    return m


def eye_ring(ring="eye", pupil=0.40, rim_=0.34):
    """Night eye: broad ring, round pupil."""
    def f(P):
        x, y, z = P.rest.T
        out = P.full(ring)
        P.pick(out, (z < rim_) | (np.hypot(x, y) < pupil), "ink")
        return P.pick(out, (x + 0.26) ** 2 + (y - 0.34) ** 2 < 0.018, "shine")
    return f


def eye_slit(ring="eye", w=0.17, rim_=0.30, tilt=0.0):
    """Quick hunter's eye: narrow upright pupil."""
    def f(P):
        x, y, z = P.rest.T
        x = x + tilt * y
        out = P.full(ring)
        P.pick(out, (z < rim_) | ((np.abs(x) / w) ** 1.6 + (np.abs(y) / 0.62) ** 2 < 1), "ink")
        return P.pick(out, (x + 0.34) ** 2 + (y - 0.34) ** 2 < 0.016, "shine")
    return f


def tongue(p, d, up, L, w, thick=0.30, bend=(0, 0, 0), n=9, shape="blade", tag=0.5):
    """One broad feather, tuft or scale."""
    p, d = V(*p), unit(V(*d))
    m = loft([p, p + d * L * 0.5 + V(*bend) * L * 0.25, p + d * L + V(*bend) * L], [w * 0.6, w, 0.0], [w * thick, w * thick, 0.0], up=up, n=n, shape=shape, tip=False)
    m.tag = np.full(len(m.v), tag)
    return m


# Hiding places -------------------------------------------------------------
COLD = {  # sky top, sky bottom, colours back to front
    "kristall": ("#39405e", "#171b2c", ["#3E3568", "#5B3F96", "#3E7FA0", "#343B52"]),
    "pilz": ("#22363f", "#0d1620", ["#2C4A52", "#37545a", "#3d4560", "#23283A"]),
    "eisloch": ("#b9cfdb", "#dfeaef", ["#8FB8C9", "#CFE3EA", "#A9BDCC", "#E6EEF2"]),
    "schnee": ("#a9bfd0", "#dbe6ec", ["#47655A", "#2F4A45", "#3c5a50", "#6B7784"]),
    "quelle": ("#c3cfd2", "#8fa9ac", ["#6B7784", "#6E8C4F", "#587a45", "#D9C8A8"]),
}
DARK = ("kristall", "pilz")


def shard(x, y, h, w, lean, c, rng, glow=None):
    """One standing crystal, three visible sides."""
    t = np.array([math.sin(lean), -math.cos(lean)])
    s = np.array([math.cos(lean), math.sin(lean)])
    b = np.array([x, y])
    m = rng.uniform(-0.25, 0.25)
    sh = h * rng.uniform(0.74, 0.86)
    P = lambda q, r: tuple(b + s * q * w + t * r)
    l0, l1, m0, m1, r0, r1, top = P(-1, -60), P(-1, sh * 0.96), P(m, -60), P(m, sh * 1.04), P(1, -60), P(1, sh * 0.90), P(m * 0.6 + 0.1, h)
    lo, hi = hexa(tone(rgb(c), 1)), hexa(tone(rgb(c), 4))
    o = poly([l0, l1, top, r1, r0], c, 2.4)
    o += poly([m0, m1, r1, r0], lo, 0, 0.95) + poly([l1, top, m1], hi, 0, 1) + poly([m1, top, r1], c, 0)
    o += f'<path d="M{m0[0]:.0f} {m0[1]:.0f}L{m1[0]:.0f} {m1[1]:.0f}L{top[0]:.0f} {top[1]:.0f}M{l1[0]:.0f} {l1[1]:.0f}L{m1[0]:.0f} {m1[1]:.0f}L{r1[0]:.0f} {r1[1]:.0f}" stroke="{hi}" stroke-width="2.2" fill="none" opacity=".85"/>'
    if glow:
        o += f'<path d="M{(b + t * h * .25)[0]:.0f} {(b + t * h * .25)[1]:.0f}L{(b + t * h * .8)[0]:.0f} {(b + t * h * .8)[1]:.0f}" stroke="{glow}" stroke-width="5" stroke-linecap="round" opacity=".9"/>'
    return o


def mushroom(x, y, h, c, rng, lit="#3fb7aa"):
    w, r = h * 0.055 + 3, h * rng.uniform(0.30, 0.42)
    lean = rng.uniform(-0.12, 0.12) * h
    cap = ["#5d4453", "#4f4a68", "#6A4238"][rng.integers(3)]
    top = y - h
    o = poly([(x - w, y + 60), (x - w * .7 + lean, top + r * .3), (x + w * .7 + lean, top + r * .3), (x + w, y + 60)], c, 2.2)
    X = x + lean
    o += f'<path d="M{X - r:.0f} {top + r * .32:.0f}Q{X:.0f} {top + r * .62:.0f} {X + r:.0f} {top + r * .32:.0f}Q{X:.0f} {top + r * .05:.0f} {X - r:.0f} {top + r * .32:.0f}z" fill="{lit}" stroke="{INK}" stroke-width="2"/>'
    for i in range(-4, 5):
        o += f'<path d="M{X + i * r * .05:.0f} {top + r * .24:.0f}L{X + i * r * .21:.0f} {top + r * (.47 - .008 * i * i):.0f}" stroke="#17474a" stroke-width="1.8"/>'
    o += f'<path d="M{X - r:.0f} {top + r * .32:.0f}C{X - r * .9:.0f} {top - r * .3:.0f} {X - r * .2:.0f} {top - r * .42:.0f} {X + r * .1:.0f} {top - r * .38:.0f}S{X + r * .95:.0f} {top - r * .1:.0f} {X + r:.0f} {top + r * .32:.0f}Q{X:.0f} {top + r * .08:.0f} {X - r:.0f} {top + r * .32:.0f}z" fill="{cap}" stroke="{INK}" stroke-width="2.4"/>'
    return o + f'<path d="M{X - r * .7:.0f} {top + r * .02:.0f}Q{X - r * .3:.0f} {top - r * .26:.0f} {X + r * .1:.0f} {top - r * .26:.0f}" stroke="{hexa(tone(rgb(cap), 5))}" stroke-width="4" fill="none" stroke-linecap="round" opacity=".7"/>'


def spruce(x, y, h, c, rng):
    """Young spruce, branches bent down by the snow on them."""
    o = f'<path d="M{x:.0f} {y + 60:.0f}V{y - h:.0f}" stroke="{INK}" stroke-width="8"/><path d="M{x:.0f} {y + 60:.0f}V{y - h:.0f}" stroke="#6B4A35" stroke-width="4"/>'
    n = 6
    for i in range(n):
        t = i / (n - 1)
        yy, w = y - h * (0.10 + 0.78 * t), h * (0.30 * (1 - t) + 0.07)
        for s in (-1, 1):
            k = rng.uniform(0.85, 1.1)
            tipx, tipy = x + s * w * k, yy + w * 0.42
            o += poly([(x, yy - h * .13), (x + s * w * .55, yy - h * .02), (tipx, tipy), (x + s * w * .5, yy + h * .04), (x + s * w * .25, yy + h * .07), (x, yy + h * .03)], hexa(tone(rgb(c), 3 if s < 0 else 1)), 1.8)
            if s < 0 or i % 2:
                o += poly([(x + s * w * .06, yy - h * .10), (x + s * w * .55, yy - h * .025), (x + s * w * .93, tipy - h * .012), (x + s * w * .5, yy + h * .012), (x + s * w * .2, yy - h * .035)], "#E6EEF2" if s < 0 else "#A9BDCC", 1.2)
    return o


def slab(x, y, w, h, rng, c="#CFE3EA"):
    """Broken plate of ice, standing on its edge."""
    k = rng.uniform(-0.35, 0.35) * w
    p = [(x - w, y + 60), (x - w * .9 + k, y - h * .78), (x - w * .1 + k, y - h), (x + w * .8 + k, y - h * .62), (x + w, y + 60)]
    o = poly(p, c, 2.4) + poly([p[2], p[3], p[4], (x + w * .2, y + 60)], "#8FB8C9", 0, 0.95)
    o += poly([p[1], p[2], (x - w * .1 + k, y - h * .82), (x - w * .8 + k, y - h * .62)], "#F2F7F9", 0, 1)
    return o + f'<path d="M{p[2][0]:.0f} {p[2][1]:.0f}L{x + w * .2:.0f} {y + 60:.0f}" stroke="#3F7690" stroke-width="2"/>'


def drift(x, y, w, h, c, rng, shade="#A9BDCC"):
    a = h * rng.uniform(0.8, 1.1)
    o = f'<path d="M{x - w:.0f} {y + 80:.0f}V{y:.0f}C{x - w * .5:.0f} {y - a * .3:.0f} {x - w * .35:.0f} {y - a:.0f} {x:.0f} {y - a:.0f}S{x + w * .6:.0f} {y - a * .1:.0f} {x + w:.0f} {y:.0f}V{y + 80:.0f}z" fill="{c}" stroke="{INK}" stroke-width="2.2"/>'
    return o + f'<path d="M{x:.0f} {y - a + 2:.0f}C{x + w * .35:.0f} {y - a * .9:.0f} {x + w * .6:.0f} {y - a * .1:.0f} {x + w - 2:.0f} {y:.0f}V{y + 80:.0f}H{x + w * .15:.0f}C{x + w * .5:.0f} {y:.0f} {x + w * .2:.0f} {y - a * .6:.0f} {x:.0f} {y - a + 2:.0f}z" fill="{shade}" opacity=".8"/>'


def _row(kind, cols, x, w, y, hgt, n, rng, gap=None, lit=True):
    o = []
    xs = x + (np.arange(n) + rng.uniform(0.1, 0.9, n)) / n * w
    for px in rng.permutation(xs):
        h = hgt * rng.uniform(0.62, 1.12)
        if gap:
            h *= lerp(gap[2], 1, min(1, abs(px - gap[0]) / gap[1]) ** 1.5)
        c = cols[rng.integers(len(cols))]
        if kind == "kristall":
            lean = rng.uniform(-0.28, 0.28)
            o.append(shard(px + 16, y, h * 0.55, h * 0.07 + 5, lean + 0.32, c, rng) + shard(px, y, h, h * 0.085 + 7, lean, c, rng, "#62E6F5" if lit and rng.random() < 0.28 else None) + shard(px - 20, y, h * 0.42, h * 0.06 + 5, lean - 0.38, c, rng))
        elif kind == "pilz":
            if rng.random() < 0.55:
                o.append(mushroom(px, y, h, "#8f8a86", rng))
            else:
                o.append(frond(px, y, h * 0.95, rng.uniform(-0.6, 0.6), c, rng))
        elif kind == "schnee":
            u = rng.random()
            if u < 0.55:
                o.append(spruce(px, y, h * 1.05, c, rng))
            elif u < 0.75:
                o.append(rock(px, y, h * 0.45, h * 0.5, "#6B7784", rng) + drift(px - 6, y - h * .38, h * .36, h * .16, "#E6EEF2", rng).replace(f"V{y - h * .38 + 80:.0f}", f"V{y - h * .38 + 4:.0f}"))
            else:
                o += [blade(px + i * 7, y, h * rng.uniform(0.5, 0.75), (i - 2) * 0.13, 4.5, "#a9926a") for i in range(5)]
        elif kind == "eisloch":
            o.append(slab(px, y, h * 0.5, h * 0.72, rng, c))
        else:
            o.append(rock(px, y, h * rng.uniform(0.6, 0.9), h * 0.7, cols[0], rng) if rng.random() < 0.35 else frond(px, y, h * 1.0, rng.uniform(-0.6, 0.6), cols[1 + rng.integers(2)], rng))
    return "".join(o)


_old = cover.scene


def scene(mod, a, x, y, w, h, ss=3):
    C = mod.INFO["catch"]
    kind = C["cover"]
    if kind not in COLD:
        return _old(mod, a, x, y, w, h, ss)
    top, bot, cols = COLD[kind]
    rng = np.random.default_rng(C.get("seed", 3))
    base = y + h - 46
    at = C.get("at", 0.5)
    cx, line = x + w * at, base - h * C.get("edge", 0.42)
    o = [f'<defs><clipPath id="scene"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><linearGradient id="scenesky" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient></defs>',
         f'<g clip-path="url(#scene)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#scenesky)"/>']
    far = [hexa(lerp(rgb(c), rgb(top), 0.5)) for c in cols[:3]]
    n = {"kristall": 15, "pilz": 20, "schnee": 15, "eisloch": 9, "quelle": 18}[kind]
    if kind == "eisloch":
        o.append(f'<path d="M{x} {line - h * .22:.0f}l{w * .18:.0f} -{h * .2:.0f} {w * .1:.0f} {h * .07:.0f} {w * .2:.0f} -{h * .17:.0f} {w * .22:.0f} {h * .2:.0f} {w * .12:.0f} -{h * .1:.0f} {w * .2:.0f} {h * .15:.0f}V{y + h}H{x}z" fill="#7f95a5"/><rect x="{x}" y="{line - h * .22:.0f}" width="{w}" height="{h}" fill="#dbe7ed"/>')
        o.append(f'<g opacity=".9">{_row(kind, cols, x - 20, w + 40, line - h * .17, h * .30, 12, rng, (cx, w * .3, .3))}</g>')
        # The hole: dark water with a thick, bright broken edge.
        rx, ry = w * C.get("hole", 0.36), h * 0.165
        t = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        r = rng.uniform(0.92, 1.07, 22)
        ring = lambda k, dy: [(cx + math.cos(q) * rx * k * s, line + dy + math.sin(q) * ry * k * s) for q, s in zip(t, r)]
        o.append(poly(ring(1.10, -2), "#F2F7F9", 2.6) + poly(ring(1.0, 6), "#8FB8C9", 2) + poly(ring(0.98, 16), "#1f4d68", 2.4))
        o.append(f'<clipPath id="water"><polygon points="{" ".join(f"{a_:.0f},{b_:.0f}" for a_, b_ in ring(0.98, 16))}"/><rect x="{x}" y="{y}" width="{w}" height="{line + 16 - y:.0f}"/></clipPath>')
    else:
        o.append(f'<g opacity=".75">{_row(kind, far, x - 30, w + 60, base - h * .24, h * .62, n, rng, lit=False)}</g>')
        if kind == "schnee":
            for i in range(5):
                o.append(drift(x + w * (i * .25 + rng.uniform(-.05, .05)), base - h * .20, w * .24, h * .12, "#DCE7ED", rng))
        o.append(_row(kind, cols[:3], x - 30, w + 60, base - h * 0.10, h * 0.62, n, rng, (cx, w * 0.26, 0.45)))
    if kind == "quelle":
        o.append(f'<ellipse cx="{cx:.0f}" cy="{line + h * .16:.0f}" rx="{w * .46:.0f}" ry="{h * .20:.0f}" fill="#D9C8A8" stroke="{INK}" stroke-width="2.4"/><ellipse cx="{cx:.0f}" cy="{line + h * .15:.0f}" rx="{w * .43:.0f}" ry="{h * .17:.0f}" fill="#5f9c9b" stroke="#9a6a44" stroke-width="5"/>')
    dark = kind in DARK
    v = dict(yaw=C.get("yaw", 30), pitch=C.get("pitch", 6), eye=14)
    lo, hi = a.bounds()
    size = h * 0.88 * C.get("size", 1.0) / (hi[1] - lo[1])
    d = Drawing(a, **v, scale=size, ss=ss, night=C.get("night", 0.22) if dark else 0.0, rim=1.0 if dark else 0.0)
    ty = line - (d.h / ss) * (1 - C.get("sink", 0.45)) + 26
    body = f'<g transform="translate({cx - d.w / ss / 2 + C.get("dx", 0):.1f} {ty:.1f}) scale({1 / ss:.5f})">{d.svg("peek")}</g>'
    if dark:        # a soft pool of light behind the animal, so a dark body keeps its outline
        o.append(f'<defs><radialGradient id="pool"><stop stop-color="#9CC7D2" stop-opacity=".62"/><stop offset=".55" stop-color="#8fb7c4" stop-opacity=".30"/><stop offset="1" stop-color="#8fb7c4" stop-opacity="0"/></radialGradient></defs><ellipse cx="{cx + C.get("dx", 0):.0f}" cy="{line - h * .18:.0f}" rx="{w * .36:.0f}" ry="{h * .50:.0f}" fill="url(#pool)"/>')
    if kind == "eisloch":
        o.append(f'<g clip-path="url(#water)">{body}</g>')
        wl = line + 10
        o.append(f'<g clip-path="url(#water)"><rect x="{x}" y="{wl:.0f}" width="{w}" height="{h}" fill="#1f4d68" opacity=".80"/>' + "".join(f'<ellipse cx="{cx + C.get("dx", 0):.0f}" cy="{wl + 4 + 9 * i:.0f}" rx="{w * (.13 + .06 * i):.0f}" ry="{5 + 5 * i}" fill="none" stroke="#dcefe9" stroke-width="2.4" opacity="{.75 - .15 * i:.2f}"/>' for i in range(4)) + "</g>")
        o.append(_row(kind, cols, x - 30, w * 0.27, base + 20, h * 0.42, 3, rng) + _row(kind, cols, x + w * 0.80, w * 0.24, base + 20, h * 0.36, 3, rng))
        o.append("".join(f'<path d="M{cx + sx * w * .1:.0f} {line + h * .19:.0f}l{sx * 60 + 20} {h * .09:.0f} {sx * 30 - 14} {h * .12:.0f}" stroke="#7fa9bd" stroke-width="2.6" fill="none"/>' for sx in (-2, 1, 3)))
        return "".join(o) + "</g>"
    o.append(body)
    front = (cx, w * 0.27, C.get("gap", 0.62))
    if kind == "quelle":
        o.append(f'<ellipse cx="{cx:.0f}" cy="{line + h * .21:.0f}" rx="{w * .43:.0f}" ry="{h * .16:.0f}" fill="#5f9c9b" opacity=".90"/>' + "".join(f'<ellipse cx="{cx:.0f}" cy="{line + h * .09 + 9 * i:.0f}" rx="{w * (.15 + .07 * i):.0f}" ry="{6 + 5 * i}" fill="none" stroke="#eaf6f2" stroke-width="2.4" opacity="{.75 - .15 * i:.2f}"/>' for i in range(4)))
        for i in range(-3, 4):
            o.append(f'<path d="M{cx + i * 118 + 20:.0f} {line + h * .1:.0f}c-22 -{h * .12:.0f} 24 -{h * .18:.0f} 0 -{h * .32:.0f}s20 -{h * .18:.0f} 4 -{h * .28:.0f}" stroke="#f4fafa" stroke-width="{15 - 2 * abs(i)}" fill="none" opacity=".42" stroke-linecap="round"/>')
        o.append(_row(kind, cols, x - 30, w * .30, base + 30, h * .5, 6, rng) + _row(kind, cols, x + w * .78, w * .26, base + 30, h * .45, 5, rng))
        return "".join(o) + "</g>"
    lift = h * C.get("edge", 0.42)
    o.append(_row(kind, cols[1:] if kind != "schnee" else cols[:3], x - 30, w + 60, base + 34, lift * 1.2, n, rng, front))
    if kind == "schnee":
        for i in range(6):
            o.append(drift(x + w * (i * .2 + rng.uniform(-.04, .04)), base + 24, w * .2, lift * .55, "#EDF3F6", rng))
    else:
        o.append(_row(kind, cols[2:], x - 30, w + 60, base + 64, lift * 0.95, int(n * 0.8), rng, front))
    return "".join(o) + "</g>"


cover.scene = scene
