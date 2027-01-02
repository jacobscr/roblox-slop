"""Pink Dunes: where everything stands. Heights come from relief.py, so nothing floats; nothing stands on a way.

  python tools/dunes4/layout.py place [group ...]     builds World.pompom_dunes.Quarters.<group> again (models from ServerStorage.StarPalsModels)
  python tools/dunes4/layout.py check                 without Studio: overlaps, ways, water, slopes
  python tools/dunes4/layout.py clear                 all groups away

Groups: village, canyon, dune, flats, grove, wild (wild fills what the others leave free, so it always comes last).
Yaw 0 keeps the wind: plants lean and sand lies to the east. Front of a model is -Z: yaw 90 looks west, -90 east, 180 south.
"""

import json
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import relief  # noqa: E402
from relief import HALF, VOXEL, WAYS  # noqa: E402

AT = (3000, 0, 0)
R = relief.build()
ROWS: list = []
KEEP: list = []  # x, z, radius: taken
GROUP = ["village"]
RNG = random.Random(11)
GROUPS: dict = {}
SIZES: dict = {}
ROOT = Path(__file__).resolve().parents[2]
ROCKS = R["rock"] > 0
WATER = np.maximum(R["water"], -50)


def read(grid, x, z) -> float:
    a, b = (x + HALF) / VOXEL - 0.5, (z + HALF) / VOXEL - 0.5
    i, k = int(np.clip(np.floor(a), 0, relief.N - 2)), int(np.clip(np.floor(b), 0, relief.N - 2))
    s, t = a - i, b - k
    return float((grid[i, k] * (1 - s) + grid[i + 1, k] * s) * (1 - t) + (grid[i, k + 1] * (1 - s) + grid[i + 1, k + 1] * s) * t)


SOFT, ROCK, BASALT = R["soft"].astype(float), ROCKS.astype(float), (R["rock"] == 2).astype(float)
ground = lambda x, z: read(R["h"], x, z)
slope = lambda x, z: read(R["slope"], x, z)
soft = lambda x, z: read(SOFT, x, z)
over = lambda x, z: ground(x, z) - read(WATER, x, z)  # studs above the water
dry = lambda x, z: over(x, z) > 0.8 and read(R["edge"], x, z) < -9
sand = lambda x, z: dry(x, z) and read(ROCK, x, z) < 0.1


def low(x, z, r) -> float:
    return min(ground(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 6.283, 9)) if r else ground(x, z)


def put(name, x, z, yaw=0.0, scale=1.0, foot=0.0, lie=False, sink=0.0, y=None, keep=None, **more) -> None:
    """foot = radius that must touch the ground; lie = tilts with the slope; keep = radius nothing else may enter."""
    row = dict(g=GROUP[0], n=name, p=[x, (low(x, z, foot) if y is None else y) - sink, z], yaw=round(yaw, 1), s=round(scale, 3), **more)
    if lie:
        gx, gz = (ground(x + 3, z) - ground(x - 3, z)) / 6, (ground(x, z + 3) - ground(x, z - 3)) / 6
        up = np.array([-gx, 1, -gz])
        row["up"] = (up / np.linalg.norm(up)).round(4).tolist()
        row["p"][1] = ground(x, z) - sink
    row["p"] = [round(float(v), 2) for v in row["p"]]
    ROWS.append(row)
    if keep:
        KEEP.append((x, z, keep))


def group(name):
    def take(fn):
        GROUPS[name] = fn
        return fn
    return take


def shore(angle, out) -> tuple:
    """A place `out` studs behind the waterline of the oasis, seen from its middle."""
    a = np.radians(angle)
    r = 4.0
    while ground(14 + np.cos(a) * r, 16 + np.sin(a) * r) < relief.OASIS + 0.2 and r < 60:
        r += 0.5
    return 14 + np.cos(a) * (r + out), 16 + np.sin(a) * (r + out)


def face(z, x0, x1) -> float:
    """x of the steepest step on this line, looking west to east."""
    xs = np.arange(x0, x1, 1.0)
    return float(xs[int(np.argmax([ground(x + 4, z) - ground(x - 4, z) for x in xs]))])


def even(x, z, r=6, much=0.4) -> bool:
    """Flat patches only where the land is flat or an even slope, else their corners stand out."""
    ring = [ground(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]]
    return max(abs((ring[i] + ring[i + 4]) / 2 - ground(x, z)) for i in range(4)) < much


def taken(x, z, r) -> bool:
    return any(np.hypot(x - a, z - b) < r + c for a, b, c in KEEP)


def spread(names, count, box, apart, test, scale=(0.85, 1.15), turn=25, lie=False, sink=0.0, way=3, keep=None, room=2) -> None:
    """Scatters inside a box where `test` allows it; never on ways, never in something that stands."""
    done: list = []
    for _ in range(count * 60):
        if len(done) == count:
            break
        x, z = RNG.uniform(box[0], box[2]), RNG.uniform(box[1], box[3])
        if read(R["way"], x, z) < way or taken(x, z, room) or not test(x, z) or any(np.hypot(x - a, z - b) < apart for a, b in done):
            continue
        done.append((x, z))
        put(RNG.choice(names), x, z, RNG.uniform(-turn, turn), RNG.uniform(*scale), lie=lie, sink=sink)
    if keep:
        KEEP.extend((x, z, keep) for x, z in done)
    print(f"  {names[0]}: {len(done)} of {count}")


def lamps(*places) -> None:
    """Lanterns stand beside the way, at the nearest free spot."""
    for x, z in places:
        best = None
        for dx in np.arange(-9, 9.1, 0.75):
            for dz in np.arange(-9, 9.1, 0.75):
                a, b = x + dx, z + dz
                if 1.4 < read(R["way"], a, b) < 3.5 and dry(a, b) and slope(a, b) < 0.5 and not taken(a, b, 1.5):
                    far = np.hypot(dx, dz)
                    if best is None or far < best[0]:
                        best = far, a, b
        if best:
            put("dn_lantern", best[1], best[2], 0, 1.0, foot=1, keep=2)
        else:
            print("  no place for a lamp near", x, z)


# ---------------------------------------------------------------------------------------------------- the quarters
@group("village")
def village() -> None:
    KEEP.extend([(-18, 36, 12), (-4, 46, 5), (12, 45, 12), (-44, 8, 6), (10, -14, 9), (20, -9, 8), (64, 25, 6), (60, 14, 5), (76, 47, 6), (6, 62, 7), (30, -68, 30)])
    for part in ("low", "mid", "high"):
        put(f"wind_ring_{part}", 30, -68, y=12.6)
    for x, z, yaw in ((6, -56, 40), (54, -60, 200), (44, -46.5, 130)):
        put("basalt_scree", x, z, yaw, 1.1, lie=True, sink=0.3)
    # The dark reef between the way and the oasis: the sand comes from the west and lies behind it
    put("basalt_columns", 10, -14, -12, 1.05, foot=4)
    put("basalt_broken", 21, -10, 25, 1.0, foot=3)
    put("basalt_slab", 1, -11, -18, 0.9, foot=2, keep=3)
    put("basalt_scree", 15, -6, 70, 0.7, lie=True, sink=0.2)
    put("sand_drift", 22, -15, -4, 1.0, lie=True, sink=0.1)
    # Badlands: wall pieces where the land itself steps up
    for z, name, scale, back in ((-22, "sand_wall_low", 1.0, 2), (-4, "sand_wall", 0.72, 3), (37, "sand_wall_low", 1.05, 2), (52, "sand_wall_low", 0.9, 2)):
        x = face(z, 70, 100)
        put(name, x + back, z, 90 + RNG.uniform(-8, 8), scale, y=low(x - 4, z, 5) + 0.3, keep=7)
    for (x, z, scale), yaw in zip(relief.NEEDLES[:4], (0, 70, -40, 150)):
        put("wind_rock", x, z, yaw, scale, sink=3.4 * scale, keep=5)  # the pale foot of the model stays below the cone of the relief
    put("sand_tower", 106, 54, 0, 1.0, sink=3, keep=6)
    # West wall of basalt, seen behind the village: one colonnade at the foot of the flows
    spots = []
    for z in (-3, 15, 34, 54):
        x = next(float(v) for v in np.arange(-56, -100, -0.5) if read(BASALT, v, z) > 0.5 and ground(v, z) > ground(v + 9, z) + 4)
        spots.append((x, z))
    for i, (x, z) in enumerate(spots):
        (ax, az), (bx, bz) = spots[max(i - 1, 0)], spots[min(i + 1, 3)]
        yaw = -90 - float(np.degrees(np.arctan2(bx - ax, bz - az)))
        put("basalt_wall", x - 1, z, yaw, 0.94 if i % 2 else 0.82, y=low(x + 7, z, 4) + 0.2, keep=8)
        put("basalt_scree", x + 9, z + 9, yaw, 0.8, lie=True, sink=0.35)
    # Oasis
    for name, angle, out, yaw, scale in (
        ("fan_palm_old", -12, 5, 10, 1.05), ("fan_palm", -32, 4, -20, 1.0), ("fan_palm_young", -62, 3, 30, 1.0), ("fan_palm_young", 4, 4, -40, 0.8),
        ("fan_palm", -118, 4, 25, 1.1), ("fan_palm_old", -134, 7, -15, 0.9), ("fan_palm_young", 130, 4, 0, 1.1), ("fan_palm_young", -146, 3.5, 60, 0.85),
        ("fan_palm", 58, 5, -30, 0.9), ("fan_palm_young", 70, 3.5, 15, 0.9),
    ):
        put(name, *shore(angle, out), yaw, scale, foot=1, keep=2)
    for angle in (*range(-98, -44, 8), *range(20, 52, 7), *range(150, 178, 7)):
        put("oasis_reed", *shore(angle + RNG.uniform(-2, 2), RNG.uniform(-0.8, 1.2)), RNG.uniform(-25, 25), RNG.uniform(0.85, 1.15))
    spread(["oasis_reed"], 9, (34, 24, 64, 70), 5, lambda x, z: 0.2 < over(x, z) < 2.6 and read(R["stream"], x, z) < 14)
    spread(["dry_grass_a", "dry_grass_b"], 16, (22, 36, 42, 54), 4.2, lambda x, z: sand(x, z) and slope(x, z) < 0.5)
    spread(["dry_grass_a", "dry_grass_b"], 14, (54, 22, 72, 54), 4.2, lambda x, z: dry(x, z) and slope(x, z) < 0.7)
    spread(["dry_grass_b", "spear_grass"], 9, (-20, -32, 6, -4), 5, lambda x, z: sand(x, z) and soft(x, z) < 0.1)
    # People: everything in the lee of the basalt, doors to the east
    put("clay_house", -18, 36, 0, 1.0, foot=6)
    put("clay_house", -40, 62, -70, 0.94, foot=6, keep=11)
    put("dune_well", -4, 46, 150, 1.0, foot=3)
    put("sail_roof", 12, 45, 6, 0.9, y=ground(12, 45))
    put("trader_place", 12, 44, 190, 1.0, foot=2)
    put("dust_filter", -44, 8, 0, 1.15, foot=2)
    put("dn_pad", -12, 94, 0, 1.0, y=-1, keep=27)
    put("dn_kite_post", -61, 42, 20, 1.0, foot=6, keep=10)
    KEEP.append((-55, 58, 7))  # its stair
    put("dn_lantern", -5.5, 30, 0, 1.0, foot=1, keep=2)
    lamps((-20, 72), (26, 52), (-33, -4), (-42, 82))


def rim(z, side, rise=0.45) -> tuple:
    """Foot of the canyon wall on this line, west (-1) or east (+1): x there, and the yaw that looks into the canyon."""
    d, _, _, _ = relief.line(relief.CANYON)
    x0 = float(np.interp(z, [p[1] for p in relief.CANYON], [p[0] for p in relief.CANYON]))
    a, b = (float(np.interp(z + e, [p[1] for p in relief.CANYON], [p[0] for p in relief.CANYON])) for e in (-5, 5))
    turn = float(np.degrees(np.arctan2(b - a, 10)))
    for s in np.arange(9, 40, 0.5):
        x = x0 + side * s
        if ground(x + side * 3, z) - ground(x - side * 1, z) > 4 * rise + 1.2:
            return x, (-90 if side < 0 else 90) - turn
    return x0 + side * 16, (-90 if side < 0 else 90) - turn


@group("canyon")
def canyon() -> None:
    put("dn_bridge", 117.5, -62, 90, 1.0, y=26, keep=12)
    put("dn_cave_mouth_a", 126.5, -101, -90, 1.0, y=-3.6, keep=12)
    put("dn_rose_spires", 126, -188, 0, 1.0, foot=10, sink=1, keep=22)
    put("dn_rock_house", 97, -169, 180, 1.0, y=31, keep=14)
    # Geode: crystals out of its walls
    for a, h, name, s in ((20, 0, "dn_quartz_a", 1.0), (75, 0, "dn_quartz_a", 0.8), (130, 0, "dn_quartz_b", 1.2), (165, 0, "dn_quartz_a", 1.15), (215, 0, "dn_quartz_b", 1.0), (290, 0, "dn_quartz_a", 0.9), (325, 0, "dn_quartz_b", 1.3)):
        t = np.radians(a)
        put(name, 99 + 12.5 * np.cos(t), -105 + 10.5 * np.sin(t), float(np.degrees(np.arctan2(np.cos(t), np.sin(t)))), s, y=-3.9 + h, inside=True)
    for a, name, s in ((48, "basalt_wall", 0.5), (102, "basalt_broken", 0.9), (148, "basalt_wall", 0.55), (192, "basalt_broken", 1.0), (252, "basalt_wall", 0.5), (308, "basalt_broken", 0.9)):  # dark columns between them, backs in the wall
        t = np.radians(a)
        put(name, 99 + 14.2 * np.cos(t), -105 + 12.2 * np.sin(t), float(np.degrees(np.arctan2(np.cos(t), np.sin(t)))), s, y=-4.4)
    # Walls: big pieces where the land steps up, never where a way or the bridge meets the rim
    for z, side, name, scale in ((-34, -1, "sand_wall", 0.9), (-18, 1, "sand_wall", 1.0), (-82, 1, "sand_wall", 1.0), (-4, -1, "sand_wall_low", 1.1), (12, 1, "sand_niche", 1.0), (66, 1, "sand_wall_low", 1.1),
                                 (70, -1, "sand_wall_low", 1.0), (-122, 1, "sand_wall", 0.9), (-132, -1, "sand_niche", 1.0), (88, 1, "sand_wall_low", 1.0)):
        x, yaw = rim(z, side)
        x += side * (5 if side < 0 else 2)
        while min(read(R["way"], x, z + e) for e in (-5, 0, 5)) < 6.5:  # the pieces are 8 to 10 deep: never into the walk
            x += side
        put(name, x, z, yaw + RNG.uniform(-5, 5), scale, y=min(low(x - side * 3, z, 2), low(x - side * 8, z, 1) + 3) - 0.3, keep=8)
    # The Amber Falls: brows of rock over the crack where the spring comes out, green beside it (water: water.luau)
    put("sand_wall_low", 117, -170.5, 182, 0.95, y=35.5, keep=6)
    put("sand_wall_low", 108.5, -166, 172, 0.8, y=25, keep=5)
    put("basalt_broken", 125, -158, 210, 0.7, foot=2, sink=0.5, keep=4)
    put("dn_hanging", 111.5, -165.8, 180, 1.0, y=34)
    put("dn_hanging", 123, -165, 188, 0.9, y=33)
    put("dn_longneck", 120, 102, 0, 1.0, y=-25.2, keep=22)
    x, z = at_canyon(-34, 5.5)
    put("dn_gauge", x, z, 90, 1.0, y=read(WATER, x - 4, z) - 1, keep=3)
    x, z = at_canyon(56, 5)
    put("dn_grinder", x, z, -19, 1.0, y=read(WATER, x - 5, z) + 0.4, keep=6)
    put("dn_dig", 152, 102, 90, 1.0, y=-25, keep=11)
    # Shade and water: the only green far from the oasis
    wet = lambda x, z: 0.3 < over(x, z) < 5 and read(R["beck"], x, z) < 16 and ground(x, z) < 2 and slope(x, z) < 0.8
    spread(["dn_canyon_fern"], 46, (88, -145, 160, 112), 4, wet, way=1)
    spread(["basalt_scree"], 12, (88, -140, 165, 112), 16, lambda x, z: read(R["beck"], x, z) < 18 and dry(x, z) and slope(x, z) < 0.9, scale=(0.6, 0.9), turn=180, lie=True, sink=0.35, way=5)
    spread(["basalt_slab", "basalt_broken"], 7, (88, -140, 165, 112), 24, lambda x, z: read(R["beck"], x, z) < 14 and dry(x, z), scale=(0.6, 0.85), turn=180, way=4, keep=4)
    for z, side in ((-90, -1), (-46, 1), (-20, -1), (0, 1), (24, -1), (50, 1)):
        x, yaw = rim(z, side)
        put("dn_hanging", x + side * 3, z + 3, yaw, 1.1, y=ground(x + side * 5, z) - 1)
    # The Ember Cleft: heads of columns as the only way through the glow
    line = relief.curve([(183, -33, 0), *relief.CLEFT, (185, 32, 0)], step=1)
    for s in np.linspace(6, len(line) - 7, 5):
        x, z, _ = line[int(s)]
        put("dn_ember_heads", x + RNG.uniform(-2, 2), z, RNG.uniform(0, 360), 1.0, y=R["rim"] - 15.3, inside=True)
    for x, z, yaw, name, scale in ((164, -28, 20, "basalt_columns", 1.0), (200, -10, 200, "basalt_columns", 0.9), (165, 22, 70, "basalt_broken", 1.1), (198, 28, 100, "basalt_slab", 1.0), (172, 44, 0, "basalt_scree", 1.0), (196, -34, 90, "basalt_broken", 1.0)):
        put(name, x, z, yaw, scale, foot=3, keep=6)
    lamps((80, -70), (154, -58), (128, -76), (104, -142))
    # Scree heaps under the stone bridge and at the falls
    spread(["spear_grass"], 16, (72, -130, 208, 66), 7, lambda x, z: dry(x, z) and ground(x, z) > 9 and slope(x, z) < 0.6)


def at_canyon(z, off) -> tuple:
    x = float(np.interp(z, [p[1] for p in relief.CANYON], [p[0] for p in relief.CANYON]))
    return x + off, z


@group("dune")
def dune() -> None:
    put("dn_organ", -88, -164, 90, 1.0, foot=5, sink=2, keep=14)
    put("dn_cave_mouth_b", -45.5, -128.5, -90, 1.0, y=14.5, keep=12)
    # Hum Hall has one mouth and is pitch dark: lanterns along its way, burning day and night
    for x, z, y in ((-72, -140, 14.6), (-80, -122, 14.4), (-98, -131, 14.5)):
        put("dn_lantern", x, z, 0, 1.0, y=y - 0.2, lit=True)
    put("dn_board_shack", -156, -79, 0, 1.0, y=51.3, keep=11)
    put("dn_board", -147, -66, 20, 1.0, lie=True)
    put("dn_wind_mast", -112, -153, 0, 1.0, y=85.5, keep=10)
    put("dn_kite_post", -108, -106, -159.5, 1.0, y=80.4, keep=10)
    KEEP.append((-113, -120, 8))  # its stair
    for a in (20, 110, 200, 300):  # the rim of the chimney
        t = np.radians(a)
        put("basalt_broken" if a % 200 else "basalt_slab", -86 + 11.5 * np.cos(t), -140 + 11.5 * np.sin(t), a, 0.8, foot=3, sink=0.6, keep=5)
    put("sail_roof", 8, -112, 90, 0.9, foot=3, keep=13)  # rest at the Singing Bowl, roof against the storm
    lamps((-30, -122), (-66, -6), (-134, -66), (-4, -40))
    # Foot of the basalt outcrop
    for x, z, yaw, name, scale in ((-48, -112, -70, "basalt_columns", 1.0), (-49, -147, -110, "basalt_wall", 0.8), (-38, -116, 30, "basalt_scree", 1.0), (-36, -148, 110, "basalt_scree", 0.9)):
        put(name, x, z, yaw, scale, foot=4, sink=0.3, keep=6)
    spread(["basalt_slab", "basalt_broken", "basalt_columns"], 8, (-204, -130, -70, 0), 34, lambda x, z: dry(x, z) and slope(x, z) < 0.6 and ground(x, z) > 18, scale=(0.7, 1.1), turn=180, way=7, keep=6)
    spread(["sand_drift"], 12, (-204, -150, -40, 0), 24, lambda x, z: sand(x, z) and slope(x, z) < 0.5, turn=8, lie=True, sink=0.1)


@group("flats")
def flats() -> None:
    put("dn_hull", 146, 162, 0, 1.0, y=-24.5, keep=36, lit=True)
    put("dn_salt_pier", 40, 133.5, 0, 1.0, y=relief.LAKE - 0.4, keep=18)
    put("dn_salt_pans", 8, 166, 0, 1.0, y=-24.7, keep=13)
    put("dn_crane", 108, 174, -70, 1.0, y=-24.5, keep=9)
    put("dn_sail_car", 32, 162, -60, 1.0, y=-24.8, keep=7)
    lamps((0, 140), (106, 142), (70, 138), (126, 130))
    edge = lambda x, z: -3.5 < ground(x, z) - relief.LAKE < 1.6 and read(R["flat"], x, z) < 0.5
    spread(["dn_salt_crust"], 40, (-50, 96, 200, 206), 11, edge, turn=180, scale=(0.7, 1.15), way=5)
    spread(["dn_salt_ridge"], 16, (-50, 96, 200, 206), 22, edge, turn=180, scale=(0.7, 1.1), way=6)


@group("grove")
def grove() -> None:
    put("dn_sentinel_old", -152, 46, 0, 1.0, foot=5, sink=0.5, keep=13)
    for i in range(11):  # the Thorn Ring: one gap, where the way comes in
        a = np.radians(-60 + 27 * (i + 1))
        put("dn_ball_plant", -176 + 12.5 * np.cos(a), 104 + 12.5 * np.sin(a), RNG.uniform(0, 360), RNG.uniform(0.75, 1.05), foot=1, keep=4)
    KEEP.append((-176, 104, 11))
    wood = lambda x, z: dry(x, z) and slope(x, z) < 0.55 and x < -112
    spread(["dn_sentinel_a"], 9, (-206, 6, -112, 150), 26, wood, turn=30, way=6, keep=5)
    spread(["dn_sentinel_b"], 12, (-206, 0, -108, 160), 18, wood, turn=40, way=5, keep=4, scale=(0.75, 1.1))
    spread(["dn_ball_plant"], 16, (-206, 0, -108, 160), 12, wood, turn=180, way=4, keep=4, scale=(0.6, 1.0))
    spread(["dn_disc_plant"], 30, (-206, 0, -108, 160), 8, wood, way=3, keep=2)
    spread(["dry_grass_low"], 40, (-206, 0, -108, 160), 6, wood)
    put("sand_arch", -104, 86, 90, 1.25, y=ground(-104, 87) - 0.5, keep=10)  # Ochre Gate over the way to the grove
    put("sail_roof", -132, 92, -20, 0.9, foot=4, keep=13)
    lamps((-90, 84), (-138, 72))


@group("wild")
def wild() -> None:
    whole = (-204, -204, 204, 204)
    spread(["sand_ripples"], 110, whole, 11, lambda x, z: sand(x, z) and slope(x, z) < 0.45 and soft(x, z) < 0.1 and even(x, z), lie=True, turn=12, scale=(0.9, 1.25))
    spread(["sand_ripples_soft"], 60, whole, 10, lambda x, z: min(soft(x + a, z + b) for a in (-7, 0, 7) for b in (-6, 0, 6)) > 0.7 and even(x, z, 5, 0.6), lie=True, turn=20, scale=(0.7, 0.95))
    spread(["dry_grass_low"], 90, whole, 7, lambda x, z: dry(x, z) and slope(x, z) < 0.6 and soft(x, z) < 0.1 and ground(x, z) < 40)
    spread(["creeper_root_a", "creeper_root_b"], 18, whole, 26, lambda x, z: sand(x, z) and 0.12 < slope(x, z) < 0.45 and ground(x, z) < 40, lie=True, sink=0.15, turn=40)
    spread(["basalt_scree"], 14, whole, 34, lambda x, z: dry(x, z) and read(ROCK, x, z) > 0.5 and slope(x, z) < 0.7, scale=(0.7, 1.1), turn=180, lie=True, sink=0.3, way=6)


def plan(names=None) -> list:
    for index, (name, fn) in enumerate(GROUPS.items()):
        GROUP[0] = name
        RNG.seed(11 + index * 7)
        print(name)
        fn()
    return [row for row in ROWS if not names or row["g"] in names]


# ---------------------------------------------------------------------------------------------------- into Studio
PLACE = """
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local facts = require(game.ServerStorage.StarPalsWorld.ModelFacts:Clone())
local CollectionService = game:GetService("CollectionService")
local world = workspace.World.pompom_dunes
local M = Enum.Material
local all = world:FindFirstChild("Quarters")
local missing, count = {}, 0
for _, row in game.HttpService:JSONDecode([==[%s]==]) do
	local folder = all[row.g]
	local about = facts[row.n]
	local boxes = about and #about.colliders > 0
	local at = CFrame.new(%d + row.p[1], row.p[2], row.p[3])
	if row.up then
		local up = Vector3.new(row.up[1], row.up[2], row.up[3])
		at = CFrame.fromMatrix(at.Position, up:Cross(Vector3.zAxis).Unit, up)
	end
	at *= CFrame.Angles(0, math.rad(row.yaw), 0)
	local pieces = {}
	for _, piece in { "", "_rock", "_wood", "_leaves", "_metal", "_fabric", "_glow", "_low", "_mid", "_high", "_sail", "_rotor", "_low_metal", "_high_metal" } do
		if Models.has(row.n .. piece) then table.insert(pieces, piece) end
	end
	if #pieces == 0 then missing[row.n] = true continue end
	local holder = folder
	if #pieces > 1 or boxes then
		holder = Instance.new("Model")
		holder.Name = row.n
		holder.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
		holder.Parent = folder
	end
	local biggest
	for _, piece in pieces do
		local name = row.n .. piece
		local flat = string.find(name, "^sand_ripples") ~= nil
		local hard = not boxes and not flat and piece ~= "_leaves" and piece ~= "_fabric" and piece ~= "_glow"
		local source = Models.original(name)
		local part = Models.put(holder, name, at, row.s, { solid = hard, shadow = not flat and piece ~= "_glow" })
		part.Material = if source.Material == M.Rock then (if string.find(name, "^basalt") or string.find(name, "^dn_ember") or string.find(name, "^dn_organ") or string.find(name, "^dn_cave_mouth_b") then M.Slate else M.Sandstone) else source.Material
		if row.n == "wind_rock" then part.Material = M.Sandstone end
		if row.n == "sand_ripples_soft" then part.Color = Color3.fromRGB(190, 203, 255) end -- painted for the first colour of the soft sand
		if piece == "_glow" and string.find(row.n, "^dn_ember") then
			part.Material = M.Neon
		elseif piece == "_glow" and row.inside then -- in the cave the painted tips shine softly in the light of their own lamp, no neon
			part.Transparency = 1
			local lamp = Instance.new("PointLight")
			lamp.Name, lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows = "Light", Color3.fromRGB(150, 226, 214), 15, 0.5, false
			lamp.Parent = part
		elseif piece == "_glow" and row.lit and row.n == "dn_lantern" then
			part.Material, part.Color = M.Neon, Color3.fromRGB(255, 174, 94)
			local lamp = Instance.new("PointLight")
			lamp.Name, lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows = "Light", Color3.fromRGB(255, 188, 110), 30, 0.85, false
			lamp.Parent = part
		elseif piece == "_glow" and row.lit then -- lamps that burn day and night, and the light in the room
			part.Material, part.Color = M.Neon, Color3.fromRGB(255, 174, 94)
			for _, name in { "lamp_room", "boiler" } do
				local spot = about.anchors[name]
				if spot then
					local carrier = Instance.new("Attachment")
					carrier.Name = name
					carrier.Parent = part
					carrier.WorldPosition = at * (Vector3.new(spot.at[1], spot.at[2], spot.at[3]) * row.s)
					local lamp = Instance.new("PointLight")
					lamp.Name, lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows = "Light", Color3.fromRGB(255, 188, 110), 26, 1.4, false
					lamp.Parent = carrier
				end
			end
		elseif piece == "_glow" then -- glass by day, light by night (AmbientController)
			part.Material = M.SmoothPlastic
			part:SetAttribute("NightColor", if string.find(row.n, "quartz") then Color3.fromRGB(86, 201, 189) else Color3.fromRGB(255, 174, 94))
			CollectionService:AddTag(part, "SP_Glow")
			if row.n == "dn_lantern" or row.n == "clay_house" then
				local lamp = Instance.new("PointLight")
				lamp.Name, lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows = "Light", Color3.fromRGB(255, 188, 110), 22, 1.1, false
				lamp.Parent = part
			end
		end
		if not biggest or part.Size.Magnitude > biggest.Size.Magnitude then biggest = part end
		count += 1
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
	if holder ~= folder then
		holder.PrimaryPart = biggest
		biggest.PivotOffset = biggest.CFrame:ToObjectSpace(at)
	end
end
local names = {} for name in missing do table.insert(names, name) end
return count .. " parts, missing: " .. table.concat(names, " ")
"""
EMPTY = """
local world = workspace.World.pompom_dunes
local all = world:FindFirstChild("Quarters") or Instance.new("Folder") all.Name = "Quarters" all.Parent = world
local out = {}
for name in string.gmatch("%s", "%%S+") do
	local old = all:FindFirstChild(name)
	if old then table.insert(out, name .. " " .. #old:GetDescendants() .. " away") old:Destroy() end
	if %s then local new = Instance.new("Folder") new.Name = name new.Parent = all end
end
return table.concat(out, ", ")
"""


def check(rows) -> None:
    """Pairs that stand in each other, and things on ways or under water; small and flat things do not count."""
    small = ("sand_ripples", "dry_grass", "spear", "oasis_reed", "dn_canyon_fern", "dn_salt", "creeper", "dn_hanging", "sand_drift", "dn_quartz", "basalt_scree", "dn_board")
    big = [r for r in rows if not r["n"].startswith(small) and not r.get("inside")]
    radius = {"dn_hull": 32, "dn_organ": 13, "dn_rose_spires": 20, "dn_longneck": 20, "dn_pad": 24, "dn_bridge": 6, "dn_dig": 9, "basalt_wall": 7, "sand_wall": 7, "sand_wall_low": 6, "dn_cave_mouth_a": 8, "dn_cave_mouth_b": 8, "sail_roof": 9, "clay_house": 9, "dn_rock_house": 9, "dn_salt_pier": 5}
    for i, a in enumerate(big):
        ra = radius.get(a["n"], 3.5) * a["s"]
        for b in big[i + 1:]:
            if a["n"][:9] == b["n"][:9] == "wind_ring" or {a["n"], b["n"]} == {"sail_roof", "trader_place"}:
                continue
            d = np.hypot(a["p"][0] - b["p"][0], a["p"][2] - b["p"][2])
            if d < (ra + radius.get(b["n"], 3.5) * b["s"]) * 0.9 and abs(a["p"][1] - b["p"][1]) < 20:
                print(f"  close {d:.0f}: {a['n']} {a['p']} and {b['n']} {b['p']}")
        if a["n"] not in ("dn_bridge", "sand_arch", "dn_cave_mouth_a", "dn_cave_mouth_b", "dn_pad") and not a["n"].startswith("wind_ring") and read(R["way"], a["p"][0], a["p"][2]) < ra * 0.8 - 1:
            print(f"  on a way ({read(R['way'], a['p'][0], a['p'][2]):.0f}): {a['n']} {a['p']}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    what, names = sys.argv[1], sys.argv[2:]
    if what == "check":
        check(plan(names))
        return
    from sync import Studio
    studio = Studio()
    try:
        if what == "clear":
            print(studio.run(EMPTY % (" ".join(names or GROUPS), "false")))
            return
        rows = plan(names)
        print(studio.run(EMPTY % (" ".join(names or GROUPS), "true")))
        for start in range(0, len(rows), 60):
            print(studio.run(PLACE % (json.dumps(rows[start:start + 60]), AT[0])))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
