"""Hero piece Mirajoo (legendary, seen only in golden light), after docs/konzept-art/mirajoo.png: shapes and paint from tools/concept/species/mirajoo.py,
see hero_port.py and hero_drawn.py (words).

A tall narrow hoofed animal of the dunes: long neck, thin banded legs, mirror scales on the back, two ringed horns with a sail of glassy scales each.
Glow mesh: the glassy scales of the two sails (both sides). Departs from the drawing: eyes a third larger, so that they read from 10 studs.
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
ID = "mirajoo"
mod, animal = t.drawing(ID)
SIZE = t.size_of(mod, animal)
GLOW = hexa("BFF3EA")
N = [V(0, 2.20, 0.74), V(0, 2.58, 0.98), V(0, 2.90, 1.04), V(0, 3.08, 1.12)]
H, T = V(0.02, 3.14, 1.22), ink.rot((0, 1, 0), 20) @ ink.rot((1, 0, 0), 14)
head = lambda x, y, z: H + T @ V(x, y, z)
EYE = lambda s: (head(s * 0.098, 0.020, 0.105), T @ ink.look((s * 0.93, 0.08, 0.36)))
HORN = lambda s: [head(*q) for q in (V(s * 0.070, 0.105, -0.045), V(s * 0.25, 0.36, -0.15), V(s * 0.51, 0.55, -0.50), V(s * 0.72, 0.56, -0.98), V(s * 0.83, 0.40, -1.46), V(s * 0.87, 0.20, -1.76))]
TAIL = [V(0, 2.24, -1.16), V(-0.102, 2.20, -1.42), V(-0.272, 1.92, -1.66), V(-0.51, 1.52, -1.72)]
BODY, MID = V(0, 2.12, -0.10), V(0, 2.74, 1.01)
LEGS = {}
for p in animal.parts:
    if p["label"].startswith("leg") and p["mesh"].recipe[0] == "blob":
        c = t.cones(p["mesh"].recipe[1]["blob"], 0, 4)
        LEGS[("hind" if p["label"][-1] == "1" else "front") + ("_r" if "-" in p["label"] else "_l")] = [q[0] for q in c] + [c[-1][2]]
BONES = [
    ("body", None, BODY, "trunk, carried high"),
    ("neck_1", "body", N[0], "neck, lower joint: sinks slowly when curious"), ("neck_2", "neck_1", MID, "neck, upper joint"), ("head", "neck_2", N[3], "nods, turns"),
    ("lid_l", "head", EYE(1)[0], "blink"), ("lid_r", "head", EYE(-1)[0], "blink"),
    ("ear_l", "head", head(0.085, 0.045, -0.105), "ear"), ("ear_r", "head", head(-0.085, 0.045, -0.105), "ear"),
    ("horn_l", "head", HORN(1)[0], "horn with sail: swings after every step, folds back when shy"), ("sail_l", "horn_l", HORN(1)[2], "rear half of the sail"),
    ("horn_r", "head", HORN(-1)[0], "horn with sail: swings after every step, folds back when shy"), ("sail_r", "horn_r", HORN(-1)[2], "rear half of the sail"),
    ("tail_1", "body", TAIL[0], "tail"), ("tail_2", "tail_1", TAIL[2], "flag of the tail"),
]
for n, j in LEGS.items():
    BONES += [(f"thigh_{n}", "body", j[0], "upper leg"), (f"shank_{n}", f"thigh_{n}", j[2], "knee or hock"), (f"foot_{n}", f"shank_{n}", j[3], "fetlock and hoof")]


def line(poly, *bones):
    """bones = first, (number of the point, name), ..."""
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A(poly), axis=0), axis=1))])
    return lambda soft: t.along(poly, [bones[0]] + [(s_[i] / s_[-1], n) for i, n in bones[1:]], soft)


neck = line([V(0, 2.05, 0.50), N[0], N[1], MID, N[2], N[3], head(0, 0, 0.1), head(0, -0.08, 0.5)], "body", (1, "neck_1"), (3, "neck_2"), (5, "head"))(0.20)
horn = {s: line(HORN(s), f"horn_{n}", (2, f"sail_{n}"))(0.25) for s, n in ((1, "l"), (-1, "r"))}
tail = line(TAIL, "tail_1", (2, "tail_2"))(0.12)
leg = {n: line(j, f"thigh_{n}", (2, f"shank_{n}"), (3, f"foot_{n}"))(0.07) for n, j in LEGS.items()}
U0, U1, NR = 0.14, 0.97, 6
US = np.linspace(0, 1, NR * 4 + 1)


def fur(c, P, ids):
    """Short coat: fine strokes, a warm shadow under the belly line."""
    flat = ids == animal.i("fur")
    strokes = ink.noise(P.p, (26, 9, 9), 3) - 0.5
    return lay(c, c * (0.86, 0.80, 0.74), step(strokes, 0.16, 0.24) * flat * 0.40)


def glassy(c, P, ids):
    """Bed of the sail: teal joints, lighter to the rim."""
    bed = hexa("4A9A9C")
    c = np.where((ids == animal.i("glow"))[:, None] | (ids == animal.i("shine"))[:, None], bed * 1.25 + 0.05, c)
    return lay(c, c * 0.72, (1 - step(P.v, 0.02, 0.22)) * 0.5)


def plan(name, label, number, kind, me):
    s = -1 if "-" in label else 1
    side = "l" if s > 0 else "r"
    if name in ("trunk", "neck"):
        return None  # one skin: hide()
    if label.startswith("ear"):
        return dict(share=f"ear_{side}", n=8, m=8, sharp=75, name="ear", room=1.3)
    if label.startswith("horn"):
        return dict(share=horn[s], n=46, m=7, sharp=70, name="horn")
    if label.startswith("sl"):
        return dict(share=horn[s], us=US, vs=[0, 0.16, 0.36, 0.56, 0.78, 1], thick=0.018, sharp=75, name="sail", more=glassy, low=0.04)
    if label.startswith("sp") and name.startswith("sail"):
        return dict(share=horn[s], n=4, m=5, fat=1.7, sharp=80, name="spar")
    if label.startswith("cr"):
        return dict(share=neck, n=[0, 0.5, 1], sharp=30, name="crest")
    if name == "scales":
        return dict(share=neck, n=[0, 0.5, 1], sharp=30, name="scale", room=1.1)
    if label.startswith("toe"):
        n = ("hind" if label.replace("-", "")[4] == "1" else "front") + ("_r" if label[3] == "-" else "_l")
        return dict(share=f"foot_{n}", n=4, m=6, sharp=70, name="hoof", room=1.2)
    if label.startswith("spur"):
        n = ("hind" if label[-1] == "1" else "front") + "_" + side
        return dict(share=leg[n], n=[0, 0.5, 1], sharp=30, name="spur")
    if name == "tail":
        return dict(share=tail, n=12, m=7, sharp=80) if label == "None" or label == "tail" else dict(share="tail_2", n=[0, 0.5, 1], sharp=30)
    return None


def hide(rig):
    """Trunk, neck, head and the tops of the legs as one skin: no seam at the chest and no doll joints at shoulder and haunch."""
    part = {p["name"]: p for p in animal.parts if p["mesh"].recipe[0] == "blob"}
    trunk, throat = part["trunk"]["mesh"].recipe[1]["blob"], part["neck"]["mesh"].recipe[1]["blob"]
    tops = ink.Blob(0.06)
    for n, j in LEGS.items():
        tops.cone(j[0], 0.19 if n[0] == "h" else 0.150, j[0] + (j[1] - j[0]) * 0.95, 0.118 if n[0] == "h" else 0.104, k=0.06)
        if n[0] == "h":
            tops.ell(j[0] + V(0, -0.08, -0.06), (0.15, 0.30, 0.26), k=0.10)

    def melt(a, b, soft):
        w = np.clip(0.5 + 0.5 * (a - b) / soft, 0, 1)
        return a * (1 - w) + b * w - soft * w * (1 - w)
    field = lambda q: melt(melt(trunk.d(q), throat.d(q), 0.16), tops.d(q), 0.12)
    bands = {n: next(p["paint"] for p in animal.parts if p["label"] == f"leg1{i}" and p["mesh"].recipe[0] == "blob") for i, n in enumerate(("front", "hind"))}

    def paint(P):
        out = A(part["trunk"]["paint"](P))
        up = (throat.d(P.p) < trunk.d(P.p)) & (P.p[:, 2] > 0.3)
        out = np.where(up, A(part["neck"]["paint"](P)), out)
        for n, z in (("front", 1), ("hind", -1)):
            low = (tops.d(P.p) < trunk.d(P.p)) & (P.p[:, 2] * z > 0) & (P.p[:, 1] < 1.90) & ~up
            out = np.where(low, A(bands[n](P)), out)
        return out

    def share(q):
        out = neck(q)
        for n, j in LEGS.items():
            s = 1 if n[-1] == "l" else -1
            way = unit(j[1] - j[0])
            go = step((q - j[0]) @ way, 0.0, 0.34) * step(q[:, 0] * s, 0.02, 0.12) * (1 - step(np.linalg.norm(q - j[0] - ((q - j[0]) @ way)[:, None] * way, axis=1), 0.22, 0.34))
            out = {key: v * (1 - go) for key, v in out.items()}
            out[f"thigh_{n}"] = go
        return out
    near = lambda q: step(-np.linalg.norm(q - H - T @ V(0, -0.02, 0.18), axis=1), -0.50, -0.34) * 0.66
    lower = lambda q: (1 - step(q[:, 1], 1.70, 1.85)) * 0.35
    out = d.skinned(rig, field, 3500, t.painter(animal, paint, {}, more=fur), ((-0.55, 1.40, -1.40), (0.55, 3.45, 1.95)), lambda q: np.maximum(near(q), lower(q)), cell=0.02, even=False,
                    room=lambda q: np.where(q[:, 1] > 2.95, 2.3, 1.0), weigh=share)
    out["a"], out["name"] = np.zeros((len(out["v"]), 5)), "hide"
    return [out]


def legs(rig):
    """Lofts along the joints of the drawing: a melted skin loses the thin cannon bones."""
    out = []
    for p in animal.parts:
        if not (p["label"].startswith("leg") and p["mesh"].recipe[0] == "blob"):
            continue
        hind, n = p["label"][-1] == "1", ("hind" if p["label"][-1] == "1" else "front") + ("_r" if "-" in p["label"] else "_l")
        a, b, c, e, f = LEGS[n]
        go = lambda x, y, w: x + (y - x) * w
        pts = [a + V(0, 0.10, 0), a - V(0, 0.08, 0.06 if hind else 0), go(a, b, 0.60), b, go(b, c, 0.5), go(b, c, 0.88), c + V(0, 0.0, -0.012 if hind else 0.008), go(c, e, 0.13), go(c, e, 0.5), go(c, e, 0.90), e, f]
        rx = [0.06, 0.110, 0.105, 0.098, 0.074, 0.058, 0.066, 0.050, 0.039, 0.031, 0.039, 0.034] if hind else [0.06, 0.095, 0.092, 0.088, 0.071, 0.058, 0.066, 0.050, 0.039, 0.030, 0.039, 0.034]
        ry = [0.06, 0.130, 0.118, 0.108, 0.082, 0.064, 0.074, 0.054, 0.041, 0.032, 0.041, 0.036] if hind else [0.06, 0.100, 0.095, 0.090, 0.073, 0.060, 0.072, 0.052, 0.040, 0.030, 0.041, 0.036]
        v, faces, at = t.grid_loft({"pts": pts, "rx": rx, "ry": ry, "up": (0, 0, 1)}, (), 25, 10)
        out.append(t.mesh(rig, leg[n], v, faces, np.column_stack([at, np.zeros((len(at), 3))]), t.painter(animal, p["paint"], {}, more=fur), sharp=80, name="leg", room=1.1))
    return out


def tiles(rig, s):
    """The glassy scales: long tiles in rows, every row shifted by half a tile, on both sides of the sail."""
    me = next(p["mesh"] for p in animal.parts if p["label"] == f"sl{s}")
    fn, out = me.recipe[1]["fn"], []

    def depth(x):
        q = np.clip(x, 0, 1)
        return 0.60 * np.sin(np.pi * q**0.80) ** 0.60 * (1 - 0.30 * q) * (1 - 0.10 * np.abs(np.sin(np.pi * q * NR)) ** 0.8) + 0.012

    place = lambda u, v: fn(A([u], float), A([v], float))[0]
    for r in range(8):
        for c in range(0, 24):
            low, high = (c - 0.5 * (r % 2) + 0.07) / 22, (c - 0.5 * (r % 2) + 0.93) / 22
            low, high = max(low, 0.012), min(high, 0.988)
            dice = float(mod._h_arr(np.float64(c), np.float64(r)))
            if high - low < 0.012 or dice < 0.10:
                continue
            ring = []
            for u, w in ((low, 0.10), (high, 0.10), (high, 0.74), ((low + high) / 2, 0.90), (low, 0.74)):  # the lower edge is pointed like a shingle
                ring.append((u, max((r + w) * 0.085 / depth(u), 0.05)))
            if min(q[1] for q in ring[2:]) > 1.04 or ring[0][1] > 0.90 or ring[1][1] > 0.90:
                continue
            ring = [(u, min(v, 0.965)) for u, v in ring]
            points = A([place(u, v) for u, v in ring])
            n = unit(np.cross(points[1] - points[0], points[4] - points[0]))
            colour = np.clip(GLOW * 1.05 + 0.02, 0, 1) if dice > 0.86 else GLOW * (0.90 + 0.10 * ((dice * 7) % 1)) * (1, 1, 1)
            for way in (1, -1):
                p = t.glowing(rig, horn[s], points + n * way * 0.0165, [tuple(range(5))], colour)
                if p["n"].mean(axis=0) @ world(n * way) < 0:
                    p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
                out.append(p)
    return out


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, tuple(world(q)), why) for n, up, q, why in BONES])
    parts = t.port(rig, animal, plan) + hide(rig) + legs(rig)
    for s, n in ((1, "l"), (-1, "r")):
        c, R = EYE(s)
        parts += t.eyes(rig, "head", c, 0.053, R, hexa("57B0B0"), (44, 17), f"lid_{n}", hexa("C9AE86"), hexa("4A3328"), start=40, lower=-58, sides=14, bulge=1.14)
    t.finish(ID, folder, rig, parts, tiles(rig, 1) + tiles(rig, -1), SIZE, paint)


# Poses -----------------------------------------------------------------------------------------------------------------------------


def pose(turns, moves=None, lift=None):
    """Hooves stand under the turned and lowered trunk; knees go forward, hocks back."""
    out, moves, lift = dict(turns), moves or {}, lift or {}
    R, shift = t.carry(BONES, turns, moves, SIZE, "body")
    for n, j in LEGS.items():
        out.update(d.planted([f"{q}_{n}" for q in ("thigh", "shank", "foot")], (j[0], j[2], j[3]), j[3] + V(*lift.get(n, (0, 0, 0))), V(0, 0, 1 if n[0] == "f" else -1), R, shift))
    return out


def sails(out, ahead, rear=(0, 0)):
    """out = opened sideways, ahead = tipped forward (- = laid back), rear = the same for the rear half"""
    made = {}
    for n, s in (("l", 1), ("r", -1)):
        made[f"horn_{n}"] = d.turns(ink.rot((0, 0, 1), -out * s) @ ink.rot((1, 0, 0), ahead))
        made[f"sail_{n}"] = d.turns(ink.rot((0, 1, 0), rear[0] * s) @ ink.rot((1, 0, 0), rear[1]))
    return made


lids = lambda a: {**t.close(*EYE(1), a, "lid_l"), **t.close(*EYE(-1), a, "lid_r")}
DROP = 0.62
MOVES = {"shy": {"body": [0, -DROP * SIZE, 0]}}
POSES = {
    "rest": {"neck_1": [0, 0, 0], "head": [0, 4, 0], "ear_r": [0, 10, 0], **lids(4)},
    "curious": pose({"body": [-3, 0, 0], "neck_1": [-27, 6, 0], "neck_2": [-9, 4, 0], "head": [31, -4, 15], **sails(20, 17, (-14, 8)), "ear_l": [0, -18, 8], "ear_r": [0, 18, -8], "tail_1": [-22, 0, 0], "tail_2": [-16, 0, 0], **lids(-10)},
                    lift={"front_l": (0, 0.30, 0.26)}),
    "shy": pose({"body": [4, 0, 0], "neck_1": [-36, -14, 0], "neck_2": [26, -12, 0], "head": [-10, -22, 0], **sails(-20, -24, (16, -10)), "ear_l": [0, 34, -14], "ear_r": [0, -34, 14], "tail_1": [24, -30, 0], "tail_2": [18, 0, 0], **lids(28)},
                MOVES["shy"], {"front_l": (0, 0, -0.08), "front_r": (0, 0, 0.10), "hind_l": (0, 0, 0.20), "hind_r": (0, 0, 0.30)}),
    "step": pose({"body": [1, 0, 2], "neck_1": [-7, 0, 0], "neck_2": [4, 0, 0], "head": [5, -6, 0], **sails(3, -7, (6, -5)), "tail_1": [-6, 16, 0], "tail_2": [0, 14, 0], **lids(4)},
                 lift={"front_r": (0, 0.24, 0.40), "hind_l": (0, 0.14, 0.34), "front_l": (0, 0, -0.22), "hind_r": (0, 0, -0.14)}),
}


def rig_of(folder):
    feet = {n: f"foot_{n}" for n in LEGS}
    t.write(ID, folder, BONES, POSES, MOVES, lids(92), list(feet.values()), extra={"drawn": {}},
            on={"curious": [v for n, v in feet.items() if n != "front_l"], "step": [feet["front_l"], feet["hind_r"]]}, notes="Seen only in golden light. The sails (horn_l, horn_r) swing after every step.")


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 1.75, -0.2), 2.55, (0.1, 3.1, 1.3, 0.55, 48, 8))
