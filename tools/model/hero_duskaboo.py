"""Hero piece Duskaboo (epic, only at night), after docs/konzept-art/duskaboo.png: shapes and paint from tools/concept/species/duskaboo.py, see hero_port.py and hero_drawn.py (words).

An upright cloak flier on two gripping feet. The cloak grows round the neck, two finger struts per side; inside two eye spots of light cells.
Glow mesh: the light cells and the narrow ring of each eye. The cone of the shy mood is fitted to the wrapped cloak of the drawing (place(f = 1)).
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
ID = "duskaboo"
mod, animal = t.drawing(ID)
SIZE = t.size_of(mod, animal)
GLOW, AMBER = hexa("FFC46E"), hexa("E8A24E")
HD, T = V(0, 2.07, 0.14), ink.rot((1, 0, 0), 8)
head = lambda x, y, z: HD + T @ V(x, y, z)
EYE = lambda s: (head(s * 0.105, 0.030, 0.150), T @ ink.look((s * 0.30, 0.02, 0.95)))
SH, EL, WR, TA, TB, HEM0, HEM1 = (0.22, 1.70), (0.80, 1.80), (1.36, 1.90), (2.36, 1.71), (2.06, 0.64), (0.20, 0.50), (1.19, 0.23)
ENDS = {1: (122, 100, 36, 36, 84), -1: (116, 104, 96, 96, 90)}
LAYER = {1: 0.0, -1: 0.04}
at = lambda q, s, f=0.0, off=0.0: mod.place(q[0], q[1], s, f, ENDS[s], LAYER[s], off)
LEG = lambda s: (V(s * 0.12, 0.72, 0.02), V(s * 0.21, 0.42, 0.16), V(s * 0.19, 0.13, 0.02))
ears = {p["label"]: p["mesh"].recipe[1]["pts"][0] for p in animal.parts if p["label"].startswith("ear")}
BODY = V(0, 1.10, 0.04)
BONES = [
    ("body", None, BODY, "upright trunk"),
    ("head", "body", V(0, 1.90, 0.09), "nods, turns"),
    ("lid_l", "head", EYE(1)[0], "blink"), ("lid_r", "head", EYE(-1)[0], "blink"),
    ("ear_l", "head", ears["ear1"], "turns on its own to a sound"), ("ear_r", "head", ears["ear-1"], "turns on its own to a sound"),
]
for side, s in (("l", 1), ("r", -1)):
    a, b, c = LEG(s)
    BONES += [(f"arm_{side}", "body", at(SH, s), "shoulder of the cloak"), (f"fore_{side}", f"arm_{side}", at(EL, s), "elbow"),
              (f"finger_a_{side}", f"fore_{side}", at(WR, s), "long upper finger strut"), (f"finger_b_{side}", f"fore_{side}", at(WR, s), "long lower finger strut"),
              (f"hem_{side}", "body", at(HEM0, s), "thin spur from the flank, lower hem"),
              (f"thigh_{side}", "body", a, "leg"), (f"shank_{side}", f"thigh_{side}", b, "knee"), (f"foot_{side}", f"shank_{side}", c, "gripping foot")]


def cloak_share(side):
    """Weights from the place (x, y) on the flat, open cloak: the nearer a strut, the more it carries."""
    lines = {"body": ((0, 1.95), (0, 0.10), 0.16), f"arm_{side}": (SH, EL, 0), f"fore_{side}": (EL, WR, 0), f"finger_a_{side}": (WR, TA, 0), f"finger_b_{side}": (WR, TB, 0), f"hem_{side}": (HEM0, HEM1, 0)}

    def f(q):
        out = {}
        for n, (a, b, wide) in lines.items():
            a, b = A(a, float), A(b, float)
            x = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            far = np.maximum(np.linalg.norm(q - a - x[:, None] * (b - a), axis=1) - wide, 0)
            out[n] = 1 / (far + 0.05) ** 2.6
        total = sum(out.values())
        return {n: w / total for n, w in out.items()}
    return f


def flat_xy(u, v):
    al = 56 + 124 * u
    r = mod.reach(al) * v
    return np.stack([mod.C0[0] + r * np.sin(np.radians(al)), mod.C0[1] + r * np.cos(np.radians(al))], axis=-1)


def cloak_paint(paint, s):
    sign = dict(zip(paint.__code__.co_freevars, (c.cell_contents for c in paint.__closure__)))["sign"]

    def f(P):
        q = flat_xy(P.u, P.v)
        P.rest = np.column_stack([q[:, 0] * s, q[:, 1], np.zeros(len(q))])
        inner = P.n[:, 2] > 0
        P.back = inner if sign < 0 else ~inner
        return paint(P)
    return f


def cells_off(c, P, ids):
    """The light cells themselves are the glow mesh: dark bed under them, their light on the skin around."""
    dark = hexa("2B2034")
    c = np.where((ids == animal.i("glow"))[:, None], dark * 1.15, c)
    inner = P.n[:, 2] > 0
    far = np.linalg.norm(np.abs(P.rest[:, :2]) - mod.SPOT, axis=1)
    c = lay(c, c * 0.5 + AMBER * 0.42, inner * (1 - step(far, 0.44, 0.78)) * step(far, 0.40, 0.50) * 0.55)
    return lay(c, c * 0.5 + AMBER * 0.30, inner * (1 - step(far, 0.36, 0.40)) * 0.55)


def limb_share(s, side):
    a, b, c = LEG(s)
    whole = np.linalg.norm(b - a) + np.linalg.norm(c - b) + 0.13
    w = t.along([a, b, c, c - V(0, 0.13, 0)], [f"thigh_{side}", (np.linalg.norm(b - a) / whole, f"shank_{side}"), (1 - 0.13 / whole, f"foot_{side}")], 0.05)
    return w


trunk = t.along([V(0, 1.0, 0.04), V(0, 1.90, 0.09), HD], ["body", (0.84, "head")], 0.08)
AL = np.concatenate([np.linspace(a[0], b[0], 7)[:-1] for a, b in zip(mod.TIPS, mod.TIPS[1:])] + [[mod.TIPS[-1][0]]])


def plan(name, label, number, kind, me):
    s = -1 if "-" in label else 1
    side = "l" if s > 0 else "r"
    if kind == "lid" or label.startswith("eye") or kind == "ball":
        if label[0] == "j":
            return dict(share=f"{'arm' if '0.8' in label else 'fore'}_{side}", m=7, sharp=80, name="joint")
        return None
    if name == "body" and kind == "blob":
        return dict(share=trunk, tri=1000, cell=0.024, even=True, detail=lambda q: step(q[:, 1], 1.80, 1.95) * 0.55, room=lambda q: np.where(q[:, 1] > 1.85, 1.9, 0.9))
    if label.startswith("ear"):
        return dict(share=f"ear_{side}", n=[0, 0.14, 0.3, 0.45, 0.56, 0.62, 0.68, 0.82, 0.93, 1], m=10, sharp=75, name="ear", room=1.3)
    if label.startswith("tr"):
        return dict(share=f"ear_{side}", n=3, m=6, sharp=75, name="ear")
    if name == "body":
        row = 0 if number < 47 else 1 if number < 157 else 2
        i = number - (3, 47, 157)[row]
        if me.recipe[1]["pts"][0][2] < 0.0 or (row == 0 and me.recipe[1]["pts"][0][2] > 0.14 and me.recipe[1]["pts"][0][1] > 1.72):  # under the cloak, or a beard at the throat
            return None
        return dict(share=trunk, n=[0, 0.5, 1], paint=lambda P: P.pick(P.full("out"), P.v > 0.82, "face"), fat=1.0 + 0.6 * (row == 1), sharp=30, name="tuft", room=0.9) if i < (44, 110, 0)[row] else None
    if label.startswith("cloak"):
        w = cloak_share(side)
        return dict(share=t.of_uv(lambda a: w(flat_xy(a[:, 0], a[:, 1]))), us=(AL - 56) / 124, vs=VS, thick=0.030, sharp=75, paint=cloak_paint(next(p["paint"] for p in animal.parts if p["label"] == label), s), more=cells_off, name="cloak", room=1.15)
    if label[:3] in ("arm", "fa1", "fb1", "fc1") or label in ("arm-1", "fa-1", "fb-1", "fc-1"):
        bone = {"fa": "finger_a", "fb": "finger_b", "fc": "hem"}.get(label[:2], "arm")
        share = f"{bone}_{side}" if bone != "arm" else t.along([at(SH, s), at(EL, s), at(WR, s)], [f"arm_{side}", (0.51, f"fore_{side}")], 0.09)
        return dict(share=share, n=10 if bone == "arm" else 8, m=6, sharp=80, name="strut")
    if label.startswith("th"):
        return dict(share=f"fore_{side}", n=4, m=6, sharp=80, name="claw")
    if label.startswith("leg"):
        return dict(share=limb_share(s, side), tri=230, ops=3, ground=True, cell=0.02, detail=lambda q: (1 - step(q[:, 1], 0.45, 0.60)) * 0.5, name="leg")
    if label.startswith("cl"):
        return dict(share=f"foot_{side}", n=[0, 0.5, 1], m=5, sharp=80, name="claw", room=1.2)
    return None


def spot_cells(rng):
    """Light cells of one eye spot in the plane of the cloak: core, ring of two rows, loose outer cells. Each = corners around its middle."""
    out = []
    for low, high, count, keep in ((0.0, 0.040, 1, 1), (0.050, 0.112, 8, 1), (0.216, 0.280, 17, 1), (0.290, 0.354, 21, 1), (0.402, 0.466, 27, 0.56)):
        turn = rng.uniform(0, 1)
        cut = (np.arange(count) + turn + rng.uniform(-0.20, 0.20, count)) / count * math.tau
        for i in range(count):
            if rng.random() > keep:
                continue
            a, b = cut[i], cut[(i + 1) % count] + (math.tau if i == count - 1 else 0)
            if count == 1:
                ring = [(high * math.cos(x), high * math.sin(x)) for x in np.arange(6) / 6 * math.tau]
            else:
                gap = 0.010 / ((low + high) / 2)
                a, b = a + gap, b - gap
                r = lambda q: q + rng.uniform(-0.006, 0.006)
                ring = [(r(low), a + (b - a) * 0.10), (r(low), b - (b - a) * 0.10), (r((low + high) / 2), b), (r(high), b - (b - a) * 0.16), (r(high), a + (b - a) * 0.20), (r((low + high) / 2), a)]
                ring = [(q * math.cos(x), q * math.sin(x)) for q, x in ring]
            out.append(mod.SPOT + A(ring))
    return out


def on_cloak(points, s, side, lift=0.027):
    """Points of the flat cloak on the coarse mesh itself (place and weights between its corners), so that the cells never dive through it."""
    us, vs = (AL - 56) / 124, A(VS, float)
    u, v = np.meshgrid(us, vs, indexing="ij")
    flat = flat_xy(u.ravel(), v.ravel())
    grid, w = at(flat.T, s), cloak_share(side)(flat)
    q = A(points) - mod.C0
    al = np.degrees(np.arctan2(q[:, 0], q[:, 1]))
    x, y = (al - 56) / 124, np.linalg.norm(q, axis=1) / mod.reach(al)
    i, j = np.clip(np.searchsorted(us, x) - 1, 0, len(us) - 2), np.clip(np.searchsorted(vs, y) - 1, 0, len(vs) - 2)
    a, b = (x - us[i]) / (us[i + 1] - us[i]), (y - vs[j]) / (vs[j + 1] - vs[j])
    corner = [i * len(vs) + j, (i + 1) * len(vs) + j, i * len(vs) + j + 1, (i + 1) * len(vs) + j + 1]
    part = [(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b]
    mix = lambda z: sum(p_.reshape(-1, *[1] * (z.ndim - 1)) * z[c] for p_, c in zip(part, corner))
    n = t.unit_rows(np.cross(grid[corner[1]] - grid[corner[2]], grid[corner[3]] - grid[corner[0]]))
    n *= np.where(n[:, 2] < 0, -1, 1)[:, None]
    return mix(grid) + n * lift, {name: mix(z) for name, z in w.items()}


VS = [0, 0.14, 0.32, 0.50, 0.68, 0.86, 1]


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, tuple(world(q)), why) for n, up, q, why in BONES])
    parts, shine = t.port(rig, animal, plan, {"out": hexa("4A3858"), "face": hexa("2B2136")}), []
    for p in animal.parts:
        if p["label"].startswith("leg"):
            parts += t.fingers(rig, animal, p["mesh"], 3, "foot_" + ("r" if "-" in p["label"] else "l"), "face", colours={"face": hexa("2B2136")}, name="toe")
    for s, n in ((1, "l"), (-1, "r")):
        c, R = EYE(s)
        parts += t.eyes(rig, "head", c, 0.074, R, hexa("B5782F"), (33, 33), f"lid_{n}", hexa("3A2C46"), hexa("1D1626"), start=44, lower=-58, wide=52, sides=14, bulge=1.15)
        out, x, y = R[:, 2], R[:, 0], R[:, 1]
        ring = [c + 0.074 * 1.014 * (out * math.cos(w) + (x * math.cos(a) + y * math.sin(a)) * math.sin(w)) for w in (math.radians(37), math.radians(49)) for a in np.arange(14) / 14 * math.tau]
        p = t.glowing(rig, "head", ring, [(i, (i + 1) % 14, 14 + (i + 1) % 14, 14 + i) for i in range(14)], AMBER)
        shine.append(p)
        for q in spot_cells(np.random.default_rng(7 + s)):
            points, w = on_cloak(q, s, n)
            p = t.glowing(rig, w, points, [tuple(range(len(q)))], GLOW)
            shine.append(p)
    for p in shine:
        if p["n"].mean(axis=0) @ world(V(0, 0, 1)) < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    t.finish(ID, folder, rig, parts, shine, SIZE, paint)


# Poses -----------------------------------------------------------------------------------------------------------------------------


CHAIN = (("arm", None, SH), ("fore", "arm", EL), ("finger_a", "fore", WR), ("finger_b", "fore", WR), ("hem", None, HEM0))


def spin(r):
    a = np.linalg.norm(r)
    return ink.rot(r / a, math.degrees(a)) if a > 1e-9 else np.eye(3)


def cone(side, s, start=None):
    """Turns of the struts (and the lift of the shoulder) that bring the open cloak nearest to the cone of the drawing. Every joint stays closed."""
    u, v = np.meshgrid((AL - 56) / 124, np.linspace(0.05, 1, 9), indexing="ij")
    q = flat_xy(u.ravel(), v.ravel())
    have, want, w = at(q.T, s), at(q.T, s, 1.0), cloak_share(side)(q)

    def reach_of(x):
        R, T_ = {None: np.eye(3)}, {None: np.zeros(3)}
        out = w["body"][:, None] * have
        for i, (n, up, j) in enumerate(CHAIN):
            j = at(j, s)
            own = spin(x[3 * i : 3 * i + 3])
            move = x[15:18] if n == "arm" else 0
            T_[n] = T_[up] + R[up] @ (j + move - own @ j)
            R[n] = R[up] @ own
            out = out + w[f"{n}_{side}"][:, None] * (have @ R[n].T + T_[n])
        return out

    def miss(x):
        now = reach_of(x)
        return np.concatenate([(now - want).ravel(), 14 * np.minimum(now[:, 1] - 0.10, 0), x[:15] * 0.25, x[15:] * 3.0])
    x = np.zeros(18)
    x[:3] = V(0, -0.9 * s, -0.9 * s)
    x = x if start is None else start
    e, soft = miss(x), 1.0
    for _ in range(150):
        J = np.stack([(miss(x + q_) - e) / 1e-5 for q_ in np.eye(18) * 1e-5], axis=1)
        go = np.linalg.solve(J.T @ J + soft * np.eye(18), -J.T @ e)
        new = miss(x + go)
        if new @ new < e @ e:
            x, e, soft = x + go, new, soft * 0.5
        else:
            soft *= 3
    print("BUILT cone", side, "mean distance to the drawing", round(float(np.linalg.norm(reach_of(x) - want, axis=1).mean()), 3), x.round(2))
    return x


CONE = {"l": cone("l", 1)}
CONE["r"] = cone("r", -1, CONE["l"] * ([1, -1, -1] * 5 + [-1, 1, 1]))


def wrapped(**f):
    """f = l, r: 0 open .. 1 cone, every joint a part of its way."""
    turns, moves = {}, {}
    for side in ("l", "r"):
        x = CONE[side] * f[side]
        if f[side]:
            turns.update({f"{n}_{side}": d.turns(spin(x[3 * i : 3 * i + 3])) for i, (n, _, _) in enumerate(CHAIN)})
            moves[f"arm_{side}"] = [round(float(y), 3) for y in x[15:] * t.FLIP * SIZE]
    return turns, moves


def pose(body, cloak, rest, goals=None):
    """Legs planted under a turned body."""
    turns, moves = wrapped(l=cloak[0], r=cloak[1])
    turns = {**turns, "body": list(body), **rest}
    R = d.turned(body)
    for side, s in (("l", 1), ("r", -1)):
        j = LEG(s)
        turns.update(d.planted([f"{q}_{side}" for q in ("thigh", "shank", "foot")], j, j[2] + V(*(goals or {}).get(side, (0, 0, 0))), V(s * 0.3, 0, 1), R, (0, 0, 0), BODY))
    return turns, moves


lids = lambda a: {**t.close(*EYE(1), a, "lid_l"), **t.close(*EYE(-1), a, "lid_r")}
MADE = {
    "rest": pose((0, 0, 0), (0.30, 0.42), {"head": [0, 6, 2], "ear_l": [0, 0, 4], **lids(4)}),
    "curious": pose((6, -8, 5), (0.0, 0.0), {"head": [6, 16, 15], "ear_l": [-6, 0, -10], "ear_r": [8, 0, 14], **lids(-12)}, {"r": (-0.03, 0.10, 0.14)}),
    "shy": pose((-3, -14, 0), (1.0, 1.0), {"head": [-15, -24, 0], "ear_l": [-10, 0, -24], "ear_r": [-10, 0, 24], **lids(36)}),
    "step": pose((-5, 5, -4), (0.52, 0.52), {"head": [4, -6, 4], "ear_l": [10, 0, 0], "ear_r": [-10, 0, 0], **lids(4)}, {"l": (0, 0.12, 0.16), "r": (0, 0, -0.08)}),
}
MADE["curious"][1].clear()
if "arm_l" not in MADE["curious"][0]:  # open is the shape of the drawing; for the show the arms go up a little
    MADE["curious"][0].update({"arm_l": [0, 0, 13], "arm_r": [0, 0, -13], "fore_l": [0, 0, 6], "fore_r": [0, 0, -6], "hem_l": [0, 0, 6], "hem_r": [0, 0, -6]})
POSES, MOVES = {p: q[0] for p, q in MADE.items()}, {p: q[1] for p, q in MADE.items() if q[1]}


def rig_of(folder):
    feet = ["foot_l", "foot_r"]
    t.write(ID, folder, BONES, POSES, MOVES, lids(92), feet, extra={"drawn": {}}, on={"curious": ["foot_l"], "step": ["foot_r"]}, notes="The glow is hidden in the cone (shy): dim it there, full when the cloak springs open (curious).")


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 1.3, 0.1), 2.45, (0, 2.1, 0.2, 0.55, 28, 6))
