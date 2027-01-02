"""Pink Dunes, terrain: turns relief.py into voxels and writes them into the open place "Speichertest" (site origin 3000, 0, 0).

  python tools/dunes4/voxels.py build [x1 z1 x2 z2]    whole site, or only this box (studs, local)
  python tools/dunes4/voxels.py colors                 only the colours of the materials again
  python tools/dunes4/voxels.py clear                  takes the whole box away

Written occupancy lies two studs below the surface that Studio draws (HALF_ROCK), as in world/Highland.luau.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import relief  # noqa: E402
from relief import HALF, N, VOXEL, X, Z, noise, smooth  # noqa: E402
from sync import Studio  # noqa: E402

ORIGIN = (3000, 0, 0)
BOTTOM, TOP = -76, 132
J = (TOP - BOTTOM) // VOXEL
Y = BOTTOM + (np.arange(J) + 0.5) * VOXEL
SLOTS = {  # name: slot, material, colour. 53 and up belong to Pink Dunes
    "sand": (53, "Sand", (214, 160, 122)),
    "soft": (54, "Sand", (112, 70, 70)),
    "way": (55, "Ground", (196, 158, 124)),
    "rose": (56, "Sandstone", (190, 118, 92)),
    "rust": (57, "Sandstone", (140, 74, 58)),
    "cream": (58, "Sandstone", (224, 186, 152)),
    "basalt": (59, "Basalt", (108, 100, 102)),
    "scree": (60, "Ground", (112, 92, 84)),
    "green": (61, "Grass", (104, 112, 62)),
    "bed": (62, "Mud", (112, 84, 68)),
    "salt": (63, "Salt", (232, 214, 204)),
    "lava": (39, "CrackedLava", (255, 110, 40)),  # deadly by itself (HazardService): only in the Ember Cleft
}
ID = {name: one[0] for name, one in SLOTS.items()}


def volume(r: dict):
    """(x, z, y) arrays: material slot, solid 0..1, water 0..1."""
    h, slope, rock, edge = r["h"][..., None], r["slope"][..., None], r["rock"][..., None], r["edge"][..., None]
    water, way = r["water"][..., None], r["way"][..., None]
    x, z = X[..., None], Z[..., None]
    y = np.broadcast_to(Y, (N, N, J))
    wild = (noise(23, 91) + 0.5 * noise(8, 92))[..., None]
    tilt = x * 0.05 + z * 0.03 + 7 * noise(60, 93)[..., None]

    # what lies on top
    cover = np.full((N, N, 1), ID["sand"])
    put = lambda where, name: np.where(where, ID[name], cover)
    cover = put(slope + wild * 0.1 > np.where(rock > 0, 0.62, 9), "rose")
    cover = put((rock == 2) & (slope + wild * 0.3 > 0.3), "basalt")
    cover = put((rock == 2) & (cover == ID["sand"]) & (wild > 0.3), "scree")
    cover = put(r["soft"][..., None], "soft")
    over = h - water
    cover = put((over > 0) & (over < 3.2) & (water > -900) & (water > relief.LAKE + 0.5) & (slope < 0.9) & (wild > -0.5), "green")
    cover = put((over <= 0.3) & (water > relief.LAKE + 0.5), "bed")
    cover = put((over < 1.2 + wild) & (water == relief.LAKE) & (slope < 0.6), "salt")
    cover = put((way < 0.1 + wild * 0.9) & (over > 0), "way")
    cover = put(r["lava"][..., None], "lava")

    # banded rock: hard beds stand out, soft ones fall back
    cliff = smooth(0.8, 1.5, slope) * smooth(-1.5, 2.5, way) * (rock > 0)
    part = ((y + tilt) / 11) % 1
    ledge = np.where(part < 0.72, part / 0.72, (1 - part) / 0.28)
    crack = np.maximum(0, 1 - np.abs(noise(13, 94))[..., None] * 6) * 5
    rough = np.stack([noise(12, 200 + j // 2) for j in range(J)], -1)
    ground = h + ((ledge - 0.5) * 6 + rough * 2.6 - crack) * np.minimum(slope, 3.2) * cliff
    crest = r["h"].copy()
    for a in range(-2, 3):
        for b in range(-2, 3):
            crest = np.maximum(crest, np.roll(np.roll(r["h"], a, 0), b, 1))
    ground = np.where(cliff > 0, np.minimum(ground, crest[..., None]), h)
    fill = np.clip(0.5 - ((y - ground) / np.sqrt(1 + slope**2) + 2) / VOXEL, 0, 1)

    # the wall towards the sea of clouds: basalt below, banded sandstone above
    down = h - y
    bed = np.where(part < 0.6, 5, np.where(part < 0.72, 5 - (part - 0.6) * 110, -8 + (part - 0.72) * 46))
    cleft = np.maximum(0, 1 - np.abs(noise(30, 95))[..., None] * 7) * 11
    wall = edge - bed * smooth(0, 9, down) + cleft * smooth(4, 20, down) + np.clip(down * 0.12, 0, 15) + rough * 3
    fill = np.minimum(fill, np.clip(0.5 - wall / VOXEL, 0, 1))

    span = r["span"][..., None]
    arch = np.clip(0.5 - ((y - span) + 2) / VOXEL, 0, 1) * np.clip(0.5 + ((y - span) + 2 + r["thick"][..., None]) / VOXEL, 0, 1)
    fill = np.maximum(fill, arch)

    hollow, bottom = air()
    fill = np.minimum(fill, np.clip(0.5 + hollow / VOXEL, 0, 1))  # caves

    stripe = (y + tilt + 2.5 * noise(70, 96)[..., None]) / 7.5
    kind = np.take(np.array([ID[n] for n in ("rose", "rust", "rose", "cream", "rose", "rust", "cream", "rose", "rust")]), np.floor(stripe).astype(int) % 9)
    kind = np.where((rock == 2) | (y < -34 + 6 * wild), ID["basalt"], kind)
    deep = (down > np.where(slope < 0.8, 7, 3)) & ((rock > 0) | (edge > -14)) | ((cover == ID["rose"]) & (rock > 0))
    name = np.where(deep, kind, np.broadcast_to(cover, kind.shape))

    name = np.where((arch > 0) & (y > h + 1), np.where(y > span - 4, ID["way"], ID["rose"]), name)
    name = np.where((hollow < 9) & (y < h - 4), np.where(name == ID["soft"], ID["basalt"], np.where(np.isin(name, [ID["sand"], ID["way"]]), ID["basalt"], name)), name)
    name = np.where((hollow < 5) & (y < bottom) & (y > bottom - 9), ID["sand"], name)
    wet = np.where((y - 2 < water) & (y > h - 6) & (edge < 0) & (h < water + 1) & (hollow > 3), np.clip((water - (y - 2)) / VOXEL, 0, 1), 0)
    return name.astype(np.uint8), np.round(fill * 255).astype(np.uint8), np.round(wet * 255).astype(np.uint8)


def air():
    """Studs to the wall of the nearest cave (negative = inside), already grown by the two studs Studio draws more; and its floor."""
    from relief import CAVES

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
            d = np.minimum(d, np.sqrt((x - ax - long[0] * t) ** 2 + (y - ay - long[1] * t) ** 2 + (z - az - long[2] * t) ** 2) - r)
        d = np.maximum(d - 2 + rough, cave["floor"] - 2 - y)  # flat floor
        bottom = np.where(d < best, cave["floor"] - 2, bottom)
        best = np.minimum(best, d)
    return best, bottom


WRITE = """local lo, size = Vector3.new(%d,%d,%d), Vector3.new(%d,%d,%d)
local channels, at = {}, { "SolidMaterialIndex", "SolidOccupancy", "LiquidOccupancy" }
for index, text in string.split("%s", "|") do
	local flat = {}
	for run in string.gmatch(text, "[^ ]+") do
		local value, count = string.match(run, "^(%%d+)x?(%%d*)$")
		local number = tonumber(value)
		for _ = 1, tonumber(count) or 1 do table.insert(flat, number) end
	end
	local all, n = {}, 0
	for i = 1, size.X do all[i] = {} for j = 1, size.Y do all[i][j] = table.create(size.Z) end end
	for i = 1, size.X do for k = 1, size.Z do for j = 1, size.Y do
		n += 1
		all[i][j][k] = if index == 1 then flat[n] else flat[n] / 255
	end end end
	channels[at[index]] = all
end
workspace.Terrain:WriteVoxelChannels(Region3.new(lo, lo + size * 4), 4, channels)
return "ok\""""


def runs(a: np.ndarray) -> str:
    flat = a.reshape(-1)
    cut = np.flatnonzero(np.diff(flat)) + 1
    starts, ends = np.concatenate([[0], cut]), np.concatenate([cut, [flat.size]])
    return " ".join(f"{flat[s]}x{e - s}" if e - s > 1 else f"{flat[s]}" for s, e in zip(starts, ends))


def colors(studio) -> None:
    lines = [f'T:SetMaterialSlot({slot}, Enum.Material.{material}, "", Color3.fromRGB{color})' for slot, material, color in SLOTS.values()]
    print(studio.run("local T = workspace.Terrain " + " ".join(lines) + " return 'colours set'"))


def main() -> None:
    what = sys.argv[1]
    studio = Studio()
    try:
        colors(studio)
        if what == "colors":
            return
        box = [float(v) for v in sys.argv[2:6]] if len(sys.argv) > 5 else [-HALF, -HALF, HALF, HALF]
        a, b, c, d = [int((v + HALF) // VOXEL) for v in box]
        name, fill, wet = volume(relief.build())
        if what == "clear":
            fill, wet = fill * 0, wet * 0
        name = np.where(fill > 0, name, 0)
        size = 0
        for i in range(a, c, 10):
            for k in range(b, d, 40):
                i2, k2 = min(i + 10, c), min(k + 40, d)
                text = "|".join(runs(v[i:i2, k:k2]) for v in (name, fill, wet))
                size += len(text)
                low = (ORIGIN[0] - HALF + i * VOXEL, ORIGIN[1] + BOTTOM, ORIGIN[2] - HALF + k * VOXEL)
                studio.run(WRITE % (*low, i2 - i, J, k2 - k, text))
        print(what, "done,", size // 1024, "KB sent")
    finally:
        studio.close()


if __name__ == "__main__":
    main()
