"""What the five hero animals sandoo, pebbo, breezlo, palmoo and fennip share on top of hero_drawn.py (axes of the drawing everywhere).

  python tools/model/hero_dunes_a.py OUT ID form|done|moods     one small picture of this step (OUT/ID/see_<word>.jpg)
  python tools/model/hero_dunes_a.py OUT x sheet                OUT/sheet.jpg, one row per animal, and the files for OUT/done
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
A = np.array


def see(out, ident, word):
    from PIL import Image
    folder, look = out / ident, out / ident / "look"
    rows = []
    if word in ("form", "done"):
        rows.append([look / f"{ident}_{word}_{n}.png" for n in ("front", "front_left", "left", "back")])
        rows.append([look / f"over_{n}.png" for n in ("front", "slant", "side", "top")] if word == "form" else [look / f"{ident}_{word}_{n}.png" for n in ("front_right", "below", "top", "face")])
    else:
        rows += [[look / f"mood_{pose}_{n}.png" for n in ("front", "front_left", "left")] + [black(folder, pose)] for pose in ("curious", "shy", "step", "blink")]
    size = 330 if word == "moods" else 420
    sheet = Image.new("RGB", (size * 4, size * len(rows)), "white")
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            sheet.paste((Image.open(p) if isinstance(p, Path) else p).convert("RGB").resize((size, size), 3), (x * size, y * size))
    sheet.save(folder / f"see_{word}.jpg", quality=86)


def black(folder, pose, views=((0, 4), (90, 4))):
    """Black outline of a pose from the front and the side, only what is above the ground."""
    from PIL import Image, ImageDraw
    own = np.load(folder / "poses.npz")
    v, f = own["v_" + (pose if "v_" + pose in own else "rest")], own["f"]
    f = f[v[f][:, :, 1].max(axis=1) > 0]
    v = np.maximum(v, (-9, -0.02, -9))
    stand = own["v_rest"]
    middle, wide = (stand.min(0) + stand.max(0)) / 2, np.linalg.norm(stand.max(0) - stand.min(0)) * 1.08
    cell = Image.new("L", (600, 600), 228)
    for i, (yaw, pitch) in enumerate(views):
        a, b = math.radians(yaw), math.radians(pitch)
        away, right = A((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b))), A((math.cos(a), 0, -math.sin(a)))
        q = (v - middle) @ np.stack([right, np.cross(away, right)]).T / wide * 1200 * (1, -1) + 600
        shape = Image.new("L", (1200, 1200), 228)
        pen = ImageDraw.Draw(shape)
        for corner in f:
            pen.polygon([tuple(q[j]) for j in corner], fill=12)
        cell.paste(shape.resize((300, 300), 3), (i * 300, 150))
    return cell


def sheet(out):
    from PIL import Image, ImageDraw, ImageFont
    names = [n for n in ("sandoo", "pebbo", "breezlo", "palmoo", "fennip") if (out / n / "look").exists()]
    size, done = 300, out / "done"
    picture = Image.new("RGB", (size * 7, (size + 26) * len(names)), (30, 34, 40))
    pen, font = ImageDraw.Draw(picture), ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    for y, n in enumerate(names):
        look = out / n / "look"
        info = json.loads((out / n / f"{n}_skin.json").read_text())["info"]
        pen.text((8, y * (size + 26)), f"{n}: {info['triangles']} triangles, {info['height']} studs   |   front, slant, side, back, black outline, curious, shy", (240, 200, 140), font)
        cells = [look / f"{n}_done_{k}.png" for k in ("front", "front_left", "left", "back")] + [black(out / n, "rest"), look / "mood_curious_front_left.png", look / "mood_shy_front_left.png"]
        for x, p in enumerate(cells):
            picture.paste((Image.open(p) if isinstance(p, Path) else p).convert("RGB").resize((size, size), 3), (x * size, y * (size + 26) + 26))
    picture.save(out / "sheet.jpg", quality=90)


def deliver(out, ident):
    for p in (out / ident).glob(f"{ident}*_skin.*"):
        shutil.copy(p, out / "done" / p.name)
    shutil.copy(out / ident / f"{ident}_rig.json", HERE.parents[1] / f"world/rigs/{ident}.json")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[3] == "sheet":
        sheet(root)
    elif sys.argv[3] == "deliver":
        deliver(root, sys.argv[2])
    else:
        see(root, sys.argv[2], sys.argv[3])
    sys.exit()

sys.path.append(str(HERE))
import hero as h
import hero_drawn as d
import meadow_animals_a as m
from hero_drawn import V, back, hexa, ink, lay, step, unit, world

w3 = lambda p: tuple(float(x) for x in world(A(p, float)))
limb = lambda a, b, r0, r1: (w3(a), w3(b), r0, r1)
SIDES = (("l", 1), ("r", -1))
WET = [(0.42, 0.24, 0.17, (0.86, 0.87, 0.82)), (-0.30, -0.24, 0.08, (0.40, 0.38, 0.36))]


def named(name, *parts):
    out = []
    for p in parts:
        out += p if isinstance(p, list) else [p]
    for p in out:
        p["name"] = name
    return out


def rigged(bones):
    return m.Rig([(n, up, w3(at), why, *limbs) for n, up, at, why, *limbs in bones])


def along(pts, joints, soft=0.06):
    """Weights along a line: joints = [(bone, place 0..1 where it begins)], blended over +- soft."""
    c = ink.spline(pts, 200)

    def share(q):
        t = np.concatenate([np.linalg.norm(part[:, None] - c[None], axis=2).argmin(axis=1) for part in np.array_split(q, max(len(q) // 500, 1))]) / 199
        on = [np.ones(len(q))] + [step(t, at - soft, at + soft) for _, at in joints[1:]] + [np.zeros(len(q))]
        out = {}
        for i, (bone, _) in enumerate(joints):
            out[bone] = out.get(bone, 0) + on[i] - on[i + 1]
        return out
    return share


def lens(rig, share, top, low, tex=None, number=0.0, room=1.0, sharp=50, wrap=False):
    """Closed thin form between an upper and a lower grid (rows x columns x 3). a = (row, column, 1 = lower side, number)."""
    top, low = A(top, float), A(low, float)
    r, c = top.shape[:2]
    i, j = np.meshgrid(np.linspace(0, 1, r), np.linspace(0, 1, c), indexing="ij")
    a = np.concatenate([np.column_stack([i.ravel(), j.ravel(), np.full(r * c, x), np.full(r * c, number)]) for x in (0.0, 1.0)])
    at, f = (lambda y, x, l=0: y * c + x % c + l * r * c), []
    for y in range(r - 1):
        for x in range(c if wrap else c - 1):
            f += [(at(y, x), at(y + 1, x), at(y + 1, x + 1), at(y, x + 1)), (at(y, x, 1), at(y, x + 1, 1), at(y + 1, x + 1, 1), at(y + 1, x, 1))]
    if wrap:
        rims = [[(0, x) for x in range(c)], [(r - 1, x) for x in range(c - 1, -1, -1)]]
    else:
        rims = [[(0, x) for x in range(c)] + [(y, c - 1) for y in range(1, r)] + [(r - 1, x) for x in range(c - 2, -1, -1)] + [(y, 0) for y in range(r - 2, 0, -1)]]
    for rim in rims:
        for p, q in zip(rim, rim[1:] + rim[:1]):
            f.append((at(*p), at(*q), at(*q, 1), at(*p, 1)))
    return d.made(rig, share, np.concatenate([top.reshape(-1, 3), low.reshape(-1, 3)]), f, tex, a, sharp=sharp, room=room)


def grid(fn, rows, columns):
    """fn(across, along) of arrays -> points, sampled as rows (along) x columns (across)."""
    rows, columns = (np.linspace(0, 1, x) if isinstance(x, int) else A(x, float) for x in (rows, columns))
    v, u = np.meshgrid(rows, columns, indexing="ij")
    return fn(u.ravel(), v.ravel()).reshape(len(rows), len(columns), 3)


def ball(rig, share, at, r, tex=None, rings=5, sides=8, turn=np.eye(3), number=0.0, color=(0.5, 0.5, 0.5), room=1.0):
    r = A(r if np.ndim(r) else (r, r, r), float)
    v, a, f = [(0, 1, 0)], [(0, 0, 0, number)], []
    for i in range(1, rings):
        t = math.pi * i / rings
        for j in range(sides):
            s = math.tau * j / sides
            v.append((math.sin(t) * math.cos(s), math.cos(t), math.sin(t) * math.sin(s)))
            a.append((i / rings, math.cos(s), math.sin(s), number))
    v.append((0, -1, 0))
    a.append((1, 0, 0, number))
    for j in range(sides):
        e = (j + 1) % sides
        f += [(0, 1 + e, 1 + j), (len(v) - 1, 1 + (rings - 2) * sides + j, 1 + (rings - 2) * sides + e)]
        f += [(1 + i * sides + j, 1 + i * sides + e, 1 + (i + 1) * sides + e, 1 + (i + 1) * sides + j) for i in range(rings - 2)]
    return d.made(rig, share, A(v) * r @ A(turn).T + A(at, float), f, tex, a, color, 180, room=room)


def eyes(rig, head, turn, at, r, look, iris, lid, edge, start=44, under=True, sides=18, bone="head", pupil=(40, 40), wide=66, lights=WET):
    """Both eyes of a head that stands at `head` and is turned by `turn`; at and look are in its own axes, for the left eye."""
    parts, where = [], {}
    for side, s in SIDES:
        flip = A((s, 1, 1))
        c, o = A(head) + turn @ (A(at, float) * flip), unit(turn @ (unit(look) * flip))
        where[side] = (c, o)
        parts += d.eyeball(rig, bone, c, r, o, iris, pupil, wide, sides, glint=False)
        parts += d.glints(rig, bone, c, r, o, [(up, aside * s, size, color) for up, aside, size, color in lights])
        parts.append(d.lid(rig, f"lid_{side}", c, r, o, start, 176, lid, edge, across=8, rows=4, bulge=1.10))
        parts[-1]["lit"] = False
        if under:
            parts.append(d.lid(rig, bone, c, r, o, -50, -130, A(lid) * 1.08, edge, rows=1, bulge=1.055, across=8))
    return parts, where


def shut(where, degrees, slant=0):
    """Turns of both lids: closes them by `degrees`; slant lets the edge fall outwards (shy, not angry)."""
    out = {}
    for side, s in SIDES:
        c, o = where[side]
        t = d.turned(m.blink(world(c), world(o), degrees))
        out[f"lid_{side}"] = d.turns(ink.rot(o, -slant * s) @ t)
    return out


def stance(body, about, trunk, shift, legs, goals, size):
    """Trunk turned by `trunk` about `about` and moved by `shift`, every leg planted: legs = {key: (bones thigh, shin(, foot); joints hip, knee, ankle; way of the knee)},
    goals = {key: how far the ankle moves from its place, or (that, turn of the foot)}. Gives (turns, moves) for the pose; size = studs per unit of the drawing."""
    turns, shift = {body: d.turns(trunk)}, A(shift, float)
    for key, (names, joints, pole) in legs.items():
        goal, sole = goals.get(key, (0, 0, 0)), np.eye(3)
        if len(goal) == 2:
            goal, sole = goal
        out = d.planted((*names, "-")[:3], joints, A(joints[2], float) + A(goal, float), pole, trunk, shift, A(about, float), sole)
        turns.update({n: t for n, t in out.items() if n in names})
    return turns, {body: [float(x) for x in shift * (-size, size, -size)]}


def moved(size, **table):
    """Moves of bones in the axes of the drawing -> studs in the axes of a pose."""
    return {bone: [float(x) for x in A(t, float) * (-size, size, -size)] for bone, t in table.items()}


def ringed(rig, share, fn, around, across, tex, number=0.0, room=1.0, sharp=50):
    """Closed skin: `around` runs round once (its first value is not repeated), `across` from one end to the other, where the form has no thickness.
    fn(u, v) -> (points, values a)."""
    v, x = np.meshgrid(A(across, float), A(around, float), indexing="ij")
    pts, a = fn(x.ravel(), v.ravel())
    r, c = v.shape
    f = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(r - 1) for j in range(c)]
    return d.made(rig, share, pts, f, tex, np.column_stack([a, np.full(len(a), number)]), sharp=sharp, room=room)


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def turn(*steps):
    """turn((X, 10), (Y, 5)) -> rotation in the axes of the drawing: X nose down, Y to its left, Z its left side up; the last one is done first."""
    out = np.eye(3)
    for axis, degrees in steps:
        out = out @ ink.rot(axis, degrees)
    return out


r_ = lambda *steps: d.turns(turn(*steps))


def sided(table):
    """name_ = both sides, the right one mirrored."""
    out = {}
    for bone, (x, y, z) in table.items():
        out.update({bone + "l": [x, y, z], bone + "r": [x, -y, -z]} if bone.endswith("_") else {bone: [x, y, z]})
    return out


def toned(base, n, soft, light=1.2, dark=0.78, up=0.5, down=-0.15):
    """Three calm tones of one colour: what looks up is lighter, what looks down darker, with a crisp uneven border."""
    c = np.tile(A(base, float), (len(n), 1))
    c = lay(c, np.clip(A(base) * light, 0, 1), step(n[:, 2] + 0.22 * soft, up, up + 0.07) * 0.75)
    return lay(c, A(base) * (dark, dark * 0.97, dark * 0.96), step(-n[:, 2] + 0.18 * soft, -down, -down + 0.08) * 0.7)


def run(ident, build, rig_of, middle, reach, face):
    """hero_drawn.main, with an empty rig file for an animal that has none yet."""
    path = m.ROOT / f"world/rigs/{ident}.json"
    if not path.exists():
        like = json.loads((m.ROOT / "world/rigs/wadlo.json").read_text())
        path.write_text(json.dumps({"name": ident, "height": 0, "size": [], "axes": like["axes"], "angles": like["angles"], "bones": [], "poses": {}, "root_offset": {}, "blink": {}, "triangles": 0, "moves": {}}, indent=1))
    d.main(ident, build, rig_of, middle, reach, face)
