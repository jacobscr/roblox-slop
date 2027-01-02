"""Hero piece Boldozy (uncommon), after docs/konzept-art/boldozy.png: shapes and paint from tools/concept/species/boldozy.py, see hero_port.py and hero_drawn.py (words).

An old armoured walker under a leaning stack of sinter layers: column legs, short folded neck, broad toothless head with turret eyes.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero_drawn as d
import hero_port as t
import kit as k
import meadow_animals_a as m
from hero_drawn import V, hexa, ink, lay, step, unit, world

A = np.array
ID = "boldozy"
mod, animal = t.drawing(ID)
SIZE = t.size_of(mod, animal)
SKIN = hexa("4A3E3B")  # a touch lighter than on the sheet, so that head and legs do not become one black patch under the overhang
H, T = V(0, 0.50, 1.50), ink.rot((1, 0, 0), 10)
head = lambda x, y, z: H + T @ V(x, y, z)
EYE = lambda s: (head(s * 0.325, 0.135, 0.10), T @ ink.look((s * 0.80, 0.34, 0.50)))
BODY, NECK = V(0, 1.15, -0.08), V(0, 1.02, 0.66)
LEGS = {"fl": (1, 0.62), "fr": (-1, 0.62), "hl": (1, -0.82), "hr": (-1, -0.82)}
JOINTS = {q: (V(s * 0.82, 1.06, z), V(s * 0.90, 0.56, z), V(s * 0.92, 0.17, z)) for q, (s, z) in LEGS.items()}
long = {"fl": "front_l", "fr": "front_r", "hl": "hind_l", "hr": "hind_r"}
BONES = [
    ("body", None, BODY, "shell and belly, all weight hangs here"),
    ("neck", "body", NECK, "short folded neck: out when curious, under the overhang when shy"),
    ("head", "neck", V(0, 0.60, 1.30), "nods, turns"),
    ("jaw", "head", head(0, -0.10, -0.02), "toothless lower jaw, chews"),
    ("lid_l", "head", EYE(1)[0], "left eye opens on its own"), ("lid_r", "head", EYE(-1)[0], "right eye opens on its own"),
    ("tail", "body", V(0, 1.00, -1.04), "short tail"),
]
for q, n in long.items():
    a, b, c = JOINTS[q]
    BONES += [(f"thigh_{n}", "body", a, "column leg, upper half"), (f"shank_{n}", f"thigh_{n}", b, "knee"), (f"foot_{n}", f"shank_{n}", c, "keeps the sole flat")]


def leg_share(s, i):
    n = long[("f" if i == 0 else "h") + ("l" if s > 0 else "r")]
    a, b, c = JOINTS[("f" if i == 0 else "h") + ("l" if s > 0 else "r")]
    return n, t.along([a, b, c, c - V(0, 0.17, 0)], [f"thigh_{n}", (0.50 / 1.07, f"shank_{n}"), (0.90 / 1.07, f"foot_{n}")], 0.10)


neck_line = t.along([V(0, 1.00, 0.50), V(0, 0.76, 1.10), V(0, 0.60, 1.32), V(0, 0.50, 1.50)], ["body", (0.17, "neck"), (0.80, "head")], 0.10)
skin_detail = lambda q: np.clip(step(q[:, 2], 1.25, 1.45) * 0.55, 0, 1)


def strata(c, P, ids):
    """Every layer of the shell has thin darker seams and a pale weathered upper edge."""
    e = np.clip((P.v - 0.28) / 0.38, 0, 1)
    side = (P.v > 0.28) & (P.v < 0.66)
    wave = e * 5.0 + 0.9 * ink.noise(P.p, (3, 1.5, 3), 31)
    c = lay(c, c * 0.72, (1 - step(np.abs(wave % 1 - 0.5), 0.05, 0.12)) * side * 0.55)
    c = lay(c, c * 1.18, step(e, 0.80, 0.86) * side * 0.6)
    return lay(c, c * 0.62, (1 - step(e, 0.0, 0.16)) * side * 0.7)


def lips(c, P, ids):
    """The pale lip of the drawing read as a smile in space: only a soft edge is left."""
    q = (P.p - H) @ T
    lip = (ids == animal.i("a")) & (q[:, 2] > 0.14) & (q[:, 1] < -0.02) & (q[:, 1] > -0.16)
    return np.where(lip[:, None], c * 0.25 + SKIN * 0.95, c)


def plan(name, label, number, kind, me):
    if label.startswith("slab"):
        i = int(label[4:])
        vs = [0, 0.16, 0.28, 0.37, 0.48, 0.60, 0.67, 0.84] if i == 0 else [0.19, 0.28, 0.37, 0.48, 0.60, 0.67, 0.84] if i < 4 else [0.19, 0.28, 0.40, 0.54, 0.67, 0.84, 1]
        return dict(share="body", us=23 if i < 4 else 20 if i < 5 else 17, vs=vs, sharp=34, more=strata, name="shell")
    if label.startswith("sp"):
        return dict(share="body", sharp=25, name="shell") if int(label[2:]) % 7 in (0, 2, 3, 5) else None
    if name == "belly":
        return dict(share="body", tri=170, cell=0.06, even=True, room=0.5)
    if name == "head":
        return dict(share=neck_line, tri=860, cell=0.024, even=True, damp=0.8, detail=skin_detail, room=1.7, more=lips)
    if name == "jaw":
        return dict(share="jaw", tri=230, cell=0.02, even=True, room=1.4)
    if name.startswith("cone"):
        return dict(share="head", us=15, vs=[0, 0.3, 0.6, 0.85, 1], sharp=60, room=1.5)
    if label.startswith("leg"):
        s, i = (-1, int(label[5:])) if label[3] == "-" else (1, int(label[4:]))
        return dict(share=leg_share(s, i)[1], tri=230, cell=0.035, damp=0.9, room=0.95, name="legs")
    if label.startswith("nail"):
        s, i = (-1, int(label[6])) if label[4] == "-" else (1, int(label[5]))
        return dict(share="foot_" + leg_share(s, i)[0], m=5, sharp=70, room=1.3, name="nails")
    if name == "tail":
        return dict(share="tail", n=5, m=7, sharp=70)
    return None  # the drawn eyeballs: built anew with pupil and lids


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, tuple(world(at)), why) for n, up, at, why in BONES])
    parts = t.port(rig, animal, plan, {"skin": SKIN})
    for s, n in ((1, "l"), (-1, "r")):
        c, R = EYE(s)
        parts += t.eyes(rig, "head", c, 0.112, R, hexa("F0B54A"), (42, 15), f"lid_{n}", SKIN * 1.15, SKIN * 0.6, start=34, lower=-56, sides=12, bulge=1.13)
    t.finish(ID, folder, rig, parts, None, SIZE, paint)


# Poses -----------------------------------------------------------------------------------------------------------------------------


def stand(body=(0, 0, 0), drop=0.0, goals=None):
    """Legs planted under a turned and lowered trunk. goals = {leg: shift of the ankle}"""
    R, out, goals = d.turned(body), {"body": list(body)}, goals or {}
    for q, n in long.items():
        a, b, c = JOINTS[q]
        out.update(d.planted([f"{x}_{n}" for x in ("thigh", "shank", "foot")], JOINTS[q], c + V(*goals.get(q, (0, 0, 0))), V(0.15 * LEGS[q][0], 0, 1 if q[0] == "f" else -1), R, (0, -drop, 0), BODY))
    return out


lids = lambda l, r: {**t.close(*EYE(1), l, "lid_l"), **t.close(*EYE(-1), r, "lid_r")}
DROP = 0.80
POSES = {
    "rest": {"neck": [0, 4, 0], "head": [0, 6, 2], "tail": [-22, 34, 0], **lids(4, 22)},
    "curious": {**stand((7, 0, -3), 0.0, {"fl": (0.03, 0.10, 0.30)}), "neck": [30, -10, 0], "head": [2, -14, 17], "jaw": [-7, 0, 0], "tail": [-62, 30, 0], **lids(-16, 2)},
    "shy": {**stand((0, 0, 0), DROP, {"fl": (0.02, 0, 0.30), "fr": (-0.02, 0, 0.30), "hl": (0.02, 0, -0.26), "hr": (-0.02, 0, -0.26)}), "neck": [36, 0, 0], "head": [-29, 20, 0], "tail": [-58, 40, 0], **lids(34, 46)},
    "step": {**stand((0, 2, 3), 0.03, {"fr": (0, 0.13, 0.32), "hl": (0, 0, -0.14), "fl": (0, 0, -0.12)}), "neck": [-3, -5, 0], "head": [4, -4, -3], "tail": [-22, -36, 0], **lids(6, 14)},
}
MOVES = {"curious": {"neck": [0, 0.02, -0.14]}, "shy": {"body": [0, -DROP * SIZE, 0], "neck": [0, 0.06, 0.52]}, "step": {"body": [0, -0.03 * SIZE, 0]}}


def rig_of(folder):
    feet = [f"foot_{n}" for n in long.values()]
    t.write(ID, folder, BONES, POSES, MOVES, lids(82, 82), feet, on={"curious": feet[1:], "step": [feet[0], *feet[2:]], "shy": feet}, extra={"drawn": {}})


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 1.05, 0.2), 2.45, (0, 0.5, 1.4, 0.75, 30, 8))
