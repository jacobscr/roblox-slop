"""blender -b --factory-startup --python tools/model/hero_scanner.py -- OUT_DIR [0|1|2 ..] [--form]

The player's Scanner as hero pieces (docs/stil/heldenstuecke.md): "Tin Dish", "Signal Box", "Yagi Scanner". Sister of hero_beamer.py, whose
forms and paints it uses. Templates: docs/konzept-art/scanner_N.png, their measures: tools/concept/scanner.mjs (right = +X, up = +Y, screen = +Z).
Carried in the left hand, the screen looks back at the player: +Z of the template stays +Z in Roblox (front -Z). Origin = middle of the grip.

Out: scanner_N.json + scanner_N.png (one mesh, one texture), scanner_N_glow.json (Neon, vertex colours only), scanner_N_rig.json (bones, poses, grip).
Bones: `antenna` turns about the upright mast in all three; 0 has `needle`; 1 and 2 have `sweep` (the beam on the screen); 1 has `rod_left`, `rod_right`.
--form = raw form only, no texture.

Wanted departures from the drawings:
  all  0.9 of the drawn size and a shorter mast, so that the top stays near the shoulder when carried
  0    lid looks higher up (40 instead of 34 degrees) and the fork stands clear above its rim: no frying pan, no hand mirror; the wire ends on the mast, so that the lid can turn
  1    rods unequal in length and lean, on a round turntable: no robot head with two ears
  2    small lit bead on the driven rod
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
import meadow_animals_a as m
from hero_beamer import BARE, CLOTH, COPPER, DARK, GRIME, ORANGE, RUST, SOOT, TAU, TIN, WHITE, WOOD, bar, block, clean, coat, drum, lathe, metal, on, plate, put, rubber, sleeve, smooth, solid, tape, timber, tube, turn

A, hexa, lay, step, noise, line = np.array, m.hexa, h.lay, h.step, h.noise, h.line
NAMES = {0: "Tin Dish", 1: "Signal Box", 2: "Yagi Scanner"}
SCALE = {0: 0.9, 1: 0.9, 2: 0.9}
GRIP = {0: (0, -0.99, 0), 1: (0, -1.07, 0), 2: (0, -1.05, 0)}  # middle of the wrapped or ribbed stretch, in the measures of the template
TIP = {0: (0, 0.95, 0.1), 1: (0, 0.6, -0.04), 2: (0, 1.2, -0.06)}  # where the antenna sits
AXES = A([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # template -> Blender: the screen looks to +Y, away from the front
b.AXES, b.SCALE, b.GRIP = AXES, SCALE, GRIP  # seat, place and to_game of the beamers work with these

TEAL, DEEP = hexa("63f0d8"), hexa("0c2b2e")


# Forms -------------------------------------------------------------------------------------------------------------------------


def ball(r, paint, at=(0, 0, 0), sides=16, rings=8):
    return lathe([(r * math.cos(a), r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, rings + 1)], paint, sides, bevel=0, angle=180, at=at)


def loaf(wide, thick, r, row, paint, at=(0, 0, 0), bevel=0.012, arc=4):
    """Box with round upright corners, rows = (how far outside, height) from bottom to top; for tins and cases."""
    pts, edges, nooks = b.corners([(y, g) for g, y in row], bevel)
    v, n = [], 4 * (arc + 1)
    for y, g in pts:
        for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(arc + 1):
                a = math.radians(90 * (i + j / arc))
                v.append((sx * (wide / 2 - r) + math.cos(a) * (r + g), y, sz * (thick / 2 - r) + math.sin(a) * (r + g)))
    k = len(pts)
    f = [(i * n + j, i * n + n + j, i * n + n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)] + [tuple(range(n)), tuple(range((k - 1) * n, k * n))[::-1]]

    def spot(p, nn, a):
        x, y, z = p.T
        qx, qz = np.abs(x) - (wide / 2 - r), np.abs(z) - (thick / 2 - r)
        far = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
        return SimpleNamespace(x=x, y=y, z=z, d=y, front=nn[:, 2] > 0.7, back=nn[:, 2] < -0.7, far=far, edge=b.near(edges, y, far), nook=b.near(nooks, y, far))

    return put(solid(v, f, spot, paint), at)[0]


WAYS = {"z": (0, 0, 0), "-z": (180, 0, 0), "x": (0, 90, 0), "-x": (0, -90, 0), "y": (-90, 0, 0), "-y": (90, 0, 0)}


def bolt(at, r=0.04, way="z", seed=0, color=DARK, high=0.04):
    """Hexagonal head on its washer, looks along `way`."""
    return put(lathe([(r * 1.35, -0.02), (r * 1.35, 0.008), (r, 0.01), (r, high), (0, high)], metal(color, 200 + seed, rub=0.9), 6, bevel=0.006), at, WAYS[way])[0]


def screw(at, r=0.035, way="z", seed=0, slot=30):
    def paint(s):
        a = math.radians(slot)
        return lay(metal(BARE * 0.85, 210 + seed, rub=0.6, oil=0.3)(s), SOOT, 0.9 * (s.fore > 0.5) * (1 - step(np.abs(s.x * math.sin(a) - s.y * math.cos(a)), 0.006, 0.010)))

    return put(lathe([(r, -0.02), (r, 0.012), (r * 0.8, 0.022), (0, 0.022)], paint, 12, bevel=0, angle=40), at, WAYS[way])[0]


def hold(y, long=0.95, seed=0, end="plain"):
    """Short handle under the box: white collar, orange ring, rubber rings, foot. Measures of hold() in scanner.mjs."""
    n = round((long - 0.28) / 0.13)

    def paint(s):
        c = np.where((s.d < 0.1)[:, None], clean(seed + 1)(s), metal(DARK, seed + 2, rub=0.7)(s))
        return np.where(((s.d > 0.103) & (s.d < 0.187))[:, None], coat(ORANGE, seed=seed + 3, spots=0, chips=0.3)(s), c)

    def grip(s):
        s.crest = step(s.r, 0.19, 0.212)
        return rubber(seed + 4)(s)

    top = [(0, -0.02), (0.25, -0.02), (0.25, 0.095), (0.215, 0.105), (0.215, 0.185), (0.15, 0.2), (0.15, 0.3)]
    rings = [q for i in range(n) for q in ((0.155, 0.275 + i * 0.13), (0.2, 0.298 + i * 0.13), (0.214, 0.34 + i * 0.13), (0.2, 0.382 + i * 0.13))] + [(0.155, 0.275 + n * 0.13)]
    foot = [(0.145, long - 0.03), (0.205, long + 0.02), (0.205, long + 0.13), (0.15, long + 0.19), (0, long + 0.19)]
    return put([lathe(top, paint, 20, "-y", bevel=0.012), lathe(rings, grip, 18, "-y", bevel=0, angle=70), lathe(foot, paint, 20, "-y", bevel=0.014)], (0, y, 0))


# Screen --------------------------------------------------------------------------------------------------------------------------


def screen(r, seed, ring, dots, wedge, rich=False):
    """Round radar glass let into a deep ring; looks along +z. Returns body parts, lit parts that stand, lit parts that run round with `sweep`."""

    def glass(s):
        t = s.r / r
        c = lay(np.broadcast_to(DEEP, s.p.shape), hexa("16505075"[:6]), 1 - step(t, 0.1, 0.95))
        lead = (wedge[0] - s.g) % 360  # the trace fades behind the beam
        c = lay(c, hexa("2a8f88"), 0.55 * (1 - step(lead, 40, 190)) * (t < 0.95))
        for k in (0.34, 0.64, 0.93):
            c = lay(c, hexa("3fb5a8"), 0.9 * line(s.r - r * k, 0.008))
        c = lay(c, hexa("2f8f88"), 0.8 * np.maximum(line(s.x, 0.005), line(s.y, 0.005)) * (t < 0.93))
        q = s.x * 0.62 + s.y * 0.78  # the sky in the glass
        c = lay(c, (0.75, 0.93, 0.95), 0.30 * (1 - step(np.abs(q - r * 0.62), r * 0.10, r * 0.115)) * (s.x < r * 0.2) + 0.2 * (1 - step(np.abs(q - r * 0.42), r * 0.03, r * 0.04)) * (s.x < r * 0.1))
        return lay(c, SOOT, 0.8 * step(t, 0.95, 1.0))

    body = [
        lathe([(r + 0.10, -0.08), (r + 0.10, 0.055), (r + 0.055, 0.10), (r + 0.012, 0.10), (r - 0.008, 0.02)], ring, 44, bevel=0.012),
        {**lathe([(r + 0.01, 0.03), (r * 0.6, 0.034), (0, 0.036)], glass, 44, bevel=0, angle=80), "lit": False, "fine": 1.7},
    ]
    stand, run = [], []
    for x, y, q in dots:
        p = lathe([(q * 1.0, 0), (q * 0.9, 0.014), (q * 0.5, 0.022), (0, 0.024)], None, 14, bevel=0, angle=180, at=(x * r, y * r, 0.032))
        p["c"] = np.broadcast_to(A((0.62, 1.0, 0.90)), p["v"].shape).copy()
        stand.append(p)
    if rich:
        p = b.halo([(r * 0.90, 0.036), (r * 0.915, 0.050), (r * 0.955, 0.050), (r * 0.97, 0.036)], [TEAL * 0.8, TEAL, TEAL, TEAL * 0.8], 44)
        stand.append(p)
    a0, wide = wedge
    tones = (1.0, 0.62, 0.34)
    edge = 0.0
    for i, tone in enumerate(tones):  # three patches, bright at the front of the beam
        part = wide * (0.26, 0.34, 0.40)[i]
        ring_ = [(math.cos(a) * r * 0.86, math.sin(a) * r * 0.86) for a in np.radians(np.linspace(a0 - edge - part, a0 - edge, 5))]
        near = [(math.cos(a) * r * 0.045, math.sin(a) * r * 0.045) for a in np.radians((a0 - edge, a0 - edge - part))]
        p = plate([*ring_, *near], 0.016, None, 0.004)
        p = put(p, (0, 0, 0.045))[0]
        p["c"] = np.broadcast_to(lay(TEAL[None] * tone, (0.85, 1, 0.97), A([0.35 if i == 0 else 0.0])), p["v"].shape).copy()
        run.append(p)
        edge += part
    return body, stand, run


# Tier 0: Tin Dish ------------------------------------------------------------------------------------------------------------------

LID = ((0.02, 0.95, 0.07), (-40, 24, 0), 0.92)  # place, turn, size of the lid in front of its mast


def tin_dish():
    at, rot, size = LID
    dark = metal(DARK, 3, rub=0.7)

    # the lid of a pot: rolled rim, one pressed ring, a dent in the rim
    row = [(0, 0.10), (0.3, 0.13), (0.5, 0.195), (0.53, 0.235), (0.56, 0.225), (0.765, 0.35), (0.835, 0.35), (0.862, 0.38), (0.835, 0.412), (0.745, 0.412), (0.55, 0.268), (0.525, 0.285), (0.49, 0.245), (0.29, 0.18), (0, 0.15)]

    def dent(v):
        for q, deep, wide in (((0.62, -0.57, 0.38), 0.07, 0.17), ((-0.55, -0.1, 0.25), 0.04, 0.16)):
            v = v - A((q[0], q[1], -0.3 * deep)) * (deep * np.exp(-((np.linalg.norm(v - A(q), axis=1) / wide) ** 2)))[:, None]
        return v

    lid = [lathe(row, metal(TIN, 5), 44, bevel=0, bend=dent, angle=38)]
    lid.append(lathe([(0, -0.15), (0.11, -0.15), (0.155, -0.10), (0.155, -0.04), (0.08, 0.02), (0.08, 0.115), (0, 0.115)], dark, 18, bevel=0.01))
    lid.append(lathe([(0.1, 0.14), (0.1, 0.17), (0.045, 0.175), (0.045, 0.215), (0, 0.215)], dark, 12, bevel=0.006))
    # the fork, bent to a gooseneck, taped to the rim; the little lamp sits in front of its prongs and looks into the lid
    neck = smooth([(0, 0.72, 0.43), (0, 0.84, 0.58), (0, 0.87, 0.80), (0, 0.72, 1.0), (0, 0.46, 1.07), (0, 0.34, 1.07)], 5)
    lid.append(tube(neck, 0.034, metal(TIN * 1.1, 11), 8, flat=1.0))
    head = [plate([(-0.095, 0.0), (0.095, 0.0), (0.105, 0.14), (0.04, 0.24), (-0.04, 0.24), (-0.105, 0.14)], 0.035, metal(TIN * 1.1, 13), 0.008)]
    for x in (-0.078, -0.026, 0.026, 0.078):
        head.append(block((0.03, 0.30, 0.032), metal(TIN * 1.1, 15), 0.008, (x, -0.13, 0)))
    lid += put(head, (0, 0.14, 1.07), (8, 0, 0))
    lid.append(block((0.2, 0.17, 0.17), tape(17, "z"), 0.03, (0, 0.765, 0.43), (20, 0, 0)))
    lid.append(lathe([(0, 0.045), (0.06, 0.045), (0.06, 0.13), (0, 0.13)], dark, 12, "z", bevel=0.01, at=(0, 0.14, 0.92)))
    out = on("antenna", put(lid, at, rot, size))
    lamp = on("antenna", put(ball(0.095, None, (0, 0.14, 0.92), 18, 10), at, rot, size))

    # mast: a wooden spoon through the lid of the tin; on top a cotton reel that turns, with a strip of tin up to the knob
    out.append(tube([(0, -0.3, -0.04), (0, 0.74, -0.04)], 0.075, timber(WOOD, 21), 12))
    reel = [(0, 0.56), (0.15, 0.56), (0.15, 0.6), (0.105, 0.625), (0.105, 0.685), (0.15, 0.71), (0.15, 0.75), (0, 0.75)]
    out += on("antenna", lathe(reel, timber(hexa("a07c55"), 23), 18, "y", bevel=0.01, at=(0, 0, -0.04)))
    steel = metal(TIN * 0.9, 27)  # strip of tin, bent: screwed on the reel, clamps the knob
    foot = put(block((0.17, 0.03, 0.27), steel, 0.01, (0, 0.765, 0.005)), (0, 0, -0.04), (0, 24, 0))
    foot += put(screw((0, 0.78, -0.06), 0.032, "y", 1), (0, 0, -0.04), (0, 24, 0))
    foot += put([block((0.17, 0.26, 0.03), steel, 0.01, (0, -0.055, -0.165)), bolt((0, 0, -0.175), 0.036, "-z", 2)], at, rot, size)
    out += on("antenna", foot)
    out.append(loaf(0.28, 0.28, 0.12, [(0, 0.28), (0, 0.35), (-0.05, 0.38)], rubber(25), (0, 0, -0.04)))

    # cookie tin with a lid, taped shut
    out.append(loaf(1.18, 0.44, 0.1, [(0, -0.42), (0, 0.24)], metal(TIN, 31)))
    out.append(loaf(1.18, 0.44, 0.1, [(0, 0.17), (0.035, 0.17), (0.035, 0.27), (0.01, 0.31), (-0.03, 0.31), (-0.05, 0.295)], metal(TIN, 33)))
    out.append(block((0.16, 0.80, 0.525), tape(35, "x"), 0.02, (-0.46, -0.055, 0), (0, 0, 3)))

    # jam jar lid as a gauge, crown caps as knobs
    gauge = [lathe([(0.235, -0.03), (0.235, 0.05), (0.205, 0.075), (0.185, 0.075), (0.18, 0.035), (0, 0.035)], dark, 36, bevel=0.01)]
    out += put(gauge, (-0.12, -0.07, 0.22))
    out += on("needle", put(bar((0.024, 0.2, 0.012), coat(ORANGE), 0.004, (0, 0.05, 0.058)), (-0.12, -0.12, 0.22), (0, 0, -28)))
    for i, (x, y) in enumerate(((0.26, 0.03), (0.44, -0.16))):
        crimp = lambda v: v * (1 + 0.07 * np.cos(np.arctan2(v[:, 1], v[:, 0]) * 14) * (v[:, 2] < 0.03))[:, None] ** A((1, 1, 0))
        out.append(lathe([(0.095, -0.01), (0.1, 0.0), (0.088, 0.05), (0.07, 0.065), (0, 0.068)], coat(ORANGE if i == 0 else DARK), 42, bevel=0, bend=crimp, at=(x, y, 0.22)))

    # loose wire from the tin to the mast
    out.append(tube(smooth([(0.56, 0.04, 0), (0.72, 0.05, 0.0), (0.86, 0.19, 0.02), (0.82, 0.40, 0.02), (0.56, 0.50, 0.0), (0.28, 0.45, -0.03), (0.06, 0.48, -0.04)], 5), 0.032, sleeve(ORANGE, 41, COPPER, 0.04), 8, (False, False)))

    # handle: a piece of broomstick with strips of cloth
    out.append(lathe([(0, -1.5), (0.135, -1.5), (0.135, -0.4), (0, -0.4)], timber(WOOD * 0.85, 43), 16, "y", bevel=0.02))
    arc = [(0.145 + math.cos(a) * 0.055, math.sin(a) * 0.07) for a in np.radians((-125, -62, -22, 22, 62, 125))]
    for i in range(5):
        out += put(lathe(arc, b.cloth(45 + i), 16, "y", bevel=0, angle=80, phase=i * 9), (0, -0.74 - i * 0.13, 0), (10, 0, 8))
    out.append(block((0.38, 0.1, 0.36), tape(51, "z"), 0.03, (0, -0.45, 0), (0, 4, 0)))

    bones = [("root", None, GRIP[0], "handle, tin and mast"), ("antenna", "root", (0, 0.65, -0.04), "the lid with its fork, turns about the upright mast (y)"), ("needle", "root", (-0.12, -0.12, 0.28), "needle of the gauge, turns about z")]
    poses = {"rest": {"antenna": [0, 0, 0], "needle": [0, 0, 0]}, "open": {"antenna": b.to_game(turn((0, 156, 0))), "needle": b.to_game(turn((0, 0, 50)))}}
    return out, lamp, bones, poses


# Tier 1: Signal Box ----------------------------------------------------------------------------------------------------------------

RODS = (("rod_left", 0.2, 36, 0.48, 0.38), ("rod_right", -0.2, -23, 0.58, 0.56))  # name, foot, lean, length of the sleeve, length of the rod drawn out


def signal_box():
    dark = metal(DARK, 3, rub=0.6)
    out, glow = [], []
    out.append(loaf(1.16, 0.44, 0.07, [(0, -0.44), (0, 0.44)], clean(5)))
    for y in (-0.42, 0.42):
        out.append(loaf(1.16, 0.44, 0.07, [(-0.02, y - 0.08), (0.035, y - 0.08), (0.035, y + 0.08), (-0.02, y + 0.08)], rubber(7), bevel=0.025))
    body, stand, run = screen(0.28, 11, rubber(13), ((-0.45, 0.3, 0.030), (0.3, -0.5, 0.026), (-0.2, -0.35, 0.022)), (84, 52))
    place = lambda p: put(p, (-0.19, 0.0, 0.22))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for y, r, c, a in ((0.19, 0.1, ORANGE, 40), (-0.04, 0.075, DARK, -50)):
        out += put([lathe([(r, 0), (r, 0.07), (r * 0.8, 0.1), (0, 0.1)], coat(c), 20, bevel=0.012), block((0.02, r * 0.8, 0.02), clean(17), 0.005, (0, r * 0.45, 0.1))], (0.37, y, 0.22), (0, 0, a))
    for i in range(3):
        out.append(bar((0.25, 0.03, 0.035), dark, 0.01, (0.37, -0.18 - i * 0.06, 0.222)))
    for x in (-1, 1):
        out.append(tube([(0.56 * x, 0.25, 0), (0.72 * x, 0.2, 0), (0.75 * x, 0.14, 0), (0.75 * x, -0.14, 0), (0.72 * x, -0.2, 0), (0.56 * x, -0.25, 0)], 0.045, dark, 10))
    # turntable with two rods
    out.append(lathe([(0, 0.46), (0.21, 0.46), (0.21, 0.53), (0.19, 0.55), (0, 0.55)], clean(19), 28, "y", bevel=0.012, at=(0, 0, -0.04)))
    out += on("antenna", block((0.62, 0.13, 0.28), dark, 0.035, (0, 0.6, -0.04)))
    for name, x, lean, low, high in RODS:
        rod = [lathe([(0, -0.05), (0.085, -0.05), (0.085, 0.07), (0.05, 0.1), (0.05, low), (0.062, low + 0.01), (0.062, low + 0.08), (0.03, low + 0.09)], dark, 14, "y", bevel=0.008)]
        rod.append(lathe([(0.03, low), (0.03, low + high)], metal(WHITE, 23, rub=0.3), 10, "y", bevel=0))
        rod.append(ball(0.088, coat(ORANGE), (0, low + high + 0.05, 0), 18, 10))
        out += on(name, put(rod, (-x, 0.66, -0.04), (0, 0, lean)))
    out += hold(-0.5, 0.95, 60)
    bones = [("root", None, GRIP[1], "handle and box"), ("antenna", "root", (0, 0.55, -0.04), "turntable with both rods, turns about the upright axis (y)"), ("sweep", "root", (-0.19, 0.0, 0.26), "beam on the screen, turns about z")]
    bones += [(n, "antenna", (-x, 0.66, -0.04), "rod, springs in its foot") for n, x, *_ in RODS]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    poses = {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, 50, 0))), "rod_left": b.to_game(turn((0, 0, 8))), "rod_right": b.to_game(turn((0, 0, -8)))}}
    return out, glow, bones, poses


# Tier 2: Yagi Scanner ---------------------------------------------------------------------------------------------------------------

COMB = ((-1.05, 0.62), (-0.57, 0.50), (-0.14, 0.43), (0.26, 0.38), (0.64, 0.33), (1.0, 0.28))  # place on the boom, half length; the first one is the reflector


def yagi():
    dark = metal(DARK, 3, rub=0.6)
    out, glow = [], []
    shell = [(-0.62, -0.32), (-0.50, -0.46), (0.50, -0.46), (0.62, -0.32), (0.62, 0.26), (0.46, 0.44), (-0.46, 0.44), (-0.62, 0.26)]
    out.append(plate(shell, 0.5, clean(5), 0.06))
    body, stand, run = screen(0.31, 11, coat(ORANGE), ((-0.45, 0.3, 0.030), (0.3, -0.5, 0.028), (-0.2, -0.35, 0.022), (-0.62, -0.22, 0.018), (0.55, -0.12, 0.022)), (84, 62), rich=True)
    place = lambda p: put(p, (0, -0.01, 0.25))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for x in (-1, 1):
        out.append(block((0.18, 0.62, 0.34), dark, 0.04, (0.67 * x, -0.04, 0)))
        for y in (0.14, -0.04, -0.22):
            out.append(block((0.2, 0.055, 0.38), coat(ORANGE), 0.012, (0.69 * x, y, 0)))
        out += [bolt((0.49 * x, 0.29, 0.25)), bolt((0.49 * x, -0.34, 0.25))]
    out.append(lathe([(0.065, 0), (0.065, 0.07), (0.05, 0.09), (0, 0.09)], dark, 16, bevel=0.008, at=(0.5, -0.03, 0.25)))
    out.append(block((0.1, 0.15, 0.05), dark, 0.015, (-0.5, -0.01, 0.25)))
    light = block((0.06, 0.11, 0.04), None, 0.012, (-0.5, -0.01, 0.27))
    light["c"] = np.broadcast_to(TEAL, light["v"].shape).copy()
    glow.append(light)

    # mast: socket, pole with an orange clamp, turning head
    at = (0, 0, -0.06)
    out.append(lathe([(0, 0.40), (0.2, 0.40), (0.2, 0.52), (0.15, 0.56), (0, 0.56)], dark, 24, "y", bevel=0.015, at=at))
    out.append(lathe([(0.08, 0.5), (0.08, 1.0)], clean(21), 16, "y", bevel=0, at=at))
    out.append(lathe([(0, 0.62), (0.125, 0.62), (0.125, 0.73), (0, 0.73)], coat(ORANGE), 6, "y", bevel=0.012, at=at))
    out += on("antenna", lathe([(0, 0.96), (0.12, 0.96), (0.12, 1.12), (0, 1.12)], dark, 20, "y", bevel=0.015, at=at))
    comb = [bar((2.36, 0.12, 0.12), clean(23), 0.02)]
    for i, (x, l) in enumerate(COMB):
        rod = metal(COPPER if i == 1 else DARK, 30 + i, rub=0.5)
        comb.append(tube([(x, -l, 0), (x, l, 0)], 0.036, rod, 10))
        comb.append(block((0.14, 0.17, 0.17), coat(ORANGE) if i == 1 else dark, 0.03, (x, 0, 0)))
        comb += [ball(0.055, coat(ORANGE), (x, y, 0), 12, 8) for y in (-l, l)]
    comb.append(tube(smooth([(-0.52, -0.07, 0.03), (-0.40, -0.22, 0.07), (-0.2, -0.27, 0.07), (0.0, -0.2, 0.03)], 5), 0.03, sleeve(COPPER, 41, DARK, 0.04), 8, (False, False)))
    comb.append(block((0.3, 0.2, 0.22), clean(43), 0.035, (0.06, -0.03, 0)))
    bead = ball(0.05, None, (-0.57, 0, 0.1), 14, 8)
    bead["c"] = np.broadcast_to(TEAL, bead["v"].shape).copy()
    up = lambda p: on("antenna", put(p, (0, 1.2, -0.06), (0, 16, 12)))
    out += up(comb)
    glow += up(bead)
    out += hold(-0.48, 0.95, 60)
    bones = [("root", None, GRIP[2], "handle, box and mast"), ("antenna", "root", (0, 1.0, -0.06), "comb of rods, turns about the upright mast (y)"), ("sweep", "root", (0, -0.01, 0.29), "beam on the screen, turns about z")]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    return out, glow, bones, {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, 74, 0)))}}


# Build ------------------------------------------------------------------------------------------------------------------------


def build(tier, folder, form=False, size=1024):
    import kit as k

    k.reset()
    name = f"scanner_{tier}"
    parts, glow, bones, poses = {0: tin_dish, 1: signal_box, 2: yagi}[tier]()
    rig = m.Rig([(n, up, tuple(b.place(tier, q)), why) for n, up, q, why in bones])
    all_ = h.whole(b.seat(parts, tier, rig))
    g = h.whole(b.seat([{**p, "paint": None} for p in b.flat(glow)], tier, rig))
    for p in all_["parts"]:
        if not np.isfinite(p["n"]).all():
            raise RuntimeError("broken normals")
    v = np.concatenate([all_["v"], g["v"]])
    low, high = v.min(axis=0), v.max(axis=0)
    show = lambda q: [round(float(x), 3) + 0.0 for x in q]
    info = {"name": NAMES[tier], "tier": tier, "triangles": len(all_["f"]), "size": show((high - low)[[0, 2, 1]]), "above_grip": round(float(high[2]), 3), "axes": "Roblox: up +Y, front -Z, screen looks to +Z, origin = middle of the grip",
            "grip": {"at": [0, 0, 0], "up": [0, 1, 0], "front": [0, 0, -1]}, "hand": "left", "tip": show(m.TURN @ b.place(tier, TIP[tier]))}
    if form:
        (folder / f"{name}.json").write_text(json.dumps(m.to_json(name, all_, rig, info), separators=(",", ":")))
    else:
        h.unwrap = b.unwrap
        uv, colors = h.bake(all_, size * 2, folder / f"{name}.png", reach=0.3, strength=0.85, margin=4.0)
        b.halve(folder / f"{name}.png", size)
        h.export(folder, name, all_, uv, colors, rig, info)
    (folder / f"{name}_glow.json").write_text(json.dumps(m.to_json(f"{name}_glow", g, rig, {**info, "triangles": len(g["f"]), "material": "Neon"}), separators=(",", ":")))
    row = {"name": name, **info, "glow_triangles": len(g["f"]), "angles": "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); all zero = as modelled; rest = carried, open = working",
           "bones": [{"name": n, "parent": u, "joint": show(m.TURN @ b.place(tier, q)), "purpose": why} for n, u, q, why in bones], "poses": poses}
    (folder / f"{name}_rig.json").write_text(json.dumps(row, indent=1))
    print("BUILT", name, "triangles", len(all_["f"]), "+", len(g["f"]), "size", info["size"], "above grip", info["above_grip"])


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    for t in [int(x) for x in args[1:] if x.isdigit()] or sorted(NAMES):
        build(t, folder, "--form" in args)
