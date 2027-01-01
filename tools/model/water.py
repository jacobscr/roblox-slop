"""The three pieces every waterfall is made of, written straight as mesh JSON (no Blender needed).

  python tools/model/water.py OUT_DIR

water_core   dense strand: four fibres that leave the lip as one body, split, cross and join again, splinters beside them
water_veil   thin veil: single threads with much air between them
water_foam   torn foam where the water hits: a broken ring, tongues, loose flakes; lies on the water
Made once and used for every fall: tools/falls.py scales them from ledge to ledge. Below all numbers are shares of SIZE.
Origin of a strand: the lip, middle. The water leaves level towards -Z (front) and falls as a parabola: out = s, down = s * s.
Origin of the foam: the spot that is hit, on the water.
"""
import json
import math
import random
import sys
from pathlib import Path

DEEP, MID, WHITE = (74, 118, 122), (146, 184, 184), (236, 244, 242)
SIZE = {"water_core": (4.0, 18.0, 5.0), "water_veil": (4.0, 18.0, 5.0), "water_foam": (4.0, 1.0, 4.0)}  # across, down, out; for the foam radius, height, radius


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def water(tone):
    return mix(DEEP, MID, tone * 2) if tone < 0.5 else mix(MID, WHITE, tone * 2 - 1)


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
                self.f += [t for t in ((a, b, c), (a, c, d)) if self.area(t) > 1e-7]

    def area(self, t):
        u, w = ([self.v[t[k]][i] - self.v[t[0]][i] for i in range(3)] for k in (1, 2))
        return math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])

    def write(self, folder, name):
        scale = SIZE[name]
        v = [[p[i] * scale[i] for i in range(3)] for p in self.v]
        normals = [[0.0, 0.0, 0.0] for _ in v]
        for t in self.f:
            u, w = ([v[t[k]][i] - v[t[0]][i] for i in range(3)] for k in (1, 2))
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            if n[1] - n[2] < 0:  # front and upper side
                n = [-k for k in n]
            for i in t:
                normals[i] = [a + b for a, b in zip(normals[i], n)]
        out = []
        for n in normals:
            size = math.hypot(*n) or 1
            n = [n[0] / size, abs(n[1]) / size + 0.35, n[2] / size]  # a little sky light, so the shadow side is not black
            size = math.hypot(*n)
            out.append([round(k / size, 3) for k in n])
        data = {"name": name, "v": [[round(k, 3) for k in p] for p in v], "c": self.c, "n": out, "f": [[*t, *t] for t in self.f],
                "info": {"material": "SmoothPlastic", "double": True}}
        (Path(folder) / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
        print("MODEL", name, "triangles", len(self.f))


def on_arc(s, x, lift=0.0):
    """A point of the falling water: s = 0 lip, 1 end; below 0 the stream that comes to the lip, sinking into the river."""
    if s < 0:
        return (x, -0.012 - 0.05 * s * s, -s - lift * 0.3)
    return (x, -s * s - 0.004, -s - lift)


def thread(mesh, steps, place, half, tone, lift=0.0, bulge=0.0):
    """One fibre: middle, half width and tone as functions of s. With a bulge it is round in front."""
    rows = []
    for s in steps:
        x, w = place(s), half(s)
        if bulge:
            rows.append([(on_arc(s, x + side * w, lift + bulge * (1 - side * side) * min(w * 8, 1)), water(tone(s, side))) for side in (-1, 0.12, 1)])
        else:
            rows.append([(on_arc(s, x + side * w, lift), water(tone(s, side))) for side in (-1, 1)])
    mesh.grid(rows)


def core(seed=5):
    rng, mesh = random.Random(seed), Mesh()
    levels = [-0.3, -0.06, 0.12, 0.28, 0.43, 0.57, 0.71, 0.86, 1.0]
    # where the middle of each fibre is at these levels, and how wide it is: 1 and 2 join at 0.57 and part again, 4 wanders off and runs dry
    ways = [(-0.33, -0.34, -0.35, -0.33, -0.26, -0.19, -0.27, -0.36, -0.38),
            (-0.1, -0.1, -0.09, -0.08, -0.1, -0.12, -0.05, 0.0, -0.08),
            (0.12, 0.12, 0.12, 0.15, 0.21, 0.25, 0.19, 0.13, 0.2),
            (0.35, 0.35, 0.35, 0.38, 0.42, 0.46, 0.46, 0.42, 0.41)]
    wide = [(0.02, 0.15, 0.14, 0.09, 0.07, 0.1, 0.08, 0.05, 0.03),
            (0.03, 0.14, 0.14, 0.12, 0.1, 0.13, 0.15, 0.13, 0.085),
            (0.01, 0.14, 0.13, 0.11, 0.13, 0.08, 0.07, 0.11, 0.04),
            (0.02, 0.14, 0.12, 0.07, 0.05, 0.06, 0.045, 0.03, 0.0)]
    bright = (0.42, 0.72, 0.5, 0.62)
    for i in range(4):
        rows = []
        for n, s in enumerate(levels):
            x, w = ways[i][n] + rng.uniform(-0.012, 0.012), wide[i][n]
            at = s + (0.0, 0.1, 0.04, 0.16)[i] if n == 0 else s - (0.03, 0, 0.05, 0.08)[i] if n == 8 else s  # no straight line where they begin and end
            row = []
            for side in (-1, 0.1, 1):
                ragged = 1 + (rng.uniform(-0.3, 0.3) if side and s > 0.05 else 0)
                tone = bright[i] - 0.12 + 0.2 * max(s, 0) + 0.3 * (w > 0.11 and s > 0.45) + (0.16 if side == 0.1 else -0.1) + rng.uniform(-0.12, 0.12)
                row.append((on_arc(at, x + side * w * ragged, 0.05 * (i % 2) + (0.055 if side == 0.1 and s > 0 else 0)), water(tone)))
            rows.append(row)
        mesh.grid(rows)
    for at, way, first, last, w in ((-0.5, 0.05, 0.2, 0.66, 0.026), (0.53, -0.02, 0.42, 0.92, 0.03), (-0.47, -0.05, 0.62, 1.0, 0.02)):
        steps = [first + (last - first) * k / 3 for k in range(4)]
        t = lambda s: (s - first) / (last - first)
        thread(mesh, steps, lambda s: at + way * t(s), lambda s: w * max(math.sin(math.pi * min(0.02 + t(s) * 0.98, 1)), 0) ** 0.7, lambda s, side: 0.7 + 0.2 * t(s), lift=0.07)
    return mesh


def veil(seed=3):
    rng, mesh = random.Random(seed), Mesh()
    # middle at the lip and at the end, from, to, width
    for at, to, first, last, w in ((-0.27, -0.33, -0.3, 0.8, 0.13), (0.03, 0.08, -0.3, 1.0, 0.085), (0.3, 0.33, -0.25, 0.62, 0.12), (0.24, 0.2, 0.48, 1.0, 0.1),
                                   (-0.22, -0.17, 0.66, 1.0, 0.09), (-0.45, -0.49, 0.1, 1.0, 0.02), (0.46, 0.5, -0.2, 0.9, 0.018), (-0.1, -0.07, 0.2, 0.75, 0.022)):
        n = 7 if last - first > 0.8 else 4
        steps = [first + (last - first) * k / n for k in range(n + 1)]
        seed_ = rng.uniform(0, 9)
        torn = {s: rng.uniform(0.45, 1.3) for s in steps}
        end = lambda s: min((s - first) / (last - first) * 6 + (0.6 if first < 0 else 0), (last - s) * 7 + (0.5 if last == 1 else 0), 1)
        thread(mesh, steps, lambda s: at + (to - at) * max(s, 0) + 0.022 * math.sin(s * 9 + seed_), lambda s: max(w * torn[s] * end(s), 0.0005),
               lambda s, side: 0.55 + 0.35 * max(s, 0) + 0.12 * side * math.sin(s * 7 + seed_), lift=rng.uniform(-0.04, 0.05))
    return mesh


def foam(seed=8):
    """Lies at y 0, in the middle a hump of white water; front -Z."""
    rng, mesh = random.Random(seed), Mesh()
    n = 14
    jag = [1 + 0.16 * math.sin(3 * a + 1) + 0.1 * math.sin(5 * a + 2) + (0.14 if k % 5 == 2 else -0.1 if k % 5 in (0, 4) else 0.02) + rng.uniform(-0.05, 0.05) for k, a in ((k, 2 * math.pi * k / n) for k in range(n))]
    torn = {3, 8, 12}  # here the ring is broken
    rows = []
    for far, high, tone in ((0.12, 0.3, 1.0), (0.38, 0.42, 1.0), (0.66, 0.1, 0.9), (0.92, 0.02, 0.6)):
        row = []
        for k in range(n + 1):
            a, j = 2 * math.pi * k / n, jag[k % n]
            r = far * (1 if far < 0.3 else j) * (0.8 if k % n in torn and far > 0.5 else 1)
            bump = high * (0.6 + 0.8 * abs(math.sin(k * 1.9))) if far < 0.6 else high
            row.append(((math.cos(a) * r, bump, math.sin(a) * r), water(tone - 0.16 * (k % 3 == 1) * (far > 0.3))))
        rows.append(row)
    mesh.grid(rows)
    for k in range(6):  # flakes that drift off, most of them downstream
        a = -math.pi / 2 + rng.uniform(-1.9, 1.9)
        r, size, turn = rng.uniform(1.08, 1.5), rng.uniform(0.05, 0.13), rng.uniform(0, 6)
        at = (math.cos(a) * r, math.sin(a) * r)
        ring = [((at[0] + math.cos(turn + q * 1.257) * size * rng.uniform(0.6, 1.5), 0.015, at[1] + math.sin(turn + q * 1.257) * size * rng.uniform(0.5, 1.0)), water(0.62 + 0.2 * rng.random())) for q in range(5)]
        mesh.grid([[ring[0], ring[1]], [ring[4], ring[2]]])
        first = len(mesh.v)
        mesh.v += [ring[4][0], ring[2][0], ring[3][0]]
        mesh.c += [[round(x) for x in ring[q][1]] for q in (4, 2, 3)]
        mesh.f.append((first, first + 1, first + 2))
    return mesh


def main(folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    core().write(folder, "water_core")
    veil().write(folder, "water_veil")
    foam().write(folder, "water_foam")


if __name__ == "__main__":
    main(sys.argv[1])
