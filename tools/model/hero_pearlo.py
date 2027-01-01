"""Pearlo as a hero piece, after docs/konzept-art/pearlo.png and tools/concept/species/pearlo.py.

  blender -b --factory-startup --python tools/model/hero_pearlo.py -- OUT_DIR [form]

Departures from the drawing (after the outline checks, so that the drawing can follow):
  - the shell is an even fan with six large scallops and bold ribs; the notch in the rim is gone, the tilt stays; the lower shell has the same waves, closed they lock into each other
  - at rest the shell is half open and the eye stalks are short and low in an S beside the rim, at different heights; curious the shell is fully open and they stretch to the viewer; closed they peep out of the slit
  - moods in the whole body: curious the stance is higher, leans to the viewer and lifts one front leg, shy it ducks and turns aside
  - the hind feet stand wider than the front feet, the ankles further out; legs in three tapered segments with dark tips, no spines
  - the brushes are ten soft curved hairs per hand that follow the round of the pearl, instead of fifteen stiff bristles
  - the barnacles are larger, one big cluster breaks the line of the closed shell; closed lids carry a dark line
  - five thin dim strips on the inner ribs of the upper shell belong to the glow mesh: the light of the pearl on mother-of-pearl, visible at night too; round them a warm pool of light is painted
  - a wall of skin closes the back behind the pearl
  - the pearl sinks into the mantle when the shell closes (bone `pearl`); the eyes sit on bones of their own (`bead_l`, `bead_r`) with lids

All measures are those of the drawing (x sideways, y up, z to the front; +x = its own left); K brings them to 2.4 studs at the end.
Shells, legs and arms are hard parts that hang on one bone each, only the eye stalks bend.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_noctulip as hn
import hero_solmellow as sm
import kit as k
import meadow_animals_a as m
from hero_noctulip import between, line, mix, turned
from hero_solmellow import at, back, loft, spline
from species import cone, cut, step, su, sx

V = lambda *q: np.array(q, float)
A = np.array
unit, hexa = m.unit, m.hexa
ID, HEIGHT, K = "pearlo", 2.4, 0.9512
SHELL, INNER, NACRE, BODY, GLOW = (hexa(q) for q in ("5C5A45", "E2D6BF", "6E9FA3", "9A5F4B", "FFE9B0"))
DARK, PEARL = hexa("2A2420"), hexa("EDB75C")  # the pearl one step darker and more saturated than the drawing, Neon brightens
SIDES = (("l", 1), ("r", -1))

# Lines of the drawing ----------------------------------------------------------------------------------------------------------

tip_ = lambda axis, degrees: turned(axis, degrees)
LEAN = tip_((0, 0, 1), 7)
HINGE = V(0, 1.02, -0.66)
BUILT = 50  # the shell is modelled this far open
OPEN = {"rest": 27, "curious": 76, "shy": -6.5, "step": 25}
LOWER = LEAN @ tip_((1, 0, 0), 2)
upper = lambda degrees, side=5: LEAN @ tip_((0, 0, 1), side) @ tip_((1, 0, 0), -degrees)
low_at = lambda *p: LOWER @ V(*p) + HINGE
PEARL_AT, PEARL_R = low_at(0, 0.10, 0.84), 0.345
WIDE = 1.42


FOLDS = 6
fold_of = lambda ph: ((ph + WIDE) / (2 * WIDE) * FOLDS) % 1 - 0.5  # -0.5 .. 0.5 across one scallop, 0 = its ridge


def shell_at(ph, r, outside, sign, chip=False):
    """Point of a shell half in its own frame: ph = angle in the fan, r = 0 at the lock .. 1 at the rim; sign 1 = lower, -1 = upper.
    Six scallops; both halves wave the same way, so that they lock into each other."""
    ph, r = np.asarray(ph, float), np.asarray(r, float)
    wave = np.where(np.abs(np.abs(ph) - WIDE) < 1e-6, 0, np.cos(fold_of(ph) * math.pi)) - 0.6  # round ridges, narrow furrows
    big = 1.60 * np.cos(ph * 0.60) ** 0.75
    rho = r * big * (1 + (0.095 * wave + 0.012 * np.sin(ph * 3 + 1)) * step(r, 0.45, 1))
    x, z = np.sin(ph) * rho * 1.02, np.cos(ph) * rho
    deep = 0.50 * np.sin(np.pi * np.clip(r, 0, 1) ** 0.72 * 0.93) * np.cos(ph * 1.0)
    ring = 0.034 * ((r * 7.0 + 1e-6) % 1) * (r > 0.12) * (r < 0.995)
    rib = 0.100 * wave * (step(r, 0.0, 0.75) if sign < 0 else step(r, 0.45, 1.0))
    y = -(deep - sign * rib + np.where(outside, ring + 0.05 * (1 - r**8), 0))
    return np.stack([x, y * sign, z], axis=-1)


# legs: (hip, knee, ankle, tip)
def leg_line(s, z0, fz, front):
    """The hind feet stand wider than the front feet, so nothing pointed shows between the front legs; the ankle lies outside, so the bend shows from the side too."""
    wide = 0.97 if front else 1.20
    return V(s * 0.36, 0.66 - s * 0.03, z0), V(s * (wide - 0.06), 0.84 - s * 0.05, z0 + (fz - z0) * 0.62), V(s * (wide + 0.13), 0.33, fz * 1.16), V(s * wide, 0.0, fz * 1.02)


LEGS = {"front_l": leg_line(1, 0.02, 0.60, True), "front_r": leg_line(-1, -0.02, 0.62, True), "hind_l": leg_line(1, -0.30, -0.66, False), "hind_r": leg_line(-1, -0.34, -0.72, False)}


def arm_line(s):
    p = low_at(s * 0.66, -0.08, 0.70)
    return p, p + V(s * 0.24, 0.02, 0.62), PEARL_AT + (V(0.33, -0.02, 0.40) if s > 0 else V(-0.30, 0.13, 0.42))


ARMS = {"l": arm_line(1), "r": arm_line(-1)}
reach_of = lambda e: unit(PEARL_AT - ARMS[e][2])


def stalk_line(s):
    """At rest short, low and gently curved: out over the rim, then up in front of the shell, at different heights."""
    p = low_at(s * 0.46, -0.05, 0.62)
    if s > 0:
        return [p, p + V(0.30, 0.07, 0.24), p + V(0.60, 0.15, 0.40), p + V(0.72, 0.42, 0.44), p + V(0.66, 0.66, 0.50)]
    return [p, p + V(-0.28, 0.04, 0.24), p + V(-0.56, 0.07, 0.42), p + V(-0.70, 0.27, 0.48), p + V(-0.66, 0.46, 0.54)]


def stalk_up(s):
    """Curious: stretched up and towards the viewer."""
    p = low_at(s * 0.46, -0.05, 0.62)
    if s > 0:
        return [p, p + V(0.22, 0.26, 0.14), p + V(0.44, 0.56, 0.30), p + V(0.56, 0.86, 0.50), p + V(0.60, 1.14, 0.74)]
    return [p, p + V(-0.26, 0.20, 0.14), p + V(-0.52, 0.42, 0.32), p + V(-0.68, 0.66, 0.52), p + V(-0.74, 0.90, 0.76)]


def stalk_in(s):
    """Shy: laid in between the shells, the eye in the slit."""
    return [low_at(s * 0.52, -0.10, 0.72), low_at(s * 0.68, -0.08, 0.95), low_at(s * 0.70, -0.05, 1.18), low_at(s * 0.58, -0.04, 1.40), low_at(s * 0.40, -0.03, 1.54)]


STALKS = {"l": stalk_line(1), "r": stalk_line(-1)}
EYE_R = 0.124
JOINTS = (0.36, 0.70)  # the two bends of a stalk
on_stalk = lambda pts, t: spline(pts, 101)[int(round(t * 100))]
EYES = {e: STALKS[e][-1] + V(0, 0.065, 0.02) for e in STALKS}
LOOK = {"l": unit(V(0.14, 0.02, 1)), "r": unit(V(-0.14, 0.02, 1))}


def bones():
    rows = [("body", None, V(0, 0.62, -0.05), "root: lower shell and body, carried level"), ("shell", "body", HINGE, "upper shell, turns in the lock at the back; +rx opens")]
    rows.append(("pearl", "body", PEARL_AT, "the pearl, sinks into the mantle when the shell closes"))
    for name, (hip, knee, _, _) in LEGS.items():
        rows += [(f"leg_{name}", "body", hip, "leg, set down very exactly"), (f"shin_{name}", f"leg_{name}", knee, "leg below the knee")]
    for e, _ in SIDES:
        p, el, w = ARMS[e]
        rows += [(f"arm_{e}", "body", p, "cleaning arm, shoulder inside the shell"), (f"forearm_{e}", f"arm_{e}", el, "cleaning arm, elbow"), (f"brush_{e}", f"forearm_{e}", w, "brush that circles over the pearl")]
    for e, _ in SIDES:
        rows += [(f"stalk_{e}", "body", STALKS[e][0], "eye stalk, lower part"), (f"bend_{e}", f"stalk_{e}", on_stalk(STALKS[e], JOINTS[0]), "eye stalk, middle"), (f"eye_{e}", f"bend_{e}", on_stalk(STALKS[e], JOINTS[1]), "eye stalk, upper part"), (f"bead_{e}", f"eye_{e}", EYES[e] - V(0, 0.05, 0.02), "the eye in its cup, looks around"), (f"lid_{e}", f"bead_{e}", EYES[e], "upper lid, blinks")]
    return [(n, up, at(p), why) for n, up, p, why in rows]


# Parts -------------------------------------------------------------------------------------------------------------------------


def facing(p, inner):
    """Turns the faces of a closed part so that they look away from `inner` (one point per face or one for all)."""
    mid = p["v"][p["f"]].mean(axis=1)
    flat = np.cross(p["v"][p["f"][:, 1]] - p["v"][p["f"][:, 0]], p["v"][p["f"][:, 2]] - p["v"][p["f"][:, 0]])
    if (flat * (mid - inner)).sum() < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


OUTER = [0.004, 0.135] + [q for j in range(2, 8) for q in (j / 7 - 0.012, j / 7 + 0.006)][:-2] + [0.985, 1.0]
OUTER_LOW = [0.004, 0.135, 2 / 7 + 0.006, 4 / 7 + 0.006, 6 / 7 + 0.006, 0.985, 1.0]  # the underside needs no built steps
COLUMNS = 48
INSIDE = [0.985, 0.90, 0.78, 0.58, 0.36, 0.16, 0.004]


def shell(rig, sign, chip, turn_, bone, across, inside):
    """One half: outside with growth steps, over the rim, back along the inside; closed at the two straight sides."""
    ph = np.linspace(-WIDE, WIDE, across + 1)
    outer = OUTER if sign < 0 else OUTER_LOW
    rows = [(r, 1) for r in outer] + [(r, 0) for r in inside]
    v, a = [], []
    for r, o in rows:
        v.append(shell_at(ph, np.full(len(ph), r), o, sign, chip) @ turn_.T + HINGE)
        a.append(np.stack([ph, np.full(len(ph), r), np.full(len(ph), o), np.full(len(ph), sign)], axis=1))
    w = len(ph)
    f = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(len(rows) - 1) for j in range(w - 1)]
    for j in (0, w - 1):  # the two straight sides, sewn up from the lock to the rim
        i, e = 0, len(rows) - 1
        while e - i > 1:
            if rows[i + 1][0] <= rows[e - 1][0] and i + 1 < len(outer):
                q, i = (i * w + j, (i + 1) * w + j, e * w + j), i + 1
            else:
                q, e = (i * w + j, (e - 1) * w + j, e * w + j), e - 1
            f.append(q[::-1] if j else q)
    p = m.part(at(np.concatenate(v)), f, SHELL, rig.only(len(rows) * w, **{bone: 1}))
    deep = at(shell_at(0, 0.5, 1, sign, False) @ turn_.T + HINGE) - at(shell_at(0, 0.5, 0, sign, False) @ turn_.T + HINGE)
    if p["n"][3 * w + w // 2] @ deep < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"], p["tex"] = np.concatenate(a), shell_tex
    if sign < 0:
        p["lit"] = p["a"][:, 2] > 0.5  # inside the light is painted, no baked shadow of pearl and lock
    return p


def seam(rig):
    """Skin on both straight edges beside the lock: stands on the lower shell and reaches up to the upper one when it is shut."""
    parts, rs, T = [], np.array([0.0, 0.16, 0.30, 0.45, 0.60, 0.74, 0.86]), upper(OPEN["shy"])
    for side in (-1, 1):
        ph = np.full(len(rs), side * (WIDE - 0.03))
        low = shell_at(ph, rs, np.zeros(len(rs)), 1) @ LOWER.T + HINGE
        top = shell_at(ph, rs, np.zeros(len(rs)), -1) @ T.T + HINGE
        top = low + (top - low) * np.array([2.0, 1, 0.9, 0.85, 0.75, 0.5, 0.05])[:, None]  # runs out softly to the side
        in_ = V(0, 0, 0.035)
        v = np.concatenate([low - (0, 0.02, 0), (low + top) / 2 - in_ * 0.6, top + (0, 0.012, 0), top + (0, 0.012, 0) + in_, low - (0, 0.02, 0) + in_])
        n = len(rs)
        f = [(a * n + j, a * n + j + 1, (a + 1) * n + j + 1, (a + 1) * n + j) for a in range(4) for j in range(n - 1)]
        f += [tuple(a * n + e for a in range(5)) for e in (0, n - 1)]
        p = m.part(at(v), f, BODY, rig.only(len(v), body=1))
        if p["n"][n + 3] @ at(V(0, 0, -1)) < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
        p["a"], p["tex"] = np.zeros((len(v), 4)), trunk_tex
        parts.append(p)
    return parts


def barnacles(rig):
    parts = []
    for n, (u, r, s) in enumerate(((0.28, 0.62, 0.11), (0.35, 0.70, 0.075), (0.24, 0.76, 0.06), (0.63, 0.50, 0.20), (0.55, 0.62, 0.13), (0.71, 0.62, 0.11))):  # the big cluster breaks the line of the closed shell
        ph = (u - 0.5) * 2 * WIDE
        p, px, pr = (shell_at(q, e, 1, -1, True) for q, e in ((ph, r), (ph + 0.03, r), (ph, r + 0.01)))
        up = unit(np.cross(px - p, pr - p))
        up = up * np.sign(up[1])
        T = upper(BUILT)
        p, up = T @ p + HINGE, T @ up
        pts = [p - up * 0.012, p + up * s * 0.65, p + up * s * 1.25, p + up * s * 0.75]
        q, _ = loft(pts, A([1.15, 0.86, 0.56, 0.30]) * s, A([1.15, 0.86, 0.56, 0.30]) * s, V(1, 0.1, 0), 4, 7, {"shell": 1}, rig, barnacle_tex, mod=lambda t, j: 1 + 0.05 * math.cos(j * 2.6), number=n, dome=0)
        foot = (back(q["v"][:7]) - HINGE) @ T  # the foot follows the shell
        ph_ = np.arctan2(foot[:, 0] / 1.02, foot[:, 2])
        on = shell_at(ph_, np.hypot(foot[:, 0] / 1.02, foot[:, 2]) / (1.60 * np.cos(ph_ * 0.60) ** 0.75), np.ones(7), -1)
        foot[:, 1] = on[:, 1] - 0.022
        q["v"][:7] = at(foot @ T.T + HINGE)
        parts.append(q)
    return parts


fold_wave = lambda t: np.sin(t * 8 + 1.4 * np.sin(t * 2))


def mantle(rig):
    """Wavy skin that lies in the lower shell and holds the pearl."""
    around, rows = 48, (0.0, 0.35, 0.68, 0.86, 1.0)
    v, a = [], []
    for side in (0, 1):
        for q in rows if not side else (0.62,):
            t = np.arange(around) / around * math.tau
            r = 0.30 + q * (0.40 + 0.05 * np.sin(t * 3))
            wave = 0.072 * fold_wave(t) * q**2
            x, z = np.sin(t) * r * 1.22, 0.82 + np.cos(t) * r * 0.86
            y = -0.25 + 0.30 * q**1.7 + wave - 0.06 * np.cos(t) * q - 0.030 * side * (1 - q * 0.6)
            v.append(np.stack([x, y, z], axis=-1) @ LOWER.T + HINGE)
            a.append(np.stack([t, np.full(around, q), np.full(around, side), t * 0], axis=1))
    f = [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(len(v) - 1) for j in range(around)]
    p = m.part(at(np.concatenate(v)), f, BODY, rig.only(len(v) * around, body=1))
    if p["n"][around * 1] @ at(LOWER @ V(0, 1, 0)) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"], p["tex"] = np.concatenate(a), mantle_tex
    return p


def trunk_field(p):
    w = back(p)
    q = (w - HINGE) @ LOWER  # frame of the lower shell
    d = sm.ball(q, (0, -0.24, 0.84), (0.44, 0.16, 0.38))
    d = su(0.10, d, sm.ball(w, (0, 0.66, -0.10), (0.48, 0.17, 0.44)))
    for hip, knee, *_ in LEGS.values():  # sockets that the thighs grow out of
        way = unit(knee - hip)
        d = su(0.07, d, cone(w, hip - way * 0.02, hip + way * 0.34 + V(0, 0.035, 0), 0.165, 0.085))  # runs out inside the thigh
    lock = su(0.05, cone(q, V(-0.24, 0, -0.02), V(0.24, 0, -0.02), 0.085, 0.085), cone(q, V(0, -0.02, 0), V(0, -0.20, 0.45), 0.13, 0.10))
    return su(0.08, d, lock)


def trunk(rig):
    grey = lambda q, n: np.full((len(q), 3), 0.5)
    p = m.skin(rig, trunk_field, 400, grey, ((-0.9, -1.0, 0.3), (0.9, 1.0, 1.4)), None, 0.04, 0.08, even=False)
    p["w"], p["a"], p["tex"] = rig.only(len(p["v"]), body=1), np.zeros((len(p["v"]), 4)), trunk_tex
    return p


def joints(t, at_):
    """Soft joints: the limb narrows before each of them and swells behind it."""
    return 1 + sum(0.11 * math.exp(-(((t - q - 0.055) / 0.045) ** 2)) - 0.14 * math.exp(-(((t - q + 0.005) / 0.035) ** 2)) for q in at_)


def limb(rig, up, low, pts, radii, knot, n, sides, number):
    """One tapered limb with a soft bend: pts and radii along it, `knot` = the joint between the bones `up` and `low`."""
    fine = spline(pts, 80)
    near = lambda q: np.linalg.norm(fine - q, axis=1).argmin() / 79
    bends = (near(knot), near(pts[6])) if number < 4 else (near(knot),)

    def share(v):
        t = np.linalg.norm(back(A(v))[:, None] - fine[None], axis=2).argmin(axis=1) / 79
        return hn.along(rig, t, (np.linalg.norm(fine - knot, axis=1).argmin() / 79,), (up, low), 0.055)

    p, _ = loft(pts, radii, A(radii) * 1.06, V(0.1, 1, 0.2), n, sides, share, rig, leg_tex, number=number, dome=0.1, mod=lambda t, j: joints(t, bends))
    return p


def legs(rig):
    parts = []
    for n, (name, (hip, knee, ankle, tip)) in enumerate(LEGS.items()):
        on = lambda a, b, q: a + (b - a) * q
        root = hip - unit(knee - hip) * 0.14 + V(0, 0.03, 0)  # deep in the socket
        pts = [root, on(hip, knee, 0.45) + V(0, 0.050, 0), on(hip, knee, 0.84) + V(0, 0.022, 0), knee, on(knee, ankle, 0.20), on(knee, ankle, 0.50) + V(np.sign(hip[0]) * 0.022, 0.01, 0), ankle, on(ankle, tip, 0.40) + V(0, 0.01, 0), tip + V(0, 0.022, 0)]
        parts.append(limb(rig, f"leg_{name}", f"shin_{name}", pts, [0.050, 0.150, 0.112, 0.096, 0.108, 0.092, 0.066, 0.060, 0.018], knee, 19, 8, n))
    return parts


def arms(rig):
    parts = []
    for e, s in SIDES:
        p0, el, w = ARMS[e]
        n = 10 + (s > 0)
        parts.append(limb(rig, f"arm_{e}", f"forearm_{e}", [p0, (p0 + el) / 2 + V(s * 0.02, 0.02, 0), el, (el + w) / 2 + V(s * 0.015, 0.01, 0), w], [0.078, 0.092, 0.060, 0.074, 0.042], el, 12, 8, n))
        d = reach_of(e)
        x = unit(np.cross(V(0, 1, 0), d))
        y = np.cross(d, x)
        far = np.linalg.norm(PEARL_AT - w) - PEARL_R
        hand, _ = loft([w - d * 0.050, w, w + d * far * 0.34, w + d * far * 0.62], [0.046, 0.066, 0.078, 0.060], [0.042, 0.060, 0.072, 0.056], y, 5, 10, {f"brush_{e}": 1}, rig, tuft_tex, number=n, dome=0)
        parts.append(hand)
        on = lambda way: PEARL_AT + unit(way) * (PEARL_R + 0.020)  # just over the skin of the pearl
        for i in range(10):  # soft hairs that bend along the round of the pearl
            g = math.tau * (i + 0.30 * math.sin(i * 2.7)) / 10
            o = x * math.cos(g) * 1.08 + y * math.sin(g)
            wide = (0.52, 0.66, 0.58)[i % 3]
            line_ = [w + d * far * 0.30 + o * 0.050, w + d * far * 0.66 + o * 0.092, on(-d + o * 0.36), on(-d + o * wide)]
            q, _ = loft(line_, [0.021, 0.022, 0.016, 0.008], [0.017, 0.018, 0.013, 0.007], np.cross(d, o), 5, 4, {f"brush_{e}": 1}, rig, bristle_tex, number=i)
            q["lit"] = np.zeros_like(q["lit"], dtype=bool)
            parts.append(q)
    return parts


def lid(rig, bone, *about, **more):
    """Upper lid: m.visor with a dark rim and one soft change of tone."""
    p = m.visor(rig, bone, *about, **more)
    across = more["across"] + 1
    p["a"] = A([(row, 0, 0, 0) for row in range(len(p["v"]) // across) for _ in range(across)], float)
    p["tex"], p["room"] = blink_tex, 3.0
    c = A(about[0])
    p["v"][-across:] = c + (p["v"][-across:] - c) * (1.119 / more["bulge"])  # the back edge lies flush on the housing
    p["lit"] = np.zeros_like(p["lit"])  # no baked shadow: open, the lid lies against the cup and would keep a ragged dark patch
    return p


def housing(rig, bone, c, out):
    """Round shell around the bead, open to the front, with a soft lip; the closed lid comes down on its lower lip."""
    x = unit(np.cross(V(0, 1, 0), out))
    y, sides = np.cross(out, x), 16
    rows = ((60, 0.985), (61, 1.075), (67, 1.11), (82, 1.115), (104, 1.11), (130, 1.10), (157, 1.10))
    v = [c + EYE_R * f_ * (out * math.cos(math.radians(g)) + (x * math.cos(t) + y * math.sin(t)) * math.sin(math.radians(g))) for g, f_ in rows for t in (j / sides * math.tau for j in range(sides))]
    v.append(c - out * EYE_R * 1.10)
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(len(rows) - 1) for j in range(sides)]
    f += [((len(rows) - 1) * sides + j, (len(rows) - 1) * sides + (j + 1) % sides, len(v) - 1) for j in range(sides)]
    p = facing(m.part(at(A(v)), f, BODY, rig.only(len(v), **{bone: 1}), lit=False), at(c))
    p["a"], p["tex"] = A([(i, 0, 0, 0) for i in range(len(rows)) for _ in range(sides)] + [(len(rows), 0, 0, 0)], float), lid_tex
    return p


def eye_stalks(rig):
    parts = []
    for e, s in SIDES:
        def share(v, e=e):
            line_ = spline(STALKS[e], 40)
            t = np.linalg.norm(back(A(v))[:, None] - line_[None], axis=2).argmin(axis=1) / 39
            return hn.along(rig, t, (*JOINTS, 0.95), (f"stalk_{e}", f"bend_{e}", f"eye_{e}", f"bead_{e}"), 0.13)

        rings = 21
        ring = lambda t, j: 1.07 if int(round(t * (rings - 1))) % 2 else 0.94
        p, _ = loft(STALKS[e], [0.086, 0.070, 0.058, 0.054, 0.062], [0.086, 0.070, 0.058, 0.054, 0.062], V(0, 0, 1), rings, 8, share, rig, stalk_tex, mod=ring, number=s)
        parts.append(p)
        c, out, bone = EYES[e], LOOK[e], f"bead_{e}"
        parts.append(housing(rig, bone, c, out))
        ball = m.eye(rig, bone, at(c), EYE_R, at(out), hexa("7A4626"), pupil=(44, 44), wide=60, sides=18, rim=(0.055, 0.045, 0.05), glint=False)
        ball[0]["room"] = 2.2
        parts += ball
        parts.append(glint(rig, c, out, bone))
        parts.append(lid(rig, f"lid_{e}", at(c), EYE_R, at(unit(V(out[0] * 0.4, 0.02, 1))), 44, 196, BODY, BODY, across=14, rows=8, bulge=1.135, reach=89))
    return parts


def glint(rig, q, out, bone):
    up = unit(V(0, 1, 0) - out * out[1])
    way = unit(out + up * 0.36 - np.cross(up, out) * 0.34)
    x, y = unit(np.cross(up, way)), unit(np.cross(way, np.cross(up, way)))
    g = [q + unit(way + x * math.cos(t) * 0.15 + y * math.sin(t) * 0.19) * EYE_R * 1.015 for t in (j / 12 * math.tau for j in range(12))]
    p = m.part(at(A(g)), [tuple(range(12))], hexa("F4F1E6"), rig.only(12, **{bone: 1}), [at(way)] * 12, lit=False)
    return facing(p, at(q))


def rib_light(rig):
    """Thin strips of light on the five inner ribs of the upper shell, bright near the pearl, running out towards the rim."""
    parts, T = [], upper(BUILT)
    rows = INSIDE[::-1]
    grid = lambda ph, q: shell_at(np.array([ph]), np.array([q]), np.zeros(1), -1)[0]

    def on_mesh(ph, side, q):
        """A point of the built surface itself: straight between its rows and its columns."""
        i = max(j for j in range(len(rows) - 1) if rows[j] <= q)
        k_, col = (q - rows[i]) / (rows[i + 1] - rows[i]), ph + np.sign(side) * 2 * WIDE / COLUMNS
        line_ = lambda c: grid(c, rows[i]) * (1 - k_) + grid(c, rows[i + 1]) * k_
        return line_(ph) * (1 - abs(side)) + line_(col) * abs(side)

    for i in range(1, FOLDS):
        ph = -WIDE + 2 * WIDE * i / FOLDS
        v, c = [], []
        for j, (q, half) in enumerate(((0.16, 0.10), (0.26, 0.85), (0.36, 0.80), (0.47, 0.60), (0.58, 0.38), (0.70, 0.04))):
            v += [T @ on_mesh(ph, e * half, q) - T @ V(0, 1, 0) * 0.011 + HINGE for e in (-1, 0, 1)]
            c += [mix(hexa("937545"), hexa("4A453D"), np.array([j / 5]))[0]] * 3
        f = [(a + b, a + b + 1, a + b + 4, a + b + 3) for a in range(0, 15, 3) for b in (0, 1)]
        p = m.part(at(A(v)), f, A(c), rig.only(len(v), shell=1), lit=False)
        if p["n"][10] @ at(T @ V(0, -1, 0)) < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
        parts.append(p)
    return parts


def pearl(rig):
    p = hn.sphere(rig, PEARL_AT, PEARL_R, {"pearl": 1}, PEARL, 28, 15)
    n = back(p["n"])
    face = n @ unit(V(0.05, 0.42, 0.90))  # 1 in the middle of what one sees
    swirl = 0.5 + 0.5 * np.sin(n[:, 0] * 3.4 + 1.5 * np.sin(n[:, 1] * 3.1) + 0.8)
    c = mix(hexa("A08A64"), hexa("B09E7C"), step(face, 0.40, 0.98))
    sheen = mix(hexa("B0747C"), hexa("6C8DB0"), step(swirl, 0.25, 0.75))  # mother-of-pearl: rose and blue at the edge
    c = mix(c, sheen, (1 - step(face, 0.10, 0.86)) * 0.9)
    p["c"] = mix(c, hexa("5C4238"), step(-(n @ LOWER @ V(-0.2, 1, 0.1)), -0.15, 0.85) * 0.9)
    return [p]


# Paint -------------------------------------------------------------------------------------------------------------------------



def grain(w, size, seed, edge, soft=0.03):
    """Patches with a clear edge."""
    return step(h.noise(w, 1 / size, seed), edge - soft, edge + soft)


def warmth(w, n, near, far):
    """Painted light of the pearl: strong close to it and on what looks at it."""
    way = PEARL_AT - w
    d = np.linalg.norm(way, axis=1)
    return (1 - step(d, near, far)) * step((n * (way / d[:, None])).sum(axis=1), -0.15, 0.75)


def shell_tex(p, n, a):
    """Outside old and worn down to nacre in patches, with dark growth steps; inside pale with ribs and a broad rim of nacre, warm where the pearl shines."""
    w = back(p)
    ph, r, out, sign = a.T
    ridge = fold_of(ph)
    ribs = np.cos(ridge * math.tau)
    k = (r * 7.0) % 1
    # outside
    old = mix(SHELL * 0.84, SHELL * 1.22, step(ribs + 0.5 * h.noise(w, 5, 2), -0.15, 0.15))
    old = old * (0.90 + 0.16 * ((np.floor(r * 7) * 2.7) % 1))[:, None]
    layer = np.floor(r * 7)  # the old skin has flaked off layer by layer, down to the nacre
    flake = h.noise(np.stack([ph * 3.2 + layer * 5.3, layer * 3.7, r * 2.0 + sign * 9], axis=-1), 1.0, 4)
    worn = step(flake + 0.16 * (r - 0.6) + 0.05 * h.noise(w, 14, 6), 0.16, 0.27) * step(r, 0.27, 0.30)
    old = mix(old, mix(NACRE * 0.72, NACRE * 0.96, step(ribs, -0.1, 0.2)), worn * 0.9)
    old = mix(old, DARK, step(k, 0.86, 0.91) * (1 - step(k, 0.985, 0.999)) * (r > 0.12) * (r < 0.93) * 0.85)
    old = mix(old, mix(NACRE * 0.95, NACRE * 1.2, step(ribs, -0.2, 0.2)), step(r, 0.935, 0.942) * (1 - step(r, 0.988, 0.992)))
    old = mix(old, DARK, line(r - 0.935, 0.005) * 0.8)
    # inside
    wave = 0.045 * ribs + 0.02 * h.noise(w, 4, 5)
    pale = mix(INNER * 0.86, INNER * 1.02, step(r + 0.10 * np.sin(ph * 4 + 1), 0.46, 0.50))
    pale = mix(pale, NACRE * 1.05, line(ridge, 0.085) * step(r, 0.34, 0.37) * (1 - step(r, 0.86, 0.9)))
    pale = mix(pale, hexa("A9B9B4"), step(r + wave, 0.735, 0.745))
    pale = mix(pale, NACRE * 1.02, step(r + wave, 0.80, 0.81))
    pale = mix(pale, NACRE * 0.72, line(r + wave - 0.80, 0.006) * 0.7)
    pale = mix(pale, NACRE * 1.3, line(r + wave - 0.875, 0.012) * 0.55)
    near = 1 - step(np.linalg.norm(w - PEARL_AT, axis=1), 0.55, 1.75)
    near = np.where(sign < 0, 1 - step(r, 0.24, 0.80), near * 0.6)  # upper shell: one soft pool of light round the hinge, the same in every pose
    near = near**0.8 * (0.72 + 0.28 * step(-ribs, -0.5, 0.7))  # the light of the pearl brushes over the ribs
    pale = mix(pale * (0.66 + 0.34 * near)[:, None], mix(hexa("FFE0A2"), hexa("FFC062"), step(near, 0.35, 1.0)), step(near, 0.0, 0.7) * 0.96)
    pale = mix(pale, SHELL * 0.9, step(r, 0.955, 0.962))
    return mix(np.where((out > 0.5)[:, None], old, pale), SHELL * 0.9, 1 - step((WIDE - np.abs(ph)) * (r + 0.05), 0.026, 0.034))


def barnacle_tex(p, n, a):
    t, turn_ = a[:, 0], np.arctan2(a[:, 2], a[:, 1])
    c = mix(INNER * 0.72, INNER * 0.98, step(np.cos(turn_ * 7), -0.2, 0.1))
    return mix(c, DARK, step(t, 0.72, 0.76))


def mantle_tex(p, n, a):
    t, q, under = a[:, 0], a[:, 1], a[:, 2]
    t = np.arctan2(*(((back(p) - HINGE) @ LOWER - V(0, 0, 0.82)) / V(1.22, 1, 0.86))[:, [0, 2]].T)
    fold = fold_wave(t)
    c = mix(BODY * 0.72, BODY * 1.12, step(fold + 0.25 * np.sin(t * 29), -0.25, 0.1))
    c = mix(c, DARK, line(((t / math.tau * 44) % 1) - 0.5, 0.075) * (1 - step(q, 0.74, 0.80)) * 0.8)
    c = mix(c, mix(NACRE * 0.95, NACRE * 1.25, step(fold, 0.1, 0.3)), step(q, 0.835, 0.845))
    c = mix(c, DARK, line(q - 0.835, 0.012) * 0.75)
    warm = (1 - step(q, 0.1, 0.8)) * (1 - step(under, 0.3, 0.6))
    return c * (1 - 0.2 * warm[:, None]) + hexa("E59A4A") * 0.28 * warm[:, None]


def trunk_tex(p, n, a):
    w = back(p)
    c = mix(BODY * 0.66, BODY * 0.96, step(n[:, 2] + 0.25 * h.noise(w, 4, 3), -0.15, 0.1))
    return mix(c, BODY * 0.50, line(((w[:, 2] / 0.12) % 1) - 0.5, 0.08) * step(-n[:, 2], 0.0, 0.3) * 0.35)


def skin_tone(w, n, number):
    """Crab skin: lighter above, dark below, soft speckles, warm where the pearl shines on it."""
    c = mix(BODY * 0.78, BODY * 1.04, step(n[:, 2] + 0.10 * h.noise(w, 5, 3), -0.55, 0.15))
    c = mix(c, hexa("B97A5E"), step(n[:, 2] + 0.15 * h.noise(w, 5, 4), 0.35, 0.90) * 0.8)
    c = mix(c, BODY * 0.66, grain(w, 0.060, 8, 0.50, 0.14) * 0.4)
    return mix(c, hexa("FFD79A"), warmth(w, back(n), 0.42, 1.30) * 0.62)


def leg_tex(p, n, a):
    """No rings at the joints, only soft bands of colour; the last part runs out dark like a hoof."""
    t, arm = a[:, 0], a[:, 3] >= 9
    c = skin_tone(back(p), n, a[:, 3])
    band = lambda at_, half: np.exp(-(((t - at_) / half) ** 2))
    c = mix(c, BODY * 0.58, np.where(arm, 0.45 * band(0.50, 0.05), 0.40 * band(0.385, 0.035) + 0.35 * band(0.745, 0.03)))
    c = mix(c, hexa("C58A69"), np.where(arm, 0, 0.5 * band(0.47, 0.04)))
    return mix(c, mix(SHELL * 0.62, SHELL * 1.10, step(n[:, 2] + 0.5 * n[:, 0] * np.sign(p[:, 0]), -0.3, 0.5)), np.where(arm, 0, step(t, 0.76, 0.90)))


def tuft_tex(p, n, a):
    t, turn_ = a[:, 0], np.arctan2(a[:, 2], a[:, 1])
    hair = mix(INNER * 0.70, INNER * 1.04, step(np.cos(turn_ * 14 + 2 * np.sin(t * 5)), -0.5, 0.2))
    hair = mix(hair, INNER * 0.62, 1 - step(t, 0.45, 0.75))
    return mix(mix(skin_tone(back(p), n, 0), BODY * 0.6, 0 * t), hair, step(t, 0.40, 0.62))


def bristle_tex(p, n, a):
    return mix(INNER * 0.70, (INNER * 0.4 + hexa("FFEBC0") * 0.6), step(a[:, 0], 0.05, 0.60))


def stalk_tex(p, n, a):
    t = a[:, 0]
    k = np.cos(t * 20 * math.pi)
    c = mix(skin_tone(back(p), n, 0), hexa("B97A5E"), step(-k, 0.3, 0.6) * 0.6)
    return mix(c, BODY * 0.52, step(k, 0.35, 0.95) * 0.7)


def blink_tex(p, n, a):
    """The lid: skin of the shell around the eye, a dark line where it closes and a soft fold above it."""
    row = a[:, 0]
    c = mix(BODY * 0.78, hexa("B5765B"), step(n[:, 2], -0.7, 0.8))
    c = mix(c, c * 0.80, 1 - step(row, 3.2, 3.5))  # below the line: the lower lid
    c = mix(c, c * 0.84, np.exp(-(((row - 5.6) / 0.5) ** 2)))
    return mix(c, BODY * 0.36, np.maximum(line(row - 3.45, 0.20), 1 - step(row, 0.9, 1.6)))


def lid_tex(p, n, a):
    """Smooth, one soft change of tone, only the lip is dark."""
    return mix(BODY * 0.55, mix(BODY * 0.78, hexa("B5765B"), step(n[:, 2], -0.7, 0.8)), step(a[:, 0], 0.9, 1.9))


# Poses -------------------------------------------------------------------------------------------------------------------------


def chain(world, goal, names, rest, new):
    """Hard limbs laid through new joint positions. rest/new = the joints and the end of the last limb."""
    for j, name in enumerate(names):
        world[name] = between(rest[j + 1] - rest[j], new[j + 1] - new[j])
        goal[name] = new[j]


def knee_of(hip, foot, rest):
    """Knee for a new foot, bent the same way as at rest."""
    l1, l2 = np.linalg.norm(rest[1] - rest[0]), np.linalg.norm(rest[3] - rest[1])
    way = foot - hip
    far = min(np.linalg.norm(way), (l1 + l2) * 0.999)
    way = unit(way)
    pole = unit((rest[1] - rest[0]) - way * ((rest[1] - rest[0]) @ way))
    c = (l1 * l1 + far * far - l2 * l2) / (2 * l1 * far)
    return hip + way * l1 * c + pole * l1 * math.sqrt(max(1 - c * c, 0))


ROOT = V(0, 0.62, -0.05)
STANCE = {"curious": (turned((1, 0, 0), 7) @ turned((0, 0, 1), -3), V(0, 0.27, 0.07)), "shy": (turned((0, 1, 0), 24), V(0, -0.22, -0.05))}



def poses(rig):
    table, moves = {}, {}
    for pose in ("rest", "curious", "shy", "step"):
        world, goal, local = {"body": np.eye(3)}, {}, {}
        world["shell"] = upper(OPEN[pose], {"shy": 0}.get(pose, 5)) @ upper(BUILT).T
        if pose == "shy":
            goal["pearl"] = low_at(0, -0.11, 0.86)
        for e, s in SIDES:
            p0, el, w = ARMS[e]
            end = w + reach_of(e) * 0.18
            names = [f"arm_{e}", f"forearm_{e}", f"brush_{e}"]
            if pose == "curious":  # it shows its pearl: one hand glides up over it
                slide = turned((0, 0, 1), 34 if s > 0 else 9)
                new_w = PEARL_AT + slide @ (w - PEARL_AT)  # the hand glides round the pearl, every hair stays on it
                chain(world, goal, names, [p0, el, w, end], [p0, knee_of(p0, new_w, (p0, el, None, w)), new_w, new_w + unit(PEARL_AT - new_w) * 0.18])
                goal = {n: q for n, q in goal.items() if n not in names}
            if pose == "shy":  # everything lies between the shells
                one, two = np.linalg.norm(el - p0), np.linalg.norm(w - el)
                spots = [low_at(s * 0.45, -0.10, 0.19)]
                for far, way in ((one, V(s * 0.42, 0.02, 0.50)), (two, V(-s * 0.46, 0.02, 0.38)), (0.18, V(-s * 0.5, 0.02, 0.4))):
                    spots.append(spots[-1] + LOWER @ unit(way) * far)
                chain(world, goal, names, [p0, el, w, end], spots)
            new = {"curious": stalk_up, "shy": stalk_in}.get(pose)
            if new:
                old, new = STALKS[e], new(s)
                chain(world, goal, [f"stalk_{e}", f"bend_{e}", f"eye_{e}"], [on_stalk(old, q) for q in (0, *JOINTS, 1)], [on_stalk(new, q) for q in (0, *JOINTS, 1)])
                world[f"bead_{e}"], goal[f"bead_{e}"] = np.eye(3), new[-1] + V(0, 0.015, 0)
        turn, lift = STANCE.get(pose, (np.eye(3), V(0, 0, 0)))
        if pose in STANCE:  # the body rises or ducks, the feet stay where they are
            for name, rest in LEGS.items():
                foot = rest[3] + (V(-0.20, 0.66, 0.42) if (pose, name) == ("curious", "front_r") else V(0, 0, 0))
                if pose == "shy":  # it turns aside with small steps and spreads its feet
                    foot = turned((0, 1, 0), 16) @ (foot * V(1.06, 1, 1.06))
                foot = turn.T @ (foot - ROOT - lift) + ROOT
                knee = knee_of(rest[0], foot, rest)
                world[f"leg_{name}"] = between(rest[1] - rest[0], knee - rest[0])
                world[f"shin_{name}"] = between(rest[3] - rest[1], foot - knee)
            for e, s in SIDES:  # the eyes stay level
                world[f"bead_{e}"] = turn.T @ turned((0, 1, 0), 24 if pose == "shy" else 0)
        if pose == "step":
            for name, rest in LEGS.items():
                lifted = name in ("front_l", "hind_r")
                foot = rest[3] + (V(0, 0.10, 0.16) if lifted else V(0, 0, -0.13))
                knee = knee_of(rest[0], foot, rest)
                world[f"leg_{name}"] = between(rest[1] - rest[0], knee - rest[0])
                world[f"shin_{name}"] = between(rest[3] - rest[1], foot - knee)
        table[pose] = sm.solve(rig, world, local)
        moves[pose] = shifts(rig, table[pose], goal)
        if pose in STANCE:
            table[pose]["body"] = sm.solve(rig, {"body": turn}, {})["body"]
    return table, moves


def shifts(rig, turns, goal):
    """Moves of the bones in `goal`, so that their joints get to the given places."""
    here = {n: q for n, _, q, _ in bones()}
    world, place, out = {}, {}, {}
    for i, name in enumerate(rig.names):
        up = rig.parent[i]
        own = m.turning(turns.get(name, (0, 0, 0)))
        if up < 0:
            world[name], place[name] = own, m.TURN @ rig.joint[i]
            continue
        over = rig.names[up]
        world[name] = world[over] @ own
        place[name] = place[over] + world[over] @ (m.TURN @ (rig.joint[i] - rig.joint[up]))
        if name in goal:
            want = m.TURN @ (rig.joint[i] + (at(goal[name]) - here[name]) * K)
            move = world[over].T @ (want - place[name])
            place[name] = want
            if np.abs(move).max() > 0.003:
                out[name] = [round(float(x), 3) + 0.0 for x in move]
    return out


BLINK = -104


def write_rig(folder, rig, total, size):
    old = json.loads((m.ROOT / f"world/rigs/{ID}.json").read_text())
    table, moves = poses(rig)
    old.update(
        height=HEIGHT, triangles=total, size=size,
        poses={name: {bone: [round(x, 1) + 0.0 for x in a] for bone, a in pose.items() if any(abs(x) > 0.05 for x in a)} for name, pose in table.items()},
        bones={n: {"parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": [round(float(x), 3) + 0.0 for x in m.TURN @ rig.joint[i]], "for": rig.why[i]} for i, n in enumerate(rig.names)},
        root_move={name: [round(float(x), 3) + 0.0 for x in m.TURN @ at(STANCE[name][1]) * K] if name in STANCE else [0, 0, 0] for name in table},
        moves={name: q for name, q in moves.items() if q}, blink={f"lid_{e}": [BLINK, 0, 0] for e, _ in SIDES},
    )
    (folder / f"{ID}_rig.json").write_text(json.dumps(old, indent=1))


def build(folder, size=1024, paint=True):
    k.reset()
    rig = m.Rig(bones())
    groups = {
        "upper": [shell(rig, -1, True, upper(BUILT), "shell", COLUMNS, INSIDE)], "lower": [shell(rig, 1, False, LOWER, "body", COLUMNS, (0.985, 0.90, 0.62, 0.004))], "barnacles": barnacles(rig),
        "mantle": [mantle(rig)], "trunk": [trunk(rig), *seam(rig)], "legs": legs(rig), "arms": arms(rig), "eyes": eye_stalks(rig),
    }
    hn.finish(folder, rig, groups, {"pearl": pearl(rig), "ribs": rib_light(rig)}, size, paint, ROOM, 0.45, 0.62, ID, HEIGHT, K, write_rig)


ROOM = {"upper": 1.0, "lower": 0.8, "trunk": 0.5, "mantle": 1.0, "legs": 1.0, "arms": 1.0, "eyes": 1.2, "barnacles": 1.0}


if __name__ == "__main__":
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    build(out, paint="form" not in words)
