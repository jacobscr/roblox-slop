"""Pink Dunes, relief as numbers (docs/welt/pompom_dunes_fassung4.md). No Studio needed.

  python tools/dunes4/relief.py OUT_DIR      map.jpg (shaded, with ways), numbers on the screen

The one place where the shape of the land is decided. Local studs around the site origin, x east, z south, wind from the WEST:
every dune climbs slowly from the west and drops steeply to the east, soft sand lies in the lee.
Columns are 4 studs wide; arrays are [x, z]. `build()` gives everything voxels.py and the checks need.
"""

import sys
from pathlib import Path

import numpy as np

HALF, VOXEL, CLOUD = 240, 4, -72  # box of the site, size of a voxel, height of the sea of clouds
N = HALF * 2 // VOXEL
AXIS = -HALF + (np.arange(N) + 0.5) * VOXEL
X, Z = np.meshgrid(AXIS, AXIS, indexing="ij")
LAKE, OASIS = -26.0, -1.0


def noise(size: float, seed: int, x=X, z=Z) -> np.ndarray:
    """Smooth noise, about -1..1, one bump per `size` studs."""
    table = np.random.default_rng(seed).uniform(-1, 1, (256, 256))
    a, b = x / size + 100, z / size + 100
    i, k = np.floor(a).astype(int), np.floor(b).astype(int)
    s, t = a - i, b - k
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    at = lambda p, q: table[p % 256, q % 256]
    return ((at(i, k) * (1 - s) + at(i + 1, k) * s) * (1 - t) + (at(i, k + 1) * (1 - s) + at(i + 1, k + 1) * s) * t) * 1.25


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def line(points, x=X, z=Z):
    """Distance to a line of (x, z, y), height of it there, studs along it, and the side (+1 = right hand of the walker)."""
    best, high, run, side = np.full(x.shape, 1e9), np.zeros(x.shape), np.zeros(x.shape), np.ones(x.shape)
    gone = 0.0
    for (ax, az, ay), (bx, bz, by) in zip(points, points[1:]):
        dx, dz = bx - ax, bz - az
        long = np.hypot(dx, dz)
        t = np.clip(((x - ax) * dx + (z - az) * dz) / long**2, 0, 1)
        d = np.hypot(x - ax - dx * t, z - az - dz * t)
        near = d < best
        best = np.where(near, d, best)
        high, run = np.where(near, ay + (by - ay) * t, high), np.where(near, gone + long * t, run)
        side = np.where(near, np.where(dx * (z - az) - dz * (x - ax) > 0, 1, -1), side)
        gone += long
    return best, high, run, side


def curve(points, step=6.0):
    """Catmull-Rom through the points, so that nothing in the land has a corner."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, max(int(np.hypot(*(c - b)[:2]) / step), 1), endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return [tuple(q) for q in out] + [tuple(p[-2])]


# x, z, y of the crest. A crescent: both horns point east, the hollow between them is the Singing Bowl.
CREST = curve([(-34, -62, 17), (-64, -82, 48), (-92, -130, 95), (-84, -168, 82), (-46, -200, 52), (6, -214, 24)])
CANYON = curve([(118, -150, 2), (146, -104, -6), (118, -58, -11), (120, -12, -15), (146, 30, -18), (132, 70, -22), (98, 100, -27), (84, 124, -30)])
BROOK = curve([(38, 24, -3.5), (56, 46, -8), (52, 66, -15), (56, 84, -23), (60, 104, -28)])
SICKLE = curve([(50, 22, 6), (41, 12, 11), (35, -4, 16), (37, -20, 18), (50, -30, 13)])
CLEFT = [(158, 2, 0), (206, 9, 0)]
WAYS = {  # name: width, points x, z, y. The height of a way is exactly the height of its points.
    "round": (12, [(-30, 74, 0), (-2, 62, 0), (22, 58, 1), (36, 62, 1)]),
    "ring": (10, [(-34, 26, 1), (-30, 2, 3), (-14, -18, 8), (4, -33, 13), (28, -37, 14), (52, -36, 14), (66, -14, 12), (72, 12, 9), (70, 36, 5), (64, 54, 2), (36, 62, 1)]),
    "dune": (8, [(-30, 2, 3), (-62, -12, 9), (-96, -30, 22), (-128, -56, 40), (-146, -92, 58), (-132, -126, 74), (-104, -136, 88)]),
    "west": (10, [(-30, 74, 0), (-62, 82, 1), (-92, 92, 5), (-122, 84, 11), (-146, 70, 15)]),
    "south": (10, [(-30, 74, 0), (-22, 102, -6), (-6, 128, -17), (14, 148, -23)]),
    "mesa": (8, [(66, -14, 12), (78, -40, 17), (82, -76, 25), (88, -112, 32), (96, -150, 35)]),
}
WAYS = {name: (width, curve(points)) for name, (width, points) in WAYS.items()}


# Hoodoos and the lone tower: x, z, size. The land rises to a small cone around each foot, as rubble does.
NEEDLES = [(84, 42, 1.0), (95, 50, 0.82), (88, 61, 1.12), (100, 37, 0.7), (106, 54, 1.1)]


def mesa(h, sx, sz, rx, rz, top, edge=10, seed=3, bays=0.16):
    """Table of banded sandstone: raises the land to `top` inside a bent outline."""
    turn = np.arctan2((Z - sz) / rz, (X - sx) / rx)
    out = np.hypot((X - sx) / rx, (Z - sz) / rz) - 1 - bays * noise(0.55, seed, np.cos(turn), np.sin(turn)) - 0.05 * noise(17, seed + 1)
    out = out * min(rx, rz)
    return np.where(h < top, h + (top - h) * (1 - smooth(0, edge, out)), h), out


def relax(h, free, slope, rounds=60):
    """Loose sand slides until it lies no steeper than `slope`; only where `free`."""
    for _ in range(rounds):
        for axis in (0, 1):
            d = np.diff(h, axis=axis)
            much = np.sign(d) * np.maximum(np.abs(d) - slope * VOXEL, 0) * 0.45
            low, high = [slice(None)] * 2, [slice(None)] * 2
            low[axis], high[axis] = slice(None, -1), slice(1, None)
            both = free[tuple(low)] & free[tuple(high)]
            h[tuple(low)] += much * both * 0.5
            h[tuple(high)] -= much * both * 0.5
    return h


def soften(h, rounds=1):
    for _ in range(rounds):
        for axis in (0, 1):
            e = np.pad(h, [(1, 1) if a == axis else (0, 0) for a in (0, 1)], mode="edge")
            cut = [slice(None)] * 2
            low, mid, high = [list(cut) for _ in range(3)]
            low[axis], mid[axis], high[axis] = slice(None, -2), slice(1, -1), slice(2, None)
            h = (e[tuple(low)] + 2 * e[tuple(mid)] + e[tuple(high)]) / 4
    return h


def brook():
    """Level reaches with sills: studs to the middle, bed, and water over every column."""
    d, floor, run, _ = line(BROOK)
    _, tops, along = zip(*[(0, q[2], s) for q, s in zip(BROOK, np.concatenate([[0], np.cumsum(np.hypot(*(np.array(BROOK)[1:] - np.array(BROOK)[:-1])[:, :2].T))]))])
    tops, along = np.array(tops), np.array(along)
    first, last = OASIS, LAKE
    count = 7
    level, bed = np.full(d.shape, first), np.full(d.shape, 0.0)
    begin = 0.0
    for index in range(count):
        high = first + (last - first) * index / (count - 1)
        end = along[-1] if index == count - 1 else float(np.interp(-(high - 2.0), -tops, along))
        here = (run >= begin) & (run <= end + 1e-6)
        level = np.where(here, high, level)
        bed = np.where(here, high - 2.6 + (0 if index == count - 1 else 2.0) * smooth(7, 2, end - run), bed)
        begin = end
    return d, bed, level


def build() -> dict:
    rock = np.zeros((N, N))  # 1 = sandstone, 2 = basalt below the surface
    # 1. The sand sea: long rows across the wind, never two alike.
    h = 4 + 0.035 * np.maximum(-X - 60, 0) + 5 * noise(95, 1)
    for length, high, seed in ((62, 9.5, 5), (27, 2.2, 8)):
        phase = (X + 16 * noise(74, seed) + 0.16 * Z) / length + 0.35 * noise(120, seed + 1)
        part = phase - np.floor(phase)
        wave = np.where(part < 0.7, (1 - np.cos(np.pi * part / 0.7)) / 2, (1 + np.cos(np.pi * (part - 0.7) / 0.3)) / 2)
        h += high * wave * (0.45 + 0.55 * smooth(-0.5, 0.5, noise(66, seed + 2)))
    # 2. Great Dune on its shoulder of basalt
    h += 34 * smooth(-60, -190, X) * smooth(40, -60, Z)
    d, crest, _, side = line(CREST)
    lee = side > 0  # the crest runs from south to north, so the right hand is the east
    windward = crest - d * (0.40 + 0.0006 * d)
    h = np.where(lee, np.maximum(h, crest - d * 0.74), np.maximum(h, windward))
    bowl = smooth(64, 14, np.hypot((X + 4) / 1.0, (Z + 130) / 1.25))
    h = h * (1 - bowl) + np.minimum(h, 19) * bowl
    h = soften(h, 4)
    # the crest stays sharp, and the last studs under it fall steeply
    d, crest, _, side = line(CREST)
    h = np.where(d < 5, np.maximum(h, crest - d * np.where(side > 0, 0.8, 0.35)), h)
    # 3. Badlands: three steps of banded sandstone
    for args in ((150, -34, 86, 150, 15, 9, 21), (152, -52, 74, 126, 27, 8, 22), (158, -86, 58, 82, 39, 8, 23), (128, -172, 40, 26, 52, 9, 24)):
        before = h
        h, out = mesa(h, *args)
        rock = np.where(out < args[5] + 3, 1, rock)
    h += np.where(rock == 1, 1.6 * noise(23, 31) + 2.2 * noise(48, 32), 0)
    # 4. Mirror Flats
    flat = np.hypot((X - 62) / 112, (Z - 152) / 52) - 1 + 0.10 * noise(40, 41)
    h = np.where(flat < 0.55, LAKE - 2.2 + (h - LAKE + 2.2) * smooth(0.0, 0.55, flat), h)
    bed = smooth(0.05, -0.35, flat)
    h -= 3.0 * bed
    # 5. Basalt: the wall that keeps the wind from the village, and the shoulder of the grove
    d, top, _, _ = line(curve([(-78, -14, 15), (-92, 16, 25), (-90, 46, 29), (-104, 70, 19)]))
    wall = top - np.maximum(d - 7 - 3 * noise(15, 51), 0) * 1.7
    step = 7.5  # old lava lies in flows: steep fronts, narrow shelves with blown sand
    layer = wall / step + 0.35 * noise(26, 53)
    wall = np.where(wall > 1, (np.floor(layer) + smooth(0.45, 0.95, layer - np.floor(layer)) - 0.35 * noise(26, 53)) * step, wall)
    rock, h = np.where(wall > h - 2, 2, rock), np.maximum(h, wall)
    grove = np.hypot((X + 156) / 46, (Z - 62) / 52)
    h = h + (15 + 3 * noise(30, 52) - h) * smooth(1.25, 0.6, grove)
    # 6. The canyon, with a shelf half way up
    d, floor, run, _ = line(CANYON)
    half = 9 + 2.5 * np.sin(run / 12) + 1.5 * noise(20, 61)
    t = np.clip((d - half) / (17 + 4 * noise(33, 62)), 0, 1)
    rise = smooth(0, 0.36, t) * 0.52 + smooth(0.62, 1, t) * 0.48
    cut = (floor < h) & (t < 1)
    rock = np.where(cut & (rise > 0.02) & (h > floor + 5), 1, rock)
    h = np.where(cut, floor + (h - floor) * rise, h)
    # 7. Oasis and brook
    pool = np.hypot((X - 14) / 27, (Z - 16) / 20) - 1 + 0.10 * noise(14, 71)
    h = h + (3.2 - h) * smooth(1.5, 0.35, pool)
    h = np.where(pool < 0.35, OASIS - 5.5 + (h - OASIS + 5.5) * smooth(-0.55, 0.35, pool), h)
    # a small crescent between the oasis and the wind rocks, with the first soft sand one meets
    d, top, _, side = line(SICKLE)
    hill = np.where(side > 0, top - d * 0.72, top - d * 0.5)
    hill = np.where(pool < 1.1, h + (hill - h) * smooth(0.45, 1.1, pool), hill)
    hollow = smooth(1.2, 0.6, np.hypot((X - 54) / 15, (Z + 6) / 22))
    h = np.maximum(h, np.where(d < 45, hill, -99))
    h = np.where(rock == 0, h * (1 - hollow) + (7 + 0.02 * (X - 54)) * hollow, h)
    # 8. Village, landing field, stand of the Wind Ring
    for x, z, rx, rz, edge, top in ((-34, 48, 34, 24, 16, 0), (-20, 92, 18, 16, 14, -3), (30, -68, 27, 21, 14, 14)):
        out = (np.hypot((X - x) / rx, (Z - z) / rz) - 1) * min(rx, rz)
        h = h + (top - h) * (1 - smooth(0, edge, out))
    # 9. Loose sand finds its own slope, then the ways are laid on it
    loose = rock == 0
    h = relax(h, loose, 0.72)
    way = np.full((N, N), 99.0)
    for width, points in WAYS.values():
        d, top, _, _ = line(points)
        amount = 1 - smooth(width / 2 + 1, width / 2 + 10, d)
        h = h + (top - h) * amount
        way = np.minimum(way, d - width / 2)
    stream, bed, level = brook()
    t = np.clip((stream - 5) / 12, 0, 1)
    cut = (t < 1) & (pool > 0.2) & (flat > 0.1)
    h = np.where(cut & (bed < h), bed + (h - bed) * smooth(0, 1, t), h)
    h = np.where(cut & (stream < 5), np.minimum(h, bed), h)
    # 10. The Ember Cleft
    d, _, run, _ = line(CLEFT)
    half = 9 + 2.5 * np.sin(run / 7)
    rim = np.median(h[(d < 30)])
    h = h + (rim - h) * smooth(40, 22, d)
    rock = np.where(d < 30, 2, rock)
    lava = d < half + 3
    h = np.where(lava, rim - 15, h)
    for x, z, size in NEEDLES:
        d = np.hypot(X - x, Z - z) + 1.2 * noise(7, 54)
        foot = float(h[int((x + HALF) / VOXEL), int((z + HALF) / VOXEL)]) + 3.0 * size
        cone = np.maximum(h, foot - np.maximum(d - 4.5 * size, 0) * 0.62)
        h = h + (cone - h) * smooth(15, 8, d / size) * smooth(1, 5, way) * smooth(14, 20, stream)
    # the round way crosses the brook on a bridge of stone that the water has undercut
    d, top, _, _ = line(WAYS["ring"][1])
    d2, top2, _, _ = line(WAYS["round"][1])
    top, d = np.where(d2 < d, top2, top), np.minimum(d, d2)
    span = np.where((d < 5.5) & (h < top - 1.5) & (stream < 17) & (pool > 0.3), top, -999.0)
    # 11. The broken edge
    turn = np.arctan2(Z, X)
    reach = 209 + 7 * noise(0.5, 81, np.cos(turn) * 2, np.sin(turn) * 2) + 4 * noise(21, 82)
    edge = (np.abs(X) ** 3.2 + np.abs(Z) ** 3.2) ** (1 / 3.2) - reach
    # soft sand: hollows, and the lee of whatever stands to the west
    wide = h.copy()
    for _ in range(5):
        wide = (np.roll(wide, 2, 0) + np.roll(wide, -2, 0) + np.roll(wide, 2, 1) + np.roll(wide, -2, 1) + wide) / 5
    shade = np.zeros_like(h)
    for back in range(3, 12):
        shade = np.maximum(shade, np.roll(h, back, 0) - h - back * VOXEL * 0.16)
    gx, gz = np.gradient(h, VOXEL)
    slope = np.hypot(gx, gz)
    water = np.where(flat < 0.35, LAKE, -999.0)
    water = np.where(pool < 0.6, OASIS, water)
    water = np.where(cut & (stream < 11), level, water)
    soft = (rock == 0) & (slope < 0.42) & (way > 3) & (edge < -14) & (h > water + 1.5) & ((wide - h > 0.9) | (shade > 4.5))
    soft |= (np.hypot((X - 50) / 16, (Z + 7) / 23) + 0.25 * noise(9, 75) < 1) & (way > 1.5)
    for _ in range(3):  # no crumbs, no holes: a fishing ground is one big patch
        near = sum(np.roll(np.roll(soft, a, 0), b, 1).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1))
        soft = (near >= 5) & (rock == 0) & (way > 1.5) & (slope < 0.62) & (h > water + 1)
    return dict(h=h, rock=rock, soft=soft, slope=slope, way=way, edge=edge, water=water, stream=stream, lava=lava, rim=float(rim), pool=pool, flat=flat, span=span)


def picture(r: dict, path: Path, zoom=6) -> None:
    from PIL import Image, ImageDraw

    h = r["h"]
    gx, gz = np.gradient(h, VOXEL)
    sun = np.array([-0.62, 0.55, 0.56])  # low sun from the west
    light = np.clip((-gx * sun[0] + sun[1] - gz * sun[2]) / np.sqrt(1 + gx**2 + gz**2), 0, 1)
    paint = np.zeros((N, N, 3))
    paint[:] = (226, 162, 128)
    paint[r["soft"]] = (176, 104, 84)
    paint[(r["rock"] == 1) & (r["slope"] > 0.5)] = (176, 96, 70)
    paint[(r["rock"] == 1) & (r["slope"] <= 0.5)] = (222, 170, 138)
    paint[r["rock"] == 2] = (82, 76, 80)
    paint[r["way"] < 0] = (246, 214, 180)
    paint = paint * (0.35 + 0.85 * light[..., None])
    paint[h < r["water"]] = (88, 140, 150)
    paint[r["lava"]] = (255, 96, 20)
    paint[r["edge"] > 0] = (235, 238, 242)
    image = Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((N * zoom, N * zoom), Image.BICUBIC)
    draw, at = ImageDraw.Draw(image), lambda x, z: ((x + HALF) / VOXEL * zoom, (z + HALF) / VOXEL * zoom)
    for x, z, name in ((-34, 48, "Village"), (14, 16, "Oasis"), (30, -68, "Wind Ring"), (-92, -130, "Great Dune"), (-4, -130, "Singing Bowl"), (128, -172, "Rose Spires"), (135, 150, "Fallen Hull"), (-155, 60, "Old Sentinel"), (182, 5, "Ember Cleft"), (-20, 92, "Pad"), (88, 12, "Hoodoos")):
        px, pz = at(x, z)
        y = h[int((x + HALF) // VOXEL), int((z + HALF) // VOXEL)]
        draw.text((px - 20, pz), f"{name} {y:.0f}", fill=(20, 10, 30))
    draw.rectangle([*at(-20, -60), *at(110, 70)], outline=(30, 30, 200))
    image.save(path, quality=90)


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    r = build()
    land = r["edge"] < 0
    dry = land & (r["h"] > r["water"])
    print("height", r["h"][land].min().round(1), r["h"][land].max().round(1), "| soft sand", round(100 * (r["soft"] & dry).sum() / dry.sum(), 1), "% of the land | rim of the cleft", round(r["rim"], 1))
    for name, (width, points) in WAYS.items():
        p = np.array(points)
        run = np.hypot(*(p[1:] - p[:-1])[:, :2].T)
        print(f"way {name}: {run.sum():.0f} studs, steepest {np.degrees(np.arctan(np.abs(np.diff(p[:, 2])) / run)).max():.0f} degrees")
    picture(r, out / "map.jpg")
