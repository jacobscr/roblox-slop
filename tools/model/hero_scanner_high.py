"""blender -b --factory-startup --python tools/model/hero_scanner_high.py -- OUT_DIR [3|4|5 ..] [--form]

The three best Scanners as hero pieces (docs/stil/heldenstuecke.md): "Sweep Radar", "Deep Dish", "Gimbal Array". Sister of hero_scanner.py (tiers 0 to 2),
whose forms and paints it uses. Templates: docs/konzept-art/scanner_N.png. Measures here are studs already, origin = middle of the grip (right = +X, up = +Y,
screen = +Z). Carried in the left hand, the screen looks back at the player.

Out: scanner_N.json + .png (one mesh, one texture), scanner_N_glow.json (Neon, vertex colours), scanner_N_rig.json (bones, poses, grip).
Bones: `antenna` turns about the upright mast in all three, `sweep` = beam on the screen.
  3  `pinion`, the little wheel of the motor, turns -GEAR times as fast
  4  `dish` tips in the fork, `leaf_1` .. `leaf_12` fold the dish (rest = folded, open = spread)
  5  `ring_big` nods in the cradle, `ring_mid` and `ring_small` spin freely, `core` spins in the small ring
--form = raw form only, no texture.

Wanted departures from the drawings:
  all  lower and closer together, so that the top stays beside the chin and the antenna clears the shoulder; every tier has its own grip
  3    the bar is balanced over its axis; a motor with a real pinion on the back drives the toothed ring; light runs round the neck of the horn; taped grip
  4    dish looks higher up (40 instead of 30 degrees); the three legs of the receiver stand on the hub, because the leaves fold; every leaf carries its own rib down its middle and has cut corners;
       the receiver stands higher, so that the leaves close to a bud under it; lit ring on the motor;
       carried, the bud stands nearly upright;
       pipes meet in a valve with a hand wheel on the back; grip of two bolted rubber cheeks
  5    cradle leans like the stand of a globe; the big ring turns with the mast and nods, the three dishes (of three sizes) ride on its free upper half,
       so that none ever hits the body; lit marks on its flanks; the back has a round cooler with a lit ring, out of the middle; grip in three sleeves between golden rings
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_beamer as b
import hero_scanner as q
import meadow_animals_a as m
from hero_beamer import BARE, DARK, FOIL, MIRROR, ORANGE, SOOT, TAU, TIN, WHITE, bar, block, metal, on, plate, put, sleeve, smooth, solid, tube, turn
from hero_scanner import DEEP, TEAL, ball, bumper, calm, grey, loaf, orange, plain, rounded, shine, slots, tag, white

A, hexa, lay, step, noise, line = np.array, m.hexa, h.lay, h.step, h.noise, h.line
NAMES = {3: "Sweep Radar", 4: "Deep Dish", 5: "Gimbal Array"}
AXES = q.AXES
b.SCALE, b.GRIP = {**b.SCALE, 3: 1, 4: 1, 5: 1}, {**b.GRIP, 3: (0, 0, 0), 4: (0, 0, 0), 5: (0, 0, 0)}
b.STROKES |= {"S": [(4, 5, 3, 6), (3, 6, 1, 6), (1, 6, 0, 5), (0, 5, 0, 4), (0, 4, 1, 3.2), (1, 3.2, 3, 2.8), (3, 2.8, 4, 2), (4, 2, 4, 1), (4, 1, 3, 0), (3, 0, 1, 0), (1, 0, 0, 1)], "3": [(0, 6, 4, 6), (4, 6, 4, 0), (1, 3, 4, 3), (0, 0, 4, 0)], "4": [(0, 6, 0, 2.5), (0, 2.5, 4, 2.5), (3, 4.5, 3, 0)], "5": [(4, 6, 0, 6), (0, 6, 0, 3.5), (0, 3.5, 2.8, 3.5), (2.8, 3.5, 4, 2.6), (4, 2.6, 4, 0.9), (4, 0.9, 2.8, 0), (2.8, 0, 0, 0)]}
COPPER = hexa("8c5434")
GEAR = 3  # teeth of the crown to teeth of the pinion


# Forms -------------------------------------------------------------------------------------------------------------------------


def lathe(row, paint, sides=24, way="z", at=(0, 0, 0), **o):
    """b.lathe that knows one way more: -z."""
    if way == "-z":
        return put(b.lathe(row, paint, sides, "z", **o), at, (180, 0, 0))[0]
    return b.lathe(row, paint, sides, way, at=at, **o)


def bolt(at, r=0.04, way="z", seed=0, color=DARK, high=0.04):
    """Six-sided head without a washer."""
    return lathe([(r, -0.012), (r, high), (0, high)], metal(color, 200 + seed, rub=0.9), 6, way, at=at, bevel=0)


def screw(at, r=0.035, way="z", seed=0, slot=30):
    def paint(s):
        a = math.radians(slot)
        return lay(metal(BARE * 0.85, 210 + seed, rub=0.6, oil=0.3)(s), SOOT, 0.9 * (s.fore > 0.5) * (1 - step(np.abs(s.x * math.sin(a) - s.y * math.cos(a)), 0.15 * r, 0.25 * r)))

    return lathe([(r, -0.012), (r * 0.85, 0.016), (0, 0.016)], paint, 10, way, at=at, bevel=0, angle=40)


def dash_(long, wide, color, high=0.008):
    """Flat lit mark, looks along +z, no back."""
    x, y = long / 2, wide / 2
    v = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)] + [(a * (x - 0.002), c * (y - 0.002), high) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return shine(solid(v, [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], None, None), color)


def gear(r, teeth, low, high, paint, deep=0.028, at=(0, 0, 0), phase=0.0, hole=0.0):
    """Toothed wheel about the upright axis, r = outside of the teeth."""
    part = TAU / teeth / 4

    def bite(v):
        k = np.round((np.arctan2(v[:, 1], v[:, 0]) - math.radians(phase)) / part) % 4
        far = np.hypot(v[:, 0], v[:, 1])
        return np.where(((far > r * 0.99) & (k > 1.5))[:, None], v * (1 - deep / r, 1 - deep / r, 1), v)

    return lathe([(hole, low), (r, low), (r, high), (hole, high)], paint, teeth * 4, "y", bevel=0, phase=phase, bend=bite, angle=35, at=at)


def arch(r, half, wide, a0, a1, n, paint, bevel=0.014):
    """Piece of a ring of square section in the xy plane."""
    c = bevel
    rows = [(r - half, -wide + c), (r - half + c, -wide), (r + half - c, -wide), (r + half, -wide + c), (r + half, wide - c), (r + half - c, wide), (r - half + c, wide), (r - half, wide - c)]
    v, f = b.grooves(rows, np.linspace(a0, a1, n + 1))

    def spot(p, nn, a):
        x, y, z = p.T
        far = np.hypot(x, y)
        return SimpleNamespace(x=x, y=y, z=z, d=z, r=far, g=np.degrees(np.arctan2(y, x)) % 360, fore=nn[:, 2], out=(nn[:, 0] * x + nn[:, 1] * y) / far, edge=np.sort(np.stack([half - np.abs(far - r), wide - np.abs(z)], axis=1), axis=1)[:, 1], nook=np.full(len(x), 9.0))

    return solid(v, f, spot, paint, angle=40)


def hoop(r, half, wide, paint, sides=48, bevel=0.012):
    """Whole ring of square section round z."""
    c = bevel
    return lathe([(r - half, 0), (r - half, -wide), (r + half - c, -wide), (r + half, -wide + c), (r + half, wide - c), (r + half - c, wide), (r - half, wide), (r - half, 0)], paint, sides, bevel=0, angle=40)


def polar(r, degrees, z=0.0):
    a = math.radians(degrees)
    return A((math.cos(a) * r, math.sin(a) * r, z))


def gold(seed=0, cuts=()):
    """Gilded sheet: one warm tone, a clear lighter band where the light falls."""
    skin = calm(FOIL * (1.0, 0.96, 0.85), seed, cuts=cuts)

    def paint(s):
        c = skin(s)
        t = s.n[:, 2] * 0.7 - s.n[:, 1] * 0.5
        return lay(lay(c, (1.0, 0.86, 0.52), 0.45 * step(t, 0.45, 0.6)), c * (0.72, 0.62, 0.5), 0.7 * step(-t, 0.3, 0.5))

    return paint


def rows_of(*pairs):
    """Paint by stretches along d: (up to, paint) ..."""

    def paint(s):
        c, free = np.zeros_like(s.p), np.ones(len(s.p), bool)
        for end, skin in pairs:
            here = free & (s.d <= end)
            c = np.where(here[:, None], skin(s), c)
            free &= ~here
        return c

    return paint


# Screen ---------------------------------------------------------------------------------------------------------------------------


def scope(r, rim, ring, dots, wedge, tier, inner=None):
    """Round radar glass let into a ring, looks along +z; richer from tier to tier. Returns body parts, lit parts that stand, lit parts that run with `sweep`."""

    def glass(s):
        t, x, y = s.r / r, s.x / r, s.y / r
        c = lay(np.broadcast_to(DEEP, s.p.shape), hexa("175a58"), 1 - step(t, 0.1, 0.95))
        lead = (wedge[0] - s.g) % 360
        c = lay(c, hexa("2a8f88"), 0.6 * (1 - step(lead, 40, 200)) * (t < 0.95))
        if tier == 4:  # lines of height of the land around
            land = np.sin(2.6 * x + 1.1 * y + 0.6) + np.sin(3.3 * y - 1.4 * x + 1.9) + 0.6 * np.sin(4.4 * x * y + 2.5 * x)
            slope = np.hypot(2.6 * np.cos(2.6 * x + 1.1 * y + 0.6), 3.3 * np.cos(3.3 * y - 1.4 * x + 1.9)) + 0.8
            c = lay(c, hexa("3fb5a8"), 0.75 * (1 - step(np.abs((land * 1.5) % 1 - 0.5) / slope, 0.018, 0.032)) * (t < 0.84))
        if tier == 5:
            spoke = np.abs((s.g + 15) % 30 - 15) / 57.3 * s.r
            c = lay(c, hexa("2c8b83"), 0.8 * (1 - step(spoke, 0.002, 0.004)) * (t < 0.80) * (t > 0.2))
        for k in {3: (0.34, 0.64, 0.93), 4: (0.45, 0.85), 5: (0.2, 0.4, 0.6, 0.8)}[tier]:
            c = lay(c, hexa("49c4b6"), 0.9 * line(s.r - r * k, 0.007))
        c = lay(c, hexa("34a097"), 0.8 * np.maximum(line(s.x, 0.0045), line(s.y, 0.0045)) * (t < 0.84))
        k = s.x * 0.62 + s.y * 0.78
        c = lay(c, (0.75, 0.93, 0.95), 0.26 * (1 - step(np.abs(k - r * 0.62), r * 0.10, r * 0.115)) * (s.x < r * 0.2) + 0.18 * (1 - step(np.abs(k - r * 0.42), r * 0.03, r * 0.04)) * (s.x < r * 0.1))
        return lay(c, SOOT, 0.85 * step(t, 0.95, 1.0))

    def frame(s):
        seal = (s.r < r + 0.0125) & (s.d > 0.0)
        c = ring(s)
        if inner is not None:
            c = np.where(((s.r < r + rim * 0.5) & (s.d > 0))[:, None], inner(s), c)
        c = np.where(seal[:, None], A(DARK) * 0.7, c)
        return lay(c, TEAL * 0.75, 0.85 * seal * (1 - step(s.r, r - 0.006, r + 0.0125)))

    lip = [(r + rim, -0.06), (r + rim, 0.045), (r + rim * 0.62, 0.085), (r + 0.018, 0.085), (r - 0.008, 0.012)]
    if inner is not None:
        lip[2:3] = [(r + rim * 0.62, 0.085), (r + rim * 0.5, 0.085), (r + rim * 0.46, 0.070)]
        lip[-2] = (r + 0.014, 0.070)
    lip[1:2] = [(r + rim, 0.035), (r + rim - 0.010, 0.050)]
    body = [lathe(lip, frame, 40 if tier != 4 else 36, bevel=0, angle=30), {**lathe([(r + 0.008, 0.02), (0, 0.024)], glass, 40 if tier != 4 else 36, bevel=0, angle=80), "lit": False, "fine": 1.9}]
    stand, run = [], []
    for x, y, k in dots:
        stand.append(shine(lathe([(k, 0), (k * 0.75, 0.012), (0, 0.016)], None, 10, bevel=0, angle=180, at=(x * r, y * r, 0.022)), (0.62, 1.0, 0.90)))
    stand.append(b.halo([(r * 0.905, 0.024), (r * 0.935, 0.038), (r * 0.965, 0.024)], [TEAL * 0.9, TEAL, TEAL * 0.9], 40))
    if tier > 3:  # lit marks of the compass
        for i in range(12 * (tier - 3)):
            long = 0.05 if i % 3 else 0.10
            stand += put(put(dash_(r * long, 0.009, TEAL * 0.85), (r * (0.89 - long / 2), 0, 0.023)), rot=(0, 0, i * 30 / (tier - 3)))
    edge, a0, wide = 0.0, *wedge
    for i, (share, tone) in enumerate(((0.26, 1.0), (0.34, 0.66), (0.40, 0.38))):
        part = wide * share
        far = [tuple(polar(r * 0.80, a)[:2]) for a in np.linspace(a0 - edge - part, a0 - edge, 4)]
        near = [tuple(polar(r * 0.045, a)[:2]) for a in (a0 - edge, a0 - edge - part)]
        run += put(shine(plate([*far, *near], 0.012, None, 0.003, back=False), lay(TEAL[None] * tone, (0.85, 1, 0.97), A([0.35 if i == 0 else 0.0]))), (0, 0, 0.035))
        edge += part
    return body, stand, run


def lamp(size, at, tone=1.0, seed=0):
    """Small lit bar in a black bed. Returns body, glow."""
    w, t = size
    return block((w + 0.035, t + 0.035, 0.03), metal(DARK * 0.8, seed, rub=0.4), 0.008, at), shine(block((w, t, 0.026), None, 0.006, A(at) + (0, 0, 0.012)), TEAL * tone)


# Grips: each one is held between y = -0.41 and 0.41 ----------------------------------------------------------------------------------


def taped(top):
    """3: band wound upwards in an overlapping spiral, steel shackle at the foot."""
    dark, pitch, n = metal(DARK, 62, rub=0.7), 0.118, 18
    row = ((0.0, 0.194), (0.45, 0.184), (0.88, 0.174))  # one lap of the band: starts on top of the one before, share of the lap and radius
    v, laps = [], 9
    for i in range(laps * n + 1):  # one line of points per step round the spiral
        a = i / n * TAU
        v += [(math.cos(a) * r, min(max(0.53 - (i / n + t) * pitch, -0.42), 0.42), -math.sin(a) * r) for t, r in row]
    c = len(row)
    f = [(i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j) for i in range(laps * n) for j in range(c - 1)]
    f += [(i * c + c - 1, (i + n) * c, (i + n + 1) * c, (i + 1) * c + c - 1) for i in range((laps - 1) * n)]

    def spot(p, nn, a):
        g = np.degrees(np.arctan2(-p[:, 2], p[:, 0])) % 360
        return SimpleNamespace(x=p[:, 0], y=p[:, 1], z=p[:, 2], d=p[:, 1], k=((0.53 - p[:, 1]) / pitch - g / 360) % 1, edge=np.full(len(p), 9.0), nook=np.full(len(p), 9.0))

    def band(s):
        c = bumper(64)(s)
        c = lay(c, c * 1.3 + 0.02, 0.8 * (1 - step(np.abs(s.k - 0.13), 0.02, 0.05)))  # hem of the band
        return lay(c, SOOT, 0.9 * step(s.k, 0.84, 0.90))

    parts = [lathe([(0, -top - 0.02), (0.215, -top - 0.02), (0.215, -0.52), (0.18, -0.505), (0.18, -0.46), (0.215, -0.445), (0.215, -0.405), (0.15, -0.395)], rows_of((-0.513, white(61)), (-0.452, orange(63)), (9, dark)), 20, "-y", bevel=0)]
    parts.append(solid(v, f, spot, band, angle=30))
    parts.append(lathe([(0.15, 0.395), (0.205, 0.41), (0.205, 0.50), (0.14, 0.54), (0, 0.54)], rows_of((0.45, orange(65)), (9, dark)), 20, "-y", bevel=0))
    parts.append(block((0.09, 0.08, 0.09), dark, 0.015, (0, -0.56, 0)))
    parts.append(tube([(0.0, -0.585, 0)] + [(math.sin(a) * 0.075, -0.645 - math.cos(a) * -0.06, 0) for a in np.radians(np.linspace(20, 340, 11))] + [(0.0, -0.585, 0)], 0.018, metal(TIN, 67, rub=0.6), 5, (False, False)))
    return parts


def cheeks(top):
    """4: two rubber cheeks bolted to a white spine, a round guard above and below."""
    belly = [(-0.01, -0.42), (0.003, -0.34), (0.006, -0.18), (0.024, -0.05), (0.025, 0.07), (0.010, 0.21), (-0.004, 0.34), (-0.014, 0.42)]
    ribs = lambda s: lay(bumper(64)(s), SOOT, 0.85 * line((s.y / 0.062) % 1 - 0.5, 0.13) * (np.abs(s.y) < 0.28) * (np.abs(s.x) > 0.075) * (np.abs(s.z) > 0.06))
    parts = [{**loaf(0.30, 0.34, 0.12, belly, ribs, bevel=0, arc=3), "fine": 1.2}]
    for z in (-1, 1):
        parts.append(bar((0.085, 0.84, 0.07), white(66, chips=0.3), 0.012, (0, 0, 0.180 * z)))
        parts += [bolt((0, y, 0.213 * z), 0.022, "z" if z > 0 else "-z", 3 + i, TIN * 0.8, 0.012) for i, y in enumerate((-0.27, 0.27))]
    for x in (-1, 1):
        parts += [screw((x * (0.150 if y > 0 else 0.153), y, 0), 0.034, "x" if x > 0 else "-x", 5 + i, 30 + 50 * i) for i, y in enumerate((-0.27, 0.27))]
    dark = metal(DARK, 62, rub=0.7)
    parts.append(lathe([(0, -top - 0.02), (0.20, -top - 0.02), (0.20, -0.475), (0.245, -0.465), (0.245, -0.415), (0.12, -0.405)], rows_of((-0.47, white(61)), (9, dark)), 18, "-y", bevel=0))
    parts.append(lathe([(0.12, 0.405), (0.235, 0.415), (0.235, 0.465), (0.195, 0.475), (0.195, 0.56), (0.17, 0.59), (0, 0.59)], rows_of((0.47, dark), (0.52, white(68)), (9, orange(69))), 18, "-y", bevel=0))
    parts.append(block((0.20, 0.02, 0.035), plain(SOOT), 0.004, (0, -0.588, 0)))  # slot for a coin: behind this lid are the batteries
    return parts


def sleeves(top):
    """5: three rubber sleeves between golden rings, a counterweight with a lit ring. Returns body, glow."""
    wide = lambda v: v * A((1, 1.10, 1))  # oval, deeper than broad
    dark = metal(DARK, 62, rub=0.7)

    def flute(s):
        c = bumper(64)(s)
        return lay(c, SOOT, 0.85 * line((s.g / 22.5) % 1 - 0.5, 0.12) * (s.nook > 0.03) * (s.edge > 0.035))

    parts = [lathe([(0, -top - 0.02), (0.20, -top - 0.02), (0.20, -0.50), (0.225, -0.49), (0.225, -0.425), (0.13, -0.41)], rows_of((-0.497, white(61)), (9, gold(63))), 20, "-y", bevel=0)]
    for i, d in enumerate((-0.285, 0.0, 0.285)):
        r = 0.178 + 0.012 * (i == 1)
        parts.append({**lathe([(0.13, d - 0.125), (r - 0.012, d - 0.122), (r, d - 0.07), (r + 0.004, d), (r, d + 0.07), (r - 0.012, d + 0.122), (0.13, d + 0.125)], flute, 18, "-y", bevel=0, bend=wide, angle=40), "fine": 1.1})
    for d in (-0.1425, 0.1425):
        parts.append(lathe([(0.13, d - 0.022), (0.186, d - 0.015), (0.186, d + 0.015), (0.13, d + 0.022)], gold(65), 18, "-y", bevel=0, bend=wide))
    foot = [(0.13, 0.41), (0.215, 0.425), (0.215, 0.475), (0.18, 0.48), (0.18, 0.505), (0.215, 0.51), (0.215, 0.60), (0.16, 0.655), (0, 0.655)]
    parts.append(lathe(foot, rows_of((0.478, gold(67)), (0.507, dark), (0.595, white(68)), (9, dark)), 20, "-y", bevel=0))
    return parts, [shine(lathe([(0.17, 0.483), (0.197, 0.483), (0.197, 0.502), (0.17, 0.502)], None, 20, "-y", bevel=0), TEAL)]


# Tier 3: Sweep Radar -----------------------------------------------------------------------------------------------------------------

BAR, BACK, SPAN = 1.20, 0.33, 50  # radius of the bend, place of its middle behind the axis, half angle
AXIS = -0.302  # the motor stands so far behind the mast
LIFT = 2.155  # height of the middle of the bar


def sweep_radar():
    dark, steel = metal(DARK, 3, rub=0.6), metal(TIN * 0.95, 5, rub=0.6, oil=0.3)
    out, glow = [], []
    # body: two white shells with a dark seal between, slightly wider
    shape = lambda g: [(x, y + 1.0) for x, y in ((-0.40 - g * 0.5, -0.42 - g), (0.40 + g * 0.5, -0.42 - g), (0.57 + g, -0.25 - g * 0.5), (0.57 + g, 0.21 + g * 0.5), (0.38 + g * 0.5, 0.42 + g), (-0.38 - g * 0.5, 0.42 + g), (-0.57 - g, 0.21 + g * 0.5), (-0.57 - g, -0.25 - g * 0.5))]
    marks = q.ticks((0.385, 0.685), 0.072, (-30, 30, 90, 150, 210), 0.028, 0.005)
    out += put(plate(shape(0), 0.20, white(5, [marks]), 0.05), (0, 0, 0.13)) + put(plate(shape(0), 0.20, white(7), 0.05), (0, 0, -0.13))
    out.append(plate(shape(0.022), 0.08, bumper(9), 0.018))
    eye, face = (0, 0.985), 0.23
    body, stand, run = scope(0.265, 0.095, plain(A(DARK) * 1.25), ((-0.45, 0.3, 0.026), (0.3, -0.5, 0.024), (-0.2, -0.35, 0.020), (0.52, -0.05, 0.018)), (84, 58), 3)
    place = lambda p: put(p, (*eye, face))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    # hood: five blades against the sun, each on its orange clip
    for a in (-64, -32, 0, 32, 64):
        blade = [put(plate([(-0.072, -0.115), (0.072, -0.115), (0.092, 0.070), (-0.092, 0.070)], 0.030, plain(A(DARK) * 1.15), 0.009), (0, 0.468, 0.135), (20, 0, 0))[0], bar((0.10, 0.06, 0.05), orange(13 + a, 0.3), 0.010, (0, 0.372, 0.085))]
        out += put(blade, (*eye, face), (0, 0, -a))
    # lower corners: two lamps on the left, a knob on the right
    for i in (0, 1):
        bed, light = lamp((0.05, 0.05), (-0.43 + 0.095 * i, 0.685 - 0.0 * i, face), (1, 0.55)[i], 15)
        out.append(bed)
        glow.append(light)
    out += put([lathe([(0.062, -0.01), (0.062, 0.05), (0.05, 0.068), (0, 0.068)], orange(17, 0.4), 16, bevel=0), block((0.014, 0.045, 0.014), white(18, chips=0), 0.003, (0, 0.03, 0.069))], (0.385, 0.685, face), (0, 0, -35))
    out += [screw((x * 0.455, 1.255, face), 0.028, "z", i, 30 + 40 * i) for i, x in enumerate((-1, 1))]
    # two bows to hold on to
    for x in (-1, 1):
        out.append(tube([(x * 0.52, 1.19, 0), (x * 0.70, 1.155, 0), (x * 0.735, 1.11, 0), (x * 0.735, 0.83, 0), (x * 0.70, 0.785, 0), (x * 0.52, 0.75, 0)], 0.042, dark, 8))
        out.append(lathe([(0.03, 0.845), (0.068, 0.855), (0.068, 0.87), (0.075, 0.97), (0.068, 1.07), (0.068, 1.085), (0.03, 1.095)], rows_of((0.868, dark), (1.072, orange(21 + x, 0.9)), (9, dark)), 14, "y", bevel=0, at=(x * 0.735, 0, 0)))
        out += [block((0.05, 0.10, 0.14), dark, 0.012, (x * 0.575, y, 0)) for y in (1.19, 0.75)]

    # mast: a white cone on a dark flange, the toothed ring turns on it
    out.append(lathe([(0.30, 1.40), (0.30, 1.455), (0.255, 1.465), (0.165, 1.63), (0.165, 1.645), (0.135, 1.65), (0.135, 1.69)], rows_of((1.46, dark), (1.6475, white(23)), (9, dark)), 24, "y", bevel=0))  # ends in the dark axle that stands in the toothed ring
    out += [bolt((math.sin(a) * 0.275, 1.455, math.cos(a) * 0.275), 0.018, "y", i, TIN * 0.8, 0.018) for i, a in enumerate(np.radians((45, 135, 225, 315)))]
    crown = lambda s: np.where((s.r > 0.185)[:, None], np.where((s.r > 0.207)[:, None], steel(s), orange(25, 0.5)(s)), dark(s))
    out += on("antenna", gear(0.235, 21, 1.668, 1.74, crown))
    out += on("antenna", lathe([(0.15, 1.73), (0.175, 1.735), (0.175, 1.79), (0, 1.79)], orange(27, 0.5), 20, "y", bevel=0))
    # motor on the back with its pinion in the teeth
    at = (0, 0, AXIS)
    out.append(lathe([(0, 1.06), (0.075, 1.06), (0.108, 1.09), (0.108, 1.50), (0.085, 1.53), (0.04, 1.545), (0.03, 1.545), (0.03, 1.66)], rows_of((1.10, dark), (1.20, white(29)), (1.27, orange(31, 0.5)), (1.48, white(29)), (1.546, dark), (9, steel)), 16, "y", bevel=0, at=at))
    out += [block((0.26, 0.055, 0.16), dark, 0.012, (0, y, -0.265)) for y in (1.145, 1.40)]
    out += on("pinion", gear(0.090, 7, 1.655, 1.752, steel, 0.028, at, 90 - 360 / 28 * 0.5))
    out.append(tube(smooth([(0.0, 1.07, AXIS), (0.0, 0.97, AXIS - 0.01), (0.04, 0.90, AXIS + 0.0), (0.05, 0.88, -0.25)], 4), 0.022, sleeve(ORANGE, 33, DARK, 0.03), 6, (False, False)))
    # back: real slots on the one side, name plate and hatch on the other
    out += put(slots(0.30, 0.34, 5, grey(35), 0.05, 0.035, rim=0.03), (0.33, 0.955, -0.235), (0, 180, 0))
    out += put(plate(rounded(0.30, 0.20, 0.03, arc=2), 0.03, white(37), 0.008), (-0.33, 1.03, -0.235), (0, 180, 0))
    out += [screw((-0.33 + x, 1.03, -0.25), 0.02, "-z", 6 + i, 15 + 60 * i) for i, x in enumerate((-0.115, 0.115))]
    out += put(tag("S-3", 0.34, 0.16, 0.108, A(DARK) * 1.1, WHITE, 39), (-0.325, 0.82, -0.235))
    out.append(lathe([(0.055, 0.0), (0.055, 0.03), (0.036, 0.045), (0, 0.045)], dark, 14, "-z", bevel=0, at=(0.05, 0.88, -0.225)))

    # the bar: curved grid in an orange frame
    place = lambda a: (math.sin(math.radians(a)) * BAR, BAR - BACK - math.cos(math.radians(a)) * BAR)
    angles = np.linspace(-SPAN, SPAN, 13)
    high = lambda a: 0.30 - 0.13 * abs(a / SPAN) ** 2
    spot = lambda a, k: (place(a)[0], k * high(a), place(a)[1] + 0.085 * k * k)
    grid = []
    for k, r, skin in ((1, 0.040, orange(43, 0.9)), (-1, 0.040, orange(45, 0.9)), (0, 0.027, white(47, chips=0.3)), (0.5, 0.019, white(49, chips=0.2)), (-0.5, 0.019, white(51, chips=0.2))):
        grid.append(tube([spot(a, k) for a in angles], r, skin, 8 if abs(k) == 1 else 6, (False, False)))
    for i, a in enumerate(angles[::2]):
        last = i in (0, 6)
        grid.append(tube([spot(a, k) for k in ((-1, -0.5, 0, 0.5, 1) if last else (-1, 0, 1))], 0.034 if last else 0.022, orange(53, 0.9) if last else white(55, chips=0.3), 8 if last else 6, (False, False)))
    for a in (-SPAN, SPAN):
        grid += [put(ball(0.046, dark, sides=10, rings=5), spot(a, k))[0] for k in (-1, 1)]
    # the wave guide behind it carries the grid on three brackets; two struts to the hub
    grid.append(block((0.66, 0.085, 0.07), white(57, [lambda s, c: lay(c, ORANGE, 1.0 * (np.abs(np.abs(s.x) - 0.255) < 0.035))]), 0.014, (0, 0.0, -BACK - 0.075)))
    for x in (-0.20, 0.0, 0.20):
        z = BAR - BACK - math.sqrt(BAR**2 - x * x)
        grid.append(block((0.045, 0.13, 0.10), dark, 0.010, (x, 0, z - 0.03)))
    grid += [tube([(x * 0.10, -0.34, -0.06), (x * 0.24, -0.03, -BACK - 0.06)], 0.022, dark, 7) for x in (-1, 1)]
    # hub, boom and horn: the horn looks into the grid, its light runs round the neck
    grid.append(block((0.24, 0.10, 0.34), grey(59), 0.022, (0, -0.335, -0.02)))
    grid += [bolt((x, -0.30, -0.02), 0.026, "y", 8, TIN * 0.8, 0.03) for x in (-0.07, 0.07)]
    grid.append(tube([(0, -0.335, 0.10), (0, -0.325, 0.27), (0, -0.19, 0.385), (0, -0.06, 0.385)], 0.036, dark, 8))
    horn = [lathe([(0.10, 0.10), (0.245, 0.0), (0.245, -0.03), (0.215, -0.03), (0.11, 0.055), (0, 0.055)], lambda s: np.where(((s.out < 0) | (s.d > 0.05) & (s.r < 0.1))[:, None], A(DARK) * 0.8, white(61)(s)), 4, bevel=0.008, phase=45, bend=lambda v: v * A((1, 0.72, 1)))]
    horn.append(block((0.13, 0.10, 0.06), dark, 0.010, (0, 0, 0.115)))
    horn.append(block((0.21, 0.17, 0.13), white(63), 0.030, (0, 0, 0.205)))
    horn.append(block((0.10, 0.10, 0.03), orange(65, 0.5), 0.012, (0, 0, 0.275)))
    grid += put(horn, (0, 0.0, 0.245))
    light = [put(shine(block((0.155, 0.118, 0.028), None, 0.008), TEAL), (0, 0.0, 0.245 + 0.120))[0]]
    light.append(shine(block((0.13, 0.09, 0.02), None, 0.005, (0, 0.0, 0.245 + 0.050)), TEAL))
    grid.append(tube(smooth([(0.05, -0.33, 0.12), (0.075, -0.33, 0.26), (0.08, -0.20, 0.42), (0.06, -0.06, 0.45)], 3), 0.016, sleeve(ORANGE, 67, DARK, 0.03), 6, (False, False)))
    up = lambda p: on("antenna", put(p, (0, LIFT, 0), (0, 24, 0)))
    out += up(grid)
    glow += up(light)
    out += taped(0.58)
    bones = [("root", None, (0, 0, 0), "handle, box and mast"), ("antenna", "root", (0, 1.70, 0), "toothed ring and radar bar, turns about the upright mast (y)"), ("pinion", "root", (0, 1.70, AXIS), f"wheel of the motor, turns about y, {GEAR} times as fast and the other way"), ("sweep", "root", (*eye, face), "beam on the screen, turns about z")]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    return out, glow, bones, {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, -60, 0)))}}


# Tier 4: Deep Dish -------------------------------------------------------------------------------------------------------------------

LEAVES, MOUTH, DEPTH = 12, 0.83, 0.36  # leaves, radius and depth of the dish
LOOK, YAW = 40, 20  # the dish looks so far up, and to the side
PIVOT, AHEAD = 1.76, 0.09  # height of the pins, the dish sits so far before them
KNEE = A((0.185, 0, 0.018))  # hinge of a leaf
FOLD = (58, -36, -10)  # folded to a bud: degrees up, about its own length, sideways
STAND = 36  # carried, the bud stands so much steeper than the open dish: seen on end it would be a pinwheel
RIB = 0.0  # the rib runs down the middle of its leaf
TAPER = 0.86  # the corners of a leaf are cut, otherwise twelve of them find no room in the bud


def bowl(r):
    return DEPTH * (r / MOUTH) ** 2


def one_leaf(k):
    """Sheet leaf along +x of the dish, three panes, rolled rim, its rib with a ball on the one edge."""
    half = lambda r: math.radians(180 / LEAVES) - 0.0015 / r
    radii = (0.185, 0.40, 0.62, MOUTH - 0.06, MOUTH)
    front, back = [], []
    for i, r in enumerate(radii):
        for u in (-1, 0, 1):
            a = u * half(r) * (TAPER if i == len(radii) - 1 else 1)
            front.append((r * math.cos(a), r * math.sin(a), bowl(r) + (0.016 if i == len(radii) - 1 else 0)))
            back.append((r * math.cos(a), r * math.sin(a), bowl(r) - (0.022 if i < len(radii) - 2 else 0.034)))
    n, c = len(radii), 3
    v, s0 = front + back, len(front)
    f = [(i * c + j, (i + 1) * c + j, (i + 1) * c + j + 1, i * c + j + 1) for i in range(n - 1) for j in range(c - 1)]
    f += [tuple(s0 + x for x in g[::-1]) for g in f]
    for j in range(c - 1):
        f += [((n - 1) * c + j + 1, (n - 1) * c + j, s0 + (n - 1) * c + j, s0 + (n - 1) * c + j + 1)]
    for i in range(n - 1):
        f += [((i + 1) * c, i * c, s0 + i * c, s0 + (i + 1) * c), (i * c + 2, (i + 1) * c + 2, s0 + (i + 1) * c + 2, s0 + i * c + 2)]

    def spot(p, nn, a):
        x, y, z = p.T
        r = np.hypot(x, y)
        return SimpleNamespace(x=x, y=y, z=z, r=r, d=r, fore=nn[:, 2], edge=np.minimum(MOUTH - r, 9), nook=np.full(len(r), 9.0), side=(math.radians(180 / LEAVES) - np.abs(np.arctan2(y, x))) * r)

    tip = ORANGE if k % 3 == 0 else WHITE
    tone = (1.0, 0.965, 1.02, 0.98)[k % 4]

    def paint(s):
        inside = s.fore > 0.2
        outer, mid = s.r > 0.64, (s.r > 0.42) & (s.r <= 0.64)
        pane = A(MIRROR) * tone
        c = np.where(outer[:, None], A(tip, float), np.where(mid[:, None], pane, A(WHITE, float) * tone))
        a = math.radians(360 * k / LEAVES + 15)  # one reflection of the sky across the whole dish
        glint = (s.x * math.cos(a) - s.y * math.sin(a)) * -0.55 + (s.x * math.sin(a) + s.y * math.cos(a)) * 0.83
        c = lay(c, (0.90, 0.97, 1.0), inside * mid * np.maximum(0.7 * (1 - step(np.abs(glint - 0.10), 0.075, 0.080)), 0.6 * (1 - step(np.abs(glint + 0.045), 0.016, 0.020))))
        c = lay(c, A(MIRROR) * (0.62, 0.72, 0.78), 0.55 * inside * mid * step(0.47 - s.r, 0, 0.03))
        behind = np.where(outer[:, None], A(tip, float) * 0.92, hexa("aab0b2"))
        c = np.where(inside[:, None], c, behind)
        c = c * (0.94 + 0.14 * step(s.n[:, 2], -0.1, 0.75))[:, None]
        for r in (0.42, 0.64):
            c = lay(lay(c, c * 1.15 + 0.06, 0.7 * line(s.r - r - 0.010, 0.004)), SOOT, 0.85 * line(s.r - r, 0.006))
        for r in (0.445, 0.615, 0.665):  # rivets beside the seams
            c = lay(c, A(DARK) * 1.2, 0.8 * (1 - step(np.hypot(s.r - r, s.side - 0.028), 0.006, 0.009)))
        c = lay(c, c * 0.55, 0.6 * (1 - step(s.side, 0.008, 0.016)))
        c = lay(c, BARE * 0.95, 0.75 * step(s.r, MOUTH - 0.012, MOUTH - 0.006) * (noise(s.p, 5, 90 + k, 1) > -0.1))  # rim rubbed bare in stretches
        return lay(c, c * 0.20 + TEAL * (0.55, 0.68, 0.68), 0.85 * inside * (1 - step(s.r, 0.16, 0.50)))  # light of the receiver

    edge = math.radians(180 / LEAVES)
    rib = [(r * math.cos(edge * k), r * math.sin(edge * k), bowl(r) - 0.036) for r, k in ((0.20, RIB), (0.42, RIB), (0.63, RIB), (MOUTH - 0.05, RIB), (MOUTH + 0.005, RIB * 0.87))]
    dark = metal(DARK, 71 + k, rub=0.6)
    parts = [{**solid(v, f, spot, paint, angle=40), "fine": 1.15}, tube(rib, [0.024, 0.022, 0.019, 0.017, 0.016], dark, 4, (False, False))]
    parts.append(ball(0.030, dark, A(rib[-1]) + (0.004, 0.0, 0.006), 6, 4))
    return parts


def leaf_turn(i, up, twist, lean=0):
    """Turn of leaf i about its hinge, in the axes of the dish."""
    a = turn((0, 0, 360 * i / LEAVES + 15))  # 15: a seam over each pin of the fork, no rib
    return a @ turn((0, -up, 0)) @ turn((twist, 0, 0)) @ turn((0, 0, lean)) @ a.T


def deep_dish():
    dark, copper = metal(DARK, 3, rub=0.6), metal(COPPER, 5, rub=0.5, oil=0.2)
    out, glow = [], []
    # body: white box between two dark plates
    mid = 0.88
    out.append(loaf(0.78, 0.50, 0.07, [(0, 0.60), (0, 1.17)], white(7), bevel=0))
    for y in (0.58, 1.19):
        out.append(loaf(0.78, 0.50, 0.07, [(0.0, y - 0.04), (0.035, y - 0.04), (0.035, y + 0.04), (0.0, y + 0.04)][1:-1] and [(0.015, y - 0.045), (0.035, y - 0.025), (0.035, y + 0.025), (0.015, y + 0.045)], dark, bevel=0, arc=2))
    eye, face = (0, mid), 0.25
    body, stand, run = scope(0.25, 0.075, orange(9, 0.25), ((-0.45, 0.3, 0.024), (0.3, -0.5, 0.022), (-0.2, -0.35, 0.018), (-0.62, -0.15, 0.016), (0.54, -0.10, 0.018)), (84, 66), 4)
    place = lambda p: put(p, (*eye, face))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    out += [put(bolt((0.288, 0, 0.055), 0.014, "z", i, TIN * 0.8, 0.018), (*eye, face), (0, 0, 45 + 90 * i))[0] for i in range(4)]
    for x in (-1, 1):
        bed, light = lamp((0.08, 0.03), (x * 0.315, 0.665, face), 1, 13)
        out.append(bed)
        glow.append(light)

    # two tanks in straps, copper pipes to the cooler under the toothed ring
    def tank(x):
        skin = rows_of((-0.285, dark), (-0.166, white(21 + x)), (-0.124, dark), (-0.066, white(21 + x)), (0.066, orange(23 + x, 0.8)), (0.124, white(21 + x)), (0.166, dark), (0.28, white(21 + x)), (9, dark))
        t = [lathe([(0, -0.325), (0.07, -0.32), (0.08, -0.285), (0.145, -0.215), (0.145, -0.168), (0.160, -0.160), (0.160, -0.130), (0.146, -0.122), (0.146, 0.122), (0.160, 0.130), (0.160, 0.160), (0.145, 0.168), (0.145, 0.215), (0.055, 0.285), (0.055, 0.33)], skin, 16, "y", bevel=0, angle=40)]
        t += [bar((0.14, 0.06, 0.12), dark, 0.012, (-x * 0.13, y, 0)) for y in (-0.15, 0.15)]
        return put(t, (x * 0.575, 0.89, 0))

    for x in (-1, 1):
        out += tank(x)
        out.append(tube([(x * 0.575, 1.20, 0), (x * 0.575, 1.265, 0), (x * 0.553, 1.307, 0), (x * 0.51, 1.328, 0), (x * 0.45, 1.328, 0), (x * 0.407, 1.307, 0), (x * 0.385, 1.265, 0), (x * 0.385, 1.21, 0)], 0.028, copper, 5, (False, False)))
        out.append(lathe([(0.03, 1.215), (0.046, 1.215), (0.046, 1.255), (0.03, 1.255)], orange(27), 6, "y", bevel=0, at=(x * 0.386, 0, 0)))

    # back: the pipes of both tanks meet in a valve with a hand wheel; round holes for the warmth; name plate
    out.append(tube(smooth([(-0.575, 1.035, -0.13), (-0.56, 1.035, -0.24), (-0.46, 1.035, -0.305), (-0.30, 1.035, -0.31), (0.30, 1.035, -0.31), (0.46, 1.035, -0.305), (0.56, 1.035, -0.24), (0.575, 1.035, -0.13)], 2), 0.031, copper, 5, (False, False)))
    out += [lathe([(0.03, x - 0.025), (0.048, x - 0.025), (0.048, x + 0.025), (0.03, x + 0.025)], orange(29), 6, "x", bevel=0, at=(0, 1.035, -0.31)) for x in (-0.19, 0.19)]
    out.append(block((0.20, 0.15, 0.12), grey(31), 0.025, (0, 1.035, -0.30)))
    wheel = [lathe([(0.026, 0.0), (0.026, 0.10), (0, 0.10)], dark, 10, bevel=0.005)]
    wheel.append(lathe([(0.105, 0.07), (0.122, 0.055), (0.139, 0.07), (0.139, 0.09), (0.122, 0.105), (0.105, 0.09), (0.105, 0.07)], orange(33, 0.9), 16, bevel=0, angle=80))
    wheel += [put(bar((0.10, 0.026, 0.022), orange(35, 0.5), 0.006, (0.062, 0, 0.08)), rot=(0, 0, a))[0] for a in (90, 210, 330)]
    out += put(wheel, (0, 1.035, -0.35), (0, 180, 0))
    out += put(slots(0.28, 0.15, 3, grey(37), 0.05, 0.035, rim=0.025), (0.19, 0.715, -0.255), (0, 180, 0))
    out += put(tag("S-4", 0.34, 0.165, 0.108, A(DARK) * 1.1, WHITE, 39), (-0.195, 0.728, -0.25))

    # toothed ring, collar and fork
    out.append(lathe([(0.30, 1.22), (0.30, 1.243), (0.245, 1.243), (0.245, 1.262)], rows_of((1.2425, grey(41)), (9, dark)), 18, "y", bevel=0))  # ends in the dark axle of the toothed ring
    crown = lambda s: np.where((s.r > 0.262)[:, None], metal(TIN * 0.9, 43, rub=0.6)(s), dark(s))
    top = [gear(0.335, 20, 1.25, 1.31, crown, 0.03), lathe([(0.25, 1.30), (0.25, 1.37), (0.215, 1.395), (0, 1.395)], rows_of((1.317, white(45)), (1.342, orange(46, 0.4)), (9, white(45))), 24, "y", bevel=0)]
    for x in (-1, 1):
        top.append(tube([(x * 0.14, 1.36, 0), (x * 0.20, 1.41, 0), (x * 0.335, 1.545, 0), (x * 0.335, PIVOT, 0)], 0.055, white(47 + x), 4, phase=0.5))
        top.append(bar((0.115, 0.05, 0.115), orange(49, 0.6), 0.010, (x * 0.335, 1.60, 0)))
        top.append(lathe([(0, 0.275), (0.085, 0.275), (0.085, 0.380), (0.070, 0.395), (0, 0.395)], dark, 12, "x" if x > 0 else "-x", bevel=0, at=(0, PIVOT, 0)))
        top.append(lathe([(0.05, 0.38), (0.05, 0.42), (0.04, 0.43), (0, 0.43)], orange(51, 0.5), 6, "x" if x > 0 else "-x", bevel=0, at=(0, PIVOT, 0)))
    D = turn((0, YAW, 0)) @ turn((-LOOK, 0, 0))
    place = lambda p: (turn((0, YAW, 0)) @ (turn((-LOOK, 0, 0)) @ (A(p, float) + (0, 0, AHEAD)))) + (0, PIVOT, 0)
    out += on("antenna", put(top, rot=(0, YAW, 0)))

    # hub of the dish with the amplifier behind it, receiver on three legs
    hub = [lathe([(0, -0.10), (0.15, -0.10), (0.205, -0.045), (0.205, -0.012), (0.17, 0.03), (0.17, 0.045), (0, 0.045)], dark, 20, bevel=0)]
    hub.append(lathe([(0, -0.285), (0.10, -0.285), (0.135, -0.255), (0.135, -0.09)], rows_of((-0.255, dark), (-0.215, white(55)), (-0.165, orange(56, 0.5)), (9, white(55))), 18, bevel=0))
    hub.append(lathe([(0.055, -0.28), (0.055, 0.28)], dark, 10, "x", bevel=0, at=(0, 0, -AHEAD)))
    hub += [put(bar((0.022, 0.06, 0.13), grey(57), 0.006, (0, 0.155, -0.17)), rot=(0, 0, a))[0] for a in (0, 36, -36, 144, -144)]
    hub.append(lathe([(0.055, 0.04), (0.055, 0.09), (0.030, 0.11), (0.030, 0.24), (0.040, 0.25), (0.030, 0.285), (0, 0.285)], rows_of((0.095, grey(58)), (9, copper)), 10, bevel=0))
    for a in (90, 210, 330):
        hub += put([tube([(0.125, 0, 0.03), (0.118, 0, 0.17), (0.070, 0, 0.62), (0.070, 0, 0.84)], 0.018, metal(DARK, 59, rub=0.6), 5, (False, False)), bar((0.05, 0.06, 0.03), orange(60, 0.4), 0.008, (0.122, 0, 0.050))], rot=(0, 0, a))
    up = 0.25  # the receiver stands so high that the folded leaves close under it
    head = [(0, 0.555), (0.095, 0.555), (0.125, 0.575), (0.125, 0.580), (0.098, 0.585), (0.098, 0.627), (0.140, 0.632), (0.140, 0.70), (0.112, 0.745), (0.055, 0.76), (0.055, 0.785), (0, 0.785)]
    hub += put(lathe(head, rows_of((0.630, dark), (0.685, white(61)), (9, orange(62, 0.6))), 18, bevel=0), (0, 0, up))
    out += on("dish", put(hub, place((0, 0, 0)), matrix=D))
    light = put([lathe([(0.097, 0.588), (0.122, 0.588), (0.122, 0.624), (0.097, 0.624)], None, 18, bevel=0), lathe([(0, 0.508), (0.042, 0.522), (0.056, 0.557)], None, 12, bevel=0, angle=180)], (0, 0, up))
    light.append(lathe([(0.130, -0.250), (0.147, -0.246), (0.147, -0.226), (0.130, -0.222)], None, 18, bevel=0))  # for the night: a ring on the motor
    glow += on("dish", put([shine(p, TEAL) for p in light], place((0, 0, 0)), matrix=D))
    bones = [("root", None, (0, 0, 0), "handle, box and tanks"), ("antenna", "root", (0, 1.28, 0), "toothed ring, fork and dish, turns about the upright mast (y)"), ("dish", "antenna", (0, PIVOT, 0), "dish, tips in the fork about its two pins"), ("sweep", "root", (*eye, face), "beam on the screen, turns about z")]
    rest = {"antenna": [0, 0, 0], "dish": b.to_game(turn((0, YAW, 0)) @ turn((-STAND, 0, 0)) @ turn((0, -YAW, 0))), "sweep": [0, 0, 0]}
    for i in range(LEAVES):
        r = turn((0, 0, 360 * i / LEAVES + 15))
        out += on(f"leaf_{i + 1}", put(put(one_leaf(i), matrix=r), place((0, 0, 0)), matrix=D))
        bones.append((f"leaf_{i + 1}", "dish", tuple(place(r @ KNEE)), "leaf of the dish, turns in its hinge"))
        rest[f"leaf_{i + 1}"] = b.to_game(D @ leaf_turn(i, *FOLD) @ D.T)
    out += cheeks(0.54)
    return out, glow, bones, {"rest": rest, "open": {n: [0, 0, 0] for n in rest}}


# Tier 5: Gimbal Array ----------------------------------------------------------------------------------------------------------------

HEART = 2.0  # height of the core
LEAN = 20  # the axis of the cradle leans like that of a globe
CRADLE, BIG, MIDDLE, SMALL = 0.795, 0.66, 0.54, 0.42
T_BIG = turn((0, 0, LEAN))  # x = axis in the cradle
T_MID = T_BIG @ turn((0, 0, 92)) @ turn((52, 0, 0))  # x = axis in the big ring
T_SMALL = T_MID @ turn((0, 0, 90)) @ turn((-58, 0, 0))  # x = axis in the middle ring
T_CORE = T_SMALL @ turn((0, 0, 90)) @ turn((25, 0, 0))


def scale_ring(r, skin, n, seed, warm=0.35):
    """Ring with lacquered or gilded outside, dark flanks with graduation, the light of the core on its inside."""
    flank, wide = metal(DARK, seed, rub=0.5), 0.055

    def paint(s):
        side = np.abs(s.fore) > 0.5
        c = np.where((s.out > 0.5)[:, None], skin(s), flank(s))
        far = np.abs((s.g * n / 360 + 0.5) % 1 - 0.5) * TAU / n * s.r
        long = np.where(np.round(s.g * n / 360) % 6 == 0, 0.052, np.where(np.round(s.g * n / 360) % 3 == 0, 0.038, 0.024))
        c = lay(c, hexa("e8e4d8"), 0.95 * side * (far < 0.0042) * (s.r > r + 0.030 - long) * (s.r < r + 0.030))
        c = lay(c, TEAL * 0.8, warm * (s.out < -0.5) * (1 - step(np.abs(s.d), wide * 0.45, wide * 0.8)))
        return c

    return {**hoop(r, 0.034, wide, paint, {BIG: 52, MIDDLE: 44, SMALL: 38}[r]), "fine": 1.35}


def bearing(r, wide, seed, both=True):
    """Two blocks that hold the axle of the next ring, at both ends of x."""
    out, dark = [], metal(DARK, seed, rub=0.6)
    for x in (-1, 1):
        out.append(block((0.100, 0.13, wide), dark, 0.018, (x * r, 0, 0)))
        out += [lathe([(0.034, wide / 2 - 0.01), (0.034, wide / 2 + 0.018), (0, wide / 2 + 0.018)], orange(seed + 1, 0.4), 6, way, bevel=0, at=(x * r, 0, 0)) for way in ("z", "-z")]
    return out


def axle(a, c, seed):
    return [lathe([(0.021, a), (0.021, c)], metal(TIN, seed, rub=0.5), 8, way, bevel=0) for way in ("x", "-x")]


def small_dish(size, seed):
    """Little dish that rides on the big ring, looks along +y from the middle of its ring."""
    dark, k = metal(DARK, seed, rub=0.6), size
    inner = lambda s: lay(np.broadcast_to(A(MIRROR, float), s.p.shape), TEAL, 0.65 * (1 - step(s.r, 0.02 * k, 0.11 * k)))
    skin = lambda s: np.where((s.r > 0.1475 * k)[:, None], orange(seed + 3, 0.5)(s), np.where((s.fore > 0.05)[:, None] & (s.d > 0.047 * k)[:, None], inner(s), white(seed + 1)(s)))
    parts = [block((0.115, 0.07, 0.15), white(seed + 2), 0.016, (0, 0.040, 0)), lathe([(0.042, 0.06), (0.042, 0.085)], dark, 12, "y", bevel=0)]
    parts += put([lathe([(0.05 * k, 0.0), (0.062 * k, 0.022 * k), (0.125 * k, 0.062 * k), (0.157 * k, 0.110 * k), (0.168 * k, 0.114 * k), (0.166 * k, 0.130 * k), (0.148 * k, 0.130 * k), (0.110 * k, 0.084 * k), (0.05 * k, 0.054 * k), (0, 0.048 * k)], skin, 20, "y", bevel=0, angle=40)], (0, 0.078, 0))
    parts += put([lathe([(0.011, 0.04 * k), (0.011, 0.105 * k), (0.026, 0.118 * k), (0.026, 0.128 * k)], dark, 8, "y", bevel=0)], (0, 0.078, 0))
    return parts, shine(ball(0.033 * (0.5 + k / 2), None, (0, 0.078 + 0.148 * k, 0), 12, 6), TEAL)


def gimbal_array():
    dark = metal(DARK, 3, rub=0.6)
    out, glow = [], []
    # body: a wide white hexagon, golden cooling fins at its points, orange shoe
    shape = [(-0.33, 0.50), (0.33, 0.50), (0.52, 0.70), (0.52, 0.89), (0.37, 1.12), (-0.37, 1.12), (-0.52, 0.89), (-0.52, 0.70)]
    seam = lambda s, c: lay(c, SOOT, 0.7 * line(np.abs(s.z) - 0.06, 0.006))
    out.append(plate(shape, 0.48, white(5, [seam]), 0.06))
    out.append(block((0.70, 0.075, 0.52), orange(7, 0.8), 0.022, (0, 0.515, 0)))
    front = [(x * 0.80, 0.81 + (y - 0.81) * 0.80) for x, y in shape]
    out += put(plate(front, 0.03, grey(8), 0.010), (0, 0, 0.245))
    eye, face = (0, 0.805), 0.25
    body, stand, run = scope(0.232, 0.080, orange(9, 0.25), ((-0.45, 0.3, 0.023), (0.3, -0.5, 0.021), (-0.2, -0.35, 0.017), (-0.62, -0.15, 0.015), (0.53, -0.13, 0.017), (-0.25, 0.60, 0.014)), (84, 72), 5, gold(11))
    place = lambda p: put(p, (*eye, face))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for x in (-1, 1):
        bed, light = lamp((0.026, 0.12), (x * 0.372, 0.805, face + 0.005), 1, 13)
        out.append(bed)
        glow.append(light)
        out.append(block((0.10, 0.26, 0.36), dark, 0.025, (x * 0.53, 0.795, 0)))
        out += [bar((0.16, 0.22, 0.026), gold(15), 0.007, (x * 0.555, 0.795, z)) for z in (-0.12, -0.04, 0.04, 0.12)]
        out += [screw((x * 0.265, 1.015, face + 0.01), 0.02, "z", 4, 30 * x), screw((x * 0.265, 0.592, face + 0.01), 0.02, "z", 5, 70 * x)]
    # back: round cooler, eight fins round a lit ring
    cooler = [lathe([(0.225, -0.02), (0.225, 0.045), (0.20, 0.055), (0.185, 0.055), (0.175, 0.02), (0.075, 0.02), (0.075, 0.075), (0.055, 0.09), (0, 0.09)], lambda s: np.where((s.r > 0.18)[:, None], gold(17)(s), np.where((s.r < 0.078)[:, None], orange(18, 0.5)(s), lay(dark(s), TEAL * 0.7, 0.55 * (1 - step(s.r, 0.08, 0.15))))), 28, bevel=0)]
    cooler += [put(bar((0.085, 0.016, 0.055), plain(A(DARK) * 1.5), 0.004, (0.143, 0, 0.04)), rot=(0, 0, a))[0] for a in range(0, 360, 36)]
    fan = (-0.14, 0.825, -0.235)  # beside the middle: with bolts and plate in line it was a face
    out += put(cooler, fan, (0, 180, 0))
    glow += put(shine(lathe([(0.074, 0.03), (0.092, 0.03), (0.092, 0.05), (0.074, 0.05)], None, 24, bevel=0), TEAL), fan, (0, 180, 0))
    out += put(tag("S-5", 0.32, 0.16, 0.104, A(DARK) * 1.1, FOIL * 1.05, 19), (0.275, 0.745, -0.245))
    out += [bolt((x * u, y, -0.24), 0.020, "-z", 7, TIN * 0.8, 0.018) for x in (-1, 1) for u, y in ((0.345, 1.045), (0.300, 0.592))]

    # golden foot of twelve facets, turning plate
    out.append(lathe([(0, 1.10), (0.29, 1.10), (0.29, 1.125), (0.27, 1.13), (0.185, 1.168), (0.15, 1.168), (0.15, 1.19)], rows_of((1.127, dark), (1.1685, gold(21)), (9, dark)), 12, "y", bevel=0, phase=15, angle=12))
    top = [lathe([(0, 1.174), (0.19, 1.174), (0.19, 1.207), (0.15, 1.222), (0, 1.222)], dark, 24, "y", bevel=0)]
    for a in (45, 135, 225, 315):
        top += [bolt(tuple(A((math.sin(math.radians(a)) * 0.165, 1.21, math.cos(math.radians(a)) * 0.165))), 0.016, "y", 9, TIN * 0.8, 0.02)]
    # cradle: half a ring of white sheet, leans like the stand of a globe
    bands = lambda s, c: lay(c, ORANGE, 1.0 * (np.minimum(np.abs(s.g - 222), np.abs(s.g - 358)) < 4))
    arc = [arch(CRADLE, 0.042, 0.062, 180 + LEAN, 360 + LEAN, 30, white(23, [bands], 0.3))]
    for a in (238, 302):  # gussets that carry it on the plate
        arc.append(tube([(polar(0.13, a)[0], -HEART + 1.20, 0), tuple(polar(CRADLE - 0.0, a + (14 if a < 270 else -14)))], 0.034, dark, 6))
    for x, way in ((-1, "-x"), (1, "x")):  # bearings with their orange axles
        seat = [block((0.15, 0.17, 0.19), dark, 0.028, (x * (CRADLE + 0.005), 0, 0)), lathe([(0.062, 0.865), (0.062, 0.905), (0.05, 0.92), (0, 0.92)], orange(25, 0.6), 8, way, bevel=0)]
        seat += [lathe([(0.03, 0.08), (0.03, 0.108), (0, 0.108)], gold(26), 6, w, bevel=0, at=(x * CRADLE, 0, 0)) for w in ("z", "-z")]
        arc += put(seat, matrix=T_BIG)
    top += put(arc, (0, HEART, 0))
    out += on("antenna", top)

    heart = lambda bone, parts, matrix: on(bone, put(parts, (0, HEART, 0), matrix=matrix))
    # big ring with three little dishes of three sizes
    big = [scale_ring(BIG, white(31, chips=0.5), 48, 32, 0.2), *axle(BIG, 0.74, 33)]
    for i, (a, size) in enumerate(((92, 1.35), (47, 0.55), (137, 0.70))):
        part, light = small_dish(size, 41 + 7 * i)
        place = lambda p: put(put(p, (0, BIG + 0.03, 0)), rot=(0, 0, a - 90))
        big += place(part)
        glow += heart("ring_big", place(light), T_BIG)
    for i in range(12):  # lit marks on both flanks, a compass that can be read at night
        mark = put(dash_(0.050, 0.013, TEAL, 0.006), (BIG, 0, 0.0545))
        glow += heart("ring_big", put(mark + put(mark, rot=(180, 0, 0)), rot=(0, 0, 11 + i * 30)), T_BIG)
    big += put(bearing(BIG, 0.155, 35), rot=(0, 0, 92))
    out += heart("ring_big", big, T_BIG)
    mid = [scale_ring(MIDDLE, orange(37, 0.5), 40, 38), *axle(MIDDLE, 0.625, 39), *put(bearing(MIDDLE, 0.14, 51), rot=(0, 0, 90))]
    out += heart("ring_mid", mid, T_MID)
    small = [scale_ring(SMALL, gold(53), 32, 54, 0.6), *axle(SMALL, 0.505, 55), *put(bearing(SMALL, 0.13, 57), rot=(0, 0, 90))]
    out += heart("ring_small", small, T_SMALL)
    # core in its cage: two long pins are its axle, two short ones only measure
    wire = metal(DARK, 61, rub=0.5)
    cage = [put(lathe([(0.232, 0), (0.243, -0.013), (0.254, 0), (0.243, 0.013), (0.232, 0)], wire, 28, bevel=0, angle=80), rot=r)[0] for r in ((0, 0, 0), (90, 0, 0), (0, 90, 0))]
    for way in ("x", "-x", "z", "-z"):
        long = 0.38 if "x" in way else 0.345
        cage.append(lathe([(0.055, 0.222), (0.055, 0.262), (0.040, 0.275), (0.020, long - 0.01 if "x" in way else 0.30), (0.020, long), (0, long)], rows_of((0.265, wire), (9, orange(63, 0.3))), 10, way, bevel=0))
    out += heart("core", cage, T_CORE)
    sun = ball(0.226, None, sides=26, rings=14)
    p = sun["v"] / 0.226
    gap = np.min(np.abs(p), axis=1)  # a little deeper along the bars of the cage, almost white in the middle of each pane
    sun["c"] = lay(np.broadcast_to(TEAL * (0.80, 0.94, 0.94), p.shape), (0.80, 1.0, 0.96), step(gap, 0.10, 0.50))
    glow += heart("core", sun, T_CORE)
    # lead from the cooler to the foot
    for way in ([(-0.03, 1.00, -0.26), (0.02, 1.055, -0.305), (0.08, 1.075, -0.305), (0.13, 1.10, -0.25), (0.13, 1.115, -0.15)], [(0.05, 0.93, -0.26), (0.11, 0.955, -0.305), (0.19, 1.01, -0.305), (0.22, 1.07, -0.25), (0.20, 1.115, -0.13)]):
        out.append(tube(smooth([A(p) for p in way], 2), 0.020, sleeve(ORANGE, 65, DARK, 0.03), 6, (False, False)))
    held, light = sleeves(0.50)
    out += held
    glow += light
    c = (0, HEART, 0)
    bones = [("root", None, (0, 0, 0), "handle and box"), ("antenna", "root", (0, 1.17, 0), "cradle with all rings, turns about the upright mast (y)"), ("ring_big", "antenna", c, "big ring with its three dishes, nods in the cradle"), ("ring_mid", "ring_big", c, "orange ring, spins about its two pins in the big ring"), ("ring_small", "ring_mid", c, "golden ring, spins about its two pins in the orange ring"), ("core", "ring_small", c, "core in its cage, spins about its two long pins"), ("sweep", "root", (*eye, face), "beam on the screen, turns about z")]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    about = lambda t, degrees: b.to_game(t @ turn((degrees, 0, 0)) @ t.T)
    return out, glow, bones, {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, -40, 0))), "ring_big": about(T_BIG, 14), "ring_mid": about(T_MID, 65), "ring_small": about(T_SMALL, 80), "core": about(T_CORE, 60)}}


def spins(tier):
    """Axis (Roblox, in the axes of the model) and limits of every moving bone, for the game."""
    game = lambda v: [round(float(x), 4) + 0.0 for x in m.TURN @ (AXES @ A(v, float))]
    row = {"antenna": ((0, 1, 0), [-180, 180]), "sweep": ((0, 0, 1), [-180, 180])}
    if tier == 3:
        row["pinion"] = ((0, 1, 0), [-180, 180])
    runs = {"antenna": "y", "pinion": "y", "ring_big": "axis", "ring_mid": "axis", "ring_small": "axis"}  # bones the game turns by itself: about y, or about their own `axis`
    if tier == 4:
        row["dish"] = (turn((0, YAW, 0)) @ (1, 0, 0), [-15, 5])
    if tier == 5:
        row |= {"ring_big": (T_BIG[:, 0], [-20, 20]), "ring_mid": (T_MID[:, 0], [-180, 180]), "ring_small": (T_SMALL[:, 0], [-180, 180]), "core": (T_CORE[:, 0], [-180, 180])}
    return {n: {**({"turns": runs[n]} if n in runs else {}), "axis": game(a), "limit": l, **({"ratio": -GEAR} if n == "pinion" else {})} for n, (a, l) in row.items()}


# Build ------------------------------------------------------------------------------------------------------------------------


def build(tier, folder, form=False, size=1024):
    import kit as k

    k.reset()
    name = f"scanner_{tier}"
    parts, glow, bones, poses = {3: sweep_radar, 4: deep_dish, 5: gimbal_array}[tier]()
    rig = m.Rig([(n, up, tuple(b.place(tier, p)), why) for n, up, p, why in bones])
    all_ = h.whole(b.seat(parts, tier, rig))
    g = h.whole(b.seat([{**p, "paint": None} for p in b.flat(glow)], tier, rig))
    for p in all_["parts"]:
        if not np.isfinite(p["n"]).all():
            raise RuntimeError("broken normals")
    v = np.concatenate([all_["v"], g["v"]])
    low, high = v.min(axis=0), v.max(axis=0)
    show = lambda p: [round(float(x), 3) + 0.0 for x in p]
    info = {"name": NAMES[tier], "tier": tier, "triangles": len(all_["f"]), "size": show((high - low)[[0, 2, 1]]), "above_grip": round(float(high[2]), 3), "axes": "Roblox: up +Y, front -Z, screen looks to +Z, origin = middle of the grip",
            "grip": {"at": [0, 0, 0], "up": [0, 1, 0], "front": [0, 0, -1]}, "hand": "left", "tip": show(m.TURN @ b.place(tier, next(p for n, _, p, _ in bones if n == "antenna")))}
    if form:
        (folder / f"{name}.json").write_text(json.dumps(m.to_json(name, all_, rig, info), separators=(",", ":")))
    else:
        h.unwrap = b.unwrap
        uv, colors = h.bake(all_, size * 2, folder / f"{name}.png", reach=0.3, strength=0.85, margin=4.0)
        b.halve(folder / f"{name}.png", size)
        h.export(folder, name, all_, uv, colors, rig, info)
    (folder / f"{name}_glow.json").write_text(json.dumps(m.to_json(f"{name}_glow", g, rig, {**info, "triangles": len(g["f"]), "material": "Neon"}), separators=(",", ":")))
    axes = spins(tier)
    row = {"name": name, **info, "glow_triangles": len(g["f"]), "angles": "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); all zero = as modelled; rest = carried, open = working",
           "bones": [{"name": n, "parent": u, "joint": show(m.TURN @ b.place(tier, p)), "purpose": why, **axes.get(n, {})} for n, u, p, why in bones], "poses": poses}
    (folder / f"{name}_rig.json").write_text(json.dumps(row, indent=1))
    print("BUILT", name, "triangles", len(all_["f"]), "+", len(g["f"]), "=", len(all_["f"]) + len(g["f"]), "size", info["size"], "above grip", info["above_grip"])


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    for t in [int(x) for x in args[1:] if x.isdigit()] or sorted(NAMES):
        build(t, folder, "--form" in args)
