"""Foam along the real waterline of a terrain: reads the ground in Studio, writes one mesh JSON per call.

  python tools/shore.py OUT_DIR NAME ox,oy,oz x1,x2,z1,z2 LEVEL

Origin of the mesh = ox,oy,oz + LEVEL. Narrow soft ribbon that follows the bank, wider and thinner in long waves.
"""
import json
import math
import random
import sys
from pathlib import Path

from sync import Studio

STEP = 2
READ = """
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain } params.IgnoreWater = true
local rows = {}
for z = %f, %f, %d do
	local row = {}
	for x = %f, %f, %d do
		local hit = workspace:Raycast(Vector3.new(x, %f, z), Vector3.new(0, -60, 0), params)
		table.insert(row, string.format("%%.1f", if hit then hit.Position.Y else -99))
	end
	table.insert(rows, table.concat(row, " "))
	if #rows %% 20 == 0 then task.wait() end
end
return table.concat(rows, "\\n")
"""


def chains(height, x1, z1, level):
    """Marching squares, joined into lines; every line has the land on its left."""
    near = {}
    ends = []
    for r in range(len(height) - 1):
        for c in range(len(height[0]) - 1):
            corner = [(c, r), (c + 1, r), (c + 1, r + 1), (c, r + 1)]
            cut = []
            for i in range(4):
                (ac, ar), (bc, br) = corner[i], corner[(i + 1) % 4]
                a, b = height[ar][ac] - level, height[br][bc] - level
                if (a > 0) != (b > 0):
                    t = a / (a - b)
                    cut.append((round(x1 + (ac + (bc - ac) * t) * STEP, 3), round(z1 + (ar + (br - ar) * t) * STEP, 3)))
            for i in range(0, len(cut) - 1, 2):
                ends.append((cut[i], cut[i + 1]))
    for a, b in ends:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    lines, seen = [], set()
    for start in sorted(near, key=lambda p: len(near[p])):
        if start in seen:
            continue
        line, at = [start], start
        seen.add(start)
        while True:
            after = [p for p in near[at] if p not in seen]
            if not after:
                break
            at = after[0]
            seen.add(at)
            line.append(at)
        if len(line) > 6:
            lines.append(line)
    return lines


def main():
    out, name = Path(sys.argv[1]), sys.argv[2]
    ox, oy, oz = (float(n) for n in sys.argv[3].split(","))
    x1, x2, z1, z2 = (float(n) for n in sys.argv[4].split(","))
    level = float(sys.argv[5])
    studio = Studio()
    try:
        text = studio.run(READ % (oz + z1, oz + z2, STEP, ox + x1, ox + x2, STEP, oy + level + 40))
    finally:
        studio.close()
    height = [[float(n) - oy for n in row.split()] for row in text.strip().splitlines()]

    def ground(x, z):
        c, r = min(max(round((x - x1) / STEP), 0), len(height[0]) - 1), min(max(round((z - z1) / STEP), 0), len(height) - 1)
        return height[r][c]

    rng = random.Random(3)
    v, c, n, f = [], [], [], []
    for line in chains(height, x1, z1, level):
        for _ in range(4):  # calm the grid out of it
            line = [line[0]] + [tuple((line[i - 1][k] + 2 * line[i][k] + line[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(line) - 1)] + [line[-1]]
        for _ in range(2):  # round the corners (Chaikin)
            line = [line[0]] + [tuple(p[k] * s + q[k] * (1 - s) for k in (0, 1)) for p, q in zip(line, line[1:]) for s in (0.75, 0.25)] + [line[-1]]
        phase, last, gone = rng.uniform(0, 9), None, 0.0
        for i, (x, z) in enumerate(line):
            a, b = line[max(i - 2, 0)], line[min(i + 2, len(line) - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            long = math.hypot(dx, dz) or 1
            sx, sz = -dz / long, dx / long
            if ground(x + sx * 3, z + sz * 3) > ground(x - sx * 3, z - sz * 3):
                sx, sz = -sx, -sz  # towards the water
            gone += math.hypot(x - line[max(i - 1, 0)][0], z - line[max(i - 1, 0)][1])
            wide = 0.2 + 0.1 * math.sin(gone * 0.23 + phase) + 0.05 * math.sin(gone * 0.71 + phase * 2)
            here = len(v)
            for far, tone in ((-0.5, 170), (wide, 190)):
                v.append([round(x + sx * far, 3), 0.05, round(z + sz * far, 3)])
                c.append([tone - 22, tone, tone - 8])
                n.append([0, 1, 0])
            if last is not None:
                p, q, s, t = last, last + 1, here + 1, here
                f += [[p, q, s, p, q, s], [p, s, t, p, s, t]]
            last = here
    (out / f"{name}.json").write_text(json.dumps({"name": name, "v": v, "c": c, "n": n, "f": f, "info": {"material": "SmoothPlastic", "double": True}}))
    print(name, len(f), "triangles")


if __name__ == "__main__":
    main()
