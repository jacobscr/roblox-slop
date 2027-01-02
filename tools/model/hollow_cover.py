"""Crystal Hollow: the cover of the catch grounds, light enough to stand in hundreds (names as in tools/hollow4/cover.luau).
blender -b --factory-startup --python tools/model/hollow_cover.py -- OUT_DIR [names]
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import hollow as w
from hollow import CYAN, FERN, R, SHARD, TAU, UP, V, f, flat, solid, straw

STALK = (w.rgb(30, 58, 66), w.rgb(42, 84, 92), w.rgb(60, 112, 118), w.rgb(84, 146, 146), w.rgb(120, 186, 180), w.rgb(176, 226, 214))  # a step lighter than the shards between them


def stalks(seed, tufts, tall, reach, each):
    """Hip-high stalks of crystal in narrow tufts, all a little out of plumb; a few tips glow."""
    body, tips, rng = R.Basalt(seed), R.Basalt(seed), random.Random(seed)
    for i in range(tufts):
        a, far = i * 2.39996 + rng.uniform(-0.3, 0.3), math.sqrt((i + 0.35) / tufts) * reach
        x, y, big = math.cos(a) * far, math.sin(a) * far, tall * rng.uniform(0.7, 1.15)
        n = each + rng.randint(-1, 1)
        for j in range(n):
            b, out = j * 2.39996 + i, (j / n) ** 0.8
            way = V((math.cos(b), math.sin(b), 0)) * (0.06 + 0.5 * out) + V((0.10, -0.06, 0)) + UP
            long = big * (1 - 0.55 * out) * rng.uniform(0.85, 1.1)
            foot = V((x + math.cos(b) * 0.3 * out, y + math.sin(b) * 0.3 * out, -0.3))
            thick = (0.10 + 0.03 * big) * rng.uniform(0.7, 1.15)
            straw(body, None, foot, way, long, thick, rng, STALK)
            if j == 0 and i % 2 == 0:
                straw(tips, None, foot + way.normalized() * long * 0.80, way, long * 0.215, thick * 0.92, rng, (CYAN[1], CYAN[4], CYAN[5]))
    tips.c = [CYAN[5] if i % 2 else CYAN[4] for i in range(len(tips.c))]
    return body, tips


def gh_bed_shard_a():
    body, tips = stalks(301, 7, 4.3, 2.5, 5)
    return {"body": (flat(solid(body, "Body")), "SmoothPlastic"), "core": (flat(solid(tips, "Tips")), "Neon")}


def gh_bed_shard_b():
    body, _ = stalks(307, 6, 3.5, 2.6, 5)
    return {"body": (flat(solid(body, "Body")), "SmoothPlastic")}


def gh_bed_shard_far():
    body, _ = stalks(311, 5, 4.2, 2.4, 1)
    return {"body": (flat(solid(body, "Body")), "SmoothPlastic")}


def gh_bed_cap():
    """Small mushrooms shoulder to shoulder, knee- to hip-high."""
    rng, rows = random.Random(317), []
    for i in range(6):
        a, far = i * 2.39996, math.sqrt((i + 0.2) / 6) * 2.3
        high = rng.choice((3.3, 2.5, 1.7)) * rng.uniform(0.85, 1.1)
        rows.append((math.cos(a) * far, math.sin(a) * far, high, 0.55 + 0.33 * high, 0.10 + 0.045 * high, math.cos(a) * 0.1, math.sin(a) * 0.1))
    return w.caps(317, rows)


def gh_bed_cap_far():
    """From afar: caps as shallow cones on a stick."""
    b, rng = R.Basalt(331), random.Random(317)
    for i in range(6):
        a, far = i * 2.39996, math.sqrt((i + 0.2) / 6) * 2.3
        high = rng.choice((3.3, 2.5, 1.7)) * rng.uniform(0.85, 1.1)
        wide, x, y = 0.55 + 0.33 * high, math.cos(a) * (far + 0.1 * high), math.sin(a) * (far + 0.1 * high)
        top = V((x, y, high + wide * 0.34))
        rim = [V((x + math.cos(q * TAU / 6) * wide, y + math.sin(q * TAU / 6) * wide, high - 0.05)) for q in range(6)]
        for q in range(6):
            b.face([rim[q], rim[(q + 1) % 6], top], [w.CAP_RIM, w.CAP_RIM, w.CAP_TOP])
            b.face([rim[(q + 1) % 6], rim[q], V((x, y, high - 0.15))], [w.GILL[1], w.GILL[1], w.GILL[0]])
        t = 0.16
        for q in range(3):
            u, v = q * TAU / 3, (q + 1) * TAU / 3
            p = [V((x + math.cos(u) * t, y + math.sin(u) * t, -0.3)), V((x + math.cos(v) * t, y + math.sin(v) * t, -0.3)), V((x + math.cos(v) * t, y + math.sin(v) * t, high)), V((x + math.cos(u) * t, y + math.sin(u) * t, high))]
            b.face(p, [w.STALK[0], w.STALK[0], w.STALK[2], w.STALK[2]])
    return {"": (flat(solid(b, "Far")), "SmoothPlastic")}


def gh_fern_far():
    s = f.Skin(337)
    for i in range(7):
        a = i * 2.39996
        way, size, out = f.polar(a), 4.2 * s.rng.uniform(0.8, 1.1), 0.4 + 0.45 * i / 7
        path = [way * (0.1 + size * out * t) + UP * (size * (0.95 * t - (0.25 + 0.5 * i / 7) * t * t)) for t in (0, 0.35, 0.7, 1.0)]
        s.strip(path, (-math.sin(a), math.cos(a), 0), 1.5, [FERN[0], FERN[1], FERN[2], FERN[2]], V((math.cos(a), math.sin(a), 1)).normalized())
    return {"leaves": (s.object("FernFar"), "Grass")}


def gh_reed_far():
    s = f.Skin(347)
    for i in range(11):
        a, far = i * 2.39996, 2.5 * math.sqrt((i + 0.3) / 11)
        foot, high = V((math.cos(a) * far, math.sin(a) * far * 0.7, -0.5)), s.rng.uniform(3.4, 5.2)
        lean = V((math.cos(a), math.sin(a), 0)) * s.rng.uniform(0.2, 0.8)
        s.strip([foot, foot + lean * 0.4 + UP * high * 0.55, foot + lean + UP * high], (-math.sin(a), math.cos(a), 0), 0.42, [FERN[0], FERN[1], FERN[3]], V((math.cos(a), math.sin(a), 0.4)).normalized())
    return {"leaves": (s.object("ReedFar"), "Grass")}


MODELS = [gh_bed_shard_a, gh_bed_shard_b, gh_bed_shard_far, gh_bed_cap, gh_bed_cap_far, gh_fern_far, gh_reed_far]

if __name__ == "__main__":
    w.MODELS[:] = MODELS
    w.main()
