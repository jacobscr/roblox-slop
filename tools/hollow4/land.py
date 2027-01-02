"""Crystal Hollow, relief as numbers (docs/welt/glimmer_hollow_fassung4.md). No Studio needed.

  python tools/hollow4/land.py OUT_DIR      map.jpg (shaded, with ways), numbers on the screen

A geode that broke open to the south. All slate lies in beds that dip to the north-east: long shelves face north-east, steep
broken fronts face south-west. Local studs around the site origin, x east, z south. Helpers come from tools/dunes4/relief.py.
"""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("dunes_relief", Path(__file__).resolve().parents[1] / "dunes4" / "relief.py")
dunes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dunes)
noise, smooth, line, curve, soften = dunes.noise, dunes.smooth, dunes.line, dunes.curve, dunes.soften
HALF, VOXEL, N, X, Z, AXIS = dunes.HALF, dunes.VOXEL, dunes.N, dunes.X, dunes.Z, dunes.AXIS

POOL, DIP, BED = 6.0, 0.47, 10.0  # level of the Mirror Pool, fall of the beds to the north-east, thickness of a group of beds
ALONG = (X - Z) * 0.7071  # studs to the north-east
CUT = curve([(126, -62, 9), (134, -36, 2), (147, -8, -9), (143, 26, -20), (133, 58, -29), (136, 92, -36), (154, 120, -40), (172, 150, -43), (196, 176, -46)])  # floor of the Deep Cut
BROOK = [(40, 32, POOL), (62, 31, 5.4), (84, 25, 4.6), (104, 20, 3.8), (120, 18, 3.2)]  # water level; then it falls into the cut
SPRING = [(70, -124, 80), (64, -104, 72), (70, -84, 62), (62, -62, 54), (58, -40, 49), (57, -22, 47)]  # water level of the beck on the Broken Rim
WAYS = {  # name: width, points x, z, y. The height of a way is exactly the height of its points.
    "pool": (11, [(0, 92, 10), (-30, 86, 9.6), (-52, 66, 9), (-60, 38, 9), (-54, 8, 9.6), (-42, -20, 11.5), (-22, -46, 15), (4, -54, 16), (28, -44, 14), (40, -26, 10), (50, -15, 8.4), (66, -14, 8.4), (78, -8, 9), (82, 10, 9), (80, 38, 9), (64, 62, 9), (38, 82, 9.6), (0, 92, 10)]),
    "pad": (10, [(0, 92, 10), (-8, 112, 10), (-22, 134, 11), (-36, 148, 12)]),
    "grove": (9, [(-60, 38, 9), (-84, 46, 9), (-106, 52, 8), (-132, 52, 9), (-156, 38, 12), (-164, 12, 15), (-162, -18, 20), (-152, -46, 29)]),
    "climb": (9, [(-152, -46, 29), (-142, -74, 38), (-120, -98, 47), (-92, -110, 52), (-62, -112, 56), (-34, -122, 62), (-6, -134, 69), (24, -142, 77), (48, -146, 84), (72, -146, 90), (92, -138, 95)]),
    "rim": (8, [(92, -138, 95), (112, -148, 101), (126, -164, 108), (114, -178, 115), (96, -182, 121)]),
    "down": (9, [(92, -138, 95), (118, -126, 88), (144, -118, 78), (164, -102, 67), (174, -78, 55), (178, -50, 42), (180, -22, 29), (180, 6, 18), (176, 30, 12)]),
    "lode": (8, [(176, 30, 12), (166, 40, 11), (104, 48, 10)]),  # over the crystal beams
    "back": (10, [(104, 48, 10), (92, 54, 9), (78, 58, 9), (64, 62, 9)]),
    "cut": (7, [(82, 10, 9), (94, -14, 10), (102, -38, 11), (112, -56, 11), (126, -62, 9)] ),
    "cave": (7, [(-84, 46, 9), (-90, 28, 5), (-94, 10, -2), (-100, -8, -9), (-110, -16, -12), (-120, -12, -13)]),
    "lip": (7, [(24, -142, 77), (40, -124, 74), (46, -98, 66), (45, -70, 57), (47, -46, 51.5)]),  # to the lip of the fall, over the whole hollow
}
SHELL = [  # the broken geode: foot line of its inner wall, x, z, height of the brim. Gaps: arrival (south), grove (west), Deep Cut (east)
    [(-60, 122, 62), (-76, 106, 76), (-84, 84, 74), (-86, 66, 58)],
    [(-80, 24, 56), (-76, 2, 76), (-70, -24, 86), (-56, -50, 88), (-30, -68, 84), (0, -76, 80), (24, -72, 68)],
    [(2, 142, 58), (26, 143, 72), (54, 133, 80), (78, 114, 74), (92, 92, 52)],
]
BOWL = [(-60, 122), (-76, 106), (-84, 84), (-86, 66), (-82, 44), (-80, 24), (-76, 2), (-70, -24), (-56, -50), (-30, -68), (0, -76), (24, -72), (50, -40), (92, -20), (104, 20), (102, 60), (92, 92), (78, 114), (54, 133), (26, 143), (2, 142), (-30, 138)]
WAYS = {name: (width, curve(points)) for name, (width, points) in WAYS.items()}
WAYS["cut"] = (7, WAYS["cut"][1] + [(x, z, y + 0.6) for x, z, y in CUT[3:] if z < 140])
CAVES = {  # balls and pipes of air: x, y, z of the middle, radii; pipes: from, to, radius. Floors are cut flat at `floor`.
    "glow_cave": dict(floor=-13, balls=[(-142, -11, 14, 26, 11.5, 22)], pipes=[((-87, 12, 38), (-93, 4, 14), 8), ((-93, 4, 14), (-100, -4, -7), 8), ((-100, -4, -7), (-112, -8, -15), 8), ((-112, -8, -15), (-130, -8, 2), 8.5)], ramp=True),
    "echo": dict(floor=8.4, balls=[(60, 15, -46, 17, 13, 14)], pipes=[((58, 13, -20), (60, 13, -42), 6.5)]),
    "behind_fall": dict(floor=8.0, balls=[], pipes=[((42, 14, -22), (52, 14, -19), 8), ((52, 14, -19), (66, 14, -18), 8.5), ((66, 14, -18), (78, 14, -12), 8)]),
    "gem_mine": dict(floor=-23, balls=[(98, -15, 62, 17, 12, 15)], pipes=[((134, -16, 46), (108, -16, 58), 8), ((102, 16, 64), (102, -12, 64), 5.2)]),
    "pale": dict(floor=-37.6, balls=[(92, -28, 116, 20, 13, 17)], pipes=[((138, -31, 100), (106, -31, 113), 7.5)]),
}
PLACES = [  # what people have built stands level: x, z, radii, edge, height
    (0, 114, 40, 20, 12, 10), (-46, 156, 25, 25, 12, 12), (102, 69, 13, 16, 7, 10), (178, 38, 10, 12, 6, 12), (-128, 74, 18, 14, 10, 9), (-140, 14, 17, 15, 12, 8),
    (98, -146, 16, 9, 6, 96), (96, -184, 12, 8, 5, 121), (140, 84, 15, 11, 4, -35), (0, -22, 30, 13, 9, 10.5), (150, -122, 10, 8, 5, 77), (-70, -127, 11, 8, 6, 56), (34, -158, 11, 8, 6, 79), (76, -176, 27, 15, 9, 117), (-176, -14, 9, 9, 6, 19), (22, -178, 11, 10, 7, 86),
]


def strata(h, much):
    """Slate breaks along its beds: shelves that dip with the beds, and steep broken fronts between them. Thick and thin beds change places."""
    lift = DIP * ALONG + 5 * noise(75, 11) + 2 * noise(24, 13)
    out = h
    for thick, share, seed in ((15.0, smooth(-0.25, 0.25, noise(58, 14)), 15), (7.5, smooth(0.25, -0.25, noise(58, 14)), 16)):
        shift = 0.5 * noise(44, seed)
        s = (h + lift) / thick + shift
        part = s - np.floor(s)
        out = out + ((np.floor(s) + smooth(0.5, 0.95, part) - shift) * thick - lift - h) * share * (0.35 + 0.65 * smooth(-0.5, 0.3, noise(33, seed + 4)))
    return h + (out - h) * much


def within(points):
    """Cells inside a closed outline."""
    out = np.zeros((N, N), bool)
    for (ax, az), (bx, bz) in zip(points, points[1:] + points[:1]):
        cross = (az > Z) != (bz > Z)
        out ^= cross & (X < (bx - ax) * (Z - az) / (bz - az + 1e-9) + ax)
    return out


def build() -> dict:
    # 1. The bowl: low in the middle and to the south, the shell of the geode all around it
    h = 11 + 2.2 * noise(46, 1) + 1.0 * noise(19, 2)
    west = smooth(-152, -204, X + 8 * noise(40, 3)) * (62 + 16 * noise(60, 4))
    west *= 0.35 + 0.65 * smooth(120, 40, Z)
    north = np.maximum(-Z - 52 - 10 * noise(50, 5), 0)
    north = np.where(north < 40, north * 0.62, 24.8 + (north - 40) * 0.66)
    north *= 0.72 + 0.34 * smooth(-60, 90, X) - 0.12 * smooth(140, 200, X)
    east = smooth(150, 200, X + 6 * noise(36, 6)) * 12 * smooth(150, 60, Z)
    h = h + np.maximum(west, north) + 0.35 * np.minimum(west, north) + east
    h += 30 * smooth(66, 20, np.hypot((X - 100) / 1.15, Z + 172))  # the shoulder that carries the Split Crown
    # ridges of slate that part the quarters from each other: x, z, height
    for points, fall in (([(-92, 92, 17), (-86, 112, 31), (-96, 132, 36), (-116, 142, 24)], 1.1), ([(-88, 14, 16), (-82, -8, 30), (-84, -34, 41), (-96, -56, 50)], 1.2), ([(104, 104, 20), (92, 130, 32), (74, 148, 30), (58, 158, 18)], 1.1),
                         ([(114, -28, 46), (102, -58, 66), (96, -84, 72)], 1.9), ([(-176, 84, 26), (-170, 108, 34), (-152, 122, 22)], 1.1)):
        d, top, _, _ = line(curve(points))
        h = np.maximum(h, top + 3 * noise(22, 7) - np.maximum(d - 4, 0) * fall)
    d, top, _, _ = line([(54, -40, 52), (64, -62, 58), (70, -90, 66)])  # the wall the beck falls over
    wall = np.hypot((X - 60) / 30, np.minimum(Z + 40, 0) / 60 + np.maximum(Z + 40, 0) / 21)
    h = np.maximum(h, np.where(Z > -100, (50 - 0.24 * (Z + 24)) - np.maximum(wall - 0.86, 0) * 150, -99))
    steep = soften(np.hypot(*np.gradient(h, VOXEL)), 3)
    much = smooth(0.1, 0.4, steep + 0.1 * noise(40, 8))
    h = strata(h, much)
    # 2. The Lantern Grove: a wet hollow, and the sink that leads to the Glow Cave
    grove = np.hypot((X + 130) / 50, (Z - 34) / 52) + 0.12 * noise(26, 21)
    h = h + (7.5 + 2.4 * noise(27, 22) - h) * smooth(1.25, 0.72, grove)
    # 3. The Mirror Pool
    pool = np.hypot((X - 2) / 46, (Z - 28) / 35) - 1 + 0.13 * noise(20, 31) - 0.05 * np.cos(3 * np.arctan2(Z - 28, X - 2))
    bay = np.hypot((X - 55) / 17, (Z + 0) / 12) - 1  # where the fall comes down
    pool = np.minimum(pool, bay + 0.05)
    h = h + (9.2 + 0.8 * noise(18, 32) - h) * smooth(1.0, 0.3, pool) * np.where((Z < -14) & (X > 30), 0, 1)
    h = np.where((pool < 0.32) & (Z > -13), np.minimum(h, POOL + 2.6 * smooth(0, 0.32, pool) - 13.5 * smooth(0.02, -0.52, pool) - 0.7), h)
    # 4. The Deep Cut
    d, floor, run, _ = line(CUT)
    half = 9 + 2.5 * np.sin(run / 17) + 2 * noise(22, 41)
    t = np.clip((d - half) / (15 + 4 * noise(30, 42)), 0, 1)
    rise = smooth(0, 0.34, t) * 0.5 + smooth(0.55, 1, t) * 0.5
    gorge = (floor < h) & (t < 1)
    h = np.where(gorge, floor + (h - floor) * rise, h)
    # 5. What people have built stands level, then the ways are laid
    for x, z, rx, rz, edge, top in PLACES:
        out = (np.hypot((X - x) / rx, (Z - z) / rz) - 1) * min(rx, rz)
        h = h + (top - h) * (1 - smooth(0, edge, out))
    way = np.full((N, N), 99.0)
    for name, (width, points) in WAYS.items():
        d, top, _, _ = line(points)
        amount = 1 - smooth(width / 2 + 1, width / 2 + (4 if name == "cut" else 9), d)
        if name == "lode":  # it does not fill the cut
            d, amount = np.where(gorge, 99, d), np.where(gorge, 0, amount)
        if name == "cave":  # a tunnel: only its first steps lie in the open
            amount = np.where(Z < 30, 0, amount)
        if name == "pool":  # behind the fall the way runs inside the rock, as a cave
            amount = np.where((Z < -12) & (X > 41) & (X < 80) & (h > 20), 0, amount)
        h = h + (top - h) * amount
        way = np.minimum(way, d - width / 2)
    # 6. Running water
    d, level, run, _ = line(BROOK)
    brook = (d < 10) & (X > 30) & ~gorge & (pool > -0.1)
    h = np.where(brook, np.minimum(h, level - 2.4 + np.maximum(d - 2.5, 0) * 0.75), h)
    d2, level2, _, _ = line(SPRING)
    step = np.floor((level2 - 47) / 5.5) * 5.5 + 47  # level reaches with sills
    beck = (d2 < 9) & (Z < -18)
    h = np.where(beck, np.minimum(np.maximum(h, step - 2.2), step - 2.2 + np.maximum(d2 - 2, 0) * 0.9), h)
    # 7. The inner wall of the geode: it leans over the bowl, its brim is broken
    floor0, inside, firm = h.copy(), within(BOWL), np.zeros((N, N))
    lean = np.full((N, N), -999.0)  # studs behind the foot line (negative: in front of it), only beside a wall
    for points in SHELL:
        full = curve(points)
        far, top, run, _ = line(full)
        long = run.max()
        past = np.minimum(np.hypot(X - full[0][0], Z - full[0][1]), np.hypot(X - full[-1][0], Z - full[-1][1]))
        ends = (run < 1.5) | (run > long - 1.5)
        s = np.where(inside, -far, far)
        brim = top + 7 * noise(17, 61) + 5 * noise(7, 62) - np.maximum(s - 18 - 5 * noise(20, 63), 0) * 1.7 - np.where(ends, past * 2.6, 0)
        brim = np.where((s > -12) & (brim > floor0 + 3), brim, -999)
        brim = np.where((way < 7) & (floor0 > 30), -999, brim)
        firm = np.where((brim > -900) & (s > lean), smooth(4, 22, past), firm)  # no undercut at the ends, there the wall is thin
        lean = np.where(brim > -900, np.maximum(lean, s), lean)
        h = np.maximum(h, brim)
    # 8. The broken edge of the shell; open to the south
    turn = np.arctan2(Z, X)
    reach = 205 + 15 * noise(0.9, 81, np.cos(turn) * 2, np.sin(turn) * 2) + 5 * noise(21, 82)
    edge = (np.abs(X) ** 3.4 + np.abs(Z) ** 3.4) ** (1 / 3.4) - reach
    slope = np.where(lean > -900, np.minimum(np.hypot(*np.gradient(h, VOXEL)), 1.6), np.hypot(*np.gradient(floor0, VOXEL)))
    to_brook = np.minimum(d, d2)
    water = np.where((pool < 0.5) & (Z > -14), POOL, -999.0)
    water = np.where(brook & (d < 8), np.maximum(level, water), water)
    water = np.where(beck & (d2 < 6), step, water)
    sink, top, _, _ = line(WAYS["cave"][1])
    span, thick = np.full((N, N), -999.0), np.full((N, N), 4.5)
    d, top, run, _ = line(WAYS["pool"][1])
    bridge = (d < 5.5) & brook & (X > 60)  # one plate of slate lies over the brook
    span = np.where(bridge, top, span)
    # the Mirror Pool has no bottom under its northern half: what one sees there as a reflection is a second set of Sisters, upside down
    deep = (np.abs(X - 1) < 45) & (((Z > -12) & (Z < 50) & (pool < -0.16)) | ((Z > -12) & (Z < 14) & (pool < -0.04)))
    bank = (np.abs(X - 1) < 45) & (Z <= -4) & (Z > -46) & (pool < 1.9) & ~((X > 34) & (Z < -12))
    return dict(floor0=floor0, firm=firm, lean=lean, rock=(slope > 0.8).astype(int), soft=np.zeros((N, N), bool), deep=deep, bank=bank, h=h, slope=slope, way=way, edge=edge, water=water, pool=pool, gorge=gorge, grove=grove, span=span, thick=thick, brook=to_brook, much=much)


def picture(r: dict, path: Path, zoom=6) -> None:
    from PIL import Image, ImageDraw

    h = r["h"]
    gx, gz = np.gradient(h, VOXEL)
    sun = np.array([-0.55, 0.62, 0.5])
    light = np.clip((-gx * sun[0] + sun[1] - gz * sun[2]) / np.sqrt(1 + gx**2 + gz**2), 0, 1)
    paint = np.zeros((N, N, 3))
    paint[:] = (110, 126, 136)
    paint[r["slope"] < 0.5] = (104, 138, 130)
    paint[r["slope"] > 0.8] = (92, 98, 120)
    paint[r["way"] < 0] = (226, 226, 220)
    paint = paint * (0.35 + 0.85 * light[..., None])
    paint[h < r["water"]] = (40, 150, 170)
    paint[r["edge"] > 0] = (20, 22, 40)
    image = Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((N * zoom, N * zoom), Image.BICUBIC)
    draw, at = ImageDraw.Draw(image), lambda x, z: ((x + HALF) / VOXEL * zoom, (z + HALF) / VOXEL * zoom)
    for x, z, name in ((0, 112, "Camp"), (2, 28, "Mirror Pool"), (0, -22, "Three Sisters"), (-46, 156, "Pad"), (-140, 14, "Old Lumen"), (98, -182, "Split Crown"), (143, 30, "Deep Cut"), (100, 74, "Headframe"), (92, 116, "(Pale Hollow)"), (98, 62, "(Gem Mine)"), (60, -46, "(Echo)"), (57, -6, "Fall"), (172, 150, "Mist")):
        px, pz = at(x, z)
        draw.text((px - 20, pz), f"{name} {h[int((x + HALF) // VOXEL), int((z + HALF) // VOXEL)]:.0f}", fill=(255, 240, 160))
    draw.rectangle([*at(-65, -25), *at(65, 110)], outline=(230, 200, 60))
    image.save(path, quality=90)


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    r = build()
    land = r["edge"] < -4
    dry = land & (r["h"] > r["water"])
    flat = dry & (r["slope"] < 0.5) & (r["way"] > 2)
    print("height", r["h"][land].min().round(1), r["h"][land].max().round(1), "| gentle ground off the ways", round(100 * flat.sum() / dry.sum()), "% of the land, steep", round(100 * (dry & (r["slope"] > 0.8)).sum() / dry.sum()), "%")
    for name, (width, points) in WAYS.items():
        p = np.array(points)
        run = np.hypot(*(p[1:] - p[:-1])[:, :2].T)
        print(f"way {name}: {run.sum():.0f} studs, steepest {np.degrees(np.arctan(np.abs(np.diff(p[:, 2])) / run)).max():.0f} degrees")
    picture(r, out / "map.jpg")
