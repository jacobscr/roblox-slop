"""blender -b --factory-startup --python tools/model/hero_pack_high.py -- OUT_DIR [3|4|5 ..] [--form] [--draft] [--count] [--check] [--few | --pictures | --only-pictures]
... -- OUT_DIR --row LOW_DIR        (all six tiers in one picture, LOW_DIR = output of hero_pack.py)
python tools/model/hero_pack_high.py OUT_DIR --sheet [3|4|5 ..]        (puts the pictures together, needs PIL instead of Blender)

The upper backpacks as hero pieces (docs/stil/heldenstuecke.md): "Porthole Pack", "Carousel Pack", "Biosphere Pack".
Templates: docs/konzept-art/pack_N.png. Axes, seat, straps, cloth and files as in hero_pack.py (tiers 0 to 2), which this file builds upon.
No window has a pane (the game takes one opaque mesh): what shows the glass are thick rims, pale strips where the light breaks, and painted back walls.

Differing from the drawings on purpose:
  all  nothing wider than 0.98 to each side (drawn: up to 1.25), nothing below the hips; straps as on tiers 0 to 2; light painted onto what stands around the buds
  3    narrower; a ventilator like on a ship and a few leaves that grew through the seal, so that it is neither washing machine nor eye; the tanks hang under the shoulders of the shell; the window is a door with hinge and latch; gauge on the roof shows how full the pack is; grow lamp
       in the roof of the window; free moss for the last caught animal; warning stripes instead of three orange blocks, which looked like teeth under an eye
  4    smaller wheel, set higher, on a station with platform, railing and warning stripes; the motor drives the toothed ring with a pinion; narrow dark back plate
       and dark legs, so that the white wheel stands out; only three cabins are lit, the hub is not (at most three lights); each cabin grows something else; wind meter
  5    side towers of different height; golden belts as on the other tools of tier 5; the loading arm is a crane above the small tower instead of a folded arm at the
       side, where it met the arms; fan, louvres and gauge instead of two lamps and two equal grilles beside the hatch (a face); lamps in the domes and round the moss,
       their light is painted onto plants and back walls
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.append(str(Path(__file__).parent))
import hero_pack as pk

NAMES = {3: "Porthole Pack", 4: "Carousel Pack", 5: "Biosphere Pack"}
ORIGIN, ARGS, SHEET, TAU = pk.ORIGIN, pk.ARGS, pk.SHEET, math.tau

if not SHEET:
    import numpy as np
    from mathutils.geometry import tessellate_polygon

    h, b, m = pk.h, pk.b, pk.m
    A, unit, hexa, lay, step, noise, line = pk.A, pk.unit, pk.hexa, pk.lay, pk.step, pk.noise, pk.line
    put, flat, on, lathe, block, solid, smooth, finer = pk.put, pk.flat, pk.on, pk.lathe, pk.block, pk.solid, pk.smooth, pk.finer
    pipe, ribbon, webbing, canvas, fit, buckle, body_path, mirror = pk.pipe, pk.ribbon, pk.webbing, pk.canvas, pk.fit, pk.buckle, pk.body_path, pk.mirror
    AXES = pk.AXES
    WHITE, DARK, ORANGE, TIN = pk.WHITE, pk.DARK, pk.ORANGE, pk.TIN
    GOLD, GLASS, MOSS, LEAF, LIGHT = hexa("cc9a3e"), hexa("a9d3dc"), hexa("6f8f4e"), hexa("4f7a46"), A((0.80, 1.0, 0.58))
    at_angle = lambda g, r: (math.cos(math.radians(g)) * r, math.sin(math.radians(g)) * r)


# Forms ------------------------------------------------------------------------------------------------------------------------


def shape(v, f, paint, angle=40, a=None, spot=None):
    """Any body of planes: finds its own edges (they get worn) and inner corners (they get dirty)."""
    v = A(v, float)
    sides = {}
    for q in f:
        n = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
        n, mid = n / max(np.linalg.norm(n), 1e-12), v[list(q)].mean(axis=0)
        for i, j in zip(q, [*q[1:], q[0]]):
            sides.setdefault((min(i, j), max(i, j)), []).append((n, mid))
    edges, nooks = [], []
    for (i, j), pair in sides.items():
        if len(pair) == 2 and pair[0][0] @ pair[1][0] < math.cos(math.radians(28)):
            (edges if (pair[1][1] - pair[0][1]) @ pair[0][0] < 0 else nooks).append((v[i], v[j]))

    def far(rows, p):
        best = np.full(len(p), 9.0)
        for x, y in rows:
            d = y - x
            t = np.clip((p - x) @ d / (d @ d), 0, 1)
            best = np.minimum(best, np.linalg.norm(p - x - t[:, None] * d, axis=1))
        return best

    def place(p, n, q):
        s = SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], d=p[:, 0], fore=n[:, 2], side=n[:, 0], edge=far(edges, p), nook=far(nooks, p), a=q)
        return s

    return solid(v, f, place, paint, a, angle=angle)


def loft(rows, paint, back=True, front=True, hole=None, angle=40):
    """Outlines (counter-clockwise, seen from behind the wearer) stacked along z. hole = an outline cut into the front."""
    n = len(rows[0][1])
    v = [(x, y, z) for z, q in rows for x, y in q]
    f = [(r * n + i, r * n + (i + 1) % n, r * n + n + (i + 1) % n, r * n + n + i) for r in range(len(rows) - 1) for i in range(n)]
    if back:
        f += cover([rows[0][1]], list(range(n)), -1)
    if front:
        top = [(len(rows) - 1) * n + i for i in range(n)]
        if hole:
            top += list(range(len(v), len(v) + len(hole)))
            v += [(x, y, rows[-1][0]) for x, y in hole]
        f += cover([rows[-1][1], *([hole] if hole else [])], top, 1)
    return shape(v, f, paint, angle)


def cover(rings, index, way):
    """Triangles of a flat face with any outline and holes, looking along z * way."""
    flat_ = [q for ring in rings for q in ring]
    out = []
    for t in tessellate_polygon([[(x, y, 0) for x, y in ring] for ring in rings]):
        (ax, ay), (bx, by), (cx, cy) = (flat_[i] for i in t)
        size = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(size) > 1e-9:
            out.append(tuple(index[i] for i in (t if size * way > 0 else t[::-1])))
    return out


def circle(r, n, x=0.0, y=0.0, phase=0.0):
    return [(x + math.cos(i / n * TAU + phase) * r, y + math.sin(i / n * TAU + phase) * r) for i in range(n)]


def slab(q, z0, z1, paint, bevel=0.03, hole=None, back=True):
    """Plate with broken rims, z0 to z1."""
    low = b.inset(q, bevel)
    return loft([(z0, low), (z0 + bevel, q), (z1 - bevel, q), (z1, low)], paint, back, True, hole)


def gear(r, n, high, z0, z1, inner, paint, holes=None, wide=0.5):
    """Toothed ring with a real hole (inner > 0) or toothed wheel."""
    q = []
    for i in range(n):
        for t, k in ((-0.5 * wide, 0), (-0.28 * wide, 1), (0.28 * wide, 1), (0.5 * wide, 0)):
            g = (i + t) / n * TAU
            q.append((math.cos(g) * (r + high * k), math.sin(g) * (r + high * k)))
    if not inner:
        return loft([(z0, q), (z1, q)], paint, angle=30)
    k, hole = len(q), circle(inner, holes or n, phase=0.02)
    e = len(hole)
    v = [(*p, z) for z in (z0, z1) for p in q] + [(*p, z) for z in (z0, z1) for p in hole]
    f = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(2 * k + (i + 1) % e, 2 * k + i, 2 * k + e + i, 2 * k + e + (i + 1) % e) for i in range(e)]
    f += cover([q, hole], [*range(k), *range(2 * k, 2 * k + e)], -1) + cover([q, hole], [*range(k, 2 * k), *range(2 * k + e, 2 * k + 2 * e)], 1)
    return shape(v, f, paint, 30)


def bolt(r, high, paint, at=(0, 0, 0), sides=6):
    return lathe([(r, 0), (r, high * 0.65), (r * 0.72, high), (0, high)], paint, sides, bevel=0, at=at, angle=35)


def bolts(n, r, size, paint, z=0.0, at=(0, 0), phase=0.0, high=0.03):
    return [bolt(size, high, paint, (at[0] + math.cos(i / n * TAU + phase) * r, at[1] + math.sin(i / n * TAU + phase) * r, z)) for i in range(n)]


# Paint ------------------------------------------------------------------------------------------------------------------------


def white(seed, *deco, grime=0.35):
    return b.coat(WHITE, deco, seed=seed, spots=0, grime=grime, fade=0.12, wear=1.6, broken=True)


def orange(seed, *deco):
    return b.coat(ORANGE, deco, seed=seed, spots=0, chips=0.3, grime=0.5)


def dark(seed, *deco):
    return b.metal(DARK, seed, rub=0.6, deco=deco)


def gold(seed):
    return b.metal(GOLD, seed, rub=0.55, turned=0.5, oil=0.7)


def seam(way, where=None):
    """Joint between two sheets: dark line, light lip beside it. way(s) = distance to it."""

    def deco(s, c):
        d, here = way(s), 1.0 if where is None else where(s) * 1.0
        c = lay(c, c * 1.12 + 0.04, 0.6 * here * line(d - 0.014, 0.006))
        return lay(c, c * 0.30, 0.9 * here * line(d, 0.007))

    return deco


def rivets(rows, r=0.013):
    """Painted heads of rivets, rows = (x, y) on planes that look back."""

    def deco(s, c):
        d = np.min([np.hypot(s.x - x, s.y - y) for x, y in rows], axis=0)
        here = np.abs(s.n[:, 1]) > 0.5
        c = lay(c, c * 0.45, 0.8 * here * (1 - step(d, r * 1.2, r * 1.8)))
        return lay(c, TIN * 1.08, 0.9 * here * (1 - step(d, r * 0.8, r * 1.1)))

    return deco


def hazard(where, pitch=0.16):
    """Warning stripes."""

    def deco(s, c):
        here = where(s) * 1.0
        t = ((s.x + s.y + s.z * 0.3) / pitch) % 1
        c = lay(c, ORANGE, here)
        return lay(c, DARK * 0.9, here * (step(t, 0.48, 0.52) * (1 - step(t, 0.97, 1.0))))

    return deco


def moss(seed=0, pale=0.0):
    def paint(s):
        p = s.p
        d, _, who = h.cells(p, 17, seed)
        c = A(MOSS) * (0.98 + 0.14 * noise(p, 4, seed + 1, 2))[:, None]
        c = lay(c, c * 0.62, 0.7 * step(d, 0.25, 0.75))
        c = lay(c, c * 1.3 + (0.05, 0.06, 0.0), 0.6 * (who > 0.62) * (1 - step(d, 0.1, 0.5)))
        return lay(c, c * 1.15 + 0.03, 0.5 * step(s.n[:, 2], 0.4, 1.0))

    return paint


def leafy(seed=0, color=None, veins=5):
    """Blade: dark foot, light tip, a pale midrib, slanting veins."""
    color = LEAF if color is None else A(color)

    def paint(s):
        tone = (s.number * 0.37 + 0.13) % 1
        c = color * (0.9 + 0.25 * tone + 0.06 * noise(s.p, 6, seed))[:, None]
        c = lay(c, c * 0.55, 0.75 * (1 - step(s.t, 0.0, 0.5)))
        c = lay(c, c * 1.4 + (0.10, 0.10, 0.02), 0.65 * step(s.t, 0.45, 1.0))
        u = np.abs(s.u)
        c = lay(c, c * 0.74, 0.55 * ((s.t * veins * 2 - u * 0.9) % 1 < 0.22) * (u > 0.14))
        c = lay(c, c * 1.35 + 0.08, 0.7 * line(u, 0.10))
        return lay(c, c * 1.3 + 0.05, 0.5 * step(u, 0.84, 0.95))

    return paint


def pane(seed=0, low=0.0, high=1.0, deep=0.55):
    """Back of a glass house: cool, light above, dark below, two slanting reflections."""

    def paint(s):
        p = s.p @ AXES.T + A(ORIGIN)
        t = np.clip((p[:, 1] - low) / (high - low), 0, 1)
        c = lay(np.broadcast_to(A(GLASS) * (0.42, 0.46, 0.46), s.p.shape).copy(), A(GLASS) * 0.86, t**1.3)
        c = c * (1 + 0.04 * noise(s.p, 2.5, seed))[:, None]
        k = (p[:, 0] * 0.9 + p[:, 1] * 0.5 + 10) / 0.62 % 1
        c = lay(c, c * 1.18 + 0.06, 0.6 * ((k < 0.16) | ((k > 0.22) & (k < 0.27))))
        return lay(c, c * 0.5, 0.6 * (1 - step(s.edge, 0.0, 0.015)))

    return paint


def glassy(s):
    """Thick rim of glass: deep blue green, the light breaks in a thin line above on the left."""
    c = A(GLASS) * (0.40, 0.47, 0.50) * (1 + 0.04 * noise(s.p, 3, 9))[:, None]
    c = lay(c, c * 1.45, 0.7 * step(s.n[:, 2], 0.2, 0.95))
    far = np.minimum(np.abs(s.g - 132) - 24, 999) * (np.abs(s.g - 132) < np.abs(s.g - 170)) + np.where(np.abs(s.g - 132) < np.abs(s.g - 170), 0, np.abs(s.g - 170) - 5)
    return lay(c, (0.93, 0.98, 1.0), 0.9 * (1 - step(far, -2, 1)) * line(s.r - 0.526, 0.009))


def gleam(row, g0, g1, steps=1):
    """Where the light breaks in a round pane: a pale strip from the lower to the upper rim. row = (radius, y), angles from +x to +z."""
    v = [(*(A((math.cos(g), math.sin(g))) * (r_ - inner)), y) for inner in (0, 0.006) for r_, y in row for g in np.radians(np.linspace(g0, g1, steps + 1))]
    v = [(x, y, z) for x, z, y in v]
    k, n = steps + 1, len(row)
    e = k * n
    f = [(i * k + j, i * k + k + j, i * k + k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(steps)]
    f = [q[::-1] if flip else q for q, flip in [(q, False) for q in f]] + [tuple(e + i for i in q[::-1]) for q in f]
    return solid(v, f, lambda p, n_, a: SimpleNamespace(d=p[:, 1], edge=np.full(len(p), 9.0), nook=np.full(len(p), 9.0)), lambda s: lay(np.broadcast_to(A(GLASS) * 0.98, s.p.shape), (0.90, 0.97, 1.0), 0.45 + 0.4 * np.sin(s.d * 9)), angle=70)


def from_within(parts, low, high, amount=1.0):
    """Light that wells up from the moss: bright green below, deep and dark above. No contact shade, it would put the light out again."""

    def wrap(p):
        old = p["paint"]

        def paint(s):
            c = old(s)
            y = (s.p @ AXES.T + A(ORIGIN))[:, 1]
            t = np.clip((y - low) / (high - low), 0, 1)
            shine = amount * np.exp(-((t / 0.36) ** 1.6))
            c = c * (1 - 0.45 * amount * step(t, 0.25, 0.95))[:, None]
            return lay(c, np.minimum(c * (1.35, 1.55, 1.1) + (0.15, 0.25, 0.06), 1), 0.9 * shine)

        return {**p, "paint": paint, "lit": False}

    return [wrap(p) for p in flat(parts)]


def lit_by(parts, lamps, reach, amount=0.7, tint=(0.78, 1.0, 0.52)):
    """Light painted onto what stands around the lit things (at night only their cores would be seen otherwise)."""
    lamps = A(lamps, float)

    def wrap(p):
        old = p["paint"]

        def paint(s):
            c = old(s)
            q = s.p @ AXES.T + A(ORIGIN)
            near = np.max([np.exp(-((np.linalg.norm(q - a, axis=1) / reach) ** 2)) for a in lamps], axis=0)
            return lay(c, np.minimum(c * (1.15, 1.35, 0.9) + A(tint) * 0.20, tint), amount * near)

        return {**p, "paint": paint}

    return [wrap(p) for p in flat(parts)]


# Garden -----------------------------------------------------------------------------------------------------------------------


def leaf(points, widths, face, paint, number=0.0, keel=0.35, bone=None, hold=0.25):
    """Blade with a keel, three points a ring, a real tip. `bone` bends its upper part."""
    pts = A(points, float)
    n = len(pts)
    ahead = np.gradient(pts, axis=0)
    v, a, f = [], [], []
    for i in range(n - 1):
        fore = unit(ahead[i])
        side = unit(np.cross(fore, A(face, float)))
        up = np.cross(side, fore)
        w = np.interp(i / (n - 1), np.linspace(0, 1, len(widths)), widths)
        v += [pts[i] - side * w, pts[i] + up * w * keel, pts[i] + side * w]
        a += [(i / (n - 1), u, number) for u in (-1, 0, 1)]
    v.append(pts[-1])
    a.append((1.0, 0.0, number))
    f = [q for i in range(n - 2) for q in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4), (3 * i + 2, 3 * i, 3 * i + 3, 3 * i + 5))]
    i = 3 * (n - 2)
    f += [(i, i + 1, i + 3), (i + 1, i + 2, i + 3), (i + 2, i, i + 3)]
    spot = lambda p, nn, q: SimpleNamespace(t=q[:, 0], u=q[:, 1], number=q[:, 2], d=q[:, 0], edge=np.full(len(p), 9.0), nook=np.full(len(p), 9.0))
    p = solid(v, pk.outward(v, f), spot, paint, a, angle=35)
    if bone:
        p["share"] = {bone: lambda q: step(q[:, 0], hold * 0.3, 0.9), "root": lambda q: 1 - step(q[:, 0], hold * 0.3, 0.9)}
    return p


def tuft(at, n, tall, wide, seed, paint, lean=0.35, bone=None, rings=5, spread=0.05, squeeze=1.0, widths=(0.45, 0.95, 1.0, 0.7), clip=None, start=0.0, sweep=TAU, root="root"):
    """Blades out of one foot: three widths, different lengths, bending outwards. squeeze < 1: flat towards the back; clip(points) keeps them inside the glass."""
    out, r = [], np.random.default_rng(seed)
    for i in range(n):
        g = start + sweep * (i + 0.3 * r.random()) / n
        way = A((math.cos(g), 0, math.sin(g) * squeeze))
        long = tall * (0.62 + 0.38 * ((i * 0.618) % 1)) * (1 if i else 1.06)
        l = lean * (0.55 + 0.9 * r.random())
        pts = [A(at, float) + way * (spread + l * long * t**1.8) + A((0, 1, 0)) * long * (t - 0.22 * l * t**3) for t in np.linspace(0, 1, rings)]
        if clip:
            pts = [clip(q) for q in pts]
        w = wide * (0.72, 1.0, 1.25)[i % 3]
        face = unit(way * 0.8 + A((0, 0.25, 0.5)))
        p = leaf(pts, [w * k for k in widths], face, paint, i + seed, bone=bone)
        if bone and root != "root":
            p["share"] = {bone: p["share"][bone], root: p["share"]["root"]}
        out.append(p)
    return out


def mound(r, high, y, paint, sides=12, at=(0, 0, 0), seed=0, rough=0.02):
    def bend(v):
        k = noise(v, 7, seed, 1)
        return v + np.stack([v[:, 0] * 0, v[:, 1] * 0, k * rough * (np.hypot(v[:, 0], v[:, 1]) < r * 0.95)], axis=1)

    return lathe([(r, y), (r * 0.86, y + high * 0.45), (r * 0.5, y + high * 0.88), (0, y + high)], paint, sides, "y", bevel=0, at=at, angle=80, bend=bend)


def glow_part(row, sides, core, rim, at=(0, 0, 0), way="y", **o):
    """Lit body: nearly white in the middle of its length, the colour of the light at the ends."""
    p = lathe(row, None, sides, way, bevel=0, angle=180, **o)
    d = np.linalg.norm(p["v"] - p["v"].mean(axis=0), axis=1)
    p["c"] = lay(np.broadcast_to(A(rim, float), p["v"].shape), core, 1 - step(d / d.max(), 0.35, 1.0))
    return put(p, at)


def blossom(foot, head, size, seed, bone="root", bow=0.10, sides=10, lean=(0, 0, 0)):
    """Lantern flower: a stalk that bows under its lit bud, sepals over it. Returns body, glow, place of the light."""
    foot, head = A(foot, float), A(head, float)
    top = head + A((0, size * 1.3, 0))
    out = unit(A((head[0] - foot[0], 0, head[2] - foot[2])) + 1e-6)
    way = smooth([foot, foot + (top - foot) * 0.45 - out * bow * 0.35, top + A((0, size * 0.7, 0)) - out * size * 1.2, top + A((0, size * 0.55, 0)) - out * size * 0.2, top - A((0, size * 0.1, 0))], 2)
    green = lambda s: lay(A(LEAF) * (1 + 0.1 * noise(s.p, 8, seed))[:, None], A(MOSS) * 1.25, 0.6 * step(s.n[:, 2], 0.0, 0.9))
    stalk = pipe(way, [size * k for k in np.linspace(0.20, 0.12, len(way))], green, 5)
    if bone != "root":
        long = stalk["a"][:, 0].max()
        stalk["share"] = {bone: lambda a: step(a[:, 0], 0.05 * long, 0.6 * long), "root": lambda a: 1 - step(a[:, 0], 0.05 * long, 0.6 * long)}

    def jag(v):
        g = np.arctan2(v[:, 1], v[:, 0])
        rim = np.hypot(v[:, 0], v[:, 1]) > size * 0.6
        return v - np.stack([v[:, 0] * 0, v[:, 1] * 0, size * 0.38 * rim * (np.cos(g * 5) > 0.2)], axis=1)

    calyx = lathe([(0, size * 0.55), (size * 0.72, size * 0.5), (size * 0.82, size * 0.42), (size * 0.55, size * 0.95), (0, size * 1.28)], lambda s: A(LEAF) * (0.85 + 0.35 * (s.d / size) * 0.6)[:, None], 10, "y", bevel=0, bend=jag, angle=40)
    bud = glow_part([(0, -size * 1.0), (size * 0.38, -size * 0.92), (size * 0.72, -size * 0.55), (size * 0.84, -size * 0.05), (size * 0.72, size * 0.42), (size * 0.45, size * 0.6)], sides, (0.96, 1.0, 0.84), (0.62, 0.96, 0.40))
    return [stalk, *on(bone, put(calyx, tuple(head), lean))], on(bone, put(bud, tuple(head), lean)), head


def strap_set(pad, seed, under):
    out = pk.shoulder_straps(0.27, pad, 0, seed, 0.85, under=under)
    pts, ns = body_path([(x, 0.5, -1.3) for x in np.linspace(-0.68, 0.68, 7)], 0.01, 1)
    out.append(ribbon(pts, ns, 0.1, 0.024, webbing(seed + 10)))
    return out + fit(buckle(0.22, 0.17, seed + 12), (0, 0.5, -1.01), (0, 0, -1))


def gauge(r, seed, zone=(-120, -40)):
    """Round dial in a housing, looks along +z. Needle lies on z = 0.045 and stands at 0 = straight up."""
    steel = dark(seed)

    def face(s):
        c = lay(A(WHITE) * (1.04 + 0.03 * noise(s.p, 5, seed))[:, None], steel(s), step(s.r, r * 0.80, r * 0.82))
        g = (s.g - 90 + 180) % 360 - 180  # 0 = up
        here = (np.abs(g) < 132) & (s.r < r * 0.8)
        c = lay(c, ORANGE, 0.95 * here * (s.r > r * 0.56) * (s.r < r * 0.72) * (g > zone[0]) * (g < zone[1]))
        tick = np.abs((g + 15) % 30 - 15) * s.r / 57.3
        return lay(c, DARK * 0.8, 0.9 * here * (s.r > r * 0.5) * (1 - step(tick, 0.005, 0.009)))

    body = [{**lathe([(0, -0.07), (r * 0.9, -0.07), (r, -0.04), (r, 0.055), (r * 0.86, 0.06), (r * 0.82, 0.032), (0, 0.032)], face, 20, bevel=0, angle=40), "fine": 1.5}]
    hand = [b.plate([(-r * 0.09, -r * 0.22), (r * 0.09, -r * 0.22), (0.004, r * 0.66), (-0.004, r * 0.66)], 0.008, lambda s: A(ORANGE) * 0.85 + s.p * 0, 0.002, back=False)]
    hand += [lathe([(r * 0.15, 0), (r * 0.12, 0.014), (0, 0.016)], steel, 8, bevel=0)]
    return body, put(hand, (0, 0, 0.04))


# Tier 3: Porthole Pack --------------------------------------------------------------------------------------------------------


def porthole():
    """A cabin for the back. What stays in mind: the big round window with a garden, in which the last caught animal sits."""
    C, R = A((0, 0.05)), 0.55
    half = [(0.44, -0.86), (0.70, -0.60), (0.705, 0.27), (0.885, 0.45), (0.83, 0.68), (0.45, 0.98)]
    q = half + [(-x, y) for x, y in half[::-1]]
    front, back = b.inset(q, 0.075), b.inset(q, 0.05)
    lines = [seam(lambda s: s.z - 0.40, lambda s: np.abs(s.fore) < 0.5), seam(lambda s: np.abs(s.x) - 0.20, lambda s: (s.y > 0.2) & (s.fore < 0.5)), rivets([(0.66, 0.66), (0.76, 0.46), (-0.66, 0.66), (-0.76, 0.46), (0.36, 0.84), (-0.36, 0.84), (0.50, -0.66), (-0.50, -0.66)]), lambda s, c: lay(c, dark(104)(s), 1.0 * (s.fore > 0.8) * (np.hypot(s.x - C[0], s.y - C[1]) < 0.655))]
    out = finer(loft([(0.10, back), (0.15, q), (0.70, q), (0.79, front)], white(101, *lines), hole=circle(R + 0.02, 24, *C)), 1.1)
    rib = [(x * 1.03 + (0.008 if x > 0 else -0.008), y * 1.028) for x, y in q]
    out.append(loft([(0.565, q), (0.57, rib), (0.63, rib), (0.635, q)], dark(103), False, False))

    # bowl and garden
    light_at = [(0.13, 0.14, 0.72), (0.31, -0.07, 0.74)]
    bowl = lathe([(R + 0.02, 0.80), (R, 0.46), (R * 0.86, 0.30), (R * 0.5, 0.215), (0, 0.19)], pane(105, -0.5, 0.6), 24, bevel=0, at=(*C, 0), angle=70)
    ys = -0.27
    cols, v, f = 9, [], []
    for z in (0.22, 0.34, 0.50, 0.66, 0.80):
        r = np.interp(z, (0.19, 0.22, 0.30, 0.46, 0.8), (0, R * 0.52, R * 0.87, R, R + 0.01))
        for i in range(cols):
            x = -1 + 2 * i / (cols - 1)
            y = ys + 0.05 * (x * x) + 0.035 * math.sin(x * 4 + z * 9) * (1 - x * x) + (0.5 - z) * 0.12 - 0.05 * step(A([z]), 0.7, 0.8)[0]
            v.append((x * math.sqrt(max(r * r - y * y, 0.01)), y + C[1], z))
    for i in range(cols):  # front slope down to the rim
        x = -1 + 2 * i / (cols - 1)
        g = math.radians(-90 + 62 * x)
        v.append((math.cos(g) * (R + 0.01), C[1] + math.sin(g) * (R + 0.01), 0.835))
    f = [(r * cols + i, r * cols + cols + i, r * cols + cols + i + 1, r * cols + i + 1) for r in range(5) for i in range(cols - 1)]
    bed = shape(v, f, moss(107), 80)
    garden = [bed]
    inside = lambda p: A((*(C + unit(p[:2] - C) * min(np.linalg.norm(p[:2] - C), R - 0.05)), np.clip(p[2], 0.27, 0.84)))
    garden += tuft((0.24, ys + 0.02, 0.50), 7, 0.62, 0.052, 5, leafy(109), 0.30, "plants", squeeze=0.55, clip=inside)
    garden += tuft((-0.31, ys + 0.03, 0.42), 6, 0.46, 0.046, 11, leafy(111, hexa("6d8f4a")), 0.45, "plants", squeeze=0.55, clip=inside)
    garden += tuft((-0.02, ys + 0.03, 0.33), 4, 0.34, 0.06, 23, leafy(113, hexa("3f6a4c")), 0.5, "plants", 4, squeeze=0.4, clip=inside)
    glow = []
    for foot, head, size, k in (((0.17, ys + 0.03, 0.62), light_at[0], 0.088, 1), ((0.33, ys + 0.02, 0.68), light_at[1], 0.058, 2)):
        body, lit, _ = blossom(foot, head, size, 115 + k, "plants")
        garden += body
        glow += lit
    for x, y, z, r, k in ((-0.20, ys + 0.045, 0.70, 0.075, 1), (-0.09, ys + 0.02, 0.76, 0.045, 2), (0.42, ys + 0.03, 0.74, 0.05, 3)):  # stones
        garden.append(lathe([(r, -0.03), (r * 0.9, r * 0.35), (r * 0.5, r * 0.62), (0, r * 0.66)], lambda s: lay(A((0.56, 0.57, 0.55)) * (1 + 0.1 * noise(s.p, 12, 3))[:, None], MOSS, 0.5 * step(noise(s.p, 9, 4), 0.1, 0.5)), 7, "y", bevel=0, at=(x, y, z), angle=40))
    # lamp under the roof of the bowl
    angles = np.linspace(58, 122, 8)
    arc = [(*(C + A(at_angle(g, R - 0.022))), 0.70) for g in angles]
    down = [unit(A((-math.cos(math.radians(g)), -math.sin(math.radians(g)), 0.25))) for g in angles]
    housing = ribbon([A(p) - A(d) * 0.02 for p, d in zip(arc, down)], down, 0.085, 0.03, dark(121))
    lamp = ribbon([A(p) + A(d) * 0.008 for p, d in zip(arc, down)], down, 0.035, 0.008, None)
    lamp["c"] = np.broadcast_to(A((0.90, 1.0, 0.76)), lamp["v"].shape).copy()
    glow.append(lamp)
    roof = [(*(C + A((0, R - 0.08))), 0.6), (-0.2, C[1] + R - 0.14, 0.6), (0.2, C[1] + R - 0.14, 0.6)]
    out += finer(lit_by(lit_by([bowl, *garden], light_at, 0.20, 0.75), roof, 0.27, 0.5), 1.25) + [housing]

    # window on its hinge
    def frame(s):
        skin, seal = orange(123)(s), dark(125)(s)
        return np.where((s.r < 0.645)[:, None], seal, skin)

    hatch = [lathe([(0.60, 0.74), (0.685, 0.74), (0.685, 0.875), (0.648, 0.915), (0.64, 0.90), (0.565, 0.90), (0.55, 0.88), (0.55, 0.74)], frame, 32, bevel=0, at=(*C, 0), angle=35)]
    hatch += bolts(10, 0.602, 0.028, white(127), 0.895, C, 0.314, 0.032)

    hatch.append(lathe([(0.55, 0.87), (0.545, 0.94), (0.525, 0.985), (0.502, 1.0), (0.495, 0.985), (0.52, 0.94), (0.53, 0.87)], glassy, 36, bevel=0, at=(*C, 0), angle=60))
    for i, (g, turn_, long, wide) in enumerate(((228, -34, 0.40, 0.062), (238, 6, 0.33, 0.055), (219, -62, 0.30, 0.045), (246, 40, 0.24, 0.042))):  # leaves that found the gap of the seal
        foot, way = A((*(C + A(at_angle(g, 0.528))), 0.94)), A((*at_angle(g + turn_, 1.0), 0))
        pts = [foot + way * long * q + A((0, 0, 1)) * (0.12 * math.sin(min(q * 2.3, 2.0)) * (1 - 0.35 * q)) + A((0, 1, 0)) * 0.10 * q * q for q in np.linspace(0, 1, 6)]
        hatch.append(leaf(pts, [wide * k for k in (0.35, 0.9, 1.0, 0.75)], (0, 0, 1), leafy(117), i + 2))
    hx, hz = -0.72, 0.83
    for y in (-0.17, 0.27):  # two knuckles
        hatch.append(block((0.15, 0.13, 0.07), orange(129), 0.015, (hx + 0.06, y, hz)))
        hatch.append(lathe([(0, -0.065), (0.045, -0.065), (0.045, 0.065), (0, 0.065)], orange(129), 10, "y", bevel=0, at=(hx, y, hz)))
        out.append(block((0.10, 0.34, 0.10), dark(131), 0.02, (hx + 0.005, y * 0 + 0.05, hz - 0.065))) if y < 0 else None
    out.append(lathe([(0, -0.15), (0.042, -0.15), (0.042, 0.15), (0, 0.15)], dark(131), 10, "y", bevel=0, at=(hx, 0.05, hz)))
    out += on("hatch", hatch)
    lx = 0.72
    out.append(block((0.13, 0.26, 0.12), dark(133), 0.025, (lx - 0.005, 0.05, 0.79)))
    latch = [block((0.20, 0.075, 0.04), white(135, lambda s, c: lay(c, ORANGE, 1.0 * (s.x < -0.055))), 0.012, (-0.06, 0, 0.10)), lathe([(0.046, 0), (0.046, 0.123), (0.036, 0.133), (0, 0.133)], dark(137), 10, bevel=0, angle=35)]
    out += on("latch", put(latch, (lx, 0.05, 0.855)))

    # air tanks under the shoulders
    for s in (-1, 1):
        at = (0.832 * s, 0, 0.40)
        r = 0.122
        band = lambda d, c: lay(c, ORANGE, (step(d.d, -0.27, -0.262) * (1 - step(d.d, -0.115, -0.107))))
        out.append(lathe([(0, -0.63), (0.06, -0.63), (r * 0.86, -0.59), (r, -0.53), (r, 0.17), (r * 0.86, 0.235), (0.05, 0.27), (0, 0.27)], white(139 + s, band), 16, "y", bevel=0, at=at, angle=45))
        for y in (-0.42, 0.07):
            out.append(lathe([(r, -0.035), (r + 0.02, -0.03), (r + 0.02, 0.03), (r, 0.035)], dark(141), 16, "y", bevel=0, at=(at[0], y, at[2])))
            out.append(block((0.12, 0.07, 0.10), dark(141), 0.01, (at[0] - 0.13 * s, y, at[2])))
        out.append(lathe([(0.05, 0.26), (0.06, 0.27), (0.06, 0.325), (0.035, 0.335), (0.035, 0.42)], dark(143, lambda q, c: lay(c, ORANGE, (q.r > 0.045) * 1.0)), 8, "y", bevel=0, at=at, angle=35))

    # ventilator like on a ship: fresh air for the garden
    vx, vz, look = -0.57, 0.45, unit(A((-0.62, 0.10, 0.78)))
    out.append(lathe([(0.135, 0.80), (0.135, 0.915), (0.115, 0.935), (0.085, 0.935)], dark(144), 12, "y", bevel=0, at=(vx, 0, vz), angle=35))
    neck = smooth([(vx, 0.86, vz), (vx, 1.08, vz), (vx, 1.20, vz), *(A((vx, 1.245, vz)) + look * q + A((0, 0.055 * math.sin(q * 9), 0)) for q in (0.05, 0.13))], 2)
    out.append(pipe(neck, np.interp(np.linspace(0, 1, len(neck)), (0, 0.5, 0.75, 1), (0.085, 0.087, 0.115, 0.145)), white(146), 12))
    mouth = lambda s: np.where(((s.out < 0) | (s.r < 0.13))[:, None], orange(148)(s) * (0.45 + 0.55 * step(s.d, -0.10, 0.0))[:, None], white(146)(s))
    out += fit(lathe([(0.140, -0.02), (0.168, 0.005), (0.172, 0.03), (0.150, 0.035), (0.11, -0.04), (0, -0.09)], mouth, 14, bevel=0, angle=35), neck[-1], look)
    # roof: gauge and antenna
    out.append(block((0.66, 0.13, 0.42), dark(145), 0.03, (0, 1.005, 0.44)))
    body, hand = gauge(0.125, 147)
    out += put(body, (-0.17, 1.12, 0.60))
    out.append(block((0.16, 0.12, 0.10), dark(145), 0.02, (-0.17, 1.07, 0.55)))
    out += on("needle", put(hand, (-0.17, 1.12, 0.60), (0, 0, 35)))
    ax, az = 0.19, 0.46
    out.append(lathe([(0.075, 1.06), (0.075, 1.09), (0.05, 1.105), (0.05, 1.13), (0, 1.13)], white(149), 10, "y", bevel=0, at=(ax, 0, az)))
    coil = [(0.036, 1.12)] + [p for k in range(4) for p in ((0.05, 1.135 + k * 0.035), (0.034, 1.152 + k * 0.035))]
    mast = smooth([(ax, 1.12, az), (ax + 0.005, 1.35, az + 0.005), (ax + 0.025, 1.65, az + 0.025), (ax + 0.06, 1.97, az + 0.06)], 3)
    rod = pipe(mast, 0.021, dark(151), 7, (True, True))
    long = rod["a"][:, 0].max()
    hi = lambda a: step(a[:, 0], 0.35 * long, 0.75 * long)
    rod["share"] = {"antenna_1": lambda a: 1 - hi(a), "antenna_2": hi}
    out.append(rod)
    out += on("antenna_1", lathe(coil, dark(151), 9, "y", bevel=0, at=(ax, 0, az), angle=30))
    out += on("antenna_2", lathe([(0, -0.055), (0.034, -0.045), (0.056, -0.012), (0.056, 0.018), (0.034, 0.05), (0, 0.06)], orange(153), 10, "y", bevel=0, at=(ax + 0.062, 1.99, az + 0.062), angle=60))

    # foot and pads
    stripes = hazard(lambda s: (s.side == 2) & (s.sign > 0) & (np.abs(s.y) < 0.035) & (np.abs(s.x) < 0.36), 0.12)
    out.append(block((0.90, 0.13, 0.62), dark(155, stripes), 0.03, (0, -0.905, 0.43)))
    for y, w, t in ((0.40, 0.92, 0.5), (-0.36, 1.0, 0.44)):
        out.append(b.bar((w, t, 0.085), canvas(DARK, 157, period=0.035, rough=0.1, dirt=0), 0.025, (0, y, 0.065)))
    out += strap_set(0.088, 161, (-0.3, 0.5))
    bones = [("root", None, ORIGIN, "shell, bowl, tanks, straps"),
             ("hatch", "root", (hx, 0.05, hz), "round window on its hinge; opens with ry from 0 to -85 (further it would reach the arm)", {"limit": [-85, 0], "hinge": "y"}),
             ("latch", "root", (lx, 0.05, 0.855), "handle of the latch; turn it rz 0 to 90 before the window opens", {"limit": [0, 90], "hinge": "z"}),
             ("plants", "root", (0.05, ys + 0.05, 0.5), "upper half of the plants with the lit buds, sways (rz, rx up to 6)", {"turns": "z", "limit": [-4, 4]}),
             ("needle", "root", (-0.17, 1.12, 0.64), "hand of the gauge; fill of the pack: rz from 80 (empty) to -150 (full)", {"limit": [-150, 80], "hinge": "z"}),
             ("antenna_1", "root", (ax, 1.12, az), "antenna on its spring (rx, rz up to 12)"), ("antenna_2", "antenna_1", (ax + 0.02, 1.6, az + 0.02), "upper half of the antenna (rx, rz up to 15)")]
    extra = {"spots": {"guest": {"at": [-0.06, ys + 0.10, 0.62], "radius": 0.17, "purpose": "free moss behind the window: here sits the last caught animal"}}, "swing": {"antenna_1": [6, 0, 6], "antenna_2": [9, 0, 9]}, "poses": {"rest": {"antenna_1": [0, 0, 0], "antenna_2": [0, 0, 0]}, "open": {"latch": [0, 0, 90], "hatch": [0, -80, 0]}}}
    return out, glow, bones, extra


# Tier 4: Carousel Pack --------------------------------------------------------------------------------------------------------


def carousel():
    """A big wheel for the back. What stays in mind: six glass cabins with gardens that stay upright while the wheel turns."""
    C, R, ZP, K = A((0, 0.42)), 0.70, 0.99, 1.2  # middle of the wheel, place and size of the cabins
    teeth, pins = 30, 5
    out, glow = [], []

    # cabins; 0 = the pin they hang on
    lights = []
    for i in range(6):
        at = A((*(C + A(at_angle(90 + 60 * i, R))), ZP))
        bone = f"pod_{i + 1}"
        belt = lambda s: np.where((s.r > 0.212)[:, None], orange(201 + i)(s), np.where((s.d < -0.125)[:, None], dark(203)(s), white(205 + i, grime=0.5)(s)))
        cup = [lathe([(0, -0.15), (0.10, -0.15), (0.16, -0.118), (0.207, -0.024), (0.231, -0.022), (0.231, 0.022), (0.198, 0.024), (0.19, 0.005)], belt, 12, "y", bevel=0, angle=35)]
        green = [mound(0.195, 0.05, 0.005, moss(211 + i), 10, seed=i)]
        for g in (30, 150, 270):
            x, z = math.cos(math.radians(g)), math.sin(math.radians(g))
            cup.append(pipe([(x * 0.204, 0.015, z * 0.204), (x * 0.186, 0.15, z * 0.186), (x * 0.05, 0.258, z * 0.05)], 0.02, white(217), 4))
        cup.append(lathe([(0.062, 0.245), (0.078, 0.26), (0.045, 0.30), (0, 0.312)], dark(219), 7, "y", bevel=0, angle=35))
        inside = lambda q: A((q[0] * min(1, 0.165 / max(np.hypot(q[0], q[2]), 1e-6)), min(q[1], 0.215), q[2] * min(1, 0.165 / max(np.hypot(q[0], q[2]), 1e-6))))
        if i % 2 == 0:  # three cabins carry a light
            green += tuft((0.02, 0.03, -0.01), 7, 0.27, 0.040, 31 + i, leafy(221), 0.55, None, 4, 0.03, clip=inside)
            body, lit, lamp = blossom((-0.05, 0.03, 0.0), (0.0, 0.125, 0.075), 0.064, 223 + i, sides=8, bow=0.05)
            green += body
            glow += on(bone, put(lit, at, size=K))
            lights.append(at + lamp * K)
            green = [*green]
        elif i == 1:  # fern
            green += tuft((0, 0.03, 0), 11, 0.30, 0.036, 41, leafy(225, hexa("6d8f4a"), 9), 0.75, None, 4, 0.02, clip=inside)
        elif i == 3:  # barrel plant with ribs
            rib = lambda v: v * np.column_stack([1 + 0.10 * np.cos(np.arctan2(v[:, 1], v[:, 0]) * 6)] * 2 + [np.ones(len(v))])
            skin = lambda s: lay(A(LEAF) * (1.05 + 0.25 * np.cos(np.radians(s.g) * 6))[:, None], (0.93, 0.92, 0.78), 0.8 * (np.cos(np.radians(s.g) * 6) > 0.9) * ((s.d * 30) % 1 < 0.35))
            for x, z, k in ((-0.05, 0.03, 1.25), (0.095, 0.02, 0.8)):
                green.append(lathe([(0.055 * k, 0.03), (0.082 * k, 0.03 + 0.05 * k), (0.078 * k, 0.03 + 0.10 * k), (0.045 * k, 0.03 + 0.145 * k), (0, 0.03 + 0.155 * k)], skin, 12, "y", bevel=0, at=(x, 0, z), angle=80, bend=rib))
            green += tuft((0.03, 0.03, -0.07), 5, 0.24, 0.036, 47, leafy(227), 0.5, None, 4, 0.02, clip=inside)
        else:  # mushrooms
            cap = lambda s: lay(A((0.87, 0.80, 0.66)) * (1 + 0.05 * noise(s.p, 20, 3))[:, None], A((0.70, 0.42, 0.25)), 0.85 * step(s.fore, 0.15, 0.5) * (h.cells(s.p, 30, 5)[0] > 0.25))
            for x, z, k in ((-0.055, 0.04, 1.35), (0.08, 0.06, 0.9), (0.05, -0.07, 1.15)):
                green.append(lathe([(0.018 * k, 0.03), (0.014 * k, 0.03 + 0.10 * k), (0.062 * k, 0.03 + 0.09 * k), (0.066 * k, 0.03 + 0.105 * k), (0.04 * k, 0.03 + 0.145 * k), (0, 0.03 + 0.158 * k)], cap, 8, "y", bevel=0, at=(x, 0, z), angle=50))
            green += tuft((0.0, 0.03, -0.02), 6, 0.17, 0.034, 53, leafy(229), 0.9, None, 4, 0.05, clip=inside)
        green, cup = finer(put(green, at, size=K), 1.15), finer(put(cup, at, size=K), 1.0)
        if i % 2 == 0:
            green, cup = lit_by(green, lights[-1:], 0.18, 0.8), lit_by(cup, lights[-1:], 0.20, 0.55)
        out += on(bone, green + cup)

    # wheel: toothed ring, spokes, hub, pins of the cabins
    ring = lambda s: np.where((np.hypot(s.x, s.y) < 0.755)[:, None] & (np.abs(s.fore) > 0.5)[:, None], orange(231)(s), dark(233)(s))
    wheel = [gear(0.775, teeth, 0.055, 0.565, 0.625, 0.69, ring, 30, 0.43)]
    for i in range(6):
        g = 90 + 60 * i
        arm = slab([(0.14, -0.085), (0.71, -0.042), (0.71, 0.042), (0.14, 0.085)], 0.60, 0.665, white(235 + i, seam(lambda s: np.abs(s.y) - 0.022, lambda s: (s.fore > 0.8) & (s.x > 0.3) & (s.x < 0.62))), 0.016, back=True)
        wheel += put(arm, (0, 0, 0), (0, 0, g))
        x, y = at_angle(g, R)
        wheel.append(lathe([(0.06, 0.60), (0.06, 0.685), (0.033, 0.70), (0.033, ZP - 0.215 * K), (0, ZP - 0.215 * K)], dark(241), 6, bevel=0, at=(x, y, 0), angle=35))
    hub = lambda s: np.where((s.r > 0.17)[:, None], white(243, seam(lambda q: q.d - 0.64))(s), np.where((s.r > 0.085)[:, None], dark(245)(s), orange(247)(s)))
    wheel.append(lathe([(0.24, 0.56), (0.24, 0.69), (0.20, 0.735), (0.17, 0.735), (0.165, 0.715), (0.088, 0.715), (0.08, 0.775), (0.05, 0.80), (0, 0.80)], hub, 18, bevel=0, angle=35))
    wheel += bolts(6, 0.127, 0.022, white(249), 0.713, phase=TAU / 12)
    out += on("wheel", put(wheel, (*C, 0)))

    # back plate and bearing
    q = [(0.24, -0.74), (0.34, -0.56), (0.34, 0.78), (0.20, 0.95)]
    q = q + [(-x, y) for x, y in q[::-1]]
    marks = [seam(lambda s: np.abs(s.y - 0.42) - 0.40), rivets([(x, y) for x in (-0.27, 0.27) for y in (-0.42, 0.12, 0.72)])]
    out.append(slab(q, 0.10, 0.32, b.metal(DARK * 0.85, 251, rub=0.45, deco=marks), 0.05))
    out.append(lathe([(0.34, 0.31), (0.34, 0.37), (0.20, 0.50), (0.12, 0.50), (0.12, 0.57)], dark(253), 20, bevel=0, at=(*C, 0), angle=35))
    for s in (-1, 1):  # legs of the wheel
        leg = smooth([(0.20 * s, 0.26, 0.40), (0.50 * s, -0.25, 0.42), (0.74 * s, -0.72, 0.46)], 1)
        out.append(pipe(leg, 0.05, dark(257), 8))
        out.append(lathe([(0.075, -0.05), (0.075, 0.05), (0.055, 0.075)], orange(259), 10, "y", bevel=0, at=(0.735 * s, -0.69, 0.46), angle=35))

    # base: box, platform for boarding, warning stripes, steps
    q = [(0.74, -0.97), (0.93, -0.90), (0.93, -0.79), (0.86, -0.725)]
    q = q + [(-x, y) for x, y in q[::-1]]
    stripes = hazard(lambda s: (s.fore > 0.8) & (np.abs(s.y + 0.85) < 0.045) & (np.abs(s.x) > 0.47), 0.13)
    out.append(slab(q, 0.07, 0.98, white(261, stripes, seam(lambda s: np.abs(s.x) - 0.45)), 0.035))
    grate = lambda s: lay(dark(263)(s), b.SOOT, 0.8 * (s.side == 1) * ((s.x / 0.07) % 1 < 0.45) * (np.abs(s.z) < 0.13))
    out.append(block((0.82, 0.075, 0.42), grate, 0.015, (0, -0.70, 0.97)))
    out.append(block((0.50, 0.07, 0.30), dark(265), 0.015, (0, -0.85, 1.06)))
    for s in (-1, 1):  # railing
        rail = smooth([(0.385 * s, -0.68, 1.15), (0.385 * s, -0.56, 1.15), (0.385 * s, -0.52, 1.11), (0.385 * s, -0.52, 0.90), (0.385 * s, -0.56, 0.86), (0.385 * s, -0.68, 0.86)], 1)
        out.append(pipe(rail, 0.018, orange(267), 6))

    # motor with a pinion in the teeth, lower right
    g, far = -42.0, 0.775 + 0.129 + 0.016
    mx, my = C + A(at_angle(g, far))
    coils = [(0.0, 0.20), (0.115, 0.20)] + [q for k in range(3) for q in ((0.135, 0.22 + k * 0.065), (0.135, 0.26 + k * 0.065), (0.112, 0.265 + k * 0.065))] + [(0.112, 0.42), (0.13, 0.43), (0.13, 0.47), (0.05, 0.49), (0.05, 0.56)]
    copper = lambda s: np.where(((s.r > 0.12) & (s.d < 0.41))[:, None], orange(269)(s), dark(271)(s))
    out.append(lathe(coils, copper, 12, bevel=0, at=(mx, my, 0), angle=35))
    out.append(block((0.12, 0.34, 0.16), dark(273), 0.02, (mx, my - 0.22, 0.32)))
    pinion = put(gear(0.095, pins, 0.06, 0.55, 0.64, 0, b.metal(GOLD, 275, rub=0.5), wide=0.6), (0, 0, 0), (0, 0, 180 + g + 36.0))
    pinion += bolts(1, 0, 0.035, dark(277), 0.64)
    out += on("pinion", put(pinion, (mx, my, 0)))

    # batteries, left
    bx, by, tall, r = -0.64, -0.06, 0.62, 0.125
    skin = white(281, lambda s, c: lay(c, ORANGE, 1.0 * (np.abs(s.d - 0.15) < 0.05)), lambda s, c: lay(c, DARK, 1.0 * (np.abs(s.d + 0.17) < 0.03)))
    out.append(lathe([(0, -tall / 2), (r * 0.8, -tall / 2), (r, -tall / 2 + 0.03), (r, tall / 2 - 0.03), (r * 0.8, tall / 2), (0.045, tall / 2), (0.045, tall / 2 + 0.05), (0, tall / 2 + 0.05)], skin, 14, "y", bevel=0, at=(bx, by, 0.26), angle=35))
    out.append(lathe([(r, -0.04), (r + 0.018, -0.035), (r + 0.018, 0.035), (r, 0.04)], dark(283), 14, "y", bevel=0, at=(bx, by, 0.26)))
    out.append(block((0.28, 0.07, 0.26), dark(283), 0.02, (bx, -0.40, 0.26)))
    out.append(block((0.10, 0.33, 0.12), dark(283), 0.02, (bx, -0.58, 0.26)))
    out.append(block((0.24, 0.06, 0.07), dark(283), 0.015, (-0.42, by, 0.24)))
    cable = smooth([(bx, 0.29, 0.26), (bx + 0.01, 0.39, 0.265), (-0.52, 0.45, 0.27), (-0.40, 0.44, 0.27), (-0.32, 0.42, 0.25)], 2)
    out.append(pipe(cable, 0.024, orange(285), 6))

    # wind meter, top left
    wx, wz = -0.33, 0.38
    out.append(block((0.15, 0.24, 0.05), orange(288), 0.014, (wx + 0.06, 0.78, 0.335)))
    out.append(block((0.10, 0.07, 0.12), white(290), 0.016, (wx, 0.84, wz + 0.02)))
    out.append(block((0.10, 0.07, 0.12), white(290), 0.016, (wx, 0.72, wz + 0.02)))
    out.append(lathe([(0.03, 0.66), (0.03, 0.90), (0.02, 0.91), (0.018, 1.86), (0.034, 1.865), (0.034, 1.90), (0, 1.90)], dark(289), 8, "y", bevel=0, at=(wx, 0, wz), angle=35))
    cups = [lathe([(0, 1.895), (0.042, 1.895), (0.045, 1.96), (0.02, 1.99), (0, 1.99)], white(291), 10, "y", bevel=0, angle=35)]
    for i in range(3):
        arm = [pipe([(0.03, 1.93, 0), (0.155, 1.93, 0)], 0.011, dark(289), 5)]
        arm.append(lathe([(0, -0.055), (0.035, -0.045), (0.058, 0.0), (0.05, 0.0), (0.028, -0.032), (0, -0.04)], orange(293), 7, bevel=0, at=(0.165, 1.93, 0), angle=50))
        cups += put(arm, rot=(0, 120 * i, 0))
    out += on("cups", put(cups, (wx, 0, wz)))

    for y, w, t in ((0.52, 0.98, 0.24), (-0.30, 1.02, 0.17), (0.08, 0.56, 0.36)):  # crossbars for the straps, pad for the back
        out.append(b.bar((w, t, 0.085), canvas(DARK, 295, period=0.035, rough=0.1, dirt=0), 0.025, (0, y, 0.065)))
    out += strap_set(0.09, 301, (-0.3, 0.44))
    spin = {"turns": "z", "limit": [-180, 180]}
    bones = [("root", None, ORIGIN, "back plate, base, motor, batteries, straps"), ("wheel", "root", (*C, 0.62), "toothed ring with spokes and hub, turns slowly about the axle (rz)", spin)]
    bones += [(f"pod_{i + 1}", "wheel", (*(C + A(at_angle(90 + 60 * i, R))), ZP), "cabin, hangs on its pin: must turn back as far as the wheel turned (rz = -wheel)", {**spin, "ratio": -1}) for i in range(6)]
    bones += [("pinion", "root", (mx, my, 0.6), f"little wheel of the motor, {teeth // pins} times as fast as the wheel and the other way (rz)", {**spin, "ratio": -teeth // pins}), ("cups", "root", (wx, 1.93, wz), "wind meter, turns about its mast (ry), faster when the wearer runs", {"turns": "y", "limit": [-180, 180]})]
    return out, glow, bones, {"poses": {"rest": {}, "open": {}}, "swing": {}, "apart": ["wheel", *(f"pod_{i + 1}" for i in range(6)), "pinion", "cups"]}


# Tier 5: Biosphere Pack -------------------------------------------------------------------------------------------------------


def tower(r, tall, at, seed, bone, lamps, plants, sides=20, hoops=(0.5,), liner=(200, 340)):
    """Glass house: bowl, belt, ribs, hoops, dome, golden cap with a vent; 0 = upper rim of the belt. `liner` = the back of it, angles from +x to +z."""
    at = A(at, float)
    belt = lambda s: np.where(((s.r > r + 0.012) & (s.d > -0.11))[:, None], gold(seed)(s), white(seed + 1)(s))
    out = [lathe([(r * 0.30, -0.30), (r * 0.62, -0.27), (r + 0.005, -0.12), (r + 0.04, -0.105), (r + 0.04, -0.02), (r + 0.005, 0.0), (r - 0.03, -0.02)], belt, sides, "y", bevel=0, angle=35)]
    way = [(r + 0.002, -0.01), (r + 0.002, tall), *((math.cos(math.radians(g)) * r, tall + math.sin(math.radians(g)) * r) for g in (32, 58, 76))]
    for g in range(30, 390, 60):
        x, z = math.cos(math.radians(g)), math.sin(math.radians(g))
        out.append(pipe([(x * q, y, z * q) for q, y in way], 0.0175 if r > 0.3 else 0.015, white(seed + 2), 4))
    for k in (*hoops, 1.0):
        w = 0.02 if k < 1 else 0.028
        out.append(lathe([(r - 0.008, tall * k - w), (r + 0.022, tall * k - w), (r + 0.022, tall * k + w), (r - 0.008, tall * k + w), (r - 0.008, tall * k - w)], white(seed + 3) if k < 1 else gold(seed + 4), sides, "y", bevel=0, angle=35))
    y = tall + r
    out.append(lathe([(r * 0.28, y - r * 0.10), (r * 0.36, y - r * 0.06), (r * 0.34, y + 0.01), (r * 0.20, y + r * 0.10), (r * 0.15, y + r * 0.11), (r * 0.15, y + r * 0.26), (r * 0.21, y + r * 0.28), (r * 0.19, y + r * 0.38), (0, y + r * 0.40)], lambda s: np.where((s.r < r * 0.215)[:, None] & (s.d > y + r * 0.1)[:, None], dark(seed + 5)(s), gold(seed + 4)(s)), 12, "y", bevel=0, angle=35))
    # back pane
    rows = [(r - 0.02, -0.02), (r - 0.02, tall), *((math.cos(math.radians(g)) * (r - 0.02), tall + math.sin(math.radians(g)) * (r - 0.02)) for g in (32, 58, 78))]
    n = 9
    v = [(math.cos(g) * (q - d), y_, math.sin(g) * (q - d)) for d in (0, 0.012) for q, y_ in rows for g in np.radians(np.linspace(*liner, n))]
    k, e = len(rows), len(rows) * n
    f = [(i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1) for i in range(k - 1) for j in range(n - 1)]
    f += [tuple(e + i for i in q[::-1]) for q in f]
    for j in (0, n - 1):
        f += [q if j else q[::-1] for q in ((i * n + j, i * n + n + j, e + i * n + n + j, e + i * n + j) for i in range(k - 1))]
    glass = shape(v, f, pane(seed + 6, at[1] - 0.1, at[1] + tall + r), 60)
    garden = [glass, mound(r - 0.022, 0.07 if r < 0.3 else 0.10, -0.02, moss(seed + 7), 14, seed=seed)]
    for a, b_ in ((117, 123), (126, 128)) if r > 0.3 else ((112, 118),):
        out.append(gleam([(q - 0.006, y_) for q, y_ in way], a, b_))
    lim = r - 0.055

    def inside(q):
        d = np.hypot(q[0], q[2])
        top = tall + math.sqrt(max(lim * lim - min(d, lim) ** 2, 0)) - 0.02
        return A((q[0] * min(1, lim / max(d, 1e-6)), min(q[1], top), q[2] * min(1, lim / max(d, 1e-6))))

    sun = glow_part([(r * 0.30, 0), (r * 0.18, -r * 0.06), (0, -r * 0.08)][::-1], 10, (0.96, 1.0, 0.86), (0.72, 1.0, 0.5), (0, y - r * 0.105, 0))
    glow, lights = [sun], []
    garden += plants(inside)
    ring = lathe([(r - 0.022, 0.0), (r - 0.05, 0.018)][::-1], None, 18 if r > 0.3 else 14, "y", bevel=0, angle=180)  # lamp all round the moss
    ring["f"] = ring["f"][:, ::-1] if (ring["n"][:, 1].mean() < 0) else ring["f"]
    ring["c"] = np.broadcast_to(A((0.80, 1.0, 0.56)), ring["v"].shape).copy()
    glow.append(ring)
    for i, (foot, head, size) in enumerate(lamps):
        body, lit, lamp = blossom(foot, head, size, seed + 20 + i, bone, sides=9)
        garden += body
        glow += lit
        lights.append(at + lamp)
    garden = lit_by(lit_by(from_within(put(garden, at), at[1], at[1] + tall + r), lights, 0.30 if r > 0.3 else 0.19, 0.8), [at + A((0, y - r * 0.15, 0))], r * 0.9, 0.55)
    return [*lit_by(finer(put(out, at), 1.1), lights, 0.24 if r > 0.3 else 0.17, 0.5), *finer(garden, 1.15)], put(glow, at), lights


def spores(places, seed):
    """Small lit seeds that rise in the air of the houses."""
    out = []
    for i, (x, y, z, r) in enumerate(places):
        out.append(glow_part([(0, -r), (r * 0.95, -r * 0.3), (r * 0.95, r * 0.35), (0, r)], 6, (0.97, 1.0, 0.86), (0.70, 1.0, 0.48), (x, y, z)))
    return out


def biosphere():
    """Three glass houses on a machine. What stays in mind: the towers, each with its own wilderness that glows by night."""
    out, glow = [], []
    main, left, right = (0, -0.19, 0.64), (-0.685, -0.30, 0.405), (0.685, -0.30, 0.405)

    def jungle(inside):
        row = tuft((-0.04, 0.05, 0.02), 9, 1.66, 0.066, 61, leafy(401), 0.16, "plants_main", 6, 0.06, 0.8, clip=inside)
        row += tuft((0.05, 0.05, 0.10), 9, 0.80, 0.058, 67, leafy(403, hexa("6d8f4a")), 0.42, "plants_main", 5, 0.10, 0.8, clip=inside)
        return row + tuft((0.0, 0.05, 0.16), 6, 0.30, 0.05, 71, leafy(405, hexa("3f6a4c")), 0.6, None, 4, 0.12, 0.6, clip=inside)

    def reeds(inside):  # left: thin reeds with brown heads
        row = tuft((0, 0.03, 0), 9, 0.52, 0.018, 73, leafy(407, hexa("7d9a50")), 0.22, "plants_left", 4, 0.05, 1.0, (0.9, 1.0, 0.8), clip=inside)
        for x, z, y in ((-0.07, 0.05, 0.43), (0.06, -0.02, 0.50), (0.02, 0.09, 0.33)):
            row += on("plants_left", [pipe([(x * 0.5, 0.03, z * 0.5), (x, y - 0.05, z)], 0.008, lambda s: A(MOSS) + s.p * 0, 4), lathe([(0, y - 0.06), (0.02, y - 0.05), (0.022, y + 0.03), (0.008, y + 0.045), (0.005, y + 0.085), (0, y + 0.09)], lambda s: A((0.45, 0.28, 0.17)) * (1 + 0.15 * noise(s.p, 30, 3))[:, None], 7, "y", bevel=0, at=(x, 0, z), angle=60)])
        return row

    def fans(inside):  # right: broad leaves like hands
        return tuft((0, 0.03, -0.02), 7, 0.46, 0.075, 79, leafy(409, hexa("47764f"), 7), 0.55, "plants_right", 5, 0.03, 1.0, (0.18, 0.5, 1.25, 0.9), clip=inside)

    for r, tall, at, seed, bone, lamps, plants, hoops in (
        (0.405, 1.58, main, 411, "plants_main", [((-0.06, 0.06, 0.12), (-0.15, 0.95, 0.16), 0.085), ((0.10, 0.06, 0.14), (0.16, 0.60, 0.20), 0.070), ((-0.10, 0.06, 0.20), (-0.17, 0.33, 0.23), 0.055)], jungle, (0.48,)),
        (0.245, 0.50, left, 431, "plants_left", [((-0.02, 0.03, 0.06), (-0.06, 0.24, 0.12), 0.048)], reeds, ()),
        (0.245, 0.76, right, 451, "plants_right", [((0.02, 0.03, 0.06), (0.05, 0.42, 0.10), 0.055)], fans, ()),
    ):
        body, lit, _ = tower(r, tall, at, seed, bone, lamps, plants, 20 if r > 0.3 else 16, hoops, (174, 366))
        out += body
        glow += lit
    for bone, places in (("spores_1", [(0.10, 0.30, 0.86, 0.022), (-0.20, 1.02, 0.70, 0.017), (0.67, 0.22, 0.50, 0.016)]), ("spores_2", [(0.20, 0.78, 0.74, 0.020), (-0.06, 1.25, 0.80, 0.024), (-0.62, 0.02, 0.50, 0.015)]), ("spores_3", [(0.06, 1.48, 0.70, 0.018), (0.24, 0.05, 0.84, 0.016)])):
        glow += on(bone, spores(places, 3))

    # machine foot
    q = [(0.70, -0.97), (0.94, -0.84), (0.94, -0.60), (0.82, -0.49)]
    q = q + [(-x, y) for x, y in q[::-1]]
    marks = [seam(lambda s: np.abs(s.x) - 0.37, lambda s: np.abs(s.fore) > 0.7), seam(lambda s: s.z - 0.45, lambda s: np.abs(s.fore) < 0.5), rivets([(x, y) for x in (-0.86, -0.43, 0.43, 0.86) for y in (-0.60, -0.83)])]
    out.append(finer(slab(q, 0.07, 0.94, white(471, *marks), 0.055), 1.1)[0])
    stripes = hazard(lambda s: (s.side == 2) & (s.sign > 0) & (np.abs(s.y) < 0.03), 0.12)
    out.append(block((1.30, 0.10, 0.80), dark(473, stripes), 0.02, (0, -0.935, 0.52)))
    out.append(block((1.56, 0.09, 0.74), dark(475), 0.025, (0, -0.475, 0.48)))
    for s in (-1, 1):  # seats of the small towers
        out.append(lathe([(0.17, -0.06), (0.17, 0.05), (0.13, 0.09)], gold(477), 14, "y", bevel=0, at=(0.685 * s, -0.47, 0.405), angle=35))
    out.append(lathe([(0.30, -0.06), (0.30, 0.02), (0.24, 0.07)], gold(477), 18, "y", bevel=0, at=(0, -0.45, 0.64), angle=35))

    # airlock in the middle
    lock = (0, -0.735, 0.94)
    skin = lambda s: np.where((s.r > 0.172)[:, None], gold(481)(s), dark(483)(s))
    out.append(lathe([(0.215, -0.02), (0.215, 0.05), (0.19, 0.085), (0.175, 0.085), (0.17, 0.07), (0.128, 0.07), (0.118, 0.03)], skin, 22, bevel=0, at=lock, angle=35))
    out += bolts(8, 0.148, 0.014, white(485), lock[2] + 0.068, lock[:2], 0.39, 0.016)
    for g in (90, 210, 330):
        x, y = at_angle(g, 0.066)
        out.append(b.bar((0.13, 0.03, 0.03), dark(487), 0.006, (lock[0] + x, lock[1] + y, lock[2] + 0.055), (0, 0, g)))
    out.append(bolt(0.032, 0.03, gold(489), (lock[0], lock[1], lock[2] + 0.062), 8))
    glow.append(glow_part([(0.125, 0.032), (0.07, 0.038), (0, 0.04)], 16, (0.95, 1.0, 0.82), (0.66, 0.98, 0.44), lock, "z"))

    # left: fan behind a guard; right: louvres and a gauge
    fx, fy, fz = -0.64, -0.725, 0.935
    shade = lambda s: np.where((s.out < -0.5)[:, None] | (s.r < 0.12)[:, None], A(b.SOOT) + s.p * 0, dark(491)(s))
    out.append(lathe([(0.15, -0.01), (0.15, 0.04), (0.125, 0.045), (0.118, 0.006), (0, 0.006)], shade, 16, bevel=0, at=(fx, fy, fz), angle=35))
    fan = [bolt(0.03, 0.03, orange(493), (0, 0, 0.008), 8)]
    for i in range(4):
        v = [(0.022, -0.014, 0.012), (0.104, -0.045, 0.008), (0.108, 0.02, 0.032), (0.024, 0.014, 0.026)]
        blade = solid(v + [(x, y, z - 0.005) for x, y, z in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], lambda p, n, a: SimpleNamespace(x=p[:, 0], y=p[:, 1], d=p[:, 0], edge=0.108 - p[:, 0], nook=np.full(len(p), 9.0)), b.metal(TIN, 495), angle=30)
        fan += put(blade, rot=(0, 0, 90 * i))
    out += on("fan", put(fan, (fx, fy, fz)))
    for g in (45, 135):
        x, y = at_angle(g, 0.137)
        out.append(pipe([(fx + x, fy + y, fz + 0.035), (fx + x * 0.6, fy + y * 0.6, fz + 0.055), (fx - x * 0.6, fy - y * 0.6, fz + 0.055), (fx - x, fy - y, fz + 0.035)], 0.009, dark(497), 4))
    lx = 0.60
    out.append(block((0.30, 0.25, 0.05), dark(499), 0.015, (lx, -0.725, 0.945)))
    for i in range(4):
        out.append(b.bar((0.25, 0.045, 0.02), white(501 + i), 0.005, (lx, -0.81 + i * 0.056, 0.978), (28, 0, 0)))
    body, hand = gauge(0.072, 505)
    out += put(body, (0.855, -0.67, 0.965)) + on("needle", put(hand, (0.855, -0.67, 0.965), (0, 0, 40)))

    # pipes from the machine into the houses
    for s, top in ((-1, -0.43), (1, -0.43)):
        way = smooth([(0.30 * s, -0.62, 0.90), (0.31 * s, -0.60, 1.03), (0.40 * s, -0.50, 1.05), (0.50 * s, -0.43, 0.96), (0.56 * s, -0.42, 0.72), (0.60 * s, -0.42, 0.56)], 2)
        out.append(pipe(way, 0.030, orange(511), 7))
        out.append(lathe([(0.042, -0.03), (0.046, 0.0), (0.042, 0.035)], dark(513), 8, bevel=0, at=(0.30 * s, -0.62, 0.95), angle=35))

    # spine behind the big house, loading crane on its left shoulder
    q = [(0.28, -0.52), (0.33, -0.46), (0.33, 0.72), (0.24, 0.90)]
    q = q + [(-x, y) for x, y in q[::-1]]
    out.append(slab(q, 0.07, 0.19, white(515, seam(lambda s: np.abs(s.x) - 0.17)), 0.03))
    kx, kz = -0.60, 0.34
    out.append(block((0.48, 0.14, 0.12), dark(517), 0.025, (-0.42, 0.74, 0.16)))
    out.append(block((0.12, 0.12, 0.20), dark(517), 0.02, (kx, 0.74, 0.25)))
    out.append(lathe([(0, 0.63), (0.06, 0.63), (0.075, 0.66), (0.075, 0.83), (0.05, 0.86)], dark(517), 12, "y", bevel=0, at=(kx, 0, kz), angle=35))
    mast = [lathe([(0.052, 0.85), (0.066, 0.86), (0.066, 0.92), (0.042, 0.94), (0.038, 1.54)], white(519, lambda s, c: lay(c, GOLD, 1.0 * (s.d < 0.93))), 10, "y", bevel=0, at=(kx, 0, kz), angle=35)]
    joint = lambda x, y, r, w, paint: lathe([(0, -w / 2), (r, -w / 2), (r, w / 2), (0, w / 2)], paint, 10, bevel=0.01, at=(x, y, kz), angle=35)
    mast.append(joint(kx, 1.57, 0.062, 0.13, orange(521)))
    out += on("crane", mast)
    ex, ey = -0.865, 1.88
    tilt = math.degrees(math.atan2(ey - 1.57, ex - kx))
    long = math.hypot(ex - kx, ey - 1.57)
    boom = put(slab([(0, -0.04), (long, -0.028), (long, 0.028), (0, 0.04)], -0.03, 0.03, white(523), 0.01), (kx, 1.57, kz), (0, 0, tilt))
    boom.append(joint(ex, ey, 0.048, 0.11, orange(525)))
    # push rod under the boom
    boom.append(pipe([(kx - 0.03, 1.50, kz + 0.055), ((kx + ex) / 2 - 0.02, (1.57 + ey) / 2 - 0.05, kz + 0.055)], 0.016, b.metal(TIN, 527), 6, (True, True)))
    out += on("arm", boom)
    hang = [pipe([(ex, ey, kz), (ex, 1.60, kz)], 0.012, dark(529), 5)]
    hang.append(lathe([(0, 1.51), (0.05, 1.52), (0.055, 1.57), (0.03, 1.61), (0, 1.61)], gold(531), 10, "y", bevel=0, at=(ex, 0, kz), angle=35))
    for i in range(3):
        x, z = math.cos(i * TAU / 3 + 0.5), math.sin(i * TAU / 3 + 0.5)
        hang.append(pipe([(ex + x * 0.035, 1.54, kz + z * 0.035), (ex + x * 0.09, 1.48, kz + z * 0.09), (ex + x * 0.085, 1.41, kz + z * 0.085), (ex + x * 0.03, 1.35, kz + z * 0.03)], [0.016, 0.014, 0.012, 0.007], dark(533), 5, (True, True)))
    out += on("claw", hang)

    for y, w, t in ((0.34, 0.92, 0.46), (-0.30, 1.0, 0.34)):
        out.append(b.bar((w, t, 0.065), canvas(DARK, 541, period=0.035, rough=0.1, dirt=0), 0.02, (0, y, 0.05)))
    out += strap_set(0.095, 551, (-0.3, 0.5))
    sway = lambda who, at, far: (who, "root", at, "plants and lit buds of this house, sway (rz)", {"turns": "z", "limit": [-far, far]})
    bones = [("root", None, ORIGIN, "machine, glass houses, straps"), sway("plants_main", (0, -0.14, 0.64), 1.5), sway("plants_left", (-0.685, -0.27, 0.405), 3), sway("plants_right", (0.685, -0.27, 0.405), 3)]
    bones += [(f"spores_{i}", "root", (0, 0.6, 0.7), "lit seeds, drift: move up and down by 0.05, each group at its own pace", {"drift": [0, 0.05, 0]}) for i in (1, 2, 3)]
    bones += [("fan", "root", (fx, fy, fz), "fan of the air plant (rz)", {"turns": "z", "limit": [-180, 180]}), ("needle", "root", (0.855, -0.67, 1.0), "hand of the gauge; fill of the pack: rz from 85 (empty) to -155 (full)", {"limit": [-155, 85], "hinge": "z"}),
              ("crane", "root", (kx, 0.88, kz), "mast of the loading crane (ry)", {"limit": [-10, 60], "hinge": "y"}), ("arm", "crane", (kx, 1.57, kz), "boom (rz)", {"limit": [-15, 15], "hinge": "z"}), ("claw", "arm", (ex, ey, kz), "rope and claw, hang from the end of the boom: turn back as far as the boom turned", {"limit": [-15, 15], "hinge": "z"})]
    return out, glow, bones, {"poses": {"rest": {"claw": [0, 0, 0]}, "open": {"crane": [0, 50, 0], "arm": [0, 0, 12], "claw": [0, 0, -12]}}, "swing": {"claw": [9, 0, 7]}, "apart": ["fan", "claw", "arm"]}


def still_shade(apart, plain=h.contact if not SHEET else None):
    """Contact shade must not show the shadow of things that move on: every named bone is taken aside before the light is measured."""

    def contact(all_, uv, size, reach, samples=48):
        v, first = all_["v"].copy(), 0
        for p in all_["parts"]:
            last = first + len(p["v"])
            if p["bone"] in apart:
                v[first:last] += (0, 0, 8.0 * (1 + apart.index(p["bone"])))
            first = last
        return plain({**all_, "v": v}, uv, size, reach, samples)

    return contact


TIERS = {3: "porthole", 4: "carousel", 5: "biosphere"}


# Build ------------------------------------------------------------------------------------------------------------------------


def build(tier, folder, size=1024, form=False):
    import kit as k

    k.reset()
    name = f"pack_{tier}"
    parts, glow, bones, extra = globals()[TIERS[tier]]()
    parts, glow = flat([p for p in parts if p]), flat(glow)
    room = pk.measure([*parts, *glow])
    rig = m.Rig([(row[0], row[1], tuple(pk.place(row[2])), row[3]) for row in bones])
    all_ = h.whole(pk.seat(parts, rig))
    for i, p in enumerate(all_["parts"]):
        if not np.isfinite(p["n"]).all() or not np.isfinite(p["v"]).all():
            raise RuntimeError(f"broken part {i}")
    if "--count" in ARGS:
        print(" ".join(f"{i}:{len(p['f'])}" for i, p in sorted(enumerate(all_["parts"]), key=lambda q: -len(q[1]["f"]))))
    low, high = all_["v"].min(axis=0), all_["v"].max(axis=0)
    show = lambda q: [round(float(x), 3) + 0.0 for x in q]
    info = {"name": NAMES[tier], "tier": tier, "triangles": len(all_["f"]), "size": show((high - low)[[0, 2, 1]]), "axes": "Roblox: up +Y, front -Z (to the wearer), origin = middle of the back plane of an R15 UpperTorso"}
    print("PARTS", len(parts), "TRIANGLES", len(all_["f"]), "SIZE", info["size"])
    print("ROOM", json.dumps(room))
    if form:
        uv, colors = np.zeros((len(all_["f"]), 3, 2)), np.full((len(all_["v"]), 3), 0.5)
    else:
        h.unwrap = b.unwrap
        h.contact = still_shade(extra.pop("apart", []))
        uv, colors = h.bake(all_, size * 2, folder / f"{name}.png", reach=0.3, strength=0.8, margin=4.0)
        b.halve(folder / f"{name}.png", size)
    h.export(folder, name, all_, uv, colors, rig, info)
    g = h.whole(pk.seat([{**p, "paint": None} for p in glow], rig))
    for p in g["parts"]:
        p.pop("tex", None)
    more = len(g["f"])
    (folder / f"{name}_glow.json").write_text(json.dumps(m.to_json(f"{name}_glow", g, rig, {**info, "triangles": more, "material": "Neon"}), separators=(",", ":")))
    spots = extra.pop("spots", {})
    for q in spots.values():
        q["at"] = show(A(q["at"]) - ORIGIN)
    row = {"name": name, "title": NAMES[tier], **{k_: q for k_, q in info.items() if k_ != "name"}, "glow_triangles": more,
           "seat": {"part": "UpperTorso", "offset": [0, 0, 0.5], "note": "pack CFrame = UpperTorso.CFrame * CFrame.new(0, 0, UpperTorso.Size.Z / 2); made for an UpperTorso of 2 x 1.6 x 1. R6: Torso.CFrame * CFrame.new(0, 0.2, 0.5)"},
           "angles": "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); all zero = as modelled",
           "bones": [{"name": q[0], "parent": q[1], "joint": show(A(q[2]) - ORIGIN), "purpose": q[3], **(q[4] if len(q) > 4 else {})} for q in bones], **extra, **({"spots": spots} if spots else {}), "room": room}
    (folder / f"{name}_rig.json").write_text(json.dumps(row, indent=1))
    print("BUILT", name, len(all_["f"]), "+", more)


def check(folder, tier):
    """How deep moving parts get into the rest of the pack, in the whole way they turn. Points that touch already as modelled do not count."""
    from mathutils.bvhtree import BVHTree

    data = json.loads((folder / f"pack_{tier}.json").read_text())
    rig = json.loads((folder / f"pack_{tier}_rig.json").read_text())
    up = {q["name"]: q["parent"] for q in rig["bones"]}
    names = [q["name"] for q in data["bones"]]
    owner = A([max(w, key=lambda q: q[1])[0] - 1 for w in data["w"]])
    f = A(data["f"])[:, :3]

    def family(n):
        out = {n}
        for _ in up:
            out |= {k_ for k_, q in up.items() if q in out}
        return out

    def depth(group, turns):
        v = A(m.posed(data, turns)[0])
        mine = np.isin(owner, [names.index(n) for n in group])
        rest = f[~mine[f].any(axis=1)]
        tree = BVHTree.FromPolygons([tuple(q) for q in v], [tuple(int(i) for i in q) for q in rest])
        out = np.zeros(len(v))
        for i in np.nonzero(mine)[0]:
            co, n, _, far = tree.find_nearest(tuple(v[i]))
            d = (v[i] - A(co)) @ A(n)
            out[i] = -d if d < 0 and far < 0.2 and abs(d) > 0.7 * far else 0
        return out, v

    poses = []
    swing = rig.get("swing", {})
    if swing:
        for a in (-1, 0, 1):
            for c in (-1, 0, 1):
                poses.append(("swing", next(iter(swing)), {n: [q[0] * a, 0, q[2] * c] for n, q in swing.items()}))
    for q in rig["bones"]:
        lim = q.get("limit")
        if not lim or q.get("ratio") or "pod" in q["name"]:
            continue
        axis = "xyz".index(q.get("turns") or q["hinge"])
        for a in np.linspace(*lim, 7) if lim[1] - lim[0] < 300 else np.arange(0, 120, 7.5):
            turn = [0.0, 0.0, 0.0]
            turn[axis] = float(a)
            turns = {q["name"]: turn}
            for o in rig["bones"]:
                if o.get("ratio") and q["name"] == "wheel":
                    turns[o["name"]] = [0, 0, float(a) * o["ratio"]]
            poses.append((q["name"], q["name"], turns))
            if q["name"] == "wheel":
                poses += [("pod_1 in wheel", "pod_1", turns), ("pinion", "pinion", turns)]
    if rig["poses"].get("open"):
        poses += [("open", next(n for n in rig["poses"]["open"] if n != "latch"), rig["poses"]["open"])]
    best, base = {}, {}
    for label, bone, turns in poses:
        group = family(bone)
        if bone not in base:
            base[bone] = depth(group, {})[0]
        d, v = depth(group, turns)
        d = np.where(base[bone] > 0.0005, 0, d)
        i = int(np.argmax(d))
        if label not in best or d[i] > best[label][0]:
            best[label] = (round(float(d[i]), 3), v[i].round(2).tolist(), {n: q for n, q in turns.items() if not n.startswith("pod")})
    for label, q in best.items():
        print("CHECK", tier, label, *q)


# Pictures ---------------------------------------------------------------------------------------------------------------------

CLOSE = {
    3: [("close_a", (0.0, 0.05, 0.8), 0.85, 196, 8, "Fenster und Garten"), ("close_b", (0.0, 1.1, 0.5), 0.62, 200, 16, "Druckmesser und Antenne"), ("close_c", (0.72, 0.0, 0.6), 0.62, 228, 8, "Riegel und Lufttank"), ("close_d", (-0.72, 0.0, 0.6), 0.62, 130, 8, "Scharnier")],
    4: [("close_a", (0.0, 1.05, 0.9), 0.62, 200, 10, "Gondel"), ("close_b", (0.45, -0.25, 0.6), 0.62, 215, 6, "Motor und Zahnkranz"), ("close_c", (-0.65, -0.1, 0.5), 0.72, 140, 8, "Batterien"), ("close_d", (0.0, -0.65, 0.9), 0.72, 200, 18, "Einstieg")],
    5: [("close_a", (0.0, 1.1, 0.7), 0.85, 200, 8, "Hauptturm"), ("close_b", (0.0, -0.65, 0.95), 0.75, 190, 10, "Luftschleuse"), ("close_c", (0.65, 0.15, 0.5), 0.72, 215, 10, "Seitenturm"), ("close_d", (-0.68, 1.35, 0.3), 0.72, 165, 8, "Ladekran")],
}
POSE = {3: ({"hatch": [0, -80, 0], "latch": [0, 0, 90], "antenna_1": [8, 0, -8], "antenna_2": [10, 0, -10], "needle": [0, 0, -90], "plants": [0, 0, 5]}, "Fenster offen, Antenne federt"),
        4: ({"wheel": [0, 0, 37], **{f"pod_{i}": [0, 0, -37] for i in range(1, 7)}, "pinion": [0, 0, -222], "cups": [0, 50, 0]}, "Rad 37° weiter, Gondeln aufrecht"),
        5: ({"crane": [0, 50, 0], "arm": [0, 0, 12], "claw": [0, 0, -12], "fan": [0, 0, 30], "needle": [0, 0, -100], "plants_main": [0, 0, 1.5], "plants_left": [0, 0, -3], "spores_1": [0, 0, 0]}, "Kran schwenkt aus")}
LAMPS = {3: [((0.25, 0.05, 1.0), 2.5)], 4: [((0.0, 1.25, 1.25), 1.6), ((-0.66, 0.1, 1.25), 1.6), ((0.66, 0.1, 1.25), 1.6)], 5: [((-0.1, 0.5, 1.25), 2.5), ((-0.68, 0.0, 0.95), 1.0), ((0.68, 0.1, 0.95), 1.0), ((0, -0.73, 1.2), 1.0)]}


def pack_object(folder, tier, kind, turns=None, at=0.0):
    data = json.loads((folder / f"pack_{tier}.json").read_text())
    for name in ("", "_glow"):
        path = folder / f"pack_{tier}{name}.json"
        if not path.exists():
            continue
        ob = h.stand(json.loads(path.read_text()), turns)
        ob.location.x = -at
        ob.data.materials.clear()
        if kind == "black":
            mat = h.flat_stuff((0, 0, 0))
        elif name:
            mat = h.stuff("Glow", vertex=True, shine=2.2 if kind == "night" else 1.0)
        else:
            mat = h.stuff("Clay", (0.42, 0.41, 0.39)) if kind == "form" else h.stuff("Paint", picture=folder / f"pack_{tier}.png")
        ob.data.materials.append(mat)


def shots(folder, tier, views, kind="done", size=620, reach=2.3, middle=(0, 0.5, 0.1), worn=None, turns=None, tag=""):
    import bpy
    import kit as k

    k.reset()
    scene, camera = pk.set_stage(kind == "night", worn is not None)
    if kind == "black":
        world = scene.world.node_tree.nodes["Background"]
        world.inputs[0].default_value, world.inputs[1].default_value = (0.9, 0.9, 0.88, 1), 1
    pack_object(folder, tier, kind, turns)
    if worn is not None:
        pk.body_object(worn)
    if kind == "night":
        for at, power in LAMPS[tier]:
            light = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
            light.data.energy, light.data.color, light.data.shadow_soft_size = power, (0.72, 1, 0.45), 0.1
            light.location = tuple(pk.place(at))
            bpy.context.collection.objects.link(light)
    for view in views:
        name, at, r, yaw, pitch = view[:5] if isinstance(view, tuple) else (view, middle, reach, *pk.TURNS[view])
        h.around(scene, camera, tuple(pk.place(at)), r, [(name, yaw, pitch)], size, lambda n: folder / "shots" / f"pack_{tier}_{kind}{tag}_{n}.png")


def pictures(folder, tier, form, few):
    (folder / "shots").mkdir(exist_ok=True)
    kind = "form" if form else "done"
    body, near = {"middle": (0, -0.3, -0.1), "reach": 3.6}, {"middle": (0, 0.45, -0.1), "reach": 2.3}
    shots(folder, tier, ["back", "slant", "side"], "black", 420)
    if few:
        shots(folder, tier, ["back", "slant", "side", "left"] + CLOSE[tier][:2], kind)
        shots(folder, tier, ["back", "slant"], kind, 620, tag="_near", worn=0.0, **near)
        if not form:
            shots(folder, tier, ["back", "slant"], "night")
        return
    shots(folder, tier, ["back", "slant", "left", "side", "other", "front", "top", "below"] + CLOSE[tier], kind)
    shots(folder, tier, ["back", "slant", "side", "front"], kind, tag="_worn", worn=0.0, **body)
    shots(folder, tier, ["front_slant", "back"], kind, tag="_near", worn=0.0, **near)
    shots(folder, tier, ["slant", "side"], kind, tag="_run", worn=50.0, **body)
    shots(folder, tier, ["slant"], kind, tag="_pose", worn=0.0, turns=POSE[tier][0], **near)
    if not form:
        shots(folder, tier, ["slant", "back"], "night")
        shots(folder, tier, ["slant"], "night", tag="_worn", worn=0.0, **body)


def row(folder, low):
    """All six tiers beside each other, from behind and from the side."""
    import bpy
    import kit as k

    (folder / "shots").mkdir(exist_ok=True)
    k.reset()
    scene, camera = pk.set_stage(False, True)
    for i in range(6):
        pack_object(low if i < 3 else folder, i, "done", at=(i - 2.5) * 4.5)
        pk.body_object(0.0, (i - 2.5) * 4.5)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 27.0
    scene.render.resolution_x, scene.render.resolution_y = 2700, 640
    camera.location = (0, 30, 2.7)
    camera.rotation_euler = (math.radians(85), 0, math.pi)
    scene.render.filepath = str(folder / "shots" / "row_back.png")
    bpy.ops.render.render(write_still=True)
    k.reset()
    scene, camera = pk.set_stage(False, True)
    for i in range(6):
        pack_object(low if i < 3 else folder, i, "done")
        pk.body_object(0.0)
        h.around(scene, camera, tuple(pk.place((0, -0.05, 0.1))), 3.0, [("s", 212, 10)], 450, lambda n: folder / "shots" / f"row_slant_{i}.png")
        for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"]:
            bpy.data.objects.remove(ob)


# Sheet ------------------------------------------------------------------------------------------------------------------------

NOTE = {
    3: "Bewusst anders als die Zeichnung: schmaler, Tanks sitzen unter den Schultern der Schale, Fenster öffnet am Scharnier, Druckmesser als Füllanzeige, Glas als dicker Rand, Mooslichtung für das Tier.",
    4: "Bewusst anders als die Zeichnung: kleineres Rad auf einer Station mit Einstieg, Ritzel greift in den Zahnkranz, nur drei Gondeln leuchten, Nabe ohne Licht, Windmesser.",
    5: "Bewusst anders als die Zeichnung: Seitentürme verschieden hoch, goldene Gürtel, Ladekran über dem kleinen Turm, Lüfter und Gitter statt zwei Lampen (kein Gesicht), Rückwand in den Türmen.",
}


def sheet(folder, tier):
    from PIL import Image, ImageDraw, ImageFont

    font = lambda size, bold=False: ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf" % ("b" if bold else ""), size)
    rig = json.loads((folder / f"pack_{tier}_rig.json").read_text())
    art = Image.open(Path(__file__).parents[2] / f"docs/konzept-art/pack_{tier}.png").convert("RGB")
    shot = lambda n: Image.open(folder / "shots" / f"pack_{tier}_{n}.png").convert("RGB")
    wide, gap, box = 2000, 12, pk.BOXES
    rows = [
        (470, [(art.crop(box["vorn"]), "Vorlage"), (shot("done_back"), "von hinten"), (art.crop(box["seite"]), "Vorlage, Seite"), (shot("done_side"), "Seite")]),
        (470, [(art.crop(box["schräg"]), "Vorlage, schräg"), (shot("done_slant"), "schräg"), (shot("done_left"), "schräg links"), (shot("done_other"), "andere Seite")]),
        (300, [(art.crop(box["black"]), "Umriss der Vorlage"), (shot("black_back"), "Umriss"), (shot("black_side"), "Seite"), (shot("black_slant"), "schräg")]),
        (480, [(shot("done_" + c[0]), c[5]) for c in CLOSE[tier]]),
        (480, [(shot("done_worn_back"), "getragen, von hinten"), (shot("done_worn_slant"), "getragen, schräg"), (shot("done_worn_side"), "getragen, Seite"), (shot("done_worn_front"), "getragen, von vorn")]),
        (480, [(shot("done_near_front_slant"), "Gurte"), (shot("done_near_back"), "nah von hinten"), (shot("done_run_slant"), "Arme 50° geschwungen"), (shot("done_run_side"), "Arme 50°, Seite")]),
        (480, [(shot("done_top"), "von oben"), (shot("done_below"), "von unten"), (shot("done_front"), "Seite zum Träger"), (shot("night_slant"), "Nacht")]),
        (480, [(shot("night_back"), "Nacht, von hinten"), (shot("night_worn_slant"), "Nacht, getragen"), (Image.open(folder / f"pack_{tier}.png").convert("RGB"), "Textur 1024"), (shot("done_pose_slant"), POSE[tier][1])]),
    ]
    rows = [(min(tall, int((wide - gap * (len(cells) + 1)) / sum(i.width / i.height for i, _ in cells))), cells) for tall, cells in rows]
    page = Image.new("RGB", (wide, 90 + sum(t + gap for t, _ in rows) + 60), (24, 27, 33))
    pen = ImageDraw.Draw(page)
    pen.text((gap * 2, 16), f"{NAMES[tier]}  ·  Rucksack, Stufe {tier}", (255, 214, 120), font(40, True))
    q = rig["room"]
    pen.text((820, 30), f"{rig['triangles']} + {rig['glow_triangles']} Dreiecke   {rig['size']} Studs mit Gurten   Abstand Arm R15 {q['arm_r15'][0]}, R6 {q['arm_r6'][0]}, Kopf {q['head']}", (200, 204, 210), font(22))
    y = 90
    for tall, cells in rows:
        x = (wide - sum(int(tall * i.width / i.height) + gap for i, _ in cells) + gap) // 2
        for image, caption in cells:
            image = image.resize((int(tall * image.width / image.height), tall), Image.LANCZOS)
            page.paste(image, (x, y))
            pen.rectangle((x, y, x + pen.textlength(caption, font(19)) + 14, y + 28), fill=(24, 27, 33))
            pen.text((x + 7, y + 1), caption, (236, 236, 230), font(19))
            x += image.width + gap
        y += tall + gap
    pen.text((gap * 2, y + 8), NOTE[tier], (255, 214, 120), font(19))
    page.save(folder / f"pack_{tier}_sheet.jpg", quality=90)


def row_sheet(folder):
    from PIL import Image

    top = Image.open(folder / "shots/row_back.png").convert("RGB")
    page = Image.new("RGB", (top.width, top.height + 456), (24, 27, 33))
    page.paste(top, (0, 0))
    for i in range(6):
        page.paste(Image.open(folder / f"shots/row_slant_{i}.png").convert("RGB").resize((444, 444), Image.LANCZOS), (3 + i * 450, top.height + 6))
    page.save(folder / "row.png")


if __name__ == "__main__":
    folder = Path(ARGS[0])
    folder.mkdir(parents=True, exist_ok=True)
    tiers = [int(x) for x in ARGS[1:] if x.isdigit()] or sorted(NAMES)
    if SHEET:
        for t in tiers:
            sheet(folder, t)
        if (folder / "shots/row_back.png").exists():
            row_sheet(folder)
    else:
        for t in tiers if "--row" not in ARGS else []:
            if "--only-pictures" not in ARGS:
                build(t, folder, 512 if "--draft" in ARGS else 1024, "--form" in ARGS)
            if "--check" in ARGS:
                check(folder, t)
            if "--pictures" in ARGS or "--few" in ARGS or "--only-pictures" in ARGS:
                pictures(folder, t, "--form" in ARGS, "--few" in ARGS)
        if "--row" in ARGS:
            row(folder, Path(ARGS[ARGS.index("--row") + 1]))
