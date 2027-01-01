"""Pompom seen from space: a smooth ball with painted pictures instead of vertex colours. Touches neither Studio nor the net.

  python tools/model/planet_paint.py mesh OUT_DIR                  the meshes as JSON
  python tools/model/planet_paint.py paint OUT_DIR [what ...]      land, clouds, ring, halo (all without a name), land_small
  blender -b --factory-startup --python tools/model/planet_paint.py -- render OUT_DIR PICTURE_DIR [shot ...] [bare] [small]
      shots: see SHOTS; bare: no clouds and halo, small: the ground in two pictures

Needs numpy and PIL (paint), numpy only (mesh, render). The slow part (erosion) is kept in OUT_DIR/land_*.npy: delete it to redo it.

space_planet_eighth  an eighth of a ball, radius 420, for the ground: longitudes FIRST..FIRST + 90, equator to north pole.
                   Eight of them (places: `eighths`), each with its own picture, so the ball gets 4096 x 2048.
space_planet_half  half a ball for the clouds (scaled up): longitudes FIRST..FIRST + 180, pole to pole. The other half is the
                   same mesh turned by 180 degrees around Y. Also fits `paint land_small`: the ground in only two pictures.
space_planet_arc   a quarter of the ring, turned around the ring's own axis by 0, 90, 180, 270 degrees.

JSON as written by space_bodies.write, and two more keys: "uv" = list of [u, v], "t" = three indices into it per face, as "f".
u runs to the right and v DOWN in the picture, (0, 0) is its upper left corner.
Axes as in Roblox, longitudes as in space_bodies.direction. The pictures are painted for the turn in world/starsea.luau (TURN).
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
from space_bodies import AXIS, GLOBE, blend, direction, fbm, frame, hue, noise, ridges, smooth, unit, warped

A = lambda *v: np.array(v, float)
SIZE = 1024  # of every picture
FIRST = 70  # longitude where the pictures begin: no edge near a landing site
COLUMNS, ROWS = 40, 32  # of half a ball; an eighth has half of each
GUTTER = 10 / 1024  # the picture goes on behind the edge of the mesh: small mip levels must not show a seam
INNER, OUTER = 517, 700
WIDE, HIGH = 4096, 2048  # grid of the whole ball for the erosion


def euler(x, y, z):  # CFrame.fromEulerAnglesYXZ
    x, y, z = (math.radians(k) for k in (x, y, z))
    rx = A([1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)])
    ry = A([math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)])
    rz = A([math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1])
    return ry @ rx @ rz


TURN = euler(0, 30, 14)  # world/starsea.luau
SUN_WORLD = (lambda h, t: A(math.sin(h) * math.cos(t), -math.cos(h) * math.cos(t), -math.sin(t)))(math.radians(15 * 15), math.radians(23.5 - 40))  # as sky_space.py
SUN = TURN.T @ SUN_WORLD  # seen from the unturned ball
RING_FIRST = (lambda s: math.degrees(math.atan2(-s[2], -s[0])) - 45)(frame(AXIS).T @ SUN)  # the shadow of the ball lies in the middle of ring quarter 0
# Green country and desert under the sites of the model AND under the landing gates of SpaceZones.luau, which the turn moves apart.
GREEN = [direction(8, 115), TURN.T @ unit(A(520, 80, 245))]
DRY = [direction(8, 174), TURN.T @ unit(A(60, 80, 571))]


def spread(work, *arrays):
    """Runs `work` on slices in parallel."""
    parts = np.array_split(np.arange(len(arrays[0])), 64)
    with ThreadPoolExecutor(12) as pool:
        done = list(pool.map(lambda k: work(*(a[k[0] : k[-1] + 1] for a in arrays)), [k for k in parts if len(k)]))
    return tuple(np.concatenate(x) for x in zip(*done)) if isinstance(done[0], tuple) else np.concatenate(done)


# Meshes --------------------------------------------------------------------------------------------------------------

def dump(folder, name, v, n, f, uv, t, **info):
    data = {"name": name, "v": v.round(3).tolist(), "c": [[255, 255, 255]] * len(v), "n": n.round(4).tolist(), "f": np.concatenate([f, f], 1).tolist(), "uv": uv.round(5).tolist(), "t": t.tolist(), "info": {"material": "SmoothPlastic", **info}}
    (folder / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    print("MADE", name, len(f), "triangles,", len(v), "points, low", v.min(0).round(1).tolist(), "high", v.max(0).round(1).tolist())


def inset(k):
    return GUTTER + np.asarray(k) * (1 - 2 * GUTTER)


def corner(i, j, span):
    """Direction of a mesh point: row i from the north pole, column j from the left edge of a picture that is `span` degrees wide."""
    lat = np.radians(90 - 180 * np.asarray(i) / ROWS)
    lon = np.radians(FIRST + span - 180 * np.asarray(j) / COLUMNS)  # seen from outside, longitudes grow to the left
    return np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), -np.cos(lat) * np.cos(lon)], -1)


def piece(span):
    """Mesh of a half (180) or an eighth (90)."""
    columns, rows = COLUMNS * span // 180, ROWS if span == 180 else ROWS // 2
    points, uv, faces = [], [], []
    last = rows if span == 180 else rows + 1  # the eighth ends at the equator, not in a pole
    for i in range(1, last):
        for j in range(columns + 1):
            points.append(corner(i, j, span)), uv.append((j / columns, i / rows))
    at = lambda i, j: (i - 1) * (columns + 1) + j
    for i in range(1, last - 1):
        for j in range(columns):
            faces += [(at(i, j), at(i + 1, j), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i, j + 1))]
    for i, pole in ((1, 0), (ROWS - 1, ROWS))[: 2 if span == 180 else 1]:  # one pole point for every column
        for j in range(columns):
            points.append(corner(pole, j, span)), uv.append(((j + 0.5) / columns, pole / rows))
            faces.append((len(points) - 1, at(i, j), at(i, j + 1)) if pole == 0 else (len(points) - 1, at(i, j + 1), at(i, j)))
    return np.array(points), np.array(faces), inset(np.array(uv))


def eighths():
    """Turn of every eighth against the ball: 0..3 north (each 90 degrees further west), 4..7 south (tipped over its own middle first)."""
    m = direction(0, FIRST + 45)
    over = 2 * np.outer(m, m) - np.eye(3)  # CFrame.fromAxisAngle(m, pi)
    return [euler(0, 90 * k, 0) @ (over if south else np.eye(3)) for south in (0, 1) for k in range(4)]


def outwards(v, f, sign=1):
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    wrong = (c * v[f].mean(1)).sum(1) * sign < 0
    f = f.copy()
    f[wrong] = f[wrong][:, ::-1]
    return f


def meshes(folder):
    for name, span in (("space_planet_eighth", 90), ("space_planet_half", 180)):
        p, f, uv = piece(span)
        f = outwards(p, f)
        dump(folder, name, p * GLOBE, p, f, uv, f)
    steps, rings = 32, 2
    a = np.radians(RING_FIRST + np.arange(steps + 1) / steps * 90)
    turn = frame(AXIS)
    v, uv, f = [], [], []
    for k in range(rings + 1):
        for s in range(steps + 1):
            r = INNER + (OUTER - INNER) * k / rings
            v.append((math.cos(a[s]) * r, 0, math.sin(a[s]) * r)), uv.append((k / rings, s / steps))
    for k in range(rings):
        for s in range(steps):
            x, y = k * (steps + 1) + s, (k + 1) * (steps + 1) + s
            f += [(x, x + 1, y + 1), (x, y + 1, y)]
    v, f = np.array(v) @ turn.T, np.array(f)
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ AXIS < 0:
        f = f[:, ::-1]
    dump(folder, "space_planet_arc", v, np.repeat(AXIS[None], len(v), 0), f, np.array(uv), f, double=True)


# Helpers on the grid of the whole ball: row 0 north, column 0 longitude 0 ---------------------------------------------

def grid(wide, high):
    lat = np.radians(90 - (np.arange(high) + 0.5) / high * 180)[:, None]
    lon = np.radians((np.arange(wide) + 0.5) / wide * 360)[None]
    return np.stack([np.cos(lat) * np.sin(lon), np.broadcast_to(np.sin(lat), (high, wide)), -np.cos(lat) * np.cos(lon)], -1)


def blur(a, r):
    """Soft blur, goes on around the ball."""
    r = max(1, int(round(r)))
    for _ in range(3):
        for axis, mode in ((1, "wrap"), (0, "edge")):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r + 1, r)
            s = np.cumsum(np.pad(a, pad, mode=mode), axis, dtype=float)
            a = (s[:, 2 * r + 1 :] - s[:, : -2 * r - 1] if axis else s[2 * r + 1 :] - s[: -2 * r - 1]) / (2 * r + 1)
    return a


def look(a, p):
    """Value of a grid picture in the directions p, cubic (rows x columns, more channels allowed)."""
    high, wide = a.shape[:2]
    y = (0.5 - np.arcsin(np.clip(p[..., 1], -1, 1)) / math.pi) * high - 0.5
    x = np.arctan2(p[..., 0], -p[..., 2]) / math.tau * wide - 0.5
    i, j = np.floor(y).astype(int), np.floor(x).astype(int)
    weights = lambda t: (((-0.5 * t + 1) * t - 0.5) * t, (1.5 * t - 2.5) * t * t + 1, ((-1.5 * t + 2) * t + 0.5) * t, (0.5 * t - 0.5) * t * t)
    wy, wx, total = weights(y - i), weights(x - j), 0
    for k in range(4):
        row = np.clip(i + k - 1, 0, high - 1)
        for m in range(4):
            w = wy[k] * wx[m]
            total = total + a[row, (j + m - 1) % wide] * (w[..., None] if a.ndim == 3 else w)
    return total


def slopes(h, scale):
    """Change to the east and to the north per cell."""
    high, wide = h.shape
    lean = np.maximum(np.cos(np.radians(90 - (np.arange(high) + 0.5) / high * 180)), 0.08)[:, None]
    up = np.pad(h, ((1, 1), (0, 0)), mode="edge")
    return (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / lean * scale, (up[:-2] - up[2:]) / 2 * scale


# Land: continents, then rivers that really cut their valleys ----------------------------------------------------------

def continents(p):
    """The same continents as the first model (space_bodies.globe_pompom), with real coasts."""
    q = warped(p, 2.0, 0.2, 4.0)
    q = warped(q, 7.0, 0.035, 14.0)
    belt = unit(A(0.5, 0.85, -0.15))
    dry = 0.2 - np.abs(p @ belt + 0.02 + 0.13 * noise(p[..., 0] * 2.3, p[..., 1] * 2.3, p[..., 2] * 2.3 + 2)) + 0.07 * fbm(p, 6, 3, 2.0)
    land = fbm(q, 1.35, 8, 11.0, 0.52)
    for at, wide, high in [(a, 0.36, 0.42) for a in GREEN] + [(a, 0.3, 0.66) for a in DRY]:
        land = land + high * np.exp(-((p - at) ** 2).sum(-1) / wide ** 2)
    for at in DRY:
        dry = np.maximum(dry, 0.3 - 0.62 * np.linalg.norm(p - at, axis=-1) + 0.07 * fbm(p, 6, 3, 2.0))
    for at in GREEN:
        dry = dry - 0.34 * np.exp(-((p - at) ** 2).sum(-1) / 0.3 ** 2)
    chain = smooth(0.0, 0.42, noise(q[..., 0] * 1.7 + 5, q[..., 1] * 1.7, q[..., 2] * 1.7))
    crest = ridges(q, 2.6, 4, 3.0)
    soft = fbm(q, 9, 4, 33.0)
    return land, dry, chain, crest, soft


NEAR = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def rivers(h, sea):
    """Where the water of every cell runs: filled heights, the cell below, order from the sea upwards, collected area."""
    import heapq

    high, wide = h.shape
    flat, done = h.ravel().tolist(), sea.ravel().tolist()
    shore = sea & ~np.logical_and.reduce([np.roll(sea, (a, b), (0, 1)) for a, b in NEAR])
    heap = [(flat[k], k) for k in np.flatnonzero(shore).tolist()]
    heapq.heapify(heap)
    push, pop = heapq.heappush, heapq.heappop
    while heap:  # from the coast inwards, always the lowest first: hollows fill up until they run over
        level, k = pop(heap)
        y, x = divmod(k, wide)
        for a, b in NEAR:
            r = y + a
            if 0 <= r < high:
                m = r * wide + (x + b) % wide
                if not done[m]:
                    done[m] = True
                    if flat[m] <= level:
                        flat[m] = level + 1e-5
                    push(heap, (flat[m], m))
    full = np.array(flat).reshape(high, wide)
    lean = np.maximum(np.cos(np.radians(90 - (np.arange(high) + 0.5) / high * 180)), 0.08)[:, None]
    rows, columns = np.mgrid[0:high, 0:wide]
    best, below, far = np.full(h.shape, -1.0), np.arange(h.size).reshape(h.shape), np.ones(h.shape)
    wild = np.random.default_rng(3).uniform(0.8, 1.2, (8, high, wide))  # breaks the eight directions of the grid
    for n, (a, b) in enumerate(NEAR):
        r, c = np.clip(rows + a, 0, high - 1), (columns + b) % wide
        d = np.sqrt((b * lean) ** 2 + a * a)
        s = (full - full[r, c]) / d * wild[n]
        s[rows + a != r] = -1
        good = s > best
        best, below, far = np.where(good, s, best), np.where(good, r * wide + c, below), np.where(good, d, far)
    dry = np.flatnonzero(~sea.ravel())
    order = dry[np.argsort(full.ravel()[dry], kind="stable")]
    area = np.broadcast_to(lean, h.shape).ravel().tolist()
    down = below.ravel().tolist()
    for k in order[::-1].tolist():
        area[down[k]] += area[k]
    return full, below.ravel(), far.ravel(), order, np.array(area)


def erode(h, lift, sea, rounds, cut, creep, label):
    for turn in range(rounds):
        full, below, far, order, area = rivers(h, sea)
        speed = (cut * area ** 0.46 / far).tolist()
        new, down = (full + lift).ravel().tolist(), below.tolist()
        for k in order.tolist():
            f = speed[k]
            new[k] = (new[k] + f * new[down[k]]) / (1 + f)
        h = np.where(sea, h, np.array(new).reshape(h.shape))
        for _ in range(2):  # slopes creep
            h = np.where(sea, h, h + creep * (np.roll(h, 1, 1) + np.roll(h, -1, 1) + np.roll(h, 1, 0) + np.roll(h, -1, 0) - 4 * h))
        print(label, turn + 1, "of", rounds, "highest", round(float(h.max()), 1), flush=True)
    return h, area.reshape(h.shape)


def country(folder):
    file = folder / "land_fields.npy"
    if file.exists():
        return np.load(file)
    from PIL import Image

    larger = lambda a, wide, high: np.array(Image.fromarray(np.pad(a, 4, mode="wrap").astype("f4")).resize((wide + 16, high + 16), Image.BICUBIC))[8:-8, 8:-8]
    h = None
    for wide, high, rounds, cut in ((1024, 512, 22, 0.11), (2048, 1024, 8, 0.09), (WIDE, HIGH, 4, 0.05)):
        p = grid(wide, high)
        land, dry, chain, crest, soft = spread(continents, p)
        level = np.quantile(land, 0.545, method="nearest") if h is None else level
        land = land - level
        sea = land < 0
        sea[[0, 1, -2, -1]] = True
        lift = (0.08 + 0.35 * np.clip(land, 0, 0.5) + 0.25 * np.clip(soft, 0, 1) + chain * smooth(0.02, 0.16, land) * (0.25 + 1.9 * crest)) * (1 - 0.6 * smooth(0.0, 0.1, dry) * (1 - chain))
        step = 2048 / wide  # heights count in cells of a grid of 2048
        if h is None:
            h = np.where(sea, 0, 0.5 + lift * 6 + 1.5 * fbm(p, 20, 4, 5.0))
        else:
            h = np.where(sea, 0, np.maximum(larger(h, wide, high), 0.05) + 1.1 * step * fbm(p, 90 / step, 2, 5.0))
        h, area = erode(h, lift * step, sea, rounds, cut, 0.05, f"{wide} x {high}")
    fields = np.stack([land, dry, chain, soft, h, np.where(sea, 0, np.log1p(area))], -1).astype("f4")
    np.save(file, fields)
    print("land above the sea (must be > 0), desert > 0: green", *(look(fields, p[None])[0, :2].round(2) for p in GREEN), "dry", *(look(fields, p[None])[0, :2].round(2) for p in DRY), flush=True)
    return fields


def ramp(x, stops):
    """Colours along x: [(place, "#code"), ...]."""
    at, colors = [s[0] for s in stops], np.array([hue(s[1]) for s in stops])
    return np.stack([np.interp(x, at, colors[:, k]) for k in range(3)], -1)


def ring_shadow(p):
    """How much light the ring takes away from a place on the ball."""
    t = -(p @ AXIS) / (SUN @ AXIS)
    hit = p * GLOBE + t[..., None] * SUN * GLOBE
    r = np.linalg.norm(hit, axis=-1)
    k = (r - INNER) / (OUTER - INNER)
    strip = ring_density(1024)
    wide = np.convolve(np.pad(strip, 30), np.hanning(41) / np.hanning(41).sum(), "same")
    return np.where(t > 0, np.interp(k, (np.arange(len(wide)) - 29.5) / 1024, wide, 0, 0), 0)


def pixels(size, span):
    """Directions of every pixel, through the flat triangles of the mesh: nothing swims at the poles."""
    columns, rows = COLUMNS * span // 180, ROWS if span == 180 else ROWS // 2
    k = (np.arange(size) + 0.5) / size
    u, v = np.meshgrid((k - GUTTER) / (1 - 2 * GUTTER), (k - GUTTER) / (1 - 2 * GUTTER))
    x, y = u * columns, np.clip(v, 0, 1 if span == 180 else 2) * rows
    j, i = np.floor(x), np.clip(np.floor(y), 0, ROWS - 1)
    s, t = (x - j)[..., None], (y - i)[..., None]
    a, b, c, d = corner(i, j, span), corner(i, j + 1, span), corner(i + 1, j, span), corner(i + 1, j + 1, span)
    flat = np.where(s < t, a + t * (c - a) + s * (d - c), a + s * (b - a) + t * (d - b))
    north, south = a + t * (c - a) + (s - 0.5 * (1 - t)) * (d - c), c + (1 - t) * (a - c) + (s - 0.5 * t) * (b - a)
    return unit(np.where((i == 0)[..., None], north, np.where((i == ROWS - 1)[..., None], south, flat)))


def cloud_cover(folder):
    """Alpha of the finished clouds, looked up by direction."""
    from PIL import Image

    both = [np.array(Image.open(folder / f"planet_cloud_{k}.png"))[..., 3].astype("f4") / 255 for k in "ab"]
    edge = round(GUTTER * SIZE)
    whole = np.concatenate([a[edge:-edge, edge:-edge] for a in both[::-1]], 1)  # longitudes fall from FIRST + 360 to FIRST
    return np.roll(whole[:, ::-1], round(FIRST / 360 * whole.shape[1]), 1)


CLOUDS = 1.01  # radius of the cloud layer
SHADOW = 0.011  # how far its painted shadow lies beside it


def halves(size):
    p = pixels(size, 180)
    return [("a", p), ("b", p * A(-1, 1, -1))]


def crisp(a, much=0.5):
    """Brings back what the smaller picture lost."""
    pad = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    soft = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:] + 2 * a) / 6
    return a + (a - soft) * much


def paint_land(folder, small_set=False):
    from PIL import Image

    fields = country(folder)
    land, dry, chain, soft, h, area = (fields[..., k].astype(float) for k in range(6))
    sea = land < 0
    top = np.quantile(h[~sea], 0.995)
    h = np.clip(h / top, 0, 1.3)
    fine = WIDE // 2048
    east, north = slopes(h, 26 * fine)
    fade = smooth(0.995, 0.93, np.abs(grid(WIDE, HIGH)[..., 1])) * np.maximum(np.hypot(east, north), 1e-3) ** -0.42 * 0.62  # flat country shows its shapes, peaks do not burn out
    east, north = east * fade, north * fade
    valley, hollow = h - blur(h, 3 * fine), h - blur(h, 14 * fine)
    size = area - 2 * math.log(fine)
    water = blur(np.clip((size - 5.4) / 3.0, 0, 1) * ~sea, 1)  # rivers
    meads = blur(np.clip((size - 4.4) / 3.0, 0, 1) * ~sea, 4 * fine)  # green along them
    shore = blur(sea.astype(float), 9 * fine)
    inland = blur(sea.astype(float), 46 * fine)
    maps = np.stack([land, dry, chain, soft, h, east, north, valley, hollow, water, meads, shore, inland], -1).astype("f4")

    cover = blur(cloud_cover(folder), 2)
    cloud_shadow = lambda p: look(cover, unit(p + SHADOW * (SUN - p * (p @ SUN)[..., None]))) * smooth(-0.05, 0.3, p @ SUN)

    def paint(p):
        land, dry, chain, soft, h, east, north, valley, hollow, water, meads, shore, inland = np.moveaxis(look(maps, p), -1, 0)
        f9, f26, f70, f190 = (fbm(p, s, 3, k) for s, k in ((9, 40.0), (26, 41.0), (70, 42.0), (190, 43.0)))
        land = land + 0.006 * f70 + 0.004 * f190
        ground = smooth(-0.0015, 0.0015, land)
        cold = np.abs(p[..., 1]) + 0.05 * f9 + 0.02 * f26 + 0.02 * f70
        steep = np.hypot(east, north)

        # sea: dark deeps, shelves, pale shoals at the flat coasts
        depth = np.clip(-land, 0, 1)
        flatness = smooth(0.25, -0.35, f9 + 0.4 * f26)
        deep = ramp(depth + 0.03 * f9 + 0.012 * f26, [(0.0, "#2F7C82"), (0.06, "#236672"), (0.16, "#1A5060"), (0.32, "#143F50"), (0.55, "#0F3040")])
        shoal = np.exp(-depth / (0.008 + 0.022 * flatness)) * (0.15 + 0.85 * flatness)
        water_color = blend(deep, hue("#7FBBAE"), np.clip(shoal * (0.9 + 0.5 * f70), 0, 0.92))
        water_color = water_color * (1 + 0.035 * f26 + 0.03 * f9)[..., None]

        # ground: wet to dry, low to high
        arid = smooth(-0.1, 0.1, dry + 0.05 * f26 + 0.03 * f70 - 0.05 * meads)
        wet = np.clip(0.52 + 0.9 * (inland - 0.28) + 0.34 * f9 + 0.22 * f26 + 0.1 * f70 - 0.55 * h + 0.55 * meads - 0.75 * arid + 0.35 * soft, 0, 1)
        green = ramp(wet, [(0.0, "#A3946E"), (0.2, "#8B8862"), (0.42, "#74835F"), (0.66, "#587558"), (0.85, "#446452"), (1.0, "#375448")])
        tone = 0.5 + 0.6 * f9 + 0.2 * f26 + 0.1 * f70 - 0.5 * (h - 0.25)
        sand = ramp(tone, [(0.0, "#80604F"), (0.25, "#9A7460"), (0.5, "#B58D78"), (0.72, "#C4A487"), (1.0, "#D3BC9C")])
        lava = noise(*np.moveaxis(warped(p, 4.0, 0.12, 8.0) * 3.1 + 6.3, -1, 0))
        layers = np.sin(h * 95 + 2.5 * f9)  # strata where the desert is steep
        sand = sand * (1 + 0.09 * layers * smooth(0.25, 0.9, steep))[..., None]
        wind = ridges(warped(p, 11, 0.02, 3.0) * A(1, 2.6, 1), 46, 2, 9.0)
        sand = sand * (1 + 0.13 * (wind - 0.35) * smooth(0.7, 0.15, steep))[..., None]
        sand = blend(sand, hue("#54473F"), 0.6 * smooth(0.1, 0.5, lava + 0.14 * f26 + 0.08 * f70) * smooth(0.01, 0.06, land))  # old lava fields
        color = blend(green, sand, smooth(0.15, 0.85, arid))
        color = blend(color, hue("#6E8257"), 0.75 * np.clip(meads * 1.3, 0, 1) * arid)
        stone = ramp(0.5 + 0.5 * f26 + 0.3 * f70, [(0.0, "#5D574F"), (0.5, "#7C7163"), (1.0, "#978974")])
        stone = blend(stone, sand * 0.82, 0.6 * arid)
        bare = smooth(0.32, 0.72, h + 0.16 * steep + 0.1 * f26 + 0.06 * f70 - 0.28)
        color = blend(color, stone, bare * 0.9)
        beach = np.exp(-np.clip(land, 0, 1) / 0.006) * (0.2 + 0.5 * flatness)
        color = blend(color, hue("#C0AC86"), np.clip(beach, 0, 0.7))
        color = blend(color, hue("#2C5F66"), np.clip(water * 1.25, 0, 0.85))

        # relief: light from where the star really stands, valleys in shade
        up = unit(A(0, 1, 0) - p * p[..., 1:2])
        right = np.cross(up, p)  # east
        side = np.maximum(p @ SUN, 0.62)
        light = (side - east * (right @ -SUN) * -1 - north * (up @ SUN)) / np.sqrt(1 + steep ** 2) / np.sqrt(side ** 2 + 1 - np.clip(p @ SUN, -1, 1) ** 2)
        plain = side / np.sqrt(side ** 2 + 1 - np.clip(p @ SUN, -1, 1) ** 2)
        shade = np.clip(1 + 1.1 * (light - plain), 0.45, 1.36) * np.clip(1 + 2.2 * valley + 0.5 * hollow, 0.72, 1.16)
        color = color * shade[..., None] * (1 + 0.05 * f190 + 0.04 * f70)[..., None]

        snow = np.maximum(smooth(0.72, 0.9, h + 0.1 * f26 + 0.06 * f70 + 0.35 * (cold - 0.5)), smooth(0.96, 0.985, cold + 0.05 * h))
        white = blend(hue("#C3D0D6"), hue("#E6EBEA"), np.clip(0.55 + 0.6 * f26 + 0.8 * (shade - 1), 0, 1))
        color = blend(color, white * (0.45 + 0.55 * shade)[..., None], snow * 0.95)
        pack = smooth(0.965, 0.995, cold + 0.05 * ridges(p, 30, 2, 6.0))  # sea ice, broken at its edge
        water_color = blend(water_color, hue("#CBD8DC") * (1 + 0.05 * f26)[..., None], pack * 0.92)

        color = blend(water_color, color, ground)
        color = color * (1 - 0.5 * ring_shadow(p))[..., None] * (1 - 0.42 * cloud_shadow(p))[..., None]
        return color

    whole = halves(SIZE * 2) if small_set else [(k, pixels(SIZE * 2, 90) @ turn.T) for k, turn in enumerate(eighths())]
    for name, p in whole:
        color = spread(paint, p)
        small = lambda a: a.reshape(SIZE, 2, SIZE, 2, -1).mean((1, 3))
        Image.fromarray(np.clip(crisp(small(color)), 0, 255).round().astype("u1")).save(folder / f"planet_land_{name}.png")
        print("PAINTED land", name, "mean", color.mean((0, 1)).round().tolist(), flush=True)


# Clouds: blown by jets and storms until they look like weather --------------------------------------------------------

STORMS = [(41, 88, 0.3, 1.0), (-36, 152, 0.27, 1.0), (-47, 212, 0.34, 1.1), (47, 196, 0.27, 0.9), (-43, 62, 0.3, 1.0), (52, 292, 0.34, 1.1), (30, 330, 0.17, 1.2), (-40, 318, 0.32, 1.0), (-24, 262, 0.16, 1.2), (-60, 110, 0.25, 0.9), (62, 140, 0.24, 0.9), (25, 245, 0.2, 1.0)]


def wind_of(p):
    """Speed on the unit ball."""
    def stream(q):
        y = q[..., 1]
        s = 0.16 * np.sin(y * 7.5) + 0.2 * fbm(q, 1.8, 1, 60.0) + 0.016 * fbm(q, 5.5, 1, 61.0)
        for lat, lon, wide, power in STORMS:
            d = ((q - direction(lat, lon)) ** 2).sum(-1) / wide ** 2
            s = s - math.copysign(1, lat) * power * 1.75 * wide ** 2 * np.exp(-d * 1.6)
        return s

    e = 0.004
    slope = np.stack([stream(p + e * k) - stream(p - e * k) for k in np.eye(3)], -1) / 2 / e
    return np.cross(p, slope)


def paint_clouds(folder):
    from PIL import Image

    file = folder / "land_wind.npy"
    if not file.exists():
        p = grid(1024, 512)
        wind, back, steps = spread(wind_of, p), p.copy(), 48
        for step in range(steps):  # back to where the air came from
            if step == 11:
                young = back.copy()
            back = unit(back - spread(lambda q: look(wind, q), back) / steps)
        np.save(file, np.concatenate([back, young], -1).astype("f4"))
    back = np.load(file).astype(float)
    sky = GREEN + DRY

    def paint(p):
        both = look(back, p)
        old, q = unit(both[..., :3]), unit(both[..., 3:])  # large forms are wound up, small ones only drawn out a little
        y = p[..., 1]
        big = fbm(old, 2.6, 3, 70.0, 0.55)
        arms = fbm(old, 6.5, 3, 78.0, 0.5)
        middle, fine = fbm(q, 13, 4, 71.0, 0.6), fbm(q, 48, 3, 72.0, 0.6)
        torn = fbm(p, 7.5, 4, 79.0, 0.6)  # gaps in the long arms
        heap = fbm(p, 60, 3, 73.0, 0.6)  # small heaps, not blown
        rolls = fbm(warped(p, 5, 0.03, 75.0), 150, 2, 74.0)
        storm = 0
        for lat, lon, wide, power in STORMS:
            storm = storm + np.exp(-((p - direction(lat, lon)) ** 2).sum(-1) / (wide * 1.05) ** 2)
        belts = 0.16 * np.cos(y * 9.4) + 0.14 * smooth(0.5, 0.85, np.abs(y))  # equator, two storm tracks
        clear = sum(0.3 * np.exp(-((p - a) ** 2).sum(-1) / 0.22 ** 2) for a in sky)
        cover = 0.78 * big + 0.42 * arms + 0.34 * middle + 0.62 * torn + belts + 0.18 * np.minimum(storm, 1.2) - clear
        d = cover + 0.24 * fine + 0.2 * heap + 0.07 * rolls
        thick = smooth(-0.02, 1.05, d) ** 1.1
        puffs = smooth(0.15, 0.7, heap + 0.3 * rolls + 0.2) * smooth(0.12, 0.5, fbm(p, 4.2, 3, 77.0) + 0.3 * middle - 2 * clear) * smooth(0.4, 0.0, cover) * 0.4  # fair weather fields
        veil = smooth(-0.25, 0.9, 0.8 * big + 0.5 * fbm(old, 11, 4, 76.0, 0.6) + 0.12) * 0.26 * smooth(1.4, 0.2, clear * 4)
        alpha = 1 - (1 - 0.86 * thick) * (1 - 0.7 * puffs) * (1 - veil)
        alpha = np.clip((alpha - 0.025) / 0.975, 0, 0.87)
        tone = 0.9 + 0.1 * smooth(0.1, 0.8, alpha) + 0.05 * (fine + heap) * smooth(0.3, 0.8, alpha)
        return blend(np.broadcast_to(hue("#E4ECF1"), p.shape), hue("#FFFFFF"), smooth(0.1, 0.6, alpha)) * np.clip(tone, 0.8, 1)[..., None], alpha

    for name, p in halves(SIZE * 2):
        color, alpha = spread(paint, p)
        small = lambda a: a.reshape(SIZE, 2, SIZE, 2, -1).mean((1, 3))
        alpha, color = small(alpha), small(color)
        color = np.where(alpha < 0.02, 245, color)
        Image.fromarray(np.clip(np.concatenate([color, alpha * 255], -1), 0, 255).round().astype("u1")).save(folder / f"planet_cloud_{name}.png")
        print("PAINTED cloud", name, "free", round(float((alpha < 0.03).mean()), 2), "thick", round(float((alpha > 0.6).mean()), 2), flush=True)


# Ring -----------------------------------------------------------------------------------------------------------------

def ring_density(size):
    """0..1 from the inner to the outer edge: thin veil, dense main ring, a wide gap, a fainter outer ring with a thin gap."""
    k = (np.arange(size) + 0.5) / size
    line = lambda scale, seed: noise(k * scale, seed, 0.5)
    base = np.interp(k, [0, 0.02, 0.1, 0.2, 0.235, 0.27, 0.42, 0.56, 0.605, 0.62, 0.665, 0.68, 0.76, 0.87, 0.875, 0.888, 0.893, 0.95, 1], [0, 0.07, 0.16, 0.25, 0.3, 0.62, 0.8, 0.9, 0.82, 0.06, 0.05, 0.5, 0.58, 0.46, 0.05, 0.05, 0.38, 0.26, 0])
    grain = 0.3 * line(17, 1.0) + 0.3 * line(46, 2.0) + 0.24 * line(120, 3.0) + 0.16 * line(300, 4.0)
    return np.clip(base * (1 + 0.85 * grain), 0, 0.94) * smooth(0, 0.03, k) * smooth(1, 0.95, k)


def paint_ring(folder):
    from PIL import Image

    d = ring_density(SIZE)
    k = (np.arange(SIZE) + 0.5) / SIZE
    color = ramp(k + 0.1 * noise(k * 9, 5.0, 0.5) + 0.05 * noise(k * 60, 6.0, 0.5), [(0, "#8F867A"), (0.25, "#B5AA98"), (0.45, "#D6CAB4"), (0.6, "#E2D9C7"), (0.7, "#C2BAAC"), (1, "#ADACA8")])
    color = color * (0.9 + 0.14 * noise(k * 90, 7.0, 0.5) + 0.1 * d)[:, None]
    a = np.radians(RING_FIRST + (np.arange(SIZE) + 0.5) / SIZE * 90)
    turn = frame(AXIS)
    r = INNER + (OUTER - INNER) * k
    clump = 1 + 0.05 * noise(np.cos(4 * a)[:, None] * 2 + 9, np.sin(4 * a)[:, None] * 2, k[None] * 30)  # the same at both ends
    alpha = np.clip(d[None] * clump, 0, 0.94)
    flat = np.broadcast_to(color[None], (SIZE, SIZE, 3))
    save = lambda c, name: Image.fromarray(np.clip(np.concatenate([c, alpha[..., None] * 255], -1), 0, 255).round().astype("u1")).save(folder / name)
    save(flat, "planet_ring.png")
    # Quarter 0 has the shadow of the ball in it.
    p = np.stack([np.cos(a)[:, None] * r, np.zeros((SIZE, SIZE)), np.sin(a)[:, None] * r], -1) @ turn.T
    along = p @ SUN
    away = np.linalg.norm(p - along[..., None] * SUN, axis=-1)
    dark = np.where(along < 0, smooth(GLOBE * 1.02, GLOBE * 0.965, away), 0)
    save(flat * (1 - 0.86 * dark)[..., None], "planet_ring_shadow.png")


def paint_halo(folder):
    """Light of the air around the ball, for a picture that always faces the camera. Its light side is at the top.
    The edge of the ball lies at HALO of half the picture."""
    from PIL import Image

    size = 512
    k = ((np.arange(size * 2) + 0.5) / size - 1)
    x, y = np.meshgrid(k, k)
    r = np.hypot(x, y) / HALO
    out = np.exp(-np.maximum(r - 1, 0) / 0.012) * 0.8 + np.exp(-np.maximum(r - 1, 0) / 0.05) * 0.2
    within = np.exp(-np.maximum(1 - r, 0) / 0.035) * 0.5 + 0.16 * np.exp(-np.maximum(1 - r, 0) / 0.16)
    day = smooth(-0.55, 0.75, -y / np.maximum(np.hypot(x, y), 1e-6))
    alpha = np.where(r > 1, out * 0.66, within) * (0.05 + 0.95 * day) * smooth(1 / HALO, 1.02, r)
    color = blend(np.broadcast_to(hue("#5FA3DC"), (*r.shape, 3)), hue("#BFE2F2"), np.exp(-np.abs(r - 1) / 0.025))
    both = np.concatenate([color, alpha[..., None] * 255], -1).reshape(size, 2, size, 2, 4).mean((1, 3))
    Image.fromarray(np.clip(both, 0, 255).round().astype("u1")).save(folder / "planet_halo.png")


HALO = 0.84


# Test pictures ----------------------------------------------------------------------------------------------------------

def render(folder, out, shots):
    import bpy
    from mathutils import Matrix

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.transparent_max_bounces = 24, False, 32
    scene.cycles.max_bounces = 1
    scene.render.resolution_x, scene.render.resolution_y = 1450, 762
    scene.view_settings.view_transform = "Standard"
    world = scene.world = bpy.data.worlds.new("Space")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    fill = nodes["Background"]
    fill.inputs[0].default_value, fill.inputs[1].default_value = (0.16, 0.185, 0.27, 1), 0.75
    dark, mix, path = nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeLightPath")
    dark.inputs[0].default_value = (0.002, 0.003, 0.009, 1)
    links.new(path.outputs["Is Camera Ray"], mix.inputs[0]), links.new(fill.outputs[0], mix.inputs[1]), links.new(dark.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["World Output"].inputs[0])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.6, 0.01
    sun.matrix_world = looking(SUN_WORLD * 10, A(0, 0, 0))
    scene.collection.objects.link(sun)
    pictures = folder

    def material(name, picture, alpha=False, glow=False, double=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        shader = nodes["Principled BSDF"]
        load = lambda file: (lambda n: (setattr(n, "image", bpy.data.images.load(str(pictures / file))), setattr(n, "extension", "EXTEND"), setattr(n.image.colorspace_settings, "name", "sRGB"), n)[-1])(nodes.new("ShaderNodeTexImage"))
        image = load(picture)
        image.image.alpha_mode = "CHANNEL_PACKED"
        shader.inputs["Roughness"].default_value, shader.inputs["Specular IOR Level"].default_value = 1, 0.0
        links.new(image.outputs[0], shader.inputs["Base Color"])
        if glow:
            shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
            links.remove(shader.inputs["Base Color"].links[0])
            links.new(image.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1
        if alpha:  # back faces stay away, as with DoubleSided = false
            front, times = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeMath")
            times.operation, times.use_clamp = "SUBTRACT", True
            links.new(image.outputs[1], times.inputs[0]), links.new(front.outputs["Backfacing"], times.inputs[1])
            links.new(image.outputs[1] if double else times.outputs[0], shader.inputs["Alpha"])
        return m

    def put(name, turn, scale, m, shadow=True):
        data = json.loads((folder / f"{name}.json").read_text())
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(data["v"], [], [f[:3] for f in data["f"]])
        layer = mesh.uv_layers.new(name="UV")
        layer.data.foreach_set("uv", np.array([(data["uv"][k][0], 1 - data["uv"][k][1]) for t in data["t"] for k in t]).ravel())
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.normals_split_custom_set([data["n"][k] for f in data["f"] for k in f[3:6]])
        mesh.materials.append(m)
        one = bpy.data.objects.new(name, mesh)
        wide = np.eye(4)
        wide[:3, :3] = turn * scale
        one.matrix_world = Matrix(wide.tolist())
        one.visible_shadow = shadow
        scene.collection.objects.link(one)

    bare = "bare" in shots
    ground = lambda name: material(f"land{name}", f"planet_land_{name}.png")
    for k, turn in enumerate([] if "small" in shots else eighths()):
        put("space_planet_eighth", TURN @ turn, 1, ground(k), False)
    for k, name in enumerate("ab"):
        turn = TURN @ euler(0, 180 * k, 0)
        if "small" in shots:
            put("space_planet_half", turn, 1, ground(name), False)
        if not bare:
            put("space_planet_half", turn, CLOUDS, material("cloud" + name, f"planet_cloud_{name}.png", True), False)
    axis = frame(AXIS)
    for k in range(4):
        put("space_planet_arc", TURN @ axis @ euler(0, -90 * k, 0) @ axis.T, 1, material(f"ring{k}", "planet_ring.png" if k else "planet_ring_shadow.png", True, double=True), False)
    eye = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    eye.data.sensor_fit, eye.data.angle, eye.data.clip_end = "VERTICAL", math.radians(70), 20000
    scene.collection.objects.link(eye)
    scene.camera = eye
    flat = None
    for shot, (way, far, aim) in SHOTS.items():
        if [s for s in shots if s in SHOTS] and shot not in shots:
            continue
        at = unit(way) * far
        eye.matrix_world = looking(at, A(*aim))
        if (folder / "planet_halo.png").exists() and not bare:
            flat = halo(bpy, scene, material("halo", "planet_halo.png", True, glow=True, double=True), at) if flat is None else halo(bpy, scene, None, at, flat)
        scene.render.filepath = str(out / f"{shot}{''.join('_' + s for s in ('bare', 'small') if s in shots)}.png")
        bpy.ops.render.render(write_still=True)


def halo(bpy, scene, m, at, flat=None):
    """The picture touches the front of the ball and is as large as the ball looks from there."""
    from mathutils import Matrix

    far = np.linalg.norm(at)
    z = at / far
    half_wide = (far - GLOBE) * math.tan(math.asin(GLOBE / far)) / HALO
    up = unit(SUN_WORLD - z * (SUN_WORLD @ z))
    if flat is None:
        mesh = bpy.data.meshes.new("Halo")
        mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        mesh.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        mesh.materials.append(m)
        flat = bpy.data.objects.new("Halo", mesh)
        flat.visible_shadow = flat.visible_diffuse = flat.visible_glossy = False
        scene.collection.objects.link(flat)
    place = np.eye(4)
    place[:3, :3] = np.stack([np.cross(up, z), up, z], 1) * half_wide
    place[:3, 3] = z * GLOBE * 1.002
    flat.matrix_world = Matrix(place.tolist())
    return flat


def looking(at, goal):
    from mathutils import Matrix

    z = unit(at - goal)
    x = unit(np.cross(A(0, 1, 0), z))
    place = np.eye(4)
    place[:3, :3], place[:3, 3] = np.stack([x, np.cross(z, x), z], 1), at
    return Matrix(place.tolist())


SHOTS = {  # direction of the camera in the world, distance, where it looks
    "orbit": ((-0.15, 0.25, 1), 760, (0, 0, 0)),
    "orbit_meadow": ((520, 80, 245), 760, (0, 0, 0)),
    "orbit_dunes": ((60, 80, 571), 760, (0, 0, 0)),
    "orbit_west": ((-1, 0.35, -0.45), 760, (0, 0, 0)),
    "ring": ((0.25, 0.42, 1), 2000, (0, 0, 0)),
    "far": ((1, 0.25, 0.9), 5000, (0, 0, 0)),
    "north": ((-0.2, 1, 0.1), 900, (0, 0, 0)),
    "south": ((0.2, -1, 0.3), 900, (0, 0, 0)),
    "close": ((0.1, 0.14, 0.98), 560, (-260, 60, 300)),
}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    what, folder = args[0], Path(args[1]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if what == "mesh":
        meshes(folder)
    elif what == "paint":
        for name, work in {"clouds": paint_clouds, "land": paint_land, "land_small": lambda f: paint_land(f, True), "ring": paint_ring, "halo": paint_halo}.items():
            if name in (args[2:] or ("clouds", "land", "ring", "halo")):
                work(folder)
    else:
        out = Path(args[2]).resolve()
        out.mkdir(parents=True, exist_ok=True)
        render(folder, out, args[3:])


if __name__ == "__main__":
    main()
