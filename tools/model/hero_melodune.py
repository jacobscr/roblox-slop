"""Hero piece Melodune (epic), after docs/konzept-art/melodune.png: shapes and paint from tools/concept/species/melodune.py, see hero_port.py and hero_drawn.py (words).

A long low sand skink with six short legs and seven hollow pipes on its back. Glow mesh: the sounding mouth of every pipe and a disc deep in its hollow.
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
ID = "melodune"
mod, animal = t.drawing(ID)
SIZE = t.size_of(mod, animal)
GLOW = hexa("56C9BD")
SPINE = [(0, 0.44, 1.72), (0, 0.58, 1.38), (0, 0.72, 0.90), (0.03, 0.74, 0.35), (0.0, 0.74, -0.25), (-0.03, 0.71, -0.80), (0, 0.60, -1.25), (0.02, 0.36, -1.72), (0.03, 0.14, -2.20), (0.02, 0.06, -2.62)]
H, T = V(0, 0.30, 1.98), ink.rot((1, 0, 0), 12)
head = lambda x, y, z: H + T @ V(x, y, z)
EYE = lambda s: (head(s * 0.235, 0.100, 0.055), T @ ink.look((s * 0.88, 0.22, 0.42)))
PIPES = [p["mesh"].recipe[1]["fn"].__defaults__ for p in animal.parts if p["label"][0] == "p" and p["label"][1:].isdigit()]  # foot, frame (y = along the pipe, z = front), length, radius, number, slant
LEGS = {}
for p in animal.parts:
    if p["label"].startswith("leg"):
        (a, _, b, _), (_, _, c, _) = t.cones(p["mesh"].recipe[1]["blob"], 0, 2)
        LEGS[("front", "mid", "hind")[int(p["label"][-1])] + ("_r" if "-" in p["label"] else "_l")] = (a, b, c)
up_of = lambda n: "chest" if n.startswith("front") else "body"
BONES = [
    ("body", None, V(0, 0.74, -0.10), "rear half of the trunk, all weight hangs here"),
    ("chest", "body", V(0.02, 0.73, 0.50), "front half: the wave of the spine runs through"),
    ("neck", "chest", V(0, 0.60, 1.34), "feels over the sand, rises to listen"),
    ("head", "neck", V(0, 0.40, 1.76), "nods, turns"),
    ("lid_l", "head", EYE(1)[0], "blink"), ("lid_r", "head", EYE(-1)[0], "blink"),
    ("tail_1", "body", V(0, 0.64, -1.14), "tail, root"), ("tail_2", "tail_1", V(0.02, 0.36, -1.72), "tail, tip"),
]
BONES += [(f"pipe_{i + 1}", "chest" if q[0][2] > 0.55 else "body", q[0], "hollow pipe: rises to sing, folds back when shy") for i, q in enumerate(PIPES)]
for n, (a, b, c) in LEGS.items():
    BONES += [(f"upper_{n}", up_of(n), a, "leg, upper half"), (f"lower_{n}", f"upper_{n}", b, "elbow, points outwards"), (f"foot_{n}", f"lower_{n}", c, "keeps the sole flat")]
_line = A(SPINE[::-1], float)
_s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_line, axis=0), axis=1))])
_at = lambda z: float(np.interp(z, _line[:, 2], _s) / _s[-1])
spine = t.along(_line, ["tail_2", (_at(-1.72), "tail_1"), (_at(-1.14), "body"), (_at(0.50), "chest"), (_at(1.34), "neck"), (_at(1.70), "head")], 0.20)


def leg_name(label):
    return ("front", "mid", "hind")[int(label.replace("-", "")[-1 if label.startswith("leg") else 3])] + ("_r" if "-" in label else "_l")


def leg_share(n):
    a, b, c = LEGS[n]
    full = sum(np.linalg.norm(q) for q in (b - a, c - b)) + 0.12
    w = t.along([a, b, c, c - V(0, 0.12, 0)], [f"upper_{n}", (np.linalg.norm(b - a) / full, f"lower_{n}"), (1 - 0.12 / full, f"foot_{n}")], 0.07)

    def f(q):
        out = w(q)
        go = 1 - step(np.linalg.norm(q - a, axis=1), 0.10, 0.22)  # the shoulder melts into the flank
        out[f"upper_{n}"] = out[f"upper_{n}"] * (1 - go)
        out[up_of(n)] = go * 1.0
        rest = 1 - go
        return {key: v if key in (up_of(n), f"upper_{n}") else v * rest for key, v in out.items()}
    return f


def sheen(c, P, ids):
    """Light of the pipes on the scales of the back."""
    near = np.min([np.linalg.norm(P.p - (q[0] + q[1][:, 1] * q[2] * 0.4 + q[1][:, 2] * 0.15), axis=1) for q in PIPES], axis=0)
    return lay(c, c * 0.6 + GLOW * 0.4, (1 - step(near, 0.12, 0.42)) * 0.45)


def lit(i):
    foot, R, L, r = PIPES[i][:4]

    def f(c, P, ids):
        """Glow of the window on the wall around it, darker rings, light from the depth of the hollow."""
        q = (P.p - foot) @ R
        far = np.hypot(q[:, 1] - 0.42 * L - 0.02, np.abs(q[:, 0]) * 1.2)
        c = lay(c, c * 0.45 + GLOW * 0.65, (1 - step(far, 0.10, 0.34)) * (q[:, 2] > 0) * 0.60)
        c = lay(c, c * 0.80, step(0.25 - q[:, 1], 0.0, 0.20) * 0.6)
        inner = P.v > 0.77
        return lay(c, c * 0.5 + GLOW * 0.55, inner * step(P.v, 0.84, 0.98) * 0.8)
    return f


def plan(name, label, number, kind, me):
    if name == "body" and kind == "loft" and label == "None":
        return dict(share=spine, n=[0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.64, 0.68, 0.72, 0.76, 0.80, 0.84, 0.88, 0.92, 0.96, 1.0], m=18, sharp=80, more=sheen, room=1.25)
    if name == "head":
        return dict(share=lambda q: {"head": 1 - (g := step(1.84 - q[:, 2], 0.0, 0.22)), "neck": g}, tri=900, cell=0.022, even=True, room=1.9, detail=lambda q: step(q[:, 2], 1.85, 2.0) * 0.4)
    if label.startswith("gular"):
        return dict(share=spine, n=8, m=5, sharp=80, name="fold")
    if label[0] == "p" and label[1:].isdigit():
        return dict(share=f"pipe_{int(label[1:]) + 1}", us=12, vs=[0, 0.07, 0.16, 0.33, 0.50, 0.62, 0.70, 0.73, 0.77, 1.0], sharp=48, more=lit(int(label[1:])), name="pipe", room=1.15)
    if label.startswith("col"):
        return dict(share=spine, n=[0, 0.5, 1], fat=1.35, sharp=30, name="collar", room=0.8) if number % 2 == 0 else None
    if label.startswith("cl"):
        n = ("front", "mid", "hind")[int(label.replace("-", "")[3])] + ("_r" if "-" in label else "_l")
        return dict(share=f"foot_{n}", n=[0, 0.5, 1], m=5, sharp=80, name="claw", room=1.2)
    return None


def limb(rig, p):
    """Leg as a loft along shoulder, elbow, wrist and paw: a melted skin of so few triangles loses the wrist."""
    n, s = leg_name(p["label"]), -1 if "-" in p["label"] else 1
    a, b, c = LEGS[n]
    go = lambda x, y, w: x + (y - x) * w
    pts = [a, go(a, b, 0.5), go(a, b, 0.85), b + (b - a) * 0.10 + (b - c) * 0.10, go(b, c, 0.25), go(b, c, 0.65), c, c + V(s * 0.02, -0.055, 0.03), c + V(s * 0.02, -0.095, 0.035)]
    r = [0.165, 0.137, 0.112, 0.106, 0.100, 0.080, 0.068, 0.084, 0.050]
    v, f, at = t.grid_loft({"pts": pts, "rx": r, "ry": r}, (), 14, 8)
    v[:, 1] = np.maximum(v[:, 1], 0.004)
    return t.mesh(rig, leg_share(n), v, f, np.column_stack([at, np.zeros((len(at), 3))]), t.painter(animal, p["paint"], {"scale": hexa("B06C5E")}), sharp=80, name="leg")


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, tuple(world(at)), why) for n, up, at, why in BONES])
    parts = t.port(rig, animal, plan, {"scale": hexa("B06C5E")})
    for p in animal.parts:
        if p["label"].startswith("leg"):
            parts.append(limb(rig, p))
            parts += t.fingers(rig, animal, p["mesh"], 3, f"foot_{leg_name(p['label'])}", "flank", joints=1, name="toe")
    for s, n in ((1, "l"), (-1, "r")):
        c, R = EYE(s)
        parts += t.eyes(rig, "head", c, 0.080, R, hexa("F0D9A6"), (11, 44), f"lid_{n}", hexa("8A4B48"), hexa("4A2A2C"), start=42, lower=-56, sides=14, bulge=1.13)
    shine = []
    for i, (foot, R, L, r, _, _) in enumerate(PIPES):
        fn = next(p for p in animal.parts if p["label"] == f"p{i}")["mesh"].recipe[1]["fn"]
        y0, v, rows = 0.40 if i != 3 else 0.42, [], (-0.070, -0.045, 0.0, 0.05, 0.09, 0.115, 0.129)
        for dy in rows:
            wide = 0.115 * math.sqrt(max(1 - max(0, dy) / 0.13, 0)) * (0.72 if dy == rows[0] else 1)
            for x in np.linspace(-1, 1, 5):
                v.append(fn(A([(x * wide) % 1]), A([(y0 + dy / L) * 0.70]))[0])
        v = A(v)
        axis = foot + np.outer((v - foot) @ R[:, 1], R[:, 1])
        v = v + t.unit_rows(v - axis) * 0.008
        shine.append(t.glowing(rig, f"pipe_{i + 1}", v, t.quads(len(rows), 5), GLOW))
        ring = [foot + R @ V(math.sin(a) * r * 0.77, L - 0.25, math.cos(a) * r * 0.77) for a in np.arange(10) / 10 * math.tau]
        shine.append(t.glowing(rig, f"pipe_{i + 1}", ring, [tuple(range(10))], GLOW * 0.9))
        for p, way in ((shine[-2], R[:, 2]), (shine[-1], R[:, 1])):
            if (p["n"].mean(axis=0) @ world(way)) < 0:
                p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    t.finish(ID, folder, rig, parts, shine, SIZE, paint)


# Poses -----------------------------------------------------------------------------------------------------------------------------


def pose(turns, moves=None, lift=None):
    """Legs stand under the turned trunk. lift = {leg: shift of the ankle in the world}"""
    out, moves, lift = dict(turns), moves or {}, lift or {}
    for n, j in LEGS.items():
        R, shift = t.carry(BONES, turns, moves, SIZE, up_of(n))
        s = 1 if n.endswith("_l") else -1
        out.update(d.planted([f"{q}_{n}" for q in ("upper", "lower", "foot")], j, j[2] + V(*lift.get(n, (0, 0, 0))), V(s, 0.9, 0), R, shift))
    return out


def pipes(f):
    """f(number, direction now) -> direction wanted"""
    return {f"pipe_{i + 1}": d.turns(d.between(q[1][:, 1], unit(f(i, q[1][:, 1])))) for i, q in enumerate(PIPES)}


lids = lambda a: {**t.close(*EYE(1), a, "lid_l"), **t.close(*EYE(-1), a, "lid_r")}
DROP = 0.36
MOVES = {"shy": {"body": [0, -DROP * SIZE, 0]}}
POSES = {
    "rest": {**pipes(lambda i, w: w + V(0, 0, -0.10)), "neck": [3, 5, 0], "head": [0, 5, 0], "tail_1": [0, 7, 0], "tail_2": [0, -14, 0], **lids(4)},
    "curious": pose({"chest": [15, 0, 0], "neck": [26, -12, 0], "head": [-16, -14, 17], "tail_1": [-10, -14, 0], "tail_2": [-22, -24, 0], **lids(-12),
                     **pipes(lambda i, w: V(w[0] * 1.45, w[1] * 0.95, [0.34, 0.24, 0.12, 0.02, -0.10, -0.26, -0.42][i]))}, lift={"front_r": (0.0, 0.20, 0.22)}),
    "shy": pose({"chest": [-5, -16, 0], "neck": [40, -34, 0], "head": [-13, -36, 0], "tail_1": [-31, -36, 0], "tail_2": [14, -40, -14], **lids(38),
                 **pipes(lambda i, w: V(w[0] * 0.62, [0.30, 0.30, 0.36, 0.42, 0.30, 0.22, 0.16][i], -1))}, MOVES["shy"], lift={n: (0.10 if n[-1] == "l" else -0.10, 0, 0) for n in LEGS}),
    "step": pose({"body": [0, 7, 0], "chest": [0, -18, 0], "neck": [4, -8, 0], "head": [2, 10, 0], "tail_1": [0, -22, 0], "tail_2": [0, 34, 0], **pipes(lambda i, w: w + V(0.05, 0, -0.18)), **lids(4)},
                 lift={"front_l": (0, 0.13, 0.22), "mid_r": (0, 0.11, 0.20), "hind_l": (0, 0.11, 0.18), "front_r": (0, 0, -0.10), "mid_l": (0, 0, -0.10), "hind_r": (0, 0, -0.10)}),
}
DRAWN = {"neck": [22, 0, 0], "head": [2, 0, 0]}


def rig_of(folder):
    feet = {n: f"foot_{n}" for n in LEGS}
    t.write(ID, folder, BONES, POSES, MOVES, lids(92), list(feet.values()), extra={"drawn": DRAWN},
            on={"curious": [v for n, v in feet.items() if n != "front_r"], "step": [feet["front_r"], feet["mid_l"], feet["hind_r"]]}, notes="Singing: the glow of pipe_1 to pipe_7 may come one after the other; shy = glow low.")


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 1.1, -0.05), 3.15, (0, 0.5, 1.85, 0.72, 38, 12))
