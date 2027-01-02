"""Crystal Hollow: where everything stands. Heights come from land.py, the tools (put, spread, check ...) from tools/dunes4/layout.py.

  python tools/hollow4/layout.py place [group ...]     builds World.glimmer_hollow.Quarters.<group> again (models from ServerStorage.StarPalsModels)
  python tools/hollow4/layout.py check                 without Studio: overlaps, ways, water, slopes
  python tools/hollow4/layout.py clear                 all groups away

Yaw 0 keeps the dip of the beds: slate models are never turned by more than a few degrees.
"""

import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
import land  # noqa: E402

sys.modules["relief"] = land  # the tools below read the land of this place
spec = importlib.util.spec_from_file_location("dunes_layout", Path(__file__).resolve().parents[1] / "dunes4" / "layout.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.GROUPS.clear()
put, spread, group, ground, slope, over, read, taken, KEEP, R, RNG = base.put, base.spread, base.group, base.ground, base.slope, base.over, base.read, base.taken, base.KEEP, base.R, base.RNG
AT = (0, 0, 3000)
way = lambda x, z: read(R["way"], x, z)
_grounds = [(one["low"], one["high"], np.array(one["outline"])) for one in json.loads((Path(__file__).resolve().parents[2] / "world" / "hollow_grounds.json").read_text()) if one["habitat"] != "cave"]


def bare(x, z) -> bool:
    """Outside the catch grounds: in them grows the cover of Logic/Cover."""
    for _, _, line in _grounds:
        a, b = line, np.roll(line, -1, 0)
        cross = (a[:, 1] > z) != (b[:, 1] > z)
        if (cross & (x < (b[:, 0] - a[:, 0]) * (z - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-9) + a[:, 0])).sum() % 2:
            return False
    return True


dry = lambda x, z: over(x, z) > 0.8 and read(R["edge"], x, z) < -9


@group("sisters")
def sisters() -> None:
    for name, x, z, keep in (("gh_sister_a", 1, -23, 15), ("gh_sister_b", -25, -18, 11), ("gh_sister_c", 25, -18, 11)):
        put(name, x, z, 0, foot=6, sink=1.0, keep=keep, mirror=land.POOL, glow=["c", 44, 0.35, 8])


def lamps(*places) -> None:
    """Lantern posts stand beside the way, their arm hangs over it."""
    for x, z in places:
        best = None
        for dx in np.arange(-9, 9.1, 0.75):
            for dz in np.arange(-9, 9.1, 0.75):
                a, b = x + dx, z + dz
                if 1.0 < way(a, b) < 2.6 and dry(a, b) and slope(a, b) < 0.5 and not taken(a, b, 1.5):
                    far = np.hypot(dx, dz)
                    if best is None or far < best[0]:
                        best = far, a, b
        if best:
            _, a, b = best
            gx, gz = way(a + 3, b) - way(a - 3, b), way(a, b + 3) - way(a, b - 3)
            put("gh_lamp", a, b, np.degrees(np.arctan2(gx, gz)), 1.0, foot=1, keep=2, light=[24, 1.5])


@group("camp")
def camp() -> None:
    """Slate Camp, first part: two tents look at the water, the grinder's bench stands between them, lanterns show the way."""
    put("gh_tent", 15, 109, 12, 1.0, foot=5, sink=0.1, keep=9, light=[22, 1.8])
    put("gh_tent", 30, 103, -14, 1.0, foot=5, sink=0.1, keep=9, light=[22, 1.8])
    put("gh_grinder", 23, 117, 170, 1.0, foot=2, keep=5)
    lamps((4, 99), (-27, 92), (-52, 72), (-66, 42), (38, 76), (60, 58), (-22, 126))
    for x, z, yaw, s in ((74, 22, 300, 1.3), (70, 72, 250, 1.1)):  # violet on the eastern shore too
        put("gh_violet_b", x, z, yaw, s, foot=3, sink=1, keep=6, **(dict(glow=["v", 26, 0.8, 6]) if s > 1.2 else {}))


@group("shell")
def shell() -> None:
    """Broken slate faces on the inner wall of the geode, in two rows; the upper row hangs out over the lower one."""
    for points in land.SHELL:
        line = land.curve(points, step=1.0)
        far = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:])])])
        for row, lift in ((0, 0), (1, 25), (2, 46)):
            start = 9 + 11 * (row % 2)
            for s in np.arange(start - 3 + (16 if line[0][1] > 130 else 0), far[-1] - 4, 18):  # the camp stays in sight from the arrival
                i = int(np.argmin(np.abs(far - s)))
                x, z, top = line[i]
                a, b = line[max(i - 4, 0)], line[min(i + 4, len(line) - 1)]
                nx, nz = b[1] - a[1], -(b[0] - a[0])
                if nx * (2 - x) + nz * (32 - z) < 0:
                    nx, nz = -nx, -nz
                long = np.hypot(nx, nz)
                nx, nz = nx / long, nz / long
                side = ("e" if nx > 0 else "w") if abs(nx) > abs(nz) else ("s" if nz > 0 else "n")
                floor = read(R["floor0"], x + nx * 12, z + nz * 12)
                if lift > top - floor - 16 or lift < 25 and np.hypot(x + 88, z - 26) < 27:  # the way into the Glow Cave
                    continue
                inward = -(9 - 20 * float(land.smooth(4, 62, lift + 12)) ** 1.25) * min(1, 0.2 + min(s, far[-1] - s) / 22) - 3.5
                put(f"gh_slate_wall_{side}", x + nx * inward, z + nz * inward, RNG.uniform(-7, 7), RNG.uniform(0.86, 1.1), y=floor + lift - 1.5, keep=6 if row == 0 else None)

    # the broken ends of the wall: what one sees on arrival, and the cliff on both sides of the fall
    for side, x, z, lift, s in (("s", -76, 126, 0, 1.0), ("s", -90, 121, 24, 1.1), ("w", 22, 158, 24, 1.0), ("w", -13, 153, 0, 0.42), ("w", -11, 153, 12, 0.5), ("w", -8, 153, 25, 0.5), ("n", 88, 96, 0, 0.8), ("n", 86, 96, 20, 0.9), ("s", 74, -40, 30, 1.0), ("s", 25, -66, 30, 1.0)):
        put(f"gh_slate_wall_{side}", x, z, RNG.uniform(-6, 6), s, y=read(R["floor0"], x, z) * (1 if z > 0 else 0) + (0 if z > 0 else 9) + lift - 1.5)

    # bare terrain one stands close to: both sides of the arrival, the corner into the grove, the rocks right of the fall. Found with level rays
    for side, x, z, y, s in (("w", -12.5, 143, 11, 0.5), ("w", -8.5, 144, 25, 0.6), ("n", -1, 137, 12, 0.5), ("n", 1, 138.5, 26, 0.5), ("s", -4, 154.5, 12, 0.55), ("s", 0, 153, 26, 0.6), ("e", -52.5, 127, 11, 0.5), ("e", -54, 126, 25, 0.6), ("s", -58, 132.5, 10, 0.55),
                             ("s", -60, 130, 25, 0.6), ("w", -95, 57, 12, 0.5), ("w", -92, 60, 25, 0.6), ("w", -87, 22, 24, 0.55), ("s", -118, 13.5, 11, 0.5), ("s", 90, -34, 21, 0.55), ("w", 104.5, -23, 21, 0.55), ("s", 107, -13, 10, 0.5), ("s", 97, -45, 34, 0.7)):
        put(f"gh_slate_wall_{side}", x, z, RNG.uniform(-6, 6), s, y=y)


@group("sample")
def sample() -> None:
    # the rock on both sides of the fall, and the block the water jumps from
    for side, x, z, y, s in (("s", 47, -38, 24, 0.72), ("s", 77, -25, 18, 0.76), ("s", 84, -28, 4, 0.7)):
        put(f"gh_slate_wall_{side}", x, z, 0, s, y=y)
    put("gh_slate_a", 57, -17.5, 4, 0.78, y=38.6)
    put("gh_slate_b", 47, -5, 0, 0.9, sink=0.6, keep=5)
    put("gh_slate_b", 70, -2, 0, 0.7, sink=0.6, keep=4)
    # violet: the old crystals that lean out of the foot of the western wall
    put("gh_violet_a", -66, 1, 62, 1.75, foot=4, sink=1.5, keep=10, glow=["v", 34, 0.9, 7])
    put("gh_violet_b", -60, -20, 50, 1.9, foot=3, sink=1, keep=7)
    put("gh_violet_a", 27, -62, -20, 1.6, foot=4, sink=1.5, keep=9, glow=["v", 30, 0.8, 7])
    put("gh_slate_a", -73, 18, 0, 0.8, foot=3, sink=1, keep=7)
    # cyan: in the cracks at the foot of the Sisters and along the shore
    put("gh_cyan_a", -36, -6, 0, 1.0, foot=2, keep=5, glow=["c", 16, 0.5, 2])
    put("gh_cyan_a", 48, 54, 150, 0.9, foot=2, keep=5)
    for x, z, yaw, s in ((-44, 66, 0, 1.0), (-38, 70, 90, 0.7), (24, 74, 20, 0.9)):
        put("gh_cyan_b", x, z, yaw, s, foot=1, keep=3)
    for x, z, yaw in ((-50, 62, 10), (20, 77, 200), (44, 60, 80), (-34, 74, 140)):
        if way(x, z) > 1:
            put("gh_cyan_c", x, z, yaw, 1.0, foot=0.5, keep=2)
    # mushrooms: damp ground north-west of the camp, beside the way to the grove
    put("gh_cap_a", -69, 70, 20, 1.0, foot=3, keep=8, glow=["g", 30, 0.6, 22])
    put("gh_cap_b", -61, 88, 120, 1.05, foot=2, keep=5, glow=["g", 18, 0.5, 12])
    put("gh_cap_b", -72, 90, 250, 0.85, foot=2, keep=5)
    for x, z, yaw, s in ((-61, 73, 0, 1.0), (-69, 78, 90, 0.8), (-72, 58, 200, 1.1)):
        put("gh_cap_c", x, z, yaw, s, foot=1, keep=3)
    for x, z in ((-64, 66), (-66, 71), (-56, 80)):
        put("gh_cap_d", x, z, RNG.uniform(0, 360), 1.0, foot=0.5, keep=1)
    spread(["gh_slate_scree"], 3, (-70, 18, -46, 34), 9, lambda x, z: dry(x, z) and slope(x, z) < 0.6, (0.7, 0.9), 15, lie=True, way=5, keep=4)
    spread(["gh_slate_b"], 4, (40, -40, 74, 60), 14, lambda x, z: dry(x, z) and slope(x, z) < 0.6, (0.6, 0.9), 12, sink=0.8, way=6, keep=5)


def border(ways, step, test, shift=3.2) -> None:
    """The edge of a way: now a lantern, now a low crystal or a small block of slate, every 25 to 35 studs, changing sides."""
    for n, name in enumerate(ways):
        width, points = land.WAYS[name]
        line = np.array(points)
        far = np.concatenate([[0], np.cumsum(np.hypot(*(line[1:] - line[:-1])[:, :2].T))])
        for i, s in enumerate(np.arange(step * 0.6, far[-1] - 8, step)):
            k = int(np.argmin(np.abs(far - s)))
            a, b = line[max(k - 3, 0)], line[min(k + 3, len(line) - 1)]
            nx, nz = -(b[1] - a[1]), b[0] - a[0]
            long = np.hypot(nx, nz) or 1
            for side in ((1, -1) if i % 2 else (-1, 1)):
                x, z = line[k][0] + side * nx / long * (width / 2 + shift), line[k][1] + side * nz / long * (width / 2 + shift)
                if test(x, z) and way(x, z) > 1.2 and not taken(x, z, 2.5) and dry(x, z) and slope(x, z) < 0.9:
                    kind = (i + n) % 3
                    if kind == 0:
                        gx, gz = way(x + 3, z) - way(x - 3, z), way(x, z + 3) - way(x, z - 3)
                        put("gh_lamp", x, z, np.degrees(np.arctan2(gx, gz)), 1.0, foot=1, keep=2, light=[24, 1.5])
                    elif kind == 1:
                        put(("gh_cyan_c", "gh_cyan_b")[i % 2], x, z, RNG.uniform(0, 360), RNG.uniform(0.8, 1.15), foot=1, keep=2.5)
                    else:
                        put("gh_slate_b", x, z, RNG.uniform(-10, 10), RNG.uniform(0.45, 0.6), sink=0.5, foot=1.5, keep=3)
                    break


@group("grove")
def grove() -> None:
    """Lantern Grove: everything stands around Old Lumen; small mushrooms under it, tall ones where the slope keeps the damp."""
    put("gh_lumen", -138, 14, 0, 1.0, foot=7, sink=1.2, keep=19, glow=["g", 60, 0.9, 58])
    for x, z, yaw, s, glow in ((-112, 30, 40, 0.95, 1), (-178, 30, 200, 1.1, 1), (-170, 62, 100, 0.85, 1), (-176, -44, 300, 0.9, 0)):
        put("gh_cap_a", x, z, yaw, s, foot=3, sink=0.5, keep=8, **(dict(glow=["g", 30, 0.6, 22]) if glow else {}))
    damp = lambda x, z: dry(x, z) and slope(x, z) < 0.7 and read(R["grove"], x, z) < 1.25
    spread(["gh_cap_b"], 9, (-186, -50, -98, 76), 15, damp, (0.7, 1.15), 180, sink=0.3, way=3, keep=5, room=3)
    spread(["gh_cap_c"], 14, (-186, -50, -98, 76), 8, damp, (0.7, 1.3), 180, sink=0.2, way=1.5, keep=2.5, room=1.5)
    spread(["gh_cap_d"], 16, (-186, -50, -98, 76), 6, lambda x, z: damp(x, z) and bare(x, z), (0.8, 1.4), 180, way=1, keep=1, room=0.6)
    spread(["gh_fern_a", "gh_fern_b"], 30, (-188, -52, -96, 80), 6, lambda x, z: damp(x, z) and bare(x, z), (0.85, 1.4), 180, way=1.5, keep=1.5, room=0.5)
    put("gh_shelter", -148, 68, 180, 1.0, foot=6, sink=0.2, keep=9, light=[22, 1.5])
    put("gh_shelter", -176, -14, -90, 0.92, foot=6, sink=0.2, keep=9, light=[22, 1.5])
    border(["grove"], 27, lambda x, z: True)


@group("rim")
def rim() -> None:
    """Broken Rim: bare slate in the wind; the crystal that broke the Crown in two still stands in the gap."""
    put("gh_split_crown", 76, -177, 0, 1.0, foot=10, sink=2.0, keep=24, glow=["v", 40, 0.7, 20])
    put("gh_telescope", 93, -189, 205, 1.0, foot=2, keep=5)
    for x, z, yaw in ((150, -123, 180), (-70, -129, 180), (34, -161, 180)):
        put("gh_shelter", x, z, yaw, 1.0, foot=5, sink=0.2, keep=9, light=[22, 1.5])
    for x, z, yaw, s in ((58, -134, 160, 1.2), (128, -152, 220, 1.3), (-40, -134, 20, 1.1), (164, -84, 250, 1.2)):  # violet: old crystals at the rim
        put("gh_violet_b", x, z, yaw, s, foot=3, sink=1, keep=6)
    put("gh_violet_a", 131, -177, 90, 1.1, foot=3, sink=1.5, keep=8, glow=["v", 30, 0.8, 7])
    high = lambda x, z: dry(x, z) and slope(x, z) < 0.9 and ground(x, z) > 28
    spread(["gh_slate_a"], 9, (-150, -190, 180, -60), 34, high, (0.7, 1.15), 9, sink=1.2, way=7, keep=10, room=6)
    spread(["gh_slate_b"], 16, (-150, -190, 180, -40), 20, high, (0.7, 1.2), 12, sink=0.8, way=3, keep=5, room=3)
    border(["climb", "rim", "down", "lip"], 31, lambda x, z: True)


@group("cut")
def cut() -> None:
    """Deep Cut: The Lode from wall to wall, the walkway over it; mine with headframe, track on the floor, air shaft half-way down the gas."""
    put("gh_lode", 135, 44, 7.35, 1.0, y=10.3, glow=["c", 50, 1.0, -8])
    put("gh_lode_walk", 135, 44, 7.35, 1.0, y=10.35, keep=3)
    put("gh_headframe", 102, 64, 0, 1.0, y=10.0, keep=9, light=[24, 1.6])
    put("gh_vent", 144, 85, 90, 1.0, foot=5, sink=-0.1, keep=8, light=[24, 1.6])
    put("gh_shelter", 181, 40, 90, 0.9, foot=5, sink=0.2, keep=8, light=[22, 1.5])
    for x, z, yaw, s in ((159, -4, 30, 1.3), (128, 22, 200, 1.1), (150, 66, 80, 1.4), (122, 74, 10, 1.0), (168, 120, 150, 1.5), (146, 132, 60, 1.1)):
        put("gh_cyan_a", x, z, yaw, s, foot=2, sink=0.6, keep=5, **(dict(glow=["c", 20, 0.7, 4]) if s > 1.25 else {}))
    deep = lambda x, z: dry(x, z) and slope(x, z) < 0.9 and ground(x, z) < 6
    spread(["gh_slate_b", "gh_slate_scree"], 12, (100, -60, 190, 170), 15, deep, (0.6, 1.0), 12, sink=0.6, way=1.5, keep=5, room=2.5)
    border(["cut"], 24, lambda x, z: True, 2.4)
    border(["lode", "back"], 26, lambda x, z: not 104 < x < 166)


@group("pad")
def pad() -> None:
    """Landing stand in the gap of the shell, the trader's stall where the way comes into the camp, crates between them."""
    put("dn_pad", -46, 156, 0, 1.0, y=10.9, keep=27, tint=[150, 158, 186])
    put("market_stall_b", -27, 117, 228, 1.0, foot=3, sink=0.1, keep=8, tint=[186, 196, 214])
    for name, x, z, yaw, s in (("crate_case", -33.5, 121, 30, 1), ("crate_frame", -69, 146, 75, 1), ("cable_reel", -72, 158, 20, 0.9), ("fuel_drum", -66, 168, 0, 1), ("fuel_drum", -63.6, 169.5, 40, 1), ("solar_panel", 42, 122, 200, 1)):
        put(name, x, z, yaw, s, foot=1, keep=3)
    lamps((-33, 128), (-12, 134))


def roof(cave, dx, dz) -> float:
    """Height of the ceiling of a cave, dx and dz studs from its middle."""
    x, y, z, rx, ry, rz = land.CAVES[cave]["balls"][0]
    return y + ry * np.sqrt(max(1 - (dx / rx) ** 2 - (dz / rz) ** 2, 0.05)) + 0.6


@group("caves")
def caves() -> None:
    """Each cave has one light of its own: threads from the ceiling, crossed beams, hanging crystals, and one without any."""
    def hang(cave, name, dx, dz, yaw, s, deep=1.2, **more):
        x, z = land.CAVES[cave]["balls"][0][0], land.CAVES[cave]["balls"][0][2]
        put(name, x + dx, z + dz, yaw, s, y=roof(cave, dx, dz) + deep, tip=180 if name.startswith("gh_") else 0, inside=True, **more)

    def stand(cave, name, dx, dz, yaw, s, **more):
        x, z = land.CAVES[cave]["balls"][0][0], land.CAVES[cave]["balls"][0][2]
        put(name, x + dx, z + dz, yaw, s, y=land.CAVES[cave]["floor"] - 0.5, inside=True, **more)

    for i in range(30):  # Glow Cave: the ceiling hangs full of threads, like the sky outside
        a, far = i * 2.4, math.sqrt((i + 0.5) / 30)
        light = dict(glow=["c", 20, 1.1, -6]) if i in (4, 13, 20, 27) else {}
        hang("glow_cave", "grotto_threads", math.cos(a) * far * 20, math.sin(a) * far * 16, i * 40, 0.8 + 0.5 * ((i * 7) % 5) / 4, 0.6, tint=[120, 236, 226], **light)
    for dx, dz, name, s in ((-17, 8, "gh_cap_c", 1.1), (-14, 12, "gh_cap_d", 1.2), (8, -15, "gh_cap_c", 0.9), (-20, -4, "gh_moss", 1.2), (14, 12, "gh_moss", 1.3), (-4, 17, "gh_cap_d", 1.3), (17, -8, "gh_slate_b", 0.6)):
        stand("glow_cave", name, dx, dz, dx * 20, s)
    # blocks along its wall and dripstones from the ceiling; the trodden way through the middle is pale
    for a, far, name, s in ((0.35, 1.0, "gh_slate_b", 1.0), (1.15, 0.98, "gh_slate_a", 0.55), (2.1, 1.0, "gh_slate_b", 1.15), (2.75, 1.02, "gh_slate_a", 0.6), (3.5, 1.0, "gh_slate_b", 1.0), (4.3, 1.0, "gh_slate_a", 0.6), (5.1, 1.0, "gh_slate_b", 1.1)):
        stand("glow_cave", name, math.cos(a) * far * 23, math.sin(a) * far * 19, 8 * math.sin(a * 5), s)
    for dx, dz, s in ((-15, -9, 0.55), (-18, 3, 0.7), (-9, 14, 0.6), (11, 11, 0.5), (4, -15, 0.65)):
        hang("glow_cave", "gh_cyan_a", dx, dz, dx * 31, s, 1.5, pale=True)
    for dx, dz, yaw, tip, roll, s in ((-9, -6, 20, 62, 0, 1.5), (10, -4, 160, 55, 20, 1.6), (0, 9, 250, 70, -15, 1.3), (-11, 7, 300, 48, 10, 1.2)):  # Gem Mine: beams from wall to wall
        put("gh_cyan_a", 98 + dx, 62 + dz, yaw, s, y=-23.5, tip=tip * 0.4, roll=roll, inside=True, **(dict(glow=["c", 26, 1.2, 5]) if s > 1.25 else {}))
    for dx, dz, yaw, s in ((-7, 2, 0, 1.1), (9, 7, 90, 0.9), (-3, -9, 200, 1.0)):
        hang("gem_mine", "gh_cyan_b", dx, dz, yaw, s)
    put("track_cart", 109, 58, 65, 1.0, y=-22.6, inside=True)
    for dx, dz, yaw, s in ((-8, -2, 0, 1.2), (6, 4, 130, 1.5), (1, -8, 60, 1.0), (10, -5, 220, 0.9), (-4, 7, 300, 1.1)):  # Echo Chamber: everything hangs, the floor is free
        hang("echo", "gh_cyan_b", dx, dz, yaw, s, **(dict(glow=["c", 24, 1.0, -7]) if s > 1.15 else {}))
    for dx, dz, yaw, s in ((-12, -6, 0, 1.2), (-8, 8, 120, 1.0), (4, -10, 50, 1.1), (9, 9, 200, 0.9)):  # The Pale Hollow: dead crystals, a last light on the floor
        stand("pale", "gh_cyan_a", dx, dz, yaw, s, pale=True)
    stand("pale", "gh_cyan_c", -14, 3, 0, 1.2, glow=["c", 18, 0.7, 3])
    put("gh_lamp", 112, 110.5, 120, 1.0, y=-37.8, light=[24, 1.2], inside=True)


@group("mouths")
def mouths() -> None:
    """A thick frame of slate around every cave mouth (docs/STIL.md): front towards the one who comes."""
    for x, y, z, yaw, s in ((-91, 2.0, 25, 166, 1.05), (58.5, 7.6, -21, 180, 0.9), (122, -22.8, 51.6, -66, 1.0), (126, -37.4, 104.6, -66, 1.0)):
        put("gh_mouth", x, z, yaw, s, y=y, keep=9)


PLACE = """
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local facts = require(game.ServerStorage.StarPalsWorld.ModelFacts:Clone())
local CollectionService = game:GetService("CollectionService")
local world, M, rgb = workspace.World.glimmer_hollow, Enum.Material, Color3.fromRGB
local all = world.Quarters
local BODY = M.SmoothPlastic
local MURK, GLOW = "rbxassetid://139663004592355", "rbxassetid://135632642025851" -- PaintIds SP_CrystalMurk, SP_CrystalGlow
local function crystal(part: BasePart, violet: boolean, strong: number) -- cloudy inside, shining cracks and edges
	local skin = Instance.new("SurfaceAppearance")
	skin.ColorMapContent, skin.EmissiveMaskContent = Content.fromUri(MURK), Content.fromUri(GLOW)
	skin.Color = if violet then rgb(178, 146, 236) else rgb(122, 214, 228)
	skin.EmissiveTint = if violet then rgb(206, 172, 255) else rgb(140, 250, 242)
	skin.EmissiveStrength = strong
	skin:SetAttribute("Day", strong * 0.75) skin:SetAttribute("Night", strong * 1.7)
	CollectionService:AddTag(skin, "SP_NightGlow")
	skin.Parent = part
end
local LOOK = { -- material, transparency, colour by day, colour by night
	_core = { M.Neon, 0, rgb(150, 156, 160), rgb(205, 212, 215) },
	_body = { BODY, 0 },
	_rock = { M.Slate, 0 },
	_lamp = { M.Neon, 0, rgb(225, 205, 180), rgb(255, 226, 196) },
	_gills = { M.Neon, 0, rgb(120, 150, 150), rgb(185, 215, 210) },
}
local missing, count = {}, 0
local FAR = 7000 -- counts on over the calls; the other places stay far below
for _, one in CollectionService:GetTagged("SP_Far") do if one:IsDescendantOf(all) then FAR = math.max(FAR, one:GetAttribute("FarId")) end end
for _, row in game.HttpService:JSONDecode([==[%s]==]) do
	local folder, about = all[row.g], facts[row.n]
	local boxes = about and #about.colliders > 0
	local at = CFrame.new(row.p[1], row.p[2], 3000 + row.p[3])
	if row.up then
		local up = Vector3.new(row.up[1], row.up[2], row.up[3])
		at = CFrame.fromMatrix(at.Position, up:Cross(Vector3.zAxis).Unit, up)
	end
	at *= CFrame.Angles(0, math.rad(row.yaw), 0) * CFrame.Angles(math.rad(row.tip or 0), 0, math.rad(row.roll or 0))
	local pieces = {}
	for _, piece in { "", "_rock", "_core", "_body", "_lamp", "_gills", "_wood", "_leaves", "_metal", "_fabric", "_glow", "_flesh", "_timber", "_stone" } do
		if Models.has(row.n .. piece) then table.insert(pieces, piece) end
	end
	if #pieces == 0 then missing[row.n] = true continue end
	local holder = folder
	local far = Models.has(row.n .. "_far")
	if #pieces > 1 or boxes or far then
		holder = Instance.new("Model")
		holder.Name = row.n
		holder.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
		holder.Parent = folder
	end
	local biggest
	for _, piece in pieces do
		local look = LOOK[piece]
		local hard = row.n ~= "gh_cap_d" and not boxes and (piece == "" or piece == "_rock" or piece == "_wood" or piece == "_metal" or piece == "_body") and not row.soft
		local source = Models.original(row.n .. piece)
		local plain = row.n:find("shards") or row.n == "gh_cap_d" or row.n == "gh_moss" or row.n == "gh_reed" -- small: a shadow costs as much as the thing itself
		local part = Models.put(holder, row.n .. piece, at, row.s, { solid = hard, shadow = piece ~= "_core" and piece ~= "_lamp" and piece ~= "_gills" and row.g ~= "shell" and row.g ~= "caves" and not plain })
		part.Material = if look then look[1] else source.Material
		if look then
			part.Transparency = look[2]
			if look[3] then
				part.Color = look[3]
				part:SetAttribute("Day", look[3])
				part:SetAttribute("Night", look[4])
				CollectionService:AddTag(part, "SP_NightGlow")
			end
		end
		if piece == "_body" and not row.n:find("shards") then
			crystal(part, (row.n:find("violet") or row.n:find("crown")) ~= nil, row.shine or 1.7)
		end
		if row.tint and piece ~= "_metal" and piece ~= "_lamp" then part.Color = rgb(row.tint[1], row.tint[2], row.tint[3]) end
		if row.pale and part:FindFirstChildOfClass("SurfaceAppearance") then -- dead crystal: no colour, no light
			local skin = part:FindFirstChildOfClass("SurfaceAppearance")
			skin.Color, skin.EmissiveStrength = rgb(176, 180, 184), 0
			CollectionService:RemoveTag(skin, "SP_NightGlow")
		end
		if piece == "_glow" and row.tint then part.Material = M.Neon end
		if row.mirror and piece ~= "_rock" then
			local twin = part:Clone()
			local p = at.Position
			local low = CFrame.new(p.X, 2 * row.mirror - p.Y, p.Z) * CFrame.Angles(math.pi, 0, 0) * at.Rotation
			twin.Name = row.n .. "_mirror"
			twin.CanCollide, twin.CanQuery, twin.CanTouch, twin.CastShadow = false, false, false, false
			twin.CFrame = low * at:ToObjectSpace(part.CFrame)
			twin.Parent = folder
		end
		if piece == "_lamp" and row.light then
			local lamp = Instance.new("PointLight")
			lamp.Color, lamp.Range, lamp.Shadows = rgb(255, 184, 108), row.light[1], false
			lamp:SetAttribute("Day", row.light[2] * 0.7) lamp:SetAttribute("Night", row.light[2]) CollectionService:AddTag(lamp, "SP_NightGlow")
			lamp.Brightness = row.light[2]
			lamp.Parent = part
		end
		if not biggest or part.Size.Magnitude > biggest.Size.Magnitude then biggest = part end
		count += 1
	end
	if row.glow then -- soft light of a crystal or a cap on the ground around it: colour, range, brightness, studs above the foot
		local carrier = Instance.new("Attachment")
		carrier.Parent = biggest
		carrier.WorldPosition = at.Position + Vector3.yAxis * (row.glow[4] or 4)
		local lamp = Instance.new("PointLight")
		lamp.Color, lamp.Range, lamp.Shadows = (if row.glow[1] == "v" then rgb(168, 120, 230) elseif row.glow[1] == "g" then rgb(120, 220, 200) else rgb(96, 204, 224)), row.glow[2], false
		lamp:SetAttribute("Day", row.glow[3] * 0.6) lamp:SetAttribute("Night", row.glow[3]) CollectionService:AddTag(lamp, "SP_NightGlow")
		lamp.Brightness = row.glow[3]
		lamp.Parent = carrier
	end
	if boxes then
		for _, box in about.colliders do
			local part = Instance.new("Part")
			part.Name = if box.walk then "Walk" else "Solid"
			part.Anchored, part.CanTouch, part.CastShadow, part.Transparency = true, false, false, 1
			part.Size = Vector3.new(box.size[1], box.size[2], box.size[3]) * row.s
			local turn = box.turn or { box.tilt or 0, box.yaw or 0, 0 }
			part.CFrame = at * CFrame.new(Vector3.new(box.at[1], box.at[2], box.at[3]) * row.s) * CFrame.fromOrientation(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
			part.Parent = holder
			if box.walk then CollectionService:AddTag(part, "SP_Ground") end
		end
	end
	if far then -- light copy that stands in from 65 studs on, counted from its edge (DistanceController)
		FAR += 1
		holder:SetAttribute("FarId", FAR)
		CollectionService:AddTag(holder, "SP_Near")
		local coarse = Instance.new("Model")
		coarse.Name, coarse.ModelStreamingMode = row.n, Enum.ModelStreamingMode.Persistent
		coarse:SetAttribute("FarId", FAR) coarse:SetAttribute("From", 65)
		local part = Models.put(coarse, row.n .. "_far", at, row.s, { material = M.Slate, shadow = false })
		part.LocalTransparencyModifier = 1
		CollectionService:AddTag(coarse, "SP_Far")
		coarse.Parent = folder
	end
	if holder ~= folder then
		holder.PrimaryPart = biggest
		biggest.PivotOffset = biggest.CFrame:ToObjectSpace(at)
	end
end
local names = {} for name in missing do table.insert(names, name) end
return count .. " parts, missing: " .. table.concat(names, " ")
"""

def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    what, names = sys.argv[1], sys.argv[2:]
    if what == "check":
        base.check(base.plan(names))
        return
    from build_world import model_facts
    from sync import ROOT, Studio, push, read
    studio = Studio()
    empty = base.EMPTY.replace("pompom_dunes", "glimmer_hollow")
    try:
        if what == "clear":
            print(studio.run(empty % (" ".join(names or base.GROUPS), "false")))
            return
        rows = base.plan(names)
        # the boxes of the models come from world/anchors: always the newest ones, or a model is solid as one big block
        push(studio, [{"path": ["ServerStorage", "StarPalsWorld", name], "class": "ModuleScript", "source": model_facts() if name == "ModelFacts" else read(ROOT / "world" / f"{name}.luau")} for name in ("Models", "ModelFacts")], [])
        print(studio.run(empty % (" ".join(names or base.GROUPS), "true")))
        for start in range(0, len(rows), 60):
            print(studio.run(PLACE % json.dumps(rows[start:start + 60])))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
