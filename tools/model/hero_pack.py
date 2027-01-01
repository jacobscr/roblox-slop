"""blender -b --factory-startup --python tools/model/hero_pack.py -- OUT_DIR [0|1|2 ..] [--form] [--draft] [--pictures] [--row] [--check = do swinging parts cut in]
python tools/model/hero_pack.py OUT_DIR --sheet [0|1|2 ..]        (puts the pictures together, needs PIL instead of Blender)

The player's backpacks as hero pieces (docs/stil/heldenstuecke.md): "Patched Sack", "Day Pack", "Frame Pack".
Templates: docs/konzept-art/pack_N.png, their measures: tools/concept/pack.mjs.

Axes of the forms = axes of Roblox in studs: +X right of the wearer, +Y up, +Z away from the back. (0, 0, 0) is the middle of the torso (2 x 2 x 1) on its
back plane; the torso fills x -1..1, y -1..1, z -1..0, the head x -0.6..0.6, y 1..2, z -1.1..0.1, the arms |x| 1..2. The file counts from ORIGIN = the middle
of the back plane of an R15 UpperTorso, 0.2 studs higher, front -Z.

Out: pack_N.json + pack_N.png (one mesh, one texture), pack_2_glow.json (lamp, Neon, vertex colours), pack_N_rig.json (bones, fit).
Cloth is a `Bag`: folds are one function that moves the points AND is painted texel by texel, so creases stay sharp. Whatever lies on cloth is dropped onto it.

Differing from the drawings on purpose:
  all  nothing beside the torso wider than 0.98 to each side, so that the arms can swing (drawn: up to 1.1); nothing below the hips (drawn: 0.4 below);
       straps lie on shoulders, chest and flanks instead of standing off in a bow; cloth hangs, bulges and creases
  0    smaller than the Day Pack; the rope ends are knots, not balls; the rope is tied to two tied-off corners of the sack; the cup hangs by its handle from a
       leather loop; the mouth is gathered into pleats
  1    bottle stands in a sewn sleeve, leather bottom, grab loop is a real loop, the mat is a real spiral; the lid falls back from the head; the two lid buckles
       sit at different heights and the pocket flap is nearly straight, the pocket buckle
       is dark and off the middle, otherwise buckles and flap look like a smiling face
  2    the arch leans back, away from the head; no slanting struts (they ran through the mat), corner plates instead; zip in the lid bag; leather bottom;
       chest strap with buckle; pole held by two clamps; the pennant waves above the arch; the lamp hangs from a hook
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

NAMES = {0: "Patched Sack", 1: "Day Pack", 2: "Frame Pack"}
ORIGIN = (0.0, 0.2, 0.0)
ARGS = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
SHEET = "--sheet" in ARGS

THREAD = None
if not SHEET:
    import numpy as np

    sys.path.append(str(Path(__file__).parent))
    import hero as h
    import hero_beamer as b
    import meadow_animals_a as m
    from mathutils.bvhtree import BVHTree

    A, unit, hexa, lay, step, noise, line = np.array, m.unit, m.hexa, h.lay, h.step, h.noise, h.line
    put, flat, on, lathe, block, solid, smooth, finer = b.put, b.flat, b.on, b.lathe, b.block, b.solid, b.smooth, b.finer
    TAU = math.tau
    AXES = A([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # Roblox -> Blender, its own inverse
    JUTE, ROPE, CANVAS, WHITE, DARK, ORANGE = hexa("a88b5e"), hexa("d2bd8c"), hexa("b09a6c"), hexa("d9d6ca"), hexa("3a4046"), hexa("cf6a2c")
    TIN, LEATHER, GRIME, THREAD = hexa("a9aca6"), hexa("7d5a3a"), hexa("5a4f42"), hexa("e6dcc0")


# Cloth ------------------------------------------------------------------------------------------------------------------------


def outward(v, f):
    """Turns the faces of a closed form so that they look outwards."""
    v = A(v, float)
    v = v - v.mean(axis=0)
    size = sum(v[q[0]] @ np.cross(v[q[i]], v[q[i + 1]]) for q in f for i in range(1, len(q) - 1))
    return f if size > 0 else [q[::-1] for q in f]


def no_fold(x, y, z, g):
    return np.zeros(len(x))


def creases(rows, side=1):
    """Valleys with a ridge beside them, on the outside (side 1) of a bag. rows = (x0, y0, x1, y1, depth, width)."""

    def fold(x, y, z, g):
        out = np.zeros(len(x))
        front = step(np.cos(np.radians(g)) * side, 0.1, 0.5)
        for x0, y0, x1, y1, deep, wide in rows:
            dx, dy = x1 - x0, y1 - y0
            long = math.hypot(dx, dy)
            t = ((x - x0) * dx + (y - y0) * dy) / long**2
            d = ((x - x0) * dy - (y - y0) * dx) / long + 0.03 * np.sin(t * 5 + x0 * 9)
            out += deep * step(t, 0.0, 0.25) * (1 - step(t, 0.6, 1.0)) * (-np.exp(-((d / wide) ** 2)) + 0.6 * np.exp(-(((d - 1.5 * wide) / wide) ** 2)))
        return out * front

    return fold


def both_sides(rows):
    return [*rows, *((-x0, y0 + 0.02, -x1, y1 - 0.03, d * 0.9, w) for x0, y0, x1, y1, d, w in rows)]


class Bag:
    """Closed cloth body. rows = (y, width, depth, z of the back, roundness 2 = oval .. 5 = box) from below to above; smoothed between."""

    def __init__(self, rows, paint, sides=40, steps=2, fold=no_fold, warp=None, caps=(True, True), at=(0, 0, 0), angle=60, flat_back=0.02):
        rows = A([(*r, 3.2)[:5] for r in rows], float)
        rows = A(smooth(rows, steps)) if steps > 1 else rows
        v, a, f = [], [], []
        out = np.zeros((len(rows), sides, 3))
        rest = np.zeros((len(rows), sides, 3))
        turn = np.zeros((len(rows), sides))
        for i, (y, w, d, back, power) in enumerate(rows):
            g = np.linspace(0, TAU, 721)
            way = lambda c: np.sign(c) * np.abs(c) ** (2 / power)
            x, z = way(np.sin(g)) * w / 2, way(np.cos(g)) * d / 2
            long = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
            want = np.arange(sides) / sides * long[-1]
            x, z = np.interp(want, long, x), np.interp(want, long, z)
            rest[i] = np.stack([x, np.full(sides, y), back + d / 2 + z], axis=1)
            turn[i] = np.degrees(np.arctan2(x / (w / 2), z / (d / 2))) % 360
            tx, tz = np.roll(x, -1) - np.roll(x, 1), np.roll(z, -1) - np.roll(z, 1)
            out[i] = np.stack([-tz, tx * 0, tx], axis=1) / np.hypot(tx, tz)[:, None]
        move = fold(*rest.reshape(-1, 3).T, turn.reshape(-1)).reshape(len(rows), sides)
        place = rest + out * move[:, :, None]
        place = place.reshape(-1, 3)
        if warp:
            place = warp(place)
        place[:, 2] = np.maximum(place[:, 2], flat_back)
        a = rest.reshape(-1, 3)
        f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(len(rows) - 1) for j in range(sides)]
        for cap, row in zip(caps, (0, len(rows) - 1)):
            if cap:
                first, mid = row * sides, len(place)
                place = np.concatenate([place, [place[first : first + sides].mean(axis=0)]])
                a = np.concatenate([a, [a[first : first + sides].mean(axis=0)]])
                f += [((first + j, first + (j + 1) % sides, mid) if row else (first + (j + 1) % sides, first + j, mid)) for j in range(sides)]
        low, high = rows[:, 0].min(), rows[:, 0].max()
        ys = rows[:, 0]
        order = np.argsort(ys, kind="stable")

        def spot(p, n, q):
            x, y, z = q[:, :3].T
            w, d, back = (np.interp(y, ys[order], rows[order, c]) for c in (1, 2, 3))
            g = np.degrees(np.arctan2(x / (w / 2), (z - back - d / 2) / (d / 2))) % 360
            e = 0.012
            up = fold(x, y + e, z, g) - fold(x, y - e, z, g)
            side = fold(x + e, y, z, g) - fold(x - e, y, z, g)
            deep = fold(x, y, z, g)
            return SimpleNamespace(x=x, y=y, z=z, g=g, d=y, w=w, slope=-up / (2 * e) - 0.45 * side / (2 * e) * np.cos(np.radians(g)), deep=deep, t=(y - low) / (high - low), front=np.cos(np.radians(g)) > 0.0, edge=np.full(len(x), 9.0), nook=np.full(len(x), 9.0))

        self.part = put(solid(place, f, spot, paint, a, angle=angle), at)[0]


def weave(s, period):
    """Crossed threads, in the plane the cloth lies in."""
    ax = np.argmax(np.abs(s.n), axis=1)
    u = np.where(ax == 0, s.p[:, 1], s.p[:, 0])
    w = np.where(ax == 2, s.p[:, 1], s.p[:, 2])
    k = TAU / period
    return np.sin(u * k) * np.sin(w * k), u, w


def canvas(color, seed=0, seams=(), thread=THREAD, period=0.03, rough=0.035, dirt=0.6, relief=0.9, deco=(), slub=0.014):
    """Sewn cloth: quiet tone, bleached where the sun lies, dirt below, creases from the folds of the form, seams with two rows of stitches.
    seams = functions(s) -> (distance, way along the seam)."""

    def paint(s):
        p = s.p
        c = np.broadcast_to(A(color, float), p.shape).copy()
        for d in deco:
            c = d(s, c)
        cross, u, w = weave(s, period)
        c = c * (1 + rough * cross + 0.035 * noise(p, 1.7, seed, 2) + slub * noise(np.stack([u * 3, w * 34, u * 0], axis=1), 1.0, seed + 1, 1) + slub * noise(np.stack([u * 34, w * 3, u * 0], axis=1), 1.0, seed + 2, 1))[:, None]
        c = lay(c, c * 0.72 + A((0.27, 0.255, 0.225)), 0.55 * step(s.n[:, 2], 0.15, 0.95))  # bleached by the sun
        light = np.clip(getattr(s, "slope", p[:, 0] * 0) * relief, -1, 1)
        c = lay(c, c * 1.22 + 0.05, 0.75 * np.clip(light, 0, 1))
        c = lay(c, c * (0.50, 0.46, 0.44), 0.8 * np.clip(-light, 0, 1))
        c = lay(c, c * (0.55, 0.50, 0.46), np.clip(-getattr(s, "deep", p[:, 0] * 0) * 16, 0, 0.6))
        t = getattr(s, "t", np.ones(len(p)))
        c = lay(c, A(GRIME), dirt * 0.55 * (1 - step(t + 0.05 * noise(p, 2.3, seed + 3, 2), 0.02, 0.28)))  # where it stands on the ground
        for seam in seams:
            d, along = seam(s)
            c = lay(c, c * 0.42, 0.8 * line(d, 0.009))
            c = lay(c, c * 1.18 + 0.03, 0.5 * line(np.abs(d) - 0.018, 0.007))
            dash = (along * 19) % 1 < 0.62
            c = lay(c, thread, 0.85 * dash * line(np.abs(d) - 0.036, 0.0062, 0.4))
        return c

    return paint


def leather(seed=0, color=None, stitch=True):
    """Worn hide: darker in the folds, pale on the rims, a stitched row inside the rim."""
    color = LEATHER if color is None else color

    def paint(s):
        p = s.p
        c = A(color) * (1 + 0.07 * noise(p, 2.2, seed, 2) + 0.06 * noise(p, 24, seed + 1, 2))[:, None]
        c = lay(c, c * 1.3 + 0.06, 0.5 * step(s.n[:, 2], 0.1, 0.9))
        c = lay(c, c * 1.35 + 0.1, 0.6 * (1 - step(s.edge + 0.006 * noise(p, 14, seed + 2), 0.006, 0.02)))
        if stitch:  # one rivet
            d = np.hypot(s.x, s.y - stitch[1]) if isinstance(stitch, tuple) else np.hypot(s.x, s.y)
            c = lay(c, c * 0.45, 0.8 * (1 - step(d, 0.022, 0.034)))
            c = lay(c, TIN * 1.05, 1 - step(d, 0.017, 0.022))
        return c

    return paint


def webbing(seed=0, color=None, stitch=False, dust=0.25):
    """Woven strap: fine ribs across, worn light rims, dust."""
    color = DARK if color is None else color

    def paint(s):
        p = s.p
        c = A(color) * (1.04 + 0.09 * np.sin(s.d * TAU / 0.026) + 0.05 * noise(p, 5, seed))[:, None]
        c = lay(c, c * 1.3 + 0.06, 0.6 * step(s.n[:, 2], 0.0, 0.9))
        c = lay(c, c * 1.35 + 0.07, 0.65 * (1 - step(s.edge, 0.008, 0.02)))
        c = lay(c, hexa("8b8071"), dust * step(noise(p, 3.1, seed + 1), 0.0, 0.8))
        if stitch:
            c = lay(c, THREAD * 0.9, 0.75 * line(s.edge - 0.035, 0.0055) * ((s.d * 18) % 1 < 0.6))
        return c

    return paint


def twisted(seed=0, color=None, pitch=0.17, strands=3):
    """Laid rope: dark gaps between the strands, each with a light back."""
    color = ROPE if color is None else color

    def paint(s):
        t = (s.g / 360 * strands + s.d / pitch * strands / 3) % 1
        c = A(color) * (1 + 0.06 * noise(s.p, 3, seed))[:, None]
        c = lay(c, c * 1.12 + 0.05, 0.7 * line(t - 0.5, 0.25))
        c = lay(c, c * (0.45, 0.40, 0.34), 0.9 * (1 - step(np.minimum(t, 1 - t), 0.04, 0.17)))
        c = c * (1 + 0.06 * np.sin(t * TAU * 4))[:, None]
        return lay(c, GRIME, 0.3 * step(noise(s.p, 2.4, seed + 1), 0.15, 0.8) + 0.25 * step(-s.n[:, 2], 0.2, 1))

    return paint


def cord(points, r, paint, sides=7, caps=(True, True)):
    """b.tube whose paint knows the angle all the way round."""
    plain, b.solid = b.solid, lambda *q, **o: solid(*q, **{**o, "angle": 85})
    p = b.tube(points, r, paint, sides, caps)
    b.solid = plain
    g = p["a"][:, 1] * TAU
    p["a"] = np.stack([p["a"][:, 0], np.cos(g), np.sin(g)], axis=1)
    long = p["a"][:, 0].max()
    p["spot"] = lambda q, n, a: SimpleNamespace(d=a[:, 0], g=np.degrees(np.arctan2(a[:, 2], a[:, 1])) % 360, edge=np.minimum(a[:, 0], long - a[:, 0]), nook=np.full(len(q), 9.0), long=long)
    return p


def pipe(points, r, paint, sides=8, caps=(False, False)):
    """b.tube with a round sheen although it has few sides."""
    plain, b.solid = b.solid, lambda *q, **o: solid(*q, **{**o, "angle": 85})
    p = b.tube(points, r, paint, sides, caps)
    b.solid = plain
    return p


class Ground:
    """What lies under a strap, a patch, a buckle."""

    def __init__(self, parts):
        v, f, first = [], [], 0
        for p in flat(parts):
            v.append(p["v"])
            f.append(p["f"] + first)
            first += len(p["v"])
        self.tree = BVHTree.FromPolygons([tuple(q) for q in np.concatenate(v)], [tuple(int(i) for i in q) for q in np.concatenate(f)])

    def hit(self, start, way):
        at, n, _, _ = self.tree.ray_cast(tuple(start), tuple(unit(A(way, float))))
        if at is None:
            raise RuntimeError(f"nothing under {start}")
        n = A(n)
        return A(at), n if n @ A(way, float) < 0 else -n

    def drop(self, x, y, way=(0, 0, -1)):
        w = unit(A(way, float))
        return self.hit(A((x, y, 0.45)) - w * 5 if way == (0, 0, -1) else A((x, y, 0.45)) - w * 4, w)


def drape(ground, path, wide, tension=0.75, lift=0.004, steps=6):
    """Path of a strap over cloth, seen from behind: rows (x, y). Under tension it bridges hollows. Returns points and normals."""
    path = A(smooth([(*q, 0) for q in path], steps))[:, :2] if len(path) > 2 else A([A(path[0], float) + (A(path[1], float) - path[0]) * t for t in np.linspace(0, 1, steps + 1)])
    ahead = np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    z = A([max(ground.drop(q[0] + o * -d[1] * wide / 2, q[1] + o * d[0] * wide / 2)[0][2] for o in (-0.9, 0, 0.9)) for q, d in zip(path, ahead)])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    high = z.copy()
    for i in range(len(z)):  # the tight line over the bumps
        for j in range(i + 2, len(z)):
            s = (t[i : j + 1] - t[i]) / (t[j] - t[i])
            high[i : j + 1] = np.maximum(high[i : j + 1], z[i] + (z[j] - z[i]) * s)
    z = z + (high - z) * tension + lift
    pts = np.column_stack([path, z])
    way = np.gradient(pts, axis=0)
    n = A([unit(np.cross(A((d[1], -d[0], 0)), w)) for d, w in zip(ahead, way)])
    n *= np.sign(n[:, 2])[:, None]
    return pts, n


def ribbon(points, normals, wide, thick, paint, bevel=0.3, caps=True):
    """Flat strap along a line, lying on `points`, standing up along `normals`."""
    pts, ns = A(points, float), A(normals, float)
    ahead = np.gradient(pts, axis=0)
    wide = np.broadcast_to(wide, len(pts))
    thick = np.broadcast_to(thick, len(pts))
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    v, a = [], []
    for p, n, w, width, th, d in zip(pts, ns, ahead, wide, thick, long):
        side = unit(np.cross(n, w))
        n = unit(np.cross(w, side))
        e = min(th * bevel, width * 0.2)
        for x, y in ((-1, 0), (1, 0), (1, th - e), (1 - 2 * e / width, th), (-1 + 2 * e / width, th), (-1, th - e)):
            v.append(p + side * x * width / 2 + n * y)
            a.append((d, x * width / 2, y / th, width))
    k, n = 6, len(pts)
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    if caps:
        f += [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]
    total = long[-1]
    spot = lambda q, nn, s: SimpleNamespace(d=s[:, 0], x=s[:, 1], y=s[:, 0], top=s[:, 2], edge=np.minimum(s[:, 3] / 2 - np.abs(s[:, 1]), np.minimum(s[:, 0], total - s[:, 0]) + 0.004), nook=np.full(len(q), 9.0), long=total)
    return solid(v, outward(v, f), spot, paint, a, angle=52)


def fit(parts, at, n, up=(0, 1, 0), lift=0.0, size=1.0):
    """Sets a part (z = away from the cloth) onto a place of the cloth."""
    z = unit(A(n, float))
    x = unit(np.cross(A(up, float), z))
    return put(parts, tuple(A(at, float) + z * lift), size=size, matrix=np.stack([x, np.cross(z, x), z], axis=1))


def frame(w, hgt, rim, thick, paint, cut=0.3):
    """Ring of a buckle with a real hole."""

    def ring(x, y):
        c = min(x, y) * cut
        return [(x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y)]

    e = rim * 0.3
    rows = [(ring(w / 2, hgt / 2), 0), (ring(w / 2, hgt / 2), thick - e), (ring(w / 2 - e, hgt / 2 - e), thick), (ring(w / 2 - rim, hgt / 2 - rim), thick), (ring(w / 2 - rim, hgt / 2 - rim), 0)]
    v = [(*p, z) for q, z in rows for p in q]
    f = [(r * 8 + j, r * 8 + (j + 1) % 8, r * 8 + 8 + (j + 1) % 8, r * 8 + 8 + j) for r in range(4) for j in range(8)]
    spot = lambda p, n, a: SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], d=p[:, 0], edge=np.maximum(np.minimum(np.abs(np.abs(p[:, 0]) - w / 2), np.abs(np.abs(p[:, 1]) - hgt / 2)), thick - p[:, 2]), nook=np.full(len(p), 9.0))
    if np.cross(A(v[1]) - v[0], A(v[9]) - v[0]) @ (1, 0, 0) < 0:
        f = [q[::-1] for q in f]
    return solid(v, f, spot, paint, angle=40)


def pin(w, t, paint, low, high):
    """Flat bar with sloping sides, only what can be seen of it."""
    x, y, e = w / 2, t / 2, t * 0.3
    v = [(-x, -y, low), (x, -y, low), (x, -y + e, high), (-x, -y + e, high), (-x, y - e, high), (x, y - e, high), (x, y, low), (-x, y, low)]
    spot = lambda p, n, a: SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], d=p[:, 0], edge=np.abs(np.abs(p[:, 1]) - y + e), nook=np.full(len(p), 9.0))
    return solid(v, [(0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 6, 7)], spot, paint, angle=30)


def buckle(w=0.24, hgt=0.2, seed=0, strap=0.03):
    """Orange ladder buckle: the strap runs up through the ring, over the dark bar and down again. z = 0 is the cloth under the strap."""
    orange, dark = b.coat(ORANGE, seed=seed, spots=0, chips=0.0, fade=0.3, grime=0.4, under=hexa("e09a68")), b.metal(DARK, seed + 1, rub=0.5)
    return [*put(frame(w, hgt, 0.042, 0.062, orange), (0, 0, 0)), pin(w - 0.05, 0.05, dark, strap + 0.005, strap + 0.042)]


def body_path(points, off, steps=5):
    """Line pulled tight over shoulders, chest and flanks of the torso, `off` away from it. Returns points and normals."""
    out, ns, soft = [], [], 0.04  # edges of the body taken a little round
    off = off + soft
    for p in smooth(points, steps):
        q = np.clip(p, (-1 + soft, -1 + soft, -1 + soft), (1 - soft, 1 - soft, -soft))
        d = p - q
        long = np.linalg.norm(d)
        if long < 1e-6:
            raise RuntimeError(f"strap goes through the body at {p}")
        out.append(q + d / long * off)
        ns.append(d / long)
    return A(out), A(ns)


def mirror(parts):
    """The other side of the body: x turned round."""
    out = []
    for p in flat(parts):
        old = p["spot"]
        flip = np.diag([-1.0, 1, 1])
        out.append({**p, "v": p["v"] * (-1, 1, 1), "n": p["n"] * (-1, 1, 1), "f": p["f"][:, ::-1], "turn": flip @ p["turn"], "at": p["at"] * (-1, 1, 1), "spot": old})
    return out


def flank_strap(path, wide, thick, paint, off=0.008, soft=0.018):
    """Strap round the flank. path = (way round the body, y): 0..1 chest from the middle outwards, 1..2 flank, 2..3 back inwards. Every edge
    lies on the body by itself, so that the strap does not twist to a point where it crosses a corner slantwise."""

    def place(u, y, lift):
        q = off + lift
        for k, (cx, cz) in enumerate(((1 - soft, soft - 1), (1 - soft, -soft))):
            t = (u - (k + 1 - soft)) / (2 * soft)
            if 0 <= t <= 1:
                g = (k + t) * math.pi / 2
                return (cx + math.sin(g) * (soft + q), y, cz - math.cos(g) * (soft + q))
        return (u, y, -1 - q) if u < 1 else (1 + q, y, u - 2) if u < 2 else (3 - u, y, q)

    line_ = A(smooth([(*p, 0) for p in path], 6))[:, :2]
    keep, last = [0], line_[0]
    for i, p in enumerate(line_[1:-1], 1):  # dense where a corner or a bend is, sparse elsewhere
        close = min(abs(p[0] - 1), abs(p[0] - 2)) < 0.14
        if np.linalg.norm(p - last) > (0.045 if close else 0.2):
            keep.append(i)
            last = p
    line_ = line_[keep + [len(line_) - 1]]
    ahead = np.gradient(line_, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line_, axis=0), axis=1))])
    v, a, e = [], [], thick * 0.3
    for p, w, d in zip(line_, ahead, long):
        for x, lift in ((-1, 0), (1, 0), (1, thick - e), (1 - 2 * e / wide, thick), (-1 + 2 * e / wide, thick), (-1, thick - e)):
            v.append(place(p[0] - w[1] * x * wide / 2, p[1] + w[0] * x * wide / 2, lift))
            a.append((d, x * wide / 2, lift / thick, wide))
    k, n = 6, len(line_)
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    top = f[3]
    if np.cross(A(v[top[1]]) - v[top[0]], A(v[top[2]]) - v[top[0]]) @ (0, 0, -1) < 0:
        f = [q[::-1] for q in f]
    total = long[-1]
    spot = lambda q, nn, s: SimpleNamespace(d=s[:, 0], x=s[:, 1], y=s[:, 0], top=s[:, 2], edge=np.minimum(s[:, 3] / 2 - np.abs(s[:, 1]), np.minimum(s[:, 0], total - s[:, 0]) + 0.004), nook=np.full(len(q), 9.0), long=total)
    return solid(v, f, spot, paint, a, angle=52)


def shoulder_straps(wide, pad, back, seed, top, stitch=True, under=(-0.36, 0.55)):
    """Padded strap over the shoulder, buckle on the chest, thin strap round the flank. Both sides."""
    x = 0.775
    pts, ns = body_path([(x - 0.33, top - 0.35, 0.25), (x - 0.20, top - 0.12, 0.25), (x - 0.02, 1.14, 0.22), (x, 1.3, -0.25), (x, 1.3, -0.75), (x, 1.22, -1.2), (x + 0.01, 0.8, -1.3), (x + 0.02, 0.4, -1.3), (x + 0.03, 0.12, -1.3)], 0.014, 3 if seed < 60 else 2)
    n = len(pts)
    thick = pad * (0.55 + 0.45 * np.sin(np.linspace(0.35, math.pi - 0.3, n)))
    width = wide * (1 - 0.35 * step(np.linspace(0, 1, n), 0.86, 1.0) - 0.25 * (1 - step(np.linspace(0, 1, n), 0.0, 0.2)))
    out = [ribbon(pts, ns, width, thick, webbing(seed, stitch=stitch), 0.4)]
    y, inner = under
    out.append(flank_strap([(x + 0.03, 0.30), (x + 0.03, 0.05), (x + 0.045, -0.13), (x + 0.11, -0.31), (1.0, -0.445), (1.16, -0.535), (1.42, -0.57), (1.75, (y - 0.57) / 2 - 0.05), (2.0, y - 0.03), (2.2, y), (3 - inner, y + 0.02)], 0.125, 0.028, webbing(seed + 3)))
    out += fit(buckle(0.24, 0.2, seed + 5), (x + 0.03, 0.06, -1.01), (0, 0, -1))
    return [out, mirror(out)]


# Tier 0: Patched Sack ------------------------------------------------------------------------------------------------------------


def knot(r, paint, seed=0, sides=6):
    """Overhand knot: a real loop that runs through itself."""
    pts = [((math.sin(t) + 2 * math.sin(2 * t)) * r * 0.42, (math.cos(t) - 2 * math.cos(2 * t)) * r * 0.42, -math.sin(3 * t) * r * 0.55) for t in np.linspace(0, TAU, 14)]
    return cord(pts, r * 0.5, paint, sides, (False, False))


def frayed(at, way, r, seed):
    """Loose threads at the end of a rope."""
    paint = lambda s: ROPE * (1.02 + 0.18 * np.sin(s.g / 57.3 * 7) + 0.05 * noise(s.p, 9, seed))[:, None]
    return fit(lathe([(0, 0.0), (r * 0.95, 0), (r * 1.5, r * 2.6), (r * 1.1, r * 3.0), (0, r * 2.0)], paint, 9, bevel=0), at, way, (0.3, 0.1, 1))


def patch(ground, at, size, rot, paint, thick=0.022, n=5, stiff=0.0, outline=None):
    """Piece of cloth or sheet metal that lies on the sack, rim turned down onto it."""
    w, t = size
    c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = np.linspace(-1, 1, n)
    place = lambda x, y: (at[0] + x * c - y * s_, at[1] + x * s_ + y * c)
    wob = outline or (lambda i, j: (0, 0))
    grid = A([[(x * w / 2 + wob(i, j)[0], y * t / 2 + wob(i, j)[1]) for i, x in enumerate(u)] for j, y in enumerate(u)])
    z = A([[ground.drop(*place(*q))[0][2] for q in row] for row in grid])
    if stiff:  # metal does not follow every fold: the best plane, bent a little, raised until it clears the cloth
        flat_ = grid.reshape(-1, 2)
        m_ = np.column_stack([flat_, np.ones(len(flat_)), flat_[:, 0] ** 2])
        best = (m_ @ np.linalg.lstsq(m_, z.reshape(-1), rcond=None)[0]).reshape(n, n)
        z = z * (1 - stiff) + best * stiff + max(0, (z - best).max() * stiff * 0.6)
    v, a = [], []
    for j in range(n):
        for i in range(n):
            x, y = place(*grid[j, i])
            v.append((x, y, z[j, i] + thick + 0.012 * (1 - max(abs(u[i]), abs(u[j])) ** 4)))
            a.append((*grid[j, i], 0))
    rim = [(0, i) for i in range(n)] + [(j, n - 1) for j in range(1, n)] + [(n - 1, i) for i in range(n - 2, -1, -1)] + [(j, 0) for j in range(n - 2, 0, -1)]
    for j, i in rim:
        x, y = place(*(grid[j, i] * 1.015))
        v.append((x, y, ground.drop(x, y)[0][2] - 0.02))
        a.append((*grid[j, i], 1))
    f = [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(n - 1) for i in range(n - 1)]
    k = len(rim)
    f += [(n * n + q, n * n + (q + 1) % k, rim[(q + 1) % k][0] * n + rim[(q + 1) % k][1], rim[q][0] * n + rim[q][1]) for q in range(k)]
    spot = lambda p, nn, s: SimpleNamespace(x=s[:, 0], y=s[:, 1], d=s[:, 0] + s[:, 1], edge=np.minimum(w / 2 - np.abs(s[:, 0]), t / 2 - np.abs(s[:, 1])), nook=np.full(len(p), 9.0), t=np.ones(len(p)))
    part = solid(v, f, spot, paint, a, angle=50)
    return part, place


def yarn(ground, place, size, counts, paint, reach=0.06, r=0.016, seed=0):
    """Coarse stitches over the rim of a patch. They lie on whatever is below."""
    w, t = size
    rng = np.random.default_rng(seed)
    out = []
    for side, count in zip(range(4), counts):
        for i in range(count):
            u = (-1 + 2 * (i + 0.5) / count) * 0.88 + rng.uniform(-0.05, 0.05)
            e = reach * rng.uniform(0.8, 1.15)
            k = rng.uniform(-0.02, 0.02)
            a_, b_ = [((u * w / 2 + k * q, sgn * (t / 2 + q * e)) if side < 2 else (sgn * (w / 2 + q * e), u * t / 2 + k * q)) for q in (-0.9, 1.0) for sgn in ((1, -1)[side % 2],)]
            pts = []
            for q, lift in ((0, -0.010), (0.16, 0.009), (0.84, 0.009), (1, -0.010)):
                x, y = place(a_[0] + (b_[0] - a_[0]) * q, a_[1] + (b_[1] - a_[1]) * q)
                pts.append(ground.drop(x, y)[0] + (0, 0, lift))
            out.append(cord(pts, r, paint, 5, (False, False)))
    return out


def patched_sack():
    n = 13

    def fold(x, y, z, g):
        wob = 0.35 * np.sin(np.radians(g) * 2 + 0.6) + 0.22 * np.sin(np.radians(g) * 5 + 2)
        ray = np.cos(np.radians(g) * n + wob * 3)
        ray = np.where(ray > 0, np.abs(ray) ** 0.8, -np.abs(ray) ** 1.4)
        every = 0.75 + 0.25 * np.sin(np.radians(g) * 3 + 1)
        close = 0.040 * step(y, -0.10, 0.6) * (1 - 0.35 * step(y, 0.62, 0.74)) + 0.030 * step(y, 0.8, 1.0)
        sag = 0.0
        for q, (at, deep, wide, tilt, mid, reach) in enumerate(((-0.70, 0.046, 0.065, 0.12, 15, 75), (-0.12, 0.034, 0.06, -0.16, -45, 48), (-0.05, 0.030, 0.055, 0.20, 62, 40), (-0.56, 0.040, 0.065, 0.12, 105, 55), (-0.55, 0.040, 0.065, -0.12, 250, 55))):
            away = (g - mid + 180) % 360 - 180
            d = y - at - tilt * away / 90 - 0.03 * np.sin(away / 22 + q)
            sag = sag + deep * np.exp(-((away / reach) ** 4)) * (-np.exp(-((d / wide) ** 2)) + 0.7 * np.exp(-(((d + 1.5 * wide) / wide) ** 2)))
        return close * ray * every + sag

    def warp(p):  # it hangs a little to one side, the mouth nods outwards
        p = p.copy()
        p[:, 0] += 0.035 * step(p[:, 1], 0.1, 0.9) - 0.02 * step(-p[:, 1], 0.2, 0.7)
        top = step(p[:, 1], 0.84, 1.02)
        p[:, 1] += top * (0.05 * np.sin(p[:, 0] * 5 + 0.8) - 0.10 * step(p[:, 2], 0.45, 0.85))
        return p

    rows = [(-0.9, 0.66, 0.46, 0.13, 2.3), (-0.885, 0.98, 0.70, 0.05, 2.5), (-0.74, 1.29, 0.91, 0.02, 2.7), (-0.5, 1.39, 0.97, 0.02, 2.7), (-0.15, 1.33, 0.92, 0.02, 2.6), (0.2, 1.13, 0.81, 0.04, 2.5), (0.46, 0.86, 0.66, 0.09, 2.3), (0.64, 0.58, 0.48, 0.17, 2.1)]
    jute = canvas(JUTE, 3, period=0.042, rough=0.06, slub=0.045, dirt=0.75, relief=1.1, seams=[lambda s: (np.where(s.front, 9.0, np.abs(s.x)), s.y)])
    body = Bag(rows, jute, 52, 2, fold, warp, (True, False))
    neck = [(0.64, 0.58, 0.48, 0.17, 2.1), (0.72, 0.42, 0.38, 0.22, 2), (0.79, 0.42, 0.38, 0.22, 2), (0.9, 0.68, 0.56, 0.18, 2), (1.0, 0.86, 0.64, 0.21, 2.1), (1.045, 0.89, 0.65, 0.22, 2.1), (1.04, 0.80, 0.56, 0.265, 2.1), (0.97, 0.56, 0.38, 0.32, 2), (0.9, 0.2, 0.14, 0.44, 2)]
    inside = lambda s, c: lay(c, c * 0.5, step(s.w * 0 + (s.n[:, 2] > 0.35) * 1.0, 0, 1) * (1 - step(np.hypot(s.x, s.z - 0.5), 0.12, 0.36)))
    mouth = Bag(neck, canvas(JUTE * 1.02, 3, period=0.042, rough=0.06, slub=0.045, dirt=0, relief=0.8, deco=(inside,)), 52, 1, fold, warp, (False, True))
    sack = [body.part, mouth.part]
    ground = Ground(sack)
    rope = twisted(5)
    out = [*finer(sack, 1.0)]

    # closing rope: two and a half turns, tied in front
    turns = [(0.035 + math.sin(t) * 0.248, 0.685 + 0.095 * t / (TAU * 2.3) + 0.008 * math.sin(t * 2), 0.41 + math.cos(t) * 0.225) for t in np.linspace(-0.3, TAU * 2.3 - 0.3, 31)]
    out.append(cord(turns, 0.05, rope, 7))
    out += put(knot(0.095, rope), (0.03, 0.735, 0.69), (10, 15, 20))
    for name, path, seed in (("rope_end_1", [(0.07, 0.72, 0.70), (0.155, 0.64), (0.195, 0.50), (0.20, 0.38), (0.19, 0.28)], 7), ("rope_end_2", [(-0.01, 0.72, 0.70), (-0.1, 0.61), (-0.145, 0.49), (-0.15, 0.37)], 8)):
        line_ = [A(path[0])]
        for q in smooth([(*p[:2], 0) for p in path], 3)[2:]:
            line_.append(ground.drop(q[0], q[1])[0] + (0, 0, 0.052))
        z = A([p[2] for p in line_])
        for i in range(1, len(z) - 1):  # hangs from the knot, free of the cloth where the sack falls back
            z[i] = max(z[i], (z[i - 1] + z[i + 1]) / 2 - 0.004)
        pts = np.column_stack([A(line_)[:, :2], z])
        way = unit(pts[-1] - pts[-2])
        out += on(name, [cord(pts, 0.041, twisted(seed), 6), *put(knot(0.082, twisted(seed)), tuple(pts[-1] + way * 0.03), (0, 0, 40 * seed)), *frayed(pts[-1] + way * 0.075, way, 0.036, seed)])

    # shoulder ropes: from the neck over shoulder, chest and flank to a tied-off corner of the sack
    for s in (1, -1):
        path = [(0.22, 0.72, 0.42), (0.35, 0.87, 0.335), (0.50, 0.98, 0.235), (0.645, 1.035, 0.13), (0.712, 1.056, -0.03), (0.745, 1.056, -0.2), (0.765, 1.056, -0.45), (0.76, 1.07, -0.85), (0.765, 0.96, -1.065), (0.77, 0.45, -1.06), (0.79, -0.1, -1.06), (0.88, -0.45, -1.06), (1.04, -0.6, -0.97), (1.05, -0.66, -0.5), (1.045, -0.72, 0.0), (0.91, -0.76, 0.12), (0.74, -0.8, 0.19), (0.64, -0.83, 0.24)]
        pts = []
        for p in smooth([(q[0] * s, *q[1:]) for q in path], 4):
            q = np.clip(p, (-1, -1, -1), (1, 1, 0))
            d, side = p - q, abs(q[0]) > 0.999 and q[2] < -0.02
            off = 0.045 if side else 0.056
            if np.linalg.norm(d) < 1e-9:  # the soft line cut a corner of the body
                way = A((s, 0, 0)) if 1 - abs(p[0]) < min(1 - p[1], p[2] + 1, -p[2]) else A((0, 1, 0)) if 1 - p[1] < min(p[2] + 1, -p[2]) else A((0, 0, -1)) if p[2] + 1 < -p[2] else A((0, 0, 1))
                q = np.where(way != 0, np.sign(way) * (1, 1, 1) * (1, 1, 1), p)
                q = A([s if way[0] else p[0], 1 if way[1] else p[1], (0 if way[2] > 0 else -1) if way[2] else p[2]])
                p = q + way * off
            elif np.linalg.norm(d) < off:
                p = q + unit(d) * off
            pts.append(p)
        pts = [p for i, p in enumerate(pts) if i in (0, len(pts) - 1) or i % 2 or unit(pts[i + 1] - p) @ unit(p - pts[i - 1]) < 0.996]  # straight runs need few rings
        r = [0.043 if abs(p[0]) > 1 else 0.052 for p in pts]
        out.append(cord(pts, r, twisted(11 + s), 7))
        # corner of the sack, a pebble inside, tied off
        way = unit(A((0.72 * s, -0.5, -0.18)))
        ear = [(0.10, -0.08), (0.062, 0.02), (0.058, 0.05), (0.088, 0.09), (0.098, 0.135), (0.07, 0.175), (0, 0.185)]
        skin = canvas(JUTE, 21, period=0.042, rough=0.06, slub=0.045, dirt=0.3)
        at = A((0.585 * s, -0.775, 0.26))
        out += fit(lathe(ear, skin, 12, bevel=0, angle=89), at, way)
        ring_ = [(math.cos(t) * 0.085, math.sin(t) * 0.085, 0.03 + 0.03 * t / TAU) for t in np.linspace(0, TAU * 1.6, 14)]
        out += fit(cord(ring_, 0.032, twisted(15), 6), at, way)

    # patches
    def tent(s):
        c = canvas(ORANGE, 31, period=0.024, rough=0.07, dirt=0)(SimpleNamespace(**vars(s), slope=s.x * 0))
        c = lay(c, c * 0.6, 0.7 * line(s.edge - 0.03, 0.007))  # hem
        c = lay(c, c * 0.8 + 0.17, 0.35 * step(noise(s.p, 2.5, 33), 0.0, 0.5))
        return lay(c, c * 1.25 + 0.06, 0.5 * (1 - step(s.edge, 0.005, 0.02)))

    size = (0.48, 0.43)
    rough = lambda k: lambda i, j: (0.014 * math.sin(3 * i + 5 * j + k), 0.014 * math.cos(4 * i + 2 * j + k))
    one, place = patch(ground, (-0.30, -0.33), size, 6, tent, 0.02, 6, outline=rough(1))
    out += finer(one, 1.25) + yarn(Ground([sack, one]), place, size, (4, 4, 3, 3), twisted(37, pitch=0.06), seed=1)
    sheet = b.metal(TIN, 41, rub=0.7, rust=0.02, oil=0.15)

    def tin(s):
        c = sheet(s)
        for x, y in ((-0.14, 0.13), (0.14, 0.125), (0.145, -0.13), (-0.135, -0.135)):
            c = lay(c, b.SOOT, 0.8 * (1 - step(np.hypot(s.x - x, s.y - y), 0.012, 0.022)))
        for x in (-0.05, 0.05):  # two pressed grooves: it was a can once
            c = lay(lay(c, c * 0.55, 0.8 * line(s.x - x, 0.012)), c * 1.3 + 0.05, 0.6 * line(s.x - x - 0.02, 0.009))
        return c

    size = (0.35, 0.33)
    two, place = patch(ground, (0.32, -0.56), size, -9, tin, 0.028, 4, stiff=0.7, outline=rough(4))
    out += finer(two, 1.3) + yarn(Ground([sack, two]), place, size, (3, 3, 3, 3), twisted(39, pitch=0.06), seed=2)

    # cup of an old can, hangs by its handle from a leather loop that is sewn to the sack
    metal_ = b.metal(TIN * 0.96, 51, rub=0.8, oil=0.25, turned=0.3)
    both = lambda s: lay(metal_(s), b.SOOT, 0.72 * (s.out < -0.3) + 0.6 * ((s.fore > 0.5) & (s.d < 0.0)))
    cup = [lathe([(0, -0.16), (0.118, -0.16), (0.13, -0.145), (0.118, -0.12), (0.122, 0.0), (0.126, 0.13), (0.142, 0.145), (0.138, 0.165), (0.114, 0.155), (0.108, -0.1), (0, -0.1)], both, 18, "y", bevel=0)]
    cup.append(b.tube(smooth([(0.115, 0.1, 0), (0.2, 0.105, 0), (0.235, 0.03, 0), (0.215, -0.06, 0), (0.115, -0.105, 0)], 3), 0.02, metal_, 6, (False, False)))
    rest_, n_ = ground.hit((1.45, -0.12, 2.1), (-0.68, 0.0, -1.0))
    down = unit(A((0, -1, 0)) + n_ * n_[1])  # everything hangs along the slope of the sack
    mouth_way = unit(A((0.90, -0.24, -0.22)))
    mouth_way = unit(mouth_way - n_ * (mouth_way @ n_) * 0.75)  # lies with its side on the sack
    up = -down - n_ * 0.35  # the handle leans on the sack, the belly of the cup rests below it
    up = unit(up - mouth_way * (up @ mouth_way))
    spin = np.stack([up, mouth_way, np.cross(up, mouth_way)], axis=1)
    center = rest_ + n_ * 0.12
    gap = lambda c: min((q - A(t[0])) @ A(t[1]) for q in put(cup[:1], tuple(c), matrix=spin)[0]["v"] for t in (ground.tree.find_nearest(tuple(q)),))
    for _ in range(12):  # until the cup touches the sack and does not reach into it
        center = center + n_ * (0.006 - gap(center))
    top = center + up * 0.222
    hang, hn = ground.hit(top - down * 0.36 + n_ * 2, -n_)
    slope = unit(A((0, -1, 0)) + hn * hn[1])
    tab = [hang - hn * 0.008, hang + slope * 0.06 + hn * 0.016, hang + slope * 0.14 + hn * 0.03, hang + slope * 0.18 + hn * 0.032]
    out.append(ribbon(smooth(tab, 2), [hn] * 7, 0.11, 0.022, leather(61, stitch=(0, 0.055))))
    loop = tab[-1] - slope * 0.012 + hn * 0.012
    way, mid = unit(top - loop), (top + loop) / 2
    side = unit(np.cross(way, spin[:, 2]))
    eye = [mid + way * math.sin(t) * (np.linalg.norm(top - loop) / 2 + 0.018) + side * math.cos(t) * 0.032 for t in np.linspace(0, TAU, 11)]
    hook = loop - A((0, 0.05, 0))
    print("CUP gap", round(float(gap(center)), 3), "cord off plumb", round(math.degrees(math.acos(-way[1])), 1), "center", center.round(3))
    out += on("cup", [*put(cup, tuple(center), matrix=spin), cord(eye, 0.016, twisted(63, pitch=0.06), 5, (False, False))])
    bones = [("root", None, ORIGIN, "sack and ropes, stays on the back"), ("cup", "root", tuple(hook + A((0, 0.05, 0))), "tin cup, swings from its loop"),
             ("rope_end_1", "root", (0.05, 0.73, 0.69), "long end of the rope, swings from the knot"), ("rope_end_2", "root", (0.0, 0.73, 0.69), "short end of the rope")]
    return out, [], bones


# Tier 1: Day Pack -----------------------------------------------------------------------------------------------------------------


def rolled(r, half, paint, sides=26, pinch=(0.4,), turns=3):
    """Mat rolled up along x: the last layer ends in a real step, its ends show the spiral; `pinch` = where straps press."""
    step_ = 0.1
    row = [(0, -half + 0.015), (r * 0.5, -half + 0.01), (r - 0.03, -half), (r - 0.005, -half + 0.03)]
    for x in sorted([-q for q in pinch] + [*pinch]):
        row += [(r, x - 0.1), (r - 0.022, x - 0.035), (r - 0.022, x + 0.035), (r, x + 0.1)]
    row += [(r - 0.005, half - 0.03), (r - 0.03, half), (r * 0.5, half - 0.01), (0, half - 0.015)]
    seam = 200.0

    def bend(v):
        g = (np.degrees(np.arctan2(v[:, 1], v[:, 0])) - seam) % 360
        return v * np.column_stack([1 + step_ * (1 - g / 360)] * 2 + [np.ones(len(v))]) + np.column_stack([v[:, 0] * 0, v[:, 1] * 0, np.zeros(len(v))])

    def skin(s):
        c = paint(s)
        end = np.abs(s.fore) > 0.6
        g = ((s.g - seam) % 360) / 360
        layer = (s.r / r * turns * 1.0 + g) % 1
        ends = lay(c * 1.05, b.SOOT, 0.85 * (1 - step(np.minimum(layer, 1 - layer), 0.05, 0.13)))
        c = np.where(end[:, None], ends, c)
        d = ((s.g - seam + 180) % 360 - 180) * r / 57.3
        return lay(c, c * 0.35, 0.8 * (1 - step(np.abs(d + 0.015), 0.008, 0.03)) * ~end)  # the lip of the last layer

    return lathe(row, skin, sides, "x", bevel=0, bend=bend, angle=42)


def loop_band(r, wide, at, paint, sides=22, way="x"):
    return lathe([(r - 0.02, -wide / 2), (r + 0.024, -wide / 2), (r + 0.024, wide / 2), (r - 0.02, wide / 2)], lambda s: paint(SimpleNamespace(**{**vars(s), "d": s.g / 57.3 * r, "edge": wide / 2 - np.abs(s.d)})), sides, way, bevel=0, at=at, angle=40)


def panel_seams(half, low=None):
    """Seams of a sewn bag: one down each corner between front and side, one along the bottom panel."""
    out = [lambda s: (np.where(s.front, np.abs(s.x) - half, 9.0), s.y)]
    if low is not None:
        out.append(lambda s: (s.y - low - 0.012 * np.sin(s.x * 3), s.x + s.z))
    return out


def with_base(low, seed):
    """Lower part of a bag in leather."""
    hide = leather(seed, stitch=False)

    def deco(s, c):
        return np.where((s.y < low + 0.012 * np.sin(s.x * 3))[:, None], hide(s), c)

    return deco


def flap_lid(y, w, d, back, tall, paint, drop=0.06, sides=36, steps=2, bulge=1.0, at=(0, 0, 0), dents=(), roof=None):
    """Cloth lid with a rim that hangs over the bag below, longer in the middle of the front."""
    rows = [(y + 0.035, w - 0.09, d - 0.09, back + 0.045, 3.6), (y, w - 0.03, d - 0.03, back + 0.01, 3.6), (y + 0.012, w, d, back, 3.6)]
    rows += [(y + tall * t, w * a, d * q, back + e, k) for t, a, q, e, k in roof or ((0.45, 0.985, 0.97, 0.02, 3.3), (0.75, 0.91, 0.86, 0.07, 3.0), (0.93, 0.72, 0.62, 0.14, 2.6), (1.0, 0.36, 0.28, 0.24, 2.2))]
    rows = [*rows[:3], *[tuple(q) for q in smooth(rows[2:], steps)[1:]]]

    def fold(x, yy, z, g):
        out = np.zeros(len(x))
        front = step(np.cos(np.radians(g)), 0.0, 0.5)
        for q in dents:
            out -= 0.022 * np.exp(-(((x - q) / 0.07) ** 2)) * front * step(yy, y - 0.05, y + 0.02)
        rim = 1 - step(yy, y + 0.02, y + tall * 0.6)
        return out + 0.011 * np.sin(np.radians(g) * 9 + 0.8 * np.sin(np.radians(g) * 2)) * rim * bulge * step(np.cos(np.radians(g)), -0.7, -0.2)

    def warp(p):
        p = p.copy()
        front = step(p[:, 2], back + d * 0.5, back + d * 0.95)
        low_ = 1 - step(p[:, 1], y + 0.02, y + tall * 0.7)
        p[:, 1] -= drop * front * low_ * (1 - (p[:, 0] / (w / 2)) ** 2)
        return p

    return Bag(rows, paint, sides, 1, fold, warp, (False, True), at)


def white_cloth(seed, rim, seams=(), dirt=0.25, dents=()):
    """Rain cloth: a hem along the rim."""
    hem = lambda s: (s.y - rim, s.x + s.z)
    rub = lambda s, c: lay(c, c * 0.8, 0.3 * np.max([1 - step(np.abs(np.abs(s.x - q) - 0.07), 0.0, 0.03) for q in dents], axis=0) * s.front) if dents else c
    return canvas(WHITE, seed, [hem, *seams], hexa("8f8d84"), 0.022, 0.012, dirt, 0.9, (rub,))


def day_pack():
    half = 0.545
    fold_ = creases(both_sides([(0.66, 0.42, 0.2, 0.3, 0.020, 0.05), (0.36, 0.2, 0.62, -0.02, 0.018, 0.05), (0.62, -0.18, 0.3, -0.34, 0.016, 0.045), (0.0, 0.42, 0.28, 0.16, 0.012, 0.045)]))

    def fold(x, y, z, g):
        side = step(np.abs(np.sin(np.radians(g))), 0.75, 0.98)
        sag = 0.0  # two folds on each flank: one clear lower edge, flat above it
        for at, tilt, tall in ((0.30, 0.22, 0.16), (-0.08, -0.16, 0.13)):
            d = y - at - (tilt + 0.05 * np.sign(x)) * (z - 0.4) - 0.03 * np.sign(x)
            sag = sag + 0.011 * step(d, -0.014, 0.014) * (1 - step(d, 0.02, tall)) * (1 - step(np.abs(z - 0.42), 0.12, 0.27))
        sag = sag * side
        puff = 0.018 * np.exp(-((np.abs(x) - half) / 0.05) ** 2) * (np.cos(np.radians(g)) > 0) * -1  # the seams pull in
        return fold_(x, y, z, g) + sag + puff * step(y, -0.5, -0.35)

    rows = [(-0.55, 0.94, 0.5, 0.12, 3.0), (-0.535, 1.2, 0.66, 0.06, 3.4), (-0.42, 1.35, 0.74, 0.03, 3.6), (-0.1, 1.4, 0.79, 0.025, 3.6), (0.3, 1.38, 0.78, 0.025, 3.5), (0.65, 1.3, 0.72, 0.03, 3.3), (0.86, 1.14, 0.6, 0.07, 3.0)]
    main = Bag(rows, canvas(CANVAS, 5, panel_seams(half, -0.33), deco=(with_base(-0.33, 9),), dirt=0.45), 38, 2, fold, flat_back=0.045)
    lid = flap_lid(0.62, 1.47, 0.87, 0.02, 0.58, white_cloth(11, 0.70, dents=(-0.4, 0.4)), 0.05, 38, 2, dents=(-0.4, 0.4),
                   roof=((0.45, 0.985, 0.95, 0.035, 3.3), (0.72, 0.92, 0.78, 0.13, 3.0), (0.92, 0.74, 0.54, 0.25, 2.6), (1.0, 0.38, 0.24, 0.40, 2.2)))  # its roof falls back from the head
    lid = lid.part
    out = [main.part]

    # front pocket with a real flap
    wrinkle = creases([(0.4, -0.05, 0.1, -0.2, 0.014, 0.04), (-0.38, -0.1, -0.12, -0.24, 0.014, 0.04), (0.3, -0.36, 0.05, -0.3, 0.012, 0.04)])
    zb = 0.74
    pocket = Bag([(-0.47, 0.78, 0.2, zb, 3.2), (-0.455, 0.92, 0.27, zb, 3.6), (-0.3, 0.98, 0.33, zb, 3.6), (-0.08, 0.96, 0.33, zb, 3.4), (0.06, 0.9, 0.25, zb, 3)], canvas(CANVAS * 1.03, 15, [lambda s: (s.y + 0.37, s.x), lambda s: (np.where(s.front, np.abs(s.x) - 0.40, 9.0), s.y)], dirt=0.5), 28, 2, wrinkle, flat_back=0.5)
    flap = flap_lid(-0.07, 1.04, 0.42, zb - 0.03, 0.2, white_cloth(17, -0.025, dents=(0.21,)), 0.03, 28, 1, 0.6, dents=(0.21,))
    flap.part["v"][:, 2] = np.maximum(flap.part["v"][:, 2], 0.6)
    out += [pocket.part, flap.part]
    ground = Ground([pocket.part, flap.part])
    pts, ns = drape(ground, [(0.21, 0.06), (0.21, -0.05), (0.21, -0.2), (0.21, -0.33)], 0.12, 0.7, steps=3)
    out.append(ribbon(pts, ns, 0.12, 0.026, webbing(19)))
    i = int(np.argmin(np.abs(pts[:, 1] + 0.225)))
    out += finer(fit([{**q, "paint": b.metal(DARK, 24, rub=0.7)} for q in flat(buckle(0.23, 0.19, 23))], pts[i], ns[i]), 1.3)  # dark and off the middle: three orange ones read as a face

    # lid straps: sewn on top of the lid, through the buckle, loose end below
    ground = Ground([main.part, lid])
    straps = []
    for x in (-0.4, 0.4):
        pts, ns = drape(ground, [(x, 1.05), (x, 0.85), (x, 0.6), (x, 0.4), (x, 0.19 if x < 0 else 0.1)], 0.125, 0.45, steps=3)
        straps.append(ribbon(pts, ns, 0.125, 0.028, webbing(25)))
        i = int(np.argmin(np.abs(pts[:, 1] - (0.41 if x < 0 else 0.29))))
        out += finer(fit(buckle(0.25, 0.21, 27 + i), pts[i], ns[i]), 1.3)
        top, tn = ground.drop(x, 1.04)
        straps += fit(block((0.17, 0.12, 0.03), leather(29), 0.01), top, tn, lift=0.042)  # sewn-on tab holds the upper end
    # grab loop
    hold = [(-0.2, 1.17, 0.52), (-0.17, 1.235, 0.52), (-0.08, 1.285, 0.52), (0.08, 1.285, 0.52), (0.17, 1.235, 0.52), (0.2, 1.17, 0.52)]
    line_ = A(smooth(hold, 2))
    normal = A([unit((p[0] * 1.6, 0.35, 0)) for p in line_])
    straps.append(ribbon(line_, normal, 0.11, 0.034, webbing(31)))
    out += on("lid", [lid, *straps])

    # mat under the bottom: two straps come out of the seam and go round it
    mat = lambda s: canvas(ORANGE, 35, period=0.03, rough=0.03, dirt=0)(SimpleNamespace(**vars(s), slope=s.x * 0))
    out += put(rolled(0.2, 0.68, mat, pinch=(0.4,)), (0, -0.765, 0.42))
    for x in (-0.4, 0.4):
        out.append(loop_band(0.198, 0.085, (x, -0.765, 0.42), webbing(37)))
        out += finer(fit(buckle(0.15, 0.14, 39), (x, -0.70, 0.618), (0, 0.33, 1)), 1.2)

    # bottle in a sleeve that is sewn to the side
    at = (0.825, 0, 0.4)
    steel, cap, dark = b.coat(WHITE, seed=43, spots=0, grime=0.3, fade=0.1, broken=True, wear=1.4), b.coat(ORANGE, seed=45, spots=0, chips=0.2), webbing(47)
    skin = lambda s: np.where((s.d > 0.27)[:, None], cap(s), steel(s))
    out.append(lathe([(0, -0.36), (0.115, -0.36), (0.124, -0.33), (0.124, 0.17), (0.105, 0.23), (0.07, 0.262), (0.07, 0.275), (0.09, 0.28), (0.09, 0.375), (0.075, 0.395), (0, 0.395)], skin, 18, "y", bevel=0, at=at, angle=40))
    sleeve = lambda s: lay(canvas(DARK, 49, period=0.03, rough=0.07, dirt=0.2)(s), THREAD * 0.9, 0.7 * line(s.y + 0.03, 0.009) * ((s.g / 9) % 1 < 0.6))
    out.append(Bag([(-0.43, 0.2, 0.2, 0.3, 2.2), (-0.415, 0.27, 0.27, 0.265, 2.3), (-0.3, 0.295, 0.3, 0.25, 2.3), (-0.06, 0.28, 0.285, 0.258, 2.2), (0.0, 0.275, 0.28, 0.26, 2.2), (0.0, 0.245, 0.25, 0.275, 2.2), (-0.05, 0.24, 0.24, 0.28, 2.2)], sleeve, 18, 1, lambda x, y, z, g: 0.003 * np.sin(np.radians(g) * 6 + y * 9), None, (True, False), (at[0], 0, 0)).part)
    out.append(loop_band(0.128, 0.05, (at[0], 0.11, at[2]), webbing(51), 16, "y"))
    out += fit(block((0.06, 0.07, 0.1), webbing(51), 0.01), (0.69, 0.11, 0.4), (1, 0, 0))

    out += shoulder_straps(0.27, 0.075, 0, 53, 0.85)
    bones = [("root", None, ORIGIN, "bag, mat, bottle, shoulder straps"), ("lid", "root", (0, 0.68, 0.05), "lid with its two straps and the grab loop, hinge at the back; opens with rx from 0 to -25, further it would meet the head")]
    return out, [], bones


# Tier 2: Frame Pack ---------------------------------------------------------------------------------------------------------------


def frame_pack():
    white, dark = b.coat(WHITE, seed=3, spots=0, grime=0.35, fade=0.12, wear=1.6, broken=True), b.metal(DARK, 5, rub=0.6)
    orange = b.coat(ORANGE, seed=7, spots=0, chips=0.3, grime=0.5)
    X, R = 0.68, 0.055
    arch = [(-X, -0.92, 0.085), (-X, 0.80, 0.085), (-X, 1.02, 0.14), (-X + 0.01, 1.3, 0.235), (-X + 0.07, 1.47, 0.285), (-X + 0.24, 1.60, 0.325), (-0.2, 1.64, 0.335), (0.2, 1.64, 0.335)]
    arch = arch[:-1] + [(-x, y, z) for x, y, z in arch[:-1][::-1]]
    bow = smooth(arch, 2)
    bow = [q for q in bow if q[1] < -0.9 or q[1] > 0.78]
    straight = lambda y: (-X, y, 0.085)
    out = [pipe(bow, R, white, 7, (True, False))]
    at_y = lambda y: next(p for p in bow if p[1] >= y) if y > 0.8 else straight(y)
    for y in (-0.44, 1.14):
        z = float(at_y(y)[2])
        out.append(pipe([(-X, y, z), (X, y, z)], 0.038, dark, 8, (False, False)))
        for x in (-X, X):
            out.append(lathe([(R, -0.06), (R + 0.02, -0.055), (R + 0.02, 0.055), (R, 0.06)], dark, 8, "y", bevel=0, at=(x, y, z)))
    for x in (-0.25, 0.25):
        out.append(pipe([(x, 1.14, float(at_y(1.14)[2])), (x, 1.63, 0.332)], 0.03, dark, 7, (False, False)))
    for x in (-X, X):
        out += put(lathe([(R, -0.05), (R + 0.03, -0.042), (R + 0.03, 0.042), (R, 0.05)], orange, 10, "y", bevel=0), (x, 0.90, 0.103), (10, 0, 0))
        # shelf: arm, corner plate, cap
        out.append(pipe([(x, -0.92, 0.085), (x, -0.92, 0.80)], R, white, 9, (False, False)))
        out.append(lathe([(0, -0.05), (0.066, -0.05), (0.07, -0.04), (0.07, 0.04), (0.06, 0.055), (0, 0.055)], orange, 10, bevel=0, at=(x, -0.92, 0.82)))
        out += put(b.plate([(0, 0), (0.16, 0), (0, 0.16)], 0.03, dark, 0.008), (x, -0.885, 0.125), (0, -90, 0))
    out.append(pipe([(-X, -0.92, 0.77), (X, -0.92, 0.77)], 0.036, dark, 8, (False, False)))
    out.append(pipe([(-X, -0.92, 0.09), (X, -0.92, 0.09)], 0.036, dark, 8, (False, False)))
    for x in (-0.42, 0.42):
        out.append(b.bar((0.1, 0.028, 0.68), webbing(9), 0.008, (x, -0.904, 0.43)))  # straps of the shelf, the mat lies on them
    for y, w in ((0.35, 0.9),):
        out.append(b.bar((w, 0.3, 0.06), canvas(DARK, 11, period=0.035, rough=0.1, dirt=0), 0.02, (0, y, 0.055)))  # pads on the wearer's side

    # main bag and the white bag on top of it
    half = 0.49
    fold_ = creases(both_sides([(0.56, 0.3, 0.16, 0.16, 0.020, 0.048), (0.3, 0.06, 0.55, -0.12, 0.018, 0.048), (0.05, 0.36, 0.26, 0.12, 0.012, 0.04), (0.52, -0.16, 0.2, -0.25, 0.012, 0.04)]))
    press = lambda x, g: -0.024 * np.exp(-(((np.abs(x) - 0.33) / 0.06) ** 2)) * step(np.cos(np.radians(g)), 0.2, 0.6)
    pull = lambda x, g: -0.016 * np.exp(-(((np.abs(x) - half) / 0.045) ** 2)) * (np.cos(np.radians(g)) > 0)
    fold = lambda x, y, z, g: fold_(x, y, z, g) + press(x, g) + pull(x, g) * step(y, -0.35, -0.2)
    main = Bag([(-0.415, 0.8, 0.5, 0.2, 2.9), (-0.40, 1.09, 0.66, 0.14, 3.2), (-0.28, 1.21, 0.78, 0.11, 3.4), (0.0, 1.275, 0.86, 0.10, 3.4), (0.3, 1.245, 0.82, 0.10, 3.3), (0.5, 1.12, 0.7, 0.13, 3.0), (0.57, 0.9, 0.56, 0.18, 2.8)],
               canvas(CANVAS, 13, panel_seams(half, -0.2), deco=(with_base(-0.2, 17),), dirt=0.35), 28, 2, fold)
    zip_y = 0.80

    def zipper(s, c):
        d = s.y - zip_y - 0.01 * np.cos(s.x * 3)
        here = s.front & (np.abs(s.x) < 0.47)
        c = lay(c, c * 0.72, 0.7 * here * (1 - step(np.abs(d), 0.038, 0.046)))
        c = lay(c, DARK * 0.75, here * (1 - step(np.abs(d), 0.022, 0.028)))
        teeth = ((s.x * 26) % 1 < 0.5) ^ (d > 0)
        return lay(c, TIN, 0.9 * here * teeth * (1 - step(np.abs(d), 0.010, 0.015)))

    fold2 = creases([(0.5, 0.66, 0.2, 0.74, 0.012, 0.035), (-0.48, 0.72, -0.15, 0.64, 0.012, 0.035), (0.1, 0.98, 0.42, 0.9, 0.012, 0.035), (-0.05, 0.95, -0.4, 0.88, 0.012, 0.035)])
    top = Bag([(0.53, 0.86, 0.54, 0.18, 3), (0.535, 1.12, 0.72, 0.13, 3.3), (0.6, 1.19, 0.80, 0.115, 3.4), (0.78, 1.18, 0.80, 0.125, 3.3), (0.95, 1.0, 0.68, 0.17, 2.9), (1.04, 0.74, 0.46, 0.25, 2.5), (1.065, 0.34, 0.2, 0.36, 2.2)],
              canvas(WHITE, 19, [lambda s: (s.y - 0.92, s.x + s.z)], hexa("8f8d84"), 0.022, 0.012, 0.15, 0.9, (zipper,)), 28, 2, lambda x, y, z, g: fold2(x, y, z, g) + press(x, g))
    lamp_at = A((0.845, 0.60, 0.36))

    def lamplight(p):  # the lamp warms the cloth beside it
        old = p["paint"]

        def paint(s):
            c = old(s)
            away = np.linalg.norm(s.p @ AXES.T + A(ORIGIN) - lamp_at, axis=1)
            return lay(c, np.minimum(c * (1.16, 0.98, 0.72) + (0.06, 0.03, 0.0), (1.0, 0.90, 0.68)), 0.7 * np.exp(-((away / 0.30) ** 2)))

        return {**p, "paint": paint}

    main, top = lamplight(main.part), lamplight(top.part)
    out += finer([main, top], 1.05)
    ground = Ground([main, top])
    for x in (-0.33, 0.33):
        pts, ns = drape(ground, [(x, 1.02), (x, 0.9), (x, 0.6), (x, 0.3), (x, 0.0), (x, -0.3), (x, -0.39)], 0.105, 0.85, steps=2)
        out.append(ribbon(pts, ns, 0.105, 0.026, webbing(21)))
        for y in (0.68, 0.17):
            i = int(np.argmin(np.abs(pts[:, 1] - y)))
            out += finer(fit(buckle(0.21, 0.18, 23 + int(y * 10)), pts[i], ns[i]), 1.3)
    tip, tn = ground.drop(0.20, zip_y)
    out += fit(block((0.035, 0.11, 0.02), b.coat(ORANGE, seed=25, spots=0, chips=0), 0.006), tip + A((0, -0.06, 0)), tn, lift=0.018)  # pull of the zip
    # two rows of loops to hang things on
    for y in (0.35, -0.03):
        pts, ns = drape(ground, [(-0.25, y), (0.25, y)], 0.06, 0.6, steps=3)
        out.append(ribbon(pts, ns + 0.0, 0.055, 0.018, webbing(27, stitch=False)))

    # side bags on the tubes
    for s in (-1, 1):
        cx = 0.803 * s
        ripple = lambda x, y, z, g, s=s: 0.010 * np.sin(y * 21 + np.sin(np.radians(g) * 2 + s) * 1.3) * step(y, -0.3, -0.15) * (1 - step(y, 0.05, 0.15))
        bag = Bag([(-0.34, 0.20, 0.28, 0.26, 2.6), (-0.315, 0.28, 0.42, 0.2, 2.9), (-0.22, 0.312, 0.47, 0.18, 3.1), (-0.12, 0.318, 0.48, 0.175, 3.2), (-0.02, 0.316, 0.475, 0.178, 3.2), (0.08, 0.307, 0.465, 0.18, 3.2), (0.16, 0.28, 0.42, 0.2, 3)], canvas(CANVAS * 1.02, 31 + s, [lambda q: (q.y + 0.23, q.x + q.z)], dirt=0.4), 16, 1, ripple, None, (True, False), (cx, 0, 0))
        cover = flap_lid(0.085, 0.335, 0.52, 0.16, 0.17, white_cloth(33 + s, 0.125), 0.05, 14, 1, 0.4, (cx, 0, 0))
        side = [lamplight(bag.part), lamplight(cover.part)] if s > 0 else [bag.part, cover.part]
        out += side
        under = Ground(side)
        pts, ns = drape(under, [(cx, 0.2), (cx, 0.1), (cx, -0.05), (cx, -0.17)], 0.085, 0.7, steps=2)
        out.append(ribbon(pts, ns, 0.085, 0.022, webbing(35)))
        i = int(np.argmin(np.abs(pts[:, 1] + 0.01)))
        out += finer(fit(buckle(0.17, 0.15, 37 + s), pts[i], ns[i]), 1.3)
        for y in (-0.16, 0.05):  # loops round the tube
            out.append(loop_band(R + 0.002, 0.06, (X * s, y, 0.085), webbing(39), 8, "y"))
            out.append(b.bar((0.05, 0.06, 0.14), webbing(39), 0.01, (X * s, y, 0.17)))

    # sleeping mat
    mat = lambda s: canvas(ORANGE, 41, period=0.03, rough=0.03, dirt=0)(SimpleNamespace(**vars(s), slope=s.x * 0))
    out += put(rolled(0.205, 0.80, mat, 16, (0.42,), 3.0), (0, -0.66, 0.44))
    for x in (-0.42, 0.42):
        out.append(loop_band(0.204, 0.095, (x, -0.66, 0.44), webbing(43), 16))
        out += finer(fit(buckle(0.17, 0.15, 45), (x, -0.60, 0.654), (0, 0.28, 1)), 1.2)

    # pole with pennant, held by two clamps
    px, pz = -0.56, 0.45
    for y in (1.14, 1.50):
        z = float(at_y(y)[2])
        out.append(block((0.1, 0.09, pz - z + 0.06), dark, 0.018, (px, y, (pz + z) / 2)))
        out.append(lathe([(0, 0), (0.028, 0), (0.028, 0.02), (0, 0.02)], orange, 6, bevel=0, at=(px, y, pz + 0.029)))
    out.append(lathe([(0, 1.06), (0.021, 1.06), (0.019, 1.975), (0.03, 1.98), (0.03, 1.995), (0, 1.998)], dark, 7, "y", bevel=0, at=(px, 0, pz)))
    cols, long = 9, 0.50
    v, a = [], []
    for back in (0, 1):
        for i in range(cols):
            t = i / (cols - 1)
            wave = 0.045 * math.sin(t * 6.0 + 0.3) * t**0.7
            hi, lo = 1.97 - 0.03 * t, 1.735 + 0.02 * t
            cut = 0.10 * step(A([t]), 0.72, 1.0)[0]
            for j, y in enumerate((lo, (hi + lo) / 2, hi)):
                x = t * long - (cut if j == 1 else 0)
                v.append((px + x, y, pz + wave + (0.007 if back else -0.007)))
                a.append((t, j / 2, back))
    k = cols * 3
    f = [q for i in range(cols - 1) for j in range(2) for q in ((i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3), (k + i * 3 + j, k + i * 3 + j + 3, k + i * 3 + j + 4, k + i * 3 + j + 1))]
    rim = [(i * 3, i * 3 + 3) for i in range(cols - 1)] + [(k - 3, k - 2), (k - 2, k - 1)] + [(i * 3 + 5, i * 3 + 2) for i in range(cols - 2, -1, -1)]
    f += [(p, q, q + k, p + k) for p, q in rim]

    def pennant(s):
        c = canvas(ORANGE, 51, period=0.024, rough=0.05, dirt=0)(s)
        c = lay(c, c * 0.72 + 0.22, 0.6 * step(s.x + 0.08 * noise(s.p, 5, 53), 0.55, 1.0))  # bleached towards the tip
        return lay(c, c * 0.55, 0.7 * line(np.minimum(s.v, 1 - s.v) - 0.12, 0.03))

    spot = lambda p, n, q: SimpleNamespace(x=q[:, 0], v=q[:, 1], slope=np.cos(q[:, 0] * 6 + 0.3) * 0.35 * (q[:, 2] * 2 - 1), edge=np.full(len(p), 9.0), nook=np.full(len(p), 9.0), d=q[:, 0])
    flag = solid(v, outward(v, f), spot, pennant, a, angle=70)
    near = lambda q: 1 - step(q[:, 0], 0.35, 0.75)
    flag["share"] = {"flag_1": near, "flag_2": lambda q: 1 - near(q)}
    out.append(finer(flag, 1.2)[0])
    out.append(on("flag_1", lathe([(0.02, 1.73), (0.034, 1.73), (0.034, 1.968), (0.02, 1.968)], lambda s: canvas(ORANGE * 0.9, 55, dirt=0)(s), 8, "y", bevel=0, at=(px, 0, pz)))[0])

    # lamp on a hook of the right tube
    hx = lamp_at[0]
    out += put(lathe([(R, -0.04), (R + 0.025, -0.035), (R + 0.025, 0.035), (R, 0.04)], dark, 8, "y", bevel=0), (X, 0.86, 0.09))
    out.append(pipe(smooth([(X, 0.86, 0.12), (X + 0.05, 0.90, 0.26), (hx - 0.01, 0.93, 0.34), (hx, 0.90, 0.38), (hx, 0.865, 0.375), (hx, 0.855, 0.345)], 2), 0.02, dark, 5))
    lamp = [lathe([(0, 0.18), (0.035, 0.18), (0.045, 0.155), (0.088, 0.13), (0.094, 0.10), (0.094, 0.065), (0.07, 0.06), (0, 0.06)], dark, 12, "y", bevel=0)]
    lamp.append(lathe([(0, -0.13), (0.085, -0.13), (0.094, -0.12), (0.094, -0.09), (0.068, -0.075), (0, -0.075)], dark, 12, "y", bevel=0))
    lamp.append(lathe([(0.0945, 0.08), (0.099, 0.08), (0.099, 0.1), (0.0945, 0.1)], orange, 12, "y", bevel=0))
    for g in (45, 135, 225, 315):
        x, z = math.cos(math.radians(g)) * 0.082, math.sin(math.radians(g)) * 0.082
        lamp.append(pipe([(x, -0.1, z), (x, 0.08, z)], 0.009, dark, 4, (False, False)))
    lamp.append(pipe([(math.cos(t) * 0.05, 0.175 + math.sin(t) * 0.085, 0) for t in np.linspace(0, math.pi, 8)], 0.011, dark, 5, (False, False)))
    out += on("lamp", put(lamp, tuple(lamp_at)))
    glass = lathe([(0.03, -0.085), (0.058, -0.075), (0.068, -0.045), (0.068, 0.03), (0.058, 0.065), (0.03, 0.07)], None, 14, "y", bevel=0, angle=180)
    glass["c"] = lay(np.broadcast_to(A((1.0, 0.72, 0.34)), glass["v"].shape), (1.0, 0.96, 0.80), 1 - step(np.abs(glass["v"][:, 1] + 0.01), 0.01, 0.075))
    glow = on("lamp", put(glass, tuple(lamp_at)))

    out += shoulder_straps(0.27, 0.085, 0, 61, 0.85, under=(-0.3, 0.5))
    # chest strap
    row = [(x, 0.5, -1.3) for x in np.linspace(-0.68, 0.68, 7)]
    pts, ns = body_path(row, 0.01, 1)
    out.append(ribbon(pts, ns, 0.1, 0.024, webbing(71)))
    out += fit(buckle(0.22, 0.17, 73), (0, 0.5, -1.01), (0, 0, -1))
    bones = [("root", None, ORIGIN, "frame, bags, mat, straps"), ("flag_1", "root", (px, 1.83, pz), "pennant, turns round the pole (ry)"), ("flag_2", "flag_1", (px + long * 0.55, 1.83, pz), "outer half of the pennant (ry)"),
             ("lamp", "root", (hx, 0.855, 0.36), "small lamp, swings from its hook (rx, rz)")]
    return out, glow, bones


# Build ------------------------------------------------------------------------------------------------------------------------


def place(q):
    return AXES @ (A(q, float) - ORIGIN)


def seat(parts, rig):
    done = []
    for p in put(put(parts, at=-A(ORIGIN)), matrix=AXES):
        w = np.zeros((len(p["v"]), len(rig.names)))
        if "share" in p:
            for bone, cover in p["share"].items():
                w[:, rig.names.index(bone)] = cover(p["a"])
        else:
            w[:, rig.names.index(p["bone"])] = 1

        def tex(q, n, a, p=p):
            s = p["spot"]((q - p["at"]) @ p["turn"] / p["size"], n @ p["turn"], a)
            s.p, s.n, s.size = q, n, p["size"]
            s.edge, s.nook = s.edge * p["size"], s.nook * p["size"]
            return p["paint"](s)

        done.append({**p, "w": w, "tex": tex})
    return done


def measure(parts):
    """Gaps to the body, in studs. Straps are the parts that reach in front of the back plane."""
    bag = np.concatenate([p["v"] for p in flat(parts) if p["v"][:, 2].min() > -0.02])
    strap = np.concatenate([p["v"] for p in flat(parts) if p["v"][:, 2].min() <= -0.02])
    out = {"bag_x": [float(bag[:, 0].min()), float(bag[:, 0].max())], "bag_y": [float(bag[:, 1].min()), float(bag[:, 1].max())], "bag_z": [float(bag[:, 2].min()), float(bag[:, 2].max())]}
    box = lambda q, lo, hi: np.linalg.norm(q - np.clip(q, lo, hi), axis=1)
    out["below_head_top_2.0"] = 2.0 - out["bag_y"][1]
    out["above_hips_-1.0"] = out["bag_y"][0] + 1.0
    out["head"] = float(box(bag, (-0.6, 1.0, -1.1), (0.6, 2.2, 0.1)).min())
    for name, pivot in (("arm_r15", 0.75), ("arm_r6", 0.5)):
        best = (9.0, 0)
        for t in range(-90, 91, 5):  # the arm swings about x, pivot in the shoulder
            c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            y, z = bag[:, 1] - pivot, bag[:, 2] + 0.5
            q = np.column_stack([np.abs(bag[:, 0]), y * c + z * s + pivot, -y * s + z * c - 0.5])
            best = min(best, (float(box(q, (1, -1, -1), (2, 1, 0)).min()), t))
        out[name] = list(best)
    for t in range(0, 91, 5):  # how far a leg can swing back before it meets the bag
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        y, z = bag[:, 1] + 1, bag[:, 2] + 0.5
        q = np.column_stack([bag[:, 0], y * c - z * s - 1, y * s + z * c - 0.5])
        q = q[np.abs(bag[:, 0]) < 1]
        if np.any(np.all((q > (-1, -3, -1)) & (q < (1, -1, 0)), axis=1)):
            break
        out["leg_free_to"] = t
    inside = strap[np.all((strap > (-1, -1, -1)) & (strap < (1, 1, 0)), axis=1)]
    out["strap_points_in_torso"] = len(inside)
    flank = strap[(strap[:, 2] > -1) & (strap[:, 2] < 0) & (strap[:, 1] < 0.9)]
    out["strap_beside_torso"] = float(np.abs(flank[:, 0]).max() - 1) if len(flank) else 0.0
    shoulder = strap[strap[:, 1] > 1.0]
    out["strap_to_head"] = float(box(shoulder, (-0.6, 1.0, -1.1), (0.6, 2.2, 0.1)).min())
    return {k: [round(x, 3) for x in q] if isinstance(q, list) else round(q, 3) for k, q in out.items()}


def build(tier, folder, size=1024, form=False):
    import kit as k

    k.reset()
    name = f"pack_{tier}"
    parts, glow, bones = {0: patched_sack, 1: day_pack, 2: frame_pack}[tier]()
    parts = [p for p in flat(parts)]
    room = measure([*parts, *glow])
    rig = m.Rig([(n, up, tuple(place(q)), why) for n, up, q, why in bones])
    all_ = h.whole(seat(parts, rig))
    for i, p in enumerate(all_["parts"]):
        if not np.isfinite(p["n"]).all() or not np.isfinite(p["v"]).all():
            raise RuntimeError(f"broken part {i}")
    low, high = all_["v"].min(axis=0), all_["v"].max(axis=0)
    if "--count" in ARGS:
        print(" ".join(f"{i}:{len(p['f'])}" for i, p in sorted(enumerate(all_["parts"]), key=lambda q: -len(q[1]["f"]))))
    show = lambda q: [round(float(x), 3) + 0.0 for x in q]
    info = {"name": NAMES[tier], "tier": tier, "triangles": len(all_["f"]), "size": show((high - low)[[0, 2, 1]]), "axes": "Roblox: up +Y, front -Z (to the wearer), origin = middle of the back plane of an R15 UpperTorso"}
    print("PARTS", len(parts), "TRIANGLES", len(all_["f"]), "SIZE", info["size"])
    print("ROOM", json.dumps(room))
    if form:
        uv, colors = np.zeros((len(all_["f"]), 3, 2)), np.full((len(all_["v"]), 3), 0.5)
    else:
        h.unwrap = b.unwrap
        uv, colors = h.bake(all_, size * 2, folder / f"{name}.png", reach=0.3, strength=0.85, margin=4.0)
        b.halve(folder / f"{name}.png", size)
    h.export(folder, name, all_, uv, colors, rig, info)
    extra = 0
    if glow:
        g = h.whole(seat([{**p, "paint": None} for p in glow], rig))
        for p in g["parts"]:
            p.pop("tex", None)
        extra = len(g["f"])
        (folder / f"{name}_glow.json").write_text(json.dumps(m.to_json(f"{name}_glow", g, rig, {**info, "triangles": extra, "material": "Neon"}), separators=(",", ":")))
    row = {"name": name, "title": NAMES[tier], **{k_: q for k_, q in info.items() if k_ != "name"}, "glow_triangles": extra,
           "seat": {"part": "UpperTorso", "offset": [0, 0, 0.5], "note": "pack CFrame = UpperTorso.CFrame * CFrame.new(0, 0, UpperTorso.Size.Z / 2); made for an UpperTorso of 2 x 1.6 x 1. R6: Torso.CFrame * CFrame.new(0, 0.2, 0.5)"},
           "angles": "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); all zero = as modelled", "bones": [{"name": n, "parent": u, "joint": show(A(q) - ORIGIN), "purpose": why} for n, u, q, why in bones], "room": room}
    (folder / f"{name}_rig.json").write_text(json.dumps(row, indent=1))
    print("BUILT", name)


SWING = {  # largest turns in the game, degrees about x, y, z
    0: {"cup": (4, 0, 16), "rope_end_1": (14, 0, 11), "rope_end_2": (14, 0, 11)},
    1: {"lid": (0, 0, 0)},
    2: {"flag_1": (0, 26, 0), "flag_2": (0, 30, 0), "lamp": (13, 0, 15)},
}


def swing_check(folder, tier):
    """How deep the points of the moving parts get into the rest of the pack (studs), at rest and in the corners of their swing."""
    import itertools

    data = json.loads((folder / f"pack_{tier}.json").read_text())
    names = [q["name"] for q in data["bones"]]
    owner = A([max(w, key=lambda q: q[1])[0] - 1 for w in data["w"]])
    f = A(data["f"])[:, :3]
    v0 = A(data["v"], float)
    still = f[np.all(owner[f] == 0, axis=1)]
    tree = BVHTree.FromPolygons([tuple(q) for q in v0], [tuple(int(i) for i in q) for q in still])
    groups = [("flag_1", "flag_2")] if tier == 2 else []
    groups += [(n,) for n in SWING[tier] if not n.startswith("flag")]
    for group in groups:
        mine = np.isin(owner, [names.index(n) for n in group])
        joint = A(data["bones"][names.index(group[0])]["joint"], float)
        line_ = []
        for signs in [(0,) * 3 * len(group), *itertools.product((-1, 0, 1), repeat=3 * len(group))]:
            turns = {n: [a * s_ for a, s_ in zip(SWING[tier][n], signs[3 * k_ : 3 * k_ + 3])] for k_, n in enumerate(group)}
            if line_ and any(s_ and not a for n, k_ in zip(group, range(9)) for a, s_ in zip(SWING[tier][n], signs[3 * k_ : 3 * k_ + 3])):
                continue
            at = m.posed(data, turns)[0][mine]
            deep, where = 0.0, None
            for q, q0 in zip(at, v0[mine]):
                if np.linalg.norm(q0 - joint) < 0.13:  # the knot, the hook, the pole itself
                    continue
                co, n, _, _ = tree.find_nearest(tuple(q))
                d = (q - A(co)) @ A(n)
                if d < -1e-4 and np.linalg.norm(q - A(co)) < 0.25 and -d > deep:
                    deep, where = -d, q.round(2).tolist()
            line_.append((round(float(deep), 3), {n: t for n, t in turns.items()}, where))
        worst = max(line_[1:], key=lambda q: q[0])
        print("SWING", tier, "+".join(group), "one axis", [(q[0], *q[1].values()) for q in line_[1:] if sum(a != 0 for t in q[1].values() for a in t) == 1])
        print("SWING", tier, "+".join(group), "rest", line_[0][0], line_[0][2], "worst", worst)


# Pictures ---------------------------------------------------------------------------------------------------------------------

TURNS = {"back": (180, 6), "slant": (212, 14), "left": (148, 14), "side": (90, 6), "other": (270, 6), "front": (0, 6), "front_slant": (-32, 12), "top": (180, 60), "below": (200, -40)}
CLOSE = {
    0: [("close_neck", (0.0, 0.8, 0.5), 0.62, 200, 22), ("close_patch", (-0.05, -0.42, 0.95), 0.62, 176, 4), ("close_cup", (0.62, 0.02, 0.9), 0.62, 200, 8), ("close_corner", (0.72, -0.75, 0.25), 0.45, 235, 2)],
    1: [("close_lid", (0.1, 0.75, 0.7), 0.72, 205, 22), ("close_pocket", (0.0, -0.2, 1.0), 0.62, 195, 10), ("close_bottle", (0.8, -0.1, 0.45), 0.6, 238, 10), ("close_mat", (0.45, -0.7, 0.5), 0.6, 225, -4)],
    2: [("close_top", (-0.1, 1.45, 0.3), 0.85, 196, 10), ("close_lamp", (0.72, 0.5, 0.45), 0.55, 212, 8), ("close_bag", (0.0, 0.35, 0.9), 0.75, 200, 10), ("close_mat", (0.5, -0.65, 0.5), 0.62, 228, 0)],
}


def figure(arms=0.0):
    """Blocky figure, 5 studs: torso, arms, legs, head."""
    grey = None
    parts = [block((2, 2, 1), grey, 0.05, (0, 0, -0.5)), lathe([(0, 1.0), (0.5, 1.0), (0.6, 1.12), (0.6, 1.9), (0.5, 2.05), (0, 2.05)], grey, 24, "y", bevel=0.05, at=(0, 0, -0.5))]
    for s in (-1, 1):
        t = math.radians(arms * s)
        arm = put(block((0.98, 2, 1), grey, 0.05, (0, -0.75, 0)), (1.5 * s, 0.75, -0.5), (math.degrees(t), 0, 0))
        parts += arm + put(block((0.98, 2, 1), grey, 0.05, (0, -1, 0)), (0.5 * s, -1, -0.5), (math.degrees(-t) * 0.6, 0, 0))
    return parts


def set_stage(night, floor_on):
    import bpy

    scene, camera = h.stage(night)
    for o, yaw in (("Sun", 0.55), ("Rim", -0.6)):
        q = bpy.data.objects[o]
        q.rotation_euler = (q.rotation_euler[0], q.rotation_euler[1], yaw + math.pi)
    floor = next(o for o in bpy.data.objects if o.type == "MESH")
    floor.location.z = -3.2
    floor.hide_render = not floor_on
    return scene, camera


def body_object(arms, at=0.0, color=(0.33, 0.38, 0.46)):
    import bpy

    mat = h.stuff("Figure", color)
    for i, p in enumerate(put(put(figure(arms), (at, -0.2, 0)), matrix=AXES)):
        ob = h.s.mesh_object(f"Body{i}", p["v"], [tuple(int(j) for j in q) for q in p["f"]])
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        ob.data.normals_split_custom_set_from_vertices(p["n"])


def pack_object(folder, tier, kind, turns=None, at=0.0):
    data = json.loads((folder / f"pack_{tier}.json").read_text())
    ob = h.stand(data, turns)
    ob.location.x = -at
    ob.data.materials.clear()
    picture = folder / f"pack_{tier}.png"
    ob.data.materials.append(h.flat_stuff((0, 0, 0)) if kind == "black" else h.stuff("Clay", (0.42, 0.41, 0.39)) if kind == "form" else h.stuff("Paint", picture=picture))
    glow = folder / f"pack_{tier}_glow.json"
    if glow.exists() and tier == 2:
        g = h.stand(json.loads(glow.read_text()), turns)
        g.location.x = -at
        g.data.materials.clear()
        g.data.materials.append(h.flat_stuff((0, 0, 0)) if kind == "black" else h.stuff("Glow", vertex=True, shine=3.0 if kind == "night" else 1.3))


def lit_lamp(at=0.0):
    import bpy

    light = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
    light.data.energy, light.data.color, light.data.shadow_soft_size = 9, (1, 0.7, 0.35), 0.1
    light.location = tuple(place((0.95 + at, 0.58, 0.62)))
    bpy.context.collection.objects.link(light)


def shots(folder, tier, views, kind="done", size=620, reach=1.32, middle=(0, 0.05, 0.4), worn=None, turns=None, tag=""):
    import kit as k

    k.reset()
    scene, camera = set_stage(kind == "night", worn is not None)
    if kind == "black":
        world = scene.world.node_tree.nodes["Background"]
        world.inputs[0].default_value, world.inputs[1].default_value = (0.9, 0.9, 0.88, 1), 1
    pack_object(folder, tier, kind, turns)
    if worn is not None:
        body_object(worn)
    if kind == "night" and tier == 2:
        lit_lamp()
    for view in views:
        name, at, r, yaw, pitch = view if isinstance(view, tuple) else (view, middle, reach, *TURNS[view])
        h.around(scene, camera, tuple(place(at)), r, [(name, yaw, pitch)], size, lambda n: folder / "shots" / f"pack_{tier}_{kind}{tag}_{n}.png")


def pictures(folder, tier, form):
    (folder / "shots").mkdir(exist_ok=True)
    mid = (0, 0.5, 0.1) if tier == 2 else (0, 0.08, 0.1)
    reach = 2.25 if tier == 2 else 1.85
    o = {"middle": mid, "reach": reach}
    kind = "form" if form else "done"
    shots(folder, tier, ["back", "slant", "side"], "black", 420, **o)
    shots(folder, tier, ["back", "slant", "left", "side", "other", "front", "top", "below"] + CLOSE[tier], kind, **o)
    body = {"middle": (0, -0.3, -0.1), "reach": 3.6}
    near = {"middle": (0, 0.45, -0.1), "reach": 2.3}
    shots(folder, tier, ["back", "slant", "side", "front"], kind, tag="_worn", worn=0.0, **body)
    shots(folder, tier, ["front_slant", "back"], kind, tag="_near", worn=0.0, **near)
    shots(folder, tier, ["slant", "side"], kind, tag="_run", worn=50.0, **body)
    shots(folder, tier, ["slant"], kind, tag="_pose", worn=0.0, turns={0: {"cup": [0, 0, 16], "rope_end_1": [-14, 0, 11], "rope_end_2": [-14, 0, -11]}, 1: {"lid": [-25, 0, 0]}, 2: {"flag_1": [0, 26, 0], "flag_2": [0, 30, 0], "lamp": [13, 0, 15]}}[tier], **near)
    if not form:
        shots(folder, tier, ["slant", "back"], "night", tag="", **o)
        shots(folder, tier, ["slant"], "night", tag="_worn", worn=0.0, **body)


def row(folder):
    import bpy
    import kit as k

    (folder / "shots").mkdir(exist_ok=True)
    k.reset()
    scene, camera = set_stage(False, True)
    for i in range(3):
        pack_object(folder, i, "done", at=(i - 1) * 4.6)
        body_object(0.0, (i - 1) * 4.6)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 13.8
    scene.render.resolution_x, scene.render.resolution_y = 1800, 760
    for name, yaw, pitch in (("row_back", 180, 7),):
        camera.location = (0, 30, 2.7)
        camera.rotation_euler = (math.radians(85), 0, math.pi)
        scene.render.filepath = str(folder / "shots" / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    k.reset()
    scene, camera = set_stage(False, True)
    for i in range(3):
        pack_object(folder, i, "done")
        body_object(0.0)
        h.around(scene, camera, tuple(place((0, -0.05, 0.1))), 3.0, [("s", 90, 5)], 620, lambda n: folder / "shots" / f"row_side_{i}.png")
        for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Plane"]:
            bpy.data.objects.remove(ob)


# Sheet ------------------------------------------------------------------------------------------------------------------------

BOXES = {"vorn": (1330, 240, 1800, 750), "seite": (1862, 240, 2334, 750), "schräg": (270, 360, 1080, 1290), "black": (1312, 832, 2352, 1132)}
NOTE = {
    0: "Bewusst anders als die Zeichnung: kleiner als der Day Pack, Seil liegt am Körper und endet an zwei abgebundenen Sackzipfeln, echte Knoten, Mund in Falten gerafft, Tasse hängt am Henkel.",
    1: "Bewusst anders als die Zeichnung: Matte endet an der Hüfte, Flasche steckt in einer Hülle, Lederboden, echte Trageschlaufe, Gurte liegen an Schulter, Brust und Flanke.",
    2: "Bewusst anders als die Zeichnung: Bügel neigt sich vom Kopf weg, Eckbleche statt Schrägstreben, Reißverschluss, Lederboden, Brustgurt, Mast an zwei Schellen, Lampe am Haken.",
}


def sheet(folder, tier):
    from PIL import Image, ImageDraw, ImageFont

    font = lambda size, bold=False: ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf" % ("b" if bold else ""), size)
    rig = json.loads((folder / f"pack_{tier}_rig.json").read_text())
    art = Image.open(Path(__file__).parents[2] / f"docs/konzept-art/pack_{tier}.png").convert("RGB")
    shot = lambda n: Image.open(folder / "shots" / f"pack_{tier}_{n}.png").convert("RGB")
    wide, gap = 2000, 12
    rows = [
        (470, [(art.crop(BOXES["vorn"]), "Vorlage"), (shot("done_back"), "von hinten"), (art.crop(BOXES["seite"]), "Vorlage, Seite"), (shot("done_side"), "Seite")]),
        (470, [(art.crop(BOXES["schräg"]), "Vorlage, schräg"), (shot("done_slant"), "schräg"), (shot("done_left"), "schräg links"), (shot("done_other"), "andere Seite")]),
        (300, [(art.crop(BOXES["black"]), "Umriss der Vorlage"), (shot("black_back"), "Umriss"), (shot("black_side"), "Seite"), (shot("black_slant"), "schräg")]),
        (480, [(shot("done_" + c[0]), {"close_neck": "Verschluss", "close_patch": "Flicken", "close_cup": "Tasse", "close_corner": "Zipfel", "close_lid": "Deckel", "close_pocket": "Vortasche", "close_bottle": "Flasche", "close_mat": "Matte", "close_top": "Bügel und Wimpel", "close_lamp": "Lampe", "close_bag": "Taschen"}[c[0]]) for c in CLOSE[tier]]),
        (480, [(shot("done_worn_back"), "getragen, von hinten"), (shot("done_worn_slant"), "getragen, schräg"), (shot("done_worn_side"), "getragen, Seite"), (shot("done_worn_front"), "getragen, von vorn")]),
        (480, [(shot("done_near_front_slant"), "Gurte"), (shot("done_near_back"), "nah von hinten"), (shot("done_run_slant"), "Arme 50° geschwungen"), (shot("done_run_side"), "Arme 50°, Seite")]),
        (480, [(shot("done_top"), "von oben"), (shot("done_below"), "von unten"), (shot("done_front"), "Seite zum Träger"), (shot("night_slant"), "Nacht")]),
        (480, [(shot("night_back"), "Nacht, von hinten"), (shot("night_worn_slant"), "Nacht, getragen"), (Image.open(folder / f"pack_{tier}.png").convert("RGB"), "Textur 1024"), (shot("done_pose_slant"), {0: "Tasse und Seilenden schwingen", 1: "Deckel 25° offen", 2: "Wimpel und Lampe bewegt"}[tier])]),
    ]
    out = []
    for tall, cells in rows:
        tall = min(tall, int((wide - gap * (len(cells) + 1)) / sum(i.width / i.height for i, _ in cells)))
        out.append((tall, cells))
    page = Image.new("RGB", (wide, 90 + sum(t + gap for t, _ in out) + 60), (24, 27, 33))
    pen = ImageDraw.Draw(page)
    pen.text((gap * 2, 16), f"{NAMES[tier]}  ·  Rucksack, Stufe {tier}", (255, 214, 120), font(40, True))
    r = rig["room"]
    pen.text((820, 30), f"{rig['triangles']} + {rig['glow_triangles']} Dreiecke   {rig['size']} Studs mit Gurten   Abstand Arm R15 {r['arm_r15'][0]}, R6 {r['arm_r6'][0]}, Kopf {r['head']}", (200, 204, 210), font(22))
    y = 90
    for tall, cells in out:
        x = (wide - sum(int(tall * i.width / i.height) + gap for i, _ in cells) + gap) // 2
        for image, caption in cells:
            image = image.resize((int(tall * image.width / image.height), tall), Image.LANCZOS)
            page.paste(image, (x, y))
            pen.rectangle((x, y, x + pen.textlength(caption, font(19)) + 14, y + 28), fill=(24, 27, 33))
            pen.text((x + 7, y + 1), caption, (236, 236, 230), font(19))
            x += image.width + gap
        y += tall + gap
    pen.text((gap * 2, y + 8), NOTE[tier], (255, 214, 120), font(20))
    page.save(folder / f"pack_{tier}_sheet.jpg", quality=90)


def row_sheet(folder):
    from PIL import Image

    top = Image.open(folder / "shots/row_back.png").convert("RGB")
    low = [Image.open(folder / f"shots/row_side_{i}.png").convert("RGB") for i in range(3)]
    page = Image.new("RGB", (top.width, top.height + 606), (24, 27, 33))
    page.paste(top, (0, 0))
    for i, q in enumerate(low):
        page.paste(q.resize((594, 594), Image.LANCZOS), (3 + i * 600, top.height + 6))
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
        for t in tiers:
            if "--only-pictures" not in ARGS:
                build(t, folder, 512 if "--draft" in ARGS else 1024, "--form" in ARGS)
            if "--check" in ARGS:
                swing_check(folder, t)
            if "--pictures" in ARGS or "--only-pictures" in ARGS:
                pictures(folder, t, "--form" in ARGS)
        if "--row" in ARGS:
            row(folder)
