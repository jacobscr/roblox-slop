"""blender -b --factory-startup --python tools/model/hero_beamer.py -- OUT_DIR [0|5] [--small]

The player's Beamer as hero pieces (docs/stil/heldenstuecke.md): tier 0 "Can Lamp", tier 5 "Heliograph".
Templates: docs/konzept-art/beamer_0.png and beamer_5.png, their measures: tools/concept/beamer.mjs (right = +X, up = +Y, front = +Z).
The forms are written in those axes and measures; `seat` turns them into studs with front = -Y, up = +Z, origin = middle of the grip.

Out: beamer_N.json + beamer_N.png (one mesh, one texture), beamer_N_glow.json (Neon, vertex colours only), beamer_N_rig.json (bones, poses, grip, tip).
Every part carries its own paint: the form knows its edges and corners, so wear sits on the edges and grime in the corners.
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import meadow_animals_a as m

A, unit, hexa, lay, step, noise, line = np.array, m.unit, m.hexa, h.lay, h.step, h.noise, h.line
TAU = math.tau
NAMES = {0: "Can Lamp", 5: "Heliograph"}
SCALE = {0: 1.0, 5: 0.58}  # as in the template
GRIP = {0: (0, -1.580, 0.270), 5: (0, -2.835, -0.3)}  # middle of the wrapped or ribbed stretch, in the measures of the template
LEAN = {0: -9.0, 5: 0.0}  # the stick of the can lamp leans: its foot points a little forward
TIP = {0: (0, 0, 0.56), 5: (0, 0, 0.78)}
AXES = A([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # template -> Blender

WHITE, DARK, ORANGE, FOIL, MIRROR = hexa("d9d6ca"), hexa("33383e"), hexa("cf6a2c"), hexa("cc9a3e"), hexa("a4c4cf")
TIN, WOOD, CLOTH = hexa("a9aca6"), hexa("8b6a47"), hexa("c8b78f")
BARE, SOOT, GRIME, RUST, PRIMER, COPPER = hexa("aab0b4"), hexa("1e2126"), hexa("5a4f42"), hexa("8a4f2c"), hexa("7b7468"), hexa("b8662f")


# Forms: every one returns a part of hero.py ----------------------------------------------------------------------------------


def turn(rot):
    x, y, z = (math.radians(a) for a in rot)
    X = A([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Y = A([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Z = A([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Z @ Y @ X


def solid(v, f, spot, paint, a=None, angle=50):
    """Part whose planes stay planes. spot(p, n, a) = the place in the words of the form, paint(s) = its colour."""
    p = m.part(A(v, float), f, (0.5, 0.5, 0.5), np.ones((len(v), 1)))
    p["a"] = A(a, float) if a is not None else np.zeros((len(v), 1))
    p = h.crisp(p, angle)
    p.update(spot=spot, paint=paint, turn=np.eye(3), at=np.zeros(3), size=1.0, bone="root")
    return p


def finer(parts, share):
    """This many times the texels per stud: more for what everybody looks at, less for what hides."""
    return [{**p, "fine": share} for p in flat(parts)]


def put(parts, at=(0, 0, 0), rot=(0, 0, 0), size=1.0, matrix=None):
    """Scale, turn (x, then y, then z), shift; the paint keeps the places of the unmoved form."""
    r = turn(rot) if matrix is None else matrix
    return [{**p, "v": p["v"] * size @ r.T + A(at, float), "n": p["n"] @ r.T, "turn": r @ p["turn"], "at": r @ p["at"] * size + A(at, float), "size": p["size"] * size} for p in flat(parts)]


def flat(parts):
    return [parts] if isinstance(parts, dict) else [q for p in parts for q in flat(p)]


def on(bone, parts):
    return [{**p, "bone": bone} for p in flat(parts)]


def seat(parts, tier, rig):
    """Into studs, with the middle of the grip as origin; gives every part its weights and its `tex`."""
    done = []
    for p in put(put(parts, at=-A(GRIP[tier])), size=SCALE[tier], matrix=AXES):
        w = np.zeros((len(p["v"]), len(rig.names)))
        w[:, rig.names.index(p["bone"])] = 1

        def tex(q, n, a, p=p):
            s = p["spot"]((q - p["at"]) @ p["turn"] / p["size"], n @ p["turn"], a)
            s.p, s.n, s.size = q, n, p["size"]  # patterns and light are in studs, d x y z r in the measures of the form
            s.edge, s.nook = s.edge * p["size"], s.nook * p["size"]
            return p["paint"](s)

        done.append({**p, "w": w, "tex": tex})
    return done


def corners(row, bevel):
    """Cuts the corners of a profile. Returns points, outer corners, inner corners."""
    out, edges, nooks = [], [], []
    row = [A(q[:2], float) for q in row]
    for i, q in enumerate(row):
        if i in (0, len(row) - 1):
            out.append(q)
            continue
        a, b = row[i - 1] - q, row[i + 1] - q
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        cross = (-a[0] * b[1] + a[1] * b[0]) / (la * lb)  # negative = the corner sticks out
        bend = math.degrees(math.acos(np.clip(-(a @ b) / (la * lb), -1, 1)))
        if bend >= 33:
            (edges if cross < 0 else nooks).append(q)
        c = min(bevel, la * 0.4, lb * 0.4)
        out += [q + a / la * c, q + b / lb * c] if cross < 0 and bend > 50 and bevel else [q]
    return out, edges, nooks


def near(points, x, y):
    return np.min([np.hypot(x - q[0], y - q[1]) for q in points], axis=0) if points else np.full(len(x), 9.0)


def lathe(row, paint, sides=24, way="z", bevel=0.015, phase=0.0, bend=None, angle=50, at=(0, 0, 0)):
    """Turned body along z (or x, y, -y). row = (radius, along) as in the template, from back to front on the outside. bend(points) = dents."""
    pts, edges, nooks = corners([(z, r) for r, z in row], bevel)
    g = np.arange(sides) / sides * TAU + math.radians(phase)
    v, f, first = [], [], []
    for d, r in pts:
        first.append(len(v))
        v += [(0, 0, d)] if r < 1e-6 else [(math.cos(x) * r, math.sin(x) * r, d) for x in g]
    for i in range(len(pts) - 1):
        a, b = pts[i][1] >= 1e-6, pts[i + 1][1] >= 1e-6
        for j in range(sides):
            n = (j + 1) % sides
            f.append((first[i] + j * a, first[i] + n * a, first[i + 1] + n * b, first[i + 1] + j * b))

    def spot(p, n, a):
        x, y, d = p.T
        r = np.hypot(x, y)
        o = (n[:, 0] * x + n[:, 1] * y) / np.maximum(r, 1e-9)  # 1 = looks outwards, 0 = end face, -1 = inside
        part_ = TAU / sides
        r = r * np.cos((np.arctan2(y, x) - math.radians(phase)) % part_ - part_ / 2) / math.cos(part_ / 2)  # round lines stay round on the flat sides
        return SimpleNamespace(d=d, r=r, g=np.degrees(np.arctan2(y, x)) % 360, x=x, y=y, out=o, fore=n[:, 2], edge=near(edges, d, r), nook=near(nooks, d, r))

    part = solid(bend(A(v, float)) if bend else v, f, spot, paint, angle=angle)
    return put(part, at, {"z": (0, 0, 0), "y": (-90, 0, 0), "-y": (90, 0, 0), "x": (0, 90, 0), "-x": (0, -90, 0)}[way])[0]


def drum(r, long, paint, bevel=0.03, **o):
    b = min(bevel, r * 0.5, long * 0.49)
    return lathe([(0, -long / 2), (r, -long / 2), (r, long / 2), (0, long / 2)], paint, bevel=b, **o)


def bar(size, paint, bevel=0.03, at=(0, 0, 0), rot=(0, 0, 0)):
    """Box whose four long edges are broken, for parts that are only seen from the side."""
    half = A(size, float) / 2
    o = int(np.argmax(half))
    i, j = (o + 1) % 3, (o + 2) % 3
    c, v = min(bevel, half.min() * 0.6), []
    for e in (-1, 1):
        for a, b in ((-1, -c), (-c, -1), (c, -1), (1, -c), (1, c), (c, 1), (-c, 1), (-1, c)):
            q = np.zeros(3)
            q[o] = e * half[o]
            q[i] = a * half[i] if abs(a) == 1 else math.copysign(half[i] - c, a)
            q[j] = b * half[j] if abs(b) == 1 else math.copysign(half[j] - c, b)
            v.append(q)
    f = [(q, (q + 1) % 8, 8 + (q + 1) % 8, 8 + q) for q in range(8)] + [tuple(range(8))[::-1], tuple(range(8, 16))]

    def spot(p, n, a):
        return SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], d=p[:, o], edge=np.sort(half - np.abs(p), axis=1)[:, 1], nook=np.full(len(p), 9.0))

    return put(solid(v, f, spot, paint), at, rot)[0]


def block(size, paint, bevel=0.03, at=(0, 0, 0), rot=(0, 0, 0)):
    """Box with twelve broken edges."""
    half = A(size, float) / 2
    c = min(bevel, half.min() * 0.6)
    v, index = [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for plane in range(3):
                    q = half - c
                    q[plane] = half[plane]
                    index[sx, sy, sz, plane] = len(v)
                    v.append(q * (sx, sy, sz))
    f = []
    for plane in range(3):
        i, j = [q for q in range(3) if q != plane]
        for e in (-1, 1):
            ring = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                key = [0, 0, 0]
                key[plane], key[i], key[j] = e, a, b
                ring.append(index[(*key, plane)])
            f.append(ring)
    for i, j in ((0, 1), (0, 2), (1, 2)):
        o = 3 - i - j
        for a in (-1, 1):
            for b in (-1, 1):
                lo, hi = [0, 0, 0], [0, 0, 0]
                lo[i], lo[j], lo[o], hi[i], hi[j], hi[o] = a, b, -1, a, b, 1
                f.append([index[(*lo, i)], index[(*hi, i)], index[(*hi, j)], index[(*lo, j)]])
    f += [[index[sx, sy, sz, q] for q in range(3)] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    v = A(v)
    f = [q if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ v[q].mean(axis=0) > 0 else q[::-1] for q in f]

    def spot(p, n, a):
        side = np.argmax(np.abs(n), axis=1)
        return SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], d=p[:, int(np.argmax(half))], side=side, sign=np.sign(n[np.arange(len(n)), side]), edge=np.sort(half - np.abs(p), axis=1)[:, 1], nook=np.full(len(p), 9.0))

    return put(solid(v, f, spot, paint), at, rot)[0]


def rim_distance(q, x, y):
    best = np.full(len(x), 9.0)
    for a, b in zip(q, q[1:] + q[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - a[0] - t * dx, y - a[1] - t * dy))
    return best


def inset(q, b):
    """The outline (counter-clockwise, convex) moved in by b."""
    out = []
    for i, p in enumerate(q):
        u, w = unit(A(p) - q[i - 1]), unit(A(q[(i + 1) % len(q)]) - p)
        k = A((-(u[1] + w[1]), u[0] + w[0]))
        out.append(tuple(A(p) + k * b / max(0.35, k @ k / 2)))
    return out


def plate(q, thick, paint, bevel=0.03, pane=None, deep=0.0, back=True):
    """Plate in the xy plane with a broken rim; `pane` = an outline of four points let into the front by `deep` (outline has four points too)."""
    b, half, n = min(bevel, thick * 0.45), thick / 2, len(q)
    low = inset(q, b)
    rows = [[(*p, -half) for p in low], [(*p, -half + b) for p in q], [(*p, half - b) for p in q], [(*p, half) for p in low]]
    v = [p for row in rows for p in row]
    f = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(3) for i in range(n)]
    if back:
        f.append(tuple(range(n))[::-1])
    if pane:
        k = len(v)
        v += [(*p, half) for p in pane] + [(*p, half - deep) for p in pane]
        for i in range(4):
            e = (i + 1) % 4
            f += [(3 * n + i, 3 * n + e, k + e, k + i), (k + i, k + e, k + 4 + e, k + 4 + i)]
        f.append((k + 4, k + 5, k + 6, k + 7))
    else:
        f.append(tuple(range(3 * n, 4 * n)))

    def spot(p, nn, a):
        x, y, z = p.T
        rim = rim_distance(q, x, y)
        inner = rim_distance(pane, x, y) if pane else np.full(len(x), 9.0)
        cheek = np.abs(nn[:, 2]) > 0.8
        sunk = (z < half - deep * 0.6) & (nn[:, 2] > 0.8) if pane else np.zeros(len(x), bool)
        return SimpleNamespace(x=x, y=y, z=z, d=x, front=nn[:, 2] > 0.5, sunk=sunk, inner=inner, edge=np.where(sunk, 9.0, np.where(cheek, np.minimum(rim, inner), half - np.abs(z))), nook=np.where(sunk, inner, 9.0))

    return solid(v, f, spot, paint)


def tube(points, r, paint, sides=7, caps=(True, True), phase=0.5):
    """Round wire, hose or bar. a = (along, angle 0..1)."""
    pts = [A(p, float) for p in points]
    n = len(pts)
    v, a, f, t, long = [], [], [], None, 0.0
    for i, p in enumerate(pts):
        w = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        if t is None:
            t = A((0, 1.0, 0)) if abs(w[1]) < 0.9 else A((1.0, 0, 0))
        s = unit(np.cross(t, w))
        t = np.cross(w, s)
        long += np.linalg.norm(p - pts[i - 1]) if i else 0
        for j in range(sides):
            g = (j + phase) / sides * TAU
            v.append(p + (s * math.cos(g) + t * math.sin(g)) * r)
            a.append((long, j / sides))
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    f += [tuple(range(sides))[::-1]] * caps[0] + [tuple(range((n - 1) * sides, n * sides))] * caps[1]
    spot = lambda p, nn, aa: SimpleNamespace(d=aa[:, 0], g=aa[:, 1] * 360, edge=np.minimum(aa[:, 0], long - aa[:, 0]), nook=np.full(len(p), 9.0), long=long)
    return solid(v, f, spot, paint, a)


def smooth(points, steps):
    """The same soft line as in kit.mjs."""
    p = [A(q, float) for q in points]
    g = lambda i: p[max(0, min(len(p) - 1, i))]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(steps):
            t = j / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [p[-1]]


# Paint ------------------------------------------------------------------------------------------------------------------------


def scratches(p, seed, freq=9.0, amount=0.25):
    """Few thin scratches in three directions."""
    out = np.zeros(len(p))
    for i, way in enumerate(((0.5, 0.8, 0.33), (-0.7, 0.35, 0.62), (0.2, -0.55, 0.8))):
        q = p @ unit(way) * freq * (1 + 0.3 * i) + 0.15 * noise(p, 2.0, seed + 31 + i, 1)
        out = np.maximum(out, (np.abs(q - np.round(q)) < 0.03) * step(noise(p, 3.1, seed + 7 * i, 2), 0.5 - amount * 0.5, 0.6))
    return out


def coat(color, deco=(), wear=1.0, grime=1.0, seed=0, under=BARE, fade=0.5, spots=1.0, chips=1.0):
    """Painted sheet: three tones, decoration, dirt in corners and streaks, rubbed edges, chips down to the metal."""

    def paint(s):
        p = s.p
        c = np.broadcast_to(A(color, float), p.shape).copy()
        for d in deco:
            c = d(s, c)
        c = c * (1 + 0.05 * noise(p, 2.3, seed, 2) + 0.035 * noise(p, 14, seed + 1, 2))[:, None]
        c = lay(c, c * (0.95, 0.9, 0.82) + 0.02, fade * step(noise(p, 1.9, seed + 2, 3), 0.0, 0.45))
        c = lay(c, c * 0.62 + A((0.38, 0.34, 0.27)), 0.3 * step(noise(p, 2.6, seed + 3, 2), 0.15, 0.6) * fade)
        streak = step(noise(p * (1, 1, 0.16), 15, seed + 4, 2), 0.25, 0.85)
        dirt = 0.6 * (1 - step(s.nook + 0.02 * noise(p, 12, seed + 5), 0.0, 0.07)) + 0.3 * streak + 0.25 * step(-s.n[:, 2], 0.2, 1.0) + 0.3 * step(noise(p, 3.3, seed + 6), 0.3, 0.9)
        c = lay(c, c * 0.35 + A(GRIME) * 0.45, np.clip(dirt * grime, 0, 0.85))
        rag = s.edge + 0.008 * noise(p, 21, seed + 8) + 0.006 + 0.016 * noise(p, 3.5, seed + 9, 2)
        c = lay(c, c * 0.6 + A((0.42, 0.38, 0.31)), 0.6 * (1 - step(s.edge, 0.006, 0.02)))
        chip, edge = 1 - step(rag, 0.003 * wear, 0.007 * wear), 1 - step(rag, 0.008 * wear, 0.011 * wear)
        if spots:
            d, _, who = h.cells(p + 0.012 * noise(p, 30, seed + 10)[:, None], 7.5, seed + 11)
            big = 0.03 + 0.2 * ((who * 37.7) % 1)
            some = (who > 1 - 0.14 * spots) * 1.0
            edge = np.maximum(edge, some * (1 - step(d, big, big + 0.05)))
            chip = np.maximum(chip, some * (1 - step(d, big - 0.09, big - 0.05)))
        c = lay(c, PRIMER, 0.85 * edge * chips)
        c = lay(c, A(under) * (1 + 0.12 * noise(p, 25, seed + 12))[:, None], chip * chips)
        return lay(c, c * 0.6 + A(under) * 0.3, 0.45 * scratches(p, seed))

    return paint


def metal(color, seed=0, rub=0.6, rust=0.0, turned=0.0, oil=0.5, deco=()):
    """Bare metal: a painted sheen from the light above, marks of the lathe, bright edges, rust where asked."""

    def paint(s):
        p = s.p
        c = np.broadcast_to(A(color, float), p.shape).copy()
        for d in deco:
            c = d(s, c)
        sheen = 0.9 + 0.3 * step(s.n[:, 2], -0.1, 0.75) - 0.12 * step(-s.n[:, 2], 0.0, 0.8)
        c = c * (sheen + 0.08 * noise(p, 4, seed, 2) + 0.05 * noise(p, 23, seed + 1, 1))[:, None]
        if turned:
            c = c * (1 + turned * 0.16 * noise(np.stack([s.d, getattr(s, "r", s.d * 0), s.d * 0], axis=1) * s.size, 60, seed + 2, 2))[:, None]
        c = lay(c, SOOT, oil * 0.6 * np.maximum(1 - step(s.nook + 0.012 * noise(p, 14, seed + 3), 0.0, 0.05), 0.5 * step(noise(p, 3.4, seed + 4), 0.25, 0.8)))
        rag = s.edge + 0.008 * noise(p, 19, seed + 5) + 0.006 * noise(p, 7, seed + 6)
        c = lay(c, c * 0.45 + A(BARE) * 0.5 + 0.04, rub * (1 - step(rag, 0.004, 0.017)))
        if rust:
            r = step(0.6 * noise(p, 4, seed + 7, 2) + 0.55 * noise(p * (1, 1, 0.5), 17, seed + 11, 3) + rust - 0.6 + 0.4 * (1 - step(s.nook, 0, 0.045)) + 0.45 * (1 - step(s.edge, 0, 0.035)), 0.16, 0.44)
            c = lay(c, (A(RUST) * 0.6 + A((0.33, 0.17, 0.1)) * 0.4) * (1 + 0.3 * noise(p, 26, seed + 8))[:, None], 0.85 * r)
        return lay(c, c * 1.25 + 0.05, 0.4 * scratches(p, seed + 9))

    return paint


def rubber(seed=0, color=DARK):
    def paint(s):
        c = A(color) * (0.95 + 0.12 * noise(s.p, 6, seed) + 0.07 * noise(s.p, 30, seed + 1))[:, None]
        c = lay(c, c * 1.25 + 0.05, 0.6 * step(s.n[:, 2], 0.2, 0.9))
        c = lay(c, hexa("8b8071"), 0.3 * step(noise(s.p, 4.2, seed + 2), 0.1, 0.8))  # dust
        c = lay(c, SOOT, 0.75 * (1 - step(s.nook, 0.0, 0.02)))
        return lay(c, c * 1.3 + 0.08, 0.5 * step(getattr(s, "crest", s.p[:, 0] * 0), 0.5, 1.0))

    return paint


def sleeve(color, seed=0, ends=DARK, length=0.05):
    """Insulated cable: a light line along the top, dirt below, a dark plug at both ends."""

    def paint(s):
        c = A(color) * (1 + 0.1 * noise(s.p, 9, seed))[:, None]
        c = lay(c, c * 0.6 + 0.38, 0.4 * step(s.n[:, 2] - s.n[:, 1] * 0.5, 0.6, 1.0))
        c = lay(c, c * 0.45, 0.6 * step(-s.n[:, 2], 0.1, 0.9))
        c = lay(c, GRIME, 0.45 * step(noise(s.p, 5, seed + 1), 0.15, 0.8))
        return lay(c, ends, 1 - step(s.edge, length * 0.9, length)) if length else c

    return paint


def tape(seed=0, across="d", wide=0.17):
    """Cloth tape: fine weave, folds across the band, dark sticky rims with dust."""

    def paint(s):
        p = s.p
        along = s.g / 57.3 * 0.65 if hasattr(s, "r") else s.x + s.y
        a = getattr(s, across)
        c = A(ORANGE) * (1 + 0.08 * noise(p, 3, seed))[:, None]
        c = c * (1 + 0.05 * np.sin(along * 190) * np.sin(a * 190))[:, None]
        fold = noise(np.stack([along * 9 + a * 2.5, a * 1.2, a * 0], axis=1), 1.0, seed + 1, 2)
        c = lay(c, c * 0.55, 0.6 * line(fold, 0.05))
        c = lay(c, c * 0.5 + 0.5, 0.4 * line(fold - 0.12, 0.05))
        c = lay(c, c * (0.86, 0.9, 1.0) * 0.9 + 0.08, 0.6 * step(noise(p, 2.2, seed + 2), 0.0, 0.6))  # bleached
        rag = s.edge + 0.01 * noise(p, 16, seed + 3)
        c = lay(c, GRIME, 0.75 * (1 - step(rag, 0.004, 0.022)))
        return lay(c, GRIME, 0.35 * step(noise(p, 5, seed + 4), 0.2, 0.9))

    return paint


def timber(color, seed=0, axis="d", fine=1.0, end=0.0):
    """Wood: grain along the piece, darker years, handled spots."""

    def paint(s):
        p = s.p
        d = getattr(s, axis)
        if hasattr(s, "r"):
            q = np.stack([s.x * 9, s.y * 9, d * 0.7], axis=1)
        else:
            q = np.stack([s.x * 16, s.y * 16, d * 1.4], axis=1)
        q = q * fine
        c = A(color) * (1.02 + 0.13 * noise(q, 1.0, seed, 2))[:, None]
        year = np.abs(noise(q, 1.6, seed + 1, 2))
        c = lay(c, c * 0.52, 0.75 * (1 - step(year, 0.03, 0.14)))
        c = lay(c, c * 1.25 + 0.05, 0.45 * step(noise(q, 2.7, seed + 2, 1), 0.3, 0.8))
        c = lay(c, c * 0.5, 0.6 * step(noise(p, 2.4, seed + 3), 0.1, 0.8))
        rag = s.edge + 0.012 * noise(p, 13, seed + 4)
        return lay(c, c * 0.5 + A((0.86, 0.72, 0.5)) * 0.5, 0.8 * (1 - step(rag, 0.006, 0.026)))

    return paint


def cloth(seed=0):
    """Strip of old towel: weave, a dark thread near each rim, sweat and dust."""

    def paint(s):
        t = np.clip(s.d / 0.075, -1, 1)
        u = s.g / 57.3 * 0.2
        c = A(CLOTH) * (1.02 + 0.1 * noise(s.p, 4, seed))[:, None]
        c = c * (1 + 0.14 * np.sin(u * 260) * np.sin(s.d * 260))[:, None]
        slant = u * 30 + t * 1.2 + 0.8 * noise(s.p, 5, seed + 1, 2)
        c = lay(c, c * 0.62, 0.55 * line((slant + 0.5) % 1 - 0.5, 0.10))  # folds of the pull
        c = lay(c, hexa("7c5136"), 0.75 * line(np.abs(t) - 0.5, 0.07) * (noise(s.p, 30, seed + 2, 1) > -0.45))
        c = lay(c, hexa("6d5c42"), 0.5 * step(noise(s.p, 3, seed + 3), 0.0, 0.7))
        return lay(c, c * 0.35, 0.85 * step(np.abs(t), 0.72, 1.0))

    return paint


def crinkled(color, seed=0, freq=9.0, depth=1.0, glow=None, seams=()):
    """Foil smoothed down by hand: an even sheen, soft facets, and fine creases with a bright and a dark flank."""
    shade = A(color) * ((0.66, 0.55, 0.42) if color[0] > color[2] * 1.5 else (0.6, 0.62, 0.66))

    def paint(s):
        p = s.p
        q = p + 0.03 * noise(p, 5, seed + 3)[:, None]
        _, gap, who = h.cells(q, freq, seed, 1.0)
        c = A(color) * (0.98 + 0.06 * noise(p, 3, seed + 1) + 0.1 * step(s.n[:, 2], 0, 1))[:, None]
        c = lay(c, shade, depth * 0.55 * step(who, 0.45, 1.0))
        c = lay(c, A(color) * 0.45 + A((1, 0.96, 0.84)) * 0.5, depth * 0.5 * step(1 - who, 0.72, 0.95))
        for k, way in enumerate(((0.8, 0.5, 0.4), (-0.5, 0.7, 0.6), (0.3, -0.6, 0.8))):  # long creases
            x = noise(p * 1.0 + A(way) * 3 * k, freq * 0.33, seed + 20 + k, 2)
            here = step(noise(p, 4, seed + 30 + k), -0.1, 0.4)
            c = lay(c, shade * 0.72, depth * 0.35 * here * line(x - 0.045, 0.045))
            c = lay(c, (1, 0.97, 0.86), depth * 0.35 * here * line(x + 0.03, 0.03))
        for seam in seams:
            x = seam(s)
            c = lay(lay(c, c * 1.3 + 0.1, line(x - 0.013, 0.006)), SOOT, 0.75 * line(x, 0.008))
        c = lay(c, A(GRIME) * 0.6, 0.65 * (1 - step(s.nook + 0.01 * noise(p, 12, seed + 7), 0, 0.05)))
        return c if glow is None else glow(s, c)

    return paint


# Tier 0: Can Lamp ----------------------------------------------------------------------------------------------------------------


def can_lamp():
    r = 0.62
    groove = [q for z in (-0.4, -0.22, -0.04, 0.14, 0.32) for q in ((r, z - 0.06), (r - 0.035, z - 0.02), (r - 0.035, z + 0.02), (r, z + 0.06))]
    row = [(0, -0.75), (r - 0.06, -0.75), (r + 0.03, -0.735), (r + 0.03, -0.66), (r, -0.64), *groove, (r, 0.66), (r + 0.035, 0.68), (r + 0.035, 0.75), (r - 0.03, 0.76), (r - 0.06, 0.7)]
    funnel = [(r - 0.06, 0.7), (0.4, 0.31), (0.2, -0.1), (0, -0.1)]

    def dents(v):
        for at, deep, wide in (((-0.52, 0.34, 0.45), 0.085, 0.2), ((0.6, 0.2, -0.56), 0.06, 0.15), ((0.45, -0.45, 0.5), 0.05, 0.16)):
            q = A(at)
            d = np.linalg.norm(v - q, axis=1)
            skin = np.hypot(v[:, 0], v[:, 1]) > 0.5
            v = v - (A((q[0], q[1], 0)) / np.hypot(q[0], q[1])) * (deep * np.exp(-((d / wide) ** 2)) * skin)[:, None]
        # the foil in the funnel is pushed in by hand
        ring = (np.abs(v[:, 2] - 0.31) < 1e-6) & (np.hypot(v[:, 0], v[:, 1]) < 0.5)
        v[ring] *= (1 + 0.07 * np.sin(np.arange(ring.sum()) * 2.4))[:, None] * (1, 1, 0) + A((0, 0, 1))
        return v

    def warmth(s, c):
        """Light of the bulb on the foil: nearly white beside it, amber on the way, dark at the rim."""
        far = np.sqrt(s.r**2 + (s.d - 0.3) ** 2)
        c = c * lay(np.ones((len(far), 3)) * (1.15, 1.03, 0.82), A((0.36, 0.34, 0.36)), step(far, 0.52, 0.72))
        c = lay(c, (1.0, 0.76, 0.40), 0.55 * (1 - step(far, 0.44, 0.70)))
        return lay(c, (1.0, 0.95, 0.74), 0.9 * (1 - step(far, 0.38, 0.57)))

    def foil(s):
        """Kitchen foil pressed into the funnel: it folds from the rim to the bottom."""
        t = s.g / 360 * 38 + 0.5 * noise(s.p, 3.5, 3, 2) + 1.6 * np.abs(s.r - 0.35)
        fold = np.floor(t).astype(int) % 38
        x, who = t % 1, h._hash(np.stack([fold, fold * 0 + (s.r > 0.37 + 0.05 * np.sin(fold * 5.0)), fold * 0], axis=1).astype(np.int64), 5)
        c = np.broadcast_to(hexa("9a9c98"), s.p.shape) * (0.72 + 0.42 * who + 0.16 * (x - 0.5) + 0.05 * noise(s.p, 14, 6))[:, None]
        c = lay(c, hexa("4d5257"), 0.55 * (1 - step(x, 0.0, 0.16)))
        c = lay(c, (0.97, 0.97, 0.93), 0.5 * step(x, 0.8, 0.95) * (who > 0.35))
        return warmth(s, c)

    zinc = metal(TIN * 0.74, 5, rub=0.6, rust=0.13, oil=0.5)

    def tin(s):
        d, _, who = h.cells(s.p * (1, 1, 1), 9, 21, 1.0)
        c = zinc(s) * (0.96 + 0.08 * who)[:, None]
        c = lay(c, SOOT, 0.45 * line(s.r - 0.585, 0.014) * (np.abs(s.out) > 0.3) * (np.abs(s.d + 0.04) < 0.5))  # dirt at the bottom of the grooves
        seam = (s.g - 200 + 180) % 360 - 180
        c = lay(c, c * 0.5, 0.8 * line(seam * 0.0108, 0.01) * (np.abs(s.out) > 0.5))  # soldered seam, away from the eye
        c = lay(c, c * 1.3 + 0.06, 0.6 * line(seam * 0.0108 - 0.024, 0.012) * (np.abs(s.out) > 0.5))
        end = (s.fore < -0.7) & (s.d < -0.7)
        for ring in (0.42, 0.3):
            c = lay(c, c * 0.62, 0.8 * end * line(s.r - ring, 0.012))
            c = lay(c, c * 1.25 + 0.06, 0.7 * end * line(s.r - ring + 0.022, 0.01))
        for x, y in ((-0.08, 0.16), (0.12, -0.08)):  # holes for the wires, burnt edges
            c = lay(c, SOOT, 0.9 * end * (1 - step(np.hypot(s.x - x, s.y - y), 0.045, 0.085)))
        return c

    out = [lathe(row, tin, 28, bevel=0.012, bend=dents), {**lathe(funnel, foil, 28, bevel=0, bend=dents, angle=80), "lit": False}]  # the funnel carries the light of its bulb in the paint

    # lid: cut open with an old opener, still hanging on by a strip, serves as a visor
    n, lid_rows = 22, []
    edge = [0.6 * (1.035 if i % 2 else 0.98) for i in range(n)]
    shape = [(None, 0.0175), (0.47, 0.0175), (0.425, 0.045), (0.38, 0.0175), (0.28, 0.0175), (0.24, 0.042), (0.2, 0.0175), (0.0, 0.0175)]
    ring = lambda q, z: [(math.cos(i / n * TAU) * (q or edge[i]), math.sin(i / n * TAU) * (q or edge[i]), z) for i in range(n)]
    v = ring(None, -0.0175) + [p for q, z in shape[:-1] for p in ring(q, z)] + [(0, 0, 0.0175), (0, 0, -0.0175)]
    rows, mid = len(shape), len(v) - 2
    f = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(rows - 1) for i in range(n)]
    f += [((rows - 1) * n + i, (rows - 1) * n + (i + 1) % n, mid) for i in range(n)] + [((i + 1) % n, i, mid + 1) for i in range(n)]
    lid_paint = metal(TIN * 0.76, 9, rub=0.9, rust=0.06, oil=0.4, turned=0.4)

    def lid_spot(p, nn, a):
        q = np.hypot(p[:, 0], p[:, 1])
        return SimpleNamespace(d=q, r=q, x=p[:, 0], y=p[:, 1], front=nn[:, 2] > 0.3, edge=np.maximum(0.585 - q, 0), nook=np.min([np.abs(q - x) for x in (0.47, 0.38, 0.28, 0.2)], axis=0) * 1.6)

    def lid_tex(s):
        c = lid_paint(s)
        for x in (0.42, 0.24):  # the same rings, pressed through, on the back
            c = np.where(s.front[:, None], c, lay(lay(c, c * 0.6, 0.8 * line(s.r - x, 0.02)), (0.9, 0.9, 0.86), 0.5 * line(s.r - x + 0.03, 0.01)))
        c = lay(c, c * (1.12, 1.0, 0.72) + (0.1, 0.06, 0), 0.55 * s.front * step(-s.y, 0.05, 0.6))  # light of the bulb from below
        return lay(c, RUST, 0.5 * s.front * step(noise(s.p, 5, 41, 3) + 0.5 * (s.r - 0.45), 0.45, 0.7))

    sag = A([(x, y, z + 0.035 * max(0, abs(x) - 0.2) ** 1.5 * 4) for x, y, z in v])
    lid = put(solid(sag, f, lid_spot, lid_tex, angle=38), at=(0, 0.6, 0))
    # the strip that was not cut: it lies on the can behind the rim, bulges over it and is folded up against the lid, creased and rusty in the bend
    def tab(s):
        c = metal(TIN * 1.05, 77, rub=0.9, oil=0.1)(s)
        return lay(c, RUST * 0.8, 0.5 * (1 - step(np.abs(np.abs(s.y) - s.half) + 0.03 * noise(s.p, 9, 78), 0.0, 0.03)))

    outside = [(0.632, 0.50), (0.675, 0.70), (0.775, 0.80), (0.80, 0.865), (0.925, 0.965)]
    inside = [(0.775, 0.925), (0.635, 0.815), (0.585, 0.755), (0.572, 0.66)]
    for hang in (outside, inside):
        for (y0, z0), (y1, z1) in zip(hang, hang[1:]):
            long = math.hypot(y1 - y0, z1 - z0)
            piece = block((0.3, long + 0.03, 0.045), lambda s, q=long / 2: tab(SimpleNamespace(**{**vars(s), "half": q})), 0.012)
            out += put(piece, (0.01, (y0 + y1) / 2, (z0 + z1) / 2), (math.degrees(math.atan2(z1 - z0, y1 - y0)), 0, 0))
    out += put(lid, (0, r - 0.01, 0.74), (38, 0, 6))

    # bulb in a dark socket that sits on the end of the stick
    out.append(lathe([(0, -0.1), (0.16, -0.1), (0.16, 0.0), (0.145, 0.02), (0.16, 0.04), (0.145, 0.06), (0.15, 0.1), (0, 0.1)], metal(DARK, 11, turned=1.0), 14, bevel=0.0))

    # stick and cloth strip
    stick = [lathe([(0, -2.4), (0.155, -2.4), (0.155, -1.95), (0.155, -0.9), (0.155, -0.1), (0, -0.1)], timber(WOOD * 0.85, 13), 12, "y", bevel=0.03)]
    arc = [(0.165 + math.cos(a) * 0.06, math.sin(a) * 0.075) for a in np.radians((-125, -62, -22, 22, 62, 125))]
    for i in range(6):
        stick += put(lathe(arc, cloth(20 + i), 14, "y", bevel=0, angle=80, phase=i * 9), (0, -1.25 - i * 0.14, 0), (14, 0, 8))
    out += put(stick, (0, 0, 0.02), (-9, 0, 0))

    # tape round the can, the knots below hold the stick and the battery
    for z in (-0.3, 0.3):
        bow = [lathe([(r - 0.02, -0.085), (r + 0.045, -0.085), (r + 0.045, 0.085), (r - 0.02, 0.085)], tape(31 if z < 0 else 37), 28, bevel=0.018)]
        bow.append(block((0.3, 0.16, 0.2), tape(33 if z < 0 else 39, "z"), 0.03, (0.1, -r - 0.05, 0), (0, 0, 6)))
        out += put(bow, (0, 0, z), (0, 0, 9 if z < 0 else -5))

    # flat battery
    dark = coat(DARK, wear=0.9, grime=0.8, seed=43, under=hexa("8d8f8c"), fade=0.25, spots=0.6)
    paper = coat(CLOTH, [lambda s, c: lay(c, DARK, 0.75 * (line(s.y - 0.055, 0.008) + line(s.y + 0.055, 0.008)))], seed=47, under=hexa("e8dfc6"), grime=1.2)
    pack = [block((0.52, 0.78, 0.44), dark, 0.05), block((0.535, 0.2, 0.455), paper, 0.02, (0, -0.2, 0)), block((0.56, 0.13, 0.48), tape(51, "y"), 0.02, (0, 0.16, 0), (0, 0, 4))]
    for x, q in ((-0.13, 0.055), (0.13, 0.042)):
        pack.append(lathe([(q, 0.38), (q, 0.425), (q * 0.7, 0.435), (q * 0.7, 0.48), (0, 0.48)], metal(TIN, 53, rust=0.2), 8, "y", bevel=0.01, at=(x, 0, -0.165)))
    out += put(pack, (0, -1.02, -0.56), (-9, 0, 0))
    out.append(tube(smooth([(-0.13, -0.57, -0.79), (-0.2, -0.4, -0.97), (-0.28, -0.05, -1.25), (-0.16, 0.25, -1.1), (-0.08, 0.16, -0.745)], 4), 0.035, sleeve(ORANGE, 57, COPPER, 0.035), 6, (False, False)))
    out.append(tube(smooth([(0.13, -0.57, -0.79), (0.24, -0.5, -0.92), (0.32, -0.2, -1.02), (0.2, -0.06, -0.9), (0.12, -0.08, -0.745)], 4), 0.035, sleeve(DARK, 59, COPPER, 0.035), 6, (False, False)))

    # clothes peg as the switch: lower jaw under the tape
    peg = [block((0.13, 0.09, 0.62), timber(hexa("a07c55"), 61, "z", 0.8), 0.02, (0, 0.03, 0), (-7, 0, 0)), block((0.13, 0.09, 0.62), timber(hexa("a07c55"), 67, "z", 0.8), 0.02, (0, 0.17, 0), (9, 0, 0))]
    spring = [(math.cos(i / 10 * TAU) * 0.07, math.sin(i / 10 * TAU) * 0.07, -0.085 + 0.17 * i / 20) for i in range(21)]
    peg += put(tube(spring, 0.018, metal(DARK, 71, rub=0.3), 5), (0, 0.1, 0.02), (0, 90, 0))
    out += put(peg, (0.05, r + 0.03, -0.42), (0, 12, 0))

    glow = lathe([(0.12, 0.07), (0.19, 0.13)] + [(0.235 * math.cos(a), 0.3 + 0.235 * math.sin(a)) for a in np.radians((-30, 0, 24, 48, 70))] + [(0, 0.535)], None, 20, bevel=0, angle=180)
    warm = lambda p: lay(np.broadcast_to(A((1.0, 0.76, 0.36)), p.shape), (1.0, 0.99, 0.92), 1 - step(np.hypot(p[:, 0], p[:, 1]), 0.05, 0.24) * step(-p[:, 2], -0.56, -0.3))
    glow["c"] = warm(glow["v"])
    return out, [glow], [("root", None, GRIP[0], "the whole lamp")], {}


# Tier 5: Heliograph --------------------------------------------------------------------------------------------------------------

BLADES = 9
TILT = 24.0  # open, as in the template
REST = [96, 98, 94, 104, 94, 104, 94, 98, 96]  # closed: height of every blade over the face, 90 = straight ahead; long ones outside, short ones inside
HINGE, FOOT = A((1.24, 0, 0.1)), A((0.78, 0, -0.62))


def mirror_paint(seed, long, crack=False):
    """One polished sheet in three panes: bright sky at the tip, deep blue below, lamplight next to the lens, two sharp streaks across."""

    def paint(s):
        p, x, y = s.p, s.x / long, s.y
        pane = np.digitize(x, (0.34, 0.58))
        cut = np.min([np.abs(x - 0.34), np.abs(x - 0.58)], axis=0) * long
        t = x + 0.22 * y + 0.02 * (pane == 1)
        c = lay(np.broadcast_to(A((0.17, 0.29, 0.40)), p.shape), hexa("8fb6c6"), step(t, 0.3, 0.62))
        c = lay(c, (0.93, 0.98, 1.0), step(t, 0.56, 0.86))
        c = lay(c, (0.93, 0.71, 0.44), 0.85 * (1 - step(t, 0.14, 0.42)))  # the lamp in the lowest third
        c = lay(c, (1.0, 0.90, 0.64), 0.95 * (1 - step(t, 0.04, 0.27)))
        q = s.x * 0.62 + s.y * 0.78 - long * (0.36 + 0.03 * (seed % 4))
        c = lay(c, (1, 1, 1), 0.92 * (1 - step(np.abs(q), 0.036, 0.042)) + 0.8 * (1 - step(np.abs(q - 0.095), 0.011, 0.016)))
        c = lay(c, A((0.20, 0.25, 0.28)), 0.6 * (1 - step(s.inner * s.size, 0.0, 0.016)))
        c = lay(lay(c, (0.95, 0.98, 1), 0.6 * line(cut - 0.022, 0.006)), SOOT, 0.9 * line(cut, 0.013))
        if crack:
            for a, b in (((0.62, -0.2), (0.7, 0.0)), ((0.7, 0.0), (0.68, 0.16)), ((0.7, 0.0), (0.8, 0.1))):
                d = h.dash(np.stack([x * long, y, y * 0], axis=1), (a[0] * long, a[1], 0), (b[0] * long, b[1], 0))
                c = lay(c, A((0.3, 0.4, 0.46)), 0.9 * (1 - step(d, 0.004, 0.011)))
        return c

    return paint


def lean_on(mouth, long, height):
    """Direction of a rod of this length that stands in `mouth` and lies with its tip against the back of a blade at this height."""
    t = math.radians(height)
    way, base = A((math.cos(t), math.sin(t))), HINGE[[0, 2]] + A((math.sin(t), -math.cos(t))) * 0.08 - mouth[[0, 2]]
    b = base @ way
    tip = base + way * (-b + math.sqrt(b * b - base @ base + long * long))
    return math.degrees(math.atan2(tip[1], tip[0]))


def heliograph():
    out, bones, poses = [], [("root", None, GRIP[5], "grip, fork, head and lens")], {"rest": {}, "open": {}}
    dark, steel = metal(DARK, 3, rub=0.55), metal(WHITE, 7, rub=0.3, turned=0.4)

    # crown of mirror blades
    for i in range(BLADES):
        a = -28 + 236 * i / (BLADES - 1)
        up = max(0.0, math.sin(math.radians(a)))
        l, w0, w1 = 0.9 + 1.2 * up**1.3 + (-0.24 if i % 2 else 0.08), 0.34, 0.62 + 0.16 * up
        at = lambda t: w0 + (w1 - w0) * t / 0.84  # width along the blade
        glass, sheet = mirror_paint(100 + 7 * i, l, i == 6), coat(WHITE, seed=110 + 9 * i, spots=0, chips=0, grime=0.7)
        face = lambda s, glass=glass, sheet=sheet: np.where(s.sunk[:, None], glass(s), sheet(s))
        outline = [(0, -w0 / 2), (l * 0.835, -at(0.835) / 2), (l * 0.835, at(0.835) / 2), (0, w0 / 2)]  # ends inside the cap
        pane = [(0.1, -w0 * 0.3), (l * 0.8, -w1 * 0.36), (l * 0.8, w1 * 0.36), (0.1, w0 * 0.3)]
        cap = [(l * 0.82, -w1 * 0.53), (l * 0.87, -w1 * 0.5), (l * 1.025, -w1 * 0.17), (l * 1.025, w1 * 0.17), (l * 0.87, w1 * 0.5), (l * 0.82, w1 * 0.53)]
        blade = [plate(outline, 0.08, face, 0.025, pane, 0.022), plate(cap, 0.12, coat(ORANGE, seed=120 + 5 * i, spots=0, chips=0, fade=0.3), 0.032)]
        blade.append(bar((l * 0.86, 0.09, 0.1), dark, 0.025, (l * 0.46, 0, -0.085)))
        blade.append(bar((0.1, w1 * 0.8, 0.07), dark, 0.02, (l * 0.58, 0, -0.07)))
        blade.append(drum(0.085, w0 * 1.15, metal(DARK, 13, rub=0.9), 0.02, sides=8, way="y"))
        # push rod: the sleeve is fixed, the white rod turns in its mouth; its tip glides along the spine of the blade
        t = math.radians(TILT)
        end = A((HINGE[0] + math.cos(t) * l * 0.52, 0, HINGE[2] + math.sin(t) * l * 0.52 - 0.08))
        mid = (FOOT + end) / 2
        rod = on(f"push_{i + 1}", tube([mid - unit(end - FOOT) * 0.012, end], 0.04, steel, 7, (True, True)))
        jack = tube([FOOT, mid], 0.075, metal(DARK, 17, rub=0.9), 8, (False, True))
        foot = bar((0.18, 0.2, 0.18), dark, 0.04, (0.8, 0, -0.62))
        out += put([on(f"blade_{i + 1}", put(blade, HINGE, (0, -TILT, 0))), rod, jack, foot], rot=(0, 0, a))
        # poses: everything turns around the hinge line, which is y in the frame of the blade
        spin = turn((0, 0, a))
        swing = lambda degrees: m.angles(m.TURN @ (AXES @ spin @ turn((0, -degrees, 0)) @ spin.T @ AXES.T) @ m.TURN.T)
        now = math.degrees(math.atan2(end[2] - mid[2], end[0] - mid[0]))
        bend = lean_on(mid, np.linalg.norm(end - mid), REST[i])
        bones += [(f"blade_{i + 1}", "root", tuple(spin @ HINGE), "mirror blade, turns in its hinge"), (f"push_{i + 1}", "root", tuple(spin @ mid), "push rod, turns in the mouth of its sleeve")]
        poses["open"] |= {f"blade_{i + 1}": [0, 0, 0], f"push_{i + 1}": [0, 0, 0]}
        poses["rest"] |= {f"blade_{i + 1}": swing(REST[i] - TILT), f"push_{i + 1}": swing(bend - now)}

    # stepped lens: a bull's eye and three prism rings
    def prism(a, b, z):
        def paint(s):
            t = np.clip((s.r - a) / (b - a), 0, 1)
            c = lay(np.broadcast_to(A((0.88, 0.95, 0.96)), s.p.shape), hexa("a9c6cf"), 0.75 * t)  # pale and even, as in the drawing
            c = lay(c, (1.0, 0.95, 0.80), (0.8 if a < 0.4 else 0.3) * (1 - step(t, 0.0, 0.9)))  # the light inside
            for g in (1 / 3, 2 / 3):  # two fine ground lines
                c = lay(c, hexa("7f9fab"), 0.5 * line(t - g, 0.025))
            side = lay(np.broadcast_to(hexa("a9c6cf"), s.p.shape), (1.0, 0.84, 0.52), 0.7 * (1 - step(s.d, 0.1, z - 0.08)))
            c = np.where((s.fore > 0.3)[:, None], c, side)
            return lay(c, (1, 1, 1), 0.7 * (1 - step(s.edge, 0.002, 0.010)))

        return {**lathe([(b, 0.15), (b, z - 0.14), (a, z)] + [(a, z - 0.25)], paint, 30, bevel=0.012), "lit": False}

    for q in ((0.33, 0.48, 0.62), (0.52, 0.66, 0.5), (0.7, 0.84, 0.38)):
        out += finer(prism(*q), 1.8)
    halo = lambda s: lay(metal(DARK, 19, turned=1.0)(s), (0.95, 0.72, 0.36), 0.85 * (1 - step(s.r, 0.35, 0.85)))
    out += finer(lathe([(0.9, 0.16), (0.31, 0.17), (0.31, 0.45), (0.0, 0.45)], halo, 24, bevel=0), 0.5)

    # head: bolted orange ring, dark face, body in foil and white sheet
    ring_paint = coat(ORANGE, seed=23, spots=0, chips=0.35, fade=0.3)
    face_paint = metal(DARK, 29, rub=0.7, turned=0.5)
    both = lambda s: np.where(((s.fore > 0.5) & (s.d > 0.3))[:, None] | (s.r < 0.93)[:, None], face_paint(s), ring_paint(s))
    out += finer(lathe([(0.88, -0.04), (1.02, -0.04), (1.08, 0.02), (1.08, 0.3), (1.02, 0.38), (0.88, 0.38), (0.88, 0.15)], both, 30, bevel=0.016), 1.25)
    for i in range(16):
        out += put(lathe([(0.048, 0.375), (0.038, 0.42), (0, 0.42)], metal(WHITE, 31 + i, rub=0.5), 6, bevel=0, at=(0.95, 0, 0)), rot=(0, 0, i * 22.5))
    gores = lambda n, shift=0.0: lambda s: (((s.g + shift) * n / 360 + 0.5) % 1 - 0.5) * TAU / n * s.r * s.size
    white = coat(WHITE, [lambda s, c: lay(lay(c, c * 0.5 + 0.5, 0.6 * line(gores(6)(s) - 0.012, 0.005)), SOOT, 0.8 * line(gores(6)(s), 0.006))], seed=37)
    foil = crinkled(FOIL, 41, 12.0, 0.8, None, [gores(10), lambda s: (s.d + 0.3) * s.size])

    def body_paint(s):
        c = np.where((s.d < -0.755)[:, None], white(s), np.where((s.d < -0.55)[:, None], dark(s), foil(s)))
        return np.where(((s.fore < -0.7) & (s.d < -1.0))[:, None], dark(s), c)

    out.append(lathe([(0, -1.02), (0.5, -1.02), (0.56, -0.96), (0.78, -0.82), (0.84, -0.72), (0.88, -0.7), (0.88, -0.56), (0.84, -0.54), (1.0, -0.06)], body_paint, 20, bevel=0.016))
    out.append(lathe([(0.97, -0.3), (1.2, -0.24), (1.25, -0.1), (1.2, 0.02), (1.0, 0.06)], crinkled(FOIL, 43, 12.0, 0.8, None, [gores(18)]), 18, bevel=0, angle=14))
    for i, z in enumerate((-1.08, -1.2, -1.32)):
        out.append(lathe([(0.24, z - 0.025), (0.5 - i * 0.05, z - 0.025), (0.5 - i * 0.05, z + 0.025), (0.24, z + 0.025)], coat(WHITE, seed=45 + i, spots=0.5, grime=1.4), 16, bevel=0.015))
    out.append(lathe([(0, -1.45), (0.26, -1.45), (0.26, -1.0)], dark, 14, bevel=0.03))
    out.append(lathe([(0, -1.47), (0.2, -1.47), (0.2, -1.41)], coat(ORANGE, seed=49, wear=1.2), 8, bevel=0.02))

    # fork with the two pivots
    fork = [(-1.34, 0, 0), (-1.34, -0.42, 0), (-1.02, -1.02, 0), (-0.5, -1.4, 0), (0, -1.52, 0), (0.5, -1.4, 0), (1.02, -1.02, 0), (1.34, -0.42, 0), (1.34, 0, 0)]
    frame = [tube(smooth(fork, 2), 0.1, coat(WHITE, seed=53, grime=1.1), 8, (False, False))]
    for x in (-1, 1):
        way = "x" if x > 0 else "-x"
        frame.append(lathe([(0.1, -0.5), (0.1, -0.1), (0.2, -0.1), (0.2, 0.1), (0, 0.1)], dark, 16, way, bevel=0.022, at=(1.34 * x, 0, 0)))
        frame.append(lathe([(0.12, 0.09), (0.12, 0.16), (0, 0.16)], coat(ORANGE, seed=59, wear=1.3), 6, way, bevel=0.022, at=(1.34 * x, 0, 0)))
        frame += put(lathe([(0.095, -0.08), (0.135, -0.08), (0.135, 0.08), (0.095, 0.08)], dark, 10, "x", bevel=0), (0.62 * x, -1.33, 0), (0, 0, 22 * x))
    out += put(frame, (0, 0, -0.3))

    # stem: socket, collar, grip with seven rubber rings, tank as counterweight in three bars
    def stem_paint(s):
        c = np.where((s.d < 0.405)[:, None], coat(WHITE, seed=61)(s), metal(DARK, 67, rub=0.7)(s))
        c = np.where(((s.d > 0.541) & (s.d < 0.705))[:, None], coat(ORANGE, seed=71, wear=1.1)(s), c)
        s.crest = step(s.r, 0.22, 0.25) * 1.0
        return np.where(((s.d > 0.745) & (s.d < 2.0))[:, None], rubber(73)(s), c)

    rings = [q for i in range(7) for q in ((0.18, 0.8175 + i * 0.165), (0.245, 0.866 + i * 0.165), (0.245, 0.934 + i * 0.165))]
    stem, collar = [(0.05, 0.02), (0.16, 0.02), (0.24, 0.1), (0.24, 0.4), (0.3, 0.42), (0.3, 0.54), (0.25, 0.56), (0.25, 0.7), (0.16, 0.74), (0.18, 0.8175)], [(0.16, 2.01), (0.27, 2.06), (0.27, 2.16), (0.2, 2.2), (0.1, 2.2)]
    low = [lathe(row, stem_paint, 14, "-y", bevel=b) for row, b in ((stem, 0.016), (collar, 0.016))]
    low.append(lathe([*rings, (0.18, 1.9725), (0.16, 2.02)], stem_paint, 14, "-y", bevel=0, angle=100))

    def tank_paint(s):
        c = coat(WHITE, seed=79)(s)
        c = np.where(((s.d > 2.82) & (s.d < 2.98))[:, None], coat(ORANGE, seed=83, wear=1.2)(s), c)
        return np.where(((s.d < 2.29) | (s.d > 3.215))[:, None], dark(s), c)

    low.append(lathe([(0.1, 2.18), (0.12, 2.28), (0.28, 2.36), (0.33, 2.5), (0.33, 2.82), (0.338, 2.83), (0.338, 2.97), (0.33, 2.98), (0.3, 3.1), (0.14, 3.22), (0.1, 3.3), (0, 3.3)], tank_paint, 15, "-y", bevel=0.01))
    for g in (0, 120, 240):
        low += put(tube(smooth([(0.24, -2.1, 0), (0.4, -2.3, 0), (0.42, -2.75, 0), (0.34, -3.06, 0), (0.12, -3.24, 0)], 2), 0.035, metal(DARK, 89, rub=0.8), 5, (False, False)), rot=(0, g, 0))
    low.append(tube(smooth([(0.2, -0.27, -0.04), (0.44, -0.6, -0.1), (0.4, -1.4, -0.16), (0.44, -2.1, -0.1), (0.1, -2.25, -0.02)], 4), 0.035, sleeve(ORANGE, 97, DARK, 0.05), 5, (False, False)))
    low.append(block((0.2, 0.22, 0.14), coat(ORANGE, seed=101, wear=1.3), 0.03, (0, -0.28, 0.24)))
    out += put(low, (0, -1.44, -0.3))

    glow = [lathe([(0.385, 0.53), (0.385, 0.575)] + [(0.385 * math.cos(a), 0.585 + 0.165 * math.sin(a)) for a in np.radians((18, 36, 54, 72))] + [(0, 0.75)], None, 24, bevel=0, angle=180)]  # the bright core lies on the first step
    glow += [lathe([(b + 0.035, z - 0.225), (b + 0.035, z - 0.175), (b, z - 0.175)], None, 32, bevel=0) for b, z in ((0.48, 0.62), (0.66, 0.5), (0.84, 0.38))]
    for i, p in enumerate(glow):
        from_axis = np.hypot(p["v"][:, 0], p["v"][:, 1])
        p["c"] = lay(np.broadcast_to(A((1.0, 0.77, 0.42)), p["v"].shape), (1.0, 0.98, 0.90), 1 - step(from_axis, 0.2, 0.46) if i == 0 else np.zeros(len(from_axis)))
    return out, glow, bones, poses


# Build ------------------------------------------------------------------------------------------------------------------------


def place(tier, q):
    """A point of the template in studs, front = -Y."""
    return AXES @ (A(q, float) - GRIP[tier]) * SCALE[tier]


def halve(path, size):
    """Four texels to one: thin lines come out clean."""
    import bpy

    big = bpy.data.images.load(str(path))
    px = np.empty(size * size * 16, np.float32)
    big.pixels.foreach_get(px)
    px = px.reshape(size, 2, size, 2, 4).mean(axis=(1, 3))
    small = bpy.data.images.new("Half", size, size)
    small.pixels.foreach_set(px.reshape(-1))
    small.filepath_raw, small.file_format = str(path), "PNG"
    small.save()
    for image in (big, small):
        bpy.data.images.remove(image)


def unwrap(all_, size, margin, plain=h.unwrap):
    """hero.unwrap, but parts marked with `finer` are unfolded larger or smaller than they are."""
    v, first = all_["v"].copy(), 0
    for p in all_["parts"]:
        last = first + len(p["v"])
        mid = v[first:last].mean(axis=0)
        v[first:last] = mid + (v[first:last] - mid) * p.get("fine", 1.0)
        first = last
    return plain({**all_, "v": v}, size, margin)


def build(tier, folder, size=1024):
    import kit as k

    k.reset()
    name = f"beamer_{tier}"
    parts, glow, bones, poses = (can_lamp if tier == 0 else heliograph)()
    rig = m.Rig([(n, up, tuple(place(tier, q)), why) for n, up, q, why in bones])
    all_ = h.whole(seat(parts, tier, rig))
    v = all_["v"]
    low, high = v.min(axis=0), v.max(axis=0)
    for p in all_["parts"]:
        if not np.isfinite(p["n"]).all():
            raise RuntimeError("broken normals")
    lean = math.radians(-LEAN[tier])
    up = [0, round(math.sin(lean), 4) + 0.0, round(math.cos(lean), 4)]
    show = lambda q: [round(float(x), 3) + 0.0 for x in q]
    info = {"name": NAMES[tier], "tier": tier, "triangles": len(all_["f"]), "size": show((high - low)[[0, 2, 1]]), "axes": "Roblox: up +Y, front -Z, origin = middle of the grip",
            "grip": {"at": [0, 0, 0], "up": show(m.TURN @ A(up)), "front": [0, 0, -1]}, "tip": show(m.TURN @ place(tier, TIP[tier]))}
    h.unwrap = unwrap
    uv, colors = h.bake(all_, size * 2, folder / f"{name}.png", reach=0.3, strength=0.85, margin=4.0)
    halve(folder / f"{name}.png", size)
    h.export(folder, name, all_, uv, colors, rig, info)
    g = h.whole(seat([{**p, "paint": None} for p in glow], tier, rig))
    data = m.to_json(f"{name}_glow", g, rig, {**info, "triangles": len(g["f"]), "material": "Neon"})
    (folder / f"{name}_glow.json").write_text(json.dumps(data, separators=(",", ":")))
    row = {"name": name, **info, "glow_triangles": len(g["f"]), "angles": "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); open = as modelled",
           "bones": [{"name": n, "parent": u, "joint": show(m.TURN @ place(tier, q)), "purpose": why} for n, u, q, why in bones], "poses": poses or {"rest": {}}}
    (folder / f"{name}_rig.json").write_text(json.dumps(row, indent=1))
    print("BUILT", name, "triangles", len(all_["f"]), "+", len(g["f"]), "size", info["size"], "tip", info["tip"])
    for p_ in (low, high):
        print("   ", show(p_))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    for t in [int(x) for x in args[1:] if x in ("0", "5")] or (0, 5):
        build(t, folder, 512 if "--small" in args else 1024)
