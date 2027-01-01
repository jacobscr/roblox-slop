"""Height of the real ground of Bubble Meadow (terrain, measured in Studio) without Studio.

  python tools/ground_at.py GROUND.txt X,Z [X,Z ...]      height; "water W" = the surface lies at W over it; "steep" = more than 2 studs per 3
"""

import sys
from pathlib import Path


def load(path: str) -> dict:
    grid = {}
    for line in Path(path).read_text().splitlines():
        z, row = line.split(":")
        for index, cell in enumerate(row.split(",")):
            ground, _, water = cell.partition("w")
            grid[(-321 + 3 * index, int(z))] = (None if ground == "x" else int(ground) / 10, int(water) / 10 if water else None)
    return grid


def at(grid: dict, x: float, z: float) -> tuple:
    gx, gz = (x + 321) // 3 * 3 - 321, (z + 321) // 3 * 3 - 321
    corners = [grid.get((gx + a, gz + b), (None, None)) for a in (0, 3) for b in (0, 3)]
    heights = [c[0] for c in corners]
    water = next((c[1] for c in corners if c[1] is not None), None)
    if None in heights:
        return None, water, True
    u, v = (x - gx) / 3, (z - gz) / 3
    height = (heights[0] * (1 - v) + heights[1] * v) * (1 - u) + (heights[2] * (1 - v) + heights[3] * v) * u
    return round(height, 1), water, max(heights) - min(heights) > 2.8


if __name__ == "__main__":
    ground = load(sys.argv[1])
    for text in sys.argv[2:]:
        x, z = map(float, text.split(","))
        height, water, steep = at(ground, x, z)
        print(f"{text}: {height}{' water ' + str(water) if water is not None else ''}{' steep' if steep else ''}")
