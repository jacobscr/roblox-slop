"""Ground that was shaped by hand or by small scripts after the build, kept as voxels, so that the next build cannot lose it.

  python tools/terrain_patch.py save [names]     reads the places below from Studio into world/patches/meadow_terrain.json
  python tools/terrain_patch.py apply [names]    writes them back (highland.py build does this by itself at its end)
  python tools/terrain_patch.py check            tells how many voxels differ from the file

Save again after every change of one of these places. New place: one line in PLACES, corners on multiples of 4.
"""

import json
import sys
from pathlib import Path

from sync import Studio

FILE = Path(__file__).parent.parent / "world/patches/meadow_terrain.json"
PLACES = {  # name: lower corner, upper corner (studs)
    "lookout_ramp": ((136, 64, -252), (176, 104, -208)),
    "slide_entry": ((148, 48, -208), (168, 72, -180)),
    "lift_bl01": ((176, -44, -156), (196, -24, -136)),
    "lift_bl02": ((224, 0, -204), (240, 20, -180)),
    "pad_pipbot_bloom": ((-96, -8, 176), (-72, 20, 200)),
    "pad_pipbot_splash": ((96, 0, -168), (120, 28, -144)),
    "pad_sprinkles": ((16, -8, 56), (40, 16, 80)),
    "glow_south": ((-76, 8, -240), (-32, 40, -208)),
    "blue_west": ((216, -48, -56), (264, -16, -24)),
}
READ = """local r = Region3.new(Vector3.new(%d,%d,%d), Vector3.new(%d,%d,%d))
local c = workspace.Terrain:ReadVoxelChannels(r, 4, { "SolidMaterialIndex", "SolidOccupancy", "LiquidOccupancy" })
local out = {}
for _, name in { "SolidMaterialIndex", "SolidOccupancy", "LiquidOccupancy" } do
	local run, last, count = {}, nil, 0
	for _, a in c[name] do for _, b in a do for _, v in b do
		local n = if name == "SolidMaterialIndex" then v else math.round(v * 255)
		if n == last then count += 1 else if last then table.insert(run, last .. (if count > 1 then "x" .. count else "")) end last, count = n, 1 end
	end end end
	table.insert(run, last .. (if count > 1 then "x" .. count else ""))
	table.insert(out, table.concat(run, " "))
end
return table.concat(out, "|")"""
WRITE = """local lo, hi = Vector3.new(%d,%d,%d), Vector3.new(%d,%d,%d)
local size, r = (hi - lo) / 4, Region3.new(lo, hi)
local channels = {}
for index, text in string.split(%s, "|") do
	local flat = {}
	for _, item in string.split(text, " ") do
		local pair = string.split(item, "x")
		for _ = 1, tonumber(pair[2]) or 1 do table.insert(flat, tonumber(pair[1])) end
	end
	local at, all = 0, {}
	for i = 1, size.X do all[i] = {} for j = 1, size.Y do all[i][j] = {} for k = 1, size.Z do
		at += 1
		all[i][j][k] = if index == 1 then flat[at] else flat[at] / 255
	end end end
	channels[({ "SolidMaterialIndex", "SolidOccupancy", "LiquidOccupancy" })[index]] = all
end
workspace.Terrain:WriteVoxelChannels(r, 4, channels)
return "ok\""""


def read(studio: Studio, name: str) -> str:
    lo, hi = PLACES[name]
    return studio.run(READ % (*lo, *hi)).strip()


def spread(text: str) -> list:
    return [n for channel in text.split("|") for item in channel.split() for n in [int(item.split("x")[0])] * int((item.split("x") + ["1"])[1])]


def apply(studio: Studio, names: list | None = None) -> None:
    data = json.loads(FILE.read_text())
    for name in names or data:
        row = data[name]
        print(name, studio.run(WRITE % (*row["from"], *row["to"], json.dumps(row["voxels"]))))


def main() -> None:
    names = sys.argv[2:] or list(PLACES)
    studio = Studio()
    try:
        data = json.loads(FILE.read_text()) if FILE.exists() else {}
        if sys.argv[1] == "save":
            for name in names:
                data[name] = {"from": PLACES[name][0], "to": PLACES[name][1], "voxels": read(studio, name)}
                print(name, len(data[name]["voxels"]))
            FILE.parent.mkdir(exist_ok=True)
            FILE.write_text(json.dumps(data, indent=1))
        elif sys.argv[1] == "apply":
            apply(studio, sys.argv[2:])
        else:
            for name in names:
                a, b = spread(data[name]["voxels"]), spread(read(studio, name))
                print(name, len(a) // 3, "voxels,", sum(abs(x - y) > 2 for x, y in zip(a, b)) if len(a) == len(b) else "other size", "differ")
    finally:
        studio.close()


if __name__ == "__main__":
    main()
