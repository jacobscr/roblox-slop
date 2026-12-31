"""Soft hand-shaped models in Blender (4.3, headless), for Star Pals. 1 unit = 1 stud, Z up here, front is -Y.

A model is a list of coloured forms. `fuse` melts neighbouring forms into one skin, `finish` paints light into the vertex
colours (contact shade, warm top light, soft gradients) and `export` writes JSON for Studio (tools/model_preview.py).
"""

import json
import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree


def rgb(r, g, b):
    return (r / 255, g / 255, b / 255)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


PALETTE = {  # world/MeadowPlan.luau; gold is reserved for things the player can use
    "mint": rgb(110, 214, 190), "forest": rgb(70, 172, 162), "deep": rgb(46, 132, 140), "pink": rgb(255, 158, 178),
    "blush": rgb(255, 200, 208), "berry": rgb(226, 104, 150), "raspberry": rgb(206, 72, 124), "lilac": rgb(190, 150, 255),
    "violet": rgb(140, 104, 204), "cream": rgb(255, 240, 222), "coral": rgb(255, 138, 128), "bark": rgb(172, 124, 132),
    "bark_dark": rgb(126, 84, 104), "stone": rgb(204, 176, 220), "stone_dark": rgb(150, 126, 186), "water": rgb(120, 226, 240),
    "white": rgb(255, 255, 255), "ink": rgb(74, 62, 112),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _object(name, bm, color):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob["color"] = color
    return ob


def curve(points, steps=6):
    """Catmull-Rom through (x, y, z[, r]) points."""
    result = []
    points = [Vector(p) for p in points]
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        p, n = (points[i - 1] if i else a * 2 - b), (points[i + 2] if i + 2 < len(points) else b * 2 - a)
        for s in range(steps):
            t = s / steps
            result.append(0.5 * (2 * a + (b - p) * t + (2 * p - 5 * a + 4 * b - n) * t * t + (3 * a - p - 3 * b + n) * t ** 3))
    result.append(points[-1])
    return result


def tube(points, color, sides=12, steps=6, flat=1.0, name="Tube"):
    """Swept round form through (x, y, z, radius). `flat` squeezes it across its up side. Closed, round ends."""
    path = curve([tuple(p) for p in points], steps)
    bm = bmesh.new()
    rings, up = [], None
    for i, p in enumerate(path):
        at = Vector(p[:3])
        ahead = Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])
        ahead.normalize()
        if up is None:
            up = Vector((0, 0, 1)) if abs(ahead.z) < 0.9 else Vector((0, 1, 0))
        side = ahead.cross(up).normalized()
        up = side.cross(ahead).normalized()
        r = max(p[3], 0.01)
        rings.append([bm.verts.new(at + side * math.cos(k / sides * math.tau) * r + up * math.sin(k / sides * math.tau) * r * flat) for k in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    for ring, way in ((rings[0], -1), (rings[-1], 1)):
        middle = sum((v.co for v in ring), Vector()) / sides
        other = rings[1] if way < 0 else rings[-2]
        out = middle - sum((v.co for v in other), Vector()) / sides
        radius = (ring[0].co - middle).length
        tip = bm.verts.new(middle + (out.normalized() * radius * 0.55 if out.length > 1e-6 else Vector()))
        for k in range(sides):
            bm.faces.new((ring[k], ring[(k + 1) % sides], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, color)


def blob(at, size, color, lumps=0.0, scale=1.0, detail=3, turn=(0, 0, 0), seed=0, flat_below=None, name="Blob"):
    """Ellipsoid with soft lumps. `flat_below`: 0..1, cuts the underside so that it reads as a cushion."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    offset = Vector((seed * 7.1, seed * 3.3, seed * 1.7))
    for v in bm.verts:
        push = 1 + noise.noise(v.co * scale + offset) * lumps
        v.co *= push
        if flat_below is not None and v.co.z < 0:
            v.co.z *= flat_below
        v.co = Vector((v.co.x * size[0] / 2, v.co.y * size[1] / 2, v.co.z * size[2] / 2))
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(turn[2], 4, "Z") @ Matrix.Rotation(turn[1], 4, "Y") @ Matrix.Rotation(turn[0], 4, "X"))
    return _object(name, bm, color)


def leaf(points, width, color, thick=0.12, fold=0.25, cells=8, name="Leaf"):
    """Bent leaf along (x, y, z) points: pointed oval outline, folded along the midrib, a real thickness."""
    path = curve(points, cells)
    bm = bmesh.new()
    top, low = [], []
    n = len(path) - 1
    for i, p in enumerate(path):
        t = i / n
        at = Vector(p[:3])
        ahead = (Vector(path[min(i + 1, n)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        side = ahead.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
        up = side.cross(ahead).normalized()
        wide = width / 2 * max(math.sin(math.pi * min(t * 0.92 + 0.06, 1)) ** 0.75, 0.02)
        row_top, row_low = [], []
        for s in (-1, -0.55, 0, 0.55, 1):
            lift = abs(s) ** 1.4 * wide * fold
            here = at + side * s * wide + up * lift
            row_top.append(bm.verts.new(here + up * thick * (1 - abs(s) * 0.7)))
            row_low.append(bm.verts.new(here - up * thick * (1 - abs(s) * 0.7)))
        top.append(row_top)
        low.append(row_low)
    for i in range(n):
        for k in range(4):
            bm.faces.new((top[i][k], top[i + 1][k], top[i + 1][k + 1], top[i][k + 1]))
            bm.faces.new((low[i][k], low[i][k + 1], low[i + 1][k + 1], low[i + 1][k]))
        bm.faces.new((top[i][0], low[i][0], low[i + 1][0], top[i + 1][0]))
        bm.faces.new((top[i][4], top[i + 1][4], low[i + 1][4], low[i][4]))
    bm.faces.new(top[0] + low[0][::-1])
    bm.faces.new(top[-1][::-1] + low[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, color)


def _select(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def _tree_of(ob):
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [p.vertices for p in ob.data.polygons])


def _paint(ob, colors):
    layer = ob.data.color_attributes.get("Col") or ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(colors):
        layer.data[i].color = (*c, 1)


def fuse(objects, voxel, triangles, smooth=4, blend=0.0, name="Fused"):
    """One skin over all forms: voxel remesh, smoothing, then only as many triangles as asked for. Every point takes the
    colour of the form it lies on; `blend` studs soften the border between two colours."""
    sources = [(tuple(ob["color"]), _tree_of(ob)) for ob in objects]
    _select(objects)
    if len(objects) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    for kind, values in (("REMESH", {"mode": "VOXEL", "voxel_size": voxel}), ("SMOOTH", {"factor": 0.5, "iterations": smooth})):
        m = ob.modifiers.new(kind, kind)
        for key, value in values.items():
            setattr(m, key, value)
        bpy.ops.object.modifier_apply(modifier=m.name)
    ob.data.calc_loop_triangles()
    have = len(ob.data.loop_triangles)
    if have > triangles:
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = triangles / have
        bpy.ops.object.modifier_apply(modifier=m.name)
    colors = []
    for v in ob.data.vertices:
        found = sorted(((tree.find_nearest(v.co)[3] or 1e9), i) for i, (_, tree) in enumerate(sources))
        near, first = found[0]
        c = sources[first][0]
        if blend and len(found) > 1:
            second = next((f for f in found[1:] if sources[f[1]][0] != c), None)
            if second and second[0] - near < blend:
                c = mix(c, sources[second[1]][0], 0.5 * (1 - (second[0] - near) / blend))
        colors.append(c)
    _paint(ob, colors)
    return ob


def keep(objects, name="Kept"):
    """Joins forms without melting them: crisp pieces such as petals, eyes, planks."""
    for ob in objects:
        if ob.data.color_attributes.get("Col") is None:
            _paint(ob, [tuple(ob["color"])] * len(ob.data.vertices))
    _select(objects)
    if len(objects) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def finish(ob, shade=0.55, shade_color=(0.36, 0.26, 0.55), light=0.18, reach=None, ground=0.25, rays=48, mottled=0.04, smooth_angle=60, seed=1):
    """Paints light into the vertex colours: shade in hollows and under overhangs, warm light from above, darker near the
    ground, slightly uneven like a brush. `reach` = how far a form throws its shade, default a third of the height."""
    _select([ob])
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
    mesh = ob.data
    low = min(v.co.z for v in mesh.vertices)
    high = max(v.co.z for v in mesh.vertices)
    tall = max(high - low, 0.01)
    reach = reach or tall / 3
    tree = _tree_of(ob)
    rng = random.Random(seed)
    directions = []
    for i in range(rays):
        z = 1 - (i + 0.5) / rays
        a = i * 2.399963
        r = math.sqrt(1 - z * z)
        directions.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
    layer = mesh.color_attributes["Col"]
    darkness = []
    for v in mesh.vertices:
        n = v.normal
        turn = Vector((0, 0, 1)).rotation_difference(n)
        hit = 0.0
        for d in directions:
            _, _, _, far = tree.ray_cast(v.co + n * 0.02 * tall ** 0.5, turn @ d, reach)
            if far is not None:
                hit += (1 - far / reach) * (0.4 + d.z)
        darkness.append(min(hit / rays * 1.6, 1))
    # one round of smoothing, so that single points do not speckle
    around = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        around[e.vertices[0]].append(e.vertices[1])
        around[e.vertices[1]].append(e.vertices[0])
    darkness = [(d + sum(darkness[k] for k in around[i])) / (1 + len(around[i])) for i, d in enumerate(darkness)]
    for i, v in enumerate(mesh.vertices):
        c = tuple(layer.data[i].color[:3])
        up = v.normal.z
        foot = max(1 - (v.co.z - low) / (tall * 0.22), 0) * ground
        dark = min(darkness[i] * shade + foot + max(-up, 0) * 0.22, 0.85)
        c = mix(c, tuple(x * y for x, y in zip(c, shade_color)), dark)
        c = mix(c, (1.0, 0.97, 0.9), max(up, 0) ** 1.6 * light * (1 - dark))
        m = noise.noise(v.co * (3.1 / tall ** 0.5) + Vector((seed, 0, 0))) * mottled
        layer.data[i].color = (*(max(min(x * (1 + m), 1), 0) for x in c), 1)
    return ob


def problems(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    loose = sum(1 for v in bm.verts if not v.link_faces)
    thin = sum(1 for f in bm.faces if f.calc_area() < 1e-7)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.free()
    return {"loose": loose, "thin": thin, "open_edges": open_edges}


def export(ob, path, info=None):
    """JSON for Studio: right-handed Y up, front -Z. Normals and colours per corner are merged where equal."""
    mesh = ob.data
    mesh.calc_loop_triangles()
    layer = mesh.color_attributes["Col"]
    positions = [[round(v.co.x, 3), round(v.co.z, 3), round(-v.co.y, 3)] for v in mesh.vertices]
    colors = [[round(x * 255) for x in d.color[:3]] for d in layer.data]
    normals, lookup, corners, faces = [], {}, mesh.corner_normals, []
    for tri in mesh.loop_triangles:
        row = list(tri.vertices)
        for loop in tri.loops:
            n = corners[loop].vector
            key = (round(n.x, 2), round(n.z, 2), round(-n.y, 2))
            if key not in lookup:
                lookup[key] = len(normals)
                normals.append(list(key))
            row.append(lookup[key])
        faces.append(row)
    size = [round(max(p[k] for p in positions) - min(p[k] for p in positions), 2) for k in range(3)]
    data = {"name": ob.name, "v": positions, "c": colors, "n": normals, "f": faces, "info": info or {}}
    Path(path).write_text(json.dumps(data, separators=(",", ":")))
    print("MODEL", ob.name, "triangles", len(faces), "size", size, problems(ob))


def render(ob, path, size=720, clay=False, views=((0.7, -1, 0.35), (0, -1, 0.12), (1, 0.15, 0.25))):
    """Three views side by side with a soft sky light, close to how Studio shows it."""
    scene = bpy.context.scene
    engines = [e.identifier for e in type(scene.render).bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.8, 0.95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    scene.world = world
    material = bpy.data.materials.new("Paint")
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.65
    if clay:
        shader.inputs["Base Color"].default_value = (0.55, 0.52, 0.5, 1)
    else:
        node = tree.nodes.new("ShaderNodeVertexColor")
        node.layer_name = "Col"
        gamma = tree.nodes.new("ShaderNodeGamma")  # the stored values are sRGB
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
    ob.data.materials.clear()
    ob.data.materials.append(material)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.2, 0.1, (1, 0.95, 0.86)
    sun.rotation_euler = (0.75, 0.2, 0.7)
    bpy.context.collection.objects.link(sun)
    points = [ob.matrix_world @ v.co for v in ob.data.vertices]
    low = Vector([min(p[k] for p in points) for k in range(3)])
    high = Vector([max(p[k] for p in points) for k in range(3)])
    middle, reach = (low + high) / 2, (high - low).length
    bpy.ops.mesh.primitive_plane_add(size=reach * 30, location=(middle.x, middle.y, low.z))
    floor = bpy.context.object
    ground = bpy.data.materials.new("Ground")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.6, 0.5, 1)
    floor.data.materials.append(ground)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.lens = 60
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = scene.render.resolution_y = size
    for index, view in enumerate(views):
        away = Vector(view).normalized() * reach * 1.95
        camera.location = middle + away
        camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{path}_{index}.png"
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(floor)
