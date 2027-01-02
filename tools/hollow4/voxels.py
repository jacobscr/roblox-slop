"""Crystal Hollow, terrain: turns land.py into voxels and writes them into the open place "Speichertest" (site origin 0, 0, 3000).

  python tools/hollow4/voxels.py build [x1 z1 x2 z2]    whole site, or only this box (studs, local)
  python tools/hollow4/voxels.py colors                 only the colours of the materials again
  python tools/hollow4/voxels.py clear                  takes the whole box away

Written occupancy lies two studs below the surface that Studio draws, as on Pink Dunes.
"""

import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
import land  # noqa: E402
from land import ALONG, CAVES, DIP, HALF, N, VOXEL, X, Z, noise, smooth  # noqa: E402
from sync import Studio  # noqa: E402

ORIGIN = (0, 0, 3000)
BOTTOM, TOP = -76, 148
J = (TOP - BOTTOM) // VOXEL
Y = BOTTOM + (np.arange(J) + 0.5) * VOXEL
SLOTS = {  # name: slot, material, colour. 26 to 34 belong to Crystal Hollow. Way, floor and wall are three different greys
    "floor": (26, "Ground", (112, 112, 110)),
    "way": (27, "Ground", (196, 192, 182)),
    "slate": (28, "Basalt", (90, 96, 106)),
    "dark": (29, "Basalt", (66, 71, 81)),
    "pale": (30, "Rock", (108, 110, 116)),
    "scree": (31, "Ground", (88, 87, 88)),
    "moss": (32, "Grass", (74, 92, 88)),
    "bed": (33, "Mud", (72, 78, 80)),
    "fern": (34, "LeafyGrass", (50, 88, 84)),
}
MIRROR, FLOOR = -68, -8  # the dark room under the Mirror Pool, and how deep its water reaches
ID = {name: one[0] for name, one in SLOTS.items()}


def volume(r: dict):
    """(x, z, y) arrays: material slot, solid 0..1, water 0..1."""
    h, slope, edge, water, way = (r[k][..., None] for k in ("h", "slope", "edge", "water", "way"))
    y = np.broadcast_to(Y, (N, N, J))
    wild = (noise(23, 91) + 0.5 * noise(8, 92))[..., None]
    lift = (DIP * ALONG + 5 * noise(75, 11) + 2 * noise(24, 13))[..., None]
    wet = (1 - smooth(0, 1.6, r["pool"]))[..., None] + (1 - smooth(6, 26, r["brook"]))[..., None] + (1 - smooth(0.6, 1.15, r["grove"]))[..., None]

    # what lies on top: moss where it is damp and level, bare shale elsewhere, rubble at the feet of the walls
    cover = np.full((N, N, 1), ID["floor"])
    put = lambda where, name: np.where(where, ID[name], cover)
    fray = np.random.default_rng(7).uniform(-0.5, 0.5, (N, N, 1))  # patches thin out instead of ending at a line
    people = np.hypot((X - 2) / 52, (Z - 118) / 34)[..., None]  # trodden ground of the camp
    cover = put(wild + 0.9 * np.minimum(wet, 1.2) + fray - 0.9 * (1 - smooth(0.8, 1.4, people)) > 0.55, "moss")
    cover = put((wild + 0.6 * fray > 0.35) & (r["grove"][..., None] < 1.05), "fern")
    near = np.maximum.reduce([np.roll(np.roll(r["slope"], a, 0), b, 1) for a in (-2, 0, 2) for b in (-2, 0, 2)])[..., None]
    cover = put((near > 1.0) & (wild > -0.35), "scree")
    cover = put(slope + 0.12 * wild > 0.62, "slate")
    over = h - water
    cover = put(over < 0.9 + 0.5 * wild, "bed")
    cover = put((way < 0.2 + 0.8 * wild) & (over > 0), "way")

    # broken slate: thin beds that dip to the north-east, hard ones stand out as plates
    cliff = smooth(0.7, 1.4, slope) * smooth(-1.5, 2.5, way)
    part = ((y + lift) / 8.5) % 1
    plate = np.where(part < 0.62, 1 - 0.35 * part / 0.62, -0.9 + (part - 0.62) / 0.38 * 1.2)
    crack = np.maximum(0, 1 - np.abs(noise(15, 94))[..., None] * 6) * 5
    rough = np.stack([noise(11, 200 + j // 2) for j in range(J)], -1)
    ground = h + (plate * 3.2 + rough * 2.4 - crack) * np.minimum(slope, 3.0) * cliff
    crest = np.maximum.reduce([np.roll(np.roll(r["h"], a, 0), b, 1) for a in range(-2, 3) for b in range(-2, 3)])[..., None]
    ground = np.where(cliff > 0, np.minimum(ground, crest + 1), h)
    fill = np.clip(0.5 - ((y - ground) / np.sqrt(1 + slope**2) + 2) / VOXEL, 0, 1)

    # the inner wall of the geode leans over the bowl; the beds stand out of it as plates
    lean, floor0 = r["lean"][..., None], r["floor0"][..., None]
    up = y - floor0
    foot = 9 - 20 * smooth(4, 62, up) ** 1.25  # behind the foot line below, up to 11 in front of it above
    foot = -13 + (foot + 13) * r["firm"][..., None]
    step = np.where(part < 0.7, 2.6 - 3.0 * part, -2.4 + (part - 0.7) * 9)
    fill = np.where((lean > -900) & (up > 0), np.minimum(fill, np.clip(0.5 + (lean - foot + step * 1.5 + rough * 1.6 - crack * 0.8 - 2) / VOXEL, 0, 1)), fill)
    below = np.clip(0.5 - ((y - floor0) + 2) / VOXEL, 0, 1)
    fill = np.where(lean > -900, np.maximum(fill, below), fill)

    # the outer shell towards the sea of clouds
    down = h - y
    bed = np.where(part < 0.62, 5 - 4 * part, -6 + (part - 0.62) * 24)
    cleft = np.maximum(0, 1 - np.abs(noise(30, 95))[..., None] * 7) * 11
    wall = edge - bed * smooth(0, 9, down) + cleft * smooth(4, 20, down) + np.clip(down * 0.12, 0, 15) + rough * 3
    fill = np.minimum(fill, np.clip(0.5 - wall / VOXEL, 0, 1))

    span = r["span"][..., None]
    arch = np.clip(0.5 - ((y - span) + 2) / VOXEL, 0, 1) * np.clip(0.5 + ((y - span) + 2 + r["thick"][..., None]) / VOXEL, 0, 1)
    fill = np.maximum(fill, arch)

    hollow, bottom = air()
    fill = np.minimum(fill, np.clip(0.5 + hollow / VOXEL, 0, 1))

    shaft, bank = r["deep"][..., None], r["bank"][..., None]
    fill = np.where((y > MIRROR) & ((shaft & (y < land.POOL)) | (bank & (y < np.where(h > 9, 4, 0)))), 0, fill)
    stripe = np.floor((y + lift) / 4.3).astype(int)
    kind = np.take(np.array([ID[n] for n in ("slate", "slate", "dark", "slate", "pale", "dark", "slate", "dark", "slate", "slate", "dark")]), stripe % 11)
    wallish = (lean > -900) & (up > 3)
    deep = wallish | (down > np.where(slope < 0.7, 6, 3)) | (np.broadcast_to(cover, y.shape) == ID["slate"])
    name = np.where(deep, kind, np.broadcast_to(cover, y.shape))
    name = np.where((arch > 0) & (y > h + 1), ID["way"], name)
    name = np.where((hollow < 9) & (y < h - 4), np.where(np.isin(name, [ID["slate"], ID["dark"], ID["pale"]]), name, ID["dark"]), name)
    name = np.where((hollow < 5) & (y < bottom + 2.5) & (y > bottom - 9), ID["scree"], name)
    walk = land.line([(-100, -8, -9), (-110, -16, -12), (-120, -12, -13), (-132, 0, -13), (-142, 10, -13), (-150, 18, -13)])[0][..., None] + 1.2 * wild
    name = np.where((hollow < 5) & (y < bottom + 2.5) & (y > bottom - 9) & (walk < 3.6), ID["way"], name)  # Glow Cave: the trodden way
    liquid = np.where((y - 2 < water) & (y > h - 7) & (edge < 0) & (h < water + 1) & (hollow > 3), np.clip((water - (y - 2)) / VOXEL, 0, 1), 0)
    liquid = np.where(shaft & (y < land.POOL) & (y > FLOOR), np.clip((land.POOL - (y - 2)) / VOXEL, 0, 1), np.where(shaft | (bank & (y < 0)), 0, liquid))
    name = np.where((y < 2) & (soften_mask(r["deep"] | r["bank"])[..., None]), ID["dark"], name)
    return name.astype(np.uint8), np.round(fill * 255).astype(np.uint8), np.round(liquid * 255).astype(np.uint8)


def soften_mask(m):
    return np.maximum.reduce([np.roll(np.roll(m, a, 0), b, 1) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)])


def air():
    """Studs to the wall of the nearest cave (negative = inside), grown by the two studs Studio draws more; and its floor."""
    x, z, y = X[..., None], Z[..., None], Y[None, None, :]
    best, bottom = np.full((N, N, J), 99.0), np.full((N, N, J), -999.0)
    rough = 1.6 * np.stack([noise(9, 300 + j // 2) for j in range(J)], -1)
    for cave in CAVES.values():
        d = np.full((N, N, J), 99.0)
        for cx, cy, cz, rx, ry, rz in cave["balls"]:
            d = np.minimum(d, (np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2) - 1) * min(rx, ry, rz))
        for (ax, ay, az), (bx, by, bz), r in cave["pipes"]:
            long = np.array([bx - ax, by - ay, bz - az], float)
            t = np.clip(((x - ax) * long[0] + (y - ay) * long[1] + (z - az) * long[2]) / (long @ long), 0, 1)
            pipe = np.sqrt((x - ax - long[0] * t) ** 2 + (y - ay - long[1] * t) ** 2 + (z - az - long[2] * t) ** 2) - r
            d = np.minimum(d, np.maximum(pipe, ay + long[1] * t - 5 - y) if cave.get("ramp") else pipe)
        d = np.maximum(d - 2 + rough, cave["floor"] - 2 - y)
        bottom = np.where(d < best, cave["floor"] - 2, bottom)
        best = np.minimum(best, d)
    return best, bottom


spec = land.importlib.util.spec_from_file_location("dunes_voxels", Path(__file__).resolve().parents[1] / "dunes4" / "voxels.py")
sys.path.append(str(Path(__file__).resolve().parents[1] / "dunes4"))
dunes = land.importlib.util.module_from_spec(spec)
spec.loader.exec_module(dunes)


def main() -> None:
    what = sys.argv[1]
    studio = Studio()
    try:
        lines = [f'T:SetMaterialSlot({slot}, Enum.Material.{material}, "", Color3.fromRGB{color})' for slot, material, color in SLOTS.values()]
        print(studio.run("local T = workspace.Terrain " + " ".join(lines) + " return 'colours set'"))
        if what == "colors":
            return
        box = [float(v) for v in sys.argv[2:6]] if len(sys.argv) > 5 else [-HALF, -HALF, HALF, HALF]
        a, b, c, d = [int((v + HALF) // VOXEL) for v in box]
        name, fill, wet = volume(land.build())
        if what == "clear":
            fill, wet = fill * 0, wet * 0
        name = np.where(fill > 0, name, 0)
        size = 0
        for i in range(a, c, 10):
            for k in range(b, d, 40):
                i2, k2 = min(i + 10, c), min(k + 40, d)
                text = "|".join(dunes.runs(v[i:i2, k:k2]) for v in (name, fill, wet))
                size += len(text)
                low = (ORIGIN[0] - HALF + i * VOXEL, ORIGIN[1] + BOTTOM, ORIGIN[2] - HALF + k * VOXEL)
                studio.run(dunes.WRITE % (*low, i2 - i, J, k2 - k, text))
        print(what, "done,", size // 1024, "KB sent")
    finally:
        studio.close()


if __name__ == "__main__":
    main()
