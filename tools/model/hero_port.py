"""Hero animals taken straight from the code of their drawing (tools/concept/species/<id>.py): boldozy, kitelo, melodune, duskaboo, mirajoo.

The drawing builds every part from a formula (blob, loft, skin of u and v, ball). Here the same formulas are asked again with few points, and the
paint functions of the drawing are asked for every texel. So outline and pattern are those of the drawing, only the triangles are ours.
hero_drawn.py does the rest (texture, files, pictures). A species file says per part: how fine, which bone, left out or built anew.
"""
import importlib.util
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_drawn as d
import meadow_animals_a as m
from hero_drawn import V, back, hexa, ink, lay, step, unit, world

A = np.array
FLIP = A([-1.0, 1, -1])  # drawing <-> Roblox

# The drawing module without numba ------------------------------------------------------------------------------------------------


def _hash(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _noise(p):
    i = np.floor(p).astype(np.int64)
    u = p - i
    u = u * u * (3 - 2 * u)
    out = np.zeros(len(p))
    for a in range(2):
        for b in range(2):
            for c in range(2):
                out += _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c) * (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
    return out


def _cells(p):
    i = np.floor(p).astype(np.int64)
    f1, f2, own = np.full(len(p), 9.0), np.full(len(p), 9.0), np.zeros(len(p))
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                I, J, K = i[:, 0] + a, i[:, 1] + b, i[:, 2] + c
                e = np.sqrt((I + 0.1 + 0.8 * _hash(I, J, K) - p[:, 0]) ** 2 + (J + 0.1 + 0.8 * _hash(J + 91, K, I) - p[:, 1]) ** 2 + (K + 0.1 + 0.8 * _hash(K + 37, I, J) - p[:, 2]) ** 2)
                near = e < f1
                f2 = np.where(near, f1, np.minimum(f2, e))
                own = np.where(near, _hash(I + 7, J + 3, K + 5), own)
                f1 = np.where(near, e, f1)
    return f1, f2, own


ink._noise, ink._cells = _noise, _cells
ink.Mesh.recipe, ink.Mesh.way = None, ()
_raw = {n: getattr(ink, n) for n in ("loft", "skin", "ball", "lid", "prism")}
_move, _mirrored, _add = ink.Mesh.move, ink.Mesh.mirrored, ink.Animal.add


def _keep(kind, names):
    def f(*args, **kw):
        out = _raw[kind](*args, **kw)
        out.recipe, out.way = (kind, {**dict(zip(names, args)), **kw}), ()
        return out
    return f


ink.loft = _keep("loft", ("pts", "rx", "ry", "up", "n", "m", "shape", "twist", "mod", "tip"))
ink.skin = _keep("skin", ("fn", "nu", "nv", "closed"))
ink.ball = _keep("ball", ("c", "r", "R", "n"))
ink.lid = _keep("lid", ("c", "r", "R", "tilt", "open_", "thick"))
ink.prism = _keep("prism", ())


def _moved(self, t=(0, 0, 0), r=None, about=(0, 0, 0), s=1.0):
    out = _move(self, t, r, about, s)
    out.recipe, out.way = self.recipe, (*self.way, (A(t, float), np.eye(3) if r is None else A(r), A(about, float), s))
    return out


def _mirror(self):
    out = _mirrored(self)
    out.recipe, out.way = self.recipe, (*self.way, "mirror")
    return out


def _blob_mesh(self, cell=0.035):
    cell = max(cell, 0.03)
    v, f = d.s.skin(self.d, self.lo - 0.1, self.hi + 0.1, cell)
    f = A(f)
    e = np.eye(3) * 0.01
    n = unit_rows(np.stack([self.d(v + q) - self.d(v - q) for q in e], axis=1))
    out = ink.Mesh(v, np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]), n=n)
    out.recipe, out.way = ("blob", {"blob": self}), ()
    return out


def _named(self, mesh, paint, group=None, **kw):
    first = len(self.parts)
    _add(self, mesh, paint, group=group, **kw)
    for p in self.parts[first:]:
        p["label"] = str(group)
    return self


unit_rows = lambda q: q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)
ink.Mesh.move, ink.Mesh.mirrored, ink.Blob.mesh, ink.Animal.add = _moved, _mirror, _blob_mesh, _named


def drawing(ident, pose="rest"):
    spec = importlib.util.spec_from_file_location("port_" + ident, d.HERE.parent / "concept/species" / f"{ident}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, mod.build(pose)


def size_of(mod, animal):
    """Scale of the drawing in the game, and the height that comes out."""
    low, high = animal.bounds()
    axis, want = mod.INFO["fit"]
    return want / (high - low)[axis]


d.s.auto_box = lambda sdf, low, high, step=0.12: (A(low, float), A(high, float))  # its coarse search misses thin wrists; the boxes here are tight anyway


# Same formula, few points ---------------------------------------------------------------------------------------------------------


def forward(p, way):
    for w in way:
        if isinstance(w, str):
            p = p * (-1, 1, 1)
        else:
            t, r, about, s = w
            p = ((p - about) * s) @ r.T + about + t
    return p


def backward(p, way):
    for w in reversed(way):
        if isinstance(w, str):
            p = p * (-1, 1, 1)
        else:
            t, r, about, s = w
            p = ((p - about - t) @ r) / s + about
    return p


def normals(p, angle):
    """Like hero.crisp, but points in the same place count as one: no seam where u runs from 1 to 0."""
    v, f = p["v"], p["f"]
    across = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    face = unit_rows(across)
    _, same = np.unique(np.round(v / 1e-4).astype(np.int64), axis=0, return_inverse=True)
    same = same.reshape(-1)
    around = {}
    for i, q in enumerate(f):
        for j in q:
            around.setdefault(same[j], []).append(i)
    around = {j: A(q) for j, q in around.items()}
    limit = math.cos(math.radians(angle))
    old, way, new, made = [], [], np.zeros_like(f), {}
    for i, q in enumerate(f):
        for c, j in enumerate(q):
            near = around[same[j]]
            near = near[face[near] @ face[i] > limit]
            n = unit(across[near].sum(axis=0)) if len(near) else face[i]
            key = (int(j), *np.round(n, 2))
            if key not in made:
                made[key] = len(old)
                old.append(j)
                way.append(n)
            new[i, c] = made[key]
    return {**p, "v": v[old], "f": new, "n": A(way), "c": p["c"][old], "w": p["w"][old], "a": p["a"][old]}


def mesh(rig, share, v, f, a, tex, sharp=40, room=1.0, name="?", flip=None):
    if getattr(share, "of_uv", False):  # weights from the place in the skin (u, v) instead of the place in space
        share = (lambda q, g=share: g(A(a, float)))
    p = m.part(world(v), f, (0.5, 0.5, 0.5), d.give(rig, share, A(v, float)))
    p["a"] = A(a, float)
    area = np.linalg.norm(np.cross(p["v"][p["f"][:, 1]] - p["v"][p["f"][:, 0]], p["v"][p["f"][:, 2]] - p["v"][p["f"][:, 0]]), axis=1)
    p["f"] = p["f"][area > 1e-8]
    if flip is None:
        p = d.outward(p)
    elif flip:
        p["f"] = p["f"][:, ::-1]
    p = normals(p, sharp)
    p["tex"], p["room"], p["name"] = tex, room, name
    return p


def quads(r, c, first=0, turn=False):
    i, j = np.meshgrid(np.arange(r - 1), np.arange(c - 1), indexing="ij")
    at = (first + i * c + j).ravel()
    q = np.stack([at, at + c, at + c + 1, at + 1], axis=1)
    return [tuple(x) for x in (q[:, ::-1] if turn else q)]


def grid_loft(rec, way, n, mm):
    """n = number of rings or list of places, mm = corners. Returns points, faces, a = (u, v)."""
    shape, up = rec.get("shape", "round"), rec.get("up", (0, 1, 0))
    ts = np.linspace(0, 1, n) if isinstance(n, int) else A(n, float)
    rx, ry = rec["rx"], rec.get("ry")
    ry = rx if ry is None else ry
    c = ink.spline(rec["pts"], 241)
    fine = np.round(ts * 240).astype(int)
    wide, high = (np.maximum(ink.spline(r, 241)[:, 0], 0)[fine] for r in (rx, ry))
    t, side, top = (q[fine] for q in ink.frames(c, up))
    c = c[fine]
    if shape == "round":
        us = np.linspace(0, 1, mm + 1)
        sec = np.stack([np.cos(us * math.tau), np.sin(us * math.tau)], axis=1)
    else:
        sec = ink.SECTION[shape]
        sec = np.concatenate([sec, sec[:1]])
        us = np.linspace(0, 1, len(sec))
    k_ = len(sec)
    tw = np.radians(ts * rec.get("twist", 0.0))
    v, a = [], []
    for i, x in enumerate(ts):
        s_, o = side[i] * math.cos(tw[i]) + top[i] * math.sin(tw[i]), top[i] * math.cos(tw[i]) - side[i] * math.sin(tw[i])
        g = np.ones(k_) if rec.get("mod") is None else rec["mod"](x, us % 1) * np.ones(k_)
        v.append(c[i] + (sec[:, :1] * wide[i] * s_ + sec[:, 1:] * high[i] * o) * g[:, None])
        a.append(np.stack([us, np.full(k_, x)], axis=1))
    tip = 0.35 if rec.get("tip", True) else 0
    f = quads(len(ts), k_)
    first = len(ts) * k_
    v += [[c[0] - t[0] * wide[0] * tip], [c[-1] + t[-1] * wide[-1] * tip]]
    a += [[[0.5, 0]], [[0.5, 1]]]
    for j in range(k_ - 1):
        f += [(first, j, j + 1), (first + 1, first - k_ + j + 1, first - k_ + j)]
    return forward(np.concatenate(v), way), f, np.concatenate(a)


def grid_skin(rec, way, us, vs, thick=0.0):
    us = np.linspace(0, 1, us) if isinstance(us, int) else A(us, float)
    vs = np.linspace(0, 1, vs) if isinstance(vs, int) else A(vs, float)
    u, v = np.meshgrid(us, vs, indexing="ij")
    p = forward(A(rec["fn"](u.ravel(), v.ravel()), float), way)
    a = np.stack([u.ravel(), v.ravel()], axis=1)
    r, c = len(us), len(vs)
    if not thick:
        return p, quads(r, c), a
    g = p.reshape(r, c, 3)
    n = unit_rows(np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))).reshape(-1, 3)
    hi, lo, count = p + n * thick / 2, p - n * thick / 2, r * c
    f = quads(r, c) + quads(r, c, count, True)
    at = lambda y, x: y * c + x
    rim = [at(0, x) for x in range(c)] + [at(y, c - 1) for y in range(1, r)] + [at(r - 1, x) for x in range(c - 2, -1, -1)] + [at(y, 0) for y in range(r - 2, 0, -1)]
    f += [(p_, q_, q_ + count, p_ + count) for p_, q_ in zip(rim, rim[1:] + rim[:1])]
    return np.concatenate([hi, lo]), f, np.concatenate([a, a])


def painter(animal, paint, colours, tag=0.0, relief=None, more=None, way=(), low=0.10):
    """Paint of the drawing -> tex for hero.bake: flat colour fields, two calm steps of light, a little grain."""
    table = A([colours.get(n) if n in colours else hexa(animal.palette[n].lstrip("#")) if n in animal.palette else hexa(animal.glow.lstrip("#")) if n == "glow" else hexa("1D1719") if n == "ink" else hexa("F4EFE2") for n in animal.names])

    def tex(p, n, a):
        q, nn = back(p), back(n)
        P = ink.Px(animal, p=q, n=nn, u=a[:, 0], v=a[:, 1], tag=np.full(len(p), tag), rest=a[:, 2:5], back=np.zeros(len(p), bool))
        ids = A(paint(P)) if callable(paint) else P.full(paint)
        if ids.dtype.kind in "US":
            ids = A([animal.i(x) for x in ids])
        c = table[ids.astype(int)]
        soft, fine = h.noise(p, 2.4, 4), h.noise(p, 11.0, 9, 2)
        up = nn[:, 1] + 0.20 * soft
        c = lay(c, c * (1.17, 1.14, 1.08) + 0.012, step(up, 0.50, 0.58) * 0.75)
        c = lay(c, c * (0.80, 0.78, 0.84), step(-up, 0.20, 0.30) * 0.75)
        c = c * (1 + low * 0.7 * soft + 0.05 * fine)[:, None]
        if relief is not None:
            b = relief(backward(q, way))
            b = (b - b.min()) / max(b.max() - b.min(), 1e-9)
            c = c * (0.70 + 0.38 * b)[:, None]
        return more(c, P, ids) if more else c
    return tex


def port(rig, animal, plan, colours=None, more=None):
    """plan(name, label, number in this name and label, recipe) -> None (left out) or dict:
    share, n, m (lofts) / us, vs, thick (skins) / m (balls) / tri, detail, cell, even, soft, damp (blobs), sharp, room, paint."""
    out, seen, colours = [], {}, colours or {}
    for p in animal.parts:
        me, key = p["mesh"], (p["name"], p["label"])
        number = seen[key] = seen.get(key, -1) + 1
        kind, rec = me.recipe
        want = plan(p["name"], p["label"], number, kind, me)
        if want is None:
            continue
        label = want.get("name", p["name"])
        args = dict(sharp=want.get("sharp", 42), room=want.get("room", 1.0), name=label)
        blob = rec.get("blob") if kind == "blob" else None
        tex = painter(animal, want.get("paint", p["paint"]), {**colours, **want.get("colours", {})}, float(me.tag[0]) if len(me.tag) else 0.0, blob.bump if blob and want.get("relief", True) else None, want.get("more", more), me.way, want.get("low", 0.10))
        if kind == "blob":
            bump, damp, ops = blob.bump, want.get("damp", 1.0), blob.ops
            blob.ops = ops[: want["ops"]] + [q for q in ops[want["ops"] :] if want.get("ground") and "y" in q[0].__code__.co_freevars] if "ops" in want else ops
            blob.bump = (lambda q, b=bump: b(q) * damp) if bump else None
            field = lambda q, w=me.way, b=blob: b.d(backward(q, w))
            corners = forward(A([(x, y, z) for x in (blob.lo[0], blob.hi[0]) for y in (blob.lo[1], blob.hi[1]) for z in (blob.lo[2], blob.hi[2])]), me.way)
            part = d.skinned(rig, field, want["tri"], tex, want.get("region", (corners.min(0) - 0.1, corners.max(0) + 0.1)), want.get("detail", lambda q: np.zeros(len(q))), cell=want.get("cell", 0.03), soft=want.get("soft", 0.1), room=args["room"], even=want.get("even", False), weigh=want["share"] if callable(want["share"]) else (lambda q, s_=want["share"]: {s_: 1} if isinstance(s_, str) else s_))
            blob.bump, blob.ops = bump, ops
            part["a"], part["name"] = np.zeros((len(part["v"]), 5)), label
            out.append(part)
            continue
        if kind == "loft":
            if "fat" in want:
                rec = {**rec, "rx": [x * want["fat"] for x in rec["rx"]]}
            v, f, a = grid_loft(rec, me.way, want.get("n", 6), want.get("m", 8))
        elif kind == "skin":
            v, f, a = grid_skin({**rec, "fn": want.get("fn", rec["fn"])}, me.way, want["us"], want["vs"], want.get("thick", 0.0))
        elif kind == "ball":
            r = V(*(rec["r"] if np.ndim(rec["r"]) else (rec["r"],) * 3))
            R = np.eye(3) if rec.get("R") is None else rec["R"]
            k_ = want.get("m", 8)
            one = lambda u, w: np.stack([np.sin(w * np.pi) * np.sin(u * math.tau), np.cos(w * np.pi), np.sin(w * np.pi) * np.cos(u * math.tau)], axis=-1)
            u, w = np.meshgrid(np.linspace(0, 1, k_ + 1), np.linspace(0, 1, max(k_ // 2, 3) + 1), indexing="ij")
            rest = one(u.ravel(), w.ravel())
            v, f = forward((rest * r) @ R.T + V(*rec["c"]), me.way), quads(*u.shape)
            a = np.column_stack([u.ravel(), w.ravel(), rest])
        else:
            v, f, a = me.v, [tuple(q) for q in me.f], me.uv
        if a.shape[1] < 5:
            a = np.column_stack([a, np.zeros((len(a), 5 - a.shape[1]))])
        out.append(mesh(rig, want["share"], v, f, a, tex, **args))
    return out


def cones(blob, first, last=None):
    """The round cones of a melted body as (a, radius, b, radius): thin fingers and toes are built as lofts, a melted skin loses them."""
    out = []
    for f, _, _ in blob.ops[first:last]:
        have = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__ or ())))
        if "ra" in have:
            a, ab, _ = f.__defaults__
            out.append((a, float(have["ra"]), a + ab, float(have["rb"])))
    return out


def fingers(rig, animal, me, first, share, paint, joints=2, m_=5, colours=None, **kw):
    """Chains of `joints` cones from number `first` on -> one loft each. share = bone or function(number of the finger)."""
    c, out = cones(me.recipe[1]["blob"], first), []
    for i in range(0, len(c) - joints + 1, joints):
        pts = [c[i][0], *(q[2] for q in c[i : i + joints])]
        r = [c[i][1], *(q[3] for q in c[i : i + joints])]
        v, f, a = grid_loft({"pts": pts, "rx": r, "ry": r, "tip": True}, me.way, joints * 2 if joints > 1 else 3, m_)
        out.append(mesh(rig, share(i // joints) if callable(share) else share, v, f, np.column_stack([a, np.zeros((len(a), 3))]), painter(animal, paint, colours or {}, way=me.way), **{"sharp": 75, "name": "finger", **kw}))
    return out


def along(poly, bones, soft=0.12):
    """Weights along a line: bones = [first, (place 0..1, next), ...]; they flow into each other over `soft` studs of the drawing."""
    poly = A(poly, float)
    long = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    start = np.concatenate([[0], np.cumsum(long)])

    def f(q):
        best, s_ = np.full(len(q), 1e9), np.zeros(len(q))
        for i, l in enumerate(long):
            w = (poly[i + 1] - poly[i]) / l
            t = (q - poly[i]) @ w
            if 0 < i:
                t = np.maximum(t, 0)
            if i < len(long) - 1:
                t = np.minimum(t, l)
            far = np.linalg.norm(q - poly[i] - t[:, None] * w, axis=1)
            near = far < best
            best, s_ = np.where(near, far, best), np.where(near, start[i] + t, s_)
        out, left = {}, np.ones(len(q))
        for (place, _), name in zip(bones[1:] + [(9, None)], [bones[0]] + [b[1] for b in bones[1:]]):
            go = step(s_, place * start[-1] - soft, place * start[-1] + soft) if place < 9 else np.zeros(len(q))
            out[name] = out.get(name, 0) + left * (1 - go)
            left = left * go
        return out
    return f


def eyes(rig, bone, c, r, R, iris, pupil, lids, colour, edge, start=30, wide=58, sides=14, lower=-62, only_left=False, name="eyes", bulge=1.13, rim=True):
    """One eye at any place: ball with a built pupil, one light, a lid that closes, a lower lid. lids = bone of the upper lid."""
    out = R @ V(0, 0, 1)
    parts = d.eyeball(rig, bone, c, r, out, iris, pupil, wide, sides, glint=False)
    sg = 1 if c[0] >= 0 else -1
    parts += d.glints(rig, bone, c, r, out, [(0.42, 0.22 * sg, 0.17, (0.92, 0.92, 0.86))], 8)
    up = d.lid(rig, lids, c, r, out, start, 176, colour, edge, across=7, rows=5, bulge=bulge)
    up["lit"] = False
    parts.append(up)
    parts.append(d.lid(rig, bone, c, r, out, lower, -140, colour, edge, rows=1, bulge=bulge - 0.04, across=6))
    for p in parts:
        p["name"] = name
    return parts


def of_uv(f):
    """Marks a function of the surface values a = (u, v, ...) -> {bone: weight}."""
    f.of_uv = True
    return f


def close(c, R, degrees, name):
    return {name: m.blink(world(A(c, float)), world(unit(R @ V(0, 0, 1))), degrees)}


def glowing(rig, share, v, f, colour, flip=False, name="glow"):
    """Part of the glow mesh: plain colour, no texture. colour = one or one per point."""
    p = m.part(world(v), f, colour, d.give(rig, share, A(v, float)), lit=False)
    if flip:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["name"] = name
    return p


# Poses from places ------------------------------------------------------------------------------------------------------------------


def rigid(a, b, w):
    """Best turn and shift that bring points a to b (weights w)."""
    w = w / w.sum()
    ca, cb = w @ a, w @ b
    u, _, vt = np.linalg.svd(((a - ca) * w[:, None]).T @ (b - cb))
    r = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
    return r, cb - r @ ca


def local(rig_bones, goals, scale):
    """goals = {bone: (turn, shift) of the whole animal in the axes of the drawing: x -> turn x + shift}; bones not named go with their parent.
    Returns (turns, moves) for a pose."""
    turn, at, turns, moves = {}, {}, {}, {}
    for name, parent, joint, *_ in rig_bones:
        joint = A(joint, float)
        pr, pa, pj = (turn[parent], at[parent], dict((b[0], A(b[2], float)) for b in rig_bones)[parent]) if parent else (np.eye(3), np.zeros(3), np.zeros(3))
        if name in goals:
            r, t = goals[name]
            turn[name], at[name] = r, r @ joint + t
            own = pr.T @ r
            shift = (pr.T @ (at[name] - pa) - (joint - pj)) if parent else at[name] - joint
            if np.abs(own - np.eye(3)).max() > 1e-4:
                turns[name] = d.turns(own)
            if np.abs(shift).max() > 1e-4:
                moves[name] = [round(float(x), 3) + 0.0 for x in shift * FLIP * scale]
        else:
            turn[name], at[name] = pr, pa + pr @ (joint - pj)
    return turns, moves


def carry(bones, turns, moves, scale, name):
    """Where a bone carries the animal in a pose: x -> turn x + shift, axes of the drawing. For legs that have to stay on the ground (d.planted with about=0)."""
    row = {b[0]: b for b in bones}
    way = []
    while name:
        way.append(name)
        name = row[name][1]
    R, t = np.eye(3), np.zeros(3)
    for n in reversed(way):
        j = A(row[n][2], float)
        own, shift = d.turned(turns.get(n, (0, 0, 0))), A(moves.get(n, (0, 0, 0)), float) * FLIP / scale
        t = t + R @ (j + shift - own @ j)
        R = R @ own
    return R, t


# Files ------------------------------------------------------------------------------------------------------------------------------

AXES = "Roblox: up +Y, front -Z, ground Y = 0; _l is the animal's own left (-X)"
ANGLES = "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); +x nose up / foot forward, +y turn to its left, +z right side up; bones not named stay at 0. root_offset = studs added to the root bone; moves (if any) = studs in the bone's own frame: CFrame.new(move) * CFrame.Angles(...)"


def write(ident, folder, bones, poses, moves, blink, soles, hover=False, notes=None, **kw):
    """world/rigs/<id>.json in the form of wadlo. hover = flyer: the root stays at one height in every pose."""
    path = m.ROOT / f"world/rigs/{ident}.json"
    path.write_text(json.dumps({"name": ident, "height": 0, "size": [], "axes": AXES, "angles": ANGLES, "bones": [], "poses": {}, "root_offset": {}, "blink": {}, "triangles": 0, "moves": {}, **({"notes": notes} if notes else {})}))
    why = {b[0]: b[3] for b in bones}
    go = lambda lift=None: d.write_rig(ident, folder, why, poses, moves, blink, soles, lift=lift, **kw)
    go()
    if hover:
        root = {p: q[1] for p, q in json.loads((folder / f"{ident}_rig.json").read_text())["root_offset"].items()}
        root.update({p: q["root"][1] for p, q in json.loads((folder / "extra.json").read_text()).items()})
        go({p: -q for p, q in root.items()})
    data = json.loads((folder / f"{ident}_skin.json").read_text())
    shapes, main_ = np.load(folder / "poses.npz"), A([w[0][0] - 1 for w in data["w"]])
    for p in poses:
        y = shapes["v_" + p][: len(main_), 1]
        deep = {b["name"]: round(float(y[main_ == i].min()), 2) for i, b in enumerate(data["bones"]) if (main_ == i).any() and y[main_ == i].min() < -0.03}
        if deep:
            print("BUILT under the ground in", p, deep)
    shutil.copyfile(folder / f"{ident}_rig.json", path)


def finish(ident, folder, rig, parts, glow, scale, paint, reach=0.4, strength=0.7):
    """hero_drawn.finish with the texture painted twice as fine and brought down to 1024: clean edges of the pattern."""
    import bpy
    import hero_solmellow as sol
    plain = sol.roomy_unwrap
    sol.roomy_unwrap = lambda a_, size_, *q: plain(a_, size_ // 2, *q)
    d.finish(ident, folder, rig, parts, glow, _height(parts) * scale, paint, size=2048, reach=reach, strength=strength, scale=scale)
    sol.roomy_unwrap = plain
    if paint:
        image = bpy.data.images.load(str(folder / f"{ident}_skin.png"))
        px = np.empty(2048 * 2048 * 4, np.float32)
        image.pixels.foreach_get(px)
        small = px.reshape(1024, 2, 1024, 2, 4).mean(axis=(1, 3))
        out = bpy.data.images.new("Small", 1024, 1024)
        out.pixels.foreach_set(small.astype(np.float32).ravel())
        out.filepath_raw, out.file_format = str(folder / f"{ident}_skin.png"), "PNG"
        out.save()


def _height(parts):
    v = np.concatenate([p["v"] for p in parts])
    return round(float(v[:, 2].max() - v[:, 2].min()), 4)


