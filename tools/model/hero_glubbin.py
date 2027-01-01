"""Hero piece Glubbin (rare), after docs/konzept-art/glubbin.png. Shapes and places from tools/concept/species/glubbin.py, see hero_drawn.py for the words.

A long flat gill newt: broad head with a wide mouth that it forgets to close, six gill branches like antlers of red fern with points of light,
a fin that grows out of the back and runs around the tail, short legs with long fingers.
Two meshes: glubbin_skin (texture) and glubbin_glow_skin (Neon).

Departs from the drawing on purpose, for the black outline:
  gills    bent backwards in an arc like antlers (drawing: upright); clear order of size 100 / 70 / 45 percent, lowest pair lifted off the legs;
           leaflets overlap like tiles; both halves of a feather sweep back like an open book, so that no side shows only the edge
  tail     fin 0.39 high (drawing 0.66), starts behind the hips, highest in the middle of the tail, soft waves, thin tip; lower fin small: nothing hangs
           between the legs; in rest the tail swings to one side and its tip curls up
  mouth    closed in rest, pale lower lip, corners a little raised
  head     12 percent wider, with a slight neck behind the gills
  legs     15 percent longer and a little thicker: air under the belly
  eyes     a quarter larger, on clearer bumps, so that they stand out of the flat head
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_drawn as d
import kit as k
import meadow_animals_a as m
from hero_drawn import V, back, both, hexa, ink, lay, step, unit, world

A = np.array
ID, HEIGHT = "glubbin", 2.0
BACK, BELLY, MARBLE, GILL = (hexa(c) for c in ("267677", "DCD2B4", "16484E", "D6583C"))  # back and marbling a touch lighter than on the sheet: the light of the game
MOUTH, INK = hexa("B0493C"), hexa("10282C")
LIGHT = hexa("F58F55")  # Neon brightens: one step darker and more orange than the FFB48A of the sheet
SPINE = A([(0, 0.55, 0.95), (0, 0.59, 0.45), (0, 0.62, -0.10), (0, 0.60, -0.62), (0, 0.56, -1.10), (0, 0.545, -1.55), (0, 0.58, -1.95), (0, 0.68, -2.35)], float)
RAD = A([0.25, 0.262, 0.315, 0.28, 0.195, 0.115, 0.060, 0.018])
CEN, RR = ink.spline(SPINE, 61), ink.spline(RAD, 61)[:, 0]
H = V(0, 0.64, 1.16)  # middle of the head
EYE, R, LOOK = H + V(0.450, 0.165, 0.265), 0.104, unit(V(0.80, 0.30, 0.62))
JAW = H + V(0, -0.055, -0.14)
GILLS = {  # angle, length, place on the head, how far back, where it points when curious and when shy (left side)
    "top": (64, 1.58, 0.07, -0.06, 0.34, V(0.52, 1.0, 0.16), V(0.42, 0.34, -1)),
    "mid": (30, 1.08, 0.005, -0.13, 0.52, V(1.0, 0.42, 0.22), V(0.52, 0.10, -1)),
    "low": (7, 0.72, -0.05, -0.17, 0.55, V(1.0, 0.0, 0.25), V(0.50, -0.09, -1)),
}
LEGS = {  # hip, knee, ankle
    "f": (V(0.28, 0.49, 0.32), V(0.62, 0.55, 0.24), V(0.77, 0.085, 0.40)),
    "h": (V(0.26, 0.49, -0.62), V(0.58, 0.55, -0.74), V(0.70, 0.085, -0.56)),
}
NAMES = {"f": ("arm", "forearm", "hand", "chest"), "h": ("leg", "shank", "foot", "hips")}
CHEST, HIPS = V(0, 0.60, 0.20), V(0, 0.59, -0.42)
TAIL = (-0.92, -1.32, -1.70, -2.04)  # z of the four joints


def gill_line(name):
    ang, long, y, z, far, *_ = GILLS[name]
    t = math.radians(ang)
    way = V(math.cos(t), math.sin(t), -far * 0.854)
    p = H + V(0.37, y, z)
    bow = lambda s: V(0, 0, -0.42 * long / 1.5 * s**2)  # the arc
    side = V(math.sin(t), -math.cos(t), 0) * long / 1.5  # a living stalk: swings out first, then back in
    return [p, p + way * long * 0.20 + side * 0.055 + bow(0.20), p + way * long * 0.50 + side * 0.085 + bow(0.50), p + way * long * 0.80 + V(-0.10, 0.05, 0) + side * 0.02 + bow(0.80), p + way * long * 0.98 + V(-0.24 * math.sin(t) + 0.05, 0.05 * (name != "low"), 0) + bow(1.05)]


w3 = lambda p: tuple(float(x) for x in world(A(p, float)))
limb = lambda a, b, r0, r1: (w3(a), w3(b), r0, r1)
mid_y = lambda z: float(np.interp(-z, -CEN[:, 2], CEN[:, 1]))
at_z = lambda z: V(0, mid_y(z), z)
BONES = [
    ("body", None, at_z(-0.12), "root: middle of the trunk"),
    ("chest", "body", CHEST, "front half of the trunk, sideways wave"),
    ("head", "chest", V(0, 0.64, 0.78), "listens: tilts and turns"),
    ("jaw", "head", JAW, "lower jaw, negative rx opens"),
    ("lid_l", "head", EYE, "blinks"), ("lid_r", "head", EYE * (-1, 1, 1), "blinks"),
    ("hips", "body", HIPS, "rear half of the trunk, sideways wave"),
]
for i, z in enumerate(TAIL):
    BONES.append((f"tail_{i + 1}", f"tail_{i}" if i else "hips", at_z(z), ("tail root with fin", "tail with the highest fin", "rear part of the tail", "tip of the tail")[i]))
for side, sg in (("l", 1), ("r", -1)):
    f = A((sg, 1, 1))
    for name in GILLS:
        BONES.append((f"gill_{name}_{side}", "head", gill_line(name)[0] * f, "gill branch: fans forward when curious, lies along the neck when shy"))
    for which, (hip, knee, ankle) in LEGS.items():
        a, b, c, trunk = NAMES[which]
        BONES += [(f"{a}_{side}", trunk, hip * f, "shoulder" if which == "f" else "hip"), (f"{b}_{side}", f"{a}_{side}", knee * f, "elbow" if which == "f" else "knee"),
                  (f"{c}_{side}", f"{b}_{side}", ankle * f, "foot with four fingers")]


# Forms -------------------------------------------------------------------------------------------------------------------------


def trunk():
    b = ink.Blob(0.14)
    b.chain(list(CEN[::3]), list(RR[::3] * 0.96), k=0.06)
    b.ell(H + V(0, 0.00, 0.02), (0.64, 0.220, 0.45))
    b.ell(H + V(0, -0.01, 0.34), (0.53, 0.155, 0.26), k=0.12)
    b.ell(H + V(0.40, -0.06, 0.02), (0.18, 0.16, 0.25), k=0.10, both=True)  # cheeks
    b.ell(H + V(0, -0.135, -0.22), (0.40, 0.155, 0.40), k=0.14)  # throat: the chin runs round into the chest, no slab
    b.ell(EYE - LOOK * R * 0.45, (R * 1.28,) * 3, k=0.05, both=True)  # bumps of the eyes
    for hip, *_ in LEGS.values():
        b.ell(hip + V(-0.02, 0.0, 0), (0.15, 0.16, 0.19), k=0.10, both=True)
    for name in GILLS:  # fleshy roots of the gills
        line = gill_line(name)
        b.cone(line[0] - (line[1] - line[0]) * 0.21, 0.115, ink.lerp(line[0], line[1], 0.42), 0.085, k=0.05, both=True)
    return b


def leg_form():
    b = ink.Blob(0.05)
    for hip, knee, ankle in LEGS.values():
        b.cone(hip, 0.145, knee, 0.105, both=True)
        b.cone(knee, 0.102, ankle, 0.072, k=0.03, both=True)
        b.ell(ink.lerp(knee, ankle, 0.30) + V(0.01, 0, 0), (0.108, 0.13, 0.108), k=0.05, both=True)
        b.ell(ankle + V(0.01, -0.030, 0.05), (0.108, 0.066, 0.112), k=0.04, both=True)  # palm
    return b


TRUNK, LIMBS = trunk(), leg_form()
most = lambda a, b, k_: np.maximum(a, b) + np.maximum(k_ - np.abs(a - b), 0) ** 2 / (4 * k_)
least = lambda a, b, k_: -most(-a, -b, k_)


def lips(q):
    """Height of the line of the mouth: level in front, a little up at the corners."""
    return JAW[1] + 0.012 - 0.030 * step(q[:, 2], 1.15, 1.45) + 0.008 * np.cos(q[:, 0] * 7) + 0.040 * step(1.34 - q[:, 2], 0.0, 0.26)


def jaw_zone(q, over, behind):
    """Negative in the room of the lower jaw."""
    return most(q[:, 1] - lips(q) - over, behind - q[:, 2], 0.05)


def head_field(q):
    return most(least(TRUNK.d(q), LIMBS.d(q), 0.06), -jaw_zone(q, 0.0, JAW[2] + 0.03), 0.036)


def surface(at, way, far):
    """Distance at which a ray from inside the trunk leaves the skin."""
    line = A(at, float) + np.linspace(0, far, 240)[:, None] * unit(A(way, float))
    out = np.flatnonzero(TRUNK.d(line) > 0)
    return far * (out[0] if len(out) else 239) / 239


def chain(v):
    """Weights along the spine."""
    z, soft = v[:, 2], 0.11
    cuts = [0.62, 0.02, -0.28, *TAIL]  # head | chest | body | hips | tail_1 ..
    names = ["head", "chest", "body", "hips", "tail_1", "tail_2", "tail_3", "tail_4"]
    past = [np.ones(len(z))] + [step(-z, -(c + soft), -(c - soft)) for c in cuts] + [np.zeros(len(z))]
    return {n: past[i] - past[i + 1] for i, n in enumerate(names)}


def weigh(v):
    """Trunk along the spine; legs to their bones."""
    w = chain(v)
    x = np.abs(v[:, 0])
    flat = np.stack([x, v[:, 1], v[:, 2]], axis=1)
    for which, (hip, knee, ankle) in LEGS.items():
        near = (np.abs(v[:, 2] - hip[2]) < 0.46) & (LIMBS.d(v) < TRUNK.d(v) + 0.10)
        leave = near * step(x, hip[0] + 0.00, hip[0] + 0.15)
        along = lambda a, b, r: step((flat - a) @ unit(b - a) / np.linalg.norm(b - a), 1 - r, 1 + r)
        low, foot = along(hip, knee, 0.22), along(knee, ankle, 0.16)
        low = np.maximum(low, step(knee[1] - v[:, 1], 0.08, 0.16))
        for side, sg in (("l", 1), ("r", -1)):
            here = leave * (v[:, 0] * sg > 0)
            for n, part in zip(NAMES[which], ((1 - low), low * (1 - foot), low * foot)):
                w[f"{n}_{side}"] = here * part
        for n in ("head", "chest", "body", "hips", "tail_1", "tail_2", "tail_3", "tail_4"):
            w[n] = w[n] * (1 - leave)
    return w


# Paint -------------------------------------------------------------------------------------------------------------------------


def hide(p, q):
    """Back of the animal: teal, large soft islands of marbling, few cream flecks."""
    wave = h.noise(p * (1, 0.72, 1), 3.4, 5) * 0.7 + h.noise(p, 8, 2) * 0.3
    c = np.tile(BACK, (len(p), 1))
    c = lay(c, BACK * 1.30, step(-wave, 0.16, 0.21) * 0.6)
    c = lay(c, MARBLE, step(wave, 0.09, 0.115))
    c = lay(c, MARBLE * 1.35, step(wave, 0.27, 0.30) * 0.6)
    c = lay(c, BACK * 1.45, h.line(wave - 0.10, 0.014) * 0.35)
    here = (np.abs(q[:, 0]) < 0.42) | (q[:, 2] > 0.8)
    return lay(c, BELLY, (1 - step(dots(p * (1, 0.62, 1), 5.2, 0.34), -0.006, 0.006)) * here)


def dots(p, scale, share):
    """Distance to clean round dots, scattered with room between them (negative inside)."""
    cell, best = np.floor(p * scale), np.full(len(p), 9.0)
    roll = lambda g, s: np.modf(np.abs(np.sin(g @ A((127.1, 311.7, 74.7)) + s * 19.19) * 43758.5453))[0]
    for i in range(27):
        g = cell + A((i % 3 - 1, i // 3 % 3 - 1, i // 9 - 1))
        at = g + 0.2 + 0.6 * np.stack([roll(g, s) for s in (1, 2, 3)], axis=1)
        size = np.where(roll(g, 4) < share, 0.13 + 0.17 * roll(g, 5), -9)
        best = np.minimum(best, np.linalg.norm(p * scale - at, axis=1) - size)
    return best / scale


def under(p):
    """Belly: lightest along the middle, greener towards the flanks, faint folds across and a few soft freckles at the edge."""
    q = back(p)
    x, wave = np.abs(q[:, 0]), h.noise(p, 3.0, 9)
    c = np.tile(BELLY * 1.05, (len(p), 1))
    c = lay(c, BELLY * 0.62 + BACK * 0.50, step(x + 0.03 * wave, 0.06, 0.30) * 0.50)
    c = lay(c, hexa("E2B9A0"), (1 - step(x, 0.0, 0.11)) * step(q[:, 2], -0.8, -0.3) * step(0.45 - q[:, 2], 0, 0.4) * 0.35)  # thin skin over the belly: a breath of rose
    fold = np.abs((q[:, 2] * 6.2 + 0.35 * (x / 0.3) ** 2) % 1 - 0.5)
    c = lay(c, BELLY * 0.74, (1 - step(fold, 0.03, 0.09)) * step(q[:, 2], -0.80, -0.65) * step(0.55 - q[:, 2], 0, 0.1) * 0.22)
    return lay(c, BELLY * 0.45 + BACK * 0.55, (1 - step(dots(p * (1, 1, 0.5), 11, 0.42), -0.004, 0.004)) * step(x, 0.10, 0.20) * 0.40)


def body_tex(p, n, a):
    q, s_ = back(p), back(both(p))
    wave = h.noise(p, 5, 4)
    c = hide(p, q)
    mid = np.interp(-q[:, 2], -CEN[:, 2], CEN[:, 1])
    low = q[:, 1] - np.where(q[:, 2] > 0.80, H[1] + 0.02, mid)
    size = np.interp(-q[:, 2], -CEN[:, 2], RR)
    edge = low + np.minimum(0.095, size * 0.45) + 0.03 * wave
    trunk_ = TRUNK.d(q) < LIMBS.d(q) + 0.01
    belly = step(-edge, -0.040, 0.030) * trunk_ * step(q[:, 2], -1.22, -0.84)  # the tail is teal all round: from behind nothing pale
    c = lay(c, under(p), belly)
    crease = np.abs((q[:, 2] * 6.2) % 1 - 0.5)  # folds along the flank
    c = lay(c, BACK * 0.72, (1 - step(crease, 0.035, 0.075)) * step(0.17 - np.abs(low), 0.0, 0.08) * step(0.62 - q[:, 2], 0, 0.1) * step(q[:, 2], -0.85, -0.7) * trunk_ * (1 - belly) * 0.6)
    limb_ = LIMBS.d(q) < TRUNK.d(q) - 0.01
    c = lay(c, BACK * 0.95, limb_ * step(0.30 - q[:, 1], 0.0, 0.05) * 0.6)
    for hip, knee, ankle in LEGS.values():
        mine = limb_ & (np.sign(s_[:, 2] + 0.15) == np.sign(hip[2]))
        foot = q[:, 1] - 0.165 - 0.012 * np.cos(np.arctan2(s_[:, 2] - ankle[2], s_[:, 0] - ankle[0]) * 4)
        glove = lay(np.tile(GILL, (len(p), 1)), GILL * 1.22, step(n[:, 2], 0.5, 0.65) * 0.5)
        c = lay(c, glove, step(-foot, -0.055, 0.045) * mine)  # the orange of the hand fades up into the leg
    for name in GILLS:  # dark skin around the roots of the gills
        line = gill_line(name)
        far = np.linalg.norm(s_ - ink.lerp(line[0], line[1], 0.30), axis=1)
        c = lay(c, MARBLE * 0.95, (1 - step(far, 0.10, 0.13)) * 0.9)
    eye = np.linalg.norm(s_ - EYE, axis=1)
    c = lay(c, INK, (1 - step(eye, R * 1.16, R * 1.30)) * 0.9)
    c = lay(c, hexa("C98A3C"), h.line(eye - R * 1.40, 0.008) * step(q[:, 1] - EYE[1], -0.02, 0.05) * 0.8)
    # mouth: palate, light lip with a dark line
    over = q[:, 1] - lips(q)
    front = step(q[:, 2], JAW[2] + 0.02, JAW[2] + 0.06)
    lip = front * step(over, -0.01, 0.0) * (1 - step(over + 0.012 * wave, 0.030, 0.040))
    c = lay(c, BACK * 0.80, lip * 0.9)
    roof = front * step(-n[:, 2], 0.62, 0.78) * (1 - step(over, 0.012, 0.020)) * step(0.56 - np.abs(q[:, 0]), 0, 0.02)
    return lay(c, lay(np.tile(MOUTH * 0.72, (len(p), 1)), MOUTH * 0.5, step(wave, 0.1, 0.2) * 0.5), roof)


def lip_tex(p, n, a):
    """number 0 = upper lip: skin of the back with a dark lower edge; 1 = lower lip: pale."""
    if a[0, 3] > 0.5:
        c = lay(np.tile(BELLY * 1.04, (len(p), 1)), BELLY * 0.80, step(-n[:, 2], 0.3, 0.9) * 0.5)
        return lay(c, INK, step(n[:, 2], 0.80, 0.92))
    c = lay(np.tile(BACK * 1.15, (len(p), 1)), BACK * 0.80, step(-n[:, 2], -0.1, 0.4))
    return lay(c, INK, step(-n[:, 2], 0.70, 0.86))


def jaw_tex(p, n, a):
    q = back(p)
    c = under(p)
    c = lay(c, BELLY * 0.80, h.line(((q[:, 2] - 0.10 * (q[:, 0] / 0.4) ** 2) * 8) % 1 - 0.5, 0.05) * step(-n[:, 2], 0.3, 0.6) * 0.12)
    inner = lay(np.tile(MOUTH, (len(p), 1)), MOUTH * 0.68, step(np.abs(q[:, 0]) - 0.17 + 0.25 * np.clip(q[:, 2] - 1.45, 0, 1), 0.0, 0.03) * 0.8)  # the tongue lies lighter in the middle
    inner = lay(inner, MOUTH * 1.3, step(0.09 - np.abs(q[:, 0]), 0, 0.05) * step(1.42 - q[:, 2], 0, 0.05) * 0.5)
    return lay(c, inner, step(a[:, 2], 0.45, 0.55))


def fin_tex(p, n, a):
    u, v, _, number = a.T
    rays = 30 if number[0] < 0.5 else 16
    ray = np.abs((u * rays) % 1 - 0.5)
    c = np.tile(BACK * 0.95, (len(p), 1))
    c = lay(c, MARBLE, step(v - 0.40 - 0.07 * np.sin(u * rays * math.tau), -0.02, 0.02))
    c = lay(c, MARBLE * 0.8, (1 - step(ray, 0.07, 0.13)) * step(v, 0.06, 0.12) * step(0.44 - v, -0.05, 0.05) * 0.9)
    c = lay(c, BACK * 1.25, (1 - step(ray, 0.09, 0.15)) * step(v, 0.46, 0.56) * step(0.93 - v, 0.0, 0.03) * 0.8)
    c = lay(c, BACK * 1.25 + hexa("7FC4B4") * 0.35, step(v, 0.45, 0.90) * 0.55)  # thin skin: light shines through towards the edge
    rim = step(v - 0.870 - 0.018 * np.sin(u * rays * math.tau), -0.006, 0.006)
    edge = lay(np.tile(GILL, (len(p), 1)), hexa("F08A62"), step(v, 0.945, 0.96) * 0.8) if number[0] < 0.5 else np.tile(BACK * 1.3, (len(p), 1))  # the lower fin stays teal: no red seam under the tail
    c = lay(c, edge, rim)
    return lay(c, INK, h.line(v - 0.862 - 0.018 * np.sin(u * rays * math.tau), 0.008) * 0.6)


def stem_tex(p, n, a):
    t, x, y, _ = a.T
    c = np.tile(GILL, (len(p), 1))
    c = lay(c, GILL * 1.25, step(n[:, 2] * 0.6 + n[:, 1] * -0.5, 0.30, 0.42) * 0.55)
    c = lay(c, GILL * 0.72, step(-n[:, 2] * 0.6 + n[:, 1] * 0.5, 0.30, 0.42) * 0.6)
    cuff = t - 0.105 - 0.030 * np.sin(np.arctan2(y, x) * 3)
    c = lay(c, GILL * 0.60, (1 - step(cuff, 0.0, 0.16)) * 0.7)  # the stalk darkens into the skin
    c = lay(c, BACK * 0.86, step(-cuff, -0.005, 0.005))
    c = lay(c, INK, h.line(cuff, 0.007) * 0.5)
    return lit(c, p)


def leaf_tex(p, n, a):
    t, x, y, number = a.T
    c = np.tile(GILL * 0.98, (len(p), 1)) * (0.93 + 0.14 * number)[:, None]
    c = lay(c, GILL * 0.66, (1 - step(t, 0.10, 0.30)) * 0.8)
    c = lay(c, hexa("F0875E"), step(t, 0.56, 0.68) * 0.75)
    c = lay(c, GILL * 0.68, (1 - step(np.abs(x), 0.04, 0.11)) * step(0.72 - t, 0, 0.1) * 0.4)
    return lit(c, p)


BEADS = []  # (place, size) of the lights on the left side, filled while the gills are built


def lit(c, p):
    """The light of the beads painted on what is next to them: at night the gills are not dead, each bead sits in its own glow."""
    s_ = back(both(p))
    for at, big in BEADS:
        far = np.linalg.norm(s_ - at, axis=1)
        c = lay(c, hexa("FF9446"), np.exp(-((far / (0.25 * big)) ** 2)) * 0.85)
        c = lay(c, hexa("FFD486"), np.exp(-((far / (0.085 * big)) ** 2)) * 0.90)
    return c


def toe_tex(p, n, a):
    t = a[:, 0]
    c = np.tile(GILL, (len(p), 1))
    c = lay(c, GILL * 1.22, step(n[:, 2], 0.45, 0.6) * 0.5)
    c = lay(c, GILL * 0.80, h.line(t - 0.47, 0.05) * 0.35)
    return lay(c, hexa("F0A07C"), step(t, 0.55, 0.95) * 0.7)


# Parts -------------------------------------------------------------------------------------------------------------------------


def named(name, parts):
    for p in parts:
        p["name"] = name
    return parts


def detail(q):
    s_ = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], axis=1)
    eye = np.linalg.norm(s_ - EYE, axis=1) - R
    mouth = np.abs(q[:, 1] - lips(q))
    return np.maximum.reduce([np.full(len(q), 0.06), step(q[:, 2], 0.7, 0.9) * 0.32, (1 - step(mouth, 0.03, 0.09)) * step(q[:, 2], 1.0, 1.08) * 0.62, (1 - step(eye, 0.03, 0.08)) * 0.60,
                              step(s_[:, 0], 0.44, 0.54) * step(0.9 - q[:, 2], 0, 0.1) * (0.55 + 0.25 * step(0.26 - q[:, 1], 0, 0.08)), step(-q[:, 2], 1.1, 1.7) * 0.60, step(-q[:, 2], 1.8, 2.2) * 0.92])


def jaw(rig):
    """The lower jaw is a bowl with a clean rim: rays from the middle of the mouth to the skin of the head, so it closes the cut exactly."""
    mid, n, v, a, f = V(0, JAW[1] - 0.014, 1.13), 28, [], [], []
    rows = [(0.45, 0, 1), (0.86, 0, 1), (0.97, 0, 1), (1, -3, 0), (1, -16, 0), (1, -36, 0), (1, -62, 0)]
    for row, (share, down, top) in enumerate(rows):
        for i in range(n):
            t = i / n * math.tau
            x, z = math.sin(t), math.cos(t)
            inside = float(step(A([-z]), 0.0, 0.35)[0])  # the rear part hides in the throat
            e = math.radians(down)
            way = V(x * math.cos(e), math.sin(e), z * math.cos(e))
            long = min(surface(mid, way, 0.9) + 0.006 - 0.045 * inside, 0.9 - 0.62 * inside)
            p = mid + way * long * share
            p[1] += float(lips(p[None])[0]) - JAW[1] - 0.012 - (0.0, 0.0, 0.026, 0.060)[(share < 1) + (share < 0.9) + (share < 0.5)] if down > -10 else 0
            v.append(p)
            a.append((row / 6, i / n, top, 0))
    at = lambda row, i: row * n + i % n
    for row in range(len(rows) - 1):
        f += [(at(row, i), at(row + 1, i), at(row + 1, i + 1), at(row, i + 1)) for i in range(n)]
    v += [mid - V(0, 0.062, 0), mid - V(0, surface(mid, (0, -1, 0), 0.8), 0)]
    a += [(0, 0, 1, 0), (1, 0, 0, 0)]
    f += [(len(v) - 2, at(0, i), at(0, i + 1)) for i in range(n)] + [(len(v) - 1, at(6, i + 1), at(6, i)) for i in range(n)]
    return d.made(rig, "jaw", v, f, jaw_tex, a, sharp=70, room=1.2)


def body(rig):
    one = d.skinned(rig, head_field, 1960, body_tex, ((-1.05, -0.02, -2.5), (1.05, 1.25, 1.85)), detail, cell=0.024, soft=0.07, weigh=weigh, room=lambda q: np.where(q[:, 2] > 0.7, 1.35, 1.0))
    low = jaw(rig)
    def rim(bone, high, out, number, r):  # clean lips lie over both edges of the cut
        line = []
        for t in np.linspace(-1.78, 1.78, 16):
            at, way = V(0, JAW[1] + high, 1.13), V(math.sin(t), 0, math.cos(t))
            q = at + way * (surface(at, way, 0.9) - out)
            q[1] = float(lips(q[None])[0]) + high
            line.append(q)
        return d.loft(rig, bone, line, {0: 0.006, 0.12: r, 0.5: r, 0.88: r, 1: 0.006}, {0: 0.006, 0.12: r, 0.5: r, 0.88: r, 1: 0.006}, lip_tex, n=16, sec=d.ROUND(5), sharp=180, ends=(0.2, 0.2), number=number)
    lip = [rim("head", 0.024, 0.020, 0.0, 0.021), rim("jaw", -0.021, 0.010, 1.0, 0.021)]
    holes = [d.spot(rig, "head", [one], H + V(x, 0.055, 0.9), (0, 0, -1), (1, 0.25 * np.sign(x), 0), 0.021, 0.015, INK) for x in (0.105, -0.105)]
    return named("body", [one]) + named("lip", lip) + named("jaw", [low]) + named("nostrils", holes)


def eyes(rig):
    one = d.eyeball(rig, "head", EYE, R, LOOK, hexa("C98A3C"), (44, 44), 62, 16, glint=False, room=2.0)
    one += d.glints(rig, "head", EYE, R, LOOK, [(0.42, 0.26, 0.19, (0.90, 0.93, 0.90)), (-0.30, -0.32, 0.09, (0.45, 0.50, 0.48))])
    one.append(d.lid(rig, "lid_l", EYE, R, LOOK, 62, 182, BACK * 1.10, INK, bulge=1.095, across=9, rows=5))
    return named("eyes", one + [h.mirror(p, rig) for p in one])


def fins(rig):
    def sheet(sign, high, start, end, rows, cols):
        grid = []
        for u in np.linspace(0, 1, rows):
            j = start + (end - start) * u
            i = min(int(j), 59)
            f = j - i
            c, r = CEN[i] * (1 - f) + CEN[i + 1] * f, RR[i] * (1 - f) + RR[i + 1] * f
            t = unit(CEN[min(i + 2, 60)] - CEN[max(i - 2, 0)])
            hh = high * math.sin(math.pi * min(u + 0.004, 1) ** (0.80 if sign < 0 else 0.66)) ** 0.85 + 0.012
            row = []
            for v in np.linspace(0, 1, cols):
                wave = 1 + 0.10 * math.cos(u * math.tau * 3.6 - 0.6) * v  # soft waves along the edge, and sideways
                row.append(c + V(0.16 * hh * math.sin(u * math.tau * 3.6) * v**2, sign * (r * 0.72 + v * hh * wave), 0) - t * V(0, 0, 1) * -0.24 * v * hh)
            grid.append(row)
        thick = np.broadcast_to(np.linspace(0.050, 0.016, cols), (rows, cols))
        return d.plate(rig, chain, grid, thick, fin_tex, number=0.0 if sign > 0 else 1.0, sharp=75, room=1.1)
    return named("fins", [sheet(1, 0.43, 28, 59, 29, 4), sheet(-1, 0.11, 31, 54, 13, 3)])


def gills(rig):
    rng, skin, glow = np.random.default_rng(9), [], []
    for g, name in enumerate(GILLS):
        bone, line = f"gill_{name}_l", gill_line(name)
        face = unit(V(0.18 if name == "top" else 0.75, 0.0, 1.0))
        fold = math.radians(20)  # both halves of the feather sweep back like an open book: from every side one of them shows its breadth
        size = {"top": 1.0, "mid": 0.74, "low": 0.55}[name]
        thick = {"top": 1.0, "mid": 0.84, "low": 0.68}[name]
        skin.append(d.loft(rig, bone, line, [0.088 * thick, 0.064 * thick, 0.043 * thick, 0.020], [0.082 * thick, 0.058 * thick, 0.038 * thick, 0.016], stem_tex, n=8, sec=d.ROUND(7), sharp=180, ends=(0.1, 0.8)))
        path = ink.spline(line, 101)
        count = (10, 7, 5)[g]
        lights = ((2, 5, 8), (2, 5), ())[g]
        pace = np.linalg.norm(np.diff(path, axis=0), axis=1).sum() * 0.76 / count  # room of one leaflet along the stem
        ends, seats = [], {}

        def leaflet(c, e, bow, up, wide):
            wide *= rng.uniform(0.88, 1.10)  # soft lobes: round outline, smooth skin, no two alike
            skin.append(d.loft(rig, bone, [c, bow, e], {0: wide * 0.52, 0.32: wide, 0.70: wide * 0.86, 1: wide * 0.46}, {0: 0.017, 0.32: 0.027, 0.70: 0.021, 1: 0.010}, leaf_tex, n=(0, 0.32, 0.70, 1), up=up,
                               sec=[(1, 0), (0, 1), (-1, 0)], number=float(rng.random()), sharp=180, ends=(0.0, wide * 0.36 / 0.010), room=0.8))
            return wide * 0.36
        for i in range(count):
            f = (i + 0.5) / count
            j = int(20 + f * 77)
            c, dd = path[j] - face * 0.020 * f**2, unit(path[min(j + 3, 100)] - path[j - 3])  # towards the thin tip the roots sit behind the stem
            for q in (-1, 1):
                w = unit(np.cross(dd, face)) * q
                out, up = w * math.cos(fold) - face * math.sin(fold), face * math.cos(fold) + w * math.sin(fold)
                long = 0.44 * size * math.sin(math.pi * (0.16 + 0.70 * f)) * rng.uniform(0.86, 1.10)
                e = c + unit(out + dd * 0.66) * long
                tip = leaflet(c, e, ink.lerp(c, e, 0.52) + dd * 0.03 * size * rng.uniform(0.2, 2.0) - face * rng.uniform(-0.006, 0.016), unit(up - dd * 0.08 + w * rng.uniform(-0.14, 0.14)), pace * 0.92)  # tilted a little, so that they lie on each other like tiles
                if i in lights:
                    at = e + unit(e - c) * tip * 0.85
                    free = min(np.linalg.norm(ink.spline(gill_line(o), 101) - at, axis=1).min() for o in GILLS if o != name)  # room to the other stalks: no stalk may run through a bulb
                    seats.setdefault(i, []).append((free + 0.03 * ((lights.index(i) % 2 == 0) == (q > 0)), at))
        for i, two in seats.items():
            ends.append((max(two, key=lambda x: x[0])[1], 1.0, g == 0 and i == 8))
        if g < 2:  # the stalk ends inside its bulb; the lowest branch carries none
            ends.append((path[-1] + unit(path[-1] - path[-6]) * 0.022, 1.15 if g == 0 else 0.95, g == 0))
        for e, big, shines in ends:  # only the tips of the two big fronds are lamps (Neon), the other bulbs are painted skin
            BEADS.append((e, big if shines else big * 0.62))
            if shines:
                glow.append(bead(rig, bone, e, 0.047 * big, 14, (30, 60, 90, 120, 150)))
            else:
                skin.append(bead(rig, bone, e, 0.044 * big, 11, (36, 72, 108, 144), bulb_tex))
    return named("gills", skin + [h.mirror(p, rig) for p in skin]), named("glow", glow + [h.mirror(p, rig) for p in glow])


def bulb_tex(p, n, a):
    """A bulb that does not shine: warm amber, lighter on top, deeper orange below."""
    c = lay(np.tile(hexa("F7B266"), (len(p), 1)), hexa("FFD894"), step(n[:, 2], 0.1, 0.8) * 0.8)
    return lay(c, hexa("E8743E"), step(-n[:, 2], 0.2, 0.9) * 0.7)


def bead(rig, bone, at, r, m_=11, rows=(36, 72, 108, 144), tex=None):
    v, f = [at + V(0, r, 0)], []
    for low in rows:
        b = math.radians(low)
        v += [at + V(math.sin(b) * math.cos(i / m_ * math.tau), math.cos(b), math.sin(b) * math.sin(i / m_ * math.tau)) * r for i in range(m_)]
    v.append(at - V(0, r, 0))
    on = lambda row, i: 1 + row * m_ + i % m_
    for i in range(m_):
        f += [(0, on(0, i + 1), on(0, i)), *[(on(q, i), on(q, i + 1), on(q + 1, i + 1), on(q + 1, i)) for q in range(len(rows) - 1)], (len(v) - 1, on(len(rows) - 1, i), on(len(rows) - 1, i + 1))]
    return d.made(rig, bone, v, f, tex, np.zeros((len(v), 4)), sharp=180, room=1.5) if tex else d.made(rig, bone, v, f, color=LIGHT, sharp=180, lit=False)


def toes(rig):
    one = []
    for which, (_, _, ankle) in LEGS.items():
        for spread, long in ((-0.55, 0.25), (0.05, 0.33), (0.62, 0.32), (1.22, 0.23)):
            way = V(math.sin(spread), 0, math.cos(spread))
            a = ankle + V(0.01, -0.030, 0.05) + way * 0.05
            e = a + way * long
            e[1] = 0.036
            one.append(d.loft(rig, f"{NAMES[which][2]}_l", [a, ink.lerp(a, e, 0.5) + V(0, 0.020, 0), e], {0: 0.044, 0.45: 0.035, 0.84: 0.047, 1: 0.036}, {0: 0.036, 0.45: 0.031, 0.84: 0.037, 1: 0.028}, toe_tex,
                              n=(0, 0.45, 0.84, 1), sec=d.ROUND(7), sharp=180, ends=(0, 0.75)))
    return named("toes", one + [h.mirror(p, rig) for p in one])


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, w3(at), why, *limbs) for n, up, at, why, *limbs in BONES])
    skin, glow = gills(rig)
    d.finish(ID, folder, rig, [*body(rig), *eyes(rig), *fins(rig), *toes(rig), *skin], glow, HEIGHT, paint)


# Poses -------------------------------------------------------------------------------------------------------------------------


def stand(chest=(0, 0, 0), hips=(0, 0, 0), shift=(0, 0, 0), goals=None, pole=(0.5, 1, -0.1)):
    """All four feet planted although chest and hips turn and the body moves."""
    out = {"chest": list(chest), "hips": list(hips)}
    for side, sg in (("l", 1), ("r", -1)):
        f = A((sg, 1, 1))
        for which, joints in LEGS.items():
            change = A((goals or {}).get(f"{which}_{side}", (goals or {}).get(which, (0, 0, 0))), float)
            about, turn = (CHEST, chest) if which == "f" else (HIPS, hips)
            out.update(d.planted([f"{n}_{side}" for n in NAMES[which][:3]], [q * f for q in joints], (joints[2] + change) * f, A(pole, float) * f, d.turned(turn), shift, about))
    return out


def fan(which, share=1.0):
    """Gill branches turned towards their curious (5) or shy (6) direction."""
    out = {}
    for name in GILLS:
        line = gill_line(name)
        for side, sg in (("l", 1), ("r", -1)):
            f = A((sg, 1, 1))
            now = unit((line[3] - line[0]) * f)
            goal = unit(now * (1 - share) + unit(GILLS[name][which]) * f * share)
            turn = d.between(now, goal)
            if which == 5:  # curious: the feather also turns its broad face to whoever stands in front
                was = unit(V(0.18 if name == "top" else 0.75, 0.0, 1.0)) * f
                frame = lambda a, b: np.stack([a, unit(b - (b @ a) * a), np.cross(a, unit(b - (b @ a) * a))], axis=1)
                turn = frame(goal, V(0.50 * sg, 0.0, 1.0)) @ frame(now, was).T
            out[f"gill_{name}_{side}"] = d.turns(turn)
    return out


def poses():
    tail = lambda *turns: {f"tail_{i + 1}": list(t) for i, t in enumerate(turns)}
    table = {
        "rest": {**stand((0, 3, 0), (0, 6, 0), goals={"f_l": (0, 0, 0.07), "f_r": (0, 0, -0.06), "h_l": (0, 0, -0.05), "h_r": (0, 0, 0.06)}), "head": [2, 7, 4], **tail((14, 12, 0), (2, 13, 0), (-9, 12, 0), (-14, 8, 0))},
        "curious": {**stand((19, 0, 0), (-4, -5, 0), (0, 0.07, 0.06), {"f_l": (0.03, 0.27, 0.20)}), "head": [12, -6, 14], "jaw": [-6, 0, 0], **{n: [round(-0.07 * v, 1) for v in t] for n, t in d.closing(EYE, LOOK, 122).items()}, **tail((9, -16, 0), (4, -18, 0), (-5, -14, 0), (-8, 10, 0)), **fan(5)},
        "shy": {**stand((-4, -14, 0), (0, 12, 0), (0, -0.19, -0.04), {"f": (0.05, 0, 0.03), "h": (0.05, 0, 0.03)}), "head": [3, -14, 0], **tail((6, 20, 0), (0, 26, 0), (0, 30, 0), (0, 32, 0)), **fan(6)},
        "step": {**stand((0, 15, 0), (0, -16, 0), (0, 0.02, 0.0), {"f_l": (0, 0, -0.17), "f_r": (0.06, 0.25, 0.26), "h_l": (0.03, 0.13, 0.18), "h_r": (0, 0, -0.16)}), "head": [2, -15, 0], **tail((0, -16, 0), (0, 4, 0), (0, 22, 0), (0, 24, 0)), **fan(6, 0.16)},
    }
    return table, {"front": {**table["rest"], "head": [0, 0, 0]}, "drawn": {**stand(goals={"f_l": (0, 0, 0.14), "f_r": (0, 0, -0.14), "h_l": (0, 0, -0.14), "h_r": (0, 0, 0.14)}), "head": [0, -4, 11], "jaw": [-5, 0, 0], **tail((0, -14, 0), (0, -16, 0), (0, -12, 0), (0, -6, 0))}}


def rig_of(folder):
    table, extra = poses()
    blink = d.closing(EYE, LOOK, 122)
    table["shy"].update(d.droop(EYE, LOOK, 42, 26))
    soles = [f"{NAMES[w][2]}_{s}" for w in "fh" for s in "lr"]
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, table, {"curious": {"head": [0, 0.05, -0.05]}, "shy": {"head": [0, -0.03, 0.08]}}, blink, soles, extra=extra, on={"curious": [s for s in soles if s != "hand_l"], "step": ["hand_l", "foot_r"]})


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 0.85, -0.33), 2.80, (0.15, 0.66, 1.25, 0.85, 32, 12))
