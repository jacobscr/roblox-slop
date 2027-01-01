"""Hero pieces (docs/stil/heldenstuecke.md): what the animals and tools at the new level share.

One texture per piece: the paint is a function of the place on the body, so it is evaluated for every texel instead of every vertex.
Parts are the dicts of meadow_animals_a (v, f, c, n, w, lit) with two more keys:
  a    points x any number of values that run over the surface (for a blade: along, across, a number of its own)
  tex  function (p, n, a) -> colours 0..1 for many points at once; without it the vertex colours are used

  whole(parts)                                   joins them, keeps which face belongs to which part
  bake(all, size, path)                          unwraps, paints, adds the contact shade, writes the PNG; returns uv per corner + colour per vertex
  export(folder, name, all, rig, info, glow)     <name>_skin.json (with "uv" and nine numbers per face) for Studio
  form_sheet / done_sheet                        pictures for the two reviews
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))
import kit as k
import meadow_animals_a as m
import species as s

A = np.array
hexa = m.hexa
unit = m.unit


# Patterns for many points at once ----------------------------------------------------------------------------------------------


def _hash(i, seed):
    x = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    x = ((x ^ (x >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((x ^ (x >> 15)) & 0xFFFFFF) / 0xFFFFFF


def noise(p, freq=1.0, seed=0, octaves=3):
    """Soft noise, about -1 .. 1."""
    p = A(p, float) * freq
    out, size, total = np.zeros(len(p)), 1.0, 0.0
    for o in range(octaves):
        i = np.floor(p).astype(np.int64)
        t = p - i
        t = t * t * (3 - 2 * t)
        value = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                    value = value + w * _hash(i + (dx, dy, dz), seed + o)
        out += (value * 2 - 1) * size
        total += size
        size *= 0.5
        p = p * 2.03 + 17.1
    return out / total * 1.5


def cells(p, freq=1.0, seed=0, loose=0.9):
    """Cells such as scales or plates: distance to the middle, distance to the nearest border (0 on the line), a number per cell."""
    p = A(p, float) * freq
    i = np.floor(p).astype(np.int64)
    best = np.full((len(p), 2), 1e9)
    who = np.zeros(len(p))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = i + (dx, dy, dz)
                at = q + 0.5 + loose * (np.stack([_hash(q, seed + j) for j in (1, 2, 3)], axis=1) - 0.5)
                d = np.linalg.norm(at - p, axis=1)
                near = d < best[:, 0]
                best[:, 1] = np.where(near, best[:, 0], np.minimum(best[:, 1], d))
                who = np.where(near, _hash(q, seed + 9), who)
                best[:, 0] = np.minimum(best[:, 0], d)
    return best[:, 0], (best[:, 1] - best[:, 0]) / 2, who


step = s.step


def lay(c, color, share):
    """Paints `color` over c with the given cover."""
    share = np.clip(share, 0, 1)[:, None]
    return c * (1 - share) + A(color, float) * share


def line(d, half, soft=0.5):
    """1 on a line (d = distance to it), 0 beside it."""
    return 1 - step(np.abs(d), half * (1 - soft), half * (1 + soft))


# Parts -------------------------------------------------------------------------------------------------------------------------


def whole(parts):
    out = m.together([{key: p[key] for key in ("v", "f", "c", "w", "n", "lit")} for p in parts])
    wide = max((p["a"].shape[1] for p in parts if "a" in p), default=1)
    a, kind = [], []
    for i, p in enumerate(parts):
        row = np.zeros((len(p["v"]), wide))
        if "a" in p:
            row[:, : p["a"].shape[1]] = p["a"]
        a.append(row)
        kind.append(np.full(len(p["f"]), i))
    kind = np.concatenate(kind)
    # faces without area, or twice in the same place, would get lost when the texture is unwrapped
    _, same = np.unique(np.round(out["v"] / 2e-5).astype(np.int64), axis=0, return_inverse=True)
    f = np.sort(same.reshape(-1)[out["f"]], axis=1)
    good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2])
    _, first = np.unique(f, axis=0, return_index=True)
    once = np.zeros(len(f), bool)
    once[first] = True
    good &= once
    return {**out, "f": out["f"][good], "a": np.concatenate(a), "kind": kind[good], "parts": parts}


def mirror(p, rig):
    out = m.mirror(p, rig)
    for key in ("a", "tex"):
        if key in p:
            out[key] = p[key]
    return out


def crisp(p, angle=35):
    """Splits the points at edges sharper than `angle`, so that planes stay planes."""
    v, f = p["v"], p["f"]
    across = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    face = across / np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-12)
    around = [[] for _ in v]
    for i, q in enumerate(f):
        for j in q:
            around[j].append(i)
    limit = math.cos(math.radians(angle))
    old, normals, new = [], [], np.zeros_like(f)
    made = [dict() for _ in v]
    for i, q in enumerate(f):
        for c, j in enumerate(q):
            near = [x for x in around[j] if face[x] @ face[i] > limit]
            n = unit(across[near].sum(axis=0))
            key = tuple(np.round(n, 2))
            if key not in made[j]:
                made[j][key] = len(old)
                old.append(j)
                normals.append(n)
            new[i, c] = made[j][key]
    out = {**p, "v": v[old], "f": new, "n": A(normals), "c": p["c"][old], "w": p["w"][old]}
    if "a" in p:
        out["a"] = p["a"][old]
    return out


def leaf(share, path, ups, widths, high, tex, groove=0.55, curl=0.0, number=0.0, rig=None):
    """Broad stiff blade or quill: two raised halves with a groove between them, sharp rims, flat below.
    widths / curl along the way; `high` = height of the halves in parts of the width."""
    path, n = A(path, float), len(path)
    ahead = np.gradient(path, axis=0)
    at = lambda table, t: np.interp(t, np.linspace(0, 1, len(table)), table)
    v, a, f = [], [], []
    ring = ((-1, 0.0), (-0.45, 1.0), (0, groove), (0.45, 1.0), (1, 0.0), (0, -0.35))
    for i in range(n):
        t = i / (n - 1)
        fore = unit(ahead[i])
        side = unit(np.cross(fore, ups[i]))
        up = np.cross(side, fore)
        w = at(widths, t)
        if w < 1e-4:  # a real tip
            v.append(path[i])
            a.append((t, 0.0, number, 0.0))
            continue
        for u, h in ring:
            v.append(path[i] + side * u * w + up * (h * high * w - curl * abs(u) ** 2 * w))
            a.append((t, u, number, 1.0 if h < 0 else 0.0))
    k_ = len(ring)
    last = len(v) // k_
    for i in range(last - 1):
        for j in range(k_):
            f.append((i * k_ + j, i * k_ + k_ + j, i * k_ + k_ + (j + 1) % k_, i * k_ + (j + 1) % k_))
    end = (last - 1) * k_
    f += [(end + j, last * k_, end + (j + 1) % k_) for j in range(k_)] if len(v) % k_ else [tuple(range(end, end + k_))[::-1]]
    w = rig.only(len(v), **share) if isinstance(share, dict) else share(A(v))
    p = m.part(v, f, (0.5, 0.5, 0.5), w)
    p["a"], p["tex"] = A(a), tex
    q = p["f"][0]
    normal = np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]])
    if normal @ (p["v"][q].mean(axis=0) - path[:2].mean(axis=0)) < 0:
        p["f"] = p["f"][:, ::-1]
    return crisp(p, 38)


# Texture -----------------------------------------------------------------------------------------------------------------------


def _object(all_, name="Hero"):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(q) for q in all_["v"]], [], [tuple(int(i) for i in f) for f in all_["f"]])
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def unwrap(all_, size, margin=3.0, angle=62):
    ob = _object(all_)
    k._select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=5e-6)  # only for the islands, the faces keep their order
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin / size, correct_aspect=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=margin / size)
    bpy.ops.object.mode_set(mode="OBJECT")
    if len(ob.data.polygons) != len(all_["f"]):
        raise RuntimeError(f"faces got lost: {len(ob.data.polygons)} of {len(all_['f'])}")
    uv = np.empty(len(ob.data.loops) * 2)
    ob.data.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    # remove_doubles may turn the corners of a face: bring them into the order of ours
    at = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", at)
    at = at.reshape(-1, 3)
    loops = np.empty(len(ob.data.loops), int)
    ob.data.loops.foreach_get("vertex_index", loops)
    theirs, ours = at[loops.reshape(-1, 3)], all_["v"][all_["f"]]
    best, order = np.full(len(ours), 1e9), np.zeros((len(ours), 3), int)
    for turn in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        d = np.abs(theirs[:, turn] - ours).sum(axis=(1, 2))
        order[d < best] = turn
        best = np.minimum(best, d)
    bpy.data.objects.remove(ob)
    return np.take_along_axis(uv, order[:, :, None], axis=1)


def contact(all_, uv, size, reach, samples=48):
    """How open every texel is to the sky around it, 0 .. 1 (Cycles)."""
    ob = _object(all_)
    layer = ob.data.uv_layers.new(name="UV")
    layer.data.foreach_set("uv", uv.reshape(-1))
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    image = bpy.data.images.new("Open", size, size, float_buffer=True)
    stuff = bpy.data.materials.new("Open")
    stuff.use_nodes = True
    node = stuff.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    stuff.node_tree.nodes.active = node
    ob.data.materials.append(stuff)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    world = scene.world or bpy.data.worlds.new("Bake")
    scene.world = world
    world.light_settings.distance = reach
    k._select([ob])
    bpy.ops.object.bake(type="AO", margin=6)
    px = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.objects.remove(ob)
    bpy.data.images.remove(image)
    return px.reshape(size, size, 4)[:, :, 0]


def texels(uv, size, grow=0.75):
    """For every texel the face it belongs to and its place in it (rows from below, as Blender has them)."""
    owner, share = np.full((size, size), -1, int), np.zeros((size, size, 3))
    depth = np.full((size, size), -1e9)
    px = uv * size - 0.5
    for i, t in enumerate(px):
        low, high = np.floor(t.min(axis=0) - grow).astype(int), np.ceil(t.max(axis=0) + grow).astype(int)
        low, high = np.maximum(low, 0), np.minimum(high, size - 1)
        if (high < low).any():
            continue
        x, y = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
        a, b, c = t
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        w1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
        w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        w = np.stack([1 - w1 - w2, w1, w2], axis=-1)
        far = max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c))
        inside = np.minimum(w.min(axis=-1) * abs(area) / far, 0)  # texels outside, about 0 = in the face
        good = (inside > -grow) & (inside > depth[low[1] : high[1] + 1, low[0] : high[0] + 1])
        rows, cols = y[good], x[good]
        owner[rows, cols], share[rows, cols], depth[rows, cols] = i, w[good], inside[good]
    return owner, share


def paint_all(all_, faces, share):
    """Colours of any points of the surface: each part with its own paint."""
    f = all_["f"][faces]
    mixed = lambda key: np.einsum("ij,ijk->ik", share, all_[key][f])
    p, n, a, c = mixed("v"), mixed("n"), mixed("a"), mixed("c")
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    which = all_["kind"][faces]
    for i, part in enumerate(all_["parts"]):
        mine = which == i
        if "tex" in part and mine.any():
            c[mine] = part["tex"](p[mine], n[mine], a[mine])
    return np.clip(c, 0, 1), p, n


def shaded(c, n, open_, lit, strength=0.75, cool=(0.20, 0.17, 0.30), warm=(1.07, 1.03, 0.95)):
    """Painted light: shadow in the folds goes cool and dark, what looks up goes a little warm, what looks down a little dark."""
    dark = np.clip((1 - open_) * 1.15, 0, 1) ** 1.1 * strength
    shadow = c * (0.25 + 0.55 * A(cool))
    up = n[:, 2]
    light = c * (1 + np.clip(up, 0, 1)[:, None] * (A(warm) - 1) * 1.4) * (1 - 0.2 * np.clip(-up, 0, 1)[:, None])
    done = light * (1 - dark[:, None]) + shadow * dark[:, None]
    return np.where(lit[:, None], done, c)


def bake(all_, size, path, reach=0.8, strength=0.75, margin=3.0):
    uv = unwrap(all_, size, margin)
    open_ = contact(all_, uv, size, reach)
    owner, share = texels(uv, size)
    rows, cols = np.nonzero(owner >= 0)
    faces, weights = owner[rows, cols], share[rows, cols]
    weights = np.clip(weights, 0, 1)
    weights /= weights.sum(axis=1, keepdims=True)
    c, p, n = paint_all(all_, faces, weights)
    lit = all_["lit"][all_["f"][faces, 0]]
    c = shaded(c, n, open_[rows, cols], lit, strength)
    picture = np.zeros((size, size, 3))
    picture[rows, cols] = c
    known = owner >= 0
    for _ in range(8):  # the rims run over, so that small pictures of the texture stay clean
        total, count = np.zeros_like(picture), np.zeros((size, size))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            total += np.roll(picture * known[:, :, None], (dy, dx), (0, 1))
            count += np.roll(known, (dy, dx), (0, 1))
        new = ~known & (count > 0)
        picture[new] = total[new] / count[new][:, None]
        known |= new
    picture[~known] = c.mean(axis=0)
    image = bpy.data.images.new("Paint", size, size)
    image.pixels.foreach_set(np.concatenate([picture, np.ones((size, size, 1))], axis=2).astype(np.float32).reshape(-1))
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()
    bpy.data.images.remove(image)
    # the same paint only on the corners, for the comparison with plain vertex colours
    first = np.zeros(len(all_["v"]), int)
    corner = np.zeros((len(all_["v"]), 3))
    for j in range(3):
        first[all_["f"][:, j]] = np.arange(len(all_["f"]))
        corner[all_["f"][:, j]] = np.eye(3)[j]
    vc, _, vn = paint_all(all_, first, corner)
    spot = np.clip((np.einsum("ij,ijk->ik", corner, uv[first]) * size).astype(int), 0, size - 1)
    vc = shaded(vc, vn, open_[spot[:, 1], spot[:, 0]], all_["lit"], strength)
    print("BAKED", Path(path).name, "used", round(float((owner >= 0).mean()), 2), "of the texture,", len(all_["f"]), "triangles")
    return uv, np.clip(vc, 0, 1)


def export(folder, name, all_, uv, colors, rig, info):
    """Nine numbers per face: points, normals, uv. The png lies beside it as <name>.png."""
    data = m.to_json(name, {**all_, "c": colors}, rig, info)
    flat, back = np.unique(np.round(uv.reshape(-1, 2), 5), axis=0, return_inverse=True)
    back = back.reshape(-1, 3)
    data["uv"] = [[float(x), float(1 - y)] for x, y in flat]  # Roblox counts from above
    data["f"] = [f + [int(i) for i in q] for f, q in zip(data["f"], back)]
    (folder / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    return data


# Pictures ----------------------------------------------------------------------------------------------------------------------


def stuff(name, color=None, picture=None, vertex=False, shine=0.0, rough=0.7, grey=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = rough
    out = None
    if picture:
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(picture), check_existing=False)
        out = node.outputs[0]
    elif vertex:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        out = gamma.outputs[0]
    if out:
        if grey:
            bw = tree.nodes.new("ShaderNodeRGBToBW")
            tree.links.new(out, bw.inputs[0])
            out = bw.outputs[0]
        tree.links.new(out, shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = (*color, 1)
    if shine:
        if out:
            tree.links.new(out, shader.inputs["Emission Color"])
        else:
            shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = shine
    return mat


def flat_stuff(color):
    mat = bpy.data.materials.new("Flat")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    out, light = mat.node_tree.nodes.new("ShaderNodeOutputMaterial"), mat.node_tree.nodes.new("ShaderNodeEmission")
    light.inputs[0].default_value = (*color, 1)
    mat.node_tree.links.new(light.outputs[0], out.inputs[0])
    return mat


def stand(data, turns=None, offset=(0, 0, 0), moves=None):
    """The exported mesh in a pose, as a Blender object with uv and colours."""
    at, way = m.posed(data, turns or {}, offset, moves)
    back = m.TURN.T
    f = A(data["f"])
    ob = s.mesh_object(data["name"], at @ back.T, [tuple(q[:3]) for q in data["f"]])
    k._paint(ob, [tuple(x / 255 for x in c) for c in data["c"]])
    if "uv" in data:
        table = A(data["uv"]) * (1, -1) + (0, 1)
        layer = ob.data.uv_layers.new(name="UV")
        layer.data.foreach_set("uv", table[f[:, 6:9].ravel()].ravel())
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.normals_split_custom_set_from_vertices(way @ back.T)
    return ob


def stage(night=False, floor=(0.055, 0.075, 0.035)):
    scene, camera = m.studio(floor)
    world = scene.world.node_tree.nodes["Background"]
    world.inputs[0].default_value = (0.05, 0.07, 0.14, 1) if night else (0.5, 0.58, 0.68, 1)
    world.inputs[1].default_value = 0.55 if night else 0.55
    sun = bpy.data.objects["Sun"]
    sun.data.energy = 0.5 if night else 3.4
    sun.data.color = (0.6, 0.72, 1) if night else (1, 0.93, 0.8)
    sun.rotation_euler = (0.85, 0.1, 0.3)  # from the front left, above
    rim = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", "SUN"))
    rim.data.energy, rim.data.color = (0.4 if night else 1.3), (0.7, 0.82, 1)
    rim.rotation_euler = (-1.0, -0.2, -0.6)
    bpy.context.collection.objects.link(rim)
    scene.view_settings.view_transform = "Standard"
    return scene, camera


def around(scene, camera, middle, reach, views, size, path_of):
    """views = list of (name, yaw from the front to its left, pitch)."""
    camera.data.type = "PERSP"
    camera.data.lens = 85
    for name, yaw, pitch in views:
        a, b = math.radians(yaw), math.radians(pitch)
        away = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        camera.location = Vector(middle) + away * reach * 3.6
        camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x = scene.render.resolution_y = size
        scene.render.filepath = str(path_of(name))
        bpy.ops.render.render(write_still=True)


SIDES = [("front", 0, 8), ("front_left", 40, 14), ("left", 90, 8), ("back_left", 140, 14), ("back", 180, 8), ("back_right", 220, 14), ("right", 270, 8), ("front_right", 320, 14), ("top", 0, 88), ("below", 0, -75)]
BLACK = [("front", 0, 6), ("slant", 48, 10), ("side", 90, 6)]


def pictures(folder, name, layers, middle, reach, what, size=480, zoom=()):
    """layers = [(data, turns, offset, moves, picture or None, glows)]. `what`: form, done, black, night, plain (vertex colours), grey."""
    folder.mkdir(parents=True, exist_ok=True)
    for kind in what:
        k.reset()
        scene, camera = stage(night=kind == "night")
        floor = next(o for o in bpy.data.objects if o.type == "MESH")
        for data, turns, offset, moves, picture, glows in layers:
            ob = stand(data, turns, offset, moves)
            ob.data.materials.clear()
            if kind == "black":
                ob.data.materials.append(flat_stuff((0, 0, 0)))
            elif kind == "form":
                ob.data.materials.append(stuff("Clay", (0.42, 0.41, 0.39)))
            elif glows:
                ob.data.materials.append(stuff("Glow", vertex=True, shine=3.0 if kind == "night" else 1.3))
            elif kind == "plain" or not picture:
                ob.data.materials.append(stuff("Plain", vertex=True))
            else:
                ob.data.materials.append(stuff("Paint", picture=picture, grey=kind == "grey"))
        views = SIDES
        if kind == "black":
            floor.hide_render = True
            world = scene.world.node_tree.nodes["Background"]
            world.inputs[0].default_value, world.inputs[1].default_value = (0.9, 0.9, 0.88, 1), 1
            views = BLACK
        elif kind in ("night", "plain", "grey"):
            views = [SIDES[1], SIDES[2]] if kind != "plain" else [SIDES[1]]
        if kind in ("form", "done"):
            floor.hide_render = False
        for view in views:
            floor.hide_render = kind == "black" or view[0] == "below"
            around(scene, camera, middle, reach, [view], size, lambda n: folder / f"{name}_{kind}_{n}.png")
        for tag, at, wide, yaw, pitch in zoom if kind in ("form", "done", "plain", "night") else ():
            around(scene, camera, at, wide, [(tag, yaw, pitch)], size, lambda n: folder / f"{name}_{kind}_{n}.png")


def hose(points, sides, share, rig, tex=None, across=(1, 0, 0), color=(0.5, 0.5, 0.5), round_=True, sharp=180, number=0.0):
    """Closed form along a line: points = (x, y, z, half width along `across`, half height). a = (t, angle 0..1, number)."""
    pts = A([q[:3] for q in points], float)
    size = A([q[3:5] for q in points], float)
    n = len(pts)
    ahead = np.gradient(pts, axis=0)
    v, a, f = [], [], []
    for i in range(n):
        fore = unit(ahead[i])
        x = unit(A(across, float) - fore * (A(across, float) @ fore))
        y = np.cross(fore, x)
        for j in range(sides):
            q = j / sides * math.tau
            v.append(pts[i] + x * math.cos(q) * size[i][0] + y * math.sin(q) * size[i][1])
            a.append((i / (n - 1), j / sides, number))
    for i in range(n - 1):
        for j in range(sides):
            f.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
    for row, way in ((0, -1), (n - 1, 1)):
        v.append(pts[row] + unit(ahead[row]) * way * (min(size[row]) * 0.5 if round_ else 0))
        a.append((row / (n - 1), 0.5, number))
        for j in range(sides):
            q = (row * sides + j, row * sides + (j + 1) % sides, len(v) - 1)
            f.append(q if way > 0 else q[::-1])
    w = rig.only(len(v), **share) if isinstance(share, dict) else share(A(v))
    p = m.part(v, f, color, w)
    middle = pts[:2].mean(axis=0)
    q = p["f"][0]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ (p["v"][q].mean(axis=0) - middle) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"] = A(a)
    if tex:
        p["tex"] = tex
    return crisp(p, sharp) if sharp < 180 else p


def dash(p, a, b):
    """Distance to the piece of line a - b."""
    a, b = A(a, float), A(b, float)
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)


def blade(share, path, ups, widths, high, tex, number, rig):
    """Narrow stiff strip with a keel: three points per ring, a real tip. a = (along, across -1..1, number, 1 = seen from below)."""
    path, n = A(path, float), len(path)
    ahead = np.gradient(path, axis=0)
    v, a, f = [], [], []
    for i in range(n - 1):
        fore = unit(ahead[i])
        side = unit(np.cross(fore, ups[i]))
        up = np.cross(side, fore)
        w = widths[i]
        v += [path[i] - side * w, path[i] + up * w * high, path[i] + side * w]
        a += [(i / (n - 1), u, number, 0.0) for u in (-1, 0, 1)]
    v.append(path[-1])
    a.append((1.0, 0.0, number, 0.0))
    last = len(v) - 1
    for i in range(n - 2):
        for j, k_ in ((0, 1), (1, 2), (2, 0)):
            f.append((3 * i + j, 3 * i + 3 + j, 3 * i + 3 + k_, 3 * i + k_))
    i = 3 * (n - 2)
    f += [(i + j, last, i + k_) for j, k_ in ((0, 1), (1, 2), (2, 0))]
    p = m.part(v, f, (0.5, 0.5, 0.5), rig.only(len(v), **share))
    q = p["f"][0]
    fore = unit(ahead[0])
    up = np.cross(unit(np.cross(fore, ups[0])), fore)
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ up < 0:
        p["f"] = p["f"][:, ::-1]
    p["a"], p["tex"] = A(a), tex
    p = crisp(p, 32)
    return p
