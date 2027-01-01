"""Shared by the hero animals blibbo, blumsy and hummbo (on top of hero.py): bead eyes, hinge weights, planted feet, pictures, sheet.

Every animal file has build(folder, form) and a table LOOK (middle, reach, zooms, outline views) and ends with flock.main("<id>", ...).
  blender -b --factory-startup --python tools/model/hero_<id>.py -- OUT_DIR [form|paint|look|moods|zoom pose kind name x,y,z,reach,yaw,pitch ...]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import kit as k
import meadow_animals_a as m
import species as s
from species import step

A, unit, lay, hexa = np.array, h.unit, h.lay, h.hexa
at = lambda x, y, z: A((x, -z, y), float)  # the drawings have y up and look to +z


# Weights -----------------------------------------------------------------------------------------------------------------------


def hinge(v, joint, before, after, wide):
    """Share 0..1 of what lies behind a joint: cut along the half angle between both limbs."""
    joint = A(joint, float)
    way = unit(unit(A(after, float) - joint) - unit(A(before, float) - joint))
    return step((v - joint) @ way, -wide, wide)


def chained(rig, count, names, shares):
    """names[0] holds all, every next bone takes its share from the one before."""
    w, run = np.zeros((count, len(rig.names))), np.ones(count)
    for i, name in enumerate(names):
        here = run * shares[i - 1] if i else run
        if i:
            w[:, rig.names.index(names[i - 1])] = run - here
        run = here
        w[:, rig.names.index(name)] = run
    return w


# Eyes --------------------------------------------------------------------------------------------------------------------------


def disc(rig, bone, c, r, way, wide, high, color, up=(0, 0, 1), sides=18, lift=1.012, turn=0.0):
    """Small flat sign on a ball, such as a light or a pupil; wide and high in degrees."""
    way = unit(way)
    x = unit(np.cross(up, way))
    y = np.cross(way, x)
    x, y = x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
    v = [A(c) + way * r * lift]
    for i in range(sides):
        t = i / sides * math.tau
        v.append(A(c) + unit(way + x * math.cos(t) * math.tan(math.radians(wide)) + y * math.sin(t) * math.tan(math.radians(high))) * r * lift)
    return m.part(v, [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)], color, rig.only(len(v), **{bone: 1}), [way] * len(v), lit=False)


def bead(rig, bone, c, r, out, deep, shine, sides=16, up=(0, 0, 1), light=(20, 13), end=105, spot=None):
    """Dark wet eye: nearly black, a faint colour low in the ball, a big and a small light."""
    out = unit(out)
    right = unit(np.cross(up, out))
    top = np.cross(out, right)
    v, f = [A(c) + out * r], []
    rows = (22, 44, 66, 86, end)
    for a in rows:
        for i in range(sides):
            t, b = i / sides * math.tau, math.radians(a)
            v.append(A(c) + r * (out * math.cos(b) + (right * math.cos(t) + top * math.sin(t)) * math.sin(b)))
    for row in range(len(rows)):
        for i in range(sides):
            j = (i + 1) % sides
            f.append((0, 1 + i, 1 + j) if row == 0 else (1 + (row - 1) * sides + i, 1 + row * sides + i, 1 + row * sides + j, 1 + (row - 1) * sides + j))
    v = A(v)
    p = m.part(v, f, deep, rig.only(len(v), **{bone: 1}), (v - A(c)) / r, lit=False)

    def tex(q, n, a):
        fore, high = n @ out, n @ top
        col = np.tile(A(deep, float), (len(q), 1))
        ring = step(fore, 0.50, 0.56) * (1 - step(fore, 0.84, 0.88))
        col = lay(col, shine, ring * step(-high, 0.02, 0.45) * 0.85)
        return lay(col, A(shine) * 0.6, ring * 0.3)
    p["tex"] = tex
    side = np.sign(c[0]) or 1
    way = spot if spot is not None else out + top * 0.5 - right * 0.3 * side
    low = out - top * 0.42 + right * 0.32 * side
    return [p, disc(rig, bone, c, r, way, *light, (0.95, 0.96, 0.9), up), disc(rig, bone, c, r, low, light[0] * 0.32, light[1] * 0.36, A(shine) * 1.9, up, 12)]


def side_tex(tex, mirrored):
    """A paint made for the left side, used on the right one."""
    return lambda p, n, a: tex(p * (-1, 1, 1), n * (-1, 1, 1), a) if mirrored else tex(p, n, a)


def mirror(p, rig):
    out = h.mirror(p, rig)
    if "tex" in p:
        out["tex"] = side_tex(p["tex"], True)
    return out


def land(field, q, rounds=14):
    q = A(q, float)
    for _ in range(rounds):
        q = q - s.slope(field, q[None])[0] * field(q[None])[0]
    return q, s.slope(field, q[None])[0]


def seam(rig, field, curve, points, half, color, share, lift=0.006):
    """Crisp dark line lying on a skin. curve(p) = 0 on the line; points = rough places along it (with curve None they are exact); half width tapers to both ends."""
    def onto(q):
        for _ in range(12):
            q = q - s.slope(curve, q[None])[0] * curve(q[None])[0]
            q, n = land(field, q, 3)
        return q, n
    mid = [onto(A(q, float)) for q in points] if curve else [(A(q, float), s.slope(field, A(q, float)[None])[0]) for q in points]
    v, normals = [], []
    for i, (q, n) in enumerate(mid):
        ahead = unit(mid[min(i + 1, len(mid) - 1)][0] - mid[max(i - 1, 0)][0])
        side = unit(np.cross(n, ahead))
        wide = half * (1 - abs(2 * i / (len(mid) - 1) - 1) ** 5 * 0.85)
        for j in (-1, 1):
            e, way = land(field, q + side * wide * j, 4)
            v.append(e + way * lift)
            normals.append(way)
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(mid) - 1)]
    p = m.part(v, f, color, share(A(v)) if callable(share) else rig.only(len(v), **share), normals, lit=False)
    a, b, c = p["v"][p["f"][0]]
    if np.cross(b - a, c - a) @ normals[0] < 0:
        p["f"] = p["f"][:, ::-1]
    return p


def mark(rig, field, share, spot, wide, high, color, across=(1, 0, 0), sides=12, lift=0.006, lit=False):
    """Small crisp sign lying on a skin (nostril). wide, high in studs. share = {bone: weight} or function."""
    c, out = land(field, spot)
    x = unit(A(across, float) - out * (A(across, float) @ out))
    y = np.cross(out, x)
    v, n = [c + out * lift], [out]
    for i in range(sides):
        t = i / sides * math.tau
        q, way = land(field, c + x * math.cos(t) * wide + y * math.sin(t) * high)
        v.append(q + way * lift)
        n.append(way)
    w = share(A(v)) if callable(share) else rig.only(len(v), **share)
    return m.part(v, [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)], color, w, n, lit=lit)


def skin(rig, field, triangles, tex, region, detail, cell, weights, even=True, edges=()):
    """m.skin with own weights and paint. edges = [(curve, reach, where)]: points that near to curve = 0 go onto it, so a ledge gets a clean rim."""
    p = m.skin(rig, field, triangles, lambda p, n: np.full((len(p), 3), 0.5), region, detail, cell, 0.02, even)
    for curve, reach, where in edges:
        v = p["v"]
        near = (np.abs(curve(v)) < reach) & where(v)
        old = v[near].copy()
        new = old.copy()
        for _ in range(8):
            new = new - s.slope(curve, new) * curve(new)[:, None]
            new = new - s.slope(field, new) * field(new)[:, None]
        new[np.abs(old[:, 0]) < 1e-6, 0] = 0
        v[near] = np.where(np.linalg.norm(new - old, axis=1)[:, None] < reach * 2.5, new, old)
        p["n"] = s.slope(field, v, cell * 0.5)
    p["w"] = weights(p["v"])
    p["tex"], p["a"] = tex, np.zeros((len(p["v"]), 1))
    return p


def bake(all_, size, path, reach, strength, apart, share=0.75):
    """h.bake, but limbs that only touch for the moment leave little shadow on each other. apart = {number of a part: shift in studs}."""
    v = all_["v"].copy()
    for i, shift in apart.items():
        v[np.unique(all_["f"][all_["kind"] == i])] += shift
    real = h.contact
    h.contact = lambda a, uv, n, r: share * real({**a, "v": v}, uv, n, r) + (1 - share) * real(a, uv, n, r)
    try:
        if size < 1024:
            return h.bake(all_, size, path, reach, strength)
        out = h.bake(all_, size * 2, path, reach, strength, 6.0)  # twice as fine, then halved: no ragged paint edges
    finally:
        h.contact = real
    image = h.bpy.data.images.load(str(path), check_existing=False)
    dots = np.zeros(size * size * 16, np.float32)
    image.pixels.foreach_get(dots)
    h.bpy.data.images.remove(image)
    dots = dots.reshape(size, 2, size, 2, 4).mean(axis=(1, 3))
    image = h.bpy.data.images.new("Paint", size, size)
    image.pixels.foreach_set(dots.astype(np.float32).reshape(-1))
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()
    h.bpy.data.images.remove(image)
    return out


def tube(rig, path, radii, sides, weights, tex, across=(1, 0, 0), ribs=None, number=0.0, caps=(True, True), squeeze=1.0):
    """Round form along many points. ribs(t) multiplies the radius. a = (along, around, number). Frames do not twist."""
    path, n = A(path, float), len(path)
    ahead = np.gradient(path, axis=0)
    x = unit(A(across, float))
    v, a, f = [], [], []
    for i in range(n):
        fore = unit(ahead[i])
        x = unit(x - fore * (x @ fore))
        y = np.cross(fore, x)
        r = radii[i] * (ribs(i / (n - 1)) if ribs else 1)
        for j in range(sides):
            q = j / sides * math.tau
            v.append(path[i] + x * math.cos(q) * r + y * math.sin(q) * r * squeeze)
            a.append((i / (n - 1), j / sides, number))
    for i in range(n - 1):
        for j in range(sides):
            f.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
    for row, way, on in ((0, -1, caps[0]), (n - 1, 1, caps[1])):
        if not on:
            continue
        v.append(path[row] + unit(ahead[row]) * way * radii[row] * 0.3)
        a.append((row / (n - 1), 0.5, number))
        for j in range(sides):
            q = (row * sides + j, row * sides + (j + 1) % sides, len(v) - 1)
            f.append(q if way > 0 else q[::-1])
    v, a = A(v), A(a)
    p = m.part(v, f, (0.5, 0.5, 0.5), weights(v, a))
    c = path[:2].mean(axis=0)
    q = p["f"][0]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ (p["v"][q].mean(axis=0) - c) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"], p["tex"] = a, tex
    return p


def limb(rig, joints, rows, sides, weights, tex, soften=0.11, across=(1, 0, 0), caps=(False, True)):
    """A leg in one skin. joints = hip, knee, ankle, foot ...; rows = [(place, radius[, shift])], place 1.5 = half way between joint 1 and 2, shift moves
    the middle (calf). The bends are rounded over `soften` studs. Begin inside the body, where a haunch of the body skin takes the limb up."""
    J = A(joints, float)
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))])
    spot = lambda s: np.stack([np.interp(s, length, J[:, i]) for i in range(3)], axis=-1)
    path, radii = [], []
    for place, radius, *shift in rows:
        s = np.interp(place, np.arange(len(J)), length)
        room = min(soften, s, length[-1] - s)
        path.append(spot(s + np.linspace(-room, room, 9)).mean(axis=0) + (A(shift[0], float) if shift else 0))
        radii.append(radius)
    return tube(rig, path, radii, sides, weights, tex, across, caps=caps)


def paw(rig, bone, ball, way, up, size, triangles, tex, cell, stem, toes=(-0.62, 0.0, 0.62), long=1.9):
    """Flat pad with soft toes. ball = middle of the pad, way = where the toes point, stem = (place, radius) where the shin comes in."""
    ball, up = A(ball, float), unit(A(up, float))
    way = unit(A(way, float) - up * (A(way, float) @ up))
    side = np.cross(up, way)
    F = np.stack([side, way, up * 1.45], axis=1)  # flat: heights count more

    def field(p):
        q = (p - ball) @ F
        d = s.ell(q, (0, 0, 0), (size * 0.92, size * 1.05, size * 0.85))
        for a in toes:
            end = A((math.sin(a), math.cos(a), -0.05)) * size * long
            d = s.su(size * 0.30, d, s.cone(q, (0, 0, 0), end, size * 0.52, size * 0.40))
        d = d / 1.2
        return s.su(size * 0.7, d, s.cone(p, stem[0], ball, stem[1], stem[1] * 0.9))
    far = size * (long + 1.2)
    low, high = np.minimum(ball - far, A(stem[0]) - size), np.maximum(ball + far, A(stem[0]) + size)
    p = skin(rig, field, triangles, tex, (tuple(low), tuple(high)), lambda p: step(np.linalg.norm((p - ball) * (1, 1, 0), axis=1), size * 1.0, size * 1.5) * 0.65, cell, lambda v: rig.only(len(v), **{bone: 1}), even=False)
    p["field"] = field
    return p


def weld(shin, sides, field, wide, sink=0.0015):
    """Lets the last ring of a limb run out on the skin of the foot and take over its normals: no edge where both meet."""
    ring = shin["v"][-sides:]
    c, before = ring.mean(axis=0), shin["v"][-2 * sides : -sides].mean(axis=0)
    fore = unit(c - before)
    for i, q in enumerate(ring.copy()):
        e, n = land(field, c + unit(q - c - fore * ((q - c) @ fore)) * wide, 20)
        shin["v"][len(shin["v"]) - sides + i] = e - n * sink
    shin["n"] = m.soft_normals(shin["v"], shin["f"])
    shin["n"][-sides:] = s.slope(field, shin["v"][-sides:])
    return shin


def slanted(at_, out, deg, tilt=0.0, roll=0.0):
    """Like m.blink, but the lid also leans down to the outside by `roll` degrees: sad, never sullen."""
    lean = m.turning(about(A(out), -roll * (1 if at_[0] > 0 else -1)))
    return m.angles(lean @ m.turning(m.blink(at_, out, deg, tilt=tilt)))


def spline(points, n):
    """Smooth curve through the points, n places along it (any number of columns)."""
    p = A(points, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, len(p) - 1, n)
    i = np.minimum(t.astype(int), len(p) - 2)
    u = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def links(rig, names, t, joints, wide):
    """Weights along a chain: bone i takes over at t = joints[i - 1]."""
    return chained(rig, len(t), names, [step(t, j - wide, j + wide) for j in joints])


def about(axis, degrees):
    """Turn around an axis (Blender axes) as Roblox angles."""
    return m.angles(m.TURN @ A(m.Matrix.Rotation(math.radians(degrees), 3, m.Vector(unit(axis)))) @ m.TURN.T)


# Poses -------------------------------------------------------------------------------------------------------------------------


def snug(p, c, out, tilt=0.0, least=1.025, r=1.0, up=(0, 0, 1)):
    """Lays the two corners of a lid (m.visor) down on the eyeball, so that no corner stands off like a wire."""
    out = unit(out)
    right = unit(np.cross(up, out))
    right = right * math.cos(tilt) + np.cross(out, right) * math.sin(tilt)
    d = p["v"] - c
    far = np.linalg.norm(d, axis=1)
    side = np.clip(np.abs(d @ right) / far, 0, 1) ** 3
    goal = np.minimum(far, far * (1 - side) + r * least * side)
    p["v"] = c + d * (goal / far)[:, None]
    return p


def chain_of(data, turns, offset, moves):
    """Turn and place of every joint in a pose, as m.posed does it."""
    joint = A([b["joint"] for b in data["bones"]], float)
    turn, move = [], []
    for i, b in enumerate(data["bones"]):
        own, shift = m.turning(turns.get(b["name"], (0, 0, 0))), A((moves or {}).get(b["name"], (0, 0, 0)), float)
        up = b["parent"] - 1
        turn.append(own if up < 0 else turn[up] @ own)
        move.append(joint[i] + A(offset, float) + shift if up < 0 else move[up] + turn[up] @ (joint[i] - joint[up] + shift))
    return turn, move, joint


def nearer(d1, d2, wide):
    """Share 0..1 of the second limb: d1, d2 = distances to the bare limbs. For joints that are folded tightly."""
    return step(d1 - d2, -wide, wide)


def plant(data, pose, offset, moves, legs):
    """Turns the legs so that the feet stand where they stood: legs = [(upper, lower, foot[, shift of the foot, turn of the foot])]."""
    names = [b["name"] for b in data["bones"]]
    pose = {key: list(value) for key, value in pose.items()}
    for upper, lower, foot, *more in legs:
        i = names.index(foot)
        joint = A(data["bones"][i]["joint"], float)
        goal = joint + A(more[0] if more else (0, 0, 0), float)
        flat = m.turning(more[1] if len(more) > 1 else (0, 0, 0))
        start = [*pose.get(upper, [0, 0, 0]), *pose.get(lower, [0, 0, 0]), *pose.get(foot, [0, 0, 0])]
        x = A(start, float)

        def miss(x):
            trial = {**pose, upper: x[:3], lower: x[3:6], foot: x[6:9]}
            turn, move, _ = chain_of(data, trial, offset, moves)
            return np.concatenate([(move[i] - goal) * 100, (turn[i] - flat).ravel() * 12, (x - start) * (0.004, 0.05, 0.02, 0.004, 0.2, 0.08, 0, 0, 0)])
        best = None
        for a, b in ((0, 0), (25, -25), (-25, 25), (50, -40), (-50, 40)):  # several beginnings, it can get stuck
            x, hold = A(start, float) + (a, 0, 0, b, 0, 0, 0, 0, 0), 1.0  # steps get careful when they make it worse
            for _ in range(60):
                base = miss(x)
                J = np.stack([(miss(x + np.eye(9)[j] * 0.2) - base) / 0.2 for j in range(9)], axis=1)
                go = np.linalg.solve(J.T @ J + np.eye(9) * 0.02 * hold, J.T @ base)
                new = x - np.clip(go, -15, 15)
                better = (miss(new) ** 2).sum() < (base ** 2).sum()
                x, hold = (new, hold * 0.4) if better else (x, hold * 4)
            cost = (miss(x) ** 2).sum()
            if best is None or cost < best[0] - 1e-3:
                best = cost, x
        x = best[1]
        left = np.linalg.norm(miss(x)[:3]) / 100
        if left > 0.02:
            print(" line plant:", foot, "misses by", round(float(left), 3))
        pose[upper], pose[lower], pose[foot] = [round(float(q), 1) for q in x[:3]], [round(float(q), 1) for q in x[3:6]], [round(float(q), 1) for q in x[6:9]]
    return pose


def crouch(data, pose, offset, moves, legs):
    """Legs of a body that went down, feet flat: legs = [(upper, lower, foot, shift of the foot, swivel)]. swivel turns the knee away from straight up (degrees)."""
    names, pose = [b["name"] for b in data["bones"]], {key: list(value) for key, value in pose.items()}
    turn, move, joint = chain_of(data, pose, offset, moves)

    def frames(a, b):
        z = unit(np.cross(a, b))
        return [np.stack([unit(x), np.cross(z, unit(x)), z], axis=1) for x in (a, b)]
    for upper, lower, foot, shift, swivel in legs:
        u, l, f = (names.index(n) for n in (upper, lower, foot))
        up = data["bones"][u]["parent"] - 1
        hip, goal = move[up] + turn[up] @ (joint[u] - joint[up]), joint[f] + A(shift, float)
        a, b = joint[l] - joint[u], joint[f] - joint[l]
        la, lb, d = np.linalg.norm(a), np.linalg.norm(b), np.linalg.norm(goal - hip)
        if d > la + lb:
            print(" line crouch:", foot, "too far by", round(float(d - la - lb), 3))
        e = (goal - hip) / d
        along = np.clip((la ** 2 - lb ** 2 + d ** 2) / (2 * d), -la, la)
        w = unit(A((0, 1, 0)) - e * e[1])
        out = math.sqrt(max(la ** 2 - along ** 2, 0)) * (w * math.cos(math.radians(swivel)) + np.cross(e, w) * math.sin(math.radians(swivel)))
        knee = hip + e * along + out
        (r1, r2), (n1, n2) = frames(a, b), frames(knee - hip, goal - knee)
        one, two = n1 @ r1.T, n2 @ r2.T
        for name, own in ((upper, turn[up].T @ one), (lower, one.T @ two), (foot, two.T)):
            pose[name] = [round(float(q), 1) for q in m.angles(own)]
    return pose


def lowest(data, turns, offset, moves, skip=()):
    names = [b["name"] for b in data["bones"]]
    off = {i + 1 for i, n in enumerate(names) if n.startswith(tuple(skip))} if skip else set()
    v = m.posed(data, turns, offset, moves)[0]
    return min(p[1] for p, w in zip(v, data["w"]) if w[0][0] not in off)


def rig_file(folder, name, data, rig, info, poses, offsets, moves, blink, meshes, notes=""):
    poses = dict(poses)
    draft = poses.pop("drawing", {})  # the stance of the big picture on the sheet, only for the comparison
    out = {"name": name, "height": info["height"], "triangles": info["triangles"], "size": info["size"], "axes": "Roblox: up +Y, front -Z, ground Y = 0; _l is the animal's own left (-X)",
           "angles": "bone.Transform = CFrame.new(move) * CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); +x nose up / foot forward, +y turn to its left, +z right side up; bones not named stay at 0. root_move = studs added to the root bone; moves = studs in the bone's own frame",
           "meshes": meshes, "bones": [{"name": n, "parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": data["bones"][i]["joint"], "purpose": rig.why[i]} for i, n in enumerate(rig.names)],
           "poses": poses, "root_move": offsets, "moves": moves, "blink": blink, "notes": notes}
    (folder / "drawing.json").write_text(json.dumps({"turns": draft, "move": offsets.pop("drawing", [0, 0, 0]), "moves": moves.pop("drawing", {})}))
    (folder / f"{name}_rig.json").write_text(json.dumps(out, indent=1))
    return out


# Pictures ----------------------------------------------------------------------------------------------------------------------


def load(folder, name):
    rig = json.loads((folder / f"{name}_rig.json").read_text())
    return [json.loads((folder / f"{q}.json").read_text()) for q in rig["meshes"]], rig


def layers(folder, name, pose, loaded=None):
    datas, rig = loaded or load(folder, name)
    if pose == "drawing":
        d = json.loads((folder / "drawing.json").read_text())
        rig["poses"][pose], rig["root_move"][pose], rig["moves"][pose] = d["turns"], d["move"], d["moves"]
    turns = rig["poses"]["rest" if pose == "blink" else pose]
    if pose == "blink":
        turns = {**turns, **{key: [a + b for a, b in zip(turns.get(key, (0, 0, 0)), value)] for key, value in rig["blink"].items()}}
    where = "rest" if pose == "blink" else pose
    if pose == "shy":  # the glow is nearly out then; in the game the Neon part has to be dimmed as well
        datas = [{**d, "c": [[int(x * 0.34) for x in c] for c in d["c"]]} if "glow" in d["name"] else d for d in datas]
    return [(d, turns, rig["root_move"][where], rig["moves"].get(where), None if "glow" in d["name"] else folder / f"{name}_skin.png", "glow" in d["name"]) for d in datas]


def dress(ob, layer, kind, glow=(1.1, 2.4)):
    ob.data.materials.clear()
    picture, glows = layer[4], layer[5]
    if kind == "black":
        mat = h.flat_stuff((0, 0, 0))
    elif kind == "form":
        mat = h.stuff("Clay", (0.42, 0.41, 0.39))
    elif glows:
        mat = h.stuff("Glow", vertex=True, shine=glow[1] if kind == "night" else glow[0])
    else:
        mat = h.stuff("Paint", picture=picture)
    ob.data.materials.append(mat)


def zoom(folder, name, pose, kind, views, tag, size=560, floor=True, where="zoom"):
    """views = [(x, y, z, reach, yaw, pitch)]"""
    (folder / where).mkdir(exist_ok=True)
    k.reset()
    scene, camera = h.stage(night=kind == "night")
    ground = next(o for o in h.bpy.data.objects if o.type == "MESH")
    for layer in layers(folder, name, pose):
        dress(h.stand(*layer[:4]), layer, kind, (0.1, 0.25) if pose == "shy" else (1.1, 2.4))
    for i, (x, y, z, reach, yaw, pitch) in enumerate(views):
        ground.hide_render = pitch < 0 or not floor
        h.around(scene, camera, (x, y, z), reach, [("v", yaw, pitch)], size, lambda _: folder / where / f"{tag}_{i}.png")


def pose_file(folder, name, pose, out):
    """The animal in a pose as one mesh file for hero_outline.py."""
    v, f, n = [], [], 0
    for d, turns, offset, moves, *_ in layers(folder, name, pose):
        p = m.posed(d, turns, offset, moves)[0]
        v += p.round(4).tolist()
        f += (A(d["f"])[:, :3] + n).tolist()
        n += len(p)
    Path(out).write_text(json.dumps({"v": v, "f": f}))


def spot(folder, name, pose, middle):
    """Where to look in a pose: the middle of the animal, if it left its place."""
    v = np.concatenate([m.posed(*layer[:4])[0] for layer in layers(folder, name, pose)])
    c = (v.min(axis=0) + v.max(axis=0)) / 2
    return middle if abs(c[1] - middle[2]) < 0.15 and abs(c[2] - middle[1]) < 0.15 else (middle[0], float(c[2]), float(c[1]))


def main(name, build, middle, reach, face):
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    what = words[1] if len(words) > 1 else "paint"
    plain = h.stage

    def stage(*a, **b):  # traced pictures: no stripes and tiles from shadow maps
        scene, camera = plain(*a, **b)
        scene.render.engine = "CYCLES"
        scene.cycles.samples, scene.cycles.use_denoising = 40, True
        for lamp in (o.data for o in h.bpy.data.objects if o.type == "LIGHT"):
            lamp.angle = 0.06
        return scene, camera
    h.stage = stage
    if what in ("form", "paint"):
        build(out, what == "form")
        for pose in ("rest", "drawing", "curious", "shy", "step"):
            pose_file(out, name, pose, out / f"posed_{pose}.json")
    if what == "moods":
        for pose in ("curious", "shy", "step", "blink"):
            wide = np.ptp(np.concatenate([m.posed(*layer[:4])[0] for layer in layers(out, name, pose)]), axis=0)
            far = max(reach * 1.0, 0.90 * float(wide.max()))
            zoom(out, name, pose, "done", [(*spot(out, name, pose, middle), far, yaw, pitch) for yaw, pitch in ((0, 6), (40, 14), (90, 6), (180, 14))], f"mood_{pose}", 480, where="look")
    elif what == "zoom":
        zoom(out, name, words[2], words[3], [tuple(map(float, q.split(","))) for q in words[5:]], words[4])
    else:
        h.pictures(out / "look", name, layers(out, name, "rest"), middle, reach, ("form", "black") if what == "form" else ("done", "black", "grey", "night"), zoom=(("face", *face),))
