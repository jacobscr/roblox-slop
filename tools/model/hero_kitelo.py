"""Hero piece Kitelo (rare), after docs/konzept-art/kitelo.png: shapes and paint from tools/concept/species/kitelo.py, see hero_port.py and hero_drawn.py (words).

A flat glider that stands in the wind like a kite: a paw at every corner, a stiff flight skin with thick rim and four struts, a tail with three turquoise rudder leaves.
The leaves do not glow in the drawing: no glow part. Left out: whiskers (thinner than a pixel at 10 studs).
"""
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
ID = "kitelo"
mod, animal = t.drawing(ID)
SIZE = t.size_of(mod, animal)
M, OFF = ink.rot((1, 0, 0), -56), V(0, 1.72, 0)
W = lambda *p: OFF + M @ A(p, float)
flat = lambda q: (q - OFF) @ M
T, H, K = M.T @ ink.look(V(0, -0.10, 1)), V(0, -0.15, 1.24), 1.18
head = lambda x, y, z: W(*(H + T @ V(x, y, z) * K))
EYE = lambda s: (head(s * 0.172, 0.050, 0.095), M @ T @ ink.look((s * 0.90, 0.16, 0.46)))
PB = W(0, 0.02, -0.86)
TAIL = [PB, PB + V(0, -0.18, -0.26), PB + V(0.04, -0.44, -0.44), PB + V(0.02, -0.70, -0.50), PB + V(-0.04, -0.92, -0.48)]
ROOT = {"arm": (0.20, 0.0, 0.72), "strut_a": (0.25, 0.0, 0.25), "strut_b": (0.25, 0.0, -0.25), "hind": (0.20, 0.0, -0.66)}
ELBOW, KNEE = (1.125, 0.15, 0.55), (0.58, 0.10, -0.98)
BONES = [
    ("body", None, W(0, 0, 0), "flat trunk, hangs still in the wind"),
    ("head", "body", W(0, 0.0, 0.90), "stays level while the body sways"),
    ("lid_l", "head", EYE(1)[0], "blink"), ("lid_r", "head", EYE(-1)[0], "blink"),
    ("ear_l", "head", head(0.135, 0.095, -0.10), "ear"), ("ear_r", "head", head(-0.135, 0.095, -0.10), "ear"),
    ("tail_1", "body", TAIL[0], "tail, upper half"), ("tail_2", "tail_1", TAIL[2], "tail, lower half"),
    ("leaf_1", "tail_2", TAIL[4], "rudder leaf"), ("leaf_2", "tail_2", TAIL[4], "rudder leaf"), ("leaf_3", "tail_2", TAIL[4], "rudder leaf, middle"),
]
for side, s in (("l", 1), ("r", -1)):
    f = lambda q: W(*(A(q) * (s, 1, 1)))
    BONES += [(f"arm_{side}", "body", f(ROOT["arm"]), "front spar: folds the skin like a fan"), (f"fore_{side}", f"arm_{side}", f(ELBOW), "elbow, front paw"),
              (f"strut_a_{side}", "body", f(ROOT["strut_a"]), "front strut of the skin"), (f"strut_b_{side}", "body", f(ROOT["strut_b"]), "rear strut of the skin"),
              (f"hind_{side}", "body", f(ROOT["hind"]), "rear spar"), (f"shin_{side}", f"hind_{side}", f(KNEE), "knee, hind paw")]


def skin_share(side, u_of, v_of):
    """Weights of the flight skin: across from spar to spar, along from the flank outwards."""
    def f(a):
        u, v = u_of(a), v_of(a)
        at, names = [0, 0.27, 0.54, 0.80, 1.0], ["arm", "strut_a", "strut_b", "hind", "body"]
        out = {}
        for i, n in enumerate(names):
            w = np.interp(u, at, np.eye(5)[i])
            out[n if n == "body" else f"{n}_{side}"] = w
        root = 1 - step(v, 0.0, 0.16)
        for n in list(out):
            out[n] = out[n] * (1 - root) + (root if n == "body" else 0)
        bend = step(v, 0.42, 0.58)
        out[f"fore_{side}"], out[f"arm_{side}"] = out[f"arm_{side}"] * bend, out[f"arm_{side}"] * (1 - bend)
        out[f"shin_{side}"], out[f"hind_{side}"] = out[f"hind_{side}"] * bend, out[f"hind_{side}"] * (1 - bend)
        return out
    return t.of_uv(f)


def coat(c, P, ids):
    """Wind furrow on the nose, and a pale edge of light on the brow."""
    g = (flat(P.p) - H) @ T / K
    furrow = (1 - step(np.abs(g[:, 0]), 0.008, 0.018)) * step(g[:, 2], 0.14, 0.20) * (1 - step(g[:, 2], 0.36, 0.40)) * step(g[:, 1], -0.03, 0.0)
    return lay(c, hexa("3B2B2D"), furrow * 0.9)


def veins(c, P, ids):
    """The skin is thinner between the struts: lighter there, darker along them."""
    i = np.clip(np.searchsorted([0, 0.27, 0.54, 0.80, 1.0], P.u, side="right") - 1, 0, 3)
    at = A([0, 0.27, 0.54, 0.80, 1.0])
    f = (P.u - at[i]) / (at[i + 1] - at[i])
    bright = np.sin(np.pi * np.clip(f, 0, 1)) * np.sin(np.pi * np.clip(P.v, 0, 1))
    soft = ink.noise(P.p, 3.0, 5) - 0.5
    c = lay(c, c * (1.20, 1.16, 1.08), step(bright + 0.5 * soft, 0.52, 0.60) * (ids != animal.i("dark")) * 0.65)
    top = P.n @ (M @ V(0, 1, 0)) > 0  # the fine creases of the drawing break up into dashes in the texture: plain skin instead
    want = np.where(top[:, None], hexa("AE4430"), hexa("E2BD87"))
    have = np.where((ids == animal.i("dark"))[:, None], DARK["dark"], np.where((ids == animal.i("back"))[:, None], hexa("AE4430"), hexa("E2BD87")))
    c = np.where(((P.v > 0.30) & (P.v < 0.86))[:, None], c * want / have, c)
    return lay(c, c * (0.74, 0.70, 0.74), step(0.24 - bright + 0.25 * soft, 0.0, 0.06) * (ids != animal.i("dark")) * 0.5)


body_line = t.along([W(0, 0.0, -0.9), W(0, 0.02, 0.70), W(0, -0.05, 1.0), W(*H)], ["body", (0.855, "head")], 0.11)
detail = lambda q: step(flat(q)[:, 2], 0.9, 1.1) * 0.60 + step(flat(q)[:, 2], 1.35, 1.45) * 0.1


def plan(name, label, number, kind, me):
    sign = -1 if "-1" in label else 1
    side = "l" if sign > 0 else "r"
    if label.startswith("skin"):
        us = np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b, n in ((0, 0.27, 4), (0.27, 0.54, 4), (0.54, 0.80, 4), (0.80, 1, 3))] + [[1.0]])
        return dict(share=skin_share(side, lambda a: a[:, 0], lambda a: a[:, 1]), us=us, vs=[0, 0.14, 0.32, 0.5, 0.72, 0.93, 1.0], thick=0.030, sharp=70, more=veins, name="skin")
    if label.startswith("fore"):
        inner = lambda u, v, f=me.recipe[1]["fn"]: f(u, v) + np.stack([u * 0, 0.09 * np.sin(np.pi * u) * (1 - v), u * 0], axis=1)  # up to the arm, no gap
        return dict(share=skin_share(side, lambda a: a[:, 0] * 0, lambda a: a[:, 0]), fn=inner, us=9, vs=3, thick=0.028, sharp=70, name="skin")
    if label.startswith("rim"):
        if number == 0:
            return dict(share=skin_share(side, lambda a: a[:, 1], lambda a: a[:, 1] * 0 + 1), n=21, m=5, sharp=80, name="rim", room=0.7)
        return dict(share=skin_share(side, lambda a: a[:, 1] * 0, lambda a: 0.10 + 0.90 * a[:, 1]), n=9, m=5, sharp=80, name="rim", room=0.7)
    if label.startswith("strut"):
        u0 = (0.27, 0.54)[int(label[-1])]
        return dict(share=skin_share(side, lambda a: a[:, 0] * 0 + u0, lambda a: a[:, 1]), n=6, m=5, sharp=80, name="strut", room=0.8)
    if label.startswith("spur"):
        return dict(share=f"strut_{'ab'[int(label[-1])]}_{side}", n=3, m=5, sharp=80, name="strut")
    if name.startswith("arm") or name.startswith("hind"):
        low = "fore" if name[0] == "a" else "shin"
        if kind == "loft":
            return dict(share=f"{low}_{side}", n=[0, 0.6, 1], m=4, sharp=80, name="claw", room=1.3)
        return None  # arm and leg are lofts (a melted skin loses the thin wrist): limb()
    if name == "body" and kind == "blob":
        return dict(share=body_line, tri=1050, cell=0.022, even=True, detail=detail, room=lambda q: np.where(flat(q)[:, 2] > 0.95, 2.0, 1.0), more=coat)
    if label.startswith("ear"):
        return dict(share=f"ear_{side}", n=6, m=8, sharp=75, room=1.4, name="ear")
    if name == "body":  # ruff and flanks: the first tufts of each row lie evenly apart
        row = 0 if number <= 70 else 1 if number <= 120 else 2
        at = number - (1, 71, 121)[row]
        return dict(share=body_line, n=[0, 0.5, 1], fat=1.75, sharp=30, name="tuft", room=0.8) if at < (30, 0, 9)[row] else None
    if name == "tail":
        return dict(share=t.along(TAIL, ["tail_1", (0.50, "tail_2")], 0.14), n=11, m=7, sharp=80)
    if name.startswith("leaf"):
        return dict(share="leaf_" + str(int(name[4]) + 1), us=7, vs=[0, 0.08, 0.2, 0.34, 0.48, 0.58, 0.66, 0.78, 0.9, 0.97, 1], thick=0.020, sharp=60, room=1.3, name="leaf")
    return None


def limb(rig, p):
    """Spar with elbow and flat paw, along the two cones of the drawing."""
    me, arm, sign = p["mesh"], p["name"][0] == "a", -1 if "-" in p["name"] else 1
    (a, ra, b, _), (_, rb, c, rc) = t.cones(me.recipe[1]["blob"], 0, 2)
    way, side = unit(c - b), "l" if sign > 0 else "r"
    low, high = ("fore", "arm") if arm else ("shin", "hind")
    pts = [a, a + (b - a) * 0.5, b, b + (c - b) * 0.5, c, c + way * 0.055, c + way * 0.13]
    line = [W(*q) for q in (a, b, c)]
    whole, first = np.linalg.norm(c - b) + np.linalg.norm(b - a), np.linalg.norm(b - a)
    v, f, at = t.grid_loft({"pts": pts, "rx": [ra, ra * 0.80, ra * 0.76, (rb + rc) / 2, rc, 0.092, 0.050], "ry": [ra, ra * 0.80, ra * 0.76, (rb + rc) / 2, rc * 0.95, 0.062, 0.036]}, me.way,
                            [0, 0.10, 0.2, 0.28, 0.333, 0.39, 0.5, 0.62, 0.70, 0.78, 0.84, 0.90, 1.0], 9)
    return t.mesh(rig, t.along(line, [f"{high}_{side}", (first / whole, f"{low}_{side}")], 0.12), v, f, np.column_stack([at, np.zeros((len(at), 3))]), t.painter(animal, p["paint"], DARK), sharp=80, name="limb")


DARK = {"dark": hexa("463437")}


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, tuple(world(at)), why) for n, up, at, why in BONES])
    parts = t.port(rig, animal, plan, DARK)
    for p in animal.parts:
        if p["name"][:3] in ("arm", "hin") and p["mesh"].recipe[0] == "blob":
            parts.append(limb(rig, p))
            parts += t.fingers(rig, animal, p["mesh"], 4, ("fore_" if p["name"][0] == "a" else "shin_") + ("r" if "-" in p["name"] else "l"), lambda P: P.pick(P.full("dark"), P.v > 0.72, "back"), colours=DARK)
    for s, n in ((1, "l"), (-1, "r")):
        c, R = EYE(s)
        parts += t.eyes(rig, "head", c, 0.078, R, hexa("F0CF8A"), (10, 42), f"lid_{n}", hexa("8E3627"), hexa("3B2B2D"), start=40, lower=-58, sides=14, bulge=1.13)
    t.finish(ID, folder, rig, parts, None, SIZE, paint)


# Poses -----------------------------------------------------------------------------------------------------------------------------

N, AHEAD = M @ V(0, 1, 0), M @ V(0, 0, 1)
fold = lambda a, s, up=0.0: d.turns(ink.rot(AHEAD, up * s) @ ink.rot(N, a * s))  # a = towards the tail, up = raised over the back


def wings(**by):
    """by: bone -> (towards the tail, raised) for both sides, or for one side with _l / _r."""
    out = {}
    for bone, q in by.items():
        for side, s in (("l", 1), ("r", -1)):
            if bone[-2:] in ("_l", "_r"):
                if bone[-1] == side:
                    out[bone] = fold(q[0], s, q[1])
            else:
                out[f"{bone}_{side}"] = fold(q[0], s, q[1])
    return out


turn = lambda a: d.turns(ink.rot(unit(TAIL[4] - TAIL[3]), a))
leaf = lambda a, tw=0: d.turns(ink.rot(V(0, 0.3, 1), a) @ ink.rot(V(0, 1, 0), tw))
lids = lambda a: {**t.close(*EYE(1), a, "lid_l"), **t.close(*EYE(-1), a, "lid_r")}
POSES = {
    "rest": {**lids(4)},
    "curious": {"body": [-16, 14, -24], **wings(arm=(-9, 20), fore=(-6, 14), strut_a=(-4, 15), strut_b=(-1, 10), hind=(-14, 2), shin=(-6, 0)), "head": [20, 10, 34], "ear_l": [0, 0, -14], "ear_r": [0, 0, 14],
                "tail_1": [34, 0, 16], "tail_2": [30, 0, 14], "leaf_1": leaf(-22, 20), "leaf_2": leaf(22, -20), "leaf_3": [14, 0, 0], **lids(-10)},
    "shy": {"body": [14, -26, 0], **wings(arm=(63, -24), fore=(6, -8), strut_a=(50, -17), strut_b=(38, -11), hind=(24, -6), shin=(6, 0)), "head": [-34, 30, 0], "ear_l": [0, 0, 34], "ear_r": [0, 0, -34],
            "tail_1": [-26, 0, 0], "tail_2": [-20, 0, 0], "leaf_1": leaf(46), "leaf_2": leaf(-44), "leaf_3": [0, 0, 0], **lids(26)},
    "step": {"body": [-10, -8, 15], **wings(arm=(4, -24), fore=(4, -16), strut_a=(3, -18), strut_b=(2, -12), hind=(2, -6), shin=(0, -4)), "head": [8, 6, -14], "tail_1": [10, 0, -18], "tail_2": [10, 0, -16], "leaf_1": leaf(-6, 24), "leaf_2": leaf(8, 24), "leaf_3": turn(24), **lids(0)},
}


def rig_of(folder):
    t.write(ID, folder, BONES, POSES, {}, lids(92), ("body",), hover=True, extra={"drawn": {}},
            notes="It hovers: lift the whole animal about 1 stud; the root stays at one height in every pose. step = the down beat of the flight skin.")


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 1.72, 0.1), 2.55, (0.05, 3.0, 0.95, 0.62, 40, 6))
