"""Hero piece Blibbo (common), second independent build after docs/konzept-art/blibbo.png. Measures from tools/concept/species/blibbo.py, words in hero_drawn.py.

A two-legged hopper from the shore: no arms, long folded hind legs, a short prop tail, under the broad mouth a throat sac.
Common: clean outline, calm planes, no spectacle. What stays in mind: two eye bumps above, the turquoise sac below.

The whole animal is ONE skin (trunk, sac, legs, toes, tail): no ball joints, the sac is the skin of the throat itself, it can never poke through anything.

Departs from the drawing on purpose:
  sac      broader than high (1.1 x 0.75 studs at rest instead of a ball of 0.8) and gathered in folds at the throat: from the front it stands out
           beside the jaw, so the black outline shows it (fault list: the mark vanished in the body), and it grows out of the throat instead of sitting on it
  tail     runs out in a real point that lies on the ground and curls a little to the left (was a blunt cone that hung between the legs from the front)
  legs     thigh lies lower and flatter, knee below the sac, thigh and shank taper, the knee is a soft thickening; rump sits lower and broader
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
SACC, SACR = V(0, 0.74, 0.62), V(0.52, 0.40, 0.42)
THROAT = V(0, 1.06, 0.36)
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


def fan(p):
    """Angle around the throat and distance from it: the folds of the sac run along it."""
    rel = p - THROAT
    return np.arctan2(rel[..., 0], rel[..., 2] + 0.06), np.linalg.norm(rel, axis=-1), rel


def pleats(p):
    ang, far, rel = fan(p)
    return 0.026 * np.cos(ang * 8) * ink.smooth(0.10, 0.24, far) * (1 - ink.smooth(0.40, 0.70, far)) * ink.smooth(0.0, 0.12, -rel[..., 1])


def forms():
    c = ink.Blob(0.14)
    c.chain([(0, 0.30, -0.50), (0, 0.56, -0.32), (0, 0.84, -0.06), (0, 1.04, 0.16)], [0.26, 0.31, 0.36, 0.32])
    c.ell((0, 0.27, -0.42), (0.35, 0.24, 0.28), k=0.10)  # broad rump that sits on the ground
    c.ell((0, 1.24, 0.32), (0.38, 0.20, 0.34), R=ink.rot((1, 0, 0), 6))  # broad flat head
    c.ell((0, 1.19, 0.54), (0.31, 0.12, 0.17), k=0.10)
    c.ell(BUMP, (0.145, 0.14, 0.15), k=0.07, both=True)  # eye bumps
    c.chain([(0, 0.24, -0.62), (0, 0.135, -0.82), (0, 0.082, -0.98), (0, 0.055, -1.08), (0, 0.075, -1.15)], [0.105, 0.075, 0.05, 0.032, 0.02], k=0.06)
    c.bump = ridges
    s_ = ink.Blob(0.12)
    s_.ell(SACC, SACR)
    s_.cone((0, 0.96, 0.30), 0.28, SACC + V(0, 0.05, -0.05), 0.30)  # skin from the chest
    s_.cone((0, 1.00, 0.50), 0.13, SACC + V(0, 0.08, 0.08), 0.28)  # skin from the chin
    s_.bump = pleats
    leg = ink.Blob(0.05)
    leg.cone(HIP, 0.21, KNEE, 0.10, both=True)
    leg.ell(ink.lerp(HIP, KNEE, 0.30) + V(0.01, 0, -0.02), (0.155, 0.21, 0.19), k=0.08, both=True)  # the jumping muscle
    leg.chain([KNEE, ink.lerp(KNEE, ANKLE, 0.34) + V(0.015, 0, -0.02), ANKLE], [0.092, 0.122, 0.070], both=True)  # knee: a soft bend, the calf below it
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
    trunk = melt(CORE.d(q), SACB.d(q), 0.075)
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
    core, sacd, legd = CORE.d(q), SACB.d(q), LEG.d(q)
    leg = step(np.minimum(core, sacd) - legd, -0.05, 0.04)
    sac = step(core - sacd, -0.02, 0.09) * (1 - leg)
    trunk = 1 - leg - sac
    out = {}
    # trunk: rump, chest, head, tail
    t1, t2, t3 = step(-z, 0.66, 0.80), step(-z, 0.82, 0.94), step(-z, 0.96, 1.06)
    head = step((q - HEADJ) @ unit(V(0, 0.55, 0.83)), -0.07, 0.10) * step(y, 0.97, 1.07)
    chest = step((q - V(0, 0.70, -0.18)) @ AXIS, -0.15, 0.15)
    out["head"] = trunk * head
    out["chest"] = trunk * (1 - head) * chest
    out["body"] = trunk * (1 - head) * (1 - chest) * (1 - t1)
    out["tail1"], out["tail2"], out["tail3"] = trunk * t1 * (1 - t2) * (1 - chest), trunk * t2 * (1 - t3), trunk * t3
    # sac: what looks forward, sideways and down follows the bone of that side
    u = (q - SACC) / SACR
    u = u / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1)  # moving the bones by SWELL times x then scales the sac by x
    share = {"sac_front": np.clip(u[:, 2], 0, 1) / SWELL, "sac_l": np.clip(u[:, 0], 0, 1) / SWELL, "sac_r": np.clip(-u[:, 0], 0, 1) / SWELL, "sac_low": np.clip(-u[:, 1], 0, 1) / SWELL}
    total = np.maximum(sum(share.values()), 1)
    for key, value in share.items():
        out[key] = sac * value / total
    out["sac"] = sac * (1 - sum(share.values()) / total)
    # legs
    d_thigh, d_shank, d_foot = cap(side, HIP, KNEE, 0.21, 0.09), cap(side, KNEE, ANKLE, 0.105, 0.075), cap(side, ANKLE + V(0, 0, -0.05), TOE + V(0, 0, 0.4), 0.09, 0.2)
    e = np.exp(-np.stack([d_thigh, d_shank, d_foot], axis=1) / 0.028)
    e /= e.sum(axis=1, keepdims=True)
    toes = step(z - TOE[2], -0.03, 0.07)
    for sd, sg in (("l", 1), ("r", -1)):
        mine = leg * (x * sg > 0)
        out[f"thigh_{sd}"], out[f"shank_{sd}"] = mine * e[:, 0], mine * e[:, 1]
        out[f"foot_{sd}"], out[f"toes_{sd}"] = mine * e[:, 2] * (1 - toes), mine * e[:, 2] * toes
    return out


def detail(q):
    side = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], axis=1)
    eye = np.linalg.norm(side - EYE, axis=1)
    head = step(q[:, 1], 1.0, 1.12) * 0.45
    toes = step(0.16 - q[:, 1], 0, 0.06) * step(q[:, 2] - TOE[2], -0.15, 0.0) * 0.62
    feet = step(0.24 - q[:, 1], 0, 0.06) * step(side[:, 0], 0.3, 0.4) * 0.35
    _, far, rel = fan(q)
    folds = (1 - step(far, 0.42, 0.6)) * step(-rel[:, 1], 0.0, 0.1) * step(q[:, 2], 0.25, 0.4) * 0.42
    tail = step(-q[:, 2], 0.9, 1.05) * 0.5
    return np.maximum.reduce([np.full(len(q), 0.05), head, toes, feet, folds, tail, (1 - step(eye, 0.13, 0.2)) * 0.8])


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
    leg = step(np.minimum(core, sacd) - legd, -0.012, 0.012)
    ang, far, rel = fan(q)
    fold = np.cos(ang * 8)
    sac = step(core - sacd + 0.030 * fold * (1 - step(far, 0.3, 0.55)) + 0.012 * jag, 0.0, 0.016) * (1 - leg) * step(mouth(q) - 0.045 - y, 0.0, 0.02)
    # the back: three calm tones
    c = np.tile(BACK, (len(p), 1))
    c = lay(c, BACK_LIGHT, step(up + 0.22 * soft, 0.46, 0.53) * 0.9)
    c = lay(c, BACK_DARK, step(-up + 0.2 * soft, 0.12, 0.19) * 0.85)
    # a few large dark spots with a pale rim on what looks up and back
    f1, _, who = h.cells(p, 3.1, 11)
    reach = (0.15 + 0.15 * who) * (who > 0.42)
    dorsal = step(np.maximum(nd @ DORSAL, up) + 0.1 * soft, 0.05, 0.2) * (1 - leg) * step(0.80 - z, 0.0, 0.1)
    dorsal = dorsal * step(z, -0.62, -0.50)  # none on the tail
    c = lay(c, BACK_DARK * 0.88, (1 - step(f1, reach - 0.035, reach + 0.035)) * (reach > 0) * dorsal * 0.9)
    # the ridges carry a pale line
    out = (q - V(0, 0.84, -0.06)) @ DORSAL
    along = (q - V(0, 0.84, -0.06)) @ AXIS
    on = h.line(ax - (0.215 - 0.07 * np.clip(-along, 0, 1)), 0.016) * step(out, 0.12, 0.2) * step(along, -0.50, -0.36) * (1 - step(along, 0.30, 0.42)) * (1 - leg)
    c = lay(c, hexa("8FB79A"), on * 0.85)
    # legs: dark bars across thigh and shank, on the outside
    d_thigh, d_shank = cap(side, HIP, KNEE, 0.21, 0.09), cap(side, KNEE, ANKLE, 0.105, 0.075)
    t_thigh = (side - HIP) @ unit(KNEE - HIP) / np.linalg.norm(KNEE - HIP)
    t_shank = (side - KNEE) @ unit(ANKLE - KNEE) / np.linalg.norm(ANKLE - KNEE)
    count = np.where(d_thigh < d_shank, t_thigh * 3.6 + 0.12, t_shank * 4.4 + 0.55) + 0.10 * soft
    bar = step(np.abs(count % 1 - 0.5), 0.29, 0.31) * step(nd[:, 0] * np.sign(x) + 0.55 * up, -0.05, 0.1) * step(y, 0.20, 0.24)
    c = lay(c, SPOT, bar * leg)
    # belly, chin, inner legs, under the tail: cream in three tones
    cream = np.tile(BELLY, (len(p), 1))
    cream = lay(cream, BELLY_LIGHT, step(nd[:, 2] + 0.2 * soft, 0.5, 0.6) * 0.8)
    cream = lay(cream, BELLY_DARK, step(-up + 0.2 * soft, 0.55, 0.63) * 0.85)
    belly = step(nd @ V(0, -0.73, 0.68) + 0.05 * soft, 0.46, 0.50) * (1 - leg) * step(1.0 - y, 0.0, 0.05) * step(z, -0.62, -0.5)
    chin = step(mouth(q) - 0.012 - y, 0.0, 0.008) * step(y, 0.96, 1.0) * step(z, 0.0, 0.1) * (1 - leg)
    under_tail = step(-up + 0.05 * soft, 0.5, 0.55) * step(-z, 0.5, 0.6) * step(z, -0.74, -0.66) * (1 - leg)
    inner = leg * step(-up, 0.55, 0.62) * step(y, 0.2, 0.26)
    c = lay(c, cream, np.maximum.reduce([belly, chin, under_tail, inner]))
    # feet: dark toes, a little lighter on the pads
    toe = leg * step(z - TOE[2] + 0.5 * (0.2 - y) + 0.03 * jag, -0.02, 0.0) * step(0.26 - y, 0.0, 0.03)
    dark = lay(np.tile(SPOT, (len(p), 1)), SPOT * 1.5, step(up + 0.2 * soft, 0.6, 0.7) * 0.8)
    c = lay(c, dark, toe)
    # the mouth
    gape = y - mouth(q)
    c = lay(c, SPOT * 0.5, h.line(gape, 0.008, 0.4) * step(z, 0.13, 0.17) * step(core, -0.05, 0.0) * (1 - leg) * step(y, 1.05, 1.1))
    # the sac: taut skin, light above, deep below, dark in the folds at the throat
    s_ = np.tile(SAC, (len(p), 1))
    s_ = lay(s_, SAC_LIGHT, step(up * 0.8 + nd[:, 2] * 0.35 + 0.16 * soft, 0.40, 0.47) * 0.9)
    s_ = lay(s_, SAC_DARK, step(-up + 0.16 * soft, 0.18, 0.25) * 0.9)
    s_ = lay(s_, SAC_DEEP, step(-up + 0.12 * soft, 0.68, 0.75) * 0.8)
    s_ = lay(s_, SAC_DEEP, step(-fold, 0.62, 0.80) * (1 - step(far, 0.34, 0.74)) * step(up, -0.5, -0.2) * 0.7)
    c = lay(c, s_, sac)
    c = lay(c, SAC_DEEP * 0.8, h.line(core - sacd + 0.030 * fold * (1 - step(far, 0.3, 0.55)) + 0.012 * jag - 0.008, 0.007) * (1 - leg) * step(mouth(q) - 0.045 - y, 0.0, 0.02) * 0.5)
    # dark skin around the eye
    c = lay(c, SPOT * 0.8, (1 - step(np.linalg.norm(side - EYE, axis=1), R * 1.16, R * 1.24)) * 0.9 * ring)
    return c


def lid_tex(p, n, a):
    """The lids wear the paint of the skin around them, with a darker rim."""
    return lay(body_tex(p, n, a, 0.0), SPOT * 0.7, a[:, 0] * 0.85)


# Parts -------------------------------------------------------------------------------------------------------------------------


def named(name, parts):
    parts = parts if isinstance(parts, list) else [parts]
    for p in parts:
        p["name"] = name
    return parts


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


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, w3(at), why) for n, up, at, why in BONES])
    body = d.skinned(rig, field, 7250, body_tex, ((-0.95, -0.05, -1.25), (0.95, 1.75, 1.15)), detail, cell=0.026, soft=0.08, weigh=weights,
                     room=lambda q: np.where(q[:, 1] > 1.0, 1.45, 1.0))
    holes = [d.spot(rig, "head", [body], V(x, 1.262, 1.3), (0, 0, -1), (1, 0.5 * np.sign(x), 0), 0.024, 0.011, SPOT * 0.45) for x in (0.075, -0.075)]
    parts = [*named("body", body), *named("nose", holes), *eyes(rig)]
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


# Poses -------------------------------------------------------------------------------------------------------------------------

rx, ry, rz = (lambda a: ink.rot((1, 0, 0), a)), (lambda a: ink.rot((0, 1, 0), a)), (lambda a: ink.rot((0, 0, 1), a))  # nose down, turn to its left, left side up
I3 = np.eye(3)
# root turn, root shift (studs of the drawing), chest, head, yaw of the three tail bones, sac (forward, outward, down), other bones
SPEC = {
    "rest": dict(root=I3, shift=(0, 0, 0), chest=I3, head=ry(7) @ rz(-3), tail=(14, 18, 20), sac=(0, 0, 0), more={}),
    "curious": dict(root=rx(-6), shift=(0, 0.07, 0.04), chest=rx(-15), head=ry(-12) @ rz(15) @ rx(-8), tail=(-10, -14, -16), sac=(0.13, 0.10, 0.13),
                    more={"toes_r": [24, 0, 0], **d.closing(EYE, LOOK, -14)}),
    "shy": dict(root=rx(20), shift=(0, -0.03, -0.03), chest=ry(16) @ rx(14), head=ry(26) @ rx(6) @ rz(-8), tail=(34, 40, 38), sac=(-0.20, -0.24, -0.20),
                more=d.droop(EYE, LOOK, 26, 28)),
    "step": dict(root=rz(-4) @ rx(-3), shift=(-0.05, 0.03, 0.05), chest=rx(-4), head=ry(-6), tail=(-6, -8, -10), sac=(0.04, 0.03, 0.04), more={},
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
        ahead, aside, down = (x * grow * SWELL for x in spec["sac"])
        move = {"body": [float(x) for x in shift * (-1, 1, -1)], "sac_front": [0, 0, -ahead], "sac_l": [-aside, 0, 0], "sac_r": [aside, 0, 0], "sac_low": [0, -down, 0]}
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
