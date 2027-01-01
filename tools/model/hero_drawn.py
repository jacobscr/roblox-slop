"""Hero animals built from the shapes of their own drawing (tools/concept/species/<id>.py): what wadlo, lillop and glubbin share.

Everything is described in the axes of the drawing (y up, looks along +z, 1 = 1 stud); world() turns it into Blender axes (looks to -Y).
The drawing can be built in Blender as it is, so the outline of the model is laid over the exact outline of the drawing, from any side.

  blender -b --factory-startup --python tools/model/hero_<id>.py -- OUT_DIR WORD
    ref      the drawing as a mesh (OUT/ref.npz), once
    form     build without texture, pictures form + black           paint   build with texture, pictures done + black
    rig      only the poses anew                                    moods   every pose from four sides
    zoom NAME POSE KIND x,y,z,reach,yaw,pitch ...                   close looks (axes of the drawing)
    same     the cameras of the drawing
  python tools/model/hero_drawn.py OUT_DIR over                     outlines over each other, prints the shared share
  python tools/model/hero_drawn.py OUT_DIR blind                    blind.png: only black shapes, near and tiny
"""
import importlib
import importlib.util
import json
import math
import sys
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
A = np.array


def outline(points, faces, yaw, pitch, scale, eye=0.0, middle=None):
    """Filled shadow of a mesh in the axes of the drawing."""
    from PIL import Image, ImageDraw
    a, b = math.radians(yaw), math.radians(pitch)
    away = A((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)))
    right = A((math.cos(a), 0, -math.sin(a)))
    q = (points - middle) @ np.stack([right, np.cross(away, right), away]).T
    if eye:
        q[:, :2] *= (eye / (eye - q[:, 2]))[:, None]
    flat = np.stack([q[:, 0], -q[:, 1]], 1) * scale + 1000
    image = Image.new("L", (2000, 2000))
    pen = ImageDraw.Draw(image)
    for f in faces:
        pen.polygon([tuple(flat[i]) for i in f], fill=255)
    return np.asarray(image) > 127


def over(folder):
    """ref.npz (the drawing) against poses.npz (the model in its poses)."""
    from PIL import Image
    ref, own = np.load(folder / "ref.npz"), np.load(folder / "poses.npz")
    cells = []
    for name, pose, mine, yaw, pitch, eye in (("front", "rest", "stand", 0, 0, 0), ("side", "rest", "stand", 90, 0, 0), ("top", "rest", "stand", 0, 90, 0), ("slant", "rest", "stand", 42, 10, 14), ("hero", "hero", "drawn", *ref["hero"])):
        a_v, b_v = ref["v_" + pose], own["v_" + (mine if "v_" + mine in own else "stand")]
        middle = (a_v.min(0) + a_v.max(0)) / 2
        scale = 1500 / np.linalg.norm(a_v.max(0) - a_v.min(0))
        a = outline(a_v, ref["f_" + pose], yaw, pitch, scale, eye, middle)
        b = outline(b_v, own["f"], yaw, pitch, scale, eye, middle)
        print(f"{name}: {(a & b).sum() / (a | b).sum():.3f} shared, only drawing {(a & ~b).sum() / a.sum():.3f}, only model {(b & ~a).sum() / a.sum():.3f}")
        cell = np.full((*a.shape, 3), 236, np.uint8)
        cell[a & b], cell[a & ~b], cell[b & ~a] = (88, 92, 96), (226, 120, 40), (40, 120, 210)
        cell = Image.fromarray(cell[250:1750, 250:1750]).resize((700, 700), 3)
        cell.save(folder / f"look/over_{name}.png")
        cells.append(cell)
    sheet = Image.new("RGB", (700 * len(cells), 700))
    for i, c in enumerate(cells):
        sheet.paste(c, (700 * i, 0))
    sheet.save(folder / "over.jpg", quality=92)


def blind(folder, name="blind"):
    """Black shapes: front (head straight), side, three quarters, and the same tiny (60 studs away: about 14 pixels per stud)."""
    from PIL import Image
    own = np.load(folder / "poses.npz")
    f, v = own["f"], own["v_rest"]
    middle = (v.min(0) + v.max(0)) / 2
    scale = 1500 / np.linalg.norm(v.max(0) - v.min(0))
    sheet = Image.new("L", (1800, 820), 222)
    for i, (yaw, pitch) in enumerate(((0, 6), (90, 4), (42, 12))):
        mask = outline((own["v_front"] if "v_front" in own else own["v_stand"]) if i == 0 else v, f, yaw, pitch, scale, 14, middle)
        cell = Image.fromarray(np.where(mask, 10, 222).astype(np.uint8)[250:1750, 250:1750])
        sheet.paste(cell.resize((600, 600), 3), (600 * i, 0))
        small = max(8, int(1500 / scale * 14))
        sheet.paste(cell.resize((small, small), 3), (600 * i + 300 - small // 2, 710 - small // 2))
    sheet.save(folder / f"{name}.png")


if __name__ == "__main__":
    {"over": over, "blind": blind}[sys.argv[2]](Path(sys.argv[1]), *sys.argv[3:])
    sys.exit()

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path += [str(HERE), str(HERE.parent / "concept")]
import hero as h
import kit as k
import meadow_animals_a as m
import species as s


def _ink():
    """The drawing module without the packages that Blender does not have."""
    for name in ("numba", "cv2", "skimage"):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["numba"].njit = lambda *a, **kw: a[0] if a and callable(a[0]) else (lambda f: f)
    sys.modules["skimage"].measure = None
    return importlib.import_module("ink")


ink = _ink()
V, unit, hexa, lay, step = ink.V, h.unit, h.hexa, h.lay, h.step
world = lambda p: np.stack([A(p, float)[..., 0], -A(p, float)[..., 2], A(p, float)[..., 1]], axis=-1)
back = lambda p: np.stack([p[..., 0], p[..., 2], -p[..., 1]], axis=-1)
both = s.both


def reference(ident, folder):
    """The drawing itself as triangles, standing and as in the large picture, at its size in the game."""
    def mesh(blob, cell=0.035):
        v, f = s.skin(blob.d, blob.lo - 0.1, blob.hi + 0.1, 0.025)
        return ink.Mesh(v, np.concatenate([A(f)[:, [0, 1, 2]], A(f)[:, [0, 2, 3]]]), n=np.zeros((len(v), 3)))
    ink.Blob.mesh = mesh
    spec = importlib.util.spec_from_file_location("drawn_" + ident, HERE.parent / "concept/species" / f"{ident}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out, size = {}, 1
    for pose in ("rest", "hero"):
        a = mod.build(pose)
        low, high = a.bounds()
        if pose == "rest":
            axis, want = mod.INFO["fit"]
            size = want / (high - low)[axis]
        v, f, n = [], [], 0
        for p in a.parts:
            v.append(p["mesh"].v * size)
            f.append(p["mesh"].f + n)
            n += len(v[-1])
        out["v_" + pose], out["f_" + pose] = np.concatenate(v), np.concatenate(f)
    view = mod.INFO.get("hero", {})
    np.savez(folder / "ref.npz", **out, hero=A([view.get("yaw", 36), view.get("pitch", 10), view.get("eye", 14)], float), size=size)
    v = out["v_rest"]
    print("BUILT drawing, scale", round(float(size), 4), "low", v.min(0).round(3), "high", v.max(0).round(3))


# Parts in the axes of the drawing ------------------------------------------------------------------------------------------------


def give(rig, share, v):
    """share: bone name, {bone: part} or function of the points (axes of the drawing) -> {bone: values}."""
    if isinstance(share, str):
        share = {share: 1}
    if callable(share):
        share = share(v)
    return rig.only(len(v), **share)


def outward(p):
    """Turns a closed part so that its faces look out: the signed volume has to be positive."""
    q = p["v"][p["f"]] - p["v"].mean(axis=0)
    if np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


def made(rig, share, v, f, tex=None, a=None, color=(0.5, 0.5, 0.5), sharp=40, lit=True, room=1.0):
    """Closed triangles and quads in the axes of the drawing -> part."""
    v = A(v, float)
    p = outward(m.part(world(v), f, color, give(rig, share, v), lit=lit))
    if a is not None:
        p["a"] = A(a, float)
    if tex:
        p["tex"] = tex
    p["room"] = room
    return h.crisp(p, sharp) if sharp < 180 else p


ROUND = lambda m_: np.stack([np.cos(np.arange(m_) / m_ * math.tau), np.sin(np.arange(m_) / m_ * math.tau)], axis=1)


def loft(rig, share, pts, rx, ry, tex=None, n=10, sec=None, up=(0, 1, 0), number=0.0, sharp=40, room=1.0, color=(0.5, 0.5, 0.5), ends=(0.35, 0.35), bend=None, flare=None):
    """ink.loft with few triangles: section `sec` (points x 2, +x side, +y up), half width rx, half height ry (lists, or {place 0..1: value}).
    n = number of rings or the list of places 0..1. a = (along 0..1, section x, section y, number). bend(points) moves the finished points; flare(t, sec) changes the section on the way."""
    sec = ROUND(10) if sec is None else A(sec, float)
    ts = np.linspace(0, 1, n) if isinstance(n, int) else A(n, float)
    n, fine = len(ts), np.round(ts * 240).astype(int)
    c = ink.spline(pts, 241)
    wide, high = (np.interp(ts, list(r), list(r.values())) if isinstance(r, dict) else np.maximum(ink.spline(r, 241)[:, 0], 0)[fine] for r in (rx, ry))
    t, side, top = (q[fine] for q in ink.frames(c, up))
    c = c[fine]
    k_, v, a, f = len(sec), [], [], []
    for i in range(n):
        here = sec if flare is None else flare(ts[i], sec.copy())
        v.append(c[i] + here[:, :1] * wide[i] * side[i] + here[:, 1:] * high[i] * top[i])
        a.append(np.column_stack([np.full(k_, ts[i]), sec, np.full(k_, number)]))
    v, a = np.concatenate([*v, [c[0] - t[0] * high[0] * ends[0]], [c[-1] + t[-1] * high[-1] * ends[1]]]), np.concatenate([*a, [[0, 0, 0, number], [1, 0, 0, number]]])
    for i in range(n - 1):
        for j in range(k_):
            e = (j + 1) % k_
            f.append((i * k_ + j, i * k_ + e, (i + 1) * k_ + e, (i + 1) * k_ + j))
    for j in range(k_):
        e = (j + 1) % k_
        f += [(n * k_, e, j), (n * k_ + 1, (n - 1) * k_ + j, (n - 1) * k_ + e)]
    if bend:
        v = bend(v)
    return made(rig, share, v, f, tex, a, color, sharp, room=room)


def plate(rig, share, grid, thick, tex=None, number=0.0, room=1.0, sharp=50):
    """Thin closed skin from a grid of points (rows x columns x 3). a = (row 0..1, column 0..1, 1 = lower side, number)."""
    grid = A(grid, float)
    r, c = grid.shape[:2]
    n = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    thick = np.broadcast_to(A(thick, float), (r, c))[:, :, None]
    v = np.concatenate([(grid + n * thick / 2).reshape(-1, 3), (grid - n * thick / 2).reshape(-1, 3)])
    i, j = np.meshgrid(np.linspace(0, 1, r), np.linspace(0, 1, c), indexing="ij")
    a = np.concatenate([np.column_stack([i.ravel(), j.ravel(), np.full(r * c, low), np.full(r * c, number)]) for low in (0.0, 1.0)])
    at, f = (lambda y, x, low=0: y * c + x + low * r * c), []
    for y in range(r - 1):
        for x in range(c - 1):
            f += [(at(y, x), at(y + 1, x), at(y + 1, x + 1), at(y, x + 1)), (at(y, x, 1), at(y, x + 1, 1), at(y + 1, x + 1, 1), at(y + 1, x, 1))]
    rim = [(0, x) for x in range(c)] + [(y, c - 1) for y in range(1, r)] + [(r - 1, x) for x in range(c - 2, -1, -1)] + [(y, 0) for y in range(r - 2, 0, -1)]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        f.append((at(*p), at(*q), at(*q, 1), at(*p, 1)))
    return made(rig, share, v, f, tex, a, sharp=sharp, room=room)


def skinned(rig, blob, triangles, tex, region, detail, cell=0.03, soft=0.1, room=1.0, even=True, weigh=None):
    """A melted body (ink.Blob or function in the axes of the drawing) as one skin. region = (low, high) in the axes of the drawing."""
    d = blob.d if hasattr(blob, "d") else blob
    field = lambda p: d(back(p))
    lo, hi = A(region[0], float), A(region[1], float)
    box = ((lo[0], -hi[2], lo[1]), (hi[0], -lo[2], hi[1]))
    p = m.skin(rig, field, triangles, lambda q, n: np.full((len(q), 3), 0.5), box, (lambda q: detail(back(q))), cell, soft, even)
    if weigh:
        p["w"] = give(rig, weigh, back(p["v"]))
    p["tex"], p["a"], p["room"] = tex, np.zeros((len(p["v"]), 4)), room
    return p


def spot(rig, share, ground, start, way, across, long, wide, color, corners=10, lift=0.004):
    """Small crisp sign (nostril, mark) that lies on finished parts: a flat oval, hit from `start` in direction `way`."""
    faces, first = [], 0
    for p in ground:
        faces.append(p["f"] + first)
        first += len(p["v"])
    tree = BVHTree.FromPolygons([tuple(q) for q in np.concatenate([p["v"] for p in ground])], [tuple(int(i) for i in f) for f in np.concatenate(faces)])
    at, n, _, _ = tree.ray_cast(Vector(world(A(start, float))), Vector(world(unit(way))))
    if at is None:
        raise RuntimeError("no skin that way")
    at, n = A(at), A(n)
    x = world(A(across, float))
    x = unit(x - n * (x @ n))
    y = np.cross(n, x)
    ring = []
    for i in range(corners):
        t = i / corners * math.tau
        near, _, _, _ = tree.find_nearest(Vector(at + x * math.cos(t) * long + y * math.sin(t) * wide))
        ring.append(A(near) + n * lift)
    v = [at + n * lift * 1.5, *ring]
    p = m.part(v, [(0, 1 + i, 1 + (i + 1) % corners) for i in range(corners)], color, give(rig, share, back(A(v))), [n] * len(v), lit=False)
    p["room"] = 2
    return p


def eyeball(rig, bone, at, r, out, iris, pupil=(30, 30), wide=60, sides=16, glint=True, room=2.5):
    parts = m.eye(rig, bone, world(A(at, float)), r, world(unit(out)), iris, pupil, wide, sides, glint=glint)
    for p in parts:
        p["room"] = room
    return parts


def glints(rig, bone, at, r, out, lights, corners=11):
    """Wet lights on an eye at +x: lights = [(up, outward, size, color)]."""
    parts = []
    for high, aside, size, color in lights:
        way = unit(world(unit(out)) + A((aside, 0, high)))
        x = unit(np.cross((0, 0, 1), way))
        y = np.cross(way, x)
        ring = [world(A(at, float)) + unit(way + (x * math.cos(i / corners * math.tau) + y * math.sin(i / corners * math.tau)) * size) * r * 1.012 for i in range(corners)]
        parts.append(m.part(ring, [tuple(range(corners))], color, rig.only(corners, **{bone: 1}), [way] * corners, lit=False))
        parts[-1]["room"] = 2
    return parts


def lid(rig, bone, at, r, out, start, end, color, edge, across=8, rows=3, room=1.5, **kw):
    p = m.visor(rig, bone, world(A(at, float)), r, world(unit(out)), start, end, color, edge, across=across, rows=rows, **kw)
    p["room"] = room
    return p


def closing(at, out, degrees, names=("lid_l", "lid_r")):
    """Turns that close an eye at +x (the animal's left) and its mirror image."""
    w, o = world(A(at, float)), world(unit(out))
    flip = A((-1, 1, 1))
    return {names[0]: m.blink(w, o, degrees), names[1]: m.blink(w * flip, o * flip, degrees)}


def droop(at, out, degrees, slant, names=("lid_l", "lid_r")):
    """Half closed lids whose edge falls outwards by `slant` degrees: a shy, soft look instead of a flat, angry one."""
    low, o = closing(at, out, degrees, names), unit(out)
    roll = ink.rot(o, -slant)
    left = turned(low[names[0]])
    x = turns(roll @ left)
    flip = np.diag([-1.0, 1, 1])
    return {names[0]: x, names[1]: turns(flip @ roll @ left @ flip)}


def turns(r):
    """Rotation in the axes of the drawing -> angles for a pose (the drawing looks to +z, Roblox to -z)."""
    flip = np.diag([-1.0, 1, -1])
    return m.angles(flip @ r @ flip)


def between(a, b):
    """Shortest turn that brings direction a onto b."""
    a, b = unit(a), unit(b)
    c, s_ = float(a @ b), np.cross(a, b)
    x = A([[0, -s_[2], s_[1]], [s_[2], 0, -s_[0]], [-s_[1], s_[0], 0]])
    return np.eye(3) + x + x @ x / (1 + c) if c > -0.9999 else -np.eye(3)


def planted(names, joints, goal, pole, trunk=np.eye(3), shift=(0, 0, 0), about=(0, 0, 0), sole=np.eye(3)):
    """Turns of a leg of two bones and a foot, so that the ankle lands on `goal` although the trunk is turned (`trunk`, about the joint `about`)
    and moved by `shift`. joints = hip, knee, ankle; pole = direction in which the knee goes; sole = turn of the foot in the world."""
    hip, knee, ankle = (A(q, float) for q in joints)
    aim = trunk.T @ (A(goal, float) - A(shift, float) - about) + about - hip
    a, b = np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee)
    far = min(np.linalg.norm(aim), (a + b) * 0.995)
    way = unit(aim)
    bow = trunk.T @ A(pole, float)
    bow = unit(bow - way * (bow @ way))
    c = np.clip((a * a + far * far - b * b) / (2 * a * far), -1, 1)
    knee_to = way * a * c + bow * a * math.sqrt(1 - c * c)
    upper = between(knee - hip, knee_to)
    lower = between(upper @ (ankle - knee), way * far - knee_to) @ upper
    return {names[0]: turns(upper), names[1]: turns(upper.T @ lower), names[2]: turns(lower.T @ trunk.T @ sole)}


def turned(r):
    """Angles of a pose -> rotation in the axes of the drawing."""
    flip = np.diag([-1.0, 1, -1])
    return flip @ m.turning(r) @ flip


# Build, rig file, pictures ---------------------------------------------------------------------------------------------------------


def room_of(all_):
    out = np.ones(len(all_["f"]))
    for i, part in enumerate(all_["parts"]):
        mine, room = all_["kind"] == i, part.get("room", 1.0)
        out[mine] = room(back(all_["v"][all_["f"][mine]].mean(axis=1))) if callable(room) else room
    return out


def finish(ident, folder, rig, parts, glow, height, paint=True, size=1024, reach=0.4, strength=0.7, scale=None):
    """Texture, size, files: <id>_skin.json / .png / _glow_skin.json. Ground = lowest point of the skin."""
    import hero_solmellow as sol
    all_ = h.whole(parts)
    shine = h.whole(glow) if glow else None
    if paint:
        sol.DENSITY["of"] = room_of
        plain, h.unwrap = h.unwrap, lambda a_, size_, *_: sol.roomy_unwrap(a_, size_)
        uv, colors = h.bake(all_, size, folder / f"{ident}_skin.png", reach, strength)
        h.unwrap = plain
    low = all_["v"][:, 2].min()
    grow = scale or height / (all_["v"][:, 2].max() - low)
    for q in (all_["v"], rig.joint, *([shine["v"]] if glow else [])):
        q -= (0, 0, low)
        q *= grow
    spread = np.concatenate([all_["v"], shine["v"]]) if glow else all_["v"]
    extent = spread.max(axis=0) - spread.min(axis=0)
    info = {"species": ident, "height": height, "triangles": len(all_["f"]) + (len(shine["f"]) if glow else 0), "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    if paint:
        h.export(folder, f"{ident}_skin", all_, uv, colors, rig, {**info, "material": "SmoothPlastic"})
    else:
        (folder / f"{ident}_skin.json").write_text(json.dumps(m.to_json(f"{ident}_skin", all_, rig, info), separators=(",", ":")))
    if glow:
        (folder / f"{ident}_glow_skin.json").write_text(json.dumps(m.to_json(f"{ident}_glow_skin", shine, rig, {**info, "material": "Neon"}), separators=(",", ":")))
    per = {}
    for p in parts:
        per[p.get("name", "?")] = per.get(p.get("name", "?"), 0) + len(p["f"])
    print("BUILT", info, "scale", round(float(grow), 4), "low", round(float(low), 4), "bones", len(rig.names), "parts", per, "glow", len(shine["f"]) if glow else 0)


def layers(ident, folder):
    out = [json.loads((folder / f"{ident}_skin.json").read_text())]
    if (folder / f"{ident}_glow_skin.json").exists():
        out.append(json.loads((folder / f"{ident}_glow_skin.json").read_text()))
    return out


def write_rig(ident, folder, why, poses, moves, blink, soles, lift=None, extra=None, on=None):
    """Keeps the form of the present file in world/rigs. `soles` = bones that stand; every pose is set on the ground with them
    (on[pose] = other bones for this pose, lift[pose] adds to it).
    `extra` = poses only for pictures ("drawn" = the large picture of the sheet)."""
    data, extra = layers(ident, folder), extra or {}
    old = json.loads((m.ROOT / f"world/rigs/{ident}.json").read_text())
    names = [b["name"] for b in data[0]["bones"]]
    unknown = {b for pose in [*poses.values(), *extra.values(), *moves.values(), blink] for b in pose} - set(names)
    if unknown:
        raise RuntimeError(f"no such bones: {unknown}")
    main_ = A([w[0][0] - 1 for w in data[0]["w"]])
    stands = {pose: np.isin(main_, [names.index(n) for n in (on or {}).get(pose, soles)]) for pose in {**poses, **extra}}
    root, shapes = {}, {}
    for pose, table_ in {**poses, **extra}.items():
        at, _ = m.posed(data[0], table_, (0, 0, 0), moves.get(pose))
        root[pose] = [0, round(float(-at[stands[pose], 1].min() + (lift or {}).get(pose, 0)), 3), 0]
        per = {n: round(float(at[main_ == names.index(n), 1].min() + root[pose][1]), 3) for n in soles if (main_ == names.index(n)).any()}
        print("BUILT pose", pose, "lift", root[pose][1], "lowest", round(float(at[:, 1].min()) + root[pose][1], 3), "feet", per)
        shapes["v_" + pose] = np.concatenate([m.posed(d, table_, root[pose], moves.get(pose))[0] for d in data]) * (-1, 1, -1)
    f, n = [], 0
    for d in data:
        f.append(A(d["f"])[:, :3] + n)
        n += len(d["v"])
    np.savez(folder / "poses.npz", v_stand=np.concatenate([A(d["v"], float) for d in data]) * (-1, 1, -1), f=np.concatenate(f), **shapes)
    joints = {b["name"]: b["joint"] for b in data[0]["bones"]}
    parents = {b["name"]: names[b["parent"] - 1] if b["parent"] > 0 else None for b in data[0]["bones"]}
    if isinstance(old["bones"], dict):
        bones = {n: {"parent": parents[n], "joint": joints[n], "for": why[n]} for n in names}
    else:
        bones = [{"name": n, "parent": parents[n], "joint": joints[n], "purpose": why[n]} for n in names]
    clean = {name: {b: [round(float(x), 1) + 0.0 for x in t] for b, t in t_.items()} for name, t_ in poses.items()}
    info = data[0]["info"]
    old.update(height=info["height"], size=info["size"], triangles=info["triangles"], bones=bones, poses=clean, blink=blink, moves=moves)
    old["root_move" if "root_move" in old else "root_offset"] = {p: root[p] for p in poses}
    if "meshes" in old:
        old["meshes"] = [d["name"] for d in data]
    (folder / f"{ident}_rig.json").write_text(json.dumps(old, indent=1))
    (folder / "extra.json").write_text(json.dumps({p: {"turns": t, "root": root[p]} for p, t in extra.items()}))


def table(ident, folder, pose):
    rig = json.loads((folder / f"{ident}_rig.json").read_text())
    extra = json.loads((folder / "extra.json").read_text())
    root = rig.get("root_move") or rig.get("root_offset")
    if pose == "stand":
        return {}, (0, 0, 0), None
    if pose == "blink":
        now = dict(rig["poses"]["rest"])
        for bone, t in rig["blink"].items():
            now[bone] = [float(x) for x in A(now.get(bone, (0, 0, 0)), float) + A(t)]
        return now, root["rest"], rig["moves"].get("rest")
    if pose in extra:
        return extra[pose]["turns"], extra[pose]["root"], rig["moves"].get(pose)
    return rig["poses"][pose], root[pose], rig["moves"].get(pose)


def shoot(ident, folder, pose, kind, views, size=480, ortho=False):
    """views = [(file name, x, y, z, reach, yaw, pitch)], axes of the drawing. kind: done form night black."""
    k.reset()
    scene, camera = h.stage(night=kind == "night")
    floor = next(o for o in bpy.data.objects if o.type == "MESH")
    for d in layers(ident, folder):
        ob = h.stand(d, *table(ident, folder, pose))
        ob.data.materials.clear()
        if kind == "black":
            mat = h.flat_stuff((0, 0, 0))
        elif "glow" in d["name"]:
            mat = h.stuff("Glow", vertex=True, shine=2.4 if kind == "night" else 1.1)
        elif kind == "form" or "uv" not in d:
            mat = h.stuff("Clay", (0.42, 0.41, 0.39))
        else:
            mat = h.stuff("Paint", picture=folder / f"{ident}_skin.png")
        ob.data.materials.append(mat)
    if kind == "black":
        sky = scene.world.node_tree.nodes["Background"]
        sky.inputs[0].default_value, sky.inputs[1].default_value = (0.9, 0.9, 0.88, 1), 1
    for name, x, y, z, reach, yaw, pitch in views:
        floor.hide_render = kind == "black" or pitch < 0 or ortho
        if ortho:
            a, b = math.radians(yaw), math.radians(pitch)
            away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
            camera.data.type, camera.data.ortho_scale = "ORTHO", reach * 2
            camera.location = Vector((x, -z, y)) + away * 12
            camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
            scene.render.resolution_x = scene.render.resolution_y = size
            scene.render.filepath = str(folder / "look" / f"{name}.png")
            bpy.ops.render.render(write_still=True)
        else:
            h.around(scene, camera, (x, -z, y), reach, [(name, yaw, pitch)], size, lambda n: folder / "look" / f"{n}.png")


def main(ident, build, rig_of, middle, reach, face):
    """build(folder, paint), rig_of(folder); middle and reach of the whole animal, face = (x, y, z, reach, yaw, pitch)."""
    words = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(words[0])
    (folder / "look").mkdir(parents=True, exist_ok=True)
    word = words[1] if len(words) > 1 else "paint"
    if word == "ref":
        return reference(ident, folder)
    if word in ("form", "paint"):
        build(folder, word == "paint")
    if word in ("form", "paint", "rig"):
        rig_of(folder)
    if word in ("form", "paint"):
        kind = "form" if word == "form" else "done"
        shoot(ident, folder, "rest", kind, [(f"{ident}_{kind}_{n}", *middle, reach, yaw, pitch) for n, yaw, pitch in h.SIDES] + [(f"{ident}_{kind}_face", *face)])
        shoot(ident, folder, "rest", "black", [(f"{ident}_black_{n}", *middle, reach, yaw, pitch) for n, yaw, pitch in h.BLACK])
    if word == "far":
        shoot(ident, folder, "rest", "done", [(f"{ident}_far_{n}", *middle, reach * 5, yaw, pitch) for n, yaw, pitch in h.BLACK])
    if word == "moods":
        for pose in words[2:] or ("curious", "shy", "step", "blink"):
            shoot(ident, folder, pose, "done", [(f"mood_{pose}_{n}", *middle, reach, yaw, pitch) for n, yaw, pitch in (h.SIDES[0], h.SIDES[1], h.SIDES[2], h.SIDES[4])])
    if word == "zoom":
        name, pose, kind = words[2:5]
        shoot(ident, folder, pose, kind, [(f"zoom_{name}_{i}", *map(float, v.split(","))) for i, v in enumerate(words[5:])], 560)
    if word == "same":
        ref = np.load(folder / "ref.npz")
        for pose, mine, views in (("rest", "stand", ((0, 0), (90, 0), (180, 0))), ("hero", "drawn", (tuple(ref["hero"][:2]),))):
            v = ref["v_" + pose]
            mid, wide = (v.min(0) + v.max(0)) / 2, np.linalg.norm(v.max(0) - v.min(0)) * (0.48 if pose == "rest" else 0.42)
            shoot(ident, folder, mine, "done", [(f"same_{pose}_{int(a)}", *mid, wide, a, b) for a, b in views], 700, ortho=True)
