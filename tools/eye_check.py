"""Is the ground flat where somebody stands? Measures the drawn terrain of meadow_highland from eye level, no build needed.

  python tools/eye_check.py            the ten flattest places and the averages
  python tools/eye_check.py all        every place

Standpoints on a 40-stud grid inside the border (not in water). For each: highest minus lowest ground within 60 studs, and the
number of layers: how often, looking out 260 studs in 48 directions, an edge hides at least 12 studs of ground behind it
(mean per direction), and the share of directions in which the first such edge or a wall of 6 studs comes within 70 studs.
"""
import sys

import numpy as np

from highland import long_answer
from sync import Studio

GRID = """
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Site = require(copy.meadow_highland)
local rows = {}
for x = -320, 320, 4 do
	local row = {}
	for z = -320, 320, 4 do
		local h = Site.height(x, z)
		local level = Site.water(x, z, h)
		table.insert(row, string.format("%.1f%s", if level and level > h then level else h, if level and level > h then "w" else ""))
	end
	table.insert(rows, table.concat(row, " "))
	if #rows % 20 == 0 then task.wait() end
end
copy:Destroy()
local text = table.concat(rows, "\\n")
local box = game.ServerStorage:FindFirstChild("LongAnswer") or Instance.new("Folder") box.Name = "LongAnswer" box.Parent = game.ServerStorage
for n = 1, #text, 40000 do box:SetAttribute("P" .. (n - 1) // 40000, string.sub(text, n, n + 39999)) end
return tostring(#text)
"""


def main() -> None:
    studio = Studio()
    text = long_answer(studio, GRID)
    studio.close()
    cells = [row.split() for row in text.splitlines()]
    wet = np.array([[c.endswith("w") for c in row] for row in cells])
    ground = np.array([[float(c.rstrip("w")) for c in row] for row in cells])

    def at(x, z):
        a, b = np.clip((x + 320) / 4, 0, 159.99), np.clip((z + 320) / 4, 0, 159.99)
        i, j = a.astype(int), b.astype(int)
        s, t = a - i, b - j
        return (ground[i, j] * (1 - s) + ground[i + 1, j] * s) * (1 - t) + (ground[i, j + 1] * (1 - s) + ground[i + 1, j + 1] * s) * t

    reach = np.arange(4, 262, 2.0)
    results = []
    for x in range(-280, 281, 40):
        for z in range(-280, 281, 40):
            if wet[(x + 320) // 4, (z + 320) // 4] or ground[(x + 320) // 4, (z + 320) // 4] < -40:
                continue
            here = at(np.array([x]), np.array([z]))[0]
            near, layers, close, flat = [], 0, 0, 0.0
            for turn in np.arange(48) / 48 * 2 * np.pi:
                px, pz = x + np.cos(turn) * reach, z + np.sin(turn) * reach
                line = at(px, pz)
                near.append(line[reach <= 60])
                angle = (line - here - 5) / reach
                best = np.maximum.accumulate(angle)
                seen = angle >= best - 1e-6
                hidden, first = 0, None
                for n in range(len(reach)):
                    hidden = 0 if seen[n] else hidden + 1
                    if hidden == 6:
                        layers += 1
                        first = first or reach[n] - 12
                wall = reach[line > here + 6]
                if (first and first <= 70) or (len(wall) and wall[0] <= 70):
                    close += 1
            near = np.concatenate(near)
            results.append((near.max() - near.min(), layers / 48, close / 48, x, z, here))
    score = lambda r: min(r[0] / 20, 1.5) + r[1] + r[2]
    results.sort(key=score)
    print(f"{len(results)} places; height within 60 studs: mean {np.mean([r[0] for r in results]):.1f}, least {min(r[0] for r in results):.1f}; "
          f"layers mean {np.mean([r[1] for r in results]):.2f}, least {min(r[1] for r in results):.2f}; closed within 70 studs mean {np.mean([r[2] for r in results]):.0%}")
    for r in results if sys.argv[1:] == ["all"] else results[:10]:
        print(f"  ({r[3]:5d},{r[4]:5d}) y {r[5]:5.1f}  height {r[0]:5.1f}  layers {r[1]:.2f}  close edge {r[2]:4.0%}")


if __name__ == "__main__":
    main()
