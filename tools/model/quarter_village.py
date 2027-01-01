"""blender -b --factory-startup --python tools/model/quarter_village.py -- OUT_DIR [models] [--quick] [--anchors FILE]

Village of Bubble Meadow (docs/STIL.md version 2, tools/model/AUFTRAG.md): the Elder Tree, the signal tower, the trading street,
kiosk, selling robot, index board and the stilted leaf house.
A model returns its pieces, one per mesh; the name starts with the Roblox material (`wood_low` -> Wood), see ROBLOX.
Blender (x, y, z) stands at Roblox (-x, z, y): `spot` does that for the anchor file, the exported meshes have the same turn.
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

import flora2 as f
import kit as k
import outpost as o

mix, rgb, TAU, UP = k.mix, k.rgb, math.tau, Vector((0, 0, 1))
C = dict(f.C)
C.update(o.C)
SHADE = f.SHADE
METAL, WOOD, FABRIC, GLOW, STONE = o.METAL, o.WOOD, o.FABRIC, o.GLOW, o.STONE
ROBLOX = {"metal": "Metal", "wood": "Wood", "timber": "Wood", "fabric": "Fabric", "leaves": "SmoothPlastic", "glow": "Neon", "stone": "Slate", "far": "SmoothPlastic"}
OLD = mix(C["bark"], C["rock_light"], 0.28)  # split wood, grey from the weather
box, rod, beam, hang, put, mat, tint, cloth, lathe, panel, make, flat, dust, recolor = (
    o.box, o.rod, o.beam, o.hang, o.put, o.mat, o.tint, o.cloth, o.lathe, o.panel, o.make, o.flat, o.dust, o.recolor)
ANCHORS = {}  # model: {"size", "anchors", "colliders", "note"}


# ---------------------------------------------------------------- helpers


def at(angle, r, z=0.0):
    a = math.radians(angle)
    return Vector((math.cos(a) * r, math.sin(a) * r, z))


def spot(p):
    return [round(-p[0], 2) + 0.0, round(p[2], 2) + 0.0, round(p[1], 2) + 0.0]


def anchor(p, front=None):
    """`front`: direction in Blender axes the thing looks to -> yaw in degrees (Roblox, 0 = -Z)."""
    out = {"at": spot(p)}
    if front is not None:
        out["yaw"] = round(math.degrees(math.atan2(front[0], -front[1])), 1) + 0.0
    return out


def collider(middle, size, turn=(0, 0, 0), walk=False):
    """`size` in Blender axes (x, y, z), `turn` = Roblox CFrame.fromOrientation degrees (x, y, z)."""
    return {"at": spot(middle), "size": [round(size[0], 2), round(size[2], 2), round(size[1], 2)], "turn": [round(t, 1) + 0.0 for t in turn], "walk": walk}


def slope(a, b, wide, thick, walk=True, extra=0.0, drop=0.0):
    """Box whose top runs from a to b. Roblox looks along -Z, so yaw turns -Z to the direction and pitch raises it."""
    a, b = Vector(a), Vector(b)
    way = b - a
    flat_ = math.hypot(way.x, way.y)
    yaw = math.degrees(math.atan2(way.x, -way.y))
    pitch = math.degrees(math.atan2(way.z, flat_))
    normal = Vector((-way.x / max(flat_, 1e-6) * way.z, -way.y / max(flat_, 1e-6) * way.z, flat_)).normalized() if flat_ > 1e-6 else Vector((0, 1, 0))
    middle = (a + b) / 2 - normal * (thick / 2 + drop)
    return {"at": spot(middle), "size": [round(wide, 2), round(thick, 2), round(way.length + extra, 2)], "turn": [round(pitch, 1) + 0.0, round(yaw, 1) + 0.0, 0.0], "walk": walk}


class Leaves(f.Skin):
    """Leaves that keep out of the ways people take."""

    def __init__(self, seed=1, avoid=None):
        super().__init__(seed)
        self.avoid = avoid

    def patch(self, points, faces, colors, normal, centre=None, soft=0.65):
        if self.avoid and (self.avoid(Vector(points[0])) or self.avoid(sum((Vector(p) for p in points), Vector()) / len(points)) or self.avoid(Vector(points[len(points) // 2]))):
            return
        super().patch(points, faces, colors, normal, centre, soft)

    def stick(self, points, color, sides=3):
        if self.avoid and any(self.avoid(Vector(p)) for p, _ in points):
            return
        super().stick(points, color, sides)

    def object(self, name):  # without the ground line of flora2
        low, f.SUNK = f.SUNK, -99
        ob = super().object(name)
        f.SUNK = low
        return ob


def segment_gap(p, a, b):
    """Flat distance from p to a-b, and the height of the line there."""
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    t = min(max(((p.x - ax) * dx + (p.y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0), 1)
    return math.hypot(p.x - ax - dx * t, p.y - ay - dy * t), a[2] + (b[2] - a[2]) * t


def old_bark(ob, ground, seed=1, moss=0.5, moss_top=34.0, light=None, dark=None, reach=6.0, shade=0.55, soil=1.8, dim=None, sources=(), angle=34):
    """Bark by form as in flora2.barked, but the ground may fall away: `ground(x, y)`."""
    light, dark = light or C["bark"], dark or C["bark_dark"]
    mesh = ob.data
    around = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        around[e.vertices[0]].append(e.vertices[1])
        around[e.vertices[1]].append(e.vertices[0])
    colors = []
    for i, v in enumerate(mesh.vertices):
        bend = 0.0
        if around[i]:
            middle = sum((mesh.vertices[j].co for j in around[i]), Vector()) / len(around[i])
            edge = sum((mesh.vertices[j].co - v.co).length for j in around[i]) / len(around[i])
            bend = (v.co - middle).dot(v.normal) / max(edge, 1e-4)
        over = v.co.z - ground(v.co.x, v.co.y)
        seam, own = 0.0, 0.0
        if sources:  # the joint between two strands is dark, every strand has its own tone
            found = sorted(((tree.find_nearest(v.co, 6)[3] or 99), j) for j, tree in enumerate(sources))
            seam = max(1 - (found[1][0] - found[0][0]) / 0.55, 0) * (1 if found[1][0] < 1.2 else 0)
            own = ((found[0][1] * 0.618) % 1 - 0.5) * 0.36
        worn = 0.5 + own + bend * 2.6 + 0.16 * noise.noise(Vector((v.co.x, v.co.y, v.co.z * 0.25)) * 0.5)
        c = mix(dark, light, min(max(worn, 0), 1))
        if worn > 0.85:
            c = mix(c, C["rock_light"], min((worn - 0.85) * 0.8, 0.4))
        c = mix(c, C["earth"], min(max(1 - over / soil, 0), 1) * 0.65)
        wet = v.normal.z * 1.15 + (noise.noise(v.co * 0.13 + Vector((seed * 3.1, 0, 0))) + 0.6 * noise.noise(v.co * 0.5)) * 0.95 - (1 - moss) - max(over - moss_top, 0) * 0.03
        c = mix(c, mix(mix(C["moss"], C["bark"], 0.2), C["olive"], min(max(v.normal.z, 0), 1) * 0.35), min(max(wet * 7, 0), 0.9))
        c = mix(c, tuple(x * y for x, y in zip(C["bark_dark"], (0.6, 0.58, 0.62))), seam * 0.75)
        if dim:
            c = mix(c, tuple(x * y for x, y in zip(c, (0.42, 0.4, 0.48))), dim(v.co))
        colors.append(c)
    k._paint(ob, colors)
    return k.finish(ob, shade=shade, shade_color=SHADE, light=0.05, ground=0.0, reach=reach, mottled=0.05, smooth_angle=angle, seed=seed)


def split_at(ob, side, names):
    """Cuts a finished mesh in two without a visible seam: the normals are frozen first. side(centre of a face) -> bool."""
    mesh = ob.data
    normals = [tuple(n.vector) for n in mesh.corner_normals]
    mesh.normals_split_custom_set(normals)
    for p in mesh.polygons:
        p.select = bool(side(p.center))
    mesh.materials.clear()
    before = set(bpy.data.objects)
    k._select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    return {names[0]: ob, names[1]: next(iter(set(bpy.data.objects) - before))}


def drop_below(ob, ground, deep):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    low = {v for v in bm.verts if v.co.z < ground(v.co.x, v.co.y) - deep}
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(v in low for v in q.verts)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def far_mesh(parts, seed=1):
    """Silhouette piece: joined, flat, few triangles."""
    ob = k.keep(flat(parts), name="Far")
    k.finish(ob, shade=0.4, shade_color=SHADE, light=0.03, ground=0.05, reach=12, mottled=0.04, smooth_angle=50, seed=seed)
    return ob


def lantern(at_, rng, size=1.0, cord=2.0):
    """Residents' lamp: resin pane between bent slats, bark lid. Hangs from `at_`."""
    p = Vector(at_)
    top = p - UP * cord
    out = mat(FABRIC, rod(p, top, 0.07 * size, C["rope"], 4))
    r = 0.55 * size
    lid = put(lathe([(0.12 * size, 0.28 * size), (r * 0.7, 0.12 * size), (r * 1.45, -0.18 * size), (r * 0.8, -0.1 * size), (0, 0)], C["bark_dark"], 7, [C["bark"], C["bark"], OLD, C["bark_dark"], C["bark_dark"]]), top, yaw=rng.uniform(0, 50))
    pane = put(lathe([(0, -1.5 * size), (r * 0.7, -1.42 * size), (r, -0.85 * size), (r * 0.82, -0.12 * size)], C["lamp"], 6, [mix(C["lamp"], C["paint"], 0.4), mix(C["lamp"], C["paint"], 0.3), C["lamp"], mix(C["lamp"], C["paint"], 0.25)]), top)
    slats = []
    for i in range(3):
        d = at(120 * i + 20, 1)
        slats.append(k.tube([(*(top + d * r * 0.9 - UP * 0.1 * size), 0.07 * size), (*(top + d * r * 1.16 - UP * 0.85 * size), 0.08 * size), (*(top + d * r * 0.5 - UP * 1.6 * size), 0.07 * size)], C["bark_dark"], sides=4, steps=2))
    return out + mat(WOOD, [lid] + slats) + mat(GLOW, pane)


# ---------------------------------------------------------------- the Elder Tree

# What it is: a tree older than the village, six strands that grew together over a hollow one can stand in; the lowest limb got so
# heavy that the residents propped it up, and generations of them built steps round the stem to the nest on top.
# Silhouette: spread roots with a gap below, a long low limb on a crutch to one side, flat leaf storeys with sky between them that
# get smaller upwards, and on top, held like in a hand, the dark bowl of the nest.

LIFT_AT, LIFT_TO, ZIP_A, ZIP_B = Vector((15.2, 27.7, -6)), Vector((2.9, 10.4, 97)), Vector((12.5, -3.7, 105)), Vector((75.5, -10.2, 77))
NEST = 97.0


def mound(x, y):
    """Relief3 mound of the plan: 7 high, radius 40; the origin of the tree is its top."""
    t = min(math.hypot(x, y) / 40, 1)
    return -7 * t * t * (3 - 2 * t)


def tree_way():
    """Corners of the walkway: 14 straight flights with one slope, counter-clockwise from the front."""
    radii = [27, 21.5, 17.8, 16.2, 15.6, 15.2, 15, 15, 15, 15.2, 15.5, 16, 16.6, 17.2, 16.2]
    corners = [at(-60 + 40 * i, r) for i, r in enumerate(radii)]
    low = mound(corners[0].x, corners[0].y) - 0.1
    far = [0.0]
    for a, b in zip(corners, corners[1:]):
        far.append(far[-1] + (b - a).length)
    for p, d in zip(corners, far):
        p.z = low + (NEST - low) * d / far[-1]
    return corners


def elder_tree(quick=False):
    rng = random.Random(77)
    way = tree_way()

    def keep_out(p):
        r = math.hypot(p.x, p.y)
        if r < 13.2 and 95 < p.z < 107.5:
            return True
        if math.hypot(p.x - LIFT_AT.x, p.y - LIFT_AT.y) < 6 and p.z < 112:
            return True
        gap, _ = segment_gap(p, LIFT_AT, LIFT_TO)
        if gap < 4.5 and 95 < p.z < 112:
            return True
        gap, z = segment_gap(p, ZIP_A, ZIP_B)
        if gap < 4.5 and z - 8 < p.z < z + 2:
            return True
        for a, b in zip(way, way[1:]):
            if min(a.z, b.z) - 3 < p.z < max(a.z, b.z) + 9:
                gap, z = segment_gap(p, a, b)
                if gap < 4.6 and z - 2 < p.z < z + 8.5:
                    return True
        return False

    def line(points):
        return [(*at(a, r, z), w) for a, r, z, w in points]

    ring = [(-9.5, 14.2, 4.9), (-3, 12.6, 4.5), (3, 11.0, 3.8), (9, 9.4, 3.5), (15, 7.5, 3.5), (22, 6.0, 3.4), (30, 5.2, 3.2), (38, 5.0, 3.0)]
    turned = lambda z: 78 * f.ramp([(0,), (0.12,), (0.5,), (0.86,), (1,)], (z - 10) / 32)[0]
    strands = {}
    for i, a in enumerate((-38, 8, 62, 118, 172, 218)):
        strands[i] = [(a + turned(z) + rng.uniform(-2, 2), r + rng.uniform(-0.3, 0.3), z, w * (1.12 if i in (3, 5) else 0.95 if i == 2 else 1)) for z, r, w in ring]
    # azimuth at the fork: 40, 86, 140, 196, 250, 296
    lead_a = [(56, 4.6, 48, 2.7), (72, 4.2, 57, 2.5), (74, 4.4, 66, 2.25), (58, 5.6, 76, 1.95), (40, 8.6, 85, 1.6), (30, 12.6, 93, 1.25), (28, 15.2, 100, 0.95), (27, 15.8, 106, 0.55)]
    lead_b = [(156, 4.6, 47, 2.8), (178, 4.3, 57, 2.6), (190, 4.4, 67, 2.35), (192, 5.6, 77, 2.0), (189, 8.4, 86, 1.65), (187, 12.2, 93, 1.3), (186, 14.8, 100, 1.0), (186, 14.6, 108, 0.6)]
    lead_c = [(308, 4.7, 47, 2.7), (320, 4.3, 57, 2.5), (318, 4.4, 66, 2.3), (304, 5.6, 76, 1.95), (294, 8.6, 85, 1.6), (290, 12.4, 93, 1.25), (288, 15.0, 100, 0.95), (287, 15.4, 106.5, 0.55)]
    lines = [
        strands[0] + lead_a, strands[2] + lead_b, strands[5] + lead_c,
        strands[3][:5] + [(150, 6.2, 22.5, 3.7), (163, 8.6, 27.5, 3.5), (172, 13, 31.2, 3.2), (177, 19, 32.8, 2.8), (180, 26, 32.6, 2.5), (182, 33, 34.6, 1.9), (185, 38.5, 39.5, 1.0)],
        strands[4] + [(254, 6.6, 42, 2.7), (259, 12, 46, 2.3), (263, 19, 49.5, 1.8), (267, 26.5, 52.5, 1.3), (269, 33, 57.5, 0.7)],
        strands[1] + [(88, 6.0, 44, 2.6), (94, 10.5, 50, 2.2), (101, 18, 54, 1.7), (106, 26, 57, 1.2), (108, 32, 61.5, 0.65)],
    ]
    limbs = [
        [(312, 4.6, 45, 2.0), (326, 8.6, 51.5, 1.95), (337, 17, 56, 1.65), (343, 28, 58, 1.25), (346, 37, 63.5, 0.6)],
        [(26, 5.0, 28, 1.9), (17, 10, 34.5, 1.75), (10, 18, 38.5, 1.4), (5, 25, 40.5, 1.0), (3, 30, 45, 0.55)],
        [(184, 4.6, 58, 2.0), (199, 8.6, 65, 1.7), (211, 17, 69, 1.4), (217, 28, 71, 1.0), (221, 36, 76, 0.5)],
        [(150, 4.6, 62, 1.7), (131, 9, 68.5, 1.45), (127, 18, 71.5, 1.1), (125, 28, 75.5, 0.55)],
        [(262, 4.4, 67, 1.6), (247, 9, 74, 1.4), (241, 18, 78, 1.1), (237, 30, 82, 0.55)],
        [(300, 6.4, 78, 1.4), (287, 12.5, 82.5, 1.15), (281, 20, 85.5, 0.9), (277, 29, 90, 0.45)],
        [(29, 14.2, 97, 0.9), (24, 21, 97.8, 0.75), (20, 28, 100.5, 0.4)],
        [(188, 10.5, 89.5, 1.2), (186, 18, 91.5, 0.95), (189, 28, 94.5, 0.5)],
        [(320, 4.6, 59, 1.5), (331, 9, 64, 1.4), (342, 17, 67.8, 1.15), (348, 26, 71.5, 0.85), (350, 34, 77.5, 0.45)],
        [(290, 13.5, 95, 0.8), (278, 19, 97, 0.6), (270, 23.5, 100, 0.35)], [(289, 14, 96, 0.8), (297, 20, 97, 0.6), (303, 24.5, 99.6, 0.35)],
        [(187, 14, 97, 0.8), (199, 19, 96.5, 0.6), (207, 23.5, 98, 0.35)], [(186, 14.6, 99, 0.7), (175, 19, 100, 0.5), (168, 22.5, 102, 0.3)], [(28, 15.4, 100, 0.6), (36, 19, 101, 0.45), (40, 21.5, 102.6, 0.3)],
        [(82, 6, 72, 1.1), (92, 14, 75.5, 0.85), (100, 23, 79.5, 0.4)],
        # second order
        [(174, 16, 32.4, 1.6), (163, 23, 38, 1.2), (156, 30, 43.5, 0.6)], [(181, 29, 33.4, 1.5), (194, 33, 38.5, 1.0), (201, 36, 44.5, 0.5)],
        [(178, 21.5, 33.6, 1.2), (192, 24.5, 39.5, 0.9), (199, 27, 44, 0.45)],
        [(262, 17, 48.8, 1.3), (248, 24, 53, 0.95), (242, 30, 58, 0.45)], [(265, 23, 51.2, 1.1), (281, 28, 55.5, 0.8), (288, 32, 60.5, 0.4)],
        [(103, 21, 55.4, 1.1), (119, 27, 59.5, 0.8), (126, 31, 65, 0.4)], [(98, 15, 52.6, 1.1), (86, 21, 58.5, 0.8), (82, 24.5, 65, 0.4)],
        [(341, 21, 57.6, 1.1), (357, 28, 61.5, 0.8), (4, 33, 66.5, 0.4)], [(335, 14.5, 55.4, 1.1), (320, 22, 60, 0.8), (313, 28, 65.5, 0.4)],
        [(10, 17, 38.2, 1.0), (22, 24, 44, 0.7), (27, 28, 50, 0.35)], [(8, 22, 39.4, 0.9), (353, 28, 43, 0.65), (347, 32, 48.5, 0.35)],
        [(213, 19, 70, 0.9), (200, 25, 74.5, 0.65), (194, 28, 80, 0.35)], [(243, 14, 76.8, 0.9), (256, 20, 80, 0.65), (262, 24, 85.5, 0.35)],
    ]
    wood = [f.limb(line(p), sides=18, steps=4, lobes=3, depth=0.27, twist=0.13, seed=i * 1.7) for i, p in enumerate(lines)]
    wood += [f.limb(line(p), sides=11, steps=4, lobes=3, depth=0.16, twist=0.2, seed=i) for i, p in enumerate(limbs)]
    wood.append(f.limb(line([(0, 0, 16.5, 2.2), (0, 0, 20, 4.4), (0, 0.4, 32, 4.4), (0, 0.4, 46, 3.6), (0, 0, 60, 2.2), (0, 0, 70, 1.0)]), sides=12, steps=3, lobes=5, depth=0.1))
    # younger strands that climb round the old ones
    for i, (a, z0, z1, turn, w) in enumerate(((-50, -8, 40, 95, 1.0), (30, -7, 33, -80, 0.95), (92, -8, 40, 110, 1.2), (150, -7, 30, -75, 0.9), (196, -8, 44, 90, 1.05), (236, 9, 52, 100, 0.8), (-20, 12, 58, -120, 0.75), (120, 10, 62, 150, 0.7))):
        pts = []
        for s in range(8):
            z = z0 + (z1 - z0) * s / 7
            r = f.ramp([(16.2,), (14.4,), (12.2,), (10.4,), (9.0,), (8.4,), (8.0,), (7.4,), (6.8,), (6.6,)], (z + 8) / 70)[0]
            pts.append((a + turn * (s / 7) ** 1.7 + 7 * math.sin(s * 1.9 + i * 2), r + 0.5 * math.sin(s * 2.1 + i), z, w * (1 - 0.45 * s / 7)))
        wood.append(f.limb(line(pts), sides=8, steps=4, lobes=2, depth=0.12, seed=i))
    # buttress roots: fins at the stem, then they crawl down the mound; the door (-90) stays free
    roots = ((-36, 30, 5.5, 1.5), (12, 35, 9.5, 1.9), (47, 32, 8, 1.7), (92, 37, 11, 2.0), (133, 33, 9, 1.8), (166, 36, 7.5, 1.7), (197, 34, 10, 1.9), (229, 36, 10.5, 2.0))
    feet = []
    for i, (a, far, high, w) in enumerate(roots):
        bend = rng.choice((-1, 1)) * rng.uniform(5, 11)
        g = lambda ang, r: mound(*at(ang, r)[:2])
        pts = [(a, 9.5, high + 3, w * 0.8), (a, 12.6, high, w * 1.1), (a + bend * 0.2, 16, g(a, 16) + high * 0.42, w * 1.05), (a + bend * 0.7, 21, g(a, 21) + high * 0.17, w * 0.9), (a + bend, 26.5, g(a, 26.5) + 0.35, w * 0.72), (a + bend * 0.7, far - 3, g(a, far - 3) - 0.1, w * 0.5), (a + bend * 0.4, far + 2, g(a, far + 2) - 1.8, w * 0.25)]
        wood.append(f.limb(line(pts), sides=11, steps=5, lobes=3, depth=0.13, twist=0.08, seed=a, flat=1.55))
        side = -1 if bend > 0 else 1
        fork = [(a + bend * 0.6, 19.5, g(a, 19.5) + high * 0.16, w * 0.7), (a + bend * 0.6 + side * 7, 24.5, g(a, 24.5) + 0.3, w * 0.55), (a + bend * 0.6 + side * 10, 29, g(a, 29) - 0.1, w * 0.4), (a + bend * 0.6 + side * 9, 33, g(a, 33) - 1.7, w * 0.2)]
        wood.append(f.limb(line(fork), sides=8, steps=4, lobes=2, depth=0.1, seed=a + 1, flat=1.2))
        feet.append([Vector(p[:3]) for p in line(pts)])
    sources = [k._tree_of(ob) for ob in wood[: len(lines)] + wood[len(lines) + len(limbs) + 1 :]]
    body = k.fuse(wood, voxel=0.5 if quick else 0.3, triangles=9000 if quick else 13600, smooth=1, name="Wood")
    drop_below(body, mound, 1.2)
    inside = lambda p: 0.75 * min(max(1 - math.hypot(p.x, p.y) / 9.5, 0) * 2.2, 1) * min(max((17 - p.z) / 8, 0), 1) if p.z < 17 else 0
    old_bark(body, mound, 77, moss=0.42, reach=5, dim=inside, sources=sources)
    tree = k._tree_of(body)

    # leaf storeys: angle, radius, height, reach
    storeys = [
        # low limb on the crutch
        (184, 38, 39.8, 8.0), (156, 31, 43.8, 8.2), (201, 36.5, 44.8, 7.4), (199, 27.5, 44.4, 6.4), (174, 28, 41, 6.6),
        # right, low and small
        (3, 31, 45.3, 6.4), (27, 28.5, 50.4, 6.2), (349, 31.5, 49, 5.8),
        # front
        (269, 33.5, 58, 8.6), (242, 31, 58.6, 8.2), (288, 33, 61, 7.2), (262, 24, 58, 6.2),
        # back
        (108, 32.5, 62, 8.6), (126, 32, 65.4, 7.8), (82, 24.5, 65.2, 5.6), (113, 24.5, 63, 5.8),
        # right, wide
        (346, 38, 64, 8.4), (4, 34.5, 67, 7.6), (313, 30, 66, 8.0), (332, 27, 65, 6.6), (350, 35, 78, 8.0), (339, 27, 75, 6.2),
        # upper storeys
        (221, 37, 76.5, 8.8), (194, 30, 80.4, 7.6), (208, 26, 77, 6.4), (125, 29, 76, 8.4), (141, 22, 79, 6.0), (237, 31, 82.5, 8.0), (262, 27, 86.5, 6.8), (277, 30, 90.4, 7.6), (296, 23, 88, 6.4), (100, 23, 80, 5.6),
        # around the nest
        (20, 29, 101, 7.0), (40, 21, 103, 4.8), (189, 29, 95, 7.6), (207, 23, 98.5, 5.6), (186, 17, 108.6, 7.0), (287, 18, 106.8, 6.2), (27, 18, 106.4, 5.6), (168, 22, 102.5, 5.2), (303, 24, 100, 5.8), (270, 23, 100.5, 5.4),
        # inner, in shade
        (60, 15, 61, 5.0), (230, 14, 66, 5.0), (150, 17, 57, 5.4), (300, 16, 57, 5.0),
    ]
    twigs = Leaves(78, keep_out)
    layers = {"leaves_low": Leaves(79, keep_out), "leaves_mid": Leaves(80, keep_out), "leaves_top": Leaves(81, keep_out)}
    low_t = (mix(C["deep"], C["bark_dark"], 0.1), C["teal"], mix(C["teal"], C["olive"], 0.35))
    mid_t = (C["deep"], mix(C["teal"], C["olive"], 0.12), mix(C["teal"], C["olive"], 0.5))
    top_t = (mix(C["deep"], C["teal"], 0.3), mix(C["teal"], C["olive"], 0.42), mix(C["olive"], C["dry"], 0.25))
    for i, (a, r, z, reach) in enumerate(storeys):
        name, tones = ("leaves_low", low_t) if z < 56 else ("leaves_mid", mid_t) if z < 84 else ("leaves_top", top_t)
        p = at(a, r, z)
        own = rng.uniform(-0.1, 0.34)  # no two storeys have quite the same green
        tones = tuple(mix(c, C["olive"], own * w) if own > 0 else mix(c, C["deep"], -own * 2) for c, w in zip(tones, (0.4, 1, 1.25)))
        near, _, _, gap = tree.find_nearest(p)
        if gap > 0.6:  # every storey hangs on its own twig
            from_ = tree.find_nearest(p * 0.86 - UP * 4)[0] if gap > 3 else near
            twigs.stick([(from_, 0.42), (from_.lerp(p, 0.55) - UP * 0.5, 0.32), (p, 0.2)], C["bark"], sides=5)
        count = 7 if reach > 6 else 6 if reach > 5 else 5
        f.crown(layers[name], twigs, p, reach, count, 7 if reach > 5.5 else 6, tones, rise=(-0.04, 0.2), flat=0.05, wind=0.1, straight=True, long=2.1 + reach * 0.22, wide=1.0 + reach * 0.07, droop=0.14, face=rng.uniform(0, 1), sink=1.1)
    hangers = (C["moss"], mix(C["moss"], C["dry"], 0.45), mix(C["dry"], C["moss"], 0.3))
    for a, r, z in ((165, 10, 33), (173, 15, 34), (178, 22, 35), (181, 29, 35), (184, 35, 38), (160, 26, 41), (260, 15, 48), (264, 22, 51), (14, 14, 37), (7, 23, 40), (340, 20, 57), (102, 20, 55), (105, 25, 57), (338, 15, 56)):
        for s in range(3):
            p = at(a + rng.uniform(-3, 3), r + rng.uniform(-2, 2), z - 14)
            hit, n, _, _ = tree.ray_cast(p, UP, 16)
            if hit is not None and not keep_out(hit):
                f.beard(layers["leaves_low"], hit, rng.uniform(3, 8.5), hangers, width=0.5, threads=2)
    # ferns that settled on the big limb
    for a, r in ((168, 11), (175, 17), (180, 24), (264, 14), (12, 13), (99, 13)):
        hit, n, _, _ = tree.ray_cast(at(a, r, 56 if a > 200 or 90 < a < 110 else 40), -UP)
        if hit is not None and not keep_out(hit + UP * 2):
            for j in range(6):
                d = f.polar(j * 1.05 + a)
                f.frond(layers["leaves_low"], hit - UP * 0.2, [(0, 0, 0), d * 1.3 + UP * 1.7, d * 2.7 + UP * 1.7, d * 3.8 + UP * 0.3], 1.1, 6, (C["moss"], C["grass"], C["olive"]), C["moss"], wide=0.5, hang=0.12, thick=0.08, first=0.3)
    pieces = split_at(body, lambda p: p.z > 40, ("wood_low", "wood_high"))
    pieces["wood_high"] = k.keep([pieces["wood_high"], twigs.object("Twigs")], name="High")
    for name, skin in layers.items():
        pieces[name] = skin.object(name)

    built = elder_build(tree, way, rng, feet)
    pieces.update({{"wood": "timber"}.get(m, m): ob for m, ob in built.items()})
    if "--check" in sys.argv:
        for a, b in zip(way, way[1:]):
            for t in (0.1, 0.35, 0.6, 0.85):
                p = a.lerp(b, t)
                side = (b - a).cross(UP).normalized()
                for s in (-2.4, 0, 2.4):
                    hit = tree.ray_cast(p + side * s + UP * 0.6, UP, 7)
                    if hit[0] is not None:
                        print("BLOCKED way at", [round(v, 1) for v in p], "side", s, "above", round(hit[3], 1))
        for d in ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)):
            hit = tree.ray_cast(LIFT_AT + Vector((*d, 0.5)), UP, 110)
            if hit[0] is not None:
                print("BLOCKED lift", d, round(hit[0].z, 1))
    return pieces


def elder_build(tree, way, rng, feet):
    """Everything people made: steps, rails, nest, crutch, lamps, the instrument of the researchers."""
    wood, ropes, extra, boxes = [], [], [], []
    points = {}
    # --- walkway: split treads on two poles, posts outside, two ropes
    long = sum((b - a).length for a, b in zip(way, way[1:]))
    steps = int((way[-1].z - way[0].z) / 0.98)
    index, walked, far = 0, 0.0, [0.0]
    for a, b in zip(way, way[1:]):
        far.append(far[-1] + (b - a).length)

    def on_way(d):
        i = max(j for j in range(len(way) - 1) if far[j] <= d + 1e-6)
        return i, way[i].lerp(way[i + 1], (d - far[i]) / (far[i + 1] - far[i]))

    def heading(d):  # turns softly at the corners, so the treads fan out
        a, b = on_way(max(d - 2.4, 0))[1], on_way(min(d + 2.4, long - 1e-3))[1]
        return math.degrees(math.atan2(b.y - a.y, b.x - a.x))

    going = long / steps
    for s in range(steps):
        d = (s + 0.5) * going
        _, p = on_way(d)
        h = heading(d)
        fresh = s in (23, 24, 61)
        tone = mix(C["canvas"], C["bark"], 0.15) if fresh else tint(OLD, rng, 0.13)
        wood.append(put(box((0, 0, 0), (going * 1.1, 6.2 + rng.uniform(-0.35, 0.35), 0.34), tone, (rng.uniform(-1.4, 1.4), rng.uniform(-2, 2), rng.uniform(-2, 2)), bevel=0, crook=0.06, seed=s), p + UP * 0.3, yaw=h)[0])
    for i, (a, b) in enumerate(zip(way, way[1:])):
        out = (b - a).cross(UP).normalized()
        if out.dot((a + b) / 2) < 0:
            out = -out
        for s in (-2.3, 2.3):
            bow = -0.35 if i % 2 else -0.2
            wood.append(f.limb([(*(a + out * s - UP * 0.35), 0.36), (*(a.lerp(b, 0.5) + out * s + UP * (bow - 0.35)), 0.33), (*(b + out * s - UP * 0.35), 0.36)], sides=5, steps=1, lobes=2, depth=0.1, seed=i + s))
        boxes.append(slope(a + UP * 0.45, b + UP * 0.45, 6.2, 0.8, extra=2.0))
        top_a, top_b = a + out * 3.1 + UP * 2.6, b + out * 3.1 + UP * 2.6
        boxes.append(slope(top_a, top_b, 0.4, 3.2, walk=False, extra=1.0))
    posts = []
    n_posts = 27
    for j in range(n_posts + 1):
        d = min(max(long * j / n_posts, 0.6), long - 0.4)
        _, p = on_way(d)
        out = Vector((p.x, p.y, 0)).normalized()
        foot = p + out * 3.0
        lean = out * rng.uniform(0.0, 0.3)
        tall = rng.uniform(3.3, 3.9)
        wood.append(f.limb([(*(foot - UP * 0.9), 0.2), (*(foot + lean * 0.5 + UP * tall * 0.5), 0.17), (*(foot + lean + UP * tall), 0.13)], sides=4, steps=1, lobes=2, depth=0.12, seed=j))
        posts.append((foot + lean * 0.95 + UP * (tall - 0.35), foot + lean * 0.5 + UP * tall * 0.5))
        if j % 2 == 0 and p.z > 4:  # strut to the stem
            low = p - UP * 0.9 + out * 1.6
            goal = Vector((p.x, p.y, 0)).normalized()
            hit, _, _, gap = tree.ray_cast(p - UP * 5.5 + out * 1.0, (-goal - UP * 0.12).normalized(), 18)
            if hit is not None:
                wood.append(f.limb([(*low, 0.27), (*(low.lerp(hit, 0.5) - UP * 0.4), 0.3), (*(hit - goal * 0.6), 0.36)], sides=5, steps=1, lobes=2, depth=0.12, seed=j))
            hit2, _, _, _ = tree.ray_cast(p - UP * 0.9, -goal, 16)
            if hit2 is not None:
                wood.append(rod(p - UP * 0.75 + out * 2.6, hit2 - goal * 0.5 - UP * 0.1, 0.24, C["bark"], 6))
    for (a, a2), (b, b2) in zip(posts, posts[1:]):
        ropes += [hang(a, b, rng.uniform(0.25, 0.5), 0.1, C["rope"], 4, 4), hang(a2, b2, rng.uniform(0.15, 0.35), 0.08, C["rope"], 3, 3)]
    points["way_start"] = anchor(way[0] + UP * 0.5, way[0] - way[1])
    points["way_middle"] = anchor(way[7] + UP * 0.5)
    points["way_end"] = anchor(way[-1] + UP * 0.5)

    # --- nest: floor of split planks on a woven bowl
    gaps = ((140, 13), (68, 15), (-14, 13))  # way, lift, zip line
    open_at = lambda a: any(abs((a - g + 180) % 360 - 180) < w for g, w in gaps)
    turn, wide = 24, 1.62
    for i in range(16):
        x = -13 + (i + 0.5) * 26 / 16
        half = math.sqrt(max(13.1**2 - x * x, 4)) + rng.uniform(-0.25, 0.3)
        cut_ = rng.uniform(-3, 3)
        for y0, y1 in ((-half, cut_ - 0.06), (cut_ + 0.06, half)):
            wood.append(put(box((0, 0, 0), (wide - 0.1, y1 - y0, 0.42), tint(OLD, rng, 0.13), (rng.uniform(-0.3, 0.3), rng.uniform(-1.2, 1.2), 0), bevel=0, crook=0.05, seed=i * 3), Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((x, (y0 + y1) / 2, NEST - 0.22)), yaw=turn)[0])
    for x in (-7.5, 0, 7.5):  # joists
        a, b = (Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((s * math.sqrt(169 - x * x), x, NEST - 0.8)) for s in (-1, 1))
        wood.append(f.limb([(*a, 0.42), (*a.lerp(b, 0.5), 0.5), (*b, 0.42)], sides=7, steps=2, lobes=2, depth=0.1, seed=x))
    for level, (r, z, w) in enumerate(((13.5, NEST - 1.6, 0.62), (13.9, NEST + 0.1, 0.6), (14.2, NEST + 1.5, 0.5), (14.3, NEST + 2.7, 0.44))):
        for lace in (0, 1):  # two withies that wind round each other
            run = []
            for j in range(0, 46):
                a = j * 8.0
                if level >= 1 and open_at(a) and not (level == 1 and not (abs((a - 140 + 180) % 360 - 180) < 13)):
                    if len(run) > 3:
                        wood.append(k.tube(run, tint(C["bark"], rng, 0.12), sides=4, steps=1))
                    run = []
                    continue
                q = a / 360 * TAU * 9 + lace * math.pi + level
                p = at(a, r + math.sin(q) * 0.36, z + math.cos(q) * 0.42 + 0.3 * math.sin(a / 57.3 * 2 + level))
                run.append((*p, w * (0.85 if lace else 1) * rng.uniform(0.85, 1.12)))
            if len(run) > 3:
                wood.append(k.tube(run, tint(mix(C["bark"], C["bark_dark"], 0.25 * lace), rng, 0.1), sides=4, steps=1))
    for j in range(26):  # ribs of the bowl
        a = j * 360 / 26 + rng.uniform(-3, 3)
        high = NEST + (0.4 if open_at(a) else rng.uniform(2.6, 4.4))
        lean = rng.uniform(-9, 9)
        wood.append(k.tube([(*at(a - lean, 5.5, NEST - 5.6 + rng.uniform(-0.6, 0.6)), 0.3), (*at(a - lean * 0.4, 10.4, NEST - 4.2), 0.34), (*at(a, 13.5, NEST - 1.0), 0.32), (*at(a + lean * 0.2, 14.5, high), 0.14)], tint(C["bark"], rng, 0.16), sides=4, steps=1))
    for r, z in ((6.4, NEST - 5.3), (10.4, NEST - 3.9)):
        wood.append(k.tube([(*at(a, r + 0.4 * math.sin(a), z + 0.3 * math.cos(a * 0.7)), 0.42) for a in range(0, 361, 24)], C["bark_dark"], sides=5, steps=1))
    # landing at the end of the way
    end = way[-1]
    for i in range(5):
        wood.append(put(box((0, 0, 0), (1.3, 6.4, 0.38), tint(OLD, rng, 0.12), bevel=0, crook=0.05, seed=i), at(146 + i * 0.4, 18.6 - i * 1.32, NEST - 0.14 + 0.02 * i), yaw=146)[0])
    boxes.append(collider(at(146, 15.6, NEST - 0.5), (6.6, 6.6, 1.0), (0, 146, 0), True))
    for a in (0, 45, 90, 135):  # floor: four strips make an octagon
        boxes.append(collider((0, 0, NEST - 0.75), (25.4, 10.6, 1.5), (0, a, 0), True))
    for a in range(0, 360, 30):
        if not open_at(a) and not open_at(a + 6) and not open_at(a - 6):
            p = at(a, 14.0, NEST + 1.4)
            boxes.append(collider(p, (7.4, 0.8, 3.6), (0, a + 90, 0)))
    for a, r, size in ((205, 10.6, 1.25), (217, 11.2, 0.95), (249, 11.1, 1.1)):  # baskets of the seed gatherers
        shape = [(0.62, 0), (0.95, 0.5), (1.02, 1.15), (0.8, 1.75), (0.88, 1.9), (0.7, 1.86), (0.6, 1.3), (0, 1.2)]
        tones = [C["bark_dark"], C["bark"], OLD, C["bark"], mix(C["canvas"], C["bark"], 0.3), C["bark_dark"], C["bark_dark"], mix(C["rust"], C["bark_dark"], 0.35)]
        wood.append(put(lathe([(x * size, z * size) for x, z in shape], C["bark"], 9, tones), at(a, r, NEST), yaw=a, pitch=rng.uniform(-3, 3))[0])
    roll = cloth([[at(232 + 7 * i, 8.6 + 0.9 * j, NEST + 0.12 + 0.1 * math.sin(i * 2 + j)) for j in range(5)] for i in range(4)], 0.14, C["canvas"], lambda t, s: mix(C["canvas"], C["rust"], 0.55 if 0.2 < s < 0.45 else 0.1))
    ropes.append(roll)
    points |= {"nest": anchor((0, 0, NEST)), "lift_start": anchor(LIFT_AT), "lift_arrival": anchor(LIFT_TO), "zip_start": anchor((10.4, -2.9, NEST), (1, -0.13, 0))}

    # --- crutch below the low limb: two trunks with forked heads, tied with rope
    for a, r, lean, w in ((179, 27, 4.2, 0.95), (176.5, 20.5, -3.4, 0.72)):
        top = tree.ray_cast(at(a, r, 12), UP, 30)[0]
        foot = at(a - 6 if lean > 0 else a + 5, r + lean, 0)
        foot.z = mound(foot.x, foot.y) - 0.6
        head = top - UP * 2.4
        wood.append(f.limb([(*foot, w * 1.2), (*foot.lerp(head, 0.45), w), (*head, w * 0.9)], sides=9, steps=4, lobes=3, depth=0.12, twist=0.1, seed=a))
        out = Vector((0, 1, 0))
        for s in (-1, 1):
            wood.append(f.limb([(*(head - UP * 0.8), w * 0.7), (*(head + out * s * 1.7 + UP * 1.3), w * 0.62), (*(head + out * s * 2.6 + UP * 4.6), w * 0.42)], sides=7, steps=3, lobes=2, depth=0.12, seed=s))
        for j in range(4):  # lashing
            q = head.lerp(foot, 0.012 + 0.018 * j)
            ropes.append(put(lathe([(w * 1.02, -0.2), (w * 1.16, 0), (w * 1.02, 0.2)], tint(C["rope"], rng, 0.1), 9), q))
        for j in range(5):  # stones that wedge the foot
            b = j * 72 + 20
            q = foot + at(b, w * 1.9)
            extra += mat(STONE, put(box((0, 0, 0), (1.7, 1.3, 1.4), tint(mix(C["rock"], C["rock_dark"], 0.4), rng, 0.12), (rng.uniform(-15, 15), rng.uniform(-15, 15), 0), bevel=0.16, crook=0.12, seed=j), (q.x, q.y, mound(q.x, q.y) + 0.25), yaw=b))
        boxes.append(slope(foot + Vector((0, 1.0, 0)), head + Vector((0, 1.0, 0)), 2.0, 2.0, walk=False))
    points["crutch"] = anchor(at(173, 31, mound(31, 0)))
    # old rope sling with a swing for the young below the limb
    top = tree.ray_cast(at(181.5, 33.5, 14), UP, 30)[0]
    if top is not None:
        seat = Vector((top.x, top.y, mound(top.x, top.y) + 2.0))
        for s in (-1, 1):
            ropes.append(rod(top + Vector((0, s * 1.4, 1.0)), seat + Vector((0, s * 1.5, 0)), 0.1, C["rope"], 4))
        wood.append(box(seat, (1.3, 4.2, 0.35), OLD, (0, 4, 0), bevel=0.05, crook=0.06))
        points["swing"] = anchor(seat, (-1, 0, 0))

    # --- lamps: one in the hollow, some along the way, some below the limbs
    lamps = [((0.5, 0.8, 16.5), 1.5, 4.5)]
    for a, r, z0 in ((170, 14, 20), (181, 30, 22), (262, 17, 38), (266, 24, 40), (10, 17, 28), (340, 19, 47), (101, 17, 43)):
        hit = tree.ray_cast(at(a, r, z0), UP, 26)[0]
        if hit is not None:
            lamps.append((hit + UP * 0.2, rng.uniform(1.15, 1.45), rng.uniform(3, 6)))
    for j in (1, 6, 11, 16, 21, 26):
        a = posts[j][0]
        lamps.append((a + UP * 0.45 + Vector((a.x, a.y, 0)).normalized() * 0.45, 0.75, 0.4))
    for i, (p, size, cord) in enumerate(lamps):
        extra += lantern(p, rng, size, cord)
        if i < 8:
            points[f"lamp_{i + 1}"] = anchor(Vector(p) - UP * (cord + 0.8 * size))
    # --- sap gauge of the researchers, strapped to the stem beside the door, cable down into the ground
    hit, n, _, _ = tree.ray_cast(at(-128, 30, 5.2), -at(-128, 1), 30)
    if hit is not None:
        yaw, tilt = math.degrees(math.atan2(n.y, n.x)) + 90, -math.degrees(math.asin(max(min(n.z, 0.6), -0.6)))
        dark = mix(C["metal_dark"], C["olive"], 0.25)
        case = [box((0, -0.3, 0), (1.7, 0.9, 2.3), dark, bevel=0.1, edge=True), box((0, -0.34, 1.2), (1.95, 1.15, 0.28), C["steel"], (4, 0, 0), bevel=0.05)]
        case += [box((0.42, -0.78, -0.55 + 0.3 * j), (0.62, 0.1, 0.14), C["steel"], bevel=0) for j in range(4)] + [rod((-0.38, -0.7, 0.35), (-0.38, -0.92, 0.35), 0.36, C["steel"], 9)]
        case += [rod((0.6, -0.2, 1.2), (0.7, -0.3, 3.0), 0.05, C["metal_dark"], 5)]
        case += mat(GLOW, rod((-0.38, -0.9, 0.35), (-0.38, -0.95, 0.35), 0.24, C["glow"], 8))
        extra += put(case, hit - n * 0.1, yaw=yaw, pitch=tilt)
        q = hit + at(-128, 0.5)
        extra.append(o.tube([q - UP * 1.2, q - UP * 2.4 + at(-128, 0.5), q + at(-128, 1.6) - UP * 4.4, at(-125, 20, mound(20, 0) + 0.1), at(-118, 27, mound(27, 0) + 0.05), at(-110, 33, mound(33, 0) - 0.5)], 0.13, C["rubber"], 4, 3))
        points["gauge"] = anchor(hit, at(-128, 1))
    # --- trunk and roots for the colliders
    for a in (-38, 8, 62, 118, 172, 218):
        boxes.append(collider(at(a, 11.6, 5), (7.0, 7.0, 20), (0, a, 0)))
    boxes += [collider((0, 0, 27), (15.5, 15.5, 24), (0, 20, 0)), collider((0, 0, 54), (12, 12, 32), (0, 50, 0))]
    boxes.append(slope(at(172, 8, 29.5), at(181, 33, 35.4), 5, 5, walk=True))
    for line_ in feet:
        boxes.append(slope(line_[1] + UP * 1.5, line_[3] + UP * 1.3, 3.0, 5.5, walk=False))
    points |= {"door": anchor((0, -13.5, 0.4), (0, -1, 0)), "hollow": anchor((0, 0, 0.3)), "front": anchor((0, -24, mound(24, 0)), (0, -1, 0))}
    ANCHORS["elder_tree"] = {"anchors": points, "colliders": boxes, "note": "Stand it with yaw 174 (slot of the plan): the front with the door looks to the village, lift_start is then at (18, -6, -26) and lift_arrival at (4, 97, -10) from the origin in world axes. The ground must fall like the mound of the plan (7 high, radius 40); y of the lift start is the ground there."}
    return o.done(wood_parts(wood, ropes, extra), reach=3.5, ground=0.0, shade=0.55, smooth=40)


def wood_parts(wood, ropes, extra):
    return mat(WOOD, wood) + mat(FABRIC, ropes) + flat(extra)


def elder_tree_far():
    """At most 700 triangles: strands, limbs, nest and one bent plate per leaf storey."""
    rng = random.Random(5)
    parts = []
    line = lambda pts: [(*at(a, r, z), w) for a, r, z, w in pts]
    for pts in ([(0, 0, -6, 14), (0, 0, 4, 11), (0, 0, 16, 9.2), (0, 0, 34, 7.8), (0, 0, 60, 6), (0, 0, 80, 4)],
                [(150, 6, 24, 4), (172, 14, 31.5, 3.4), (180, 27, 33, 2.6), (185, 38, 39.5, 1)], [(254, 6, 42, 3), (263, 19, 49.5, 2), (269, 33, 57.5, 0.8)], [(88, 6, 44, 3), (101, 18, 54, 2), (108, 32, 61.5, 0.8)],
                [(326, 8, 51, 2.4), (343, 25, 58.5, 1.4), (346, 33, 64, 0.7)], [(17, 9, 34, 2.2), (5, 27, 41, 1.2), (3, 33, 45, 0.7)], [(199, 8, 65, 2), (218, 24, 72, 1)], [(247, 8, 74, 1.8), (237, 25, 82, 0.8)],
                [(130, 8, 68, 1.8), (125, 24, 76, 0.8)], [(40, 5, 78, 2.2), (28, 15, 100, 1.1)], [(189, 5, 78, 2.2), (186, 14.6, 108, 0.8)], [(290, 5, 78, 2.2), (287, 15.2, 106, 0.8)], [(173, 31, -6, 1.2), (179, 27, 31, 1.1)]):
        rows = line(pts)
        parts.append(f.limb(rows, sides=8 if rows[0][3] > 10 else 4, steps=1, lobes=3, depth=0.08 if rows[0][3] > 10 else 0))
    parts.append(put(lathe([(0, -6.5), (7, -6), (13, -3.6), (14.6, 1), (14, 3), (12.4, 0)], C["bark"], 9), (0, 0, NEST)))
    for a, far in ((-36, 26), (12, 30), (47, 28), (92, 32), (133, 29), (170, 31), (200, 30), (229, 32)):
        parts.append(make([at(a - 9, 11, -4), at(a + 9, 11, -4), at(a, 11, 9), at(a, far, -6)], [(0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 3, 1)], C["bark"]))
    plates = ((180, 31, 42, 15, 10), (200, 34, 45, 9, 8), (156, 31, 44, 9, 8), (5, 31, 47.5, 12, 10), (264, 30, 59, 13, 10), (290, 31, 61.5, 8, 7), (108, 30, 63.5, 13, 8), (350, 32, 66, 14, 9), (314, 27, 65.5, 8.5, 8), (212, 27, 77.5, 12, 8), (127, 23, 77, 8.5, 7), (245, 25, 84.5, 10, 7), (280, 23, 91, 8, 6),
              (24, 24, 102.5, 8, 5.5), (192, 23, 97, 8.5, 6), (186, 17, 108.5, 7, 5.5), (285, 18, 106, 7, 5), (27, 17, 106.5, 5.5, 5), (298, 22, 100.5, 5.5, 5))
    for i, (a, r, z, long, wide) in enumerate(plates):
        p, n = at(a, r, z), 8 if long > 6 else 6
        rim = [p + Matrix.Rotation(math.radians(a + 90), 3, "Z") @ Vector((math.cos(j / n * TAU) * long * rng.uniform(0.72, 1.12), math.sin(j / n * TAU) * wide * rng.uniform(0.72, 1.12), -rng.uniform(0.6, 1.7))) for j in range(n)]
        t = z / 110
        tone = mix(mix(C["teal"], C["deep"], 0.25), mix(C["teal"], C["olive"], 0.5), t)
        parts.append(make([p + UP * 1.4, p - UP * 0.6, *rim], [(0, 2 + j, 2 + (j + 1) % n) for j in range(n)] + [(1, 2 + (j + 1) % n, 2 + j) for j in range(n)], tone))
    return {"far": far_mesh(parts, 5)}


# ---------------------------------------------------------------- signal tower

# What it is: the radio mast of the researchers on three steel legs; the residents hung their old weight-driven clockwork below the
# platform, so it shows the time to the whole village and signals the weather with flags.
# Silhouette: spread tripod with the pendulum in it, a disc-like platform, the open clock ring above, a yard with flags on slanted lines.


def ring_gear(r, teeth, thick, color, spokes=5, bore=0.35, tooth=None):
    """Spoked gear wheel with real teeth, axis along Y, centre in the origin."""
    tooth = tooth or r * 0.13
    outer = []
    for i in range(teeth):
        for t, q in ((-0.27, r), (-0.17, r + tooth), (0.17, r + tooth), (0.27, r)):
            a = (i + t) / teeth * TAU
            outer.append((math.cos(a) * q, math.sin(a) * q))
    n = len(outer)
    inner = [(math.cos((i + 0.5) / n * TAU - 0.5 / teeth * TAU) * r * 0.78, math.sin((i + 0.5) / n * TAU - 0.5 / teeth * TAU) * r * 0.78) for i in range(0, n, 4)]
    m = len(inner)
    verts, faces, paints = [], [], []
    for y in (-thick / 2, thick / 2):
        verts += [(x, y, z) for x, z in outer] + [(x, y, z) for x, z in inner]
        paints += [o.worn(color)] * n + [mix(color, C["soot"], 0.25)] * m
    s = n + m
    for i in range(n):
        faces.append((i, (i + 1) % n, s + (i + 1) % n, s + i))
    for i in range(m):
        faces.append((n + i, s + n + i, s + n + (i + 1) % m, n + (i + 1) % m))
        for side in (0, s):
            a, b = side + n + i, side + n + (i + 1) % m
            quad = [side + (4 * i + j) % n for j in range(5)]
            faces.append((a, *quad, b) if side else (b, *quad[::-1], a))
    out = [make(verts, faces, color, paints, name="Gear")]
    for i in range(spokes):
        a = i / spokes * TAU + 0.3
        out.append(beam((math.cos(a) * bore * 0.6, 0, math.sin(a) * bore * 0.6), (math.cos(a) * r * 0.82, 0, math.sin(a) * r * 0.82), r * 0.13, color, depth=thick * 0.6, bevel=0))
    out.append(rod((0, -thick * 0.9, 0), (0, thick * 0.9, 0), bore, o.worn(color), 8))
    return out


def ring_band(r0, r1, z0, z1, color, sides=24, rim=None):
    """Flat ring with thickness around Z."""
    profile = [(r0, z0), (r1, z0), (r1, z1 - 0.05), (r1 - 0.08, z1), (r0 + 0.08, z1), (r0, z1 - 0.05), (r0, z0)]
    ob = lathe(profile, color, sides, [color, color, rim or o.worn(color), color, color, rim or o.worn(color), color])
    return ob


def lattice(a, b, wide0, wide1, cells, color, bar=0.13, sides=4):
    """Straight girder from a to b with `sides` chords and lacing."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    corner = lambda i, t: a.lerp(b, t) + (u * math.cos((i + 0.5) / sides * TAU) + v * math.sin((i + 0.5) / sides * TAU)) * (wide0 + (wide1 - wide0) * t) / 1.414
    out = [beam(corner(i, 0), corner(i, 1), bar * 1.7, color, bevel=0) for i in range(sides)]
    for c in range(cells):
        for i in range(sides):
            p, q = (corner(i, c / cells), corner(i + 1, (c + 1) / cells)) if (c + i) % 2 else (corner(i + 1, c / cells), corner(i, (c + 1) / cells))
            out.append(rod(p, q, bar * 0.55, mix(color, C["steel"], 0.5), 4))
    return out


def flag(a, b, long, kind, rng, color, second):
    """Signal flag on the line from a (top) to b, blows to +X and a little to the back."""
    a, b = Vector(a), Vector(b)
    wind = Vector((0.93, 0.32, -0.1)).normalized()
    rows = []
    ts = {"swallow": (0, 0.2, 0.34, 0.36, 0.64, 0.66, 0.85, 1), "wedge": (0, 0.29, 0.31, 0.55, 0.8, 1), "half": (0, 0.25, 0.5, 0.75, 1)}[kind]
    ss = (0, 0.49, 0.51, 1) if kind == "half" else (0, 0.5, 1)
    n = len(ts) - 1
    phase = rng.uniform(0, 6)
    color, second = mix(color, C["earth"], 0.2), mix(second, C["earth"], 0.16)
    for i, t in enumerate(ts):
        row = []
        for s in ss:
            p = a.lerp(b, s if kind != "wedge" else 0.5 + (s - 0.5) * (1 - 0.8 * t))
            fall = long * t
            if kind == "swallow" and i == n:
                fall -= long * 0.24 * (1 - abs(s - 0.5) * 2)
            row.append(p + wind * fall + Vector((-0.32, 0.93, 0)) * math.sin(t * 4.6 + phase + s) * 0.22 * long * t - UP * 0.1 * long * t * t)
        rows.append(row)

    def paint(t, s):
        t, s = ts[round(t * n)], ss[round(s * (len(ss) - 1))]
        if kind == "swallow":
            return second if 0.35 < t < 0.65 else color
        if kind == "wedge":
            return second if t < 0.3 else color
        return second if (s < 0.5) else color
    return cloth(rows, 0.05, color, paint)


def signal_tower():
    rng = random.Random(41)
    dark, steel, bone = C["metal_dark"], C["steel"], C["metal"]
    bronze = mix(rgb(150, 112, 62), C["metal_dark"], 0.18)
    parts, wood, ropes, stones, glow_ = [], [], [], [], []
    boxes = []
    deck, hub = 22.4, 31.8
    legs = (-30, 90, 210)
    leg_at = lambda a, z: at(a, 9.7 + (4.4 - 9.7) * z / deck, z)
    for i, a in enumerate(legs):
        foot, head = leg_at(a, 0.7), leg_at(a, deck - 0.4)
        parts += lattice(foot, head, 1.7, 1.3, 9, bone if i != 1 else tint(bone, rng, 0.1), 0.16)
        parts += [box((0, 0, 0), (0.1, 0.1, 0.1), dark, bevel=0)][:0]
        parts += put([box((0, 0, 0.55), (2.3, 2.3, 0.3), dark, edge=True), box((0, 0, 0.95), (0.5, 2.0, 0.8), dark, bevel=0.05)] + o.bolts([(sx * 0.85, sy * 0.85, 0.7) for sx in (-1, 1) for sy in (-1, 1)], UP, 0.16), at(a, 9.75), yaw=a)
        stones += put([box((0, 0, -0.15), (3.6, 3.4, 1.2), tint(C["rock_dark"], rng, 0.1), bevel=0.18, crook=0.05, seed=i), box((0.9, 1.9, -0.05), (1.5, 1.2, 1.0), tint(C["rock"], rng, 0.1), (8, 5, 20), bevel=0.14, crook=0.12, seed=i + 4)], at(a, 9.75), yaw=a + rng.uniform(-6, 6))
        boxes.append(slope(leg_at(a, 0) + UP * 0.2, leg_at(a, deck), 1.8, 1.8, walk=False))
    for z, w in ((10.5, 0.3), (16.8, 0.26)):  # collars between the legs
        for a, b in ((-30, 90), (90, 210), (210, 330)):
            parts.append(beam(leg_at(a, z), leg_at(b, z), w, dark, bevel=0.04))
    for a, b in ((-30, 90), (90, 210)):  # tension crosses, the front stays open
        for z0, z1 in ((1.6, 10.3), (10.3, 1.6), (10.7, 16.6), (16.6, 10.7)):
            parts.append(rod(leg_at(a, z0), leg_at(b, z1), 0.07, steel, 4))
    # platform: steel star, wooden deck, rail, canvas against the wind
    for i in range(8):
        a = i * 45 + 22.5
        parts.append(beam(at(a, 1.0, deck - 0.75), at(a, 6.7, deck - 0.45), 0.34, dark, depth=0.5, bevel=0.04))
        parts.append(beam(at(a, 6.75, deck - 0.35), at(a + 45, 6.75, deck - 0.35), 0.3, dark, depth=0.55, bevel=0.04))
    edge = 6.7 * math.cos(math.radians(22.5))
    for i in range(12):
        x = -edge + (i + 0.5) * 2 * edge / 12
        half = min(edge, 6.7 * math.cos(math.radians(22.5)) * 1.4142 - abs(x)) + rng.uniform(-0.1, 0.14)
        wood.append(box((x, 0, deck - 0.08), (2 * edge / 12 - 0.08, 2 * half, 0.3), C["canvas"] if i == 8 else tint(OLD, rng, 0.12), (0, rng.uniform(-1, 1), 0), bevel=0, crook=0.05, seed=i))
    gap = 1  # opening at the ladder
    for i in range(8):
        a = i * 45 + 22.5
        p, q = at(a, 6.6, deck), at(a + 45, 6.6, deck)
        parts.append(rod(p - UP * 0.5, p + UP * 3.3, 0.13, C["paint"] if i in (gap, gap + 1) else bone, 6))
        if i != gap:
            parts += [rod(p + UP * 3.2, q + UP * 3.2, 0.1, bone, 5), rod(p + UP * 1.7, q + UP * 1.7, 0.07, steel, 4)]
            boxes.append(slope(p + UP * 3.3, q + UP * 3.3, 0.4, 3.4, walk=False))
        if i in (4, 5, 6):
            sheet = [[p.lerp(q, 0.05 + 0.9 * u / 4) + UP * (0.35 + 2.75 * v / 3) + at(a + 22.5, 0.12 + 0.18 * math.sin(math.pi * u / 4) * math.sin(math.pi * v / 3)) for v in range(4)] for u in range(5)]
            ropes.append(cloth(sheet, 0.06, C["canvas"], lambda t, s, i=i: mix(C["canvas"], C["earth"] if i != 5 else C["paint"], 0.35 * (1 - s) if i != 5 else 0.4)))
    boxes += [collider((0, 0, deck - 0.45), (2 * edge, 0.84 * edge, 1.0), (0, t, 0), True) for t in (0, 45, 90, 135)]
    # ladder with hoops
    a = gap * 45 + 45
    side = at(a + 90, 1)
    for s in (-0.8, 0.8):
        parts.append(rod(at(a, 6.55, 0) + side * s, at(a, 6.55, deck + 3.4) + side * s, 0.12, C["paint"] if s > 0 else mix(C["paint"], C["bark_dark"], 0.2), 5))
    for i in range(23):
        parts.append(rod(at(a, 6.55, 1 + i * 0.95) + side * -0.8, at(a, 6.55, 1 + i * 0.95) + side * 0.8, 0.07, steel, 4))
    for z in (9, 12.6, 16.2, 19.8):
        hoop = [at(a, 6.55, z) + side * 0.8, at(a, 7.9, z + 0.1) + side * 1.0, at(a, 8.7, z + 0.1), at(a, 7.9, z + 0.1) - side * 1.0, at(a, 6.55, z) - side * 0.8]
        parts.append(k.tube([(*p, 0.07) for p in hoop], steel, sides=4, steps=1))
    for s, r in ((0, 8.68), (1.0, 7.9), (-1.0, 7.9)):
        parts.append(rod(at(a, r, 9) + side * s, at(a, r, 19.9) + side * s, 0.05, steel, 4))
    # clockwork below the platform: two frames, a train of wheels, pendulum, two weights on chains
    for y in (-1.5, 0.7):
        for x in (-2.7, 2.7):
            parts.append(beam((x * 1.15, y, deck - 0.7), (x * 0.82, y, 12.8), 0.3, dark, bevel=0.04))
        for z, x in ((19.9, 2.95), (13.2, 2.3)):
            parts.append(beam((-x, y, z), (x, y, z), 0.28, dark, bevel=0.04))
        parts.append(beam((0.4, y, 20), (0.4, y, 13.1), 0.22, dark, bevel=0))
    train = ((0.4, 16.2, 2.35, 26, 0.36, -0.35, 5), (-2.05, 18.45, 0.86, 11, 0.42, -0.35, 4), (-2.05, 18.45, 1.5, 18, 0.26, -0.95, 5), (0.35, 19.3, 0.72, 10, 0.36, -0.95, 3), (2.55, 14.1, 0.62, 9, 0.44, -0.35, 3), (2.55, 14.1, 1.25, 16, 0.26, 0.15, 4))
    for j, (x, z, r, teeth, thick, y, spokes) in enumerate(train):
        parts += put(ring_gear(r, teeth, thick, bronze if j % 2 == 0 else mix(bronze, steel, 0.45), spokes, 0.2 + r * 0.06), (x, y, z), roll=j * 11)
        if j in (0, 1, 3, 4):
            parts.append(rod((x, -1.6, z), (x, 0.8, z), 0.15, steel, 6))
    parts += put(lathe([(1.0, -0.7), (1.0, -0.6), (0.78, -0.55), (0.78, 0.55), (1.0, 0.6), (1.0, 0.7), (0, 0.7)], mix(bronze, dark, 0.4), 12), (0.4, 0.15, 16.2), pitch=90)
    parts += [rod((0.35, -0.95, 19.3), (0.35, -0.95, hub - 0.4), 0.12, steel, 6), rod((0.2, -1.75, 19.6), (-0.75, -1.75, 6.2), 0.1, steel, 5)]
    parts += put(lathe([(0, -0.16), (0.3, -0.16), (0.36, -0.08), (1.0, -0.08), (1.05, -0.15), (1.25, -0.1), (1.25, 0.1), (1.05, 0.15), (1.0, 0.08), (0.36, 0.08), (0.3, 0.16), (0, 0.16)], bronze, 16, [dark, dark, bronze, mix(bronze, dark, 0.35), steel, steel, steel, steel, mix(bronze, dark, 0.35), bronze, dark, dark]), (-0.78, -1.75, 5.7), pitch=90)
    for x, z, kind in ((1.35, 8.4, 0), (-0.55, 10.9, 1)):
        for j in range(int((16 - z) / 0.62)):
            parts.append(box((x, 0.15, z + 1.4 + j * 0.62), (0.16, 0.26, 0.5) if j % 2 else (0.26, 0.16, 0.5), steel, bevel=0))
        if kind:  # a stone in an iron basket
            stones.append(put(box((0, 0, 0), (1.2, 1.2, 1.9), C["rock"], (0, 0, 20), bevel=0.2, crook=0.12, seed=9), (x, 0.15, z))[0])
            parts += [rod((x + math.cos(q) * 0.72, 0.15 + math.sin(q) * 0.72, z - 1.0), (x + math.cos(q) * 0.3, 0.15 + math.sin(q) * 0.3, z + 1.4), 0.05, dark, 4) for q in (0.4, 2.0, 3.5, 5.1)]
        else:  # an old fuel drum does as the second weight
            parts.append(put(lathe([(0.7, -1.1), (0.82, -1.05), (0.82, -0.4), (0.9, -0.34), (0.82, -0.28), (0.82, 0.35), (0.9, 0.41), (0.82, 0.47), (0.82, 1.05), (0.7, 1.1), (0, 1.1)], C["paint"], 10, [C["rust"], C["rust"], C["paint"], o.worn(C["paint"]), C["paint"], C["paint"], o.worn(C["paint"]), C["paint"], mix(C["paint"], C["rust"], 0.5), C["rust"], C["rust"]]), (x, 0.15, z), roll=4)[0])
            parts.append(put(lathe([(0, -1.1), (0.7, -1.1)][::-1], C["rust"], 10), (x, 0.15, z), roll=4)[0])
    # mast with the open clock ring in front and at the back
    parts += lattice((0, 0, deck - 0.6), (0, 0, 40.5), 1.7, 0.95, 9, bone, 0.13)
    for sign in (-1, 1):
        ring = ring_band(3.45, 4.35, 0, 0.3, bone, 30)
        ticks = []
        for i in range(12):
            q = i / 12 * TAU
            big = i % 3 == 0
            ticks.append(put(box((0, 0, 0), (0.42 if big else 0.2, 1.5 if big else 0.62, 0.1), dark, bevel=0), (math.sin(q) * (3.6 if big else 3.9), math.cos(q) * (3.6 if big else 3.9), 0.34), yaw=-math.degrees(q))[0])
        back = [beam((math.cos(q) * 0.5, math.sin(q) * 0.5, -0.1), (math.cos(q) * 3.6, math.sin(q) * 3.6, -0.05), 0.16, dark, bevel=0) for q in (0.8, 2.35, 3.95, 5.5)]
        hubcap = lathe([(0.55, -0.2), (0.55, 0.2), (0.3, 0.42), (0, 0.45)], bronze, 10)
        dial = [ring, hubcap] + ticks + back
        dial += mat(GLOW, [put(box((0, 0, 0), (0.2, 0.5, 0.08), C["lamp"], bevel=0), (math.sin(i / 4 * TAU) * 4.12, math.cos(i / 4 * TAU) * 4.12, 0.36), yaw=-i * 90)[0] for i in range(4)])
        parts += put(dial, (0, sign * 1.75, hub), pitch=90 if sign < 0 else 90, yaw=0 if sign < 0 else 180)
        for x, z in ((-2.7, 2.7), (2.7, 2.7), (-2.7, -2.7), (2.7, -2.7)):
            parts.append(rod((x, sign * 1.7, hub + z), (x * 0.24, sign * 0.4, hub + z * 1.25), 0.09, dark, 5))
    # head: horn, yard, flag lines, aerials, lamp
    for yaw, z in ((-28, 37.6), (150, 38.4)):
        horn = put(lathe([(0.22, 0), (0.26, 0.9), (0.42, 1.7), (0.85, 2.3), (1.25, 2.6), (1.2, 2.66), (0.75, 2.3), (0.3, 1.7), (0, 1.5)], C["paint"], 12, [dark, C["paint"], C["paint"], C["paint"], o.worn(C["paint"]), o.worn(C["paint"]), C["rust"], C["soot"], C["soot"]]), pitch=90)
        horn += [box((0, 0.0, -0.05), (0.7, 0.7, 0.7), dark, bevel=0.06)]
        parts += put(horn, at(yaw - 90, 0.9, z), yaw=yaw, pitch=4)
    parts += [rod((0, 0, 40.2), (0.15, 0, 45.8), 0.2, bone, 7, 0.13), beam((-6.6, -0.35, 39.4), (6.8, -0.35, 40.3), 0.3, dark, bevel=0.05), beam((-3.4, -0.3, 43.4), (3.2, -0.3, 43.1), 0.2, dark, bevel=0)]
    parts += [rod((0.1, -0.3, 45.2), (s * 6.4, -0.35, 39.85 + s * 0.4), 0.05, steel, 4) for s in (-1, 1)]
    parts += [rod((-3.2, -0.3, 42.4), (-3.2, -0.3, 45.2), 0.05, bone, 4), rod((-2.4, -0.3, 42.6), (-2.4, -0.3, 44.6), 0.05, bone, 4), rod((2.9, -0.3, 41.8), (2.9, -0.3, 44.8), 0.05, bone, 4), box((2.1, -0.3, 43.9), (0.8, 0.35, 1.5), bone, edge=True)]
    parts += [lathe([(0.42, 45.7), (0.46, 45.85), (0.3, 45.9)], dark, 8), lathe([(0.34, 46.55), (0.44, 46.6), (0.2, 46.9), (0, 47.0)], dark, 8)] + mat(GLOW, lathe([(0.3, 45.9), (0.33, 46.2), (0.3, 46.55)], C["lamp"], 8))
    colors = [(C["paint"], C["metal"]), (C["teal_deep"], C["canvas"]), (C["canvas"], C["rust"]), (C["metal"], C["teal"]), (C["rust"], C["canvas"]), (C["teal"], C["metal"]), (C["olive"], C["metal"])]
    lines = (((6.5, -0.35, 40.1), at(-22.5, 6.6, deck + 3.2), (0.1, 0.27, 0.44, 0.61)), ((-6.3, -0.35, 39.3), at(202.5, 6.6, deck + 3.2), (0.12, 0.34, 0.56)), ((-3.3, -0.3, 43.4), at(157.5, 6.6, deck + 3.2), (0.2,)))
    n = 0
    for a, b, spots in lines:
        a, b = Vector(a), Vector(b)
        ropes.append(hang(a, b, 0.25, 0.07, C["rope"], 4, 5))
        for t in spots:
            kind = ("half", "swallow", "wedge")[n % 3]
            ropes.append(flag(a.lerp(b, t) - UP * 0.25, a.lerp(b, t + 0.115) - UP * 0.25, rng.uniform(2.5, 3.2), kind, rng, *colors[n % len(colors)]))
            n += 1
    ropes += [hang((0.1, 0, 41.5), at(q, 6.6, deck + 3.3), 0.15, 0.06, C["rope"], 3, 2) for q in (67.5, 112.5)]
    # signal lamp with shutters, cabinet, spare flags on the deck
    p = at(-67.5, 5.7, deck)
    parts += [rod(p, p + UP * 3.2, 0.16, dark, 6)] + put([lathe([(0.35, -0.7), (0.95, -0.55), (1.0, 0.55), (0.88, 0.62)], dark, 12), *[box((0, y, 0.62), (1.75 * math.cos(y * 1.0), 0.22, 0.06), steel, (28, 0, 0), bevel=0) for y in (-0.6, -0.2, 0.2, 0.6)]], p + UP * 3.9, pitch=84, yaw=20)
    parts += put(mat(GLOW, lathe([(0.86, 0.5), (0.4, 0.52), (0, 0.52)], C["lamp"], 12)), p + UP * 3.9, pitch=84, yaw=20)
    parts += put([box((0, 0, 1.6), (2.6, 1.4, 3.0), mix(C["metal_dark"], C["olive"], 0.2), edge=True), box((-0.6, -0.74, 1.9), (0.9, 0.1, 1.9), dark, bevel=0.03), box((0.65, -0.74, 2.3), (0.7, 0.1, 0.7), steel, bevel=0.03)], at(100, 4.3, deck), yaw=15)
    basket = put(lathe([(0.75, 0), (0.9, 0.7), (0.95, 1.5), (0.84, 1.5), (0.7, 0.7), (0, 0.6)], C["bark"], 9, [C["bark_dark"], C["bark"], OLD, OLD, C["bark_dark"], C["bark_dark"]]), at(178, 4.8, deck))
    wood += basket
    for j, c in enumerate(("paint", "teal", "canvas")):
        ropes.append(k.tube([(*(at(178, 4.8, deck + 0.8) + at(j * 120, 0.3)), 0.16), (*(at(178, 4.8, deck + 2.3 + 0.2 * j) + at(j * 120 + 20, 0.55)), 0.22), (*(at(178, 4.8, deck + 2.7 + 0.2 * j) + at(j * 120 + 20, 0.7)), 0.08)], mix(C[c], C["earth"], 0.15), sides=5, steps=2))
    # cable that brings the power of the windworks, over a post to the cabinet
    parts.append(k.tube([(*at(100, 4.3, deck + 0.5), 0.12), (*at(93, 5.4, deck - 1.2), 0.12), (*(leg_at(90, 14) + Vector((0.95, 0, 0))), 0.12), (*(leg_at(90, 4) + Vector((0.95, 0, 0))), 0.12), (*at(82, 10.4, 0.2), 0.12), (*at(74, 11, -0.3), 0.12)], C["rubber"], sides=5, steps=2))
    dust([q for q in flat(parts) if q.get("mat", METAL) == METAL], 0, 4.5, amount=0.45)
    ANCHORS["signal_tower"] = {
        "anchors": {"platform": anchor((0, -3.5, deck + 0.1)), "ladder_foot": anchor(at(a := gap * 45 + 45, 7.4, 0), at(a, 1)), "ladder_top": anchor(at(a, 5.2, deck + 0.1)), "clock_front": anchor((0, -2.3, hub), (0, -1, 0)), "clock_back": anchor((0, 2.3, hub), (0, 1, 0)),
                    "lamp_top": anchor((0.1, 0, 46.2)), "signal_lamp": anchor(p + UP * 3.9, (0.3, -1, 0)), "horn": anchor(at(-118, 3.4, 37.6), at(-118, 1)), "pendulum": anchor((0.2, -1.75, 19.6)), "underneath": anchor((0, -5, 0), (0, -1, 0)), "power": anchor(at(74, 11, 0))},
        "colliders": boxes + [collider(at(a, 6.6, 11.4), (0.4, 1.8, 22.8), (0, a, 0)), collider((0, 0, 31.5), (1.8, 1.8, 18)), collider(at(100, 4.3, deck + 1.6), (2.6, 1.4, 3.0), (0, 15, 0))],
        "note": "Ladder: put a TrussPart 2 x 22 x 2 on ladder_foot. Hands: signal_tower_hand_hour and _minute, pivot in their origin, on clock_front and clock_back (back turned by 180)."}
    return o.done(parts + wood_parts(wood, ropes, []) + mat(STONE, stones), reach=1.4, ground=0.0, shade=0.45)


def clock_hand(long, wide):
    """Points to 12, turns around the Y axis of the origin, lies in front of the ring."""
    dark = C["metal_dark"]
    shape = [(-wide * 0.55, -long * 0.3), (wide * 0.55, -long * 0.3), (wide * 0.5, 0), (wide * 0.62, long * 0.62), (0, long), (-wide * 0.62, long * 0.62), (-wide * 0.5, 0)]
    parts = flat(o.plate(shape, 0.12, dark, 0.03, edge=True)) + [rod((0, 0.02, 0), (0, -0.24, 0), wide * 0.75, C["paint"], 9)]
    return o.done(parts, reach=0.5, ground=0, shade=0.2)


def signal_tower_far():
    parts = []
    c = mix(C["metal"], C["metal_dark"], 0.3)
    for a in (-30, 90, 210):
        parts.append(beam(at(a, 9.7, 0), at(a, 4.4, 22), 1.3, c, bevel=0))
    for z, r in ((10.5, 7.2), (16.8, 5.7)):
        parts += [beam(at(a, r, z), at(a + 120, r, z), 0.4, C["metal_dark"], bevel=0) for a in (-30, 90, 210)]
    parts.append(lathe([(1.5, 21.3), (6.7, 22), (6.7, 22.5), (0, 22.5)], OLD, 8, start=0.5))
    parts.append(lathe([(6.65, 24.0), (6.65, 25.7), (6.5, 25.7), (6.5, 24.0), (6.65, 24.0)], C["canvas"], 8, start=0.5))
    parts += [beam((0, 0, 22), (0, 0, 40), 1.4, c, bevel=0), beam((0, 0, 40), (0.1, 0, 47), 0.4, c, bevel=0), beam((-6.6, -0.35, 39.4), (6.8, -0.35, 40.3), 0.4, C["metal_dark"], bevel=0), beam((-3.4, -0.3, 43.4), (3.2, -0.3, 43.1), 0.3, C["metal_dark"], bevel=0)]
    for s in (-1, 1):
        parts += put(lathe([(3.4, 0), (4.4, 0), (4.4, 0.3), (3.4, 0.3), (3.4, 0)], C["metal"], 14), (0, s * 1.75, 30.6), pitch=90)
    parts += [beam((1.5, 0, 14), (-2, 0, 19), 2.6, mix(rgb(150, 112, 62), C["metal_dark"], 0.3), depth=1, bevel=0), beam((0.2, -1.7, 20), (-0.8, -1.7, 5), 0.3, C["steel"], bevel=0)]
    for (x, y, z), w, c2 in (((6.2, -1, 38), 3, "paint"), ((6, -1.4, 35.5), 3, "teal_deep"), ((5.9, -1.7, 33), 2.6, "canvas"), ((5.9, -2, 30.5), 2.8, "metal"), ((-6.2, -1, 37.2), 2.8, "rust"), ((-6.1, -1.5, 34), 2.8, "teal"), ((-6.1, -2, 30.8), 2.8, "olive")):
        parts.append(put(box((w / 2, 0, -0.6), (w, 0.1, 1.6), C[c2], bevel=0), (x, y, z), yaw=18)[0])
    return {"far": far_mesh(parts, 6)}


# ---------------------------------------------------------------- kiosk, selling robot, index board

GOLD = rgb(214, 162, 62)  # narrow rims only: "you can use this"


def jar(p, r, h, color, rng, glow=False):
    """Sample jar with a clamp lid."""
    glass = mix(C["metal"], C["teal"], 0.35)
    out = [lathe([(r * 0.9, 0), (r, h * 0.12), (r, h * 0.74), (r * 0.7, h * 0.86)], glass, 8, [color, color, mix(color, glass, 0.6), glass]), lathe([(r * 0.78, h * 0.84), (r * 0.82, h * 0.98), (0, h)], C["metal_dark"], 8)]
    if glow:
        out += mat(GLOW, box((0, 0, h * 0.4), (r * 1.1, r * 2.04, h * 0.3), C["glow"], (0, 20, 0), bevel=0))
    return put(out, p, yaw=rng.uniform(0, 90))


def kiosk():
    """Folded-out trading post of the researchers: a transport box on four legs, long side open, flap up as a roof."""
    rng = random.Random(51)
    dark, steel, bone, paint = C["metal_dark"], C["steel"], C["metal"], C["paint"]
    parts, wood, ropes = [], [], []
    x0, x1, y0, y1, z0, z1 = -5.6, 5.6, -4.0, 3.4, 1.2, 9.0
    # frame
    for x in (x0, x1):
        for y in (y0, y1):
            parts.append(box((x, y, (z0 + z1) / 2), (0.55, 0.55, z1 - z0 + 0.3), dark, edge=True))
            parts += [box((x, y, z), (0.8, 0.8, 0.5), steel, bevel=0.06) for z in (z0, z1)]
        for z in (z0, z1):
            parts.append(box((x, (y0 + y1) / 2, z), (0.42, y1 - y0, 0.42), dark, bevel=0.05))
    for y in (y0, y1):
        for z in (z0, z1):
            parts.append(box((0, y, z), (x1 - x0, 0.42, 0.42), dark, bevel=0.05))
    # skin: side walls of three sheets, back wall of four, roof with ribs, one sheet replaced
    for s, x in ((-1, x0), (1, x1)):
        for i in range(3):
            a, b = y0 + 0.3 + i * (y1 - y0 - 0.6) / 3, y0 + 0.3 + (i + 1) * (y1 - y0 - 0.6) / 3
            c = paint if (s > 0 and i == 1) else tint(bone, rng, 0.05) if (s, i) != (-1, 2) else tint(steel, rng, 0.05)
            parts.append(panel([(x, a, z0 + 0.2), (x, b, z0 + 0.2), (x, b, z1 - 0.2), (x, a, z1 - 0.2)], c, 0.16, 0.05, 0.06, 0.2, out=(s, 0, 0)))
        parts.append(make([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(0, 1, 2, 3)], mix(dark, C["teal_deep"], 0.4), face_out=(-s, 0, 0)))
    for i in range(4):
        a, b = x0 + 0.3 + i * 2.75, x0 + 0.3 + (i + 1) * 2.75
        parts.append(panel([(a, y1, z0 + 0.2), (b, y1, z0 + 0.2), (b, y1, z1 - 0.2), (a, y1, z1 - 0.2)], tint(bone if i != 2 else C["canvas"], rng, 0.05), 0.16, 0.05, 0.06, 0.2, out=(0, 1, 0)))
        parts.append(panel([(a, y0 - 0.1, z1 + 0.05), (b, y0 - 0.1, z1 + 0.05), (b, y1 + 0.1, z1 + 0.05), (a, y1 + 0.1, z1 + 0.05)], tint(bone, rng, 0.06), 0.2, 0.05, 0.06, 0.24, out=(0, 0, 1)))
    inner = mix(dark, C["teal_deep"], 0.45)
    parts += [make([(x0, y1 - 0.1, z0), (x1, y1 - 0.1, z0), (x1, y1 - 0.1, z1), (x0, y1 - 0.1, z1)], [(0, 1, 2, 3)], inner, face_out=(0, -1, 0)), make([(x0, y0, z1 - 0.1), (x1, y0, z1 - 0.1), (x1, y1, z1 - 0.1), (x0, y1, z1 - 0.1)], [(0, 1, 2, 3)], inner, face_out=(0, 0, -1))]
    parts.append(box((0, (y0 + y1) / 2, z0 + 0.1), (x1 - x0 - 0.3, y1 - y0 - 0.2, 0.3), steel, bevel=0))
    for sx in (-1, 1):
        for y, fy in ((y0 + 0.9, y0 + 0.2), (y1 - 0.6, y1 + 0.6)):
            knee, foot = Vector((sx * 5.7, y, 2.6)), Vector((sx * 7.0, fy, 0.1))
            parts += [beam(knee, foot + UP * 0.25, 0.42, dark, depth=0.34, edge=True), rod(foot + UP * 0.9 - Vector((sx * 0.3, 0, 0)), foot + UP * 0.1, 0.15, bone, 6), rod(Vector((sx * 5.6, y, 1.2)), knee.lerp(foot, 0.62), 0.1, steel, 5), box(knee, (0.3, 0.8, 0.8), steel, bevel=0.06)]
            parts += put(lathe([(0.75, -0.2), (0.78, 0.0), (0.6, 0.14), (0.2, 0.2), (0, 0.2)], dark, 8, [C["earth"], o.worn(dark), dark, dark, dark], start=0.5), foot)
    # front: parapet with drawers and drop hatch, folded shelf as the counter
    parts += [panel([(x0 + 0.3, y0 - 0.02, z0 + 0.2), (-1.9, y0 - 0.02, z0 + 0.2), (-1.9, y0 - 0.02, 3.2), (x0 + 0.3, y0 - 0.02, 3.2)], tint(bone, rng, 0.05), 0.14, 0.05, 0.05, 0.16, out=(0, -1, 0)), panel([(1.9, y0 - 0.02, z0 + 0.2), (x1 - 0.3, y0 - 0.02, z0 + 0.2), (x1 - 0.3, y0 - 0.02, 3.2), (1.9, y0 - 0.02, 3.2)], paint, 0.14, 0.05, 0.05, 0.16, out=(0, -1, 0))]
    parts += [box((0, y0 - 0.05, 2.2), (3.5, 0.3, 1.9), dark, bevel=0.05), box((0, y0 - 0.32, 2.35), (2.6, 0.18, 1.2), C["soot"], bevel=0), box((0, y0 - 0.62, 1.75), (2.7, 0.9, 0.14), steel, (24, 0, 0), bevel=0.03)]
    parts += put(o.louvre(1.5, 0.9, 4, steel), (3.7, y0 - 0.2, 2.2))
    top = 3.42
    wood += [box((-3.0 + 0.02, -5.35, top - 0.14), (5.9, 2.5, 0.3), tint(C["wood"], rng, 0.05), bevel=0.07, crook=0.02, seed=1), box((3.0, -5.35, top - 0.14), (5.9, 2.5, 0.3), tint(C["wood"], rng, 0.09), bevel=0.07, crook=0.02, seed=2)]
    parts.append(box((0, -6.64, top + 0.0), (11.95, 0.14, 0.17), GOLD, bevel=0))
    for x in (-4.6, 0, 4.6):
        parts += [beam((x, -6.2, top - 0.35), (x, y0 - 0.1, 1.5), 0.2, dark, bevel=0), box((x, -5.3, top - 0.36), (0.26, 2.2, 0.16), dark, bevel=0)]
    # flap: hinged at the roof edge, two gas springs, light bar below
    a, b = Vector((0, y0 - 0.3, z1 - 0.15)), Vector((0, y0 - 4.1, z1 + 0.95))
    for i in range(3):
        u, v = x0 + 0.1 + i * 3.67, x0 + 0.1 + (i + 1) * 3.67
        quad = [(u, a.y, a.z), (v, a.y, a.z), (v, b.y, b.z), (u, b.y, b.z)]
        parts += [panel(quad, tint(bone if i != 1 else C["paint"], rng, 0.05), 0.16, 0.04, 0.06, 0.24, out=(0, 0, 1)), make(quad, [(0, 1, 2, 3)], mix(bone, dark, 0.45), face_out=(0, 0, -1))]
    for x in (x0 + 0.3, -1.85, 1.85, x1 - 0.3):
        parts.append(beam((x, a.y, a.z - 0.1), (x, b.y, b.z - 0.1), 0.2, dark, bevel=0))
    parts += [box((0, b.y, b.z - 0.02), (11.4, 0.2, 0.42), mix(paint, C["rust"], 0.2), bevel=0.05, edge=True)] + [box((x, b.y - 0.02, b.z - 0.02), (0.5, 0.26, 0.5), dark, bevel=0.04) for x in (-5.5, 0, 5.5)]
    for x in (x0 + 0.1, x1 - 0.1):
        parts += [rod((x, y0 - 0.2, 5.6), (x, y0 - 1.5, 7.4), 0.13, dark, 6), rod((x, y0 - 1.5, 7.4), (x, b.y + 0.5, b.z - 0.25), 0.07, bone, 5), rod((x - 0.2, a.y, a.z), (x + 0.2, a.y, a.z), 0.2, steel, 7)]
    parts += mat(GLOW, [box((s * 2.9, y0 - 1.6, z1 - 0.02), (3.4, 0.22, 0.12), C["lamp"], (-16, 0, 0), bevel=0) for s in (-1, 1)]) + [box((s * 2.9, y0 - 1.6, z1 + 0.1), (3.7, 0.46, 0.16), dark, (-16, 0, 0), bevel=0) for s in (-1, 1)]
    # sign board on the roof edge, empty: text comes from the game
    parts += o.plate([(-3.8, 9.75), (3.8, 9.75), (3.8, 12.2), (3.2, 12.6), (-3.2, 12.6), (-3.8, 12.2)], 0.3, dark, 0.07, y=-3.0)
    for x in (-2.6, 2.6):
        parts += [rod((x, -2.85, z1), (x, -2.85, 12.0), 0.13, steel, 6), rod((x, -2.85, 11.4), (x, -0.4, z1 + 0.2), 0.09, steel, 5)]
    # roof: panel, aerial, small dish, vent, water can under a net
    cells = put([box((0, 0, 0), (4.6, 2.6, 0.18), dark, bevel=0.04)] + [box((-1.5 + 1.5 * i, -0.62 + 1.24 * j, 0.1), (1.38, 1.12, 0.06), mix(C["teal_deep"], C["soot"], 0.5), bevel=0) for i in range(3) for j in range(2)], (-2.6, 1.4, z1 + 1.1), pitch=-24)
    parts += cells + [rod((-4.2 + 3.2 * i, 2.4, z1 + 0.1), (-4.2 + 3.2 * i, 2.4, z1 + 1.5), 0.09, steel, 5) for i in range(2)]
    parts += [box((3.2, 1.9, z1 + 0.5), (0.9, 0.9, 0.8), dark, bevel=0.06), rod((3.2, 1.9, z1 + 0.8), (3.35, 1.95, 17.2), 0.12, steel, 6, 0.04), beam((2.55, 1.9, 14.4), (4.05, 1.95, 14.4), 0.08, steel, bevel=0), beam((2.75, 1.9, 15.4), (3.85, 1.95, 15.4), 0.08, steel, bevel=0)]
    parts += [tube_ for tube_ in (o.tube([(3.2, 2.3, z1 + 0.5), (3.6, 3.2, z1 + 0.2), (4.2, 3.85, 7), (4.3, 3.9, 3), (4.6, 4.4, 0.6), (5.6, 6.0, 0.05), (6.4, 7.0, -0.2)], 0.11, C["rubber"], 5, 3),)]
    parts += put(lathe([(0.55, 0), (0.62, 0.1), (0.62, 1.2), (0.5, 1.4), (0.2, 1.45), (0.2, 1.65), (0, 1.65)], C["paint"], 9, [C["rust"], paint, paint, o.worn(paint), paint, dark, dark]), (0.9, 2.2, z1 + 0.2))
    # shelves with samples, crates, scale and tray on the counter
    for z in (4.9, 6.7):
        parts.append(box((0, y1 - 0.75, z), (10.4, 1.2, 0.14), steel, bevel=0))
        x = -4.8
        while x < 4.7:
            kind = rng.random()
            if kind < 0.55:
                parts += jar((x, y1 - 0.75, z + 0.07), rng.uniform(0.3, 0.42), rng.uniform(0.85, 1.3), rng.choice((C["olive"], C["rust"], C["teal"], C["earth"], C["canvas"])), rng, rng.random() < 0.28)
                x += rng.uniform(0.9, 1.2)
            elif kind < 0.85:
                w = rng.uniform(1.0, 1.7)
                parts.append(box((x + w / 2 - 0.4, y1 - 0.75, z + 0.52), (w, 1.0, 0.9), tint(rng.choice((mix(C["olive"], dark, 0.45), dark, mix(C["canvas"], dark, 0.25), mix(C["paint"], dark, 0.3))), rng, 0.1), (0, 0, rng.uniform(-5, 5)), bevel=0.06, edge=True))
                x += w + 0.35
            else:
                x += 0.8
    parts += [box((s * 3.6, 1.6, 2.4), (2.4, 1.9, 2.0), tint(mix(C["olive"], dark, 0.45) if s < 0 else dark, rng, 0.08), (0, 0, s * 4), bevel=0.08, edge=True) for s in (-1, 1)]
    scale = [box((0, 0, 0.3), (1.7, 1.3, 0.6), dark, bevel=0.08), box((0, -0.62, 0.36), (0.9, 0.1, 0.3), C["soot"], bevel=0), rod((0, 0, 0.6), (0, 0, 0.9), 0.14, steel, 6), lathe([(0.5, 0.88), (1.0, 1.08), (1.05, 1.16), (0.98, 1.16), (0.5, 0.98), (0, 0.96)], GOLD, 12, [steel, steel, GOLD, GOLD, steel, steel])]
    scale += mat(GLOW, box((-0.1, -0.68, 0.36), (0.5, 0.05, 0.16), C["glow"], bevel=0))
    parts += put(scale, (-2.6, -5.2, top), yaw=-8)
    parts += put([box((0, 0, 0.1), (2.0, 1.3, 0.2), dark, bevel=0.05), box((-0.4, 0.1, 0.36), (0.8, 0.7, 0.34), C["rust"], (0, 0, 14), bevel=0.05), rod((0.4, -0.3, 0.35), (0.75, 0.35, 0.38), 0.14, steel, 6)], (3.4, -5.1, top), yaw=6)
    ropes.append(cloth([[(x0 - 0.35 - 0.05 * math.sin(j), y0 + 1.2 + 0.7 * j, 7.6 - 0.12 * j - 0.62 * i + 0.1 * math.sin(i + j)) for j in range(4)] for i in range(4)], 0.05, C["canvas"], lambda t, s: mix(C["canvas"], C["earth"], 0.4 * t)))
    for x in (y0 + 1.2, y0 + 3.3):
        parts.append(rod((x0 - 0.1, x, 7.65), (x0 - 0.5, x, 7.6), 0.07, dark, 5))
    dust([q for q in flat(parts) if q.get("mat", METAL) == METAL], 0, 3.0)
    ANCHORS["kiosk"] = {
        "anchors": {"counter": anchor((0, -7.2, 0), (0, -1, 0)), "sell": anchor((-2, -6.8, 4)), "upgrade": anchor((2, -6.8, 4)), "sign": {**anchor((0, -3.32, 11.17), (0, -1, 0)), "size": [7.2, 2.4]}, "lamp": anchor((0, -5.4, 8.4)), "robot": anchor((8.8, -6.4, 0), (0, -1, 0)), "power": anchor((6.4, 7.0, 0))},
        "colliders": [collider((0, -0.3, 5.1), (11.8, 8.0, 8.2)), collider((0, -5.35, 1.75), (12, 2.6, 3.5)), collider((0, -0.3, 9.3), (11.8, 8, 0.4))] + [collider((sx * 6.6, y, 0.8), (1.6, 1.4, 1.6)) for sx in (-1, 1) for y in (y0 + 0.2, y1 + 0.6)]}
    return o.done(parts + wood_parts(wood, ropes, []), reach=1.8, ground=0.03, shade=0.5)


def pip_bot():
    """Selling robot: a load frame on three jointed legs. It weighs what one brings on the tray it holds out; one lens looks around."""
    rng = random.Random(61)
    dark, steel, bone, paint = C["metal_dark"], C["steel"], C["metal"], C["paint"]
    parts = []
    hip = 2.5
    for a, far in ((-145, 1.75), (-35, 1.75), (90, 1.9)):
        root, knee, foot = at(a, 0.75, hip), at(a, far * 0.98, hip + 0.35), at(a, far * 1.12, 0.12)
        parts += [beam(root, knee, 0.36, dark, depth=0.3, edge=True, bevel=0.04), rod(knee + at(a + 90, 0.28), knee - at(a + 90, 0.28), 0.3, steel, 9)]
        parts += [beam(knee, foot + UP * 0.9, 0.34, bone, depth=0.42, bevel=0.05), rod(foot + UP * 1.0, foot, 0.12, steel, 6), rod(root + UP * 0.25, knee.lerp(foot, 0.3), 0.08, steel, 5)]
        parts += put(lathe([(0.42, -0.12), (0.44, 0.02), (0.26, 0.14), (0, 0.16)], C["rubber"], 8), foot)
    # body: chamfered hull, open spine frame, pack on the back
    hull = [(-0.95, -0.55), (-0.6, -0.95), (0.6, -0.95), (0.95, -0.55), (0.95, 0.5), (0.65, 0.8), (-0.65, 0.8), (-0.95, 0.5)]
    rings = ((0.62, 2.15), (0.98, 2.4), (1.04, 3.0), (0.94, 3.75), (0.6, 3.95))
    verts = [(x * s, y * s, z) for s, z in rings for x, y in hull]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i) for j in range(4) for i in range(8)] + [tuple(range(8))[::-1], tuple(range(32, 40))]
    parts.append(make(verts, faces, bone, [c for c in (dark, dark, bone, o.worn(bone), steel) for _ in range(8)]))
    parts += [box((0.42, -0.95, 3.0), (0.42, 0.12, 0.85), paint, (4, 0, 0), bevel=0.04), box((-0.3, -0.97, 3.15), (0.62, 0.1, 0.3), steel, (4, 0, 0), bevel=0.03), box((0.62, -0.9, 2.52), (0.5, 0.2, 0.18), dark, bevel=0)] + put(o.louvre(0.8, 0.5, 3, steel), (-1.0, 0, 3.0), yaw=-90)
    parts += [box((0, 1.15, 3.15), (1.7, 0.9, 1.7), mix(C["olive"], dark, 0.35), bevel=0.1, edge=True), rod((-0.7, 1.15, 4.15), (0.7, 1.15, 4.15), 0.26, C["canvas"], 8)] + [box((s * 0.55, 1.15, 3.2), (0.16, 0.98, 1.78), C["rubber"], bevel=0) for s in (-1, 1)]
    parts += [rod((0.75, 1.3, 3.9), (0.95, 1.5, 6.1), 0.05, dark, 4, 0.03), rod((-0.45, 0.45, 3.9), (-0.3, 0.2, 4.4), 0.12, dark, 6)]
    # arm with the weighing tray, the other arm folded with a hook
    a, b, c = Vector((-1.0, -0.2, 3.4)), Vector((-1.65, -0.85, 2.75)), Vector((-1.15, -1.95, 2.95))
    parts += [rod(a + Vector((0.15, 0, 0)), a - Vector((0.25, 0, 0)), 0.3, steel, 8), beam(a, b, 0.26, dark, bevel=0.03), rod(b - UP * 0.2, b + UP * 0.2, 0.2, steel, 7), beam(b, c, 0.2, bone, bevel=0.03)]
    parts += put(lathe([(0.25, 0), (0.56, 0.05), (0.74, 0.2), (0.78, 0.26), (0.72, 0.27), (0.5, 0.13), (0, 0.11)], GOLD, 12, [dark, steel, steel, GOLD, GOLD, steel, mix(steel, dark, 0.4)]), c + Vector((0, -0.55, 0.05)))
    a, b, c = Vector((1.0, -0.1, 3.4)), Vector((1.6, 0.0, 2.5)), Vector((1.35, -0.75, 2.2))
    parts += [rod(a - Vector((0.15, 0, 0)), a + Vector((0.25, 0, 0)), 0.3, steel, 8), beam(a, b, 0.26, dark, bevel=0.03), rod(b - Vector((0.18, 0, 0)), b + Vector((0.18, 0, 0)), 0.2, steel, 7), beam(b, c, 0.2, bone, bevel=0.03), k.tube([(*c, 0.09), (1.3, -1.0, 2.0, 0.09), (1.3, -0.95, 1.7, 0.08), (1.3, -0.7, 1.65, 0.05)], steel, sides=5, steps=2)]
    body = o.done(dust(parts, 0, 1.6), reach=0.7, ground=0.04, shade=0.45)
    # head: camera housing on a pan joint, set off the middle; a visor against the sun, a second small sensor
    head = [rod((0.1, 0, 3.9), (0.1, 0, 4.35), 0.24, dark, 8), rod((0.1, 0, 4.3), (0.1, 0, 4.5), 0.42, steel, 10)]
    case = [box((0, 0.1, 0), (1.25, 1.5, 0.95), bone, bevel=0.12, edge=True), box((0, -0.35, 0.56), (1.45, 1.3, 0.1), paint, (-7, 0, 0), bevel=0.03), box((0.72, 0.15, -0.05), (0.2, 0.8, 0.5), dark, bevel=0.04)]
    case += put(lathe([(0.5, 0), (0.52, 0.42), (0.44, 0.48), (0.4, 0.3), (0, 0.24)], dark, 12, [dark, steel, o.worn(steel), C["soot"], C["soot"]]), (-0.12, -0.62, -0.03), pitch=90)
    case += mat(GLOW, put(lathe([(0.24, 0.27), (0.17, 0.33), (0, 0.35)], C["glow"], 10), (-0.12, -0.62, -0.03), pitch=90))
    case += [rod((0.42, -0.6, 0.18), (0.42, -0.78, 0.18), 0.11, dark, 6), rod((-0.55, 0.6, 0.45), (-0.62, 0.75, 1.5), 0.04, dark, 4)]
    head += put(case, (0.1, -0.05, 5.0), pitch=6)
    top = o.done(head, reach=0.6, ground=0.0, shade=0.4)
    ANCHORS["pip_bot"] = {"anchors": {"head_axis": anchor((0.1, 0, 4.4)), "eye": anchor((0, -1.1, 4.9), (0, -1, 0)), "tray": anchor((-1.15, -2.5, 3.2)), "stand": anchor((0, -5, 0), (0, -1, 0))}, "colliders": [collider((0, 0.1, 2.7), (2.4, 2.6, 5.4))],
                          "note": "metal_head and glow_head turn together around head_axis (up axis)."}
    return {"metal": body["metal"], "metal_head": top["metal"], "glow_head": top["glow"]}


def index_board():
    """Field desk with the great specimen book: steel easel, book with worn leather covers under a rain hood, a lens on an arm."""
    rng = random.Random(71)
    dark, steel, paint = C["metal_dark"], C["steel"], C["paint"]
    leather, paper = mix(rgb(84, 58, 46), C["bark_dark"], 0.2), rgb(214, 202, 172)
    parts, wood, ropes, stones = [], [], [], []
    tilt = 14
    middle = Vector((0, 0.1, 6.2))
    place = lambda items, yaw=0.0, x=0.0, y=0.0, z=0.0: put(put(items, (x, y, z), yaw=yaw), middle, pitch=-tilt)
    pages, covers = [], []
    for s in (-1, 1):
        # cover: board with metal corners, a little larger than the block of pages
        board = [box((s * 3.35, 0.34, 0), (6.5, 0.26, 7.9), leather, bevel=0.09, edge=True)]
        board += [box((s * 6.25, 0.33, z), (0.8, 0.4, 0.8), mix(rgb(150, 112, 62), dark, 0.2), bevel=0.05) for z in (-3.6, 3.6)]
        covers += put(board, yaw=s * -8)
        n = 7
        rows = []
        for i in range(n + 1):  # the block swells beside the gutter, that is what makes it a book
            t = i / n
            swell = 0.62 * math.sin(math.pi * min(t * 1.6 + 0.02, 1) ** 0.8) * (1 - 0.45 * t) if t < 0.62 else 0.0
            swell = 0.1 + 0.55 * math.exp(-((t - 0.17) / 0.22) ** 2)
            rows.append((s * (0.06 + 6.0 * t), 0.18 - swell - 0.25 * t * 0))
        verts, faces, paints = [], [], []
        for x, y in rows:
            edge = abs(x) < 0.3
            for z in (-3.55, 3.55):
                verts.append((x, y, z))
                paints.append(mix(paper, C["bark"], 0.55 if edge else 0.0))
            for z in (-3.55, 3.55):
                verts.append((x, 0.24, z))
                paints.append(mix(paper, C["bark"], 0.5))
        for i in range(n):
            a, b = i * 4, i * 4 + 4
            faces += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3)]
        e = n * 4
        faces += [(e, e + 2, e + 3, e + 1), (0, 1, 3, 2)]
        pages += put([make(verts, faces, paper, paints)] + [box((s * 6.08, 0.02 + 0.06 * j, 0), (0.03 + 0.05 * j, 0.03, 6.9), mix(paper, C["bark"], 0.35), bevel=0) for j in range(3)], yaw=s * -8)
    spine = [k.tube([(0, 0.42, -3.95, 0.42), (0, 0.45, 0, 0.46), (0, 0.42, 3.95, 0.42)], leather, sides=8, steps=2)] + [box((0, 0.45, z), (1.1, 0.95, 0.28), mix(leather, C["bark"], 0.4), bevel=0.06) for z in (-2.7, 0, 2.7)]
    ropes += place(covers + spine + pages)
    # a pressed frond held by a strip, ribbon, note slips that stick out
    press = [k.tube([(0, 0, 0, 0.035), (0.12, 0, 1.0, 0.03), (0.4, 0, 2.0, 0.02)], C["earth"], sides=3, steps=2)]
    for j in range(7):
        t = (j + 0.6) / 7.6
        q = Vector((0.12 * t * 2 + 0.16 * t * t, 0, 2.0 * t))
        for s in (-1, 1):
            d = Vector((s * 0.85, 0, 0.5)).normalized() * (0.85 * math.sin(math.pi * (0.25 + 0.6 * t)))
            e = Vector((-d.z, 0, d.x)) * 0.17
            tone = mix(C["olive"], C["earth"], rng.uniform(0.2, 0.55))
            press.append(make([q, q + d * 0.45 + e, q + d, q + d * 0.45 - e], [(0, 1, 2, 3)], tone, face_out=(0, -1, 0)))
    ropes += place([*press, box((0.1, -0.03, 0.5), (0.7, 0.03, 0.16), C["canvas"], (0, 8, 0), bevel=0)], x=4.5, y=-0.61, z=-2.9, yaw=-8)
    ropes += place([cloth([[(-0.35 + 0.35 * i, -0.52 - 0.03 * j + (0.25 if j > 3 else 0), 3.6 - 1.62 * j) for j in range(6)] for i in range(2)], 0.05, C["rust"])])
    ropes += place([box((s * x, 0.05, 3.85), (0.7, 0.05, 0.9), mix(c, paper, 0.4), (0, s * 4, 0), bevel=0) for s, x, c in ((1, 4.2, C["teal"]), (1, 5.2, C["rust"]), (-1, 3.0, C["olive"]))])
    # easel: two bent steel legs in front, one behind, wooden shelf the book stands on, feet on slabs
    for s in (-1, 1):
        parts += [beam((s * 4.6, -1.5, 0.1), (s * 2.6, 0.75, 6.6), 0.36, dark, edge=True), beam((s * 2.6, 0.75, 6.6), (s * 2.35, 1.9, 11.1), 0.3, dark, edge=True), box((s * 4.62, -1.55, 0.2), (1.1, 1.1, 0.3), steel, bevel=0.06)]
        stones.append(put(box((0, 0, -0.1), (2.4, 2.2, 0.5), tint(C["rock"], rng, 0.1), bevel=0.12, crook=0.08, seed=s + 3), (s * 4.7, -1.5, 0), yaw=s * 14)[0])
    parts += [beam((0, 4.0, 0.1), (0, 1.55, 8.6), 0.34, dark, edge=True), box((0, 4.05, 0.2), (1.1, 1.1, 0.3), steel, bevel=0.06), rod((-3.6, -0.35, 2.6), (3.6, -0.35, 2.6), 0.14, steel, 6), rod((0, -0.3, 2.6), (0, 3.45, 2.1), 0.12, steel, 6), beam((-2.6, 1.02, 7.8), (2.6, 1.02, 7.8), 0.3, dark, bevel=0.04)]
    stones.append(put(box((0, 0, -0.1), (2.3, 2.3, 0.5), tint(C["rock_dark"], rng, 0.1), bevel=0.12, crook=0.08, seed=8), (0, 4.0, 0), yaw=30)[0])
    wood += place([box((0, -0.05, -4.22), (13.2, 1.5, 0.32), C["wood"], bevel=0.07, crook=0.02, seed=4), box((0, -0.78, -4.0), (13.2, 0.18, 0.5), OLD, bevel=0.04, crook=0.02, seed=5)])
    parts += place([box((s * 5.9, -0.8, -3.95), (0.35, 0.3, 0.75), GOLD, bevel=0.05) for s in (-1, 1)] + [beam((s * 4.6, 0.55, -4.1), (s * 2.3, 0.62, -0.6), 0.22, dark, bevel=0) for s in (-1, 1)])
    # hood: canvas over three bows
    bows = []
    for y, z in ((-1.9, 11.0), (0.2, 11.9), (2.1, 11.2)):
        pts = [(-6.9 + 13.8 * i / 6, y + 0.0, z + 0.75 * math.sin(math.pi * i / 6) - 0.35 * (i == 0 or i == 6)) for i in range(7)]
        bows.append([Vector(p) for p in pts])
        parts.append(k.tube([(*p, 0.08) for p in pts], steel, sides=5, steps=1))
    rows = []
    for a, b in ((0, 1), (1, 2)):
        for t in (0, 0.5) if a == 0 else (0, 0.5, 1):
            rows.append([p.lerp(q, t) + UP * (0.1 - 0.35 * math.sin(math.pi * t)) for p, q in zip(bows[a], bows[b])])
    rows = [[p + Vector((0, -0.25, -0.5)) for p in rows[0]]] + rows
    ropes.append(cloth(rows, 0.07, C["canvas"], lambda t, s: mix(C["paint"], C["canvas"], 0.25) if t < 0.1 else mix(C["canvas"], C["earth"], 0.12 + 0.2 * abs(s - 0.5))))
    parts += [rod((s * 2.36, 1.9, 11.0), (s * 6.6, y, z), 0.09, dark, 5) for s in (-1, 1) for y, z in ((-1.9, 10.75), (2.1, 10.95))] + [rod((s * 2.36, 1.9, 11.0), (s * 1.2, 0.2, 12.45), 0.09, dark, 5) for s in (-1, 1)]
    # reading lamps below the hood and the lens on its arm
    for s in (-1, 1):
        lamp = [lathe([(0.12, 0.35), (0.42, 0.0), (0.46, -0.06), (0.3, 0.02)], dark, 9)] + mat(GLOW, lathe([(0.3, -0.03), (0.16, -0.12), (0, -0.14)], C["lamp"], 9))
        parts += put(lamp, (s * 3.4, -1.9, 10.95), pitch=-32) + [rod((s * 3.4, -1.9, 11.35), (s * 3.4, -1.9, 11.15), 0.06, dark, 5)]
    a, b, c = Vector((6.0, 0.5, 2.7)), Vector((7.9, -1.3, 4.0)), Vector((7.5, -2.0, 6.0))
    parts += [beam(a, b, 0.16, steel, bevel=0), rod(b - Vector((0, 0.18, 0)), b + Vector((0, 0.18, 0)), 0.2, dark, 7), beam(b, c, 0.14, steel, bevel=0)]
    parts += put(ring_band(0.85, 1.05, -0.12, 0.12, mix(rgb(150, 112, 62), dark, 0.2), 14), c + Vector((-0.1, -0.1, 0.95)), pitch=76, yaw=14)
    parts += put(lathe([(0.87, 0), (0.4, 0.05), (0, 0.06)], mix(C["metal"], C["teal"], 0.45), 14), c + Vector((-0.1, -0.1, 0.95)), pitch=76, yaw=14)
    dust(parts, 0, 2.2)
    out = o.done(parts + wood_parts(wood, ropes, []) + mat(STONE, stones), reach=1.4, ground=0.0, shade=0.45)
    corner = lambda s: middle + Matrix.Rotation(math.radians(-tilt), 3, "X") @ Vector((s * 3.4, -0.5, 0.0))
    ANCHORS["index_board"] = {
        "anchors": {"page_left": {**anchor(corner(-1), (0.14, -1, 0)), "tilt": tilt, "size": [4.6, 6.4]}, "page_right": {**anchor(corner(1), (-0.14, -1, 0)), "tilt": tilt, "size": [4.6, 6.4]}, "reader": anchor((0, -5, 0), (0, -1, 0)), "prompt": anchor((0, -3, 3)), "lamp": anchor((0, -2.2, 10.6))},
        "colliders": [{**collider((0, 0.1, 6.2), (13.2, 1.9, 8.6)), "turn": [tilt, 0, 0]}, collider((0, 0, 1.2), (9.6, 3.4, 2.4)), collider((0, 3.4, 2.5), (1.2, 2.0, 5.0))],
        "note": "Left and right as the reader sees them. The pages are empty for the SurfaceGui: tilt = leans back in degrees. A pressed frond lies in the lower outer corner of the right page."}
    return out


# ---------------------------------------------------------------- trading street

# cured leaves: most are olive brown, some still green, some grey and brittle
LEAF_ROOF = ((mix(C["bark_dark"], C["moss"], 0.35), mix(C["moss"], C["bark"], 0.5), mix(C["olive"], C["bark"], 0.45)),
             (mix(C["deep"], C["bark_dark"], 0.45), mix(mix(C["teal"], C["moss"], 0.5), C["bark"], 0.25), mix(mix(C["teal"], C["olive"], 0.6), C["bark"], 0.25)),
             (mix(C["bark"], C["bark_dark"], 0.55), mix(C["bark"], C["rock_dark"], 0.3), mix(C["bark"], C["dry"], 0.42)))


def roof_leaf(skin, points, width, tones, tear=0.25, groove=0.2, up=UP, rows=6):
    """One big cured leaf as a shingle: midrib groove, torn rim, drooping edges. Single skin (DoubleSided)."""
    rng = skin.rng
    path = f.even([Vector(p) for p in points], rows)
    dots, colors, faces = [], [], []
    tone = rng.uniform(-0.12, 0.12)
    for i, p in enumerate(path):
        t = i / rows
        ahead = (path[min(i + 1, rows)] - path[max(i - 1, 0)]).normalized()
        side = ahead.cross(up).normalized()
        n = side.cross(ahead).normalized()
        w = width / 2 * max(math.sin(math.pi * min(0.2 + t * 0.78, 1)) ** 0.7, 0.05)
        for s in (-1, -0.5, 0, 0.5, 1):
            r = 1 - (rng.uniform(0, tear) if abs(s) == 1 else 0)
            dots.append(p + side * s * w * r + n * (groove * abs(s) * 1.6 if abs(s) < 0.7 else groove * 0.35) + ahead * (-0.35 * abs(s) * w * 0.4))
            c = f.ramp(tones, 0.15 + 0.5 * t + 0.28 * abs(s) + tone)
            colors.append(mix(c, tones[0], 0.45) if s == 0 else c)
    for i in range(rows):
        for j in range(4):
            a = i * 5 + j
            faces += [(a, a + 1, a + 6), (a, a + 6, a + 5)]
    middle = (path[-1] - path[0]).normalized()
    side = middle.cross(up).normalized()
    skin.patch(dots, faces, colors, side.cross(middle).normalized())
    skin.stick([(path[0] + up * 0.02, 0.1), (path[rows // 2] + up * 0.06, 0.07), (path[-1], 0.02)], mix(tones[2], C["bark"], 0.4))


def fruit(p, size, kind, rng):
    """Goods of the stalls: knobbly tuber, ribbed pod, scaled bulb. Never a plain ball."""
    shapes = {
        "tuber": ([(0, 0), (0.34, 0.12), (0.5, 0.45), (0.38, 0.85), (0.46, 1.1), (0.2, 1.5), (0, 1.62)], (C["earth"], C["rust"], mix(C["rust"], C["canvas"], 0.35))),
        "pod": ([(0, 0), (0.2, 0.15), (0.34, 0.6), (0.3, 1.2), (0.12, 1.7), (0.05, 2.0)], (C["moss"], C["olive"], C["dry"])),
        "bulb": ([(0, 0), (0.42, 0.1), (0.56, 0.42), (0.34, 0.8), (0.13, 1.0), (0.2, 1.35), (0, 1.3)], (mix(C["teal_deep"], C["bark"], 0.3), mix(C["teal"], C["bark"], 0.35), C["dry"])),
    }
    profile, tones = shapes[kind]
    tones = [f.ramp(tones, i / (len(profile) - 1) + rng.uniform(-0.1, 0.1)) for i in range(len(profile))]
    ob = lathe([(r * size, z * size) for r, z in profile], tones[0], 6, tones)
    bend = rng.uniform(-0.25, 0.25)
    o.warp([ob], lambda v: Vector((v.x * 1.1 + bend * v.z * v.z / size, v.y * 0.85, v.z)))
    return put(ob, p, yaw=rng.uniform(0, 360), pitch=rng.uniform(60, 120) if kind != "bulb" else rng.uniform(-30, 30))


def basket(r, h, rng, full=None):
    """Woven tray or basket: belly with rings of withies, rim wound."""
    shape = [(r * 0.72, 0), (r * 0.9, h * 0.35), (r, h * 0.85), (r * 1.06, h), (r * 0.94, h * 1.02), (r * 0.86, h * 0.5), (0, h * 0.42)]
    out = [lathe(shape, C["bark"], 10, [C["bark_dark"], C["bark"], OLD, mix(C["canvas"], C["bark"], 0.25), OLD, C["bark_dark"], C["bark_dark"]])]
    for z, q in ((0.3, 0.9), (0.62, 0.97)):
        out.append(k.tube([(math.cos(a / 10 * TAU) * r * q * (1.03 if a % 2 else 0.98), math.sin(a / 10 * TAU) * r * q * (1.03 if a % 2 else 0.98), h * z, 0.07) for a in range(11)], tint(OLD, rng, 0.1), sides=4, steps=1))
    if full:
        for i in range(8 if r > 0.8 else 5):
            a, q = i * 2.4, r * 0.62 * math.sqrt((i + 0.4) / 8)
            out += fruit((math.cos(a) * q, math.sin(a) * q, h * (0.95 if q < r * 0.35 else 0.72)), r * rng.uniform(0.42, 0.55), full, rng)
    return out


def bundle(p, long, rng, tones):
    """Herbs hung up to dry."""
    skin = Leaves(rng.randint(0, 999))
    for i in range(9):
        d = f.polar(rng.uniform(0, TAU), -1.2)
        skin.leaf(Vector(p) - UP * 0.25, (d + Vector((0, 0, -0.4))).normalized(), f.polar(rng.uniform(0, TAU)), long * rng.uniform(0.7, 1.1), 0.34, tones[0], tones[1], Vector(p) - UP * long * 0.5, droop=0.05)
    return skin


def merge_leaves(out, skins):
    """Joins leaf skins and keeps their normals."""
    obs = [s.object("Leaves") for s in skins]
    k._select(obs)
    if len(obs) > 1:
        bpy.ops.object.join()
    out["leaves"] = bpy.context.view_layer.objects.active
    return out


def market_stall_a():
    """Stall of the residents: bent poles bound with fibre, a roof of cured leaves, half a log as the counter."""
    rng = random.Random(91)
    wood, ropes, extra, roof = [], [], [], Leaves(92)
    poles = ([(-4.7, -3.1, -0.6, 0.34), (-4.9, -3.2, 4, 0.28), (-4.6, -3.0, 8.4, 0.22), (-4.9, -3.4, 9.6, 0.14)], [(4.6, -3.0, -0.6, 0.32), (4.8, -3.2, 4, 0.27), (4.7, -3.1, 8.9, 0.21), (5.2, -3.3, 10.2, 0.12)],
             [(-4.3, 2.9, -0.6, 0.34), (-4.6, 3.0, 5, 0.27), (-4.3, 2.8, 10.4, 0.18)], [(4.3, 2.9, -0.6, 0.34), (4.5, 3.1, 5, 0.27), (4.2, 2.8, 10.9, 0.18)])
    wood += [f.limb(p, sides=7, steps=3, lobes=3, depth=0.13, twist=0.3, seed=i) for i, p in enumerate(poles)]
    for a, b, sag in (((-5.5, -3.0, 8.3), (5.6, -3.1, 8.8), -0.35), ((-5.3, 2.85, 9.9), (5.3, 2.85, 10.4), -0.3), ((-4.7, -3.6, 8.2), (-4.3, 3.5, 10.1), -0.2), ((4.8, -3.7, 8.6), (4.2, 3.5, 10.6), -0.2), ((0.1, -3.7, 8.9), (-0.1, 3.5, 10.5), -0.25)):
        a, b = Vector(a), Vector(b)
        wood.append(f.limb([(*a, 0.2), (*(a.lerp(b, 0.5) - UP * sag), 0.24), (*b, 0.17)], sides=6, steps=3, lobes=2, depth=0.12))
    for x, y, z in ((-4.7, -3.05, 8.25), (4.7, -3.1, 8.75), (-4.3, 2.8, 9.9), (4.2, 2.85, 10.35)):  # lashings
        for j in range(3):
            ropes.append(put(lathe([(0.3, -0.1), (0.38, 0), (0.3, 0.1)], tint(C["rope"], rng, 0.1), 7), (x, y, z - 0.3 + 0.2 * j), pitch=rng.uniform(-14, 14), roll=rng.uniform(-14, 14)))
    wood.append(f.limb([(-4.4, 2.9, 3.0, 0.16), (0, 3.1, 6.2, 0.15), (4.3, 2.9, 8.8, 0.12)], sides=5, steps=2, lobes=2))
    # roof: two courses, lower one first, one leaf is new and green, one has slipped
    for row, (y0, z0, y1, z1, n, w) in enumerate(((-0.4, 10.05, -5.1, 7.75, 6, 2.9), (3.9, 10.75, -1.2, 9.75, 6, 3.0))):
        for i in range(n):
            x = -4.9 + 9.8 * i / (n - 1) + rng.uniform(-0.25, 0.25)
            lift = 0.05 * x + 0.11 * (i % 2)
            fan = x * 0.07
            tones = LEAF_ROOF[1] if (row, i) == (0, 4) else LEAF_ROOF[2] if rng.random() < 0.45 else LEAF_ROOF[0]
            slip = -0.5 if (row, i) == (0, 1) else 0
            roof_leaf(roof, [(x, y0, z0 + lift), (x + fan * 0.5, (y0 + y1) / 2, (z0 + z1) / 2 + lift + 0.45), (x + fan, y1 + slip, z1 + lift - 0.25 + slip * 0.5)], w * rng.uniform(0.92, 1.1), tones)
    for y, z in ((-1.3, 10.25), (1.9, 10.95)):  # fibre ropes hold them down
        ropes.append(k.tube([(-5.9, y, z - 1.0, 0.07), (-5.1, y, z - 0.1, 0.07), (0, y, z + 0.35, 0.07), (5.1, y, z + 0.35, 0.07), (5.9, y, z - 0.6, 0.07)], C["rope"], sides=4, steps=2))
    for x, y, z in ((-5.9, -1.3, 9.1), (5.9, 1.9, 10.2)):
        extra += mat(STONE, box((x, y, z - 0.25), (0.6, 0.5, 0.8), tint(C["rock"], rng, 0.1), (8, 5, 30), bevel=0.1, crook=0.14, seed=int(z)))
    # counter: half a log on a stump and a stack of stones
    log = f.limb([(-4.6, -3.35, 2.95, 0.95), (-1.5, -3.2, 2.9, 1.0), (2, -3.3, 2.95, 0.98), (4.7, -3.2, 2.9, 0.88)], sides=12, steps=2, lobes=3, depth=0.07, twist=0.05)
    for v in log.data.vertices:
        v.co.z = min(v.co.z, 3.3 + 0.03 * math.sin(v.co.x * 2))
    k._paint(log, [mix(OLD, C["canvas"], 0.35) if v.co.z > 3.2 else C["bark"] for v in log.data.vertices])
    wood += [log, f.limb([(-3.3, -3.2, -0.5, 1.0), (-3.3, -3.2, 1.2, 0.78), (-3.25, -3.2, 2.4, 0.82)], sides=10, steps=2, lobes=4, depth=0.14)]
    for j, (s, z) in enumerate(((1.9, 0.35), (1.6, 1.1), (1.45, 1.75))):
        extra += mat(STONE, box((3.3 + 0.1 * (j % 2), -3.2, z), (s, s * 0.85, 0.78), tint(mix(C["rock"], C["rock_dark"], 0.3 * (j % 2)), rng, 0.1), (0, rng.uniform(-3, 3), 20 * j), bevel=0.14, crook=0.1, seed=j))
    goods = [put(basket(1.15, 0.7, rng, "tuber"), (-3.1, -3.3, 3.3), pitch=10), put(basket(0.95, 0.6, rng, "bulb"), (-0.7, -3.25, 3.3), pitch=8), put(basket(0.85, 0.55, rng, "pod"), (1.35, -3.3, 3.3), pitch=9)]
    goods += [put(basket(1.1, 1.9, rng, "tuber"), (-5.6, -4.9, 0)), put(basket(0.8, 1.4, rng, "pod"), (-4.0, -5.3, 0)), put(basket(0.9, 2.2, rng), (3.3, 1.9, 0), pitch=-4)]
    goods += [fruit((-2.7 + 0.5 * i, -5.0 - 0.3 * (i % 2), 0.15), 0.5, "tuber", rng) for i in range(2)]
    wood += goods
    # a balance: two bowls on a beam that hangs from the front pole
    wood += [rod((2.35, -3.6, 6.3), (4.35, -3.6, 6.45), 0.07, C["bark_dark"], 5), rod((3.35, -3.6, 6.35), (3.35, -3.5, 8.5), 0.03, C["rope"], 3)]
    for x, z in ((2.4, 4.55), (4.3, 4.75)):
        wood.append(put(lathe([(0, 0), (0.36, 0.08), (0.5, 0.24), (0.34, 0.14), (0, 0.1)], OLD, 9), (x, -3.6, z))[0])
        ropes += [rod((x + math.cos(q) * 0.46, -3.6 + math.sin(q) * 0.46, z + 0.22), (x, -3.6, 6.32), 0.02, C["rope"], 3) for q in (0.4, 2.5, 4.6)]
    # mat at the back, hanging stock
    ropes.append(cloth([[(-4.3 + 1.24 * i, 2.95 + 0.14 * math.sin(i * 1.7 + j), 9.6 + 0.07 * i - 1.5 * j) for j in range(6)] for i in range(8)], 0.07, C["canvas"], lambda t, s: mix(mix(C["canvas"], C["bark"], 0.35), C["earth"], 0.45 * s + 0.25 * (int(s * 5 + 0.5) % 2))))
    herbs = []
    for i, x in enumerate((-3.6, -2.6, -1.3, 0.6, 1.5)):
        y, z = -2.9, 8.5 + 0.035 * x + 0.3
        ropes.append(rod((x, y, z), (x, y, z - 1.0 - 0.3 * (i % 2)), 0.04, C["rope"], 3))
        if i in (0, 2, 4):
            herbs.append(bundle((x, y, z - 0.9 - 0.3 * (i % 2)), 1.5, rng, ((C["moss"], C["olive"]), (C["teal_deep"], C["teal"]), (C["rust"], C["dry"]))[i // 2]))
        else:
            wood += put(lathe([(0, -1.5), (0.3, -1.42), (0.46, -1.0), (0.3, -0.5), (0.12, -0.25), (0.1, 0)], C["olive"], 7, [C["rust"], C["rust"], mix(C["olive"], C["rust"], 0.5), C["olive"], C["dry"], C["bark"]]), (x, y, z - 1.2))
    extra += lantern((3.0, -1.6, 9.5), rng, 1.1, 1.6) + lantern((-5.0, -3.9, 9.0), rng, 0.9, 0.9)
    wood += [f.limb([(0.6, 0.6, -0.3, 0.75), (0.6, 0.6, 0.9, 0.6), (0.6, 0.6, 1.6, 0.72)], sides=9, steps=2, lobes=4, depth=0.1)]
    dust(wood, 0, 1.6)
    out = o.done(wood_parts(wood, ropes, extra), reach=1.6, ground=0.02, shade=0.5)
    ANCHORS["market_stall_a"] = {"anchors": {"customer": anchor((0, -6.2, 0), (0, -1, 0)), "keeper": anchor((-0.8, 0.2, 0), (0, -1, 0)), "lamp": anchor((3.0, -1.6, 7.0)), "counter": anchor((0, -3.3, 3.3))},
                                 "colliders": [collider((0, -3.3, 1.65), (9.6, 2.0, 3.3)), collider((0, 3.0, 5), (9.2, 0.5, 10)), collider((-5.0, -5.0, 1.0), (3.2, 2.2, 2.0))] + [collider((x, y, 4.5), (0.7, 0.7, 9)) for x, y in ((-4.7, -3.1), (4.7, -3.1))]}
    return merge_leaves(out, [roof, *herbs])


def market_stall_b():
    """Repair and supply stall of the researchers: telescopic frame, canvas pulled over it, a hatch door across two crates as counter."""
    rng = random.Random(95)
    dark, steel, bone, paint = C["metal_dark"], C["steel"], C["metal"], C["paint"]
    parts, wood, ropes = [], [], []
    top = {(-1, -1): 8.3, (1, -1): 8.3, (-1, 1): 10.2, (1, 1): 10.2}
    for (sx, sy), z in top.items():
        x, y = sx * 4.9, 3.0 * sy
        parts += [box((x, y, 2.3), (0.46, 0.46, 4.4), bone, edge=True), rod((x, y, 4.4), (x, y, z), 0.15, steel, 6), box((x, y, 4.5), (0.62, 0.62, 0.34), paint if sx > 0 else dark, bevel=0.05), box((x, y, 0.1), (1.1, 1.1, 0.2), dark, bevel=0.04)]
        parts += o.bolts([(x + q * 0.38, y - 0.38 * sy, 0.2) for q in (-1, 1)], UP, 0.1)
    c = lambda sx, sy: Vector((sx * 4.9, sy * 3.0, top[(sx, sy)]))
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        parts.append(rod(c(*a), c(*b), 0.11, steel, 6))
    parts += [rod((0, -3.0, 8.3), (0, 3.0, 10.2), 0.09, steel, 5), rod((-4.9, 3.0, 2.2), (4.9, 3.0, 8.8), 0.05, steel, 4), rod((4.9, 3.0, 2.2), (-4.9, 3.0, 8.8), 0.05, steel, 4)]
    for sx in (-1, 1):  # arms that carry the sun flap
        parts += [rod((sx * 4.9, -3.0, 6.3), (sx * 4.85, -5.4, 7.64), 0.08, steel, 5), rod((sx * 4.9, -3.0, 8.1), (sx * 4.85, -5.4, 7.68), 0.08, steel, 5)]
    parts.append(rod((-4.95, -5.4, 7.7), (4.95, -5.4, 7.7), 0.08, steel, 5))
    # canvas: sags between the tubes, one field replaced in the marking colour, hem hangs down in front
    rows = []
    line = ((3.5, 9.7), (3.1, 10.38), (1.0, 9.78), (-1.0, 9.14), (-3.0, 8.47), (-4.2, 8.05), (-5.5, 7.86), (-5.62, 7.35), (-5.58, 6.85))
    xs = (-5.35, -4.9, -3.2, -1.62, -1.58, 0, 1.6, 3.2, 4.9, 5.35)
    for x in xs:
        row = []
        for j, (y, z) in enumerate(line):
            sag = 0.34 * math.sin(math.pi * min(abs(x) / 4.9, 1)) * (0, 0, 1, 1, 0, 0.5, 0, 0, 0)[j]  # none where it lies on a tube: the front bar came through
            edge = 0.3 if abs(x) > 5 else 0
            hem = 0.16 * math.sin(x * 3.1) if j == 8 else 0
            row.append((x, y + (0.1 * math.sin(x * 2.3) if j >= 7 else 0), z - sag - edge + hem))
        rows.append(row)
    ropes.append(cloth(rows, 0.07, C["canvas"], lambda t, s: mix(mix(mix(paint, C["canvas"], 0.42), C["earth"], 0.15) if round(t * 9) in (1, 2, 3) else C["canvas"], C["earth"], 0.1 + 0.25 * (s > 0.8) + 0.12 * noise.noise(Vector((t * 7, s * 5, 2))))))
    lie = lambda x, y: (9.14 + (y + 1) * (0.32 if y > -1 else 0.335)) - 0.34 * math.sin(math.pi * x / 4.9) * min((y + 3) / 2, 1) + 0.07
    ropes.append(cloth([[(1.9 + 0.9 * i, 0.3 - 0.65 * j, lie(1.9 + 0.9 * i, 0.3 - 0.65 * j)) for j in range(3)] for i in range(3)], 0.05, mix(C["canvas"], C["olive"], 0.5)))
    for sx in (-1, 1):  # guy ropes
        ropes.append(hang((sx * 5.2, -5.4, 7.7), (sx * 5.9, -6.9, 0.1), 0.1, 0.05, C["rope"], 3, 2))
        parts.append(o.stake((sx * 5.9, -6.9, 0), (sx * 0.15, -0.3, 0)))
    # counter: two cases and an old hatch door with its porthole
    parts += put(o.supply_box(2.9, 2.2, 1.5, mix(C["olive"], dark, 0.3)), (-3.1, -2.9, 0)) + put(o.supply_box(2.9, 2.2, 1.45, mix(dark, C["teal_deep"], 0.3)), (-3.1, -2.9, 1.5), yaw=3)
    parts += put(o.supply_box(2.6, 2.2, 2.95, mix(bone, dark, 0.25)), (3.2, -2.9, 0), yaw=-2)
    door = [(-4.6, -1.05), (-4.0, -1.35), (4.0, -1.35), (4.6, -1.05), (4.6, 1.05), (4.0, 1.35), (-4.0, 1.35), (-4.6, 1.05)]
    parts += [put(o.slab(door, 0, 0.32, mix(bone, C["canvas"], 0.35), 0.07, 0.3), (0, -2.9, 3.0))[0], put(make([(x, y, 0) for x, y in door], [tuple(range(8))], dark, face_out=(0, 0, -1)), (0, -2.9, 3.0))]
    parts += put(ring_band(0.55, 0.85, 0, 0.1, steel, 12), (2.9, -2.9, 3.32)) + put(lathe([(0.56, 0), (0, 0.02)], C["soot"], 12), (2.9, -2.9, 3.33)) + [box((-4.45, -2.9 + s * 0.8, 3.36), (0.5, 0.35, 0.2), steel, bevel=0.04) for s in (-1, 1)]
    # on it: a lens head being repaired, tools on a cloth, coil, cells in a rack
    ropes.append(cloth([[(-3.9 + 0.8 * i, -3.7 + 0.5 * j, 3.37 + 0.02 * ((i + j) % 2)) for j in range(4)] for i in range(4)], 0.04, mix(C["teal_deep"], C["canvas"], 0.25)))
    parts += put([box((0, 0, 0.5), (1.1, 1.2, 0.85), bone, bevel=0.1, edge=True), *put(lathe([(0.42, 0), (0.44, 0.35), (0.34, 0.38), (0.3, 0.2), (0, 0.15)], dark, 10, [dark, steel, steel, C["soot"], C["soot"]]), (0, -0.55, 0.5), pitch=90), box((0.75, 0.2, 0.12), (0.5, 0.6, 0.14), dark, (0, 0, 20), bevel=0)], (-2.5, -2.7, 3.38), yaw=28)
    for i, (a, l) in enumerate(((12, 1.0), (-6, 1.3), (20, 0.8))):
        q = Vector((-3.7 + 0.35 * i, -3.2, 3.45))
        d = at(80 + a, l / 2)
        parts += [rod(q - d, q, 0.09, paint if i != 1 else C["olive"], 5), rod(q, q + d, 0.045, steel, 5)]
    parts += put([k.tube([(math.cos(j * 0.8) * (0.6 - 0.006 * j), math.sin(j * 0.8) * (0.6 - 0.006 * j), 0.1 + 0.022 * j, 0.1) for j in range(25)], C["rubber"], sides=4, steps=1)], (0.1, -2.8, 3.32))
    for i in range(4):
        parts += put([box((0, 0, 0.5), (0.16, 1.1, 0.95), mix(C["teal_deep"], C["soot"], 0.4), (8, 0, 0), bevel=0), box((0, 0, 0.06), (0.3, 1.2, 0.12), steel, bevel=0)], (1.15 + 0.3 * i, -2.7, 3.32), yaw=4)
    # shelf behind, jerry cans, lamp bar with its cable and battery
    for z in (3.4, 5.6):
        parts.append(box((0, 2.35, z), (9.0, 1.3, 0.14), steel, bevel=0))
        parts += [rod((x, 2.9, z), (x, 1.8, z - 0.75), 0.05, dark, 4) for x in (-3.9, 0, 3.9)]
    for i, (x, z, w, h, col) in enumerate(((-3.7, 3.47, 1.6, 1.2, mix(C["olive"], dark, 0.5)), (-1.9, 3.47, 1.1, 1.6, dark), (1.5, 3.47, 1.8, 1.1, mix(paint, dark, 0.2)), (3.5, 3.47, 1.3, 1.5, bone), (-2.9, 5.67, 1.9, 1.0, mix(bone, C["canvas"], 0.5)), (0.6, 5.67, 1.3, 1.3, mix(C["olive"], dark, 0.45)), (3.2, 5.67, 1.6, 0.9, dark))):
        parts.append(box((x, 2.35, z + h / 2), (w, 1.0, h), tint(col, rng, 0.08), (0, 0, rng.uniform(-7, 7)), bevel=0.06, edge=True))
    for x in (-0.6, 0.0, 2.1, -1.1):
        parts += jar((x, 2.2, 5.67 if x in (-0.6, -1.1, 2.1) else 3.47), 0.32, 1.1, rng.choice((C["rust"], C["teal"], C["earth"])), rng)
    for i, x in enumerate((4.2, 5.35)):
        can = [box((0, 0, 1.0), (0.95, 1.6, 1.8), (mix(paint, C["rust"], 0.35), mix(C["olive"], dark, 0.5))[i], bevel=0.14, edge=True), box((0, 0.1, 2.05), (0.16, 0.9, 0.14), dark, bevel=0), box((0, -0.35, 1.95), (0.16, 0.14, 0.3), dark, bevel=0), box((0, 0.5, 1.95), (0.16, 0.14, 0.3), dark, bevel=0), rod((0, -0.62, 1.85), (0, -0.72, 2.15), 0.17, steel, 7)]
        parts += put(can, (x + 0.4, -4.4 + i * 0.3, 0), yaw=8 - 22 * i)
    parts += [box((0, -2.6, 8.12), (4.2, 0.4, 0.16), dark, bevel=0), mat(GLOW, box((0, -2.6, 8.0), (3.8, 0.2, 0.1), C["lamp"], bevel=0))[0]]
    parts += [o.tube([(2.0, -2.6, 8.15), (4.7, -2.9, 8.1), (5.15, -2.8, 6), (5.2, -2.7, 2), (5.5, -1.6, 0.5), (5.6, -0.6, 0.7)], 0.07, C["rubber"], 4, 2), box((5.6, 0.3, 0.75), (1.1, 1.9, 1.4), dark, bevel=0.08, edge=True), box((5.6, 0.3, 1.5), (0.8, 0.2, 0.16), steel, bevel=0)]
    dust([q for q in flat(parts) if q.get("mat", METAL) == METAL], 0, 2.2)
    ANCHORS["market_stall_b"] = {"anchors": {"customer": anchor((0, -6.2, 0), (0, -1, 0)), "keeper": anchor((0, 0, 0), (0, -1, 0)), "lamp": anchor((0, -2.6, 7.8)), "counter": anchor((0, -2.9, 3.33)), "sign": anchor((0, -5.7, 7.35), (0, -1, 0)), "power": anchor((5.6, 0.3, 0))},
                                 "colliders": [collider((0, -2.9, 1.65), (9.3, 2.8, 3.3)), collider((0, 2.5, 4.5), (9.9, 1.6, 9)), collider((5.2, -4.2, 1.1), (2.6, 2.0, 2.2)), collider((5.6, 0.3, 0.75), (1.1, 1.9, 1.5))] + [collider((s * 4.9, -3, 4.2), (0.6, 0.6, 8.4)) for s in (-1, 1)]}
    return o.done(parts + wood_parts(wood, ropes, []), reach=1.6, ground=0.02, shade=0.5)


def market_awning():
    """Shade sail over the lane: patched canvas between four uneven poles, a cord with lamps across. Lane 10 wide runs along Y."""
    rng = random.Random(97)
    wood, ropes, extra = [], [], []
    tips = {(-1, -1): Vector((-6.3, -6.2, 12.6)), (1, -1): Vector((6.2, -6.0, 10.3)), (1, 1): Vector((6.4, 6.2, 13.0)), (-1, 1): Vector((-6.2, 6.0, 10.6))}
    for i, ((sx, sy), p) in enumerate(tips.items()):
        foot = Vector((sx * 6.1, sy * 6.3, -0.7))
        wood.append(f.limb([(*foot, 0.46), (*(foot.lerp(p, 0.3) + Vector((sx * 0.55, sy * 0.3, 0))), 0.4), (*(foot.lerp(p, 0.68) + Vector((sx * 0.1, -sy * 0.35, 0))), 0.3), (*(p + Vector((sx * 0.35, sy * 0.3, 0.9))), 0.2)], sides=8, steps=3, lobes=3, depth=0.2, twist=0.25, seed=i))
        fork = p + Vector((sx * 0.2, sy * 0.15, -0.35))
        wood.append(f.limb([(*fork, 0.22), (*(fork + Vector((-sx * 0.5, sy * 0.6, 0.7))), 0.17), (*(fork + Vector((-sx * 0.55, sy * 0.95, 1.6))), 0.1)], sides=6, steps=2, lobes=2, depth=0.12, seed=i))
        extra += mat(STONE, [put(box((0, 0, 0.1), (1.2, 0.9, 0.8), tint(mix(C["rock"], C["rock_dark"], 0.4), rng, 0.12), (rng.uniform(-9, 9), rng.uniform(-9, 9), 0), bevel=0.13, crook=0.13, seed=i * 3 + j), (foot.x + math.cos(j * 2.1 + i) * 0.75, foot.y + math.sin(j * 2.1 + i) * 0.75, 0), yaw=j * 70)[0] for j in range(3)])
        for j in range(3):
            ropes.append(put(lathe([(0.27, -0.1), (0.35, 0), (0.27, 0.1)], tint(C["rope"], rng, 0.1), 7), p + Vector((sx * 0.22, sy * 0.2, 0.1 + 0.2 * j)))[0])
        ropes.append(hang(p + Vector((sx * 0.25, 0, 0.3)), (sx * 8.0, sy * 7.6, 0.1), 0.1, 0.06, C["rope"], 3, 2))
        wood.append(rod((sx * 7.95, sy * 7.55, -0.6), (sx * 8.2, sy * 7.8, 0.7), 0.13, C["bark"], 5))
    # the sail: corners pulled in, hollow edges, sewn from strips of different age
    n = 10
    inner = {key: p + Vector((-key[0] * 1.1, -key[1] * 1.1, -0.25)) for key, p in tips.items()}
    rows = []
    for i in range(n + 1):
        u = i / n
        row = []
        for j in range(n + 1):
            v = j / n
            p = (inner[(-1, -1)] * (1 - u) + inner[(1, -1)] * u) * (1 - v) + (inner[(-1, 1)] * (1 - u) + inner[(1, 1)] * u) * v
            hu, hv = math.sin(math.pi * u), math.sin(math.pi * v)
            p.x += (0.5 - u) * 2 * 1.25 * hv
            p.y += (0.5 - v) * 2 * 1.25 * hu
            p.z += -0.5 * hu * hv + 0.07 * math.sin(u * 9 + v * 4) * hu * hv
            row.append(p)
        rows.append(row)
    strips = (C["canvas"], mix(C["canvas"], C["rust"], 0.5), mix(C["canvas"], C["earth"], 0.25), C["canvas"], mix(C["teal_deep"], C["canvas"], 0.45), mix(C["canvas"], C["metal"], 0.3))
    sail = []
    cuts = (0, 2, 4, 5, 7, 8, 10)
    for s, (a, b) in enumerate(zip(cuts, cuts[1:])):  # every strip is its own piece, overlapped and a hair higher than the next
        part = [[p + UP * 0.03 * (s % 2) for p in row] for row in rows[a : b + 1]]
        sail.append(cloth(part, 0.06, strips[s], lambda t, q, s=s: mix(strips[s], C["earth"], 0.12 + 0.22 * max(abs(q - 0.5) * 2 - 0.75, 0) * 4 + 0.1 * (t in (0, 1)))))
    ropes += sail
    u, v = 0.63, 0.3
    spot_ = rows[6][3]
    ropes.append(cloth([[rows[5 + i][2 + j] + UP * 0.1 for j in range(3)] for i in range(3)], 0.05, mix(C["paint"], C["canvas"], 0.35)))
    for key, p in tips.items():
        ropes.append(rod(inner[key], p + Vector((key[0] * 0.15, key[1] * 0.15, 0.1)), 0.09, C["rope"], 5))
    for edge in ([r[0] for r in rows], [r[-1] for r in rows], rows[0], rows[-1]):  # bolt rope
        ropes.append(k.tube([(*p, 0.09) for p in edge[::2]], C["rope"], sides=4, steps=1))
    # lamp cord
    a, b = tips[(-1, 1)] + UP * 0.2, tips[(1, -1)] + UP * 0.1
    cord = [a.lerp(b, i / 8) - UP * 1.5 * 4 * (i / 8) * (1 - i / 8) for i in range(9)]
    ropes.append(k.tube([(*p, 0.05) for p in cord], C["rope"], sides=4, steps=1))
    points = {}
    for i in (2, 4, 6):
        extra += lantern(cord[i], rng, 0.85, 0.35)
        points[f"lamp_{i // 2}"] = anchor(cord[i] - UP * 0.9)
    dust(wood, 0, 1.4)
    ANCHORS["market_awning"] = {"anchors": {**points, "lane": anchor((0, 0, 0), (0, -1, 0))}, "colliders": [collider((sx * 6.2, sy * 6.2, 5), (0.9, 0.9, 10)) for sx, sy in tips],
                                "note": "Stalls stand with their counters at x = -5 and 5, the lane between the poles stays 11 wide. Lowest lamp about 8 above the ground."}
    return o.done(wood_parts(wood, ropes, extra), reach=1.6, ground=0.02, shade=0.45)


# ---------------------------------------------------------------- pod house


def pod_house():
    """Stilted house of the residents, round like a seed pod: bent posts, bark boards, three courses of cured giant leaves, a smoke
    pipe that has burned its leaf. Inside a hammock, a hearth shelf and a lamp."""
    rng = random.Random(101)
    wood, ropes, extra, roof = [], [], [], Leaves(102)
    floor, wall, sides = 3.2, 11.6, 10
    step = 360 / sides
    post = lambda i: -90 + step / 2 + i * step  # the door lies between the last and the first post
    rim = lambda a, z: at(a, 6.55 + 0.55 * math.sin((z - floor) / (wall - floor) * math.pi) + 0.015 * z, z)
    for i in range(sides):
        a = post(i)
        wood.append(f.limb([(*at(a, 7.9, -0.7), 0.42), (*at(a, 7.1, 1.6), 0.36), (*rim(a, floor + 0.4), 0.33), (*rim(a, 7.5), 0.3), (*rim(a, wall), 0.25), (*at(a + 2, 5.5, 13.6), 0.16)], sides=7, steps=2, lobes=3, depth=0.13, twist=0.2, seed=i))
        extra += mat(STONE, put(box((0, 0, 0), (1.5, 1.3, 0.9), tint(mix(C["rock"], C["rock_dark"], 0.35), rng, 0.12), (rng.uniform(-6, 6), rng.uniform(-6, 6), 0), bevel=0.15, crook=0.1, seed=i), at(a, 7.9, 0), yaw=a * 1.7))
    for i in range(5):  # struts cross below the floor
        wood.append(f.limb([(*at(post(2 * i), 7.6, 0.5), 0.2), (*at(post(2 * i + 1), 6.7, floor - 0.3), 0.18)], sides=5, steps=1, lobes=2))
    # floor
    for i in range(9):
        x = -6.5 + (i + 0.5) * 13 / 9
        half = math.sqrt(max(6.75**2 - x * x, 1)) + 0.1
        wood.append(box((x, 0, floor - 0.16), (13 / 9 - 0.06, 2 * half, 0.34), tint(OLD, rng, 0.12), (0, rng.uniform(-0.8, 0.8), 0), bevel=0, crook=0.04, seed=i))
    wood += [beam((-6.2, y, floor - 0.55), (6.2, y, floor - 0.55), 0.42, C["bark"], bevel=0, crook=0.03) for y in (-3.4, 0, 3.4)]
    wood.append(k.tube([(*at(a, 6.85, floor - 0.35), 0.26) for a in range(0, 361, 18)], C["bark_dark"], sides=5, steps=1))
    # walls: overlapping boards of bark between the posts, windows in three fields
    windows = (2, 5, 8)
    for i in range(sides - 1):
        a, b = post(i), post(i + 1)
        rows = 8
        for j in range(rows):
            z0 = floor + 0.1 + (wall - floor - 0.2) * j / rows
            z1 = z0 + (wall - floor) / rows + 0.22
            if i in windows and 3 <= j <= 5:
                continue
            p, q, r_, s_ = rim(a, z0) * 1.0, rim(b, z0) * 1.0, rim(b, z1), rim(a, z1)
            out = at((a + b) / 2, 1)
            jig = [rng.uniform(-0.09, 0.09) for _ in range(4)]
            low, high = out * 0.24, out * 0.02
            c = tint(mix(OLD, C["canvas"], 0.1), rng, 0.17)
            mid0, mid1 = (p + q) / 2 + out * 0.34 + UP * jig[0], (r_ + s_) / 2 + out * 0.14
            face = [p + low + UP * jig[1], mid0, q + low + UP * jig[2], r_ + high, mid1, s_ + high]
            inside = [v - out * 0.22 for v in face]
            verts = face + inside
            wood.append(make(verts, [(0, 1, 4, 5), (1, 2, 3, 4), (7, 6, 11, 10), (8, 7, 10, 9), (0, 6, 7, 1), (1, 7, 8, 2), (2, 8, 9, 3), (3, 9, 10, 4), (4, 10, 11, 5), (5, 11, 6, 0)], c, [o.worn(c)] * 3 + [mix(c, C["bark_dark"], 0.35)] * 3 + [mix(c, C["bark_dark"], 0.12)] * 6, name="Board"))
        if i in windows:  # crossed withies, a shutter of woven reed held up by a stick
            z0, z1 = floor + 0.1 + (wall - floor - 0.2) * 3 / 8 + 0.1, floor + 0.1 + (wall - floor - 0.2) * 6 / 8
            p0, p1, q0, q1 = rim(a, z0), rim(b, z0), rim(a, z1), rim(b, z1)
            out = at((a + b) / 2, 1)
            wood += [beam(p0 + out * 0.2, p1 + out * 0.2, 0.3, OLD, depth=0.55, bevel=0), beam(q0 + out * 0.2, q1 + out * 0.2, 0.26, OLD, bevel=0)]
            for t in (0.25, 0.5, 0.75):
                wood.append(rod(p0.lerp(p1, t), q0.lerp(q1, t + 0.04), 0.08, C["bark_dark"], 4))
            m0, m1 = q0.lerp(q1, 0.06) + out * 0.35, q0.lerp(q1, 0.94) + out * 0.35
            fall = out * 1.9 - UP * 0.75
            ropes.append(cloth([[m0.lerp(m1, u / 4) + fall * (v / 3) + UP * 0.05 * ((u + v) % 2) for v in range(4)] for u in range(5)], 0.1, C["canvas"], lambda t, s: mix(mix(C["canvas"], C["bark"], 0.4), C["bark_dark"], 0.3 * (round(s * 3) % 2))))
            wood.append(rod(m0.lerp(m1, 0.5) + fall * 0.95, p0.lerp(p1, 0.5) + out * 0.35, 0.07, C["bark"], 4))
    wood.append(k.tube([(*rim(a, wall), 0.24) for a in range(0, 361, 36)], C["bark"], sides=5, steps=2))
    # door: two bent jambs that meet above, a curtain pushed aside
    jambs = []
    for s in (-1, 1):
        jambs.append([(s * 2.75, -6.5, floor - 0.2, 0.42), (s * 2.7, -6.75, floor + 3, 0.38), (s * 2.35, -6.85, floor + 6, 0.34), (s * 1.1, -6.8, floor + 7.75, 0.3), (-s * 0.5, -6.7, floor + 8.2, 0.16)])
    wood += [f.limb(j, sides=8, steps=3, lobes=3, depth=0.14, twist=0.2, seed=n) for n, j in enumerate(jambs)]
    curtain = [[(1.55 + 0.17 * i, -6.45 + 0.2 * (i % 2), floor + 7.0 - 0.3 * i * 0.3 - 1.35 * j) for j in range(6)] for i in range(7)]
    curtain = [[(x + (0.5 if j == 3 else 0.35 if j == 4 else 0) * (1 - i / 6) * 0.9, y, z) for j, (x, y, z) in enumerate(row)] for i, row in enumerate(curtain)]
    ropes.append(cloth(curtain, 0.06, C["teal"], lambda t, s: mix(mix(C["teal_deep"], C["canvas"], 0.3), C["rust"] if 0.75 < s < 0.95 else C["earth"], 0.55 if 0.75 < s < 0.95 else 0.25 * s)))
    wood += [rod((-2.4, -6.5, floor + 7.1), (2.9, -6.5, floor + 7.05), 0.09, C["bark_dark"], 5)]
    # porch and steps, worn in the middle
    for i in range(4):
        wood.append(box((0.1 * (i % 2), -7.3 - i * 0.98, floor - 0.17), (7.4 + rng.uniform(-0.3, 0.3), 0.93, 0.34), tint(OLD, rng, 0.12), (0, rng.uniform(-0.8, 0.8), rng.uniform(-1, 1)), bevel=0, crook=0.05, seed=i + 20))
    for s in (-1, 1):
        wood += [f.limb([(s * 3.4, -10.6, -0.6, 0.34), (s * 3.3, -10.5, floor, 0.3), (s * 3.35, -10.45, floor + 3.5, 0.2)], sides=7, steps=2, lobes=3, depth=0.13, seed=s), beam((s * 3.0, -6.4, floor - 0.5), (s * 3.3, -10.9, floor - 0.5), 0.34, C["bark"], bevel=0)]
        ropes += [hang((s * 3.35, -10.45, floor + 3.2), (s * 2.9, -6.95, floor + 3.6), 0.3, 0.09, C["rope"], 4, 4), hang((s * 3.33, -10.47, floor + 1.7), (s * 2.9, -6.95, floor + 2.0), 0.2, 0.07, C["rope"], 3, 3)]
        wood.append(beam((s * 2.5, -10.7, floor - 0.45), (s * 2.6, -14.5, -0.3), 0.34, C["bark"], depth=0.5, bevel=0))
    for i in range(3):
        wood.append(box((0, -11.55 - i * 1.15, floor - 0.95 - i * 0.8), (5.8 + rng.uniform(-0.3, 0.3), 1.15, 0.36), tint(OLD, rng, 0.12), (0, rng.uniform(-1, 1), rng.uniform(-1.5, 1.5)), bevel=0.05, crook=0.05, seed=i + 30))
    # roof: lining, rafters, three courses; the top leans to one side
    tip = Vector((0.7, 0.5, 18.6))
    lining = lathe([(8.2, 11.0), (5.55, 12.85), (2.85, 15.1), (0.2, 17.5)], C["bark_dark"], 12)
    inner = lathe([(8.15, 10.9), (5.5, 12.75), (2.8, 15.0), (0.15, 17.4)], mix(OLD, C["canvas"], 0.35), 12)
    for ob, want in ((lining, 1), (inner, -1)):
        o.warp([ob], lambda v: v + Vector((tip.x, tip.y, 0)) * max((v.z - 11.3) / 7.3, 0))
        if sum(p.area * p.normal.z for p in ob.data.polygons) * want < 0:
            ob.data.flip_normals()
    wood += [lining, inner]
    for i in range(sides):
        a = post(i)
        wood.append(rod(at(a, 8.5, 10.45), tip + at(a, 0.4, -2.0), 0.17, C["bark"], 5, 0.1))
    courses = ((15, 5.0, 13.95, 9.7, 10.55, 5.4, 0.0), (10, 2.7, 16.3, 6.9, 12.95, 4.9, 0.4), (7, 0.3, 18.7, 4.2, 15.2, 4.2, 0.9))
    for row, (n, r0, z0, r1, z1, w, turn) in enumerate(courses):
        for i in range(n):
            a = (i + turn) * 360 / n + rng.uniform(-4, 4)
            k0, k1 = (z0 - 11.3) / 7.3, (z1 - 11.3) / 7.3
            lean0, lean1 = Vector((tip.x, tip.y, 0)) * k0, Vector((tip.x, tip.y, 0)) * max(k1, 0)
            high = 0.16 * (i % 2)
            long = rng.uniform(0.93, 1.09)
            if row == 0 and abs((a + 90 + 180) % 360 - 180) < 16:
                long *= 0.9  # short above the door
            end = at(a + rng.uniform(-3, 3), r1 * long, z1 + high - 0.35)
            tones = LEAF_ROOF[1] if rng.random() < 0.22 else LEAF_ROOF[2] if rng.random() < 0.3 else LEAF_ROOF[0]
            start = at(a, r0, z0 + high + 0.3)
            bow = (start + end) / 2 + at(a, 0.4) + UP * 0.8
            roof_leaf(roof, [start + lean0, bow + (lean0 + lean1) / 2, end + lean1 - UP * 0.35], w * rng.uniform(0.92, 1.1), tones, tear=0.28, groove=0.26, rows=5)
    for r, z in ((2.35, 16.75), (5.7, 14.35)):  # ropes hold the courses down
        ropes.append(k.tube([(*(at(a, r + 0.12 * math.sin(a), z + 0.25 + 0.12 * math.sin(a * 0.11)) + Vector((tip.x, tip.y, 0)) * (z - 11.3) / 7.3), 0.09) for a in range(0, 361, 20)], C["rope"], sides=4, steps=1))
    ropes += [put(lathe([(0.5 - 0.1 * j, -0.16), (0.62 - 0.1 * j, 0), (0.5 - 0.1 * j, 0.16)], tint(C["rope"], rng, 0.1), 8), tip + UP * (0.05 + 0.28 * j)) for j in range(3)]
    wood += [f.limb([(*(tip - UP * 0.5), 0.2), (*(tip + at(a, 0.35, 1.0)), 0.15), (*(tip + at(a, 1.0, h)), 0.05)], sides=5, steps=2, lobes=2) for a, h in ((20, 2.1), (140, 1.7), (255, 2.5))]
    # smoke pipe of fired clay, water from the roof into a barrel
    clay = mix(C["rust"], C["earth"], 0.45)
    pipe = at(55, 4.3)
    extra += mat(STONE, put(lathe([(0.55, 11.4), (0.5, 15.4), (0.72, 15.6), (0.72, 16.0), (0.46, 16.1), (0.44, 17.1), (0.62, 17.3), (0.58, 17.5), (0.38, 17.4), (0.3, 16)], clay, 9, [clay, clay, o.worn(clay), clay, clay, mix(clay, C["soot"], 0.4), mix(clay, C["soot"], 0.6), C["soot"], C["soot"], C["soot"]]), (pipe.x, pipe.y, 0), pitch=3))
    d = at(-28, 9.2)
    barrel = lathe([(0.95, 0), (1.15, 0.9), (1.18, 1.7), (1.0, 2.7), (0.88, 2.7), (0.95, 2.2), (0, 2.2)], OLD, 11, [C["bark_dark"], C["bark"], OLD, OLD, C["bark"], C["teal_deep"], C["teal_deep"]])
    wood += put([barrel], d)
    ropes += [put(lathe([(1.14 + e, z - 0.1), (1.2 + e, z), (1.14 + e, z + 0.1)], C["rope"], 11), d)[0] for z, e in ((0.7, -0.03), (2.05, -0.03))]
    wood.append(k.tube([(*at(-12, 8.9, 10.5), 0.15), (*at(-22, 9.1, 10.1), 0.15), (*at(-27, 9.2, 9.4), 0.15), (*at(-28, 9.2, 3.2), 0.15)], C["dry"], sides=6, steps=2))
    # inside
    a, b = rim(150, 8.2), rim(62, 8.4)
    net = [[a.lerp(b, 0.14 + 0.72 * i / 6) + at(106, -0.95 * (j / 2 - 1) - 1.0) - UP * (2.9 * math.sin(math.pi * (0.14 + 0.72 * i / 6)) - 0.65 * abs(j / 2 - 1) ** 2) for j in range(5)] for i in range(7)]
    ropes.append(cloth(net, 0.08, C["canvas"], lambda t, s: mix(mix(C["canvas"], C["teal_deep"], 0.25), C["rust"], 0.5 * (0.35 < t < 0.55))))
    ropes += [rod(a, net[0][j], 0.06, C["rope"], 3) for j in (0, 2, 4)] + [rod(b, net[6][j], 0.06, C["rope"], 3) for j in (0, 2, 4)]
    table = at(190, 3.6, floor)
    wood += [put(o.slab([(math.cos(q / 9 * TAU) * (1.5 + 0.2 * math.sin(q * 2.3)), math.sin(q / 9 * TAU) * (1.25 + 0.15 * math.cos(q * 1.7))) for q in range(9)], 1.9, 0.26, OLD, 0.06, 0.25), table)[0], put([f.limb([(0, 0, 0, 0.7), (0.1, 0, 1.0, 0.42), (0, 0, 1.95, 0.66)], sides=8, steps=2, lobes=4, depth=0.14)], table)[0]]
    wood += put(basket(0.55, 0.45, rng, "bulb"), table + Vector((0.2, 0.1, 2.16))) + put(basket(0.85, 1.5, rng), at(230, 4.9, floor)) + [f.limb([(*at(165, 4.9, floor), 0.62), (*at(165, 4.9, floor + 1.35), 0.68)], sides=8, steps=1, lobes=4)]
    extra += mat(STONE, [put(lathe([(1.0, 0), (1.1, 0.5), (0.95, 1.5), (0.6, 2.4), (0.5, 8.6)], clay, 9, [C["soot"], clay, clay, clay, clay]), (pipe.x, pipe.y, floor))[0], put(box((0, -1.02, 0.75), (0.9, 0.3, 0.9), C["soot"], bevel=0.05), (pipe.x, pipe.y, floor), yaw=-35)[0]]) + mat(GLOW, put(box((0, -1.19, 0.5), (0.6, 0.08, 0.28), mix(C["lamp"], C["paint"], 0.5), bevel=0), (pipe.x, pipe.y, floor), yaw=-35))
    for z in (floor + 4.2,):
        wood.append(put(box((0, 0, 0), (3.6, 1.0, 0.18), OLD, bevel=0, crook=0.04), at(18, 5.9, z), yaw=108)[0])
        for j in range(4):
            wood += put(lathe([(0.28, 0), (0.36, 0.3), (0.22, 0.75), (0.26, 0.85), (0, 0.8)], tint(clay, rng, 0.14), 7), at(18, 5.9, z + 0.09) + at(108, -1.3 + 0.85 * j))
    ropes.append(put(cloth([[(math.cos(q / 12 * TAU) * r_, math.sin(q / 12 * TAU) * r_, 0.05) for r_ in (0.05, 0.9, 1.0, 1.9, 2.0, 2.6)] for q in range(13)], 0.06, C["canvas"], lambda t, s: mix(C["rust"], C["earth"], 0.3) if 0.3 < s < 0.7 else mix(C["canvas"], C["teal_deep"], 0.3)), (-0.3, -1.2, floor))[0])
    extra += lantern(tip + Vector((-0.5, -0.9, -2.3)), rng, 1.35, 4.2) + lantern((2.9, -8.0, floor + 7.2), rng, 0.95, 1.0)
    wood.append(f.limb([(2.6, -6.7, floor + 6.6, 0.16), (2.8, -7.6, floor + 7.5, 0.12), (2.95, -8.2, floor + 7.3, 0.08)], sides=5, steps=2, lobes=2))
    dust(wood, 0, 1.8)
    out = o.done(wood_parts(wood, ropes, extra), reach=2.2, ground=0.02, shade=0.55)
    boxes = []
    for i in range(sides - 1):
        a = post(i) + step / 2
        boxes.append(collider(at(a, 6.75, floor + 4.2), (0.8, 4.5, 8.6), (0, a, 0)))
    boxes += [collider((0, 0, floor - 0.35), (13.0, 7.2, 0.7), (0, t, 0), True) for t in (0, 60, 120)]
    boxes += [collider((0, -8.9, floor - 0.35), (7.2, 4.4, 0.7), (0, 0, 0), True), slope((0, -14.8, -0.1), (0, -10.9, floor), 5.8, 0.8)]
    boxes += [collider((s * 3.3, -8.7, floor + 1.7), (0.3, 3.9, 3.4)) for s in (-1, 1)] + [collider(d + UP * 1.35, (2.2, 2.2, 2.7)), collider(at(55, 4.3, floor + 2.5), (1.9, 1.9, 5)), collider(table + UP * 1.1, (2.6, 2.2, 2.2)), collider((0, 0, 14.5), (11, 11, 5))]
    ANCHORS["pod_house"] = {"anchors": {"door": anchor((0, -6.8, floor), (0, -1, 0)), "inside": anchor((0, -1, floor)), "porch": anchor((0, -9, floor), (0, -1, 0)), "steps": anchor((0, -15.2, 0), (0, -1, 0)), "lamp_inside": anchor(tip + Vector((-0.5, -0.9, -7.6))), "lamp_porch": anchor((2.9, -8.0, floor + 5.5)),
                                        "smoke": anchor((pipe.x, pipe.y, 17.6)), "hammock": anchor((a_ := (rim(150, 8.2) + rim(62, 8.4)) / 2) - UP * 2.6)}, "colliders": boxes}
    return merge_leaves(out, [roof])


# ---------------------------------------------------------------- table and pictures

BUILD = {
    "elder_tree": (elder_tree, ["wood_low", "wood_high", "leaves_low", "leaves_mid", "leaves_top", "timber", "fabric", "glow", "stone", "metal"]),
    "elder_tree_far": (elder_tree_far, ["far"]),
    "signal_tower": (signal_tower, ["metal", "timber", "fabric", "stone", "glow"]),
    "signal_tower_hand_hour": (lambda: clock_hand(2.5, 0.5), ["metal"]),
    "signal_tower_hand_minute": (lambda: clock_hand(3.7, 0.34), ["metal"]),
    "signal_tower_far": (signal_tower_far, ["far"]),
    "kiosk": (kiosk, ["metal", "timber", "fabric", "glow"]),
    "pip_bot": (pip_bot, ["metal", "metal_head", "glow_head"]),
    "index_board": (index_board, ["metal", "timber", "fabric", "stone", "glow"]),
    "market_stall_a": (market_stall_a, ["timber", "leaves", "fabric", "stone", "glow"]),
    "market_stall_b": (market_stall_b, ["metal", "fabric", "glow"]),
    "market_awning": (market_awning, ["timber", "fabric", "stone", "glow"]),
    "pod_house": (pod_house, ["timber", "leaves", "fabric", "stone", "glow"]),
}
GROUND = {"elder_tree": mound, "elder_tree_far": mound}
# eye, target, lens; "black" = silhouette
VIEWS = {
    "elder_tree": {
        "front": ((14, -78, -2), (0, 0, 44), 24), "door": ((-6, -34, -1), (0, 0, 9), 26), "crutch": ((-62, -34, -2), (-20, 0, 26), 24), "back": ((58, 62, -2), (0, 0, 46), 22),
        "nest": ((-11, -9.5, 102.2), (6, 8, 97), 17), "above": ((60, -80, 128), (0, 0, 70), 32), "way": ((17.6, -5, 15.5), (12, 22, 28), 20), "far": ((60, -245, -2), (0, 0, 50), 46), "black": ((60, -245, -2), (0, 0, 50), 46),
    },
    "signal_tower": {"front": ((20, -52, 5), (0, 0, 22), 30), "works": ((-7, -17, 5), (0, 0, 16), 24), "deck": ((-4.5, 3.5, 27.6), (2.5, -5, 26), 16), "head": ((-20, -40, 30), (0, 0, 33), 38), "ladder": ((18, 22, 5), (0, 0, 16), 24), "black": ((60, -245, 5), (0, 0, 24), 90)},
    "kiosk": {"front": ((7, -24, 5), (0, -2, 6), 28), "side": ((-18, -15, 5), (0, 0, 6), 28), "back": ((16, 18, 6), (0, 0, 7), 28), "counter": ((0.8, -12, 5), (0, 0, 5), 22)},
    "pip_bot": {"front": ((3.4, -8.4, 4.5), (0, 0, 3), 32), "side": ((-8, -5, 4.5), (0, 0, 3), 32), "back": ((6, 8, 5), (0, 0, 3), 32)},
    "market_stall_a": {"front": ((6, -20, 5), (0, 0, 5), 28), "near": ((-6, -11, 5), (0, -1, 4.6), 24), "back": ((-13, 15, 6), (0, 0, 5), 28)},
    "market_stall_b": {"front": ((6, -20, 5), (0, 0, 5), 28), "near": ((-5, -11, 5.5), (0, -1, 4.6), 24), "back": ((-13, 15, 6), (0, 0, 5), 28)},
    "market_awning": {"front": ((3, -24, 5), (0, 0, 6.5), 26), "side": ((-22, -14, 8), (0, 0, 7), 28), "below": ((-3, -9, 5), (1, 2, 9), 18)},
    "pod_house": {"front": ((14, -30, 5), (0, -2, 8.5), 28), "side": ((-26, -14, 5), (0, -1, 8.5), 28), "back": ((17, 24, 5), (0, 0, 8.5), 28), "inside": ((0.6, -6.3, 8.0), (-0.3, 3, 6.4), 14), "above": ((-16, -24, 26), (0, 0, 10), 32), "door": ((-3, -17, 5), (0, -5, 7), 26)},
    "index_board": {"front": ((4, -18, 5), (0, 0, 6), 28), "side": ((-15, -9, 5), (0, 0, 6), 28), "back": ((12, 16, 5), (0, 0, 6), 28)},
}


def scene_for(pieces, ground, figures):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 16
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.66, 0.8, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.05, (1, 0.93, 0.82)
    sun.rotation_euler = (0.8, 0.15, -0.75)
    scene.collection.objects.link(sun)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.clip_end = 2000
    scene.collection.objects.link(camera)
    scene.camera = camera
    if ground:
        bm = bmesh.new()
        n, s = 80, 200
        grid = [[bm.verts.new((x := -s + 2 * s * i / n, y := -s + 2 * s * j / n, ground(x, y) + 0.12 * noise.noise(Vector((x, y, 0)) * 0.2))) for j in range(n + 1)] for i in range(n + 1)]
        for i in range(n):
            for j in range(n):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])).smooth = True
        k._object("Floor", bm, C["grass"])
    else:
        bpy.ops.mesh.primitive_plane_add(size=1500)
        bpy.context.object.name = "Floor"
    for i, spot_ in enumerate(figures):
        body = [box((0, 0, 3.0), (2, 1, 2), (0.5, 0.5, 0.5), bevel=0.1), box((0, 0, 4.5), (1.1, 1.1, 1.0), (0.6, 0.6, 0.6), bevel=0.2)]
        body += [box((q * 0.5, 0, 1), (0.95, 0.95, 2), (0.4, 0.4, 0.4), bevel=0.08) for q in (-1, 1)] + [box((q * 1.5, 0, 3), (0.95, 0.95, 2), (0.55, 0.55, 0.55), bevel=0.08) for q in (-1, 1)]
        dummy = k.keep(body, f"Dummy{i}")
        dummy.location = spot_


def look(name, mode):
    m = bpy.data.materials.new("Look")
    m.use_nodes = True
    kind = name.split("_")[0]
    m.use_backface_culling = kind not in ("leaves", "Floor")
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.5 if kind == "metal" else 0.85
    if mode == "black" and name != "Floor":
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
    elif name == "Floor":
        shader.inputs["Base Color"].default_value = (0.13, 0.16, 0.075, 1)
    elif mode == "clay":
        shader.inputs["Base Color"].default_value = (0.5, 0.48, 0.46, 1)
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
        if kind == "glow":
            tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.0
    return m


FIGURES = {"market_stall_a": [(2.6, -6, 0)], "market_stall_b": [(2.6, -7.2, 0)], "market_awning": [(2.5, -3, 0)], "pod_house": [(1.2, -8.8, 3.2), (-2.5, 1.5, 3.2), (6.5, -12, 0)], "signal_tower": [(4, -7, 0), (2.5, -3.5, 22.5)], "kiosk": [(2.5, -9.5, 0)], "pip_bot": [(3.8, 0.5, 0)], "index_board": [(-4.2, -6, 0)], "elder_tree": [(3, -16, mound(3, 16)), (-3, 4, NEST), (-22, -10, mound(22, 10)), (*(tree_way()[2].lerp(tree_way()[3], 0.5) + UP * 0.45),)]}
SIZE = {"elder_tree": (1000, 860)}


def shoot(name, pieces, folder, clay=True, only=None):
    points = [v.co for ob in pieces.values() for v in list(ob.data.vertices)[::7]]
    high = max(p.z for p in points)
    wide = max(max(abs(p.x) for p in points), max(abs(p.y) for p in points))
    views = VIEWS.get(name) or {"a": ((wide * 1.6 + 6, -wide * 2.6 - 8, 5), (0, 0, high * 0.45), 32), "b": ((-wide * 2.4 - 7, -wide * 1.7 - 6, 5.5), (0, 0, high * 0.45), 32), "c": ((wide * 1.6 + 5, wide * 2.4 + 8, 6), (0, 0, high * 0.45), 32)}
    scene_for(pieces, GROUND.get(name), FIGURES.get(name, [(wide + 2.4, -1, 0)]))
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = SIZE.get(name, (900, 700))
    first = True
    for key, (eye, goal, lens) in views.items():
        if only and key not in only:
            continue
        modes = ["black"] if key == "black" else ["color", "clay"] if clay and first else ["color"]
        first = False
        for mode in modes:
            for ob in [o_ for o_ in bpy.data.objects if o_.type == "MESH"]:
                own = next((m for m, p in pieces.items() if p == ob), ob.name.split(".")[0])
                ob.data.materials.clear()
                ob.data.materials.append(look(own, mode))
                ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
            camera = scene.camera
            camera.data.lens = lens
            camera.location = eye
            camera.rotation_euler = (Vector(goal) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(folder / f"{name}_{key}{'_clay' if mode == 'clay' else ''}.png")
            bpy.ops.render.render(write_still=True)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).parents[2] / "world" / "anchors" / "village.json"
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        function, kinds = BUILD[name]
        pieces = function(True) if name == "elder_tree" and "--quick" in arguments else function()
        if "timber" in kinds and "wood" in pieces:
            pieces["timber"] = pieces.pop("wood")
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        total = 0
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}" if m != "far" else name
            k.export(ob, folder / f"{ob.name}.json", {"material": ROBLOX[m.split("_")[0]]})
            total += len(ob.data.loop_triangles)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        print("TOTAL", name, total, "low", [round(v, 1) for v in low], "high", [round(v, 1) for v in high])
        if name in ANCHORS and "--quick" not in arguments:
            entry = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": {m: len(ob.data.loop_triangles) for m, ob in pieces.items()}, **ANCHORS[name]}
            print("COLLIDERS", name, len(entry["colliders"]))
            file.parent.mkdir(parents=True, exist_ok=True)
            known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
            known[name] = entry
            file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
        if "--dry" not in arguments:
            shoot(name, pieces, folder, clay="--quick" not in arguments, only=only)


if __name__ == "__main__":
    main()
