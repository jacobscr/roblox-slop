"""Waterfall pieces, written straight as mesh JSON (no Blender needed).

  python tools/model/water.py OUT_DIR HEIGHT WIDTH

fall_back   closed curtain, darker, runs back over the lip as a stream
fall_front  bright strands of different length in front of it, with gaps
foam        torn ring of foam at the foot, lies on the water
Origin: foot of the fall, middle; the water falls towards -Z (front).
"""
import json
import math
import random
import sys
from pathlib import Path

DEEP, MID, WHITE = (52, 98, 100), (112, 156, 156), (206, 224, 222)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def wave(x, seed):
    """Smooth 1D noise, about -1..1."""
    return (math.sin(x * 1.3 + seed) + math.sin(x * 2.9 + seed * 2.3) * 0.6 + math.sin(x * 5.7 + seed * 4.1) * 0.35) / 1.95


class Mesh:
    def __init__(self):
        self.v, self.c, self.f = [], [], []

    def grid(self, rows):
        """rows: lists of (point, colour), all equally long."""
        first, wide = len(self.v), len(rows[0])
        for row in rows:
            for point, color in row:
                self.v.append(point)
                self.c.append([round(x) for x in color])
        for r in range(len(rows) - 1):
            for k in range(wide - 1):
                a, b, c, d = (first + (r + i) * wide + k + j for i, j in ((0, 0), (0, 1), (1, 1), (1, 0)))
                self.f += [(a, b, c), (a, c, d)]

    def write(self, path, name, material):
        normals = [[0.0, 0.0, 0.0] for _ in self.v]
        for a, b, c in self.f:
            u = [self.v[b][i] - self.v[a][i] for i in range(3)]
            w = [self.v[c][i] - self.v[a][i] for i in range(3)]
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            for i in (a, b, c):
                for k in range(3):
                    normals[i][k] += n[k]
        out = []
        for n in normals:
            size = math.sqrt(sum(x * x for x in n)) or 1
            out.append([round(x / size, 3) for x in n])
        data = {"name": name, "v": [[round(x, 3) for x in p] for p in self.v], "c": self.c, "n": out,
                "f": [[a, b, c, a, b, c] for a, b, c in self.f], "info": {"material": material, "double": True}}
        (path / f"{name}.json").write_text(json.dumps(data))
        print(name, len(self.f), "triangles")


def course(t, height, back):
    """Way of the water: 0..0.22 stream on top, then over the lip and down, thrown a little forward."""
    if t < 0.22:
        s = t / 0.22
        return height + 0.6 * (1 - s), back * (1 - s)
    s = (t - 0.22) / 0.78
    return height * (1 - s ** 1.25), -5.5 * s ** 0.55 - 0.8 * s


def main():
    path, height, width = Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    path.mkdir(parents=True, exist_ok=True)
    rng = random.Random(4)
    back = Mesh()
    rows, columns = 34, 26
    grid = []
    for r in range(rows + 1):
        t = r / rows
        y, z = course(t, height, 16)
        fall = max(0, (t - 0.22) / 0.78)
        spread = 0.72 + 0.28 * fall + (0.25 * (1 - t / 0.22) if t < 0.22 else 0)
        row = []
        for k in range(columns + 1):
            u = k / columns * 2 - 1
            edge = 1 + 0.10 * wave(fall * 9, 3 if u > 0 else 8) * abs(u)
            x = u * width / 2 * spread * edge
            fold = wave(u * 9, 1.7) * 0.7 * min(1, fall * 4)
            streak = 0.5 + 0.5 * wave(u * 14 + fall * 0.8, 5)
            color = mix(DEEP, MID, streak * 0.9 + fall * 0.25)
            if t < 0.2:
                color = mix(DEEP, MID, 0.25 + 0.3 * streak)
            row.append(([x, y - (abs(u) ** 6) * 0.8, z + fold - abs(u) ** 4 * -1.2], mix(color, WHITE, max(0, fall - 0.75) * 2.2)))
        grid.append(row)
    back.grid(grid)
    back.write(path, "fall_back", "SmoothPlastic")

    front = Mesh()
    for index in range(30):
        u = -0.92 + 1.84 * (index + 0.5) / 30 + rng.uniform(-0.05, 0.05)
        start, end = rng.choice([0.0, 0.05, 0.2, 0.35, 0.5, 0.6]), 0
        end = min(1.0, start + rng.uniform(0.3, 0.7))
        broad = width * rng.uniform(0.012, 0.034)
        grid = []
        for r in range(15):
            s = start + (end - start) * r / 14
            y, z = course(0.22 + 0.78 * s, height, 16)
            thin = math.sin(math.pi * min(1, (r + 0.35) / 14.5)) ** 0.6
            here = broad * thin * (0.7 + 0.9 * s)
            x = u * width / 2 * (0.72 + 0.28 * s) + wave(s * 5, index) * 0.35
            tone = mix(MID, WHITE, 0.65 + 0.35 * wave(s * 7, index * 1.9))
            grid.append([([x - here, y, z - 0.62], mix(tone, MID, 0.5)), ([x, y, z - 0.72 - 0.08 * thin], tone), ([x + here, y, z - 0.62], mix(tone, MID, 0.5))])
        front.grid(grid)
    front.write(path, "fall_front", "SmoothPlastic")

    foam = Mesh()
    for ring in range(4):
        for piece in range(9 + ring * 5):
            angle = piece / (9 + ring * 5) * math.tau + rng.uniform(-0.15, 0.15)
            radius = 0.62 + ring * 0.38
            length = rng.uniform(0.16, 0.42)
            if rng.random() < 0.12 * ring:
                continue
            grid = []
            for r in range(7):
                a = angle + length * (r / 6 - 0.5)
                thick = (1.5 - ring * 0.3) * math.sin(math.pi * (r + 0.4) / 6.8) * rng.uniform(0.7, 1.2)
                far = width / 2 * radius + wave(a * 5, ring) * 0.5
                point = lambda q: [math.cos(a) * q * 1.05, 0.05 + 0.02 * ring, math.sin(a) * q * 0.75 - 5]
                grid.append([(point(far - thick / 2), WHITE), (point(far + thick / 2), WHITE)])
            foam.grid(grid)
    foam.write(path, "foam", "SmoothPlastic")


main()
