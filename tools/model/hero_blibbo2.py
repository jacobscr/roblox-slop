"""Hero piece Blibbo (common), second independent build after docs/konzept-art/blibbo.png. Measures from tools/concept/species/blibbo.py, words in hero_drawn.py.

A two-legged hopper from the shore: no arms, long folded hind legs, a short prop tail, under the broad mouth a throat sac.
Common: clean outline, calm planes, no spectacle. What stays in mind: two eye bumps above, the turquoise sac below.

Two skins: the animal (trunk, legs, toes, tail) without ball joints, and the sac, a closed skin of its own that sits with its root inside the throat. As one skin the
narrow strip between lip and sac tore in every pose that moves the sac; now lip and chin belong to the head alone and the border of the colours is the rim of the sac.

Departs from the drawing on purpose:
  sac      a skin of its own (see above), broader than high (1.1 x 0.75 studs at rest instead of a ball of 0.8) and gathered in folds at the throat: from the front it stands out
           beside the jaw, so the black outline shows it (fault list: the mark vanished in the body), and it grows out of the throat instead of sitting on it
  tail     wide root, round slim tip, lies on the ground and curls to the left, two dark rings (was a blunt cone that hung between the legs from the front)
  legs     thigh lies lower and flatter, knee below the sac, thigh and shank taper, the knee is a small round end without paint of its own; rump sits lower and broader
  eyes     a narrow olive ring around a lying pupil instead of a plain black bead; lids wear the paint of the skin around them
  back     two low ridges from the eye bumps to the rump (middle sized form), fewer and larger spots than drawn
  length   about 2.25 studs instead of 2.06 (the pointed tail)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_drawn as d
import hero_solmellow as sol
import kit as k
import meadow_animals_a as m
from hero_drawn import V, back, hexa, ink, lay, step, unit, world

A = np.array
ID, HEIGHT = "blibbo2", 1.7
BACK, BELLY, SPOT, SAC = (hexa(c) for c in ("3E7A6E", "C6CFA6", "25493F", "5CCFC4"))
BACK_LIGHT, BACK_DARK = hexa("56968A"), hexa("2F6058")
BELLY_LIGHT, BELLY_DARK = hexa("DCE2BE"), hexa("9FAA84")
SAC_LIGHT, SAC_DARK, SAC_DEEP = hexa("A4EBDD"), hexa("3FA9A4"), hexa("2C7F80")
IRIS = hexa("8F8A48")

HIP, KNEE, ANKLE, TOE = V(0.27, 0.47, -0.28), V(0.66, 1.05, -0.20), V(0.52, 0.14, 0.02), V(0.54, 0.07, 0.40)
TOES = [V(math.sin(sp) * long + 0.02, -0.02, math.cos(sp) * long) for sp, long in ((-0.42, 0.30), (0.05, 0.38), (0.52, 0.30))]
SACC, SACR = V(0, 0.705, 0.62), V(0.52, 0.39, 0.42)
ROOT = V(0, 1.02, 0.28)  # the folds of the sac run together here, inside the throat
SWELL = 1.75
LOOK, R = unit(V(0.66, 0.24, 0.71)), 0.112
BUMP = V(0.245, 1.43, 0.24)
EYE = BUMP + LOOK * 0.075  # the ball stands out of its bump
LID_UP, LID_LOW = 36, -56
BODYJ, CHESTJ, HEADJ = V(0, 0.50, -0.32), V(0, 0.72, -0.16), V(0, 1.08, 0.12)
TAILJ = [V(0, 0.19, -0.72), V(0, 0.12, -0.88), V(0, 0.075, -1.02)]
AXIS, DORSAL = unit(V(0, 0.68, 0.73)), unit(V(0, 0.73, -0.68))  # along the trunk, out of the back

w3 = lambda p: tuple(float(x) for x in world(A(p, float)))
BONES = [
    ("body", None, BODYJ, "root: hips and rump, the legs and the tail hang here"),
    ("chest", "body", CHESTJ, "rises when curious, ducks when shy"),
    ("head", "chest", HEADJ, "looks around, tilts"),
    ("lid_l", "head", EYE, "blinks"), ("lid_r", "head", EYE * (-1, 1, 1), "blinks"),
    ("sac", "chest", V(0, 1.0, 0.38), "throat sac, root"),
    ("sac_front", "sac", SACC + V(0, 0, 0.3), "blows the sac up: move it forward"),
    ("sac_l", "sac", SACC + V(0.4, 0, 0), "blows the sac up: move it outward"),
    ("sac_r", "sac", SACC + V(-0.4, 0, 0), "blows the sac up: move it outward"),
    ("sac_low", "sac", SACC + V(0, -0.3, 0), "blows the sac up: move it down"),
    ("sac_top", "sac", SACC + V(0, 0.3, 0), "blows the sac up: move it up"),
    ("tail1", "body", TAILJ[0], "prop tail, root"), ("tail2", "tail1", TAILJ[1], "tail, middle"), ("tail3", "tail2", TAILJ[2], "tail, tip"),
]
for side, sg in (("l", 1), ("r", -1)):
    f = A((sg, 1, 1))
    BONES += [(f"thigh_{side}", "body", HIP * f, "hip: stretches in a jump"), (f"shank_{side}", f"thigh_{side}", KNEE * f, "knee"),
              (f"foot_{side}", f"shank_{side}", ANKLE * f, "keeps the sole flat"), (f"toes_{side}", f"foot_{side}", TOE * f, "toes lift and spread")]


# Forms -------------------------------------------------------------------------------------------------------------------------


def ridges(p):
    """Two low ridges from the eye bumps to the rump."""
    rel = p - V(0, 0.84, -0.06)
    along, out = rel @ AXIS, rel @ DORSAL
    line = 0.215 - 0.07 * np.clip(-along, 0, 1)
    return 0.022 * np.exp(-((np.abs(p[..., 0]) - line) / 0.036) ** 2) * ink.smooth(0.10, 0.22, out) * ink.smooth(-0.60, -0.42, along) * (1 - ink.smooth(0.30, 0.44, along))


def forms():
    c = ink.Blob(0.14)
    c.chain([(0, 0.30, -0.50), (0, 0.56, -0.32), (0, 0.84, -0.06), (0, 1.04, 0.16)], [0.26, 0.31, 0.36, 0.32])
    c.ell((0, 0.27, -0.42), (0.35, 0.24, 0.28), k=0.10)  # broad rump that sits on the ground
    c.ell((0, 1.24, 0.32), (0.38, 0.20, 0.34), R=ink.rot((1, 0, 0), 6))  # broad flat head
    c.ell((0, 1.19, 0.54), (0.31, 0.12, 0.17), k=0.10)
    c.ell(BUMP, (0.145, 0.14, 0.15), k=0.07, both=True)  # eye bumps
    c.chain([(0, 0.25, -0.56), (0, 0.175, -0.76), (0, 0.122, -0.93), (0, 0.088, -1.06), (0, 0.070, -1.16)], [0.185, 0.140, 0.098, 0.066, 0.046], k=0.09)
    c.bump = ridges
    s_ = ink.Blob(0.12)
    s_.ell(SACC, SACR)
    s_.cone(SACC + V(0, 0.04, -0.06), 0.30, (0, 0.92, 0.16), 0.25, k=0.16)  # its neck runs into the throat
    leg = ink.Blob(0.05)
    leg.cone(HIP, 0.21, KNEE, 0.064, both=True)
    leg.ell(ink.lerp(HIP, KNEE, 0.30) + V(0.01, 0, -0.02), (0.155, 0.21, 0.19), k=0.08, both=True)  # the jumping muscle
    calf = [ink.lerp(KNEE, ANKLE, t) for t in (0.14, 0.36, 0.70)]
    leg.chain([KNEE, calf[0] + V(0.008, 0, 0), calf[1] + V(0.020, 0, -0.022), calf[2] + V(0.006, 0, -0.008), ANKLE], [0.064, 0.082, 0.104, 0.072, 0.060], k=0.05, both=True)  # calf, then a slim shin
    leg.ell(KNEE + V(0.012, 0.004, 0.012), (0.058, 0.060, 0.064), k=0.04, both=True)  # soft kneecap
    leg.ell(ANKLE + V(0, -0.01, -0.03), (0.080, 0.082, 0.10), k=0.04, both=True)  # heel
    leg.cone(ANKLE, 0.074, TOE, 0.080, both=True)
    for t in TOES:
        leg.chain([TOE, TOE + t * 0.55 + V(0, 0.012, 0), TOE + t], [0.062, 0.047, 0.040], k=0.03, both=True)
        leg.ell(TOE + t, (0.066, 0.047, 0.074), k=0.03, both=True)  # pads
    leg.ground(0.0, 0.02)
    return c, s_, leg


CORE, SACB, LEG = forms()


def melt(a, b, soft):
    t = np.clip(0.5 + 0.5 * (a - b) / soft, 0, 1)
    return a * (1 - t) + b * t - soft * t * (1 - t)


def field(q):
    trunk = CORE.d(q)
    side = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], axis=1)
    soft = 0.025 + 0.10 * np.exp(-((side - HIP) ** 2).sum(axis=1) / (2 * 0.20**2))  # only the hip melts into the trunk
    return melt(trunk, LEG.d(q), soft)


def cap(q, a, b, ra, rb):
    a, b = A(a, float), A(b, float)
    ab = b - a
    t = np.clip((q - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(q - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def weights(q):
    x, y, z = q.T
    side = np.stack([np.abs(x), y, z], axis=1)
    leg = step(CORE.d(q) - LEG.d(q), -0.05, 0.04)
    trunk = 1 - leg
    out = {}
    # trunk: rump, chest, head, tail
    t1, t2, t3 = step(-z, 0.66, 0.80), step(-z, 0.82, 0.94), step(-z, 0.96, 1.06)
    head = step((q - HEADJ) @ unit(V(0, 0.55, 0.83)), -0.07, 0.10) * step(y, 0.90, 1.07)
    chest = step((q - V(0, 0.70, -0.18)) @ AXIS, -0.15, 0.15)
    out["head"] = trunk * head
    out["chest"] = trunk * (1 - head) * chest
    out["body"] = trunk * (1 - head) * (1 - chest) * (1 - t1)
    out["tail1"], out["tail2"], out["tail3"] = trunk * t1 * (1 - t2) * (1 - chest), trunk * t2 * (1 - t3), trunk * t3
    # legs
    d_thigh, d_shank, d_foot = cap(side, HIP, KNEE, 0.21, 0.07), cap(side, KNEE, ANKLE, 0.085, 0.065), cap(side, ANKLE + V(0, 0, -0.05), TOE + V(0, 0, 0.4), 0.09, 0.2)
    e = np.exp(-np.stack([d_thigh, d_shank, d_foot], axis=1) / 0.028)
    e /= e.sum(axis=1, keepdims=True)
    toes = step(z - TOE[2], -0.03, 0.07)
    for sd, sg in (("l", 1), ("r", -1)):
        mine = leg * (x * sg > 0)
        out[f"thigh_{sd}"], out[f"shank_{sd}"] = mine * e[:, 0], mine * e[:, 1]
        out[f"foot_{sd}"], out[f"toes_{sd}"] = mine * e[:, 2] * (1 - toes), mine * e[:, 2] * toes
    return out


def sac_weights(q):
    """What looks forward, sideways, up and down follows the bone of that side: moving a bone by SWELL times x then scales that half of the sac by x, without a crease."""
    u = (q - SACC) / SACR
    u = u / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1)
    half = lambda v: np.clip(v, 0, 1) / SWELL
    out = {"sac_front": half(u[:, 2]), "sac_l": half(u[:, 0]), "sac_r": half(-u[:, 0]), "sac_top": half(u[:, 1]), "sac_low": half(-u[:, 1])}
    return {**out, "sac": 1 - sum(out.values())}


def detail(q):
    side = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], axis=1)
    eye = np.linalg.norm(side - EYE, axis=1)
    head = step(q[:, 1], 1.0, 1.12) * 0.45
    toes = step(0.16 - q[:, 1], 0, 0.06) * step(q[:, 2] - TOE[2], -0.15, 0.0) * 0.62
    feet = step(0.24 - q[:, 1], 0, 0.06) * step(side[:, 0], 0.3, 0.4) * 0.35
    rim = SACB.d(q)
    folds = (1 - step(np.abs(rim), 0.05, 0.11)) * 0.45
    lip = (1 - step(np.abs(q[:, 1] - mouth(q)), 0.05, 0.10)) * step(q[:, 2], 0.2, 0.3) * 0.58
    tail = step(-q[:, 2], 0.62, 0.78) * 0.5
    knee = (1 - step(np.linalg.norm(side - KNEE, axis=1), 0.11, 0.24)) * 0.72
    return np.maximum.reduce([np.full(len(q), 0.05), head, toes, feet, folds, lip, tail, knee, (1 - step(eye, 0.13, 0.2)) * 0.8]) * np.where(rim < -0.07, 0.0, 1.0)  # nothing for what the sac hides


# Paint -------------------------------------------------------------------------------------------------------------------------


def mouth(q):
    """Height of the line of the mouth over the place on the head."""
    return 1.162 + 0.10 * np.abs(q[:, 0]) - 0.16 * np.clip(0.42 - q[:, 2], 0, 1)


def body_tex(p, n, a, ring=1.0):
    q, nd = back(p), back(n)
    x, y, z = q.T
    ax = np.abs(x)
    side = np.stack([ax, y, z], axis=1)
    core, sacd, legd = CORE.d(q), SACB.d(q), LEG.d(q)
    soft, jag = h.noise(p, 2.3, 3), h.noise(p, 7.0, 5, 2)
    up = nd[:, 1]
    leg = step(core - legd, -0.012, 0.012)
    out = (q - V(0, 0.84, -0.06)) @ DORSAL
    along = (q - V(0, 0.84, -0.06)) @ AXIS
    # the back: three calm tones
    c = np.tile(BACK, (len(p), 1))
    tongue = 0.27 * np.clip((along + 0.60 + 0.08 * soft) / 0.55, 0, 1) ** 0.6 - ax  # the light of the back runs out in a tongue between the hips
    saddle = np.maximum(step(tongue, -0.012, 0.03) * step(up, 0.0, 0.25), step(along, 0.15, 0.35) * step(up + 0.22 * soft, 0.42, 0.55))
    c = lay(c, BACK_LIGHT, (saddle * (1 - leg) + 0.6 * step(up, 0.05, 0.95) * leg) * 0.9)  # round on the legs: an edge on the knee reads as a lid
    rump = step(-z, 0.52, 0.70) * (1 - leg)  # rump and tail: shade without an edge, an edge along the tail reads as a beak
    c = lay(c, BACK_DARK, (step(-up + 0.12 * soft, 0.05 - 0.25 * leg, 0.27 + 0.45 * leg) * (1 - rump) + step(-up, -0.5, 0.8) * rump) * 0.85)
    # two dark rings round the tail, running out in points below
    ring_at = np.minimum(np.abs(z + 0.86 + 0.02 * soft) / 0.040, np.abs(z + 1.01 + 0.02 * soft) / 0.032)
    c = lay(c, SPOT, (1 - step(ring_at - step(up, -0.35, 0.5), -0.12, 0.06)) * step(up, -0.35, -0.1) * (1 - leg) * 0.9)
    # a few large dark spots with a pale rim on what looks up and back
    f1, _, who = h.cells(p, 3.1, 11)
    reach = (0.15 + 0.15 * who) * (who > 0.42)
    dorsal = step(np.maximum(nd @ DORSAL, up) + 0.1 * soft, 0.05, 0.2) * (1 - leg) * step(0.80 - z, 0.0, 0.1)
    dorsal = dorsal * step(z, -0.62, -0.50)  # none on the tail
    c = lay(c, BACK_DARK * 0.88, (1 - step(f1, reach - 0.035, reach + 0.035)) * (reach > 0) * dorsal * 0.9)
    # the ridges carry a pale line
    thin = np.clip((along + 0.62) / 0.42, 0, 1) * np.clip((0.44 - along) / 0.16, 0, 1)  # they run out in points at the hip and behind the eye
    on = (1 - step(np.abs(ax - (0.215 - 0.07 * np.clip(-along, 0, 1))) - 0.019 * thin, -0.004, 0.004)) * step(thin, 0.0, 0.12) * step(out, 0.02, 0.10) * (1 - leg)
    c = lay(c, hexa("8FB79A"), on * 0.85)
    # legs: dark bars across thigh and shank, on the outside
    d_thigh, d_shank = cap(side, HIP, KNEE, 0.21, 0.07), cap(side, KNEE, ANKLE, 0.085, 0.065)
    # measured from the knee on both bones, so the bars meet where thigh and shank touch; none on the knee itself
    s_thigh, s_shank = (side - KNEE) @ unit(HIP - KNEE), (side - KNEE) @ unit(ANKLE - KNEE)
    on_thigh = step(d_shank - d_thigh, -0.02, 0.02)
    run = s_thigh * on_thigh + s_shank * (1 - on_thigh) + 0.018 * soft
    outer = step(nd[:, 0] * np.sign(x) * 0.9 + 0.35 * up - 0.3 * nd[:, 2], -0.95, 0.25)  # full outside and behind, a point inside
    every = 0.168
    wave = np.abs((run / every) % 1 - 0.5) * every  # 0 in the middle between two bars
    bar = step(wave - (0.5 * every - 0.040 * outer), -0.004, 0.004) * step(outer, 0.02, 0.15) * step(run, 0.09, 0.10) * step(y, 0.20, 0.24)
    c = lay(c, SPOT, bar * leg)
    # belly, chin, inner legs, under the tail: cream in three tones
    cream = np.tile(BELLY, (len(p), 1))
    cream = lay(cream, BELLY_LIGHT, step(nd[:, 2] + 0.2 * soft, 0.5, 0.6) * 0.8)
    cream = lay(cream, BELLY_DARK, step(-up + 0.1 * soft, 0.40, 0.80) * 0.85)
    # one patch: what looks down and forward, the chin as a rounded bib, and a collar round the root of the sac, melted together
    under = (nd @ V(0, -0.73, 0.68) - 0.47) * 0.5
    bib = (1 - np.sqrt(((z - 0.50) / 0.50) ** 2 + ((y - 1.10) / 0.24) ** 2)) * 0.30
    low_ = 1 - step(y, 0.62, 0.90)  # wider below, where it meets the belly
    collar = 0.07 + 0.09 * low_ - sacd
    hug = np.maximum(under, collar)
    patch = np.log(np.exp(hug / 0.03) + np.exp(bib / 0.03)) * 0.03 + 0.018 * soft
    belly = step(patch, 0.0, 0.035) * (1 - leg) * step(mouth(q) - 0.012 - y, 0.0, 0.008) * step(z, -0.66, -0.42) * np.maximum(step(d_thigh, 0.0, 0.05), step(-up, 0.6, 0.8))
    under_tail = step(-up + 0.05 * soft, 0.5, 0.65) * step(-z, 0.42, 0.62) * step(z, -0.84, -0.60) * (1 - leg)
    inner = leg * step(-up, 0.55, 0.62) * step(y, 0.2, 0.26)
    c = lay(c, cream, np.maximum.reduce([belly, under_tail, inner]))
    # feet: dark toes, a little lighter on the pads
    toe = leg * step(z - TOE[2] + 0.5 * (0.2 - y) + 0.03 * jag, -0.02, 0.0) * step(0.26 - y, 0.0, 0.03)
    dark = lay(np.tile(SPOT, (len(p), 1)), SPOT * 1.5, step(up + 0.2 * soft, 0.6, 0.7) * 0.8)
    c = lay(c, dark, toe)
    # the mouth
    gape = y - mouth(q)
    c = lay(c, SPOT * 0.5, h.line(gape, 0.008, 0.4) * step(z, 0.13, 0.17) * step(core, -0.05, 0.0) * (1 - leg) * step(y, 1.05, 1.1))
    # dark skin around the eye
    c = lay(c, SPOT * 0.8, (1 - step(np.linalg.norm(side - EYE, axis=1), R * 1.16, R * 1.24)) * 0.9 * ring)
    return c


def sac_tex(p, n, a):
    """Taut skin, light above, deep below, dark in the folds toward the throat. a = (way from the root 0 .. 1, fold -1 .. 1)."""
    nd, soft = back(n), h.noise(p, 2.3, 3)
    up, way, fold = nd[:, 1], a[:, 0], a[:, 1]
    c = np.tile(SAC, (len(p), 1))
    c = lay(c, SAC_LIGHT, step(up * 0.8 + nd[:, 2] * 0.35 + 0.16 * soft, 0.40, 0.47) * 0.9)
    c = lay(c, SAC_DARK, step(-up + 0.16 * soft, 0.18, 0.25) * 0.9)
    c = lay(c, SAC_DEEP, step(-up + 0.12 * soft, 0.68, 0.75) * 0.8)
    c = lay(c, SAC_DARK, step(-fold, 0.45, 0.80) * (1 - step(way, 0.34, 0.60)) * 0.75)  # the folds run out on the ball
    c = lay(c, SAC_DARK, (1 - step(way, 0.26, 0.44)) * 0.7)  # deeper toward the root
    deep = CORE.d(back(p)) + 0.01 * soft  # at the throat the sac wears the cream of the throat: the seam between the two skins has one colour on both sides
    throat = lay(np.tile(BELLY, (len(p), 1)), BELLY_DARK, step(-up, 0.0, 0.7))
    return lay(c, throat, (1 - step(deep, 0.020, 0.085)) * (1 - step(back(p)[:, 2], 0.40, 0.54)))  # not under the lip: shy lifts the lip off it


def lid_tex(p, n, a):
    """The lids wear the paint of the skin around them, with a darker rim."""
    return lay(body_tex(p, n, a, 0.0), SPOT * 0.7, a[:, 0] * 0.85)


# Parts -------------------------------------------------------------------------------------------------------------------------


def named(name, parts):
    parts = parts if isinstance(parts, list) else [parts]
    for p in parts:
        p["name"] = name
    return parts


def sac(rig, sides=48, rings=14, folds=8):
    """A closed bag around the line from its middle to the root in the throat; the folds run from the root and are gone at the widest place."""
    pole = unit(ROOT - SACC)
    side = np.cross(V(1, 0, 0), pole)
    v, a = [SACC + pole * 0.62], [(0, 0, 0, 0)]
    for i in range(1, rings):
        way = 0.10 + 0.90 * (i - 1) / (rings - 1)
        for j in range(sides):
            turn = j / sides * math.tau
            fold = math.cos(turn * folds)
            out = SACR * (pole * math.cos(way * math.pi) + (V(1, 0, 0) * math.cos(turn) + side * math.sin(turn)) * math.sin(way * math.pi))
            far = np.linspace(0.8, 2.6, 400)
            deep = 0.018 * float(ink.smooth(0.22, 0.38, way) * (1 - ink.smooth(0.42, 0.64, way)))
            v.append(SACC + out * (far[np.argmax(SACB.d(SACC + far[:, None] * out) > 0)] + deep * fold))  # the surface of the bag in this direction
            a.append((way, fold, 0, 0))
    v.append(SACC - SACR * pole)
    a.append((1, 0, 0, 0))
    at = lambda i, j: 1 + i * sides + j % sides
    f = [(0, at(0, j + 1), at(0, j)) for j in range(sides)] + [(len(v) - 1, at(rings - 2, j), at(rings - 2, j + 1)) for j in range(sides)]
    f += [(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)) for i in range(rings - 2) for j in range(sides)]
    return d.made(rig, sac_weights, v, f, sac_tex, a, sharp=180, lit=False, room=1.15)


def eyes(rig):
    one = d.eyeball(rig, "head", EYE, R, LOOK, IRIS, (46, 28), 60, 18, glint=False)
    one += d.glints(rig, "head", EYE, R, LOOK, [(0.40, -0.26, 0.17, (0.93, 0.96, 0.93)), (-0.30, 0.24, 0.075, (0.45, 0.52, 0.5))])
    lids = [d.lid(rig, "lid_l", EYE, R, LOOK, LID_UP, 178, BACK, SPOT, bulge=1.10, across=10, rows=5),
            d.lid(rig, "head", EYE, R, LOOK, LID_LOW, -132, BACK, SPOT, bulge=1.065, across=10, rows=2)]
    for p in lids:
        rim = np.zeros((len(p["v"]), 4))
        rim[:22, 0] = 1
        p["a"], p["tex"] = rim, lid_tex
    one += lids
    return named("eyes", one + [h.mirror(p, rig) for p in one])


def folds_over(uv, size=1024):
    """Texels that two faces share: there one place shows the paint of another."""
    seen, twice = np.full((size, size), False), 0
    for t in uv:
        t = (t.mean(axis=0) + (t - t.mean(axis=0)) * 0.9) * size
        low, high = np.maximum(t.min(axis=0).astype(int) - 1, 0), np.minimum(t.max(axis=0).astype(int) + 2, size)
        x, y = np.meshgrid(np.arange(low[0], high[0]) + 0.5, np.arange(low[1], high[1]) + 0.5)
        e = np.stack([(q[0] - o[0]) * (y - o[1]) - (q[1] - o[1]) * (x - o[0]) for o, q in zip(t, t[[1, 2, 0]])])
        mine = (e > 0).all(axis=0) | (e < 0).all(axis=0)
        part = seen[low[1] : high[1], low[0] : high[0]]
        twice += int((part & mine).sum())
        part |= mine
    return twice


PLAIN = sol.roomy_unwrap  # hero_drawn.finish asks for it there


def unwrap(all_, size, margin=1.6):
    """The map of the skin without a fold: the crotch of the thigh folds over at the usual angle."""
    best = None
    for angle in (62, 56, 50, 44, 66, 38):
        uv = PLAIN(all_, size, margin, angle)
        bad = folds_over(uv, size)
        print("BUILT map at", angle, "texels used twice", bad)
        if best is None or bad < best[0]:
            best = (bad, uv)
        if bad == 0:
            break
    return best[1]


sol.roomy_unwrap = unwrap


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, w3(at), why) for n, up, at, why in BONES])
    body = d.skinned(rig, field, 6530, body_tex, ((-0.95, -0.05, -1.25), (0.95, 1.75, 1.15)), detail, cell=0.026, soft=0.08, weigh=weights,
                     room=lambda q: np.where(q[:, 1] > 1.0, 1.45, 1.0))
    holes = [d.spot(rig, "head", [body], V(x, 1.262, 1.3), (0, 0, -1), (1, 0.5 * np.sign(x), 0), 0.024, 0.011, SPOT * 0.45) for x in (0.075, -0.075)]
    parts = [*named("body", body), *named("sac", sac(rig)), *named("nose", holes), *eyes(rig)]
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


# Poses -------------------------------------------------------------------------------------------------------------------------

rx, ry, rz = (lambda a: ink.rot((1, 0, 0), a)), (lambda a: ink.rot((0, 1, 0), a)), (lambda a: ink.rot((0, 0, 1), a))  # nose down, turn to its left, left side up
I3 = np.eye(3)
# root turn, root shift (studs of the drawing), chest, head, yaw of the three tail bones, sac grows (forward, outward, down, up), sac_at = way of its root, other bones
SPEC = {
    "rest": dict(root=I3, shift=(0, 0, 0), chest=I3, head=ry(7) @ rz(-3), tail=(20, 26, 28), sac=(0, 0, 0, 0), more={}),
    "curious": dict(root=rx(-6), shift=(0, 0.07, 0.04), chest=rx(-15), head=ry(-12) @ rz(15) @ rx(-8), tail=(-10, -14, -16), sac=(0.13, 0.10, 0.13, 0),
                    more={"toes_r": [24, 0, 0], **d.closing(EYE, LOOK, -14)}),
    "shy": dict(root=rx(20), shift=(0, -0.03, -0.03), chest=ry(16) @ rx(14), head=ry(26) @ rx(6) @ rz(-8), tail=(34, 40, 38), sac=(-0.10, -0.19, -0.13, -0.10), sac_at=(0, 0.05, -0.20),
                more=d.droop(EYE, LOOK, 4, 36)),
    "step": dict(root=rz(-4) @ rx(-3), shift=(-0.05, 0.03, 0.05), chest=rx(-4), head=ry(-6), tail=(-6, -8, -10), sac=(0.04, 0.03, 0.04, 0), more={},
                 lift={"l": ((0, 0.22, 0.12), rx(8))}),  # the left foot is in the air, toes hanging
}


def rig_of(folder):
    data = json.loads((folder / f"{ID}_skin.json").read_text())
    joint = {b["name"]: A(b["joint"], float) * (-1, 1, -1) for b in data["bones"]}
    grow = (joint["head"][1] - joint["body"][1]) / (HEADJ[1] - BODYJ[1])
    names = [b["name"] for b in data["bones"]]
    main_ = A([w[0][0] - 1 for w in data["w"]])
    tail = np.isin(main_, [names.index(n) for n in ("tail1", "tail2", "tail3")])
    floor = float(A(data["v"])[np.isin(main_, [names.index(n) for n in ("toes_l", "toes_r")]), 1].min())
    poses, moves = {}, {}
    for name, spec in SPEC.items():
        root, shift = spec["root"], A(spec["shift"], float) * grow
        t = {"body": d.turns(root), "chest": d.turns(spec["chest"]), "head": d.turns(spec["head"]), "tail2": d.turns(ry(spec["tail"][1])), "tail3": d.turns(ry(spec["tail"][2]))}
        for side, sg in (("l", 1), ("r", -1)):
            bones = [f"{b}_{side}" for b in ("thigh", "shank", "foot")]
            change, sole = spec.get("lift", {}).get(side, ((0, 0, 0), I3))
            t.update(d.planted(bones, [joint[b] for b in bones], joint[bones[2]] + A(change, float) * grow, A((sg * 0.5, 0.8, -0.25)), root, shift, joint["body"], sole))
        t.update(spec["more"])
        ahead, aside, down, high = (x * grow * SWELL for x in spec["sac"])
        move = {"body": [float(x) for x in shift * (-1, 1, -1)], "sac_front": [0, 0, -ahead], "sac_l": [-aside, 0, 0], "sac_r": [aside, 0, 0], "sac_low": [0, -down, 0], "sac_top": [0, high, 0],
                "sac": [float(x) for x in A(spec.get("sac_at", (0, 0, 0)), float) * grow * (-1, 1, -1)]}
        move = {b: [round(float(x), 3) for x in v] for b, v in move.items() if any(abs(x) > 1e-6 for x in v)}

        def lowest(angle):  # the tail lies on the ground whatever the rump does
            t["tail1"] = d.turns(root.T @ ry(spec["tail"][0]) @ rx(angle))
            return m.posed(data, t, (0, 0, 0), move)[0][tail, 1].min()
        low, high = -50.0, 50.0
        for _ in range(12):
            mid = (low + high) / 2
            low, high = (mid, high) if lowest(mid) < floor else (low, mid)
        lowest((low + high) / 2)
        t = {b: v for b, v in t.items() if any(abs(x) > 0.05 for x in v)}
        at = m.posed(data, t, (0, 0, 0), move)[0]
        print("BUILT", name, "tail", round((low + high) / 2, 1), "lowest point per bone", {n: round(float(at[main_ == i, 1].min()), 3) for i, n in enumerate(names) if (main_ == i).any() and at[main_ == i, 1].min() < floor + 0.02})
        poses[name], moves[name] = t, move
    # write_rig keeps the form of a present rig file: it gets the one of the first build under our name
    home, old = m.ROOT, json.loads((m.ROOT / "world/rigs/blibbo.json").read_text())
    (folder / "_root/world/rigs").mkdir(parents=True, exist_ok=True)
    (folder / f"_root/world/rigs/{ID}.json").write_text(json.dumps({**old, "name": ID}))
    m.ROOT = folder / "_root"
    try:
        d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, poses, moves, d.closing(EYE, LOOK, LID_UP - LID_LOW), ("foot_l", "foot_r", "toes_l", "toes_r"), on={"step": ("foot_r", "toes_r")})
    finally:
        m.ROOT = home


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 0.88, -0.02), 1.95, (0.08, 1.30, 0.55, 0.85, 32, 8))
