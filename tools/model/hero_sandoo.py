"""Hero piece Sandoo (common), after docs/konzept-art/sandoo.png. Shapes and places from tools/concept/species/sandoo.py, see hero_drawn.py for the words.

A sand worm of which only the first third is seen: bent tube of firm rings, flat shovel head that looks the wrong way, red neck flaps, two blunt
digging fins. The ring of sand is its own bone and never moves: shy, the whole worm sinks through it until only the head lies on the sand
(the tube is then below the ground), curious it grows out of it.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_drawn as d
import hero_dunes_a as u
import kit as k
from hero_drawn import V, back, hexa, ink, lay, step, unit, world

A, rot = np.array, ink.rot
ID, HEIGHT = "sandoo", 1.8
SKIN, RING, SHOVEL, FLAP = (hexa(c) for c in ("C48C62", "98603F", "E2BC92", "D4533A"))
PTS = [V(-0.14, -0.10, -0.06), V(0.17, 0.40, -0.24), V(0.26, 0.78, -0.34), V(0.14, 1.08, -0.30), V(-0.06, 1.34, -0.14), V(-0.14, 1.50, 0.06)]
LINE = ink.spline(PTS, 40)
H, T = V(-0.22, 1.56, 0.18), rot((0, 1, 0), -38) @ rot((1, 0, 0), 8)
at = lambda x, y, z: H + T @ V(x, y, z)
JOINTS = [("tube1", 0.0), ("tube2", 0.27), ("tube3", 0.50), ("neck", 0.72)]
on = lambda t: ink.spline(PTS, 200)[int(t * 199)]
ROOT = {s: LINE[21] + V(sg * 0.09, 0, 0.03) for s, sg in u.SIDES}
FIN = {s: LINE[11] + V(sg * 0.19, 0, 0.03) for s, sg in u.SIDES}
EYE, R, LOOK = (0.270, 0.170, 0.075), 0.082, (0.70, 0.30, 0.62)
WHERE = {s: (H + T @ V(EYE[0] * sg, *EYE[1:]), unit(T @ unit(V(LOOK[0] * sg, *LOOK[1:])))) for s, sg in u.SIDES}
BONES = [
    ("sand", None, V(-0.14, 0.0, -0.06), "ring of pushed up sand, stays on the ground"),
    ("tube1", "sand", on(0.06), "lowest link of the tube, sinks into the ground and grows out of it"),
    ("tube2", "tube1", on(0.27), "second link, a wave runs up from here"),
    ("tube3", "tube2", on(0.50), "third link, carries the flaps"),
    ("neck", "tube3", on(0.72), "slim neck"),
    ("head", "neck", on(0.93), "turns, nods, pushes the shovel into the sand"),
    ("lid_l", "head", WHERE["l"][0], "blink"), ("lid_r", "head", WHERE["r"][0], "blink"),
]
for s_ in "lr":
    BONES += [(f"flap_{s_}", "tube3", ROOT[s_], "red neck flap: spreads and folds"), (f"fin_{s_}", "tube2", FIN[s_], "digging fin")]

RINGS = 15
PLACES = sorted({0.0, 1.0, *(min((i + f) / RINGS, 1.0) for i in range(RINGS) for f in (0.04, 0.28, 0.80))})
lift = lambda f: step(f, 0.0, 0.25) * (1 - step(f, 0.80, 1.0))


def tube_tex(p, n, a):
    q, m_ = back(p), back(n)
    t = a[:, 0]
    soft, jag = h.noise(p, 2.6, 4), h.noise(p, 8.0, 7, 2)
    c = u.toned(SKIN, n, soft, 1.16, 0.80, 0.45, -0.30)
    belly = u.toned(SHOVEL, n, soft, 1.08, 0.86, 0.45, -0.30)
    c = lay(c, belly, step(m_[:, 2] + 0.10 * jag, 0.40, 0.44))
    blots = step(h.noise(p, 4.2, 12, 2), 0.40, 0.44) * step(-m_[:, 2], -0.15, 0.05)
    c = lay(c, RING * 1.15, blots * 0.6)
    f = (t * RINGS) % 1
    groove = np.maximum(step(f, 0.80, 0.85), 1 - step(f, 0.05, 0.10))
    c = lay(c, RING, groove * 0.92)
    return lay(c, SHOVEL * 1.05, step(f, 0.28, 0.32) * (1 - step(f, 0.38, 0.44)) * 0.35)  # light on the upper edge of each ring


def head_tex(p, n, a):
    q = (back(p) - H) @ T
    soft = h.noise(p, 3.0, 4)
    c = u.toned(SKIN * 1.03, n, soft, 1.17, 0.80, 0.55, -0.1)
    _, gap, _ = h.cells(q * (1, 1, 0.75), 6.5, 3)
    c = lay(c, RING, (1 - step(gap, 0.022, 0.045)) * step(q[:, 1], 0.05, 0.07) * (1 - step(q[:, 2], 0.12, 0.17)) * 0.75)
    dust = step(h.noise(p, 7.0, 21, 2) + 1.6 * (0.11 - np.hypot(q[:, 0], q[:, 2] + 0.05)) * 4, 0.35, 0.42) * step(q[:, 1], 0.1, 0.13)
    c = lay(c, SHOVEL * 1.08, dust * 0.9)  # a little sand always stays on the skull
    c = lay(c, RING, step(-q[:, 1], 0.050, 0.060))
    for s, sg in u.SIDES:
        far = np.linalg.norm(back(p) - WHERE[s][0], axis=1)
        c = lay(c, RING * 0.62, (1 - step(far, R * 1.22, R * 1.36)) * 0.9)
    return c


def shovel_tex(p, n, a):
    q = (back(p) - H) @ T
    t, x, low, _ = a.T
    x = x * 2 - 1
    c = u.toned(SHOVEL, n, h.noise(p, 3.0, 9), 1.08, 0.84, 0.5, 0.10)
    c = lay(c, SKIN * 0.92, h.line((q[:, 0] * 13 + 0.5 * np.sin(q[:, 2] * 9)) % 1 - 0.5, 0.055) * step(t, 0.42, 0.50) * (1 - step(t, 0.88, 0.90)) * 0.8)
    c = lay(c, SKIN, step(t + 0.02 * np.sin(x * 21), 0.93, 0.95) * 0.9)
    return lay(c, RING * 0.55, (1 - low) * (1 - step(t, 0.72, 0.80)) * 0.6)


def flap_tex(p, n, a):
    t, x, low, _ = a.T
    c = np.tile(FLAP, (len(p), 1))
    c = lay(c, FLAP * (1.18, 1.35, 1.3), step(t + 0.05 * np.cos(x * math.tau * 3), 0.60, 0.66) * 0.55)
    c = lay(c, RING * (1.05, 0.62, 0.62), h.line((x * 6) % 1 - 0.5, 0.075) * step(t, 0.14, 0.24) * (1 - step(t, 0.86, 0.92)) * 0.85)
    c = lay(c, RING * 0.9, 1 - step(t, 0.05, 0.10))
    return lay(c, FLAP * 0.72, step(t, 0.955, 0.97) * 0.7)


def fin_tex(p, n, a):
    c = u.toned(RING, n, h.noise(p, 4.0, 5), 1.25, 0.76, 0.35, -0.2)
    return lay(c, SKIN, h.line((a[:, 0] * 5.5) % 1 - 0.5, 0.07) * step(a[:, 0], 0.25, 0.35) * (1 - step(a[:, 0], 0.75, 0.8)) * 0.5)


def nail_tex(p, n, a):
    return u.toned(SHOVEL, n, h.noise(p, 6.0, 5), 1.1, 0.78, 0.3, -0.1)


def sand_tex(p, n, a):
    soft = h.noise(p, 3.0, 15, 2)
    c = u.toned(SHOVEL * (1.0, 0.97, 0.94), n, soft, 1.07, 0.84, 0.80, 0.55)
    wave = np.abs((a[:, 0] * 4.5 + 0.3 * np.sin(a[:, 1] * 37)) % 1 - 0.5)
    return lay(c, SKIN * 1.12, (1 - step(wave, 0.04, 0.09)) * 0.45)


def head_form():
    b = ink.Blob(0.08)
    b.ell(at(0, 0.03, 0.02), (0.36, 0.170, 0.27), R=T)
    b.ell(at(0, 0.00, 0.22), (0.32, 0.095, 0.20), R=T)
    b.cone(at(0, 0.0, -0.06), 0.17, LINE[36], 0.13)
    for s in (-1, 1):
        b.ell(at(s * 0.255, 0.145, 0.045), 0.092, k=0.06)
    b.chain([at(0, 0.17, -0.16), at(0, 0.175, 0.02), at(0, 0.10, 0.24)], [0.03, 0.045, 0.02], k=0.06)
    return b


def head_detail(q):
    near = np.min([np.linalg.norm(q - c, axis=1) for c, _ in WHERE.values()], axis=0)
    return (1 - step(near, 0.10, 0.18)) * 0.6


def plate(low):
    def fn(x, up):
        x = x * 2 - 1
        long = -0.24 + up * (0.24 + 0.47 * (1 - 0.34 * np.abs(x) ** 2.4))
        w = 0.28 + 0.17 * np.sin(np.pi * np.clip(up * 0.72 + 0.06, 0, 1))
        y = -0.075 - 0.185 * (1 - x * x) * np.sin(np.pi * np.clip(up, 0, 1) ** 0.8) * low + 0.105 * up**3 - 0.012 * (not low) - 0.03 * np.abs(x) ** 2
        return np.stack([x * w, y + (-0.022 if low else 0.010), long], -1) @ T.T + H
    return fn


def build(folder, paint):
    k.reset()
    rig = u.rigged(BONES)
    tube = d.loft(rig, u.along(PTS, JOINTS, 0.07), PTS, [0.275, 0.262, 0.225, 0.125, 0.085, 0.110], [0.275, 0.262, 0.225, 0.125, 0.085, 0.110], tube_tex, n=PLACES, sec=d.ROUND(13), up=(0, 0, 1), sharp=50, bend=lambda v: np.maximum(v, (-9, 0.004, -9)),
                  flare=lambda t, sec: sec * (0.91 + 0.11 * float(lift(A([(t * RINGS) % 1]))[0])))
    head = d.skinned(rig, head_form(), 820, head_tex, (H - 0.6, H + 0.6), head_detail, cell=0.024, room=1.7, even=False, weigh="head")
    places = (0, 0.25, 0.5, 0.72, 0.87, 0.96, 1)
    cols = (1 - np.cos(np.linspace(0, np.pi, 14))) / 2
    shovel = u.lens(rig, "head", u.grid(plate(False), places, cols), u.grid(plate(True), places, cols), shovel_tex, room=1.4, sharp=45)
    holes = [d.spot(rig, "head", [head], at(x, 0.30, 0.335), T @ V(0, -1, 0), T @ unit(V(x * 2, 0, 1)), 0.032, 0.021, hexa("2A1712")) for x in (0.075, -0.075)]
    eyes, _ = u.eyes(rig, H, T, EYE, R, LOOK, hexa("4A2A18"), SKIN * 0.80, RING * 0.55, start=46, under=False)
    parts = [*u.named("tube", tube), *u.named("head", head, shovel, holes), *u.named("eyes", eyes)]
    for s, sg in u.SIDES:
        p0, wide = ROOT[s], 1.0 if sg > 0 else 0.92

        def flap(x, v):
            t = (x - 0.5) * 1.05 + (0.34 if sg > 0 else 0.02)
            long = (0.40 + 0.022 * np.cos(x * math.tau * 3)) * (1 - 0.35 * np.abs(x * 2 - 1) ** 3) * wide
            return p0 + np.stack([sg * np.cos(t) * long * v, np.sin(t) * long * v * 0.95 + 0.06 * v * v + (x - 0.5) * 0.10, -0.10 * v + 0.09 * np.sin(np.pi * v) + 0.030 * np.cos(x * math.tau * 3) * v], -1)
        parts += u.named("flaps", d.plate(rig, f"flap_{s}", u.grid(flap, (0, 0.3, 0.6, 0.85, 1), 13), np.linspace(0.05, 0.016, 5)[:, None], flap_tex, sharp=60))
        q = FIN[s]
        out = unit(V(sg, -0.26, 0.18))
        down = unit(np.cross(np.cross(out, V(0, -1, 0)), out))
        line = [q, q + out * 0.13, q + out * 0.25 + down * 0.02, q + out * 0.34 + down * 0.05]
        parts += u.named("fins", d.loft(rig, f"fin_{s}", line, [0.055, 0.075, 0.125, 0.085], [0.058, 0.040, 0.028, 0.016], fin_tex, n=7, sec=d.ROUND(10), up=np.cross(out, down), sharp=60))
        for j in range(3):
            g = line[3] + down * (0.085 * (j - 1)) - out * (0.010 + 0.022 * abs(j - 1))
            way = unit(out + down * 0.45 * (j - 0.6))
            parts += u.named("fins", d.loft(rig, f"fin_{s}", [g, g + way * 0.035, g + way * 0.062], [0.034, 0.029, 0.012], [0.020, 0.017, 0.008], nail_tex, n=4, sec=d.ROUND(7), up=np.cross(out, down), sharp=80))

    def heap(t, v):
        t = t * math.tau * 25 / 26
        r = 0.18 + v * (0.22 + 0.05 * np.sin(3 * t + 1) + 0.025 * np.sin(7 * t))
        y = 0.12 * np.sin(np.pi * np.clip(0.30 + 0.70 * v, 0, 1)) * (1 + 0.28 * np.sin(2 * t + 0.6) + 0.12 * np.sin(5 * t))
        return np.stack([np.cos(t) * r * 0.92 + PTS[0][0], y, np.sin(t) * r + PTS[0][2]], -1)
    top = u.grid(heap, (0, 0.2, 0.45, 0.7, 0.88, 1), 26)
    parts += u.named("sand", u.lens(rig, "sand", top, top * (1, 0, 1), sand_tex, room=0.7, wrap=True, sharp=60))
    rng = np.random.default_rng(6)
    for t in (0.5, 1.5, 2.6, 4.1, 5.3):
        r, size = rng.uniform(0.37, 0.45), rng.uniform(0.028, 0.042)
        parts += u.named("sand", u.ball(rig, "sand", (math.cos(t) * r * 0.92 + PTS[0][0], size * 0.8, math.sin(t) * r + PTS[0][2]), size, sand_tex, 5, 8, room=0.7))
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


r_ = lambda *turns: d.turns(np.linalg.multi_dot([rot(ax, deg) for ax, deg in turns]) if len(turns) > 1 else rot(*turns[0]))
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
POSES = {
    "rest": {"head": r_((Z, 3))},
    "curious": {"tube1": r_((Z, 9)), "tube2": r_((Z, 8), (X, 10)), "tube3": r_((X, 8), (Z, -8)), "neck": r_((X, 2), (Z, 2)), "head": r_((Y, 44), (Z, -12), (X, -4)),
                "flap_l": r_((Z, -16), (Y, -14)), "flap_r": r_((Z, 8), (Y, 14)), "fin_l": r_((Z, 34)), "fin_r": r_((Z, -34)), **u.shut(WHERE, -10)},
    "shy": {"head": r_((Y, -16), (X, -4)), "flap_l": r_((Z, -95)), "flap_r": r_((Z, 95)), "fin_l": r_((Z, -50)), "fin_r": r_((Z, 50)), **u.shut(WHERE, 26, 24)},
    "step": {"tube1": r_((Z, 14)), "tube2": r_((Z, 20)), "tube3": r_((Z, -16), (X, 6)), "neck": r_((Z, -24)), "head": r_((Y, 20), (Z, 8)), "flap_l": r_((Y, 30)), "flap_r": r_((Y, -30)), "fin_l": r_((Z, 40)), "fin_r": r_((Z, 30))},
}
MOVES = {"curious": {"tube1": [0, 0.04, 0], "tube2": [0, 0.09, 0], "tube3": [0, 0.10, 0], "neck": [0, 0.10, 0]},
         "shy": {"tube1": [0, -1.24, 0], "head": [0, -0.05, 0]}}


def rig_of(folder):
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, POSES, MOVES, u.shut(WHERE, 100), ("sand",))


if __name__ == "__main__":
    u.run(ID, build, rig_of, (0, 1.0, 0), 1.5, (-0.25, 1.5, 0.3, 0.55, -10, 10))
