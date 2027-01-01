"""blender -b --factory-startup --python tools/model/hero_treats.py -- OUT_DIR [speedy_snack|star_candy|moon_cake ..] [--form] [--looks a,b] [--row]
python tools/model/hero_treats.py OUT_DIR sheet [ids ..]          puts the finished pictures on the sheets

The three treats as hero pieces (docs/stil/heldenstuecke.md): "Scent Bar", "Honey Drops", "Moon Cake".
Templates: docs/konzept-art/<id>.png, their measures: tools/concept/treats.mjs (right = +X, up = +Y, front = +Z). The forms are written in those measures;
SCALE turns them into studs, origin = middle of the whole piece, so that a treat can take the place of the ball in AlienPresenter as it is.

Out, per treat in OUT_DIR/<id>/: <id>.json + .png (one mesh, one texture of 512), <id>_glow.json (Neon, vertex colours; jar and cake only).
info in the json: grip (where the hand holds it), ground (as bait: CFrame.new(0, height, 0) * CFrame.Angles(turn in radians)).

Wanted departures from the drawings:
  all           a little smaller (longest side 1.3 studs); no lettering
  speedy_snack  modelled upright, the lean is a pose; three big chevrons instead of "X2"; stripes printed on the paper instead of belts round it; the paper narrows
                to the seal like a real wrapper; torn edge with teeth of uneven height; a layer of berry jam shows in the bite and at the sides;
                seven grains and berries in front, five behind, because the bite took the others
  star_candy    the loose drop hangs on a string from the neck instead of lying beside the jar: in the hand and in the air it would float;
                fewer, bigger drops (they must read from 15 studs); six lit drops; two flat bands of glass carry the label and hold foot and shoulder together, the shine lines are painted over the drops
  moon_cake     the cut slice lies on baking paper over the rim of the tin instead of on the ground beside it, for the same reason; the edge of the cake is one
                scalloped form instead of stuck-on rolls; six craters, the seventh would hide behind the slice; the lit filling is a round core like the yolk in a real moon cake, cut in both cheeks
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).parent
IDS = ("speedy_snack", "star_candy", "moon_cake")
TITLE = {"speedy_snack": "Scent Bar", "star_candy": "Honey Drops", "moon_cake": "Moon Cake"}

if "sheet" not in sys.argv[2:3]:
    import numpy as np

    sys.path.append(str(HERE))
    import hero as h
    import hero_beamer as b
    import meadow_animals_a as m
    from hero_beamer import GRIME, ORANGE, SOOT, TAU, block, lathe, put, smooth, solid, tube, turn
    from hero_pack import outward
    from hero_scanner import shine

    A, hexa, lay, step, noise, line, unit = np.array, m.hexa, h.lay, h.step, h.noise, h.line, m.unit
    b.AXES = A([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # template -> Blender; hero_scanner turns it round for itself
    PAPER, INK = hexa("d9d6ca"), hexa("3a4046")
    BAR, NUT, JAM = hexa("a87a45"), hexa("d8bd84"), hexa("b8431f")
    HONEY, GLASS, LIT = hexa("d08a2e"), hexa("a9d3dc"), hexa("ffd57a")
    CRUST, TOP, FILL, CREAM = hexa("b07a41"), hexa("dcb777"), hexa("4a3340"), hexa("b7a6ff")

SCALE = {"speedy_snack": 0.52, "star_candy": 0.575, "moon_cake": 0.535}


# Forms -------------------------------------------------------------------------------------------------------------------------


def loft(rows, paint, spot, angle=40, caps=(True, True), zip_=True):
    """Closed rings of points, one after the other. zip_ = the ends are closed between point i and point n-1-i, otherwise as a fan."""
    k, n = len(rows), len(rows[0])
    v = [tuple(q) for row in rows for q in row]
    f = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(k - 1) for j in range(n)]
    for row, on_ in ((0, caps[0]), (k - 1, caps[1])):
        if not on_:
            continue
        cap = [(row * n + i, row * n + n - 1 - i, row * n + n - 2 - i, row * n + i + 1) for i in range(n // 2)] if zip_ else [tuple(row * n + j for j in range(n))[::-1]]
        f += cap if row == 0 else [q[::-1] for q in cap]
    return solid(v, outward(v, f), spot, paint, angle=angle)


def sheet(grid, thick, paint, angle=40):
    """Paper: grid of points (along, across, 3) with a front, a back and a rim. s.u, s.v = place on the sheet 0..1, s.back = seen from behind."""
    g = A(grid, float)
    k, n = g.shape[:2]
    way = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
    way /= np.maximum(np.linalg.norm(way, axis=2, keepdims=True), 1e-9)
    v = np.concatenate([(g + way * thick / 2).reshape(-1, 3), (g - way * thick / 2).reshape(-1, 3)])
    uv = np.stack(np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, n), indexing="ij"), axis=2).reshape(-1, 2)
    a = np.concatenate([np.column_stack([uv, np.zeros(k * n)]), np.column_stack([uv, np.ones(k * n)])])
    at = lambda i, j: i * n + j
    f = [(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)) for i in range(k - 1) for j in range(n - 1)]
    o = k * n
    f += [tuple(q + o for q in face[::-1]) for face in f]
    rim = [at(i, 0) for i in range(k)] + [at(k - 1, j) for j in range(1, n)] + [at(i, n - 1) for i in range(k - 2, -1, -1)] + [at(0, j) for j in range(n - 2, 0, -1)]
    f += [(rim[i], rim[i] + o, rim[(i + 1) % len(rim)] + o, rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    side = lambda p, nn, aa: SimpleNamespace(u=aa[:, 0], v=aa[:, 1], back=aa[:, 2] > 0.5, x=p[:, 0], y=p[:, 1], z=p[:, 2], edge=np.minimum(np.minimum(aa[:, 0], 1 - aa[:, 0]), np.minimum(aa[:, 1], 1 - aa[:, 1])), nook=np.full(len(p), 9.0))
    p = solid(v, f, side, paint, a, angle)
    return p


def plane(p, n, a):
    return SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], nx=n[:, 0], ny=n[:, 1], nz=n[:, 2], edge=np.full(len(p), 9.0), nook=np.full(len(p), 9.0))


# Paint: broad calm areas with a clear edge ---------------------------------------------------------------------------------------


def tones(c, s, seed, light=1.08, dark=0.84):
    """Three tones by the light from above, in broad patches."""
    t = 0.8 * s.n[:, 2] + 0.35 * noise(s.p, 2.6, seed, 1)
    c = lay(c, np.minimum(c * light + 0.01, 1), step(t, 0.36, 0.44))
    return lay(c, c * (dark, dark, dark * 1.03), 1 - step(t, -0.44, -0.36))


def paper(seed, deco=(), folds=(), fibre=None):
    """Kraft paper that has been in a pocket: even, a few long folds with a light and a dark flank; `fibre(s)` = how close a torn rim is."""

    def paint(s):
        c = np.broadcast_to(A(PAPER, float), s.p.shape).copy()
        for d in deco:
            c = d(s, c)
        c = tones(c, s, seed, 1.07, 0.86)
        for f in folds:
            x = f(s)
            c = lay(lay(c, c * 0.72, 0.8 * line(x - 0.008, 0.012)), c * 0.6 + 0.4, 0.8 * line(x + 0.010, 0.010))
        if fibre is not None:
            c = lay(c, A((0.95, 0.94, 0.90)), fibre(s))
        return np.clip(c, 0, 1)

    return paint


# Scent Bar ---------------------------------------------------------------------------------------------------------------------

BITES = ((0.175, 1.10, 0.145), (0.345, 0.93, 0.16))  # two bites: middle x, y, radius


def bar_top(x):
    """Height of the bar over its width: a broken left corner, two bites on the right."""
    y = 1.2 - 0.09 * max(0.0, (-x - 0.33) / 0.09)
    if x > 0.045:
        y = min([cy - math.sqrt(max(r * r - (x - cx) ** 2, 0)) for cx, cy, r in BITES if abs(x - cx) < r])
    return y


def scent_bar():
    rng = np.random.default_rng(4)
    xs = [-0.42, -0.395, -0.33, -0.2, -0.08, 0.02, 0.042, 0.050, 0.085, 0.13, 0.175, 0.21, 0.226, 0.25, 0.29, 0.345, 0.39, 0.42]
    rows = []
    for i, x in enumerate(xs):
        t, top = (0.135 if i in (0, len(xs) - 1) else 0.172), bar_top(x)
        bite = x > 0.045
        chew = lambda z: (-0.045 * (1 - (z / 0.17) ** 2) + 0.016 * math.sin(z * 40 + x * 31)) if bite else 0.010 * math.cos(z * 20 + x * 9)
        lip = 0.014 if bite else 0.045  # the bite has sharp rims, the baked edge is round
        half = [(-0.12, t), (0.35, t * 1.02), (0.70, t * 1.03), (top - lip - 0.02, t), (top + chew(t * 0.75), t * (0.92 if bite else 0.76)), (top + chew(0.05), 0.055)]
        ring = half + [(y + (0.004 if 2 < j < 5 else 0), -z) for j, (y, z) in list(enumerate(half))[::-1]]
        wob = rng.normal(0, 0.004, (len(ring), 2))
        rows.append([(x, y + w[0] * (y > 0.3), z + w[1]) for (y, z), w in zip(ring, wob)])

    def crumb(s):
        x, y, z = s.x, s.y, s.z
        q = np.stack([x, y, z], axis=1)
        top = np.array([bar_top(float(t)) for t in np.round(x, 3)])
        inside = ((x > 0.045) & (s.ny > 0.30)) | ((x > 0.03) & (x < 0.06) & (s.nx > 0.5) & (y > 0.9))
        # baked outside: pressed oat flakes of three tones, loosely strewn over brown syrup
        c = np.broadcast_to(hexa("96682f"), q.shape).copy()
        c = lay(c, hexa("84571f"), 0.8 * step(noise(q, 3.2, 8, 1), 0.10, 0.16))
        for seed, freq, tone, lie in ((3, 5.6, "b98a4e", 25), (13, 6.2, "a87a45", 100), (23, 6.8, "cda263", 155)):
            flake = (q + 0.02 * noise(q, 6, seed, 1)[:, None]) @ turn((0, 0, lie)) * (0.72, 1.45, 1.1)  # longish, every layer lies another way
            d, _, who = h.cells(flake, freq, seed)
            big = 0.30 + 0.14 * ((who * 31) % 1)
            c = lay(c, hexa("7a5020"), 0.55 * (who > 0.30) * (1 - step(d, big + 0.02, big + 0.10)))
            c = lay(c, hexa(tone), (who > 0.30) * (1 - step(d, big - 0.03, big + 0.01)))
        c = lay(c, hexa("cfa564"), 0.8 * (1 - step(top - y, 0.02, 0.05)) * ~inside)  # the baked edge
        # inside the bite: pale and soft, cut grains, jam
        d, gap, who = h.cells(q, 11, 7)
        pale = np.broadcast_to(hexa("d9ae6b"), q.shape).copy()
        pale = lay(pale, hexa("f0dcae"), (who > 0.60) * (1 - step(d, 0.30, 0.36)))
        pale = lay(pale, hexa("a8763c"), (who < 0.30) * (1 - step(d, 0.24, 0.32)))
        c = np.where(inside[:, None], pale, c)
        # jam: one band all round, of uneven width
        seam = np.abs(z + 0.022 * noise(q, 2.6, 41, 2)) - 0.050 - 0.030 * noise(q, 3.4, 43, 2)
        c = lay(c, hexa("8a2c14"), 1 - step(seam, 0.004, 0.012))
        c = lay(c, JAM, 1 - step(seam, -0.012, -0.004))
        return tones(c, s, 11, 1.07, 0.82)

    parts = [loft(rows, crumb, plane, 42)]
    # grains and berries, half sunk
    spots = [(-0.27, 1.00, 0.085, 0), (-0.06, 0.90, 0.075, 1), (-0.28, 0.70, 0.072, 0), (0.04, 0.63, 0.092, 0), (0.28, 0.69, 0.072, 1), (-0.13, 0.46, 0.078, 0), (0.27, 0.44, 0.080, 0), (-0.30, 0.34, 0.068, 1)]

    def grain(kind, seed):
        color = ORANGE if kind else NUT

        def paint(s):
            c = np.broadcast_to(A(color, float), s.p.shape).copy()
            c = lay(c, A(color) * ((0.78, 0.62, 0.55) if kind else (0.80, 0.72, 0.60)), 1 - step(s.d, 0.012, 0.03))
            c = tones(c, s, seed, 1.10, 0.80)
            if kind:
                return lay(c, hexa("ffc08a"), 1 - step(np.hypot(s.x + 0.022, s.y - 0.025), 0.012, 0.018))  # wet
            return lay(c, hexa("f2e2b8"), 0.9 * (1 - step(np.abs(s.x * 0.5 + s.y * 0.2), 0.005, 0.010)) * (s.d > 0.03))  # the seam of the grain

        return paint

    for side in (1, -1):
        for i, (x, y, r, kind) in enumerate(spots):
            if y + r * 1.15 > min(bar_top(x * side + q) for q in (-r, 0, r)):
                continue  # bitten off
            long = 1.0 if kind else 1.28
            seed = 20 + i
            form = lathe([(r * 0.98, -0.02), (r, 0.012), (r * 0.80, 0.042 + 0.01 * kind), (r * 0.42, 0.062 + 0.014 * kind), (0, 0.068 + 0.016 * kind)], grain(kind, seed), 10, "z", bevel=0, angle=180, bend=lambda v, l=long: v * (l, 1 / l**0.4, 1))
            parts += put(put(form, rot=(0, 0, (35, 0, -50, 15, 0, 70, -20, 0)[i])), (x * side, y, side * 0.166), (0, 0 if side > 0 else 180, 0))

    # wrapper: one skin from the seal to the torn rim and a little way back inside
    at = [-0.50, -0.445, -0.34, -0.225, -0.11, 0.0, 0.11, 0.225, 0.34, 0.445, 0.50]
    round_ = [0.70, 0.94, 1.0, 1.03, 1.05, 1.06, 1.05, 1.03, 1.0, 0.94, 0.70]
    tear = [0.20, 0.335, 0.15, 0.27, 0.11, 0.33, 0.14, 0.255, 0.10, 0.31, 0.16]
    tear_back = [0.16, 0.29, 0.13, 0.34, 0.14, 0.26, 0.12, 0.32, 0.15, 0.28, 0.20]
    levels = [(None, 0.030, 1.03), (-1.075, 0.032, 1.04), (-1.035, 0.046, 1.025), (-0.99, 0.084, 1.005), (-0.94, 0.130, 0.99), (-0.87, 0.176, 0.985), (-0.78, 0.208, 0.99), (-0.66, 0.226, 0.995), (-0.40, 0.232, 1.0), (-0.06, 0.222, 0.995), ("rim", 0.262, 1.02), ("in", 0.236, 0.985), (-0.09, 0.190, 0.93)]
    rows = []
    for y, t, wide in levels:
        ring = []
        for side, teeth in ((1, tear), (-1, tear_back)):
            order = range(11) if side > 0 else range(10, -1, -1)
            for i in order:
                h_ = -1.245 - 0.055 * (i % 2) if y is None else teeth[i] - (0.02 if y == "in" else 0) if isinstance(y, str) else y
                flat = t * (1 if y in (None, -1.075) else round_[i])
                lean = 0.05 * (teeth[i] - 0.2) * side * 2.2 if isinstance(y, str) else 0
                w = 0.008 * math.sin(i * 2.7 + (0 if y is None or isinstance(y, str) else y) * 21 + side) * (y is not None and (isinstance(y, str) or y > -0.7))
                ring.append((at[i] * wide, h_, side * (flat + w) + lean))
        rows.append(ring)

    def print_(s, c):
        y = s.y + 0.02 * np.sin(s.x * 3)
        c = lay(c, ORANGE, line(y + 0.24, 0.125, 0.06))
        c = lay(c, INK, line(y + 0.435, 0.036, 0.15))
        face = np.abs(s.nz) > 0.45
        x = s.x * np.sign(s.nz)
        for i in range(3):  # three chevrons that run ahead
            q = x - (-0.19 + 0.19 * i) + np.abs(s.y + 0.70) * 0.72 - 0.06
            c = lay(c, ORANGE if i == 2 else ORANGE * 0.96, face * line(q, 0.042, 0.12) * (1 - step(np.abs(s.y + 0.70), 0.135, 0.143)))
        return c

    def seal(s, c):
        low = s.y < -1.0
        return lay(c, c * 0.70, 0.55 * low * (np.abs((s.x / 0.1 + 0.5) % 1 - 0.5) < 0.12))

    def inside(s, c):
        return lay(c, hexa("8d8778"), 0.85 * (s.y < 0.30) * (s.nz * s.z < 0) * (np.abs(s.nz) > 0.2) * (s.y > -0.12))

    folds = [lambda s: s.x + 0.33 + (s.y + 0.5) * 0.18 + 9 * (s.y < -0.62) + 9 * (np.abs(s.nz) < 0.4), lambda s: s.x - 0.16 + (s.y + 0.05) * 0.5 + 9 * (np.abs(s.y) > 0.13) + 9 * (np.abs(s.nz) < 0.4)]
    rag = lambda s: 0.95 * step(s.y - np.interp(s.x, at, tear), -0.040, -0.030) * (s.y > 0.06)
    def shadow(s, c):  # painted by hand: the baked shade gets blotchy in the narrow fold
        fold = step(s.y, -1.10, -1.03) * (1 - step(s.y, -1.00, -0.80))
        return c * (1 - 0.20 * fold)[:, None]

    wrapper = loft(rows, paper(31, [print_, seal, inside, shadow], folds, rag), plane, 38)
    wrapper["lit"] = False
    parts.append(wrapper)

    # the torn strip, hinged at the right rim
    grid = []
    for i, u in enumerate(np.linspace(0, 1, 6)):
        top, low = 0.235 + 0.05 * math.sin(u * 2.6) - 0.20 * u**2, -0.20 - 0.12 * u
        row = []
        for j, t in enumerate(np.linspace(0, 1, 5)):
            x = 0.475 + 0.40 * u + (0.0, -0.10, 0.02, -0.12, -0.02)[j] * (i == 5)
            row.append((x, low + (top - low) * t, 0.165 + 0.13 * math.sin(u * 2.3) - 0.06 * u * t))
        grid.append(row)
    parts.append(sheet(grid, 0.022, paper(37, [lambda s, c: lay(c, c * (0.90, 0.89, 0.86), s.back * 1.0)], [lambda s: s.u - 0.42 - 0.2 * s.v], lambda s: 0.95 * step(s.u, 0.86, 0.88)), 60))
    return parts, [], {"grip": (0, -0.55, 0), "ground": {"turn": [79, 0, 24], "sink": 0.04, "note": "lies on its back, bitten end a little raised"}}


# Honey Drops -------------------------------------------------------------------------------------------------------------------

CORE = 0.515  # the dark between the drops
LIT_AT = ((8, 3), (100, 2), (-112, 3), (166, 1), (62, 0), (-127, 0))  # angle from the front to its left, layer; never two side by side above a third, that looks like a face


STREAKS = ((-163, 3.4, -0.62, 0.40), (-154, 1.3, -0.30, 0.40), (132, 3.4, -0.62, 0.40), (141, 1.3, -0.62, -0.05), (86, 2.2, -0.62, 0.40), (-92, 3.0, -0.62, 0.40), (-83, 1.2, -0.10, 0.40))  # angle from the front to its left, half width, from, to


def shining(s, c):
    """Light on the glass in front of the drops: pale upright streaks that run over everything behind it."""
    p = s.p @ b.AXES / SCALE["star_candy"] + A(b.GRIP["star_candy"])
    g = np.degrees(np.arctan2(p[:, 0], p[:, 2]))
    for at, wide, low, high in STREAKS:
        d = np.abs((g - at + 180) % 360 - 180)
        c = lay(c, hexa("e4f1ee"), 0.72 * (1 - step(d, wide - 0.35, wide + 0.35)) * step(p[:, 1], low, low + 0.02) * (1 - step(p[:, 1], high - 0.02, high)))
    return c


def drop_form(d, sides=10):
    return [(0, -d), (d * 0.62, -d * 0.76), (d * 0.97, -d * 0.22), (d * 0.90, d * 0.32), (d * 0.42, d * 0.88), (0, d * 1.34)]


def round_drop(d):
    """The same drop with more rings: half a ball and a cone that leaves it without a bend."""
    return [(0, -d)] + [(d * math.cos(math.radians(a)), d * math.sin(math.radians(a))) for a in (-62, -35, -10, 18, 46)] + [(d * 0.22, d * 1.14), (0, d * 1.30)]


def honey(d, seed, suns=(), shade=1.0, glass=True):
    """Clear honey: light comes in from above and gathers in the opposite lower side."""

    def paint(s):
        up = s.n[:, 2]
        c = np.broadcast_to(A(HONEY, float), s.p.shape).copy() * shade
        c = lay(c, hexa("a45f17") * shade, 0.85 * step(up, 0.05, 0.50))
        c = lay(c, hexa("efb04a") * shade, 0.9 * (1 - step(up, -0.62, -0.12)))
        for at, reach in suns:
            far = np.linalg.norm(s.p - at, axis=1)
            c = lay(c, hexa("ffcf74"), 0.8 * (1 - step(far, reach * 0.45, reach)))
        c = lay(c, hexa("fff1c4"), step(s.glint, 0.955, 0.970))
        return shining(s, c) if glass else c

    return paint


def honey_drops():
    r, sc = 0.62, SCALE["star_candy"]
    places = []
    for layer, n in enumerate((8, 8, 8, 7)):
        for i in range(n):
            g = i / n * 360 + layer * 23 + 8
            places.append((layer, (g + 180) % 360 - 180, 0.236 - 0.010 * ((i * 7 + layer) % 3), -0.555 + layer * 0.285 + 0.02 * math.sin(i * 5), i))
    spot = lambda g, far, y: A((math.sin(math.radians(g)) * far, y, math.cos(math.radians(g)) * far))
    chosen = set()
    for g, layer in LIT_AT:
        near = min((q for q in places if q[0] == layer), key=lambda q: abs((q[1] - g + 180) % 360 - 180))
        chosen.add(places.index(near))
    mid = A(b.GRIP["star_candy"])
    suns = [(b.AXES @ (spot(places[i][1], 0.46, places[i][3]) - mid) * sc, 0.30 * sc / 0.575) for i in chosen]
    parts, glow = [], []

    def hang(row, paint, sides, at, rot, cull=None):
        """Drop with a painted glint on the side that looks outwards and up."""
        p = lathe(row, paint, sides, "y", bevel=0, angle=180)
        p = put(p, at, matrix=rot if isinstance(rot, np.ndarray) else turn(rot))[0]
        old, t = p["spot"], p["turn"]
        away = unit(A((at[0], 0, at[2])))
        aim = unit(A((away[0] - 0.45 * away[2], 0.62, away[2] + 0.45 * away[0])))

        def place(q, n, a):
            s = old(q, n, a)
            s.glint = (n @ t.T) @ aim
            return s

        p["spot"] = place
        if cull is not None:
            at_ = p["v"][p["f"]]
            keep = np.hypot(at_[:, :, 0], at_[:, :, 2]).max(axis=1) > cull
            p["f"] = p["f"][keep]
        return p

    for i, (layer, g, d, y, j) in enumerate(places):
        if layer == 1 and abs(g) < 42:
            continue  # behind the label
        at = spot(g, 0.618 - d, y)
        # the tip leans outwards, so that it shows against the glass
        rot = turn((0, g, 0)) @ turn((24 + 9 * math.sin(j * 2 + layer), 0, 26 * math.cos(j * 1.9 + layer * 2)))
        if i in chosen:
            p = hang(round_drop(d * 1.02), None, 14, at, rot, CORE * 0.955)
            n = p["n"]
            away = unit(A((at[0], 0.25, at[2])))
            p = shine(p, LIT)
            p["c"] = lay(lay(np.broadcast_to(hexa("d9781a"), n.shape), hexa("ffbe52"), step(n @ away, 0.20, 0.62)), hexa("fff0bd"), step(n @ away, 0.60, 0.98))
            glow.append(p)
        else:
            parts.append(hang(drop_form(d), honey(d, i, suns), 8, at, rot, CORE * 0.955))

    def core(s):
        c = np.broadcast_to(hexa("5a300f"), s.p.shape).copy()
        c = lay(c, hexa("3a210d"), step(s.d, 0.36, 0.50))
        for at, reach in suns:
            c = lay(c, hexa("e09a3a"), 0.7 * (1 - step(np.linalg.norm(s.p - at, axis=1), reach * 0.5, reach * 1.1)))
        return shining(s, c)

    parts.append(lathe([(0, -0.74), (CORE, -0.74), (CORE, 0.50)], core, 18, "y", bevel=0, angle=180))

    def glass(s):
        """Thick pressed glass: cool, light at the rims, a soft reflection that runs round."""
        c = np.broadcast_to(hexa("7fa6b0"), s.p.shape).copy()
        c = lay(c, GLASS, step(s.n[:, 2], 0.10, 0.22))
        c = lay(c, hexa("54757f"), 1 - step(s.n[:, 2], -0.5, -0.3))
        c = lay(c, hexa("a9d3dc"), 0.9 * (s.n[:, 2] < -0.9) * np.maximum(line(s.r - 0.46, 0.030), 1 - step(s.r, 0.10, 0.12)))  # pressed ring and dot below
        for g in (62, 205, 318):  # reflections of the sky
            away = np.abs((s.g - g + 180) % 360 - 180)
            c = lay(c, hexa("e6f6f8"), 0.9 * (1 - step(away, 9, 11)) * (s.out > 0.2))
        c = lay(c, hexa("e2b15c"), 0.55 * step(s.d, 0.48, 0.50) * (1 - step(s.d, 0.52, 0.56)))  # honey shines through
        return lay(c, hexa("eefafb"), 0.8 * (1 - step(s.edge, 0.006, 0.010)))

    parts.append(lathe([(0, -0.84), (0.52, -0.84), (0.60, -0.82), (0.625, -0.775), (0.615, -0.725), (0.42, -0.70)], glass, 20, "y", bevel=0, angle=35))
    parts.append(lathe([(0.44, 0.47), (0.615, 0.475), (0.625, 0.52), (0.595, 0.60), (0.52, 0.685), (0.475, 0.74), (0.475, 0.83)], glass, 20, "y", bevel=0, angle=35))
    rib = lambda s: lay(np.broadcast_to(GLASS, s.p.shape), hexa("f2fbfd"), 0.9 * (1 - step(np.abs(s.x + 0.012), 0.014, 0.018)))
    for g in (-61.5, 61.5):  # flat bands of glass, the label is glued to them
        parts += put(b.bar((0.095, 1.24, 0.10), rib, 0.016), tuple(spot(g, 0.570, -0.125)), (0, g, 0))

    rub = lambda s: lay(tones(np.broadcast_to(ORANGE, s.p.shape), s, 51, 1.10, 0.78), ORANGE * 0.45, 0.8 * (1 - step(s.nook, 0, 0.02)))
    parts.append(lathe([(0.44, 0.815), (0.540, 0.815), (0.560, 0.845), (0.540, 0.880), (0.44, 0.880)], rub, 20, "y", bevel=0, angle=60))

    def china(s):
        c = tones(np.broadcast_to(hexa("e4e0d3"), s.p.shape), s, 53, 1.06, 0.80)
        c = lay(c, hexa("b9b3a2"), 0.8 * (1 - step(np.abs(s.r - 0.20), 0.02, 0.05)) * (s.d < 1.16))  # shade round the knob
        return lay(c, A((1.0, 1.0, 0.98)), 0.9 * (1 - step(np.abs(s.r - 0.475), 0.010, 0.016)) * (np.abs((s.g - 236 + 180) % 360 - 180) < 30))  # glaze

    parts.append(lathe([(0.44, 0.875), (0.550, 0.875), (0.572, 0.915), (0.560, 0.965), (0.50, 1.02), (0.36, 1.07), (0.17, 1.105), (0.105, 1.14), (0.150, 1.20), (0.172, 1.255), (0.150, 1.305), (0, 1.325)], china, 18, "y", bevel=0, angle=45))

    wire = lambda s: lay(np.broadcast_to(INK, s.p.shape) * (0.9 + 0.25 * step(s.n[:, 2], 0, 0.5))[:, None], hexa("9aa4ab"), 0.85 * step(s.n[:, 2], 0.72, 0.86))
    parts.append(lathe([(0.47, 0.700), (0.522, 0.712), (0.530, 0.742), (0.505, 0.770), (0.47, 0.772)], lambda s: wire(s), 16, "y", bevel=0, angle=70))
    for x in (-1, 1):
        parts.append(tube([(x * 0.49, 0.735, 0), (x * 0.645, 0.755, 0), (x * 0.672, 0.79, 0), (x * 0.655, 1.03, 0), (x * 0.62, 1.07, 0), (x * 0.34, 1.145, 0), (x * 0.11, 1.15, 0)], 0.031, wire, 6))
    parts.append(tube([(-0.25, 0.735, 0.45), (-0.285, 0.43, 0.655), (-0.255, 0.395, 0.675), (0.255, 0.395, 0.675), (0.285, 0.43, 0.655), (0.25, 0.735, 0.45)], 0.034, wire, 6))

    def printed(s, c):
        x, y = s.x0, s.y + 0.215
        hexa_ = np.max([np.abs(x * math.cos(a) + y * math.sin(a)) for a in np.radians((0, 60, 120))], axis=0)
        c = lay(c, ORANGE, line(hexa_ - 0.118, 0.019, 0.15))
        c = lay(c, ORANGE, 1 - step(np.minimum(np.hypot(x, y + 0.022) - 0.046, np.maximum(np.abs(x) - 0.046 * (1 - (y + 0.005) / 0.075), -0.022 - y)), -0.002, 0.004))  # a drop
        for k in (-1, 1):
            c = lay(c, INK, (1 - step(np.abs(x - k * 0.30), 0.085, 0.09)) * line(y, 0.014, 0.2))
        return lay(c, ORANGE, 1 - step(s.y, -0.40, -0.395))

    grid = []
    for g in np.linspace(-60, 60, 15):
        grid.append([spot(g, 0.585, -0.50 + 0.53 * t) for t in (0, 0.5, 1)])
    face = paper(57, [printed])
    pane = lambda s: np.where((s.around > 0.7)[:, None], face(s), lay(np.broadcast_to(GLASS, s.p.shape), hexa("f2fbfd"), 0.6 * (s.v > 0.9)))  # glass between the paper and the drops
    label = {**sheet(grid, 0.10, pane, 40), "fine": 1.5}
    flat = label["spot"]

    def unrolled(p, n, a):
        s = flat(p, n, a)
        s.around = (n[:, 0] * p[:, 0] + n[:, 2] * p[:, 2]) / np.hypot(p[:, 0], p[:, 2])
        s.x0 = (s.u - 0.5) * math.radians(120) * 0.632
        return s

    label["spot"] = unrolled
    parts.append(label)

    # the bait on its string, left of the label
    side = 78
    twine = lambda s: lay(np.broadcast_to(hexa("b99f6e"), s.p.shape), hexa("6f5a35"), 0.7 * (np.abs((s.d * 22 + s.g / 360) % 1 - 0.5) < 0.18))
    ball = spot(side, 0.792, -0.50)
    parts.append(tube([spot(side - 3, 0.50, 0.765), spot(side - 2, 0.585, 0.70), spot(side - 1, 0.655, 0.57), spot(side, 0.668, 0.40), spot(side, 0.715, 0.0), ball + (0, 0.215, 0)], 0.021, twine, 5))
    parts += put(lathe([(0.030, -0.02), (0.052, 0.0), (0.050, 0.03), (0.024, 0.05)], twine, 8, "y", bevel=0, angle=70), tuple(ball + (0, 0.165, 0)))
    parts.append(hang(drop_form(0.172), honey(0.17, 99, glass=False), 12, tuple(ball), (0, 0, 0)))
    return parts, glow, {"grip": (0, -0.84, 0), "ground": {"turn": [0, 0, 0], "sink": 0.0, "note": "stands"}}


# Moon Cake ---------------------------------------------------------------------------------------------------------------------

CAKE = [(0, -0.30), (0.89, -0.30), (0.985, -0.21), (1.0, 0.0), (0.985, 0.17), (0.925, 0.265), (0.815, 0.285), (0.775, 0.225), (0, 0.235)]
LOBES = [0, 0.55, 1, 1, 1, 0.45, 0, 0, 0]
YOLK = (0.43, 0.155, -0.03)  # half length, half height, height of its middle
BACK = 19  # degrees the cake leans back


def cake(a0, a1, lobe, paint, per=3, extra=()):
    """Round cake about the z axis, top looks to +z, from angle a0 to a1; `lobe` = width of a scallop in degrees."""
    n = int(round((a1 - a0) / lobe)) * per
    angles = np.linspace(a0, a1, n + 1)
    v = []
    for i, g in enumerate(angles):
        out = (-0.052 if i % per == 0 else 0.030)
        for (r, z), w in zip(CAKE, LOBES):
            q = r * (1 + out * w)
            v.append((math.cos(math.radians(g)) * q, math.sin(math.radians(g)) * q, z))
    k = len(CAKE)
    f = [(i * k + j, i * k + k + j, i * k + k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k - 1)]

    def spot(p, nn, a):
        x, y, z = p.T
        r = np.hypot(x, y)
        g = np.degrees(np.arctan2(y, x))
        g = (g - a0 + 20) % 360 + a0 - 20
        return SimpleNamespace(x=x, y=y, z=z, r=r, g=g, wave=(g - a0) / lobe, fore=nn[:, 2], edge=np.full(len(x), 9.0), nook=np.full(len(x), 9.0))

    return [solid(v, outward([*v], f + [tuple(range(k)), tuple(n * k + j for j in range(k))[::-1]])[: len(f)], spot, paint, angle=33), cheek(a0, -1), cheek(a1, 1)]


def cheek(angle, way):
    """Cut face: one plane in upright strips, with its own paint and without baked shade; way = to which side it looks."""
    a = math.radians(angle)
    along, out = A((math.cos(a), math.sin(a), 0)), A((-math.sin(a), math.cos(a), 0)) * way
    rim = [(r * (1 - 0.052 * w), z) for (r, z), w in zip(CAKE, LOBES)]  # a cut always goes through a valley
    low, high = rim[:4], rim[:2:-1]
    us = sorted({0.0, 0.2, 0.4, 0.6, *(q[0] for q in low), *(q[0] for q in high)})
    at = lambda row, u: float(np.interp(u, [q[0] for q in row], [q[1] for q in row]))
    v = [along * u + A((0, 0, at(row, u))) for u in us for row in (low, high)]
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(us) - 1)]
    if np.cross(v[2] - v[0], v[3] - v[0]) @ out < 0:
        f = [q[::-1] for q in f]

    def paint(s):
        lid = np.interp(s.u, [q[0] for q in high], [q[1] for q in high])
        foot = np.interp(s.u, [q[0] for q in low], [q[1] for q in low])
        deep = np.minimum(np.minimum(s.z - foot, lid - s.z), rim[3][0] - s.u)
        c = np.broadcast_to(hexa("e3bd7c"), s.p.shape).copy()
        c = lay(c, hexa("b47c40"), 1 - step(deep, 0.020, 0.030))
        d, _, who = h.cells(np.stack([s.u, s.z, s.u * 0], axis=1) + (way * 3, 0, 0.5), 7, 84)
        paste = np.broadcast_to(A(FILL, float), s.p.shape).copy()
        paste = lay(paste, hexa("6a4657"), 0.8 * (who > 0.55) * (1 - step(d, 0.24, 0.32)))
        far = np.hypot(s.u / YOLK[0], (s.z - YOLK[2]) / YOLK[1])
        paste = lay(paste, hexa("8b74c8"), 0.75 * (1 - step(far, 1.0, 1.75)))
        return lay(c, paste, step(deep, 0.074, 0.086))

    p = solid(v, f, lambda p, nn, aa: SimpleNamespace(u=p @ along, z=p[:, 2], edge=np.full(len(p), 9.0), nook=np.full(len(p), 9.0)), paint, angle=180)
    p["lit"], p["fine"] = False, 1.7
    return p


def baked(seed):
    def paint(s):
        # outside: golden top, darker flank, toasted crest
        c = np.broadcast_to(A(CRUST, float), s.p.shape).copy()
        t = s.z + 0.03 * noise(s.p, 3, seed, 1)
        c = lay(c, hexa("c8934f"), step(t, 0.02, 0.06))
        valley = np.abs((s.wave + 0.5) % 1 - 0.5)
        c = lay(c, hexa("dcb06a"), step(np.abs(s.z), 0.13, 0.17))  # pale towards both edges
        c = lay(c, hexa("9a6530"), 0.6 * (1 - step(valley, 0.05, 0.10)) * (s.r > 0.9) * (np.abs(s.fore) < 0.8))
        top = s.fore > 0.25
        c = lay(c, TOP, top * 1.0)
        c = lay(c, hexa("efd093"), top * 0.75 * step(0.8 * s.n[:, 2] + 0.5 * noise(s.p, 2.2, seed + 1, 1), 0.28, 0.34) * (s.r < 0.77))
        c = lay(c, hexa("c48c48"), 0.9 * top * (1 - step(np.abs(s.r - 0.765), 0.018, 0.030)))  # the groove
        c = lay(c, hexa("b97f3e"), 0.55 * top * step(noise(s.p, 3.6, seed + 2, 2), 0.28, 0.33) * (s.r < 0.74))  # a few toasted places
        low = s.fore < -0.5
        c = lay(c, hexa("b98246"), low * 1.0)
        c = lay(c, hexa("a87038"), low * 0.8 * step(noise(s.p, 2.6, seed + 5, 1), 0.06, 0.12))
        c = lay(c, hexa("e2ba78"), low * step(s.r, 0.735, 0.75))  # pale baked rim
        c = lay(c, hexa("8a5a28"), low * 0.9 * (1 - step(np.abs(s.r - 0.735), 0.016, 0.026)))
        return tones(c, s, seed + 3, 1.05, 0.86)

    return paint


def core(angle, way, lift=0.018, tip=0.0):
    """Half of the lit core on the cut at `angle`; way = -1 / 1, to which side the cut looks."""
    a = math.radians(angle)
    along, out = A((math.cos(a), math.sin(a), 0)), A((-math.sin(a), math.cos(a), 0)) * way
    t = np.radians(np.linspace(-90, 90, 11))
    rings = []
    for k, up in ((1.0, -0.01), (0.93, lift * 0.7), (0.55, lift * 1.25)):
        rings.append([along * (math.cos(x) * YOLK[0] * k - (tip * up if abs(math.cos(x)) < 0.01 else 0)) + A((0, 0, YOLK[2] + math.sin(x) * YOLK[1] * k)) + out * up for x in t])
    v = [q for ring in rings for q in ring] + [A((0, 0, YOLK[2])) + out * lift * 1.25 - along * tip * lift * 1.25]
    n = len(t)
    f = [(k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i) for k in range(2) for i in range(n - 1)] + [(2 * n + i, 2 * n + i + 1, 3 * n) for i in range(n - 1)]
    look = np.cross(A(v[1]) - v[0], A(v[n + 1]) - v[0]) @ out
    p = solid(v, f if look > 0 else [q[::-1] for q in f], None, None, angle=180)
    far = np.linalg.norm((p["v"] @ np.stack([along / YOLK[0], A((0, 0, 1)) / YOLK[1]], axis=1)) - (0, YOLK[2] / YOLK[1]), axis=1)
    p = shine(p, CREAM)
    p["c"] = lay(np.broadcast_to(CREAM * (0.86, 0.82, 1.0), p["v"].shape), hexa("e6deff"), 1 - step(far, 0.2, 1.0))
    return p


def moon_cake():
    parts, glow = [], []
    lean = lambda p: put(p, (0, 0.32, -0.02), (-BACK, 0, 0))
    moon = cake(66, 376, 310 / 17, baked(61))
    moon[0]["fine"] = 1.15

    def crater(s):
        c = tones(np.broadcast_to(TOP, s.p.shape), s, 67, 1.08, 0.84)
        c = lay(c, hexa("a86f35"), 1 - step(s.r / s.r.max(), 0.66, 0.70))
        return lay(c, hexa("8d5826"), 0.8 * (1 - step(np.hypot(s.x + 0.12 * s.r.max(), s.y - 0.25 * s.r.max()) / s.r.max(), 0.36, 0.42)) * (s.r.max() > 0.12))

    for x, y, r in ((-0.35, -0.09, 0.205), (-0.44, 0.40, 0.140), (-0.64, -0.25, 0.060), (-0.34, -0.50, 0.095), (0.44, -0.13, 0.095), (-0.64, 0.10, 0.065)):
        moon.append(put(lathe([(r * 1.22, -0.02), (r * 1.12, 0.030), (r * 0.94, 0.052), (r * 0.78, 0.030), (r * 0.66, 0.010), (0, 0.006)], crater, 14 if r > 0.12 else 11, "z", bevel=0, angle=45), (x, y, 0.232))[0])
    for x, y, r in ((-0.36, 0.22, 0.19), (-0.02, 0.50, 0.115), (0.10, -0.27, 0.10)):  # the underside, seen from behind by whoever holds it
        dish = lathe([(r * 1.20, -0.02), (r * 1.02, 0.036), (r * 0.72, 0.010), (0, 0.006)], crater, 13 if r > 0.12 else 10, "z", bevel=0, angle=45)
        moon += put(dish, (x, y, -0.298), (0, 180, 0))
    parts += lean(moon)
    glow += lean([core(66, -1), core(16, 1)])

    # the tin
    def sheet_metal(s):
        c = np.broadcast_to(A(PAPER, float), s.p.shape).copy()
        c = lay(c, ORANGE, (s.out > 0.3) * line(s.d + 0.56, 0.095, 0.05))
        c = tones(c, s, 71, 1.07, 0.82)
        c = lay(c, hexa("8f8b80"), 0.9 * (s.out < -0.3))
        c = lay(c, hexa("8f8b80"), 0.8 * (s.fore < -0.8) * np.maximum(line(s.r - 0.95, 0.018), line(s.r - 0.30, 0.018)))
        return lay(c, A((0.97, 0.96, 0.93)), 0.8 * (1 - step(s.edge, 0.010, 0.016)))

    parts.append(lathe([(0, -0.84), (1.07, -0.84), (1.13, -0.81), (1.145, -0.76), (1.145, -0.33), (1.19, -0.31), (1.215, -0.265), (1.19, -0.215), (1.13, -0.215), (1.10, -0.26), (1.09, -0.46)], sheet_metal, 24, "y", bevel=0, angle=40))

    # pleated baking paper: points all round, lower where the slice lies on it
    slice_at, slice_half = 27, 31  # degrees from the front to its left
    n, rows = 44, [[], [], [], [], []]
    for i in range(n):
        g = (i + 0.5) / n * 360
        a = math.radians(g)
        away = abs((g - slice_at + 180) % 360 - 180)
        free = step(away, slice_half - 4, slice_half + 10)
        tooth = i % 2
        top = -0.24 + (0.06 + 0.17 * tooth + 0.035 * math.sin(i * 1.7) * tooth) * free
        pleat = 0.022 * (1 if tooth else -1)
        for row, (r, y) in zip(rows, ((1.072 + pleat, -0.46), (1.080 + pleat + 0.035 * free, top), (1.055 + pleat + 0.035 * free, top - 0.004), (1.00 + pleat, -0.42), (0.0, -0.40))):
            row.append((math.sin(a) * r, y, math.cos(a) * r))
    liner = paper(75, [lambda s, c: lay(c, hexa("9a9484"), 0.8 * (1 - step(np.hypot(s.x, s.z), 0.84, 1.0)))], (), lambda s: 0.0 * s.x)
    parts.append(loft(rows, liner, plane, 20, (True, False), zip_=False))

    # baking paper under the slice, hangs over the rim
    out = A((math.sin(math.radians(slice_at)), 0, math.cos(math.radians(slice_at))))
    side = A((out[2], 0, -out[0]))
    grid = []
    for p in np.linspace(-0.5, 0.5, 8):
        row = []
        for q in np.linspace(-0.5, 0.5, 8):
            e = (p + q) * 0.76 + 1.04  # a corner points outwards
            w = (p - q) * 0.62
            at = out * e + side * w
            far = np.hypot(at[0], at[2])
            over = max(0.0, far - 1.20)
            if over > 0:
                at = at / far * (1.20 + 0.055 * (1 - math.exp(-over * 14)) + 0.03 * math.sin(over * 9 + w * 6) * min(1, over * 5))
            y = -0.192 - over * 0.98 - 0.02 * max(0, 0.9 - far)
            row.append((at[0], y, at[2]))
        grid.append(row)
    napkin = sheet(grid, 0.02, paper(79, [lambda s, c: lay(c, hexa("c3b797"), 0.75 * (1 - step(np.hypot(s.u - 0.44, s.v - 0.44), 0.10, 0.13)))], [lambda s: s.u - 0.52, lambda s: s.v - 0.5]), 50)
    parts.append(napkin)

    small = 0.80
    piece = cake(-24, 24, 16, baked(83))
    piece[0]["fine"] = 1.4
    lit = [core(24, 1, 0.010, 2.25), core(-24, -1, 0.010, 2.25)]  # both halves meet at the tip
    # tip outwards over the rim, a little turned, so that a player in front sees a whole cut
    yaw = slice_at + 22
    lay_ = turn((0, yaw, 0)) @ turn((0, 90, 0)) @ turn((-90, 0, 0))  # top up, tip along the yaw
    tip = out * 1.20 + A((0, -0.178 + 0.30 * small, 0)) + side * 0.03
    tilt = turn((0, yaw, 0)) @ turn((-5, 0, 0)) @ turn((0, -yaw, 0))
    parts += put(piece, tuple(tip), size=small, matrix=tilt @ lay_)
    glow += put(lit, tuple(tip), size=small, matrix=tilt @ lay_)
    return parts, glow, {"grip": (0, -0.84, 0), "ground": {"turn": [0, 0, 0], "sink": 0.0, "note": "stands"}}


MAKE = {"speedy_snack": scent_bar, "star_candy": honey_drops, "moon_cake": moon_cake} if "np" in globals() else {}


# Build ------------------------------------------------------------------------------------------------------------------------


def game_turn(degrees):
    """CFrame.Angles(x, y, z) as a matrix: first about z, then y, then x."""
    x, y, z = degrees
    return turn((x, 0, 0)) @ turn((0, y, 0)) @ turn((0, 0, z))


def build(name, folder, form):
    import kit as k

    k.reset()
    b.GRIP[name], b.SCALE[name] = (0, 0, 0), SCALE[name]
    for _ in range(2):  # the second time the paint knows where the middle is
        parts, glow, info_ = MAKE[name]()
        v = np.concatenate([p["v"] for p in b.flat([parts, glow])])
        b.GRIP[name] = tuple((v.min(axis=0) + v.max(axis=0)) / 2)
    parts, glow = b.flat(parts), b.flat(glow)
    rig = m.Rig([("root", None, (0, 0, 0), "whole")])
    all_ = h.whole(b.seat(parts, name, rig))
    for i, p in enumerate(all_["parts"]):
        if not np.isfinite(p["n"]).all() or not np.isfinite(p["v"]).all():
            raise RuntimeError(f"broken part {i}")
    g = h.whole(b.seat([{**p, "paint": None} for p in glow], name, rig)) if glow else None
    v = np.concatenate([all_["v"]] + ([g["v"]] if glow else []))
    low, high = v.min(axis=0), v.max(axis=0)
    show = lambda q: [round(float(x), 3) + 0.0 for x in q]
    extra = len(g["f"]) if glow else 0
    info = {"name": TITLE[name], "triangles": len(all_["f"]), "glow_triangles": extra, "size": show((high - low)[[0, 2, 1]]), "axes": "Roblox: up +Y, front -Z, origin = middle of the piece", "grip": show(m.TURN @ b.place(name, info_["grip"])), "ground": {"turn": info_["ground"]["turn"], "height": round(float(-(v @ m.TURN.T @ game_turn(info_["ground"]["turn"]).T)[:, 1].min()) - info_["ground"]["sink"], 3), "note": info_["ground"]["note"]}}
    if form:
        (folder / f"{name}.json").write_text(json.dumps(m.to_json(name, all_, rig, info), separators=(",", ":")))
    else:
        h.unwrap = b.unwrap
        uv, colors = h.bake(all_, 1024, folder / f"{name}.png", reach=0.16, strength=0.8, margin=5.0)
        b.halve(folder / f"{name}.png", 512)
        h.export(folder, name, all_, uv, colors, rig, info)
    if glow:
        for p in g["parts"]:
            p.pop("tex", None)
        (folder / f"{name}_glow.json").write_text(json.dumps(m.to_json(f"{name}_glow", g, rig, {**info, "triangles": extra, "material": "Neon"}), separators=(",", ":")))
    print("BUILT", name, "triangles", len(all_["f"]), "+", extra, "=", len(all_["f"]) + extra, "size", info["size"], "grip", info["grip"], "parts", " ".join(str(len(p["f"])) for p in all_["parts"]))


# Pictures ----------------------------------------------------------------------------------------------------------------------

LEAN = {"speedy_snack": (-8, 9), "star_candy": (0, 0), "moon_cake": (0, 0)}  # as the drawing shows them: pitch, roll
HERO = {"speedy_snack": (30, 14), "star_candy": (24, 16), "moon_cake": (26, 18)}
CLOSE = {  # name: middle (Blender, studs), reach, yaw, pitch
    "speedy_snack": [("bite", (0.1, -0.05, 0.42), 0.30, 25, 28), ("tear", (0.1, -0.1, 0.0), 0.34, 20, 16), ("flap", (0.3, -0.05, 0.02), 0.28, 62, 8), ("seal", (0, 0, -0.48), 0.30, 30, -14)],
    "star_candy": [("lid", (0, 0, 0.42), 0.40, 28, 20), ("drops", (0.05, -0.2, 0.05), 0.34, 20, 8), ("bait", (0.35, -0.1, -0.22), 0.34, 62, 6), ("foot", (0, 0, -0.35), 0.45, 200, -10)],
    "moon_cake": [("cut", (0.15, -0.05, 0.25), 0.40, 30, 20), ("slice", (0.35, -0.5, -0.18), 0.42, 32, 14), ("crust", (-0.1, 0.1, 0.25), 0.50, 205, 16), ("rim", (-0.35, -0.35, -0.2), 0.40, -35, 24)],
}


def lit_stuff():
    g = h.stuff("Glow", vertex=True, shine=1.0)
    n = g.node_tree.nodes["Principled BSDF"]
    for link in list(n.inputs["Base Color"].links):
        g.node_tree.links.remove(link)
    n.inputs["Base Color"].default_value, n.inputs["Specular IOR Level"].default_value = (0, 0, 0, 1), 0
    return g


def stand(folder, name, kind, at=None, clay=False):
    """The exported piece as Blender objects; `at` = 4x4."""
    made = []
    for part in (name, f"{name}_glow"):
        file = folder / name / f"{part}.json"
        if not file.exists():
            continue
        ob = h.stand(json.loads(file.read_text()))
        ob.data.materials.clear()
        ob.data.materials.append(h.flat_stuff((0, 0, 0)) if kind == "black" else lit_stuff() if "glow" in part else h.stuff("Clay", (0.5, 0.49, 0.47)) if clay else h.stuff("Paint", picture=folder / name / f"{part}.png", rough=0.5, grey=kind == "grey"))
        if at is not None:
            ob.matrix_world = at
        made.append(ob)
    return made


def stage(kind, floor_z):
    import bpy

    scene, camera = h.stage(night=kind == "night")
    floor = next(o for o in bpy.data.objects if o.type == "MESH")
    floor.location.z = floor_z
    if kind == "black":
        world = scene.world.node_tree.nodes["Background"]
        world.inputs[0].default_value, world.inputs[1].default_value = (0.9, 0.9, 0.88, 1), 1
        floor.hide_render = True
    return scene, camera, floor


def shoot(scene, camera, floor, views, size, path_of, light=True):
    import bpy

    sun = bpy.data.objects["Sun"]
    rim = bpy.data.objects["Rim"]
    base = (sun.rotation_euler.z, rim.rotation_euler.z)
    for name, at, reach, yaw, pitch in views:
        turn_ = math.radians(yaw) if light and abs((yaw + 180) % 360 - 180) > 80 else 0  # the back is looked at in the light too
        sun.rotation_euler.z, rim.rotation_euler.z = base[0] + turn_, base[1] + turn_
        hidden = floor.hide_render
        floor.hide_render = hidden or pitch < 0
        h.around(scene, camera, at, reach, [(name, yaw, pitch)], size, path_of)
        floor.hide_render = hidden
    sun.rotation_euler.z, rim.rotation_euler.z = base


def looks(folder, name, form, only):
    import kit as k
    from mathutils import Euler, Matrix

    out = folder / name / "look"
    out.mkdir(exist_ok=True)
    info = json.loads((folder / name / f"{name}.json").read_text())["info"]
    reach = max(info["size"]) * 0.76
    path = lambda kind: lambda n: out / f"{kind}_{n}.png"
    lean = Euler((math.radians(LEAN[name][0]), -math.radians(LEAN[name][1]), 0)).to_matrix().to_4x4()
    o = (0, 0, 0)
    want = lambda what: not only or what in only
    floor_z = -info["size"][1] / 2 - (0.03 if name == "speedy_snack" else 0)
    yaw, pitch = HERO[name]
    if want("black"):
        k.reset()
        scene, camera, floor = stage("black", floor_z)
        stand(folder, name, "black", lean)
        shoot(scene, camera, floor, [("front", o, reach, 0, 3), ("side", o, reach, 90, 3), ("hero", o, reach, yaw, pitch), ("back", o, reach, 205, 20)], 420, path("black"))
    if want("done"):
        k.reset()
        scene, camera, floor = stage("done", floor_z)
        stand(folder, name, "done", lean, form)
        shoot(scene, camera, floor, [("front", o, reach, 0, 3), ("left", o, reach, 90, 3), ("back", o, reach, 180, 6), ("right", o, reach, 270, 3), ("hero", o, reach * 1.02, yaw, pitch), ("slant", o, reach, -38, 20), ("behind", o, reach, 212, 24), ("top", o, reach, 0, 86), ("below", o, reach, 20, -62)], 560, path("done"))
    if want("close"):
        k.reset()
        scene, camera, floor = stage("done", floor_z)
        stand(folder, name, "done", None, form)
        shoot(scene, camera, floor, CLOSE[name], 560, path("close"))
    if want("night"):
        for kind in ("night", "grey"):
            k.reset()
            scene, camera, floor = stage(kind, floor_z)
            stand(folder, name, kind, lean)
            shoot(scene, camera, floor, [("hero", o, reach, yaw, pitch), ("behind", o, reach, 212, 20)] if kind == "night" else [("hero", o, reach, yaw, pitch)], 480, path(kind))
    if want("hand"):
        hand(folder, name, out)


def hand(folder, name, out):
    """Grey figure of 5 studs, the treat in its right hand (shown) and on the ground before it (bait), then the view from 15 studs as in the game."""
    import bpy
    import kit as k
    from mathutils import Euler, Matrix, Vector

    data = json.loads((folder / name / f"{name}.json").read_text())["info"]
    grip = m.TURN.T @ A(data["grip"])
    for kind in ("done", "night"):
        k.reset()
        scene, camera, floor = stage(kind, 0)
        grey = h.stuff("Figure", (0.30, 0.32, 0.36))

        def box(at, size, rot=(0, 0, 0)):
            bpy.ops.mesh.primitive_cube_add(size=1)
            ob = bpy.context.object
            ob.scale = size
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            ob.location, ob.rotation_euler = at, [math.radians(x) for x in rot]
            soft = ob.modifiers.new("b", "BEVEL")
            soft.width, soft.segments = 0.1, 3
            ob.data.materials.append(grey)

        for at, size in (((-0.5, 0, 1), (0.95, 1, 2)), ((0.5, 0, 1), (0.95, 1, 2)), ((0, 0, 3), (2, 1, 2)), ((0, 0, 4.55), (1.15, 1.15, 1.1)), ((1.5, 0, 3), (0.95, 1, 2))):
            box(at, size)
        box((-1.5, -0.05, 3.35), (0.92, 0.95, 1.3))  # right arm, forearm forwards
        box((-1.45, -0.75, 2.85), (0.80, 1.5, 0.80), (-6, 0, 0))
        fist = Vector((-1.42, -1.62, 2.98))
        box(fist, (0.72, 0.62, 0.62))
        if name == "speedy_snack":  # held round the lower half
            at = Matrix.Translation(fist + Vector((0, -0.02, 0.05))) @ Euler((math.radians(-12), 0, math.radians(-20))).to_matrix().to_4x4() @ Matrix.Translation(-Vector(grip))
        else:  # stands on the palm
            at = Matrix.Translation(fist + Vector((0, -0.05, 0.30))) @ Euler((0, 0, math.radians(-14))).to_matrix().to_4x4() @ Matrix.Translation(-Vector(grip))
        stand(folder, name, kind, at)
        t = data["ground"]["turn"]
        rot = Matrix.Rotation(math.radians(20), 4, "Z") @ Matrix((m.TURN.T @ game_turn(t) @ m.TURN).tolist()).to_4x4()
        stand(folder, name, kind, Matrix.Translation((1.2, -3.0, data["ground"]["height"])) @ rot)
        path = lambda n, kind=kind: out / f"hand_{kind}_{n}.png"
        mid = tuple(fist + Vector((0, 0, 0.45)))
        if kind == "done":
            shoot(scene, camera, floor, [("figure", (0, -0.9, 2.5), 2.9, -25, 10), ("near", mid, 1.15, -28, 12), ("side", mid, 1.15, -95, 8), ("player", mid, 1.5, 212, 30), ("bait", (1.2, -3.0, 0.3), 1.05, 20, 24), ("bait_low", (1.2, -3.0, 0.3), 1.05, 75, 6)], 560, path, False)
        else:
            shoot(scene, camera, floor, [("near", mid, 1.15, -28, 12)], 560, path, False)
        # as the player sees the bait from 15 studs: field of view 70 degrees over 1080 lines
        if kind == "done":
            camera.data.sensor_fit = "VERTICAL"
            camera.data.angle_y = math.radians(70)
            there = Vector((1.2, -3.0, 0.6))
            away = Vector((math.sin(math.radians(20)) * math.cos(0.35), -math.cos(math.radians(20)) * math.cos(0.35), math.sin(0.35)))
            camera.location = there + away * 15
            camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
            scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
            scene.render.filepath = str(out / "far.png")
            bpy.ops.render.render(write_still=True)


def row(folder):
    """All three side by side, same scale."""
    import bpy
    import kit as k
    from mathutils import Matrix, Vector

    for kind in ("done", "black"):
        k.reset()
        scene, camera, floor = stage(kind, 0)
        for x, name in zip((-1.35, 0.0, 1.45), IDS):
            info = json.loads((folder / name / f"{name}.json").read_text())["info"]
            lean = Matrix.Rotation(math.radians(-LEAN[name][1] * 0.6), 4, "Y") @ Matrix.Rotation(math.radians(18), 4, "Z")
            stand(folder, name, kind, Matrix.Translation((x, 0, info["size"][1] / 2)) @ (lean if name == "speedy_snack" else Matrix.Rotation(math.radians(20 if name == "star_candy" else 14), 4, "Z")))
        camera.data.lens = 85
        away = Vector((0, -math.cos(0.22), math.sin(0.22)))
        camera.location = Vector((0.08, 0, 0.62)) + away * 10.2
        camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x, scene.render.resolution_y = 1500, 640
        scene.render.filepath = str(folder / ("row.png" if kind == "done" else "row_black.png"))
        bpy.ops.render.render(write_still=True)


def sheets(folder, names):
    import subprocess

    box = lambda x0, y0, x1, y1: [x0 / 2400, y0 / 1500, x1 / 2400, y1 / 1500]
    for name in names:
        look, template = folder / name / "look", str(HERE.parent.parent / "docs" / "konzept-art" / f"{name}.png")
        pic = lambda file, caption, cut=None: [str(look / f"{file}.png"), caption, cut]
        close = {"speedy_snack": ("Biss", "Abriss", "Lasche", "Naht"), "star_candy": ("Deckel", "Tropfen", "Köder an der Schnur", "Fuß"), "moon_cake": ("Anschnitt", "Stück", "Rückseite", "Rand")}[name]
        keys = {"speedy_snack": ("bite", "tear", "flap", "seal"), "star_candy": ("lid", "drops", "bait", "foot"), "moon_cake": ("cut", "slice", "crust", "rim")}[name]
        rows = [
            ("Vorlage", [[template, "schräg", box(330, 340, 1030, 1290)], [template, "vorn", box(1312, 240, 1820, 750)], [template, "Seite", box(1844, 240, 2352, 750)]]),
            ("Modell, gleiche Winkel", [pic("done_hero", "schräg"), pic("done_front", "vorn"), pic("done_left", "Seite")]),
            ("Umriss in Schwarz: Vorlage", [[template, "", box(1312, 832, 2352, 1132)]]),
            ("Umriss in Schwarz: Modell", [pic("black_front", "vorn"), pic("black_side", "Seite"), pic("black_hero", "schräg"), pic("black_back", "hinten schräg")]),
            ("Vier Seiten", [pic("done_front", "vorn"), pic("done_left", "links"), pic("done_back", "hinten"), pic("done_right", "rechts")]),
            ("Schräg, oben, unten", [pic("done_slant", "andere Seite"), pic("done_behind", "hinten schräg"), pic("done_top", "oben"), pic("done_below", "unten")]),
            ("Nah", [pic(f"close_{key}", text) for key, text in zip(keys, close)]),
            ("In der Hand und als Köder (Figur 5 Studs)", [pic("hand_done_figure", "ganz"), pic("hand_done_near", "nah"), pic("hand_done_player", "Blick des Spielers"), pic("hand_done_bait", "Köder, vom Spieler aus"), pic("hand_done_bait_low", "Köder, tief von der Seite")]),
            ("Aus 15 Studs, wie im Spiel (1080 Zeilen, Ausschnitt), dann Nacht und Graustufen", [pic("far", "15 Studs", [0.36, 0.24, 0.64, 0.74]), pic("night_hero", "Nacht"), pic("night_behind", "Nacht, hinten"), pic("hand_night_near", "Nacht, Hand"), pic("grey_hero", "grau")]),
        ]
        plan = folder / name / "sheet.json"
        plan.write_text(json.dumps({"title": f"{TITLE[name]} ({name}): Vorlage und Modell", "rows": [{"label": a, "height": 330 if "Schwarz: Vorlage" in a else 520, "pictures": q} for a, q in rows]}), encoding="utf8")
        subprocess.run([sys.executable, str(HERE / "hero_sheet.py"), str(plan), str(folder / name / f"{name}_sheet.jpg")], check=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    folder = Path(args[0])
    names = [x for x in args[1:] if x in IDS] or list(IDS)
    if "sheet" in args:
        sheets(folder, names)
    else:
        only = args[args.index("--looks") + 1].split(",") if "--looks" in args else []
        for name in names:
            (folder / name).mkdir(parents=True, exist_ok=True)
            if "--keep" not in args:
                build(name, folder / name, "--form" in args)
            if only != ["none"]:
                looks(folder, name, "--form" in args, only)
        if "--row" in args:
            row(folder)
