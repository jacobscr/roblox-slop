"""blender -b --factory-startup --python tools/model/hero_scanner.py -- OUT_DIR [0|1|2 ..] [--form]

The player's Scanner as hero pieces (docs/stil/heldenstuecke.md): "Tin Dish", "Signal Box", "Yagi Scanner". Sister of hero_beamer.py, whose
forms and paints it uses. Templates: docs/konzept-art/scanner_N.png, their measures: tools/concept/scanner.mjs (right = +X, up = +Y, screen = +Z).
Carried in the left hand, the screen looks back at the player: +Z of the template stays +Z in Roblox (front -Z). Origin = middle of the grip.

Out: scanner_N.json + scanner_N.png (one mesh, one texture), scanner_N_glow.json (Neon, vertex colours only), scanner_N_rig.json (bones, poses, grip).
Bones: `antenna` turns about the upright mast in all three; 0 has `needle`; 1 and 2 have `sweep` (the beam on the screen); 1 has `rod_left`, `rod_right`.
--form = raw form only, no texture.

Wanted departures from the drawings (after two rounds of blind checks):
  all  0.85 (0), 0.99 (1), 0.9 (2) of the drawn size; antenna turns on a bearing of its own; its free turn is measured (rig: `limit` of `antenna`)
  0    lid looks higher up (40 instead of 34 degrees); the fork holds the lamp below its prongs in front of the lid; sheet bracket with a bolt instead of tape; tin smaller and crooked; punched vent behind; the wire ends on the mast
  1    rods unequal and widely splayed, one leans to the player, one away, on a turntable that may turn 35 degrees to either side; one bow instead of two, loudspeaker on the other side; square frame round the screen; short strap at the side
  2    body a quarter narrower and taller than wide, round corners, controls under the screen; mast 0.14 studs higher and the two long rods shorter below, so that nothing comes near the housing; orange balls only on the two longest rods; moulded grip; cooling fins behind; copper, grey front panel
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
LIMIT = {1: [-35, 35]}  # how far `antenna` may turn to either side, degrees; the others turn all round
NAMES = {0: "Tin Dish", 1: "Signal Box", 2: "Yagi Scanner"}
SCALE = {0: 0.85, 1: 0.99, 2: 0.9}
GRIP = {0: (0, -1.04, 0), 1: (0, -1.07, 0), 2: (0, -1.13, 0)}  # middle of the wrapped or ribbed stretch, in the measures of the template
TIP = {0: (0, 0.96, 0.07), 1: (0, 0.6, -0.04), 2: (0, 1.46, -0.06)}  # where the antenna sits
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


def sieve(xs, ys, holes, thick, deep, paint):
    """Sheet with real holes, looks along +z; xs, ys = lines of the grid, holes = {(column, row): (half width, half height, cut corner)}. Its back is open, it sits on something."""
    half, v, f = thick / 2, [(x, y, thick / 2) for y in ys for x in xs], []
    nx, ny, all_ = len(xs), len(ys), []
    at = lambda i, j: j * nx + i
    for j in range(ny - 1):
        for i in range(nx - 1):
            four = (at(i + 1, j + 1), at(i, j + 1), at(i, j), at(i + 1, j))
            if (i, j) not in holes:
                f.append(four)
                continue
            w, t, c = holes[i, j]
            mx, my, k = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, len(v)
            all_.append((mx, my, w, t, c))
            ring = [(w, t - c), (w - c, t), (c - w, t), (-w, t - c), (-w, c - t), (c - w, -t), (w - c, -t), (w, c - t)]
            v += [(mx + x, my + y, z) for z in (half, half - deep) for x, y in ring]
            for q in range(4):
                f += [(k + 2 * q, four[q], k + 2 * q + 1), (k + 2 * q + 1, four[q], four[(q + 1) % 4], k + (2 * q + 2) % 8)]
            f += [(k + q, k + (q + 1) % 8, k + 8 + (q + 1) % 8, k + 8 + q) for q in range(8)] + [tuple(range(k + 8, k + 16))]
    rim = [at(i, 0) for i in range(nx)] + [at(nx - 1, j) for j in range(1, ny)] + [at(i, ny - 1) for i in range(nx - 2, -1, -1)] + [at(0, j) for j in range(ny - 2, 0, -1)]
    k = len(v)
    v += [(v[q][0], v[q][1], -half) for q in rim]
    f += [(k + i, k + (i + 1) % len(rim), rim[(i + 1) % len(rim)], q) for i, q in enumerate(rim)]

    def spot(p, nn, a):
        x, y, z = p.T
        far = np.full(len(x), 9.0)
        for mx, my, w, t, c in all_:
            qx, qy = np.abs(x - mx) - w, np.abs(y - my) - t
            far = np.minimum(far, np.maximum(np.maximum(qx, qy), (qx + qy + c) * 0.707))
        cheek = nn[:, 2] > 0.8
        rand = np.minimum(np.minimum(x - xs[0], xs[-1] - x), np.minimum(y - ys[0], ys[-1] - y))
        hole = (far < 0.0015) & (z < half - 1e-4)
        return SimpleNamespace(x=x, y=y, z=z, d=x, front=cheek, hole=hole, edge=np.where(hole, 9.0, np.where(cheek, np.minimum(rand, np.maximum(far, 0)), half - z)), nook=np.full(len(x), 9.0))

    return solid(v, f, spot, lambda s: lay(paint(s), SOOT, 0.93 * s.hole))


def slots(wide, high, n, paint, thick=0.05, deep=0.03, rim=0.03, gap=0.5):
    """Grille of n lying slots that go in `deep`."""
    step_ = (high - 2 * rim) / n
    return sieve([-wide / 2, wide / 2], [-high / 2, *[-high / 2 + rim + step_ * i for i in range(1, n)], high / 2], {(0, i): (wide / 2 - rim, step_ * gap / 2, step_ * gap / 4) for i in range(n)}, thick, deep, paint)


WAYS = {"z": (0, 0, 0), "-z": (180, 0, 0), "x": (0, 90, 0), "-x": (0, -90, 0), "y": (-90, 0, 0), "-y": (90, 0, 0)}


def bolt(at, r=0.04, way="z", seed=0, color=DARK, high=0.04):
    """Hexagonal head on its washer, looks along `way`."""
    return put(lathe([(r * 1.35, -0.02), (r * 1.35, 0.008), (r, 0.01), (r, high), (0, high)], metal(color, 200 + seed, rub=0.9), 6, bevel=0.006), at, WAYS[way])[0]


def screw(at, r=0.035, way="z", seed=0, slot=30):
    def paint(s):
        a = math.radians(slot)
        return lay(metal(BARE * 0.85, 210 + seed, rub=0.6, oil=0.3)(s), SOOT, 0.9 * (s.fore > 0.5) * (1 - step(np.abs(s.x * math.sin(a) - s.y * math.cos(a)), 0.006, 0.010)))

    return put(lathe([(r, -0.02), (r, 0.012), (r * 0.8, 0.022), (0, 0.022)], paint, 12, bevel=0, angle=40), at, WAYS[way])[0]


def hold(y, long=0.95, seed=0):
    """Short handle under the box: white collar, orange ring, rubber rings, foot. Measures of hold() in scanner.mjs."""
    n = round((long - 0.28) / 0.13)

    def paint(s):
        c = np.where((s.d < 0.1)[:, None], white(seed + 1)(s), plain(A(DARK) * 1.35 + 0.012)(s))
        c = np.where(((s.d > 0.103) & (s.d < 0.187))[:, None], orange(seed + 3)(s), c)
        return c

    def grip(s):
        c = plain(A(DARK) * 1.35 + 0.012)(s)
        c = lay(c, SOOT, 0.7 * (1 - step(s.r, 0.160, 0.185)))  # dark between the rings
        return lay(c, hexa("858b8e"), 0.6 * step(s.r, 0.2045, 0.2075))  # one even worn band on the crest of every ring

    top = [(0, -0.02), (0.222, -0.02), (0.222, 0.095), (0.205, 0.105), (0.205, 0.185), (0.15, 0.2), (0.15, 0.3)]
    rings = [q for i in range(n) for q in ((0.155, 0.275 + i * 0.13), (0.2, 0.298 + i * 0.13), (0.214, 0.34 + i * 0.13), (0.2, 0.382 + i * 0.13))] + [(0.155, 0.275 + n * 0.13)]
    foot = [(0.145, long - 0.03), (0.205, long + 0.02), (0.205, long + 0.13), (0.15, long + 0.19), (0, long + 0.19)]
    return put([lathe(top, paint, 20, "-y", bevel=0.012), lathe(rings, grip, 16, "-y", bevel=0, angle=70), lathe(foot, paint, 20, "-y", bevel=0.014)], (0, y, 0))


def mould(y):
    """Moulded upright handle of the best one: rubber shell with a belly for the palm, grey inlay in front and behind, white shoe. The same in front and behind."""

    def shell(s):
        panel = np.hypot(np.maximum(np.abs(s.x) - 0.045, 0), np.maximum(np.abs(s.y + 0.64) - 0.22, 0)) - 0.035  # long inlay with round ends
        c = np.where((panel < 0)[:, None], grey(66, 0)(s), bumper(64)(s))
        for k_ in range(6):  # short cross ribs for the fingertips
            c = lay(c, A(DARK) * 1.1, 0.9 * (panel < -0.016) * line(s.y + 0.64 - (k_ - 2.5) * 0.068, 0.013, 0.2))
        return lay(c, SOOT, 0.85 * line(panel, 0.007))

    belly = [(-0.03, -1.0), (0.018, -0.985), (0.022, -0.93), (0.012, -0.86), (0.014, -0.77), (0.028, -0.68), (0.040, -0.59), (0.043, -0.50), (0.036, -0.41), (0.012, -0.33), (-0.02, -0.27)]
    top = [(0, -0.02), (0.222, -0.02), (0.222, 0.095), (0.205, 0.105), (0.205, 0.185), (0.15, 0.2), (0.15, 0.3)]
    collar = lambda s: np.where((s.d < 0.1)[:, None], white(61)(s), np.where((s.d < 0.187)[:, None], orange(63)(s), metal(DARK, 62, rub=0.7)(s)))
    shoe = lambda s: np.where((s.y > -1.045)[:, None], plain(ORANGE)(s), white(68, chips=0.3)(s))
    parts = [lathe(top, collar, 20, "-y", bevel=0.008), {**loaf(0.34, 0.38, 0.14, belly, shell, bevel=0, arc=4), "fine": 1.3}]
    parts.append(loaf(0.34, 0.38, 0.14, [(-0.03, -1.15), (0.015, -1.125), (0.032, -1.05), (0.032, -1.0), (0.0, -0.985)], shoe, bevel=0, arc=4))
    return put(parts, (0, y, 0))


# Paint ---------------------------------------------------------------------------------------------------------------------------


def calm(color, seed=0, rust=0.0, cuts=(), deco=(), turned=0.0):
    """Quiet sheet: one tone under the light, thin bright edges, a few single scratches (pieces of line in x, y of the form), rust only in the lower seam."""

    def paint(s):
        p = s.p
        c = np.broadcast_to(A(color, float), p.shape).copy()
        for d in deco:
            c = d(s, c)
        c = c * (0.92 + 0.22 * step(s.n[:, 2], -0.1, 0.75) - 0.10 * step(-s.n[:, 2], 0.0, 0.8))[:, None]
        if turned:
            c = c * (1 + turned * noise(np.stack([s.r * 30, s.r * 0, s.r * 0], axis=1), 1.0, seed + 2, 1))[:, None]
        c = lay(c, c * 0.5, 0.5 * (1 - step(s.nook, 0.0, 0.03)))
        rag = s.edge + 0.006 * noise(p, 24, seed + 4, 1)
        c = lay(c, c * 0.4 + A(BARE) * 0.55 + 0.03, 0.8 * step(noise(p, 4, seed + 5, 1), -0.25, -0.1) * (1 - step(rag, 0.008, 0.013)))
        if rust:
            low = s.edge + 0.02 * noise(p, 11, seed + 7, 2) + 0.05 * (1 - step(noise(p, 3.4, seed + 8, 1), 0.16, 0.28))
            c = lay(c, hexa("6f3d26"), rust * (1 - step(low, 0.018, 0.026)))
        q = np.stack([s.x, s.y, s.x * 0], axis=1)
        for i, (a, e) in enumerate(cuts):
            c = lay(c, c * 1.12 + 0.07, 0.75 * (1 - step(h.dash(q, (*a, 0), (*e, 0)), 0.002, 0.0055)))
        return c

    return paint


def bumper(seed=0):
    """Black rubber that has been set down often: a shade lighter than the metal, grey scuffs along the edges and on the crests."""

    def paint(s):
        p = s.p
        c = np.broadcast_to(A(DARK) * 1.35 + 0.012, p.shape).copy()
        c = lay(c, c * 1.22 + 0.02, 0.7 * step(s.n[:, 2], 0.2, 0.9))
        c = lay(c, SOOT, 0.7 * (1 - step(s.nook, 0.0, 0.02)))
        some = step(noise(p, 4.0, seed, 1), -0.12, 0.02)
        rag = s.edge + 0.010 * noise(p, 20, seed + 1, 2)
        c = lay(c, hexa("7f8588"), 0.75 * some * (1 - step(rag, 0.012, 0.020)))
        return lay(c, hexa("7f8588"), 0.40 * some * step(getattr(s, "crest", p[:, 0] * 0) + 0.25 * noise(p, 16, seed + 2, 2), 0.88, 1.02))

    return paint


def plain(color, seed=0):
    """One even coat, bright thin edge."""
    return lambda s: lay(np.broadcast_to(A(color, float), s.p.shape) * (0.94 + 0.14 * step(s.n[:, 2], -0.1, 0.7))[:, None], A(color, float) * 0.6 + 0.38, 0.55 * (1 - step(s.edge, 0.004, 0.008)))


def tag(text, wide, high, letters, field, ink, seed=0):
    """Small name plate for the back, read from behind (-z); four times the texels, so that the letters stay sharp."""
    skin = plain(field, seed)
    return {**plate(rounded(wide, high, 0.03, arc=2), 0.03, lambda s: stencil(text, letters, (0, 0), 0.0115, ink, 0.0015)(s, skin(s)), 0.007), "fine": 3.0}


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


def stencil(text, high, at, wide=0.016, color=DARK, soft=0.005):
    """Letters sprayed on the back (-z), readable from there."""
    u = high / 6
    bars = [[((q[0] + 5.6 * i - (len(text) * 5.6 - 1.6) / 2) * u + at[0], (q[1] - 3) * u + at[1], 0) for q in (t[:2], t[2:])] for i, ch in enumerate(text) for t in b.STROKES[ch]]

    def deco(s, c):
        q = np.stack([-s.x, s.y, s.x * 0], axis=1)
        d = np.min([h.dash(q, *t) for t in bars], axis=0)
        return lay(c, color, 0.95 * (s.z < 0) * (s.n @ A(AXES[:, 2]) < -0.5) * (1 - step(d, wide - soft, wide + soft)))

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

    def frame(s):  # the innermost lip is a black seal; the screen shines on it, not on the lacquer
        seal = (s.r < r + 0.0135) & (s.d > 0.0)
        c = np.where(seal[:, None], A(DARK) * 0.7, ring(s))
        return lay(c, TEAL * 0.75, 0.85 * seal * (1 - step(s.r, r - 0.006, r + 0.0135)))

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

LID = ((0.02, 0.965, 0.06), (-40, 24, 0), 0.97)  # place, turn, size of the lid in front of its mast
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

    cool = TIN * (0.80, 0.85, 0.89)
    front = calm(cool, 5, turned=0.05, cuts=(((-0.70, 0.12), (-0.50, 0.28)), ((-0.66, 0.06), (-0.55, 0.15)), ((0.34, -0.60), (0.58, -0.42)), ((0.22, -0.40), (0.30, -0.24))))
    behind = calm(cool * 1.12, 6, turned=0.05, rust=0.8, cuts=(((-0.45, -0.35), (-0.2, -0.55)), ((0.3, 0.45), (0.55, 0.3))))

    def tin(s):
        inside = s.fore > 0.05
        c = np.where(inside[:, None], front(s), behind(s))
        for a, half, tone in ((118, 24, 1.07), (296, 30, 1.06), (28, 20, 0.93), (205, 26, 0.94)):  # spun sheet: broad bright and dark fans with a clear edge
            far = np.abs((s.g - a + 180) % 360 - 180) 
            c = lay(c, c * tone, inside * (1 - step(far, half - 2, half + 2)) * step(s.r, 0.07, 0.16))
        c = lay(c, c * 0.45 + TEAL * 0.5, 0.8 * inside * (1 - step(np.hypot(s.x - 0.05, s.y - 0.06), 0.12, 0.46)))  # the little lamp shines into the lid
        c = lay(c, c * 0.5, 0.5 * line(s.r - 0.57, 0.018) * inside)
        c = lay(c, (0.92, 0.93, 0.89), 0.8 * ~inside * step(s.r, 0.832, 0.838))  # seen from behind the rim is a clean bright line
        return lay(c, (0.92, 0.93, 0.89), 0.6 * step(s.r, 0.842, 0.86))  # rolled rim rubbed bright

    lid = [lathe(row, tin, 42, bevel=0, bend=dent, angle=38)]
    lid.append(lathe([(0, -0.15), (0.11, -0.15), (0.155, -0.10), (0.155, -0.04), (0.08, 0.02), (0.08, 0.115), (0, 0.115)], dark, 16, bevel=0.01))
    lid.append(lathe([(0.1, 0.14), (0.1, 0.17), (0.045, 0.175), (0.045, 0.215), (0, 0.215)], dark, 12, bevel=0.006))

    # the fork, bent to a gooseneck, taped to the rim; the little lamp sits in a cup in front of its prongs and looks into the lid
    steel = metal(TIN * 0.95, 11, rub=0.9, oil=0.3)
    neck = smooth([(0, 0.79, 0.44), (0, 0.87, 0.58), (0, 0.89, 0.80), (0, 0.84, 1.02), (0, 0.72, 1.18), (0, 0.60, 1.215)], 3)
    arm = [tube(neck, 0.040, steel, 8)]
    wire = smooth([(0.05, 0.10, -0.06), (0.055, 0.30, 0.075), (0.05, 0.56, 0.17), (0.055, 0.80, 0.30), (0.055, 0.925, 0.40), (0.05, 0.91, 0.58), (0.05, 0.90, 0.80), (0.04, 0.80, 0.97), (0.02, 0.50, 0.94), (0.0, 0.205, 0.848)], 2)
    arm.append(tube(wire, 0.021, sleeve(DARK, 12, ORANGE, 0.05), 6, (False, False)))
    arm += put(lathe([(0.03, -0.035), (0.070, -0.03), (0.070, 0.03), (0.03, 0.035)], b.cloth(19), 12, bevel=0, angle=60), (0.01, 0.89, 0.78))  # a strip of cloth ties the wire to it
    # bracket: a strip of orange sheet folded over the rim, a bolt right through with a nut behind
    strap = orange(17, 1.0)
    arm += [bar((0.19, 0.21, 0.03), strap, 0.008, (0, 0.79, 0.428)), bar((0.19, 0.20, 0.03), strap, 0.008, (0, 0.79, 0.334)), bar((0.19, 0.03, 0.124), strap, 0.008, (0, 0.888, 0.381))]
    arm += [bolt((0, 0.725, 0.443), 0.036, "z", 3, TIN * 0.8), bolt((0, 0.755, 0.319), 0.034, "-z", 4, TIN * 0.8)]
    root = [(-0.108, 0.0), (0.108, 0.0), (0.102, 0.07), (0.074, 0.12), (0.042, 0.17), (0.036, 0.30), (-0.036, 0.30), (-0.042, 0.17), (-0.074, 0.12), (-0.102, 0.07)]
    head = [plate(root, 0.046, steel, 0.010)]
    for x in (-0.087, -0.029, 0.029, 0.087):  # stout prongs; they hold the lamp like fingers
        head.append(tube([(x, 0.02, 0), (x * 0.96, -0.24, -0.006), (x * 0.78, -0.30, -0.032), (x * 0.74, -0.325, -0.040)], [0.0215, 0.020, 0.016, 0.012], steel, 6))
    # the lamp hangs below the tips of the prongs, where nothing hides it, and looks into the lid
    head.append(lathe([(0, 0.0), (0.055, 0.0), (0.084, 0.05), (0.084, 0.125), (0.070, 0.125), (0.062, 0.09)], dark, 18, "-y", bevel=0.006, at=(0, -0.27, -0.105)))
    head += put(lathe([(0.060, -0.027), (0.104, -0.022), (0.104, 0.022), (0.060, 0.027)], b.cloth(20), 12, "y", bevel=0, angle=70, bend=lambda v: v * A((1.12, 1.18, 1))), (0, -0.325, -0.088))
    lamp = put(ball(0.078, None, sides=18, rings=10), (0, -0.425, -0.105))
    bow = lambda p: put(put(p, (0, 0.42, 1.10), (32, 0, 0)), rot=(0, 0, ROLL))
    lid += put(arm, rot=(0, 0, ROLL)) + bow(head)
    out = on("antenna", put(lid, at, rot, size))
    glow = on("antenna", put(shine(bow(lamp)[0], TEAL), at, rot, size))

    # mast: a wooden spoon through the lid of the tin; on top a cotton reel that turns, with a strip of tin up to the knob
    out.append(lathe([(0.075, 0.1), (0.075, 0.6)], timber(WOOD, 21), 12, "y", bevel=0, at=(0, 0, -0.04)))
    reel = [(0, 0.53), (0.16, 0.53), (0.16, 0.57), (0.11, 0.595), (0.11, 0.675), (0.16, 0.70), (0.16, 0.74), (0, 0.74)]
    out += on("antenna", lathe(reel, timber(hexa("b08a5f"), 23), 16, "y", bevel=0.01, at=(0, 0, -0.04)))
    out += on("antenna", lathe([(0.1, 0.60), (0.135, 0.605), (0.14, 0.635), (0.135, 0.665), (0.1, 0.67)], enamel(ORANGE, [lambda s, c: lay(c, c * 0.6, 0.7 * line((s.d * 70) % 1 - 0.5, 0.16))], 24, 0), 16, "y", bevel=0, angle=80, at=(0, 0, -0.04)))  # rest of the thread
    strip = metal(TIN * 0.9, 27)
    foot = put([block((0.18, 0.03, 0.28), strip, 0.01, (0, 0.755, 0.005)), screw((0, 0.77, -0.06), 0.032, "y", 1)], (0, 0, -0.04), (0, 24, 0))
    foot += put([block((0.16, 0.26, 0.028), strip, 0.01, (0, -0.055, -0.162)), bolt((0, 0, -0.172), 0.034, "-z", 2)], at, rot, size)
    out += on("antenna", foot)
    for i, y in enumerate((0.43, 0.48)):  # end of the wire, wound twice round the spoon
        out += put(lathe([(0.07, -0.02), (0.1, -0.012), (0.1, 0.012), (0.07, 0.02)], metal(COPPER * 0.72, 26 + i, rub=0.8), 14, "y", bevel=0, angle=70), (0, y, -0.04), (4, 0, 3))

    # cookie tin with a lid, a little too small for the lid on top, taped shut
    def print_(s, c):
        """The print: cream with an orange line below; gone only along the lower seam."""
        on_ = (s.y < 0.15) * (s.y > -0.325 + 0.012 * noise(s.p, 9, 32, 1))
        c = lay(c, CLOTH * 1.14, on_)
        return lay(c, ORANGE, 0.95 * on_ * (np.abs(s.y + 0.285) < 0.022))

    w, d = 0.98, 0.42
    box = [loaf(w, d, 0.1, [(-0.02, -0.385), (0.018, -0.385), (0.018, -0.35), (0, -0.34), (0, 0.2)], calm(TIN * 0.95, 31, rust=0.85, deco=[print_], cuts=(((0.16, -0.2), (0.33, -0.28)), ((-0.24, 0.1), (-0.13, 0.03)), ((-0.18, 0.11), (-0.11, 0.065)))), bevel=0.008)]
    box.append(loaf(w, d, 0.1, [(0, 0.14), (0.035, 0.14), (0.035, 0.235), (0.01, 0.275), (-0.03, 0.275), (-0.05, 0.26)], calm(TIN * 0.98, 33, cuts=(((0.1, 0.17), (0.24, 0.22)), ((-0.2, 0.16), (-0.12, 0.2))))))
    # back: a vent, a punched sheet let into a low frame, two screws
    vent = [plate([(-0.21, -0.125), (0.21, -0.125), (0.21, 0.125), (-0.21, 0.125)], 0.06, calm(TIN * 0.86, 45), 0.010, [(-0.185, -0.10), (0.185, -0.10), (0.185, 0.10), (-0.185, 0.10)], 0.055)]
    vent.append(sieve([-0.185, -0.12, -0.04, 0.04, 0.12, 0.185], [-0.10, 0, 0.10], {(i, j): (0.027, 0.027, 0.0158) for i in (1, 2, 3) for j in (0, 1)}, 0.04, 0.026, calm(TIN * 0.62, 46)))
    vent += [screw((x, 0, 0.022), 0.024, "z", 7 + i, 25 + 70 * i) for i, x in enumerate((-0.152, 0.152))]
    box += put(vent, (0.02, -0.075, -d / 2 - 0.022), (0, 180, 0))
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

    box += put([lathe([(0.225, -0.03), (0.225, 0.05), (0.2, 0.075), (0.182, 0.075), (0.176, 0.03)], dark, 30, bevel=0.01), {**lathe([(0.185, 0.03), (0, 0.032)], dial, 36, bevel=0), "fine": 1.8}], (-0.08, -0.06, d / 2))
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
    out.append(tube(smooth([start, start + (0.15, 0.0, 0.0), (0.80, 0.17, 0.02), (0.78, 0.36, 0.02), (0.54, 0.46, 0.0), (0.28, 0.42, -0.03), (0.06, 0.45, -0.04)], 4), 0.032, sleeve(ORANGE, 41, COPPER, 0.04), 8, (False, False)))

    # handle: a piece of broomstick with strips of cloth
    out.append(lathe([(0, -1.56), (0.135, -1.56), (0.135, -0.34), (0, -0.34)], timber(WOOD * 0.85, 43), 16, "y", bevel=0.02))
    arc = [(0.145 + math.cos(a) * 0.055, math.sin(a) * 0.07) for a in np.radians((-110, -45, 0, 45, 110))]
    for i in range(5):
        out += put(lathe(arc, b.cloth(45 + i), 16, "y", bevel=0, angle=80, phase=i * 9), (0, -0.79 - i * 0.13, 0), (10, 0, 8))
    out.append(bar((0.38, 0.1, 0.36), tape(51, "z"), 0.03, (0, -0.41, 0), (0, 4, 3)))

    pin = tuple(turn(BOX) @ A((-0.08, -0.11, d / 2 + 0.04)))
    bones = [("root", None, GRIP[0], "handle, tin and mast"), ("antenna", "root", (0, 0.63, -0.04), "the lid with its fork, turns about the upright mast (y)"), ("needle", "root", pin, "needle of the gauge, turns about z")]
    poses = {"rest": {"antenna": [0, 0, 0], "needle": [0, 0, 0]}, "open": {"antenna": b.to_game(turn((0, 156, 0))), "needle": b.to_game(turn((0, 0, 50)))}}
    return out, glow, bones, poses


# Tier 1: Signal Box ----------------------------------------------------------------------------------------------------------------

RODS = (("rod_left", 0.2, (18, 0, 48), 0.48, 0.40), ("rod_right", -0.2, (-18, 0, -38), 0.58, 0.58))  # name, foot, lean (20 degrees to the player, 20 away), length of the sleeve, length of the rod drawn out


def signal_box():
    dark = metal(DARK, 3, rub=0.6)
    out, glow = [], []
    eye = (-0.19, 0.0)
    out.append(loaf(1.16, 0.44, 0.07, [(0, -0.44), (0, 0.44)], white(5, [ticks((0.37, 0.19), 0.115, (-40, 0, 40, 90, 140, 180, 220)), ticks((0.37, -0.04), 0.09, (20, 90, 160))])))
    for y in (-0.42, 0.42):
        out.append(loaf(1.16, 0.44, 0.07, [(-0.02, y - 0.08), (0.035, y - 0.08), (0.035, y + 0.08), (-0.02, y + 0.08)], bumper(7), bevel=0.025))
    # screen in a square frame with four screws
    out.append(put(plate(rounded(0.69, 0.66, 0.09), 0.05, grey(9), 0.012), (*eye, 0.235))[0])
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        out.append(screw((eye[0] + x * 0.295, eye[1] + y * 0.28, 0.26), 0.026, "z", i, 40 * i))
    body, stand, run = screen(0.25, 11, rubber(13, dust=0.1), ((-0.45, 0.3, 0.030), (0.3, -0.5, 0.026), (-0.2, -0.35, 0.022)), (84, 52))
    place = lambda p: put(p, (*eye, 0.25))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for y, r, c, a in ((0.19, 0.1, orange(15, 0.15), 40), (-0.04, 0.075, rubber(16), -50)):
        out += put([lathe([(r, 0), (r, 0.07), (r * 0.8, 0.1), (0, 0.1)], c, 24, bevel=0.012), block((0.022, r * 0.8, 0.02), white(17, chips=0), 0.005, (0, r * 0.45, 0.1))], (0.37, y, 0.22), (0, 0, a))
    out += put(slots(0.24, 0.152, 3, white(18, chips=0.4), rim=0.018), (0.37, -0.232, 0.226))
    # one bow to carry it on the left, the flat loudspeaker on the right
    for y in (-0.235, 0.235):
        out.append(block((0.04, 0.13, 0.16), dark, 0.01, (-0.59, y, 0)))
    out.append(tube([(-0.56, 0.235, 0), (-0.72, 0.2, 0), (-0.76, 0.14, 0), (-0.76, -0.14, 0), (-0.72, -0.2, 0), (-0.56, -0.235, 0)], 0.045, lambda s, a=dark, o=orange(21): np.where((np.abs(s.d - s.long / 2) < 0.13)[:, None], o(s), a(s)), 10))
    frame = [(-0.18, -0.30), (0.18, -0.30), (0.18, 0.30), (-0.18, 0.30)]
    side = [plate(frame, 0.06, grey(23), 0.012, [(-0.14, -0.225), (0.14, -0.225), (0.14, 0.225), (-0.14, 0.225)], 0.05)]
    side.append(put(slots(0.28, 0.45, 5, grey(24, 0.3), 0.05, 0.027, rim=0.03), (0, 0, -0.012))[0])
    side += [screw((0, y, 0.028), 0.026, "z", 8 + i, 30 + 50 * i) for i, y in enumerate((-0.262, 0.262))]
    out += put(side, (0.595, 0, 0), (0, 90, 0))
    # back: battery hatch with an orange latch and two screws, slots for the warmth
    out += put(plate(rounded(0.9, 0.54, 0.05, arc=2), 0.05, white(25), 0.014), (0, -0.01, -0.225))
    out.append(block((0.16, 0.1, 0.06), orange(27), 0.015, (0, 0.235, -0.25)))
    out += [screw((x, -0.21, -0.25), 0.034, "-z", 4 + i, 20 + 50 * i) for i, x in enumerate((-0.35, 0.35))]
    out += put(slots(0.28, 0.22, 3, white(28, chips=0.4), rim=0.025), (0.25, 0.0, -0.256), (0, 180, 0))
    out += put(tag("S-1", 0.42, 0.22, 0.13, hexa("aab2b4"), DARK, 29), (-0.17, 0.0, -0.258))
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
    # strap, hangs short from an eye at the side of the lower bumper, below the bow: clear of the hand and of the forearm
    out += put(tube(b.arc(0.05, -100, 100, 8), 0.02, metal(TIN, 63, rub=0.6), 8), (-0.60, -0.43, 0), (0, 180, 0))
    loop = smooth([(0.0, 0.0, 0), (0.05, -0.08, 0), (0.085, -0.20, 0), (0.06, -0.31, 0), (0.0, -0.345, 0), (-0.06, -0.31, 0), (-0.085, -0.20, 0), (-0.05, -0.08, 0), (0.0, 0.0, 0)], 3)
    out += put([tube(loop, 0.02, bumper(65), 6, (False, False), flat=2.6), block((0.09, 0.08, 0.14), orange(67), 0.015, (0, -0.07, 0))], (-0.645, -0.455, 0))
    bones = [("root", None, GRIP[1], "handle and box"), ("antenna", "root", (0, 0.55, -0.04), "turntable with both rods, turns about the upright axis (y)"), ("sweep", "root", (*eye, 0.29), "beam on the screen, turns about z")]
    bones += [(n, "antenna", (-x, 0.68, -0.04), "rod, springs in its foot") for n, x, *_ in RODS]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    poses = {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, 30, 0))), "rod_left": b.to_game(turn((0, 0, 4))), "rod_right": b.to_game(turn((0, 0, -4)))}}
    return out, glow, bones, poses


# Tier 2: Yagi Scanner ---------------------------------------------------------------------------------------------------------------

COMB = ((-1.20, 0.72, 0.54), (-0.78, 0.57, 0.54), (-0.36, 0.45, 0.45), (0.25, 0.36, 0.36), (0.71, 0.28, 0.28), (1.14, 0.21, 0.21))  # place on the boom, length above and below it; the first one is the reflector
RAISE = 0.16  # mast higher than in the drawing, so that no rod comes down to the housing


def yagi():
    dark = metal(DARK, 3, rub=0.6)
    copper = metal(hexa("9a5a38"), 4, rub=0.3, oil=0.15)
    out, glow = [], []
    def seam(s, c):
        """Two halves of sheet; behind, in the upper half, the joint of a service lid and a few scratches along its edges."""
        c = lay(c, SOOT, 0.6 * line(s.z + 0.08, 0.008))
        back = s.z < -0.2395
        lid = np.hypot(np.maximum(np.abs(s.x + 0.13) - 0.20, 0), np.maximum(np.abs(s.y - 0.36) - 0.065, 0)) - 0.03
        c = lay(c, c * 1.1 + 0.05, 0.7 * back * line(lid - 0.010, 0.005))  # light on the lower lip
        c = lay(c, SOOT, 0.75 * back * line(lid, 0.006, 0.3))
        q = np.stack([s.x, s.y, s.x * 0], axis=1)
        for a, e in (((-0.37, 0.475), (-0.30, 0.435)), ((-0.345, 0.485), (-0.31, 0.465)), ((0.085, 0.29), (0.125, 0.25)), ((-0.06, 0.475), (0.02, 0.50)), ((0.36, 0.44), (0.395, 0.37))):
            c = lay(c, hexa("8d9598"), 0.8 * back * (1 - step(h.dash(q, (*a, 0), (*e, 0)), 0.0025, 0.006)))
        return c

    out.append(plate(rounded(0.94, 1.08, 0.17, arc=6), 0.48, white(5, [seam, ticks((0.27, -0.38), 0.085, (-30, 30, 90, 150, 210))]), 0.065))
    out.append(put(plate(rounded(0.80, 0.94, 0.12), 0.04, grey(7), 0.012), (0, 0.0, 0.24))[0])
    eye = (0, 0.1)
    body, stand, run = screen(0.28, 11, orange(9, 0.15), ((-0.45, 0.3, 0.030), (0.3, -0.5, 0.028), (-0.2, -0.35, 0.022), (-0.62, -0.22, 0.018), (0.55, -0.12, 0.022)), (84, 62), rich=True)
    place = lambda p: put(p, (*eye, 0.255))
    out += place(body)
    glow += place(stand) + on("sweep", place(run))
    for x in (-1, 1):
        out.append(block((0.11, 0.66, 0.32), dark, 0.03, (0.49 * x, 0.02, 0)))
        for y in (0.2, 0.02, -0.16):
            out.append(bar((0.13, 0.055, 0.36), copper, 0.012, (0.505 * x, y, 0)))
        out += [bolt((0.335 * x, y, 0.255), 0.03, "z", 5 + i) for i, y in enumerate((0.405, -0.405))]
    # below the screen: a row of three lit bars, and a knob
    out.append(block((0.34, 0.13, 0.05), dark, 0.015, (-0.12, -0.36, 0.265)))
    for i in range(3):
        glow.append(shine(block((0.075, 0.07, 0.03), None, 0.01, (-0.22 + i * 0.1, -0.36, 0.283)), TEAL * (1.0, 0.8, 0.45)[i]))
    out += put([lathe([(0.075, 0), (0.075, 0.07), (0.06, 0.09), (0, 0.09)], dark, 20, bevel=0.01), block((0.02, 0.055, 0.016), white(17, chips=0), 0.004, (0, 0.035, 0.09))], (0.2, -0.36, 0.255), (0, 0, -35))

    # back: upright cooling fins on a grey foot, an orange strip beside them, the name plate below; the lead of the antenna runs in a clip up to the mast
    fins = plain(A(DARK) * 1.45)
    out.append(block((0.60, 0.48, 0.05), grey(25), 0.014, (-0.02, -0.02, -0.25)))
    out += [bar((0.036, 0.40, 0.09), fins, 0.009, (-0.02 + (i - 2) * 0.096, -0.02, -0.30)) for i in range(5)]
    out += [bolt((-0.02 + x, -0.02, -0.27), 0.024, "-z", 4 + i) for i, x in enumerate((-0.262, 0.262))]
    out += put(tag("S-2", 0.36, 0.17, 0.105, A(DARK) * 1.1, WHITE, 28), (-0.10, -0.41, -0.25))
    out.append(bar((0.15, 0.05, 0.04), plain(ORANGE), 0.010, (0.20, -0.41, -0.25)))
    out.append(put(lathe([(0, 0), (0.06, 0), (0.06, 0.05), (0.042, 0.09), (0, 0.09)], dark, 14, bevel=0.01), (0.27, 0.32, -0.23), (180, 0, 0))[0])
    lead = smooth([(0.27, 0.32, -0.30), (0.28, 0.34, -0.39), (0.25, 0.47, -0.42), (0.15, 0.60, -0.34), (0.06, 0.74, -0.24), (0.0, 0.90, -0.195), (0.0, 1.03 + RAISE, -0.19)], 3)
    out.append(tube(lead, 0.032, sleeve(hexa("9a5a38"), 29, DARK, 0.03), 8, (False, False)))
    out.append(block((0.11, 0.05, 0.13), dark, 0.012, (0, 0.97, -0.17)))

    # mast: socket, pole with an orange clamp, turning head
    at = (0, 0, -0.06)
    out.append(lathe([(0, 0.50), (0.2, 0.50), (0.2, 0.60), (0.15, 0.64), (0, 0.64)], dark, 20, "y", bevel=0.015, at=at))
    out.append(lathe([(0.085, 0.6), (0.085, 1.05 + RAISE)], white(21), 18, "y", bevel=0, at=at))
    out.append(lathe([(0, 0.69), (0.13, 0.69), (0.13, 0.80), (0, 0.80)], orange(17), 6, "y", bevel=0.012, at=at))
    out.append(lathe([(0, 1.0 + RAISE), (0.15, 1.0 + RAISE), (0.15, 1.05 + RAISE), (0, 1.05 + RAISE)], dark, 20, "y", bevel=0.012, at=at))
    out += on("antenna", lathe([(0, 1.055 + RAISE), (0.14, 1.055 + RAISE), (0.14, 1.2 + RAISE), (0, 1.2 + RAISE)], grey(18), 20, "y", bevel=0.018, at=at))
    comb = [bar((2.66, 0.145, 0.145), white(23), 0.022)]
    comb += [block((0.05, 0.16, 0.16), dark, 0.015, (x, 0, 0)) for x in (-1.33, 1.33)]
    cap = [(0.07 * math.cos(a), 0.07 * math.sin(a)) for a in np.radians(np.linspace(-48, 90, 6))]
    for i, (x, l, low) in enumerate(COMB):
        comb.append(tube([(x, -low, 0), (x, l, 0)], 0.05, copper if i == 1 else metal(DARK, 30 + i, rub=0.5), 10, (False, False)))
        comb.append(block((0.16, 0.2, 0.2), orange(19) if i == 1 else dark, 0.035, (x, 0, 0)))
        comb += [lathe(cap, plain(ORANGE if i < 2 else A(DARK) * 1.3), 14, way, bevel=0, angle=180, at=(x, y, 0)) for y, way in ((-low, "-y"), (l, "y"))]
    comb.append(tube(smooth([(-0.72, -0.07, 0.07), (-0.56, -0.20, 0.13), (-0.28, -0.24, 0.14), (-0.06, -0.12, 0.09)], 5), 0.032, sleeve(hexa("9a5a38"), 41, DARK, 0.04), 8, (False, False)))
    comb.append(block((0.32, 0.24, 0.26), grey(43), 0.04, (0.06, -0.03, 0)))
    comb += [bolt((x, -0.03, 0.13), 0.03, "z", 9) for x in (-0.03, 0.15)]
    comb.append(lathe([(0, 0), (0.07, 0), (0.07, 0.04), (0.05, 0.04), (0.05, 0.02)], dark, 12, bevel=0.005, at=(-0.78, 0, 0.1)))
    bead = shine(ball(0.048, None, (-0.78, 0, 0.13), 14, 8), TEAL)
    up = lambda p: on("antenna", put(p, (0, 1.3 + RAISE, -0.06), matrix=turn((0, 7, 0)) @ turn((0, 0, 9))))  # at rest the whole comb is seen from behind, the short rods a little away from the player
    out += up(comb)
    glow += up(bead)
    out += mould(-0.56)
    bones = [("root", None, GRIP[2], "handle, box and mast"), ("antenna", "root", (0, 1.05 + RAISE, -0.06), "comb of rods, turns about the upright mast (y)"), ("sweep", "root", (*eye, 0.30), "beam on the screen, turns about z")]
    zero = {n: [0, 0, 0] for n, *_ in bones[1:]}
    return out, glow, bones, {"rest": zero, "open": {**zero, "antenna": b.to_game(turn((0, -25, 0)))}}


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
           "bones": [{"name": n, "parent": u, "joint": show(m.TURN @ b.place(tier, q)), "purpose": why, **({"turns": "y", "limit": LIMIT.get(tier, [-180, 180])} if n == "antenna" else {})} for n, u, q, why in bones], "poses": poses}
    (folder / f"{name}_rig.json").write_text(json.dumps(row, indent=1))
    print("BUILT", name, "triangles", len(all_["f"]), "+", len(g["f"]), "size", info["size"], "above grip", info["above_grip"])


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    for t in [int(x) for x in args[1:] if x.isdigit()] or sorted(NAMES):
        build(t, folder, "--form" in args)
