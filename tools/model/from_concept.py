"""node tools/concept/to_json.mjs FORMS.json
blender -b --factory-startup --python tools/model/from_concept.py -- FORMS.json OUT_DIR [suit_1 suit_2 suit_3 scout ranger ring stone] [--ships DIR]

Builds what tools/concept draws: the pieces of the protective suits, the parts of the ships and the sign stone. The sheets in docs/konzept-art and
the models come from the same forms, so they cannot drift apart. Here the forms get worn edges, shade in the hollows and dirt; the stone is
melted into one rock and weathered. Glowing faces become a second mesh <name>_glow.
--ships DIR: exported ships (glider.py, rockets.py) to take pictures with. Pictures: OUT_DIR/look_<what>.png
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit as k
import outpost as o
from outpost import GLOW, METAL, mat, mix, recolor

ARGS = sys.argv[sys.argv.index("--") + 1 :]
SHIPS = Path(ARGS[ARGS.index("--ships") + 1]) if "--ships" in ARGS else None
SHIP_FILES = {"scout": "glider", "ranger": "ranger_ship", "ring": "ring_ship"}
SOOT, EARTH = (0.16, 0.13, 0.13), (0.55, 0.45, 0.34)


def rgb(text):
    return tuple(int(text[i : i + 2], 16) / 255 for i in (1, 3, 5))


def turned(p):  # concept: +Y up, +Z front; Blender: +Z up, front -Y
    return Vector((p[0], -p[2], p[1]))


def forms(piece):
    """One object per part and colour, the winding stays as drawn."""
    out, rng = [], random.Random(5)
    for part in piece["parts"]:
        groups = {}
        for face in part["f"]:
            groups.setdefault((face["c"], bool(face.get("edge"))), []).append(face["i"])
        for (name, edge), faces in groups.items():
            c = rgb(piece["palette"][name])
            c = mix(c, (1, 0.97, 0.9), 0.22) if edge and name != "glow" else c
            if name == "tile":
                c = mix(c, (0.5, 0.42, 0.36), rng.uniform(0, 0.28))
            used = {q: i for i, q in enumerate(dict.fromkeys(q for f in faces for q in f))}
            bm = bmesh.new()
            points = [bm.verts.new(turned(part["v"][q])) for q in used]
            for f in faces:
                try:
                    bm.faces.new([points[used[q]] for q in dict.fromkeys(f)])
                except ValueError:
                    pass  # the same face twice or a line
            ob = k._object("Part", bm, c)
            out += mat(GLOW if name == "glow" else METAL, ob)
    return out


def export(made, name, folder, info=None):
    for kind, ob in made.items():
        ob.name = name + ("_glow" if kind == GLOW else "")
        k.export(ob, folder / f"{ob.name}.json", {**(info or {}), **({"material": "SmoothPlastic"} if kind != GLOW else {})})


def suit_piece(piece, folder):
    parts = forms(piece)

    def worn(p, c):  # dust in the folds and on the lower half, uneven
        return mix(c, EARTH, 0.16 * min(max(0.3 - p.z * 0.5 + noise.noise(p * 2.3) * 0.9, 0), 1))

    recolor([ob for ob in parts if ob.get("mat") != GLOW], worn)
    made = o.done(parts, reach=0.5, shade=0.55, ground=0.0, smooth=40)
    export(made, piece["name"], folder, {"limb": piece["limb"][1]})
    return made


def ship_part(piece, folder):
    parts = forms(piece)
    stern = piece["name"].startswith("ring")

    def burnt(p, c):  # the bow edge of the tiles is scorched brown, the rest dusty
        front = (-p.y - 5.2) / 1.8 + noise.noise(p * 1.4) * 0.6
        if p.y < -3.5 and sum(c) < 0.9:
            c = mix(c, (0.46, 0.3, 0.2), 0.45 * min(max(front, 0), 1))
        return mix(c, SOOT, 0.3 * min(max((p.y - 8.2) / 1.2 + noise.noise(p * 2) * 0.5, 0), 1)) if stern else c

    recolor([ob for ob in parts if ob.get("mat") != GLOW], burnt)
    made = o.done(parts, reach=0.9, shade=0.5, ground=0.0, smooth=24)
    export(made, piece["name"], folder)
    return made


def stone(piece, folder):
    """Slab and wedges melted into one weathered rock with beds and chips; the writing slate stays flat and crisp."""
    rock = []
    for part in piece["parts"]:
        if {f["c"] for f in part["f"]} == {"stone"}:  # face, bowls and moss are worked into the rock below, the signs are drawn by the game
            rock += forms({**piece, "parts": [{**part, "f": [{**f, "edge": False} for f in part["f"]]}]})
    grey, dark = rgb(piece["palette"]["stone"]), (0.4, 0.39, 0.37)
    for ob in rock:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
    ob = k.fuse(rock, 0.06, 900000, smooth=6, name="Rock")
    ob.data.update()

    def hollow(p):
        """1 on the rubbed face, 0 outside; and how deep in a bowl."""
        edge = max(abs(p.x - 0.05) / (1.22 - 0.03 * (p.z - 3.7)), abs(p.z - 3.7) / 2.85) + noise.noise(Vector((p.x * 0.9, 2, p.z * 0.9))) * 0.1
        bowl = min(math.hypot(p.x, p.z - z) for z in (1.95, 3.7, 5.45))
        return min(max((1.02 - edge) / 0.07, 0), 1), min(max((0.86 - bowl) / 0.07, 0), 1)

    for v, n in [(v, v.normal.copy()) for v in ob.data.vertices]:
        p = v.co.copy()
        face, bowl = hollow(p) if n.y < -0.4 and p.y < -0.3 else (0, 0)
        bed = noise.noise(Vector((p.x * 0.12, p.y * 0.12, p.z * 0.95 + 3 + p.x * 0.22)))
        lump = noise.noise(p * 0.5 + Vector((7, 0, 0))) * 0.24 + noise.noise(p * 1.5) * 0.06
        chip = -0.1 * max(0, noise.noise(p * 0.95 + Vector((0, 4, 9))) - 0.2) / 0.5
        rough = lump + 0.07 * (1 if bed > 0.1 else -0.5 if bed < -0.2 else 0) + chip
        v.co = p + n * rough * (1 - face) if not face else Vector((p.x, (1 - face) * (p + n * rough).y + face * (-0.58 + 0.07 * bowl), p.z))
    m = ob.modifiers.new("Less", "DECIMATE")
    ob.data.calc_loop_triangles()
    m.ratio = 4600 / len(ob.data.loop_triangles)
    bpy.ops.object.modifier_apply(modifier=m.name)
    green = rgb(piece["palette"]["moss"])

    def weather(p, c):
        v = noise.noise(p * 0.9)
        c = mix(grey, dark, min(max(0.35 + v * 0.8 - p.z * 0.03, 0), 0.8))
        c = mix(c, (0.72, 0.69, 0.6), 0.5 * max(0, noise.noise(Vector((p.x * 0.3, p.y * 0.3, p.z * 2.2)))))
        if -0.72 < p.y < -0.45:
            face, bowl = hollow(p)
            c = mix(mix(c, rgb(piece["palette"]["slate"]), 0.8 * face), rgb(piece["palette"]["bowl"]), bowl)
        return c

    recolor([ob], weather)
    ob.data.update()
    layer = ob.data.color_attributes["Col"]
    for i, v in enumerate(ob.data.vertices):  # moss on ledges and on the weather side (+x), denser at the foot
        p, n = v.co, v.normal
        t = n.z * 0.9 + n.x * 0.45 - 0.5 + noise.noise(p * 1.1 + Vector((3, 3, 3))) * 0.9 + max(0, 1.4 - p.z) * 0.25
        if n.y < -0.8 and abs(p.x) < 1.45 and abs(p.z - 3.7) < 2.9:
            t = 0
        layer.data[i].color = (*mix(tuple(layer.data[i].color[:3]), mix(green, (0.3, 0.36, 0.18), 0.5 + 0.5 * noise.noise(p * 3)), min(max(t * 1.6, 0), 0.92)), 1)
    made = o.done(mat(METAL, [ob]), reach=1.2, shade=0.6, ground=0.18, smooth=34)
    export(made, "sign_stone", folder, {"material": "Slate"})
    return made


# ---------------------------------------------------------------- pictures

def load(path):
    data = json.loads(Path(path).read_text())
    bm = bmesh.new()
    points = [bm.verts.new((-x, z, y)) for x, y, z in data["v"]]
    for f in data["f"]:
        try:
            bm.faces.new([points[i] for i in f[:3]])
        except ValueError:
            pass
    ob = k._object(Path(path).stem, bm, (1, 1, 1))
    k._paint(ob, [[x / 255 for x in c[:3]] for c in data["c"]])
    return ob


def look(ob, kind, black=False):
    m = bpy.data.materials.new("Look")
    m.use_nodes = True
    m.use_backface_culling = True
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    if black:
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = 0.6
        if kind == GLOW:
            tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.6
    ob.data.materials.clear()
    ob.data.materials.append(m)


def shoot(objects, path, views, size=620):
    """Views side by side: (direction, distance factor, target or None)."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Sky")
        scene.world.use_nodes = True
        back = scene.world.node_tree.nodes["Background"]
        back.inputs[0].default_value, back.inputs[1].default_value = (0.55, 0.66, 0.76, 1), 0.7
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sun.data.energy, sun.data.angle, sun.data.color = 3.2, 0.08, (1, 0.94, 0.84)
        sun.rotation_euler = (0.8, 0.15, -0.6)
        bpy.context.collection.objects.link(sun)
        scene.camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
        scene.camera.data.lens = 60
        bpy.context.collection.objects.link(scene.camera)
    for other in bpy.data.objects:
        if other.type == "MESH":
            other.hide_render = other not in objects
    points = [ob.matrix_world @ v.co for ob in objects for v in ob.data.vertices]
    low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
    middle, reach = (low + high) / 2, (high - low).length
    scene.render.resolution_x = scene.render.resolution_y = size
    for i, (way, far, target) in enumerate(views):
        at = Vector(target) if target else middle
        away = Vector(way).normalized() * reach * far
        scene.camera.location = at + away
        scene.camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{path}_{i}.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    pieces, folder = json.loads(Path(ARGS[0]).read_text()), Path(ARGS[1])
    folder.mkdir(parents=True, exist_ok=True)
    wanted = ARGS[2 : ARGS.index("--ships") if "--ships" in ARGS else None]
    k.reset()
    for what in wanted or ["suit_1", "suit_2", "suit_3", "scout", "ranger", "ring", "stone"]:
        shown = []
        if what.startswith("suit"):
            tone = {"suit_1": ((0.69, 0.6, 0.42), (0.42, 0.29, 0.19)), "suit_2": ((0.34, 0.39, 0.43),) * 2, "suit_3": ((0.85, 0.83, 0.78), (0.34, 0.39, 0.43))}[what]
            skin = (0.66, 0.52, 0.42)
            body = [o.box((0, 0, 3.2), (2, 1, 1.6), tone[0], bevel=0.03), o.box((0, 0, 2.2), (2, 1, 0.4), tone[1], bevel=0.03), o.box((0, 0, 4.6), (1.2, 1.2, 1.2), skin, bevel=0.25)]
            for s in (-1, 1):
                body += [o.box((s * 1.5, 0, 3.41), (1, 1, 1.17), tone[0], bevel=0.04), o.box((s * 1.5, 0, 2.3), (1, 1, 1.05), tone[0], bevel=0.04), o.box((s * 1.5, 0, 1.63), (1, 1, 0.3), skin, bevel=0.04)]
                body += [o.box((s * 0.5, 0, 1.4), (1, 1, 1.22), tone[1], bevel=0.04), o.box((s * 0.5, 0, 0.5), (1, 1, 1.1), tone[1], bevel=0.04), o.box((s * 0.5, 0, -0.19), (1, 1, 0.3), (0.2, 0.2, 0.2), bevel=0.04)]
            figure = k.keep(body, "Figure")
            look(figure, METAL)
            shown.append(figure)
            for piece in pieces:
                if not piece["name"].startswith(what):
                    continue
                made = suit_piece(piece, folder)
                slot, x = piece["name"].split("_")[2], piece["limb"][0][0]
                sides = [1] if piece["name"].endswith("_l") or x == 0 else [-1] if piece["name"].endswith("_r") else [1, -1]
                for kind, ob in made.items():
                    look(ob, kind)
                    for s in sides:
                        one = ob if s == sides[-1] else ob.copy()
                        if one is not ob:
                            bpy.context.collection.objects.link(one)
                        one.location = Vector((s * x, 0, piece["limb"][0][1]))
                        shown.append(one)
            bpy.context.view_layer.update()
            shoot(shown, folder / f"look_{what}", [((0.7, -1, 0.3), 1.9, None), ((-0.8, 1, 0.45), 1.9, None), ((1, 0, 0.1), 1.9, None), ((0.25, -1, 0.35), 0.95, (0, 0, 3.6))])
        elif what == "stone":
            made = stone(next(p for p in pieces if p["name"] == "sign_stone"), folder)
            for kind, ob in made.items():
                look(ob, kind)
                shown.append(ob)
            shoot(shown, folder / "look_stone", [((0.5, -1, 0.1), 1.9, None), ((-0.6, 1, 0.25), 1.9, None), ((1, -0.05, 0.1), 1.9, None), ((0, -1, 0.05), 1.0, (0, 0, 5))])
        else:
            for kind, ob in ship_part(next(p for p in pieces if p["name"] == f"{what}_parts"), folder).items():
                look(ob, kind)
                shown.append(ob)
            for path in sorted(SHIPS.glob(f"{SHIP_FILES[what]}_*.json")) if SHIPS else []:
                if "points" not in path.name:
                    ob = load(path)
                    look(ob, GLOW if path.stem.endswith("glow") else METAL)
                    shown.append(ob)
            shoot(shown, folder / f"look_{what}", [((0.8, -1, 0.3), 1.6, None), ((0.5, -1, -0.35), 1.6, None), ((0.5, 1, 0.45), 1.6, None), ((0.55, 1, 0.3), 0.5, (0, 8, 1.4)) if what == "ring" else ((0.8, -1, 0.8), 0.7, (0, -4, 0.5))])
