"""blender -b --factory-startup --python tools/model/hero_scanner.py -- OUT_DIR [0|1|2 ..] [--form]

The player's Scanner as hero pieces (docs/stil/heldenstuecke.md): "Tin Dish", "Signal Box", "Yagi Scanner". Sister of hero_beamer.py, whose
forms and paints it uses. Templates: docs/konzept-art/scanner_N.png, their measures: tools/concept/scanner.mjs (right = +X, up = +Y, screen = +Z).
Carried in the left hand, the screen looks back at the player: +Z of the template stays +Z in Roblox (front -Z). Origin = middle of the grip.

Out: scanner_N.json + scanner_N.png (one mesh, one texture), scanner_N_glow.json (Neon, vertex colours only), scanner_N_rig.json (bones, poses, grip).
Bones: `antenna` turns about the upright mast in all three; 0 has `needle`; 1 and 2 have `sweep` (the beam on the screen); 1 has `rod_left`, `rod_right`.
--form = raw form only, no texture.

Wanted departures from the drawings (after a blind check of the black outlines):
  all  0.85 to 0.9 of the drawn size and a shorter mast, so that the top stays near the shoulder when carried
  0    lid a quarter wider, looks higher up (40 instead of 34 degrees), the fork stands clear beyond its rim; tin smaller and crooked; the wire ends on the mast, so that the lid can turn
  1    rods unequal, one leans to the player, one away, on a turntable; one bow instead of two, loudspeaker on the other side; square frame round the screen; strap
  2    body a quarter narrower and taller than wide, round corners, controls under the screen; comb longer and thicker; fins in copper; grey front panel; lead in a clip; lit bead on the driven rod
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
from hero_beamer import BARE, CLOTH, COPPER, DARK, GRIME, ORANGE, SOOT, TAU, TIN, WHITE, WOOD, bar, block, lathe, metal, on, plate, put, rubber, sleeve, smooth, solid, tape, timber, tube, turn

A, hexa, lay, step, noise, line = np.array, m.hexa, h.lay, h.step, h.noise, h.line
NAMES = {0: "Tin Dish", 1: "Signal Box", 2: "Yagi Scanner"}
SCALE = {0: 0.85, 1: 0.9, 2: 0.9}
GRIP = {0: (0, -0.92, 0), 1: (0, -1.07, 0), 2: (0, -1.13, 0)}  # middle of the wrapped or ribbed stretch, in the measures of the template
TIP = {0: (0, 1.0, 0.07), 1: (0, 0.6, -0.04), 2: (0, 1.3, -0.06)}  # where the antenna sits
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
        c = np.where((s.d < 0.1)[:, None], white(seed + 1)(s), metal(DARK, seed + 2, rub=0.7)(s))
        c = np.where(((s.d > 0.103) & (s.d < 0.187))[:, None], orange(seed + 3)(s), c)
        if end == "ring":  # the better one: orange ring and white cap at the foot
            c = np.where((s.d > long + 0.055)[:, None], white(seed + 5)(s), np.where((s.d > long + 0.0)[:, None], orange(seed + 6)(s), c))
        return c

    def grip(s):
        s.crest = step(s.r, 0.19, 0.212)
        return rubber(seed + 4)(s)

    top = [(0, -0.02), (0.25, -0.02), (0.25, 0.095), (0.215, 0.105), (0.215, 0.185), (0.15, 0.2), (0.15, 0.3)]
    rings = [q for i in range(n) for q in ((0.155, 0.275 + i * 0.13), (0.2, 0.298 + i * 0.13), (0.214, 0.34 + i * 0.13), (0.2, 0.382 + i * 0.13))] + [(0.155, 0.275 + n * 0.13)]
    foot = [(0.145, long - 0.03), (0.205, long + 0.02), (0.205, long + 0.13), (0.15, long + 0.19), (0, long + 0.19)]
    if end == "ring":
        foot = [(0.145, long - 0.03), (0.222, long + 0.0), (0.222, long + 0.055), (0.2, long + 0.06), (0.2, long + 0.14), (0.15, long + 0.19), (0, long + 0.19)]
    return put([lathe(top, paint, 20, "-y", bevel=0.012), lathe(rings, grip, 16, "-y", bevel=0, angle=70), lathe(foot, paint, 20, "-y", bevel=0.014)], (0, y, 0))


# Paint ---------------------------------------------------------------------------------------------------------------------------


def enamel(color, deco=(), seed=0, chips=1.0, dirt=0.5, under=BARE):
    """Lacquered sheet, calm: three tones in broad patches with a clear edge, thin broken chips on the edges, a little dirt only in the corners."""

    def paint(s):
        p = s.p
        c = np.broadcast_to(A(color, float), p.shape).copy()
        t = 0.75 * s.n[:, 2] + 0.42 * noise(p, 1.3, seed, 1)
        c = lay(c, c * 1.09 + 0.01, step(t, 0.38, 0.44))
        c = lay(c, c * (0.84, 0.845, 0.86), 1 - step(t, -0.42, -0.36))
        for d in deco:
            c = d(s, c)
        c = c * (1 + 0.02 * noise(p, 18, seed + 1, 1))[:, None]
        c = lay(c, c * 0.45 + A(GRIME) * 0.25, dirt * (1 - step(s.nook + 0.01 * noise(p, 9, seed + 2, 1), 0.0, 0.035)))
        rub = step(noise(p, 4.5, seed + 3, 2), 0.12, 0.2)  # only stretches of an edge are worn
        rag = s.edge + 0.006 * noise(p, 26, seed + 4, 1)
        c = lay(c, c * 1.12 + 0.05, 0.5 * (1 - step(s.edge, 0.006, 0.011)))  # light caught by the edge
        c = lay(c, A(under) * 0.92, chips * rub * (1 - step(rag, 0.011, 0.014)))
        return c

    return paint


def white(seed, deco=(), chips=0.8):
    return enamel(WHITE, deco, seed, chips, 0.4)


def orange(seed, chips=0.7):
    return enamel(ORANGE, (), seed, chips, 0.4)


def grey(seed, chips=0.8):
    return enamel(hexa("7d8a90"), (), seed, chips, 0.4)


def stencil(text, high, at, wide=0.016, color=DARK):
    """Letters sprayed on the back (-z), readable from there."""
    u = high / 6
    bars = [[((q[0] + 5.6 * i - (len(text) * 5.6 - 1.6) / 2) * u + at[0], (q[1] - 3) * u + at[1], 0) for q in (t[:2], t[2:])] for i, ch in enumerate(text) for t in b.STROKES[ch]]

    def deco(s, c):
        q = np.stack([-s.x, s.y, s.x * 0], axis=1)
        d = np.min([h.dash(q, *t) for t in bars], axis=0)
        return lay(c, color, 0.9 * (s.z < 0) * (1 - step(d, wide - 0.005, wide + 0.005)))

    return deco


def ticks(at, r, angles, long=0.035, wide=0.007):
    """Short marks round a knob, printed on the front (+z)."""

    def deco(s, c):
        x, y = s.x - at[0], s.y - at[1]
        far, out = np.hypot(x, y), np.zeros(len(x))
        for a in np.radians(angles):
            out = np.maximum(out, (1 - step(np.abs(x * math.sin(a) - y * math.cos(a)), wide, wide + 0.004)) * (x * math.cos(a) + y * math.sin(a) > 0))
        return lay(c, DARK, 0.9 * out * (far > r) * (far < r + long) * (s.z > 0))

    return deco


def rounded(wide, high, r, at=(0, 0), arc=4):
    """Outline with round corners, counter-clockwise, for plate()."""
    return [(at[0] + sx * (wide / 2 - r) + math.cos(a) * r, at[1] + sy * (high / 2 - r) + math.sin(a) * r) for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in np.radians([90 * (i + j / arc) for j in range(arc + 1)])]


def shine(p, color):
    """Lit part in one colour."""
    p["c"] = np.broadcast_to(A(color, float), p["v"].shape).copy()
    return p


# Screen --------------------------------------------------------------------------------------------------------------------------


def screen(r, seed, ring, dots, wedge, rich=False):
    """Round radar glass let into a deep ring; looks along +z. Returns body parts, lit parts that stand, lit parts that run round with `sweep`."""

    def glass(s):
        t = s.r / r
        c = lay(np.broadcast_to(DEEP, s.p.shape), hexa("175a58"), 1 - step(t, 0.1, 0.95))
        lead = (wedge[0] - s.g) % 360  # the trace fades behind the beam
        c = lay(c, hexa("2a8f88"), 0.6 * (1 - step(lead, 40, 200)) * (t < 0.95))
        for k in (0.34, 0.64, 0.93):
            c = lay(c, hexa("49c4b6"), 0.9 * line(s.r - r * k, 0.008))
        c = lay(c, hexa("34a097"), 0.8 * np.maximum(line(s.x, 0.005), line(s.y, 0.005)) * (t < 0.93))
        q = s.x * 0.62 + s.y * 0.78  # the sky in the glass
        c = lay(c, (0.75, 0.93, 0.95), 0.28 * (1 - step(np.abs(q - r * 0.62), r * 0.10, r * 0.115)) * (s.x < r * 0.2) + 0.2 * (1 - step(np.abs(q - r * 0.42), r * 0.03, r * 0.04)) * (s.x < r * 0.1))
        return lay(c, SOOT, 0.85 * step(t, 0.95, 1.0))

    frame = lambda s: lay(ring(s), TEAL * 0.6, 0.65 * (1 - step(s.r, r + 0.005, r + 0.05)) * (s.d > 0.0))  # the screen shines on the inner slope
    body = [
        lathe([(r + 0.10, -0.08), (r + 0.10, 0.06), (r + 0.06, 0.11), (r + 0.02, 0.11), (r - 0.008, 0.02)], frame, 44, bevel=0.012),
        {**lathe([(r + 0.01, 0.03), (r * 0.6, 0.034), (0, 0.036)], glass, 44, bevel=0, angle=80), "lit": False, "fine": 1.7},
    ]
    stand, run = [], []
    for x, y, q in dots:
        stand.append(shine(lathe([(q * 1.0, 0), (q * 0.75, 0.016), (0, 0.022)], None, 14, bevel=0, angle=180, at=(x * r, y * r, 0.032)), (0.62, 1.0, 0.90)))
    if rich:
        stand.append(b.halo([(r * 0.90, 0.036), (r * 0.915, 0.050), (r * 0.955, 0.050), (r * 0.97, 0.036)], [TEAL * 0.8, TEAL, TEAL, TEAL * 0.8], 44))
    a0, wide = wedge
    edge = 0.0
    for i, (share, tone) in enumerate(((0.26, 1.0), (0.34, 0.66), (0.40, 0.38))):  # three patches, bright at the front of the beam
        part = wide * share
        far = [(math.cos(a) * r * 0.86, math.sin(a) * r * 0.86) for a in np.radians(np.linspace(a0 - edge - part, a0 - edge, 5))]
        near = [(math.cos(a) * r * 0.045, math.sin(a) * r * 0.045) for a in np.radians((a0 - edge, a0 - edge - part))]
        run += put(shine(plate([*far, *near], 0.016, None, 0.004), lay(TEAL[None] * tone, (0.85, 1, 0.97), A([0.35 if i == 0 else 0.0]))), (0, 0, 0.045))
        edge += part
    return body, stand, run


# Tier 0: Tin Dish ------------------------------------------------------------------------------------------------------------------

LID = ((0.02, 1.0, 0.07), (-40, 24, 0), 1.12)  # place, turn, size of the lid in front of its mast
ROLL = -38  # the fork comes over the rim at the upper right
BOX = (0, 0, 5)  # the tin sits crooked on its stick


def tin_dish():
    at, rot, size = LID
    dark = metal(DARK, 3, rub=0.7)

    # the lid of a pot: rolled rim, one pressed ring, two shallow dents inside the clean round rim
    row = [(0, 0.10), (0.3, 0.13), (0.5, 0.195), (0.53, 0.235), (0.56, 0.225), (0.765, 0.35), (0.835, 0.35), (0.862, 0.38), (0.835, 0.412), (0.745, 0.412), (0.55, 0.268), (0.525, 0.285), (0.49, 0.245), (0.29, 0.18), (0, 0.15)]

    def dent(v):
        for q, deep, wide in (((-0.52, -0.38, 0.29), 0.035, 0.13), ((0.10, -0.62, 0.3), 0.025, 0.12)):
            v = v + A((0, 0, -deep)) * np.exp(-((np.linalg.norm(v - A(q), axis=1) / wide) ** 2))[:, None]
        return v

    plain, worn = metal(TIN * 0.77, 5, rub=0.9, turned=0.2, oil=0.08), metal(TIN * 0.84, 6, rub=0.9, turned=0.2, oil=0.12)

    def tin(s):
        inside = s.fore > 0.05
        c = np.where(inside[:, None], plain(s), worn(s))
        for a, half, tone in ((118, 24, 1.18), (296, 30, 1.15), (28, 20, 0.82), (205, 26, 0.85)):  # spun sheet: broad bright and dark fans with a clear edge
            far = np.abs((s.g - a + 180) % 360 - 180) + 4 * noise(s.p, 5, 8, 1)
            c = lay(c, c * tone, inside * (1 - step(far, half - 2, half + 2)) * step(s.r, 0.07, 0.16))
        c = lay(c, c * 0.45 + TEAL * 0.5, 0.8 * inside * (1 - step(np.hypot(s.x - 0.05, s.y - 0.06), 0.12, 0.46)))  # the little lamp shines into the lid
        c = lay(c, c * 0.5, 0.5 * line(s.r - 0.57, 0.018) * inside)
        return lay(c, (0.92, 0.93, 0.89), 0.6 * step(s.r, 0.842, 0.86))  # rolled rim rubbed bright

    lid = [lathe(row, tin, 48, bevel=0, bend=dent, angle=38)]
    lid.append(lathe([(0, -0.15), (0.11, -0.15), (0.155, -0.10), (0.155, -0.04), (0.08, 0.02), (0.08, 0.115), (0, 0.115)], dark, 18, bevel=0.01))
    lid.append(lathe([(0.1, 0.14), (0.1, 0.17), (0.045, 0.175), (0.045, 0.215), (0, 0.215)], dark, 12, bevel=0.006))

    # the fork, bent to a gooseneck, taped to the rim; the little lamp sits in a cup in front of its prongs and looks into the lid
    steel = metal(TIN * 0.95, 11, rub=0.9, oil=0.3)
    neck = smooth([(0, 0.72, 0.44), (0, 0.84, 0.58), (0, 0.87, 0.80), (0, 0.83, 1.02), (0, 0.72, 1.18), (0, 0.60, 1.215)], 4)
    arm = [tube(neck, 0.036, steel, 8)]
    wire = smooth([(0.05, 0.10, -0.06), (0.055, 0.30, 0.075), (0.05, 0.56, 0.17), (0.045, 0.80, 0.30), (0.045, 0.905, 0.42), (0.045, 0.88, 0.58), (0.045, 0.88, 0.80), (0.04, 0.80, 1.00), (0.02, 0.64, 1.08), (0.0, 0.47, 1.03)], 3)
    arm.append(tube(wire, 0.019, sleeve(DARK, 12, ORANGE, 0.05), 6, (False, False)))
    arm += put(lathe([(0.03, -0.035), (0.066, -0.03), (0.066, 0.03), (0.03, 0.035)], b.cloth(19), 12, bevel=0, angle=60), (0.01, 0.875, 0.78))  # a strip of cloth ties the wire to it
    arm.append(block((0.2, 0.17, 0.17), tape(17, "z"), 0.03, (0, 0.765, 0.43), (20, 0, 0)))
    root = [(-0.088, 0.0), (0.088, 0.0), (0.084, 0.07), (0.06, 0.12), (0.034, 0.17), (0.03, 0.30), (-0.03, 0.30), (-0.034, 0.17), (-0.06, 0.12), (-0.084, 0.07)]
    head = [plate(root, 0.036, steel, 0.008)]
    for x in (-0.0745, -0.0248, 0.0248, 0.0745):  # long slim prongs, a little hollow like a real fork
        head.append(tube([(x, 0.02, 0), (x, -0.12, 0.018), (x, -0.26, 0.01), (x * 0.96, -0.36, -0.025)], [0.0155, 0.0155, 0.014, 0.008], steel, 6))
    head.append(lathe([(0, 0.0), (0.075, 0.0), (0.095, 0.06), (0.095, 0.11), (0.078, 0.11), (0.07, 0.07)], dark, 18, "z", bevel=0.006, at=(0, 0.02, -0.13)))
    head[-1] = put(head[-1], (0, 0, -0.13), (180, 0, 0))[0]
    lamp = put(ball(0.082, None, sides=18, rings=10), (0, -0.02, -0.075))
    bow = lambda p: put(put(p, (0, 0.42, 1.10), (32, 0, 0)), rot=(0, 0, ROLL))
    lid += put(arm, rot=(0, 0, ROLL)) + bow(head)
    out = on("antenna", put(lid, at, rot, size))
    glow = on("antenna", put(shine(bow(lamp)[0], TEAL), at, rot, size))

    # mast: a wooden spoon through the lid of the tin; on top a cotton reel that turns, with a strip of tin up to the knob
    out.append(lathe([(0.075, 0.1), (0.075, 0.6)], timber(WOOD, 21), 14, "y", bevel=0, at=(0, 0, -0.04)))
    reel = [(0, 0.53), (0.16, 0.53), (0.16, 0.57), (0.11, 0.595), (0.11, 0.675), (0.16, 0.70), (0.16, 0.74), (0, 0.74)]
    out += on("antenna", lathe(reel, timber(hexa("b08a5f"), 23), 20, "y", bevel=0.01, at=(0, 0, -0.04)))
    out += on("antenna", lathe([(0.1, 0.60), (0.135, 0.605), (0.14, 0.635), (0.135, 0.665), (0.1, 0.67)], enamel(ORANGE, [lambda s, c: lay(c, c * 0.6, 0.7 * line((s.d * 70) % 1 - 0.5, 0.16))], 24, 0), 20, "y", bevel=0, angle=80, at=(0, 0, -0.04)))  # rest of the thread
    strip = metal(TIN * 0.9, 27)
    foot = put([block((0.18, 0.03, 0.28), strip, 0.01, (0, 0.755, 0.005)), screw((0, 0.77, -0.06), 0.032, "y", 1)], (0, 0, -0.04), (0, 24, 0))
    foot += put([block((0.16, 0.26, 0.028), strip, 0.01, (0, -0.055, -0.162)), bolt((0, 0, -0.172), 0.034, "-z", 2)], at, rot, size)
    out += on("antenna", foot)
    for i, y in enumerate((0.43, 0.48)):  # end of the wire, wound twice round the spoon
        out += put(lathe([(0.07, -0.02), (0.1, -0.012), (0.1, 0.012), (0.07, 0.02)], metal(COPPER * 0.72, 26 + i, rub=0.8), 14, "y", bevel=0, angle=70), (0, y, -0.04), (4, 0, 3))

    # cookie tin with a lid, a little too small for the lid on top, taped shut
    def print_(s, c):
        """What is left of the print: cream, an orange line below, on the back a biscuit with holes."""
        y = s.y + 0.06
        rag = 0.03 * noise(s.p, 7, 32, 2)
        on_ = (s.y < 0.15) * (s.y > -0.33) * (noise(s.p, 2.6, 34, 2) < 0.42 + rag)
        c = lay(c, CLOTH * 1.14, on_)
        c = lay(c, ORANGE, 0.95 * on_ * (np.abs(s.y + 0.285) < 0.022))
        edge = np.maximum(np.abs(s.x), np.abs(y)) + 0.007 * np.cos(np.where(np.abs(s.x) > np.abs(y), y, s.x) * 105)
        c = lay(c, WOOD * 1.12, on_ * s.back * (edge < 0.115))
        holes = (np.abs((s.x / 0.066 + 0.5) % 1 - 0.5) < 0.14) & (np.abs((y / 0.066 + 0.5) % 1 - 0.5) < 0.14) & (edge < 0.09)
        return lay(c, WOOD * 0.5, 0.9 * on_ * s.back * holes)

    w, d = 0.98, 0.42
    box = [loaf(w, d, 0.1, [(-0.02, -0.385), (0.018, -0.385), (0.018, -0.35), (0, -0.34), (0, 0.2)], metal(TIN * 0.95, 31, rub=0.9, rust=0.03, oil=0.06, deco=[print_]), bevel=0.008)]
    box.append(loaf(w, d, 0.1, [(0, 0.14), (0.035, 0.14), (0.035, 0.235), (0.01, 0.275), (-0.03, 0.275), (-0.05, 0.26)], metal(TIN * 1.05, 33, rub=0.9, oil=0.08)))
    box.append(block((0.14, 0.72, 0.50), tape(35, "x"), 0.02, (-0.385, -0.05, 0), (0, 0, -4)))
    box.append(lathe([(0.03, -0.02), (0.065, -0.02), (0.065, 0.02), (0.03, 0.035)], rubber(34), 14, "x", bevel=0.008, at=(w / 2, 0.0, 0)))

    def dial(s):
        c = lay(np.broadcast_to(CLOTH * 1.12, s.p.shape), CLOTH * 0.9, step(noise(s.p, 5, 36, 2), 0.1, 0.16))
        y, far = s.y + 0.05, np.hypot(s.x, s.y + 0.05)
        a = np.degrees(np.arctan2(y, s.x))
        band = (far > 0.118) & (far < 0.15) & (a > 25) & (a < 155)
        c = lay(c, hexa("2f9f94"), 1.0 * (band & (a < 70)))
        for t in (26, 48, 70, 90, 111, 132, 154):
            c = lay(c, DARK, 0.9 * (far > 0.095) * (far < 0.15) * (1 - step(np.abs((a - t) / 57.3 * far), 0.006, 0.010)))
        return lay(c, hexa("8a7350"), 0.6 * step(s.r, 0.15, 0.178))

    box += put([lathe([(0.225, -0.03), (0.225, 0.05), (0.2, 0.075), (0.182, 0.075), (0.176, 0.03)], dark, 36, bevel=0.01), {**lathe([(0.185, 0.03), (0, 0.032)], dial, 36, bevel=0), "fine": 1.8}], (-0.08, -0.06, d / 2))
    box.append(lathe([(0.03, 0.03), (0.03, 0.062), (0, 0.066)], dark, 12, bevel=0.005, at=(-0.08, -0.11, d / 2)))
    box += on("needle", put(bar((0.024, 0.18, 0.012), orange(37, 0), 0.004, (0, 0.05, 0.046)), (-0.08, -0.11, d / 2), (0, 0, -28)))

    def cap(seed, color):
        """Crown cap: lacquer, rubbed bare on the teeth, a screw through the middle."""
        skin = enamel(color, (), seed, 0.5)

        def paint(s):
            c = lay(skin(s), BARE, 0.85 * step(s.r, 0.089, 0.093) * (s.d < 0.03))
            return np.where((s.r < 0.03)[:, None], np.where((np.abs(s.x - s.y) < 0.009)[:, None], SOOT, BARE * 0.95), c)

        return paint

    crimp = lambda v: v * (1 + 0.07 * np.cos(np.arctan2(v[:, 1], v[:, 0]) * 14) * (v[:, 2] < 0.03))[:, None] ** A((1, 1, 0))
    for i, (x, y) in enumerate(((0.27, 0.035), (0.375, -0.155))):
        box.append(lathe([(0.088, -0.01), (0.092, 0.0), (0.08, 0.05), (0.064, 0.062), (0, 0.065)], cap(38 + i, ORANGE if i == 0 else DARK), 28, bevel=0, bend=crimp, at=(x, y, d / 2)))
    out += put(box, rot=BOX)
    # the good end of the scale is lit, so that the gauge can be found at night
    zone = [(math.cos(a) * r, math.sin(a) * r - 0.05) for r, row in ((0.151, (27, 41, 55, 69)), (0.117, (69, 55, 41, 27))) for a in np.radians(row)]
    glow += put(put(shine(plate(zone, 0.016, None, 0.003), TEAL), (-0.08, -0.06, d / 2 + 0.036)), rot=BOX)
    out.append(loaf(0.28, 0.28, 0.12, [(0, 0.24), (0, 0.325), (-0.05, 0.355)], rubber(25), (0, 0, -0.04)))

    # loose wire from the tin to the mast
    start = turn(BOX) @ A((0.48, 0.0, 0))
    out.append(tube(smooth([start, start + (0.15, 0.0, 0.0), (0.80, 0.17, 0.02), (0.78, 0.36, 0.02), (0.54, 0.46, 0.0), (0.28, 0.42, -0.03), (0.06, 0.45, -0.04)], 5), 0.032, sleeve(ORANGE, 41, COPPER, 0.04), 8, (False, False)))

    # handle: a piece of broomstick with strips of cloth
    out.append(lathe([(0, -1.44), (0.135, -1.44), (0.135, -0.34), (0, -0.34)], timber(WOOD * 0.85, 43), 16, "y", bevel=0.02))
    arc = [(0.145 + math.cos(a) * 0.055, math.sin(a) * 0.07) for a in np.radians((-110, -45, 0, 45, 110))]
    for i in range(5):
        out += put(lathe(arc, b.cloth(45 + i), 16, "y", bevel=0, angle=80, phase=i * 9), (0, -0.68 - i * 0.13, 0), (10, 0, 8))
    out.append(block((0.38, 0.1, 0.36), tape(51, "z"), 0.03, (0, -0.41, 0), (0, 4, 3)))

    pin = tuple(turn(BOX) @ A((-0.08, -0.11, d / 2 + 0.04)))
    bones = [("root", None, GRIP[0], "handle, tin and mast"), ("antenna", "root", (0, 0.63, -0.04), "the lid with its fork, turns about the upright mast (y)"), ("needle", "root", pin, "needle of the gauge, turns about z")]
    poses = {"rest": {"antenna": [0, 0, 0], "needle": [0, 0, 0]}, "open": {"antenna": b.to_game(turn((0, 156, 0))), "needle": b.to_game(turn((0, 0, 50)))}}
    return out, glow, bones, poses


# Tier 1: Signal Box ----------------------------------------------------------------------------------------------------------------

RODS = (("rod_left", 0.2, (20, 0, 34), 0.48, 0.40), ("rod_right", -0.2, (-20, 0, -23), 0.58, 0.58))  # name, foot, lean (20 degrees to the player, 20 away), length of the sleeve, length of the rod drawn out


def signal_box():
    dark = metal(DARK, 3, rub=0.6)
    out, glow = [], []
    eye = (-0.19, 0.0)
    out.append(loaf(1.16, 0.44, 0.07, [(0, -0.44), (0, 0.44)], white(5, [ticks((0.37, 0.19), 0.115, (-40, 0, 40, 90, 140, 180, 220)), ticks((0.37, -0.04), 0.09, (20, 90, 160))])))
    for y in (-0.42, 0.42):
        out.append(loaf(1.16, 0.44, 0.07, [(-0.02, y - 0.08), (0.035, y - 0.08), (0.035, y + 0.08), (-0.02, y + 0.08)], rubber(7, dust=0.12), bevel=0.025))
    # screen in a square frame with four screws
    out.append(put(plate(rounded(0.69, 0.66, 0.09), 0.05, grey(9), 0.012), (*eye, 0.235))[0])
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        out.append(screw((eye[0] + x * 0.295, eye[1] + y * 0.28, 0.26), 0.026, "z", i, 40 * i))
    body, stand, run = screen(0.25, 11, rubber(13, dust=0.1), ((-0.45, 0.3, 0.030), (0.3, -0.5, 0.026), (-0.2, -0.35, 0.022)), (84, 52))
    place = lambda p: put(p, (*eye, 0.25))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for y, r, c, a in ((0.19, 0.1, orange(15), 40), (-0.04, 0.075, rubber(16), -50)):
        out += put([lathe([(r, 0), (r, 0.07), (r * 0.8, 0.1), (0, 0.1)], c, 24, bevel=0.012), block((0.022, r * 0.8, 0.02), white(17, chips=0), 0.005, (0, r * 0.45, 0.1))], (0.37, y, 0.22), (0, 0, a))
    for i in range(3):
        out.append(bar((0.25, 0.03, 0.035), dark, 0.01, (0.37, -0.18 - i * 0.06, 0.222)))
    # one bow to carry it on the left, the flat loudspeaker on the right
    for y in (-0.235, 0.235):
        out.append(block((0.04, 0.13, 0.16), dark, 0.01, (-0.59, y, 0)))
    out.append(tube([(-0.56, 0.235, 0), (-0.72, 0.2, 0), (-0.76, 0.14, 0), (-0.76, -0.14, 0), (-0.72, -0.2, 0), (-0.56, -0.235, 0)], 0.045, lambda s, a=dark, o=orange(21): np.where((np.abs(s.d - s.long / 2) < 0.13)[:, None], o(s), a(s)), 10))
    out.append(block((0.08, 0.5, 0.32), grey(23), 0.025, (0.595, 0, 0)))
    for i in range(5):
        out.append(bar((0.03, 0.03, 0.22), dark, 0.008, (0.635, -0.15 + i * 0.075, 0)))
    # back: battery hatch with an orange latch and two screws, slots for the warmth
    out += put(plate(rounded(0.9, 0.54, 0.05, arc=2), 0.05, white(25, [stencil("S-1", 0.15, (0.17, -0.015))]), 0.014), (0, -0.01, -0.225))
    out.append(block((0.16, 0.1, 0.06), orange(27), 0.015, (0, 0.235, -0.25)))
    out += [screw((x, -0.21, -0.25), 0.034, "-z", 4 + i, 20 + 50 * i) for i, x in enumerate((-0.35, 0.35))]
    for i in range(3):
        out.append(bar((0.2, 0.03, 0.035), dark, 0.01, (0.28, 0.04 - i * 0.065, -0.25)))
    # turntable with two rods, one leans to the player, the other away
    out.append(lathe([(0, 0.46), (0.17, 0.46), (0.17, 0.53), (0.15, 0.55), (0, 0.55)], white(19), 28, "y", bevel=0.012, at=(0, 0, -0.04)))
    out += on("antenna", block((0.62, 0.13, 0.28), dark, 0.035, (0, 0.6, -0.04)))
    for name, x, lean, low, high in RODS:
        rod = [ball(0.095, dark, (0, 0, 0), 16, 6), lathe([(0.06, 0.05), (0.06, 0.1), (0.05, 0.12), (0.05, low), (0.064, low + 0.01), (0.064, low + 0.08), (0.03, low + 0.09)], dark, 14, "y", bevel=0.008)]
        rod.append(lathe([(0.03, low), (0.03, low + high)], metal(hexa("c9ccc8"), 23, rub=0.3, oil=0.1), 10, "y", bevel=0))
        rod.append(lathe([(0.046, 0.172), (0.069, 0.176), (0.069, 0.234), (0.046, 0.238)], orange(24), 14, "y", bevel=0))
        rod.append(ball(0.085, orange(29, 0.5), (0, low + high + 0.05, 0), 18, 10))
        out += on(name, put(rod, (-x, 0.68, -0.04), lean))
    out += hold(-0.5, 0.95, 60)
    # strap for the wrist, in an eye at the foot of the handle
    out += put(tube(b.arc(0.06, -200, 20, 9), 0.022, metal(TIN, 63, rub=0.6), 8), (0, -1.66, 0))
    loop = smooth([(0.0, -1.70, 0), (0.07, -1.80, 0), (0.13, -1.98, 0), (0.10, -2.14, 0), (0.0, -2.19, 0), (-0.10, -2.12, 0), (-0.11, -1.97, 0), (-0.06, -1.80, 0), (0.0, -1.70, 0)], 3)
    web = lambda s: lay(lay(rubber(65, dust=0.1)(s), CLOTH, 0.0 * s.d), ORANGE, 0.0 * s.d)
    out.append(tube(loop, 0.02, web, 6, (False, False), flat=2.6))
    out.append(block((0.1, 0.09, 0.15), orange(67), 0.015, (0.0, -1.78, 0)))
    bones = [("root", None, GRIP[1], "handle and box"), ("antenna", "root", (0, 0.55, -0.04), "turntable with both rods, turns about the upright axis (y)"), ("sweep", "root", (*eye, 0.29), "beam on the screen, turns about z")]
    bones += [(n, "antenna", (-x, 0.68, -0.04), "rod, springs in its foot") for n, x, *_ in RODS]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    poses = {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, 50, 0))), "rod_left": b.to_game(turn((0, 0, 8))), "rod_right": b.to_game(turn((0, 0, -8)))}}
    return out, glow, bones, poses


# Tier 2: Yagi Scanner ---------------------------------------------------------------------------------------------------------------

COMB = ((-1.20, 0.72), (-0.78, 0.57), (-0.36, 0.45), (0.25, 0.36), (0.71, 0.28), (1.14, 0.21))  # place on the boom, half length; the first one is the reflector


def yagi():
    dark = metal(DARK, 3, rub=0.6)
    copper = metal(hexa("9a5a38"), 4, rub=0.8, oil=0.2)
    out, glow = [], []
    seam = lambda s, c: lay(c, SOOT, 0.6 * line(s.z + 0.08, 0.008))  # two halves of sheet
    out.append(plate(rounded(0.94, 1.08, 0.17, arc=4), 0.48, white(5, [seam, ticks((0.27, -0.38), 0.085, (-30, 30, 90, 150, 210))]), 0.065))
    out.append(put(plate(rounded(0.80, 0.94, 0.12), 0.04, grey(7), 0.012), (0, 0.0, 0.24))[0])
    eye = (0, 0.1)
    body, stand, run = screen(0.28, 11, orange(9), ((-0.45, 0.3, 0.030), (0.3, -0.5, 0.028), (-0.2, -0.35, 0.022), (-0.62, -0.22, 0.018), (0.55, -0.12, 0.022)), (84, 62), rich=True)
    place = lambda p: put(p, (*eye, 0.255))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for x in (-1, 1):
        out.append(block((0.11, 0.66, 0.32), dark, 0.03, (0.49 * x, 0.02, 0)))
        for y in (0.2, 0.02, -0.16):
            out.append(block((0.13, 0.055, 0.36), copper, 0.012, (0.505 * x, y, 0)))
        out += [bolt((0.335 * x, y, 0.255), 0.03, "z", 5 + i) for i, y in enumerate((0.405, -0.405))]
    # below the screen: a row of three lit bars, and a knob
    out.append(block((0.34, 0.13, 0.05), dark, 0.015, (-0.12, -0.36, 0.265)))
    for i in range(3):
        glow.append(shine(block((0.075, 0.07, 0.03), None, 0.01, (-0.22 + i * 0.1, -0.36, 0.283)), TEAL * (1.0, 0.8, 0.45)[i]))
    out += put([lathe([(0.075, 0), (0.075, 0.07), (0.06, 0.09), (0, 0.09)], dark, 20, bevel=0.01), block((0.02, 0.055, 0.016), white(17, chips=0), 0.004, (0, 0.035, 0.09))], (0.2, -0.36, 0.255), (0, 0, -35))

    # back: hatch, slots, and the lead of the antenna that runs in clips up to the mast
    out += put(plate(rounded(0.72, 0.66, 0.07, arc=2), 0.05, white(25, [stencil("S-2", 0.13, (0.125, 0.05))]), 0.014), (0, -0.12, -0.245))
    out.append(block((0.60, 0.055, 0.055), orange(27), 0.012, (0, 0.13, -0.258)))
    out += [screw((x, -0.37, -0.27), 0.03, "-z", 4 + i, 35 * i) for i, x in enumerate((-0.28, 0.28))]
    for i in range(4):
        out.append(bar((0.18, 0.028, 0.035), dark, 0.01, (0.215, 0.03 - i * 0.065, -0.27)))
    out.append(put(lathe([(0, 0), (0.06, 0), (0.06, 0.05), (0.042, 0.09), (0, 0.09)], dark, 14, bevel=0.01), (0.27, 0.32, -0.23), (180, 0, 0))[0])
    lead = smooth([(0.27, 0.32, -0.30), (0.28, 0.34, -0.39), (0.25, 0.47, -0.42), (0.15, 0.60, -0.34), (0.06, 0.72, -0.24), (0.0, 0.86, -0.195), (0.0, 1.03, -0.19)], 3)
    out.append(tube(lead, 0.032, sleeve(hexa("9a5a38"), 29, DARK, 0.03), 7, (False, False)))
    out.append(block((0.11, 0.05, 0.13), dark, 0.012, (0, 0.89, -0.17)))

    # mast: socket, pole with an orange clamp, turning head
    at = (0, 0, -0.06)
    out.append(lathe([(0, 0.50), (0.2, 0.50), (0.2, 0.60), (0.15, 0.64), (0, 0.64)], dark, 24, "y", bevel=0.015, at=at))
    out.append(lathe([(0.085, 0.6), (0.085, 1.05)], white(21), 18, "y", bevel=0, at=at))
    out.append(lathe([(0, 0.69), (0.13, 0.69), (0.13, 0.80), (0, 0.80)], orange(17), 6, "y", bevel=0.012, at=at))
    out.append(lathe([(0, 1.0), (0.15, 1.0), (0.15, 1.05), (0, 1.05)], dark, 24, "y", bevel=0.012, at=at))
    out += on("antenna", lathe([(0, 1.055), (0.14, 1.055), (0.14, 1.2), (0, 1.2)], grey(18), 24, "y", bevel=0.018, at=at))
    comb = [bar((2.66, 0.145, 0.145), white(23), 0.022)]
    comb += [block((0.05, 0.16, 0.16), dark, 0.015, (x, 0, 0)) for x in (-1.33, 1.33)]
    for i, (x, l) in enumerate(COMB):
        comb.append(tube([(x, -l, 0), (x, l, 0)], 0.05, copper if i == 1 else metal(DARK, 30 + i, rub=0.5), 10))
        comb.append(block((0.16, 0.2, 0.2), orange(19) if i == 1 else dark, 0.035, (x, 0, 0)))
        comb += [ball(0.07, orange(50 + i, 0.4), (x, y, 0), 12, 5) for y in (-l, l)]
    comb.append(tube(smooth([(-0.72, -0.07, 0.07), (-0.56, -0.20, 0.13), (-0.28, -0.24, 0.14), (-0.06, -0.12, 0.09)], 5), 0.032, sleeve(hexa("9a5a38"), 41, DARK, 0.04), 8, (False, False)))
    comb.append(block((0.32, 0.24, 0.26), grey(43), 0.04, (0.06, -0.03, 0)))
    comb += [bolt((x, -0.03, 0.13), 0.03, "z", 9) for x in (-0.03, 0.15)]
    comb.append(lathe([(0, 0), (0.07, 0), (0.07, 0.04), (0.05, 0.04), (0.05, 0.02)], dark, 16, bevel=0.005, at=(-0.78, 0, 0.1)))
    bead = shine(ball(0.048, None, (-0.78, 0, 0.13), 14, 8), TEAL)
    up = lambda p: on("antenna", put(p, (0, 1.3, -0.06), (0, 16, 12)))
    out += up(comb)
    glow += up(bead)
    out += hold(-0.56, 0.95, 60, "ring")
    bones = [("root", None, GRIP[2], "handle, box and mast"), ("antenna", "root", (0, 1.05, -0.06), "comb of rods, turns about the upright mast (y)"), ("sweep", "root", (*eye, 0.30), "beam on the screen, turns about z")]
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
