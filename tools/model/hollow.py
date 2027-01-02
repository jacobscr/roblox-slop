"""Crystal Hollow: crystals, slate, mushrooms and the camp (docs/welt/glimmer_hollow_fassung4.md).
blender -b --factory-startup --python tools/model/hollow.py -- OUT_DIR [names] [--dry]     JSON, pictures, sheet.jpg, world/anchors/hollow.json

A crystal is two skins: "core" is painted light (Neon in Studio, dark colours, bright only at the foot and along the cracks), "shell" is
clear glass around it with worn edges. Slate lies in plates that dip to the north-east, so slate models keep yaw 0.
Front -Y, world east is -X here (+X in Roblox), north is -Y. Every model is a dict: suffix -> (object, material).
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise as pn

sys.path.append(str(Path(__file__).parent))
import dunes_giants as D
import dunes_life as life
import dunes_rock as R
import flora2 as f
import geology as g
import kit as k

V, UP, TAU = Vector, Vector((0, 0, 1)), math.tau
rgb, mix, ramp, block, point, solid = k.rgb, k.mix, f.ramp, D.block, D.point, D.solid
FACTS = {}
SLATE, SLATE_EDGE, SLATE_DARK = rgb(82, 90, 112), rgb(128, 138, 158), rgb(52, 56, 78)
COOL = dict(shade=0.6, shade_color=(0.4, 0.42, 0.56), light=0.03, ground=0.0)
CYAN = (rgb(150, 236, 232), rgb(86, 190, 200), rgb(56, 142, 162), rgb(46, 112, 140), rgb(62, 142, 164), rgb(140, 212, 216))
VIOLET = (rgb(214, 176, 240), rgb(160, 118, 208), rgb(116, 84, 172), rgb(94, 72, 148), rgb(122, 96, 178), rgb(190, 166, 224))
MOON = V((0.55, -0.5, 0.67)).normalized()
DIP = Matrix.Rotation(math.radians(17), 4, V((1, -1, 0)).normalized())  # lays a level plate onto the beds: it falls towards -x, -y


def prism(rng, r, long, deep, taper, steep, flat=0.86, snapped=False, notches=0):
    """Six-sided crystal along +Z: uneven sides, a skew point of three large and three small faces. `snapped`: broken across instead."""
    bm = bmesh.new()
    turn = rng.uniform(0, TAU)
    around = [(turn + (i + rng.uniform(-0.14, 0.14)) * TAU / 6, rng.uniform(0.88, 1.1)) for i in range(6)]
    ring = lambda z, s: [bm.verts.new((math.cos(a) * r * m * s, math.sin(a) * r * m * s * flat, z)) for a, m in around]
    low, high = ring(-deep, 1.0), ring(long * 1.02, taper)
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    for i in range(6):
        bm.faces.new((low[i], low[(i + 1) % 6], high[(i + 1) % 6], high[i]))
    planes = []
    if snapped:
        a = rng.uniform(0, TAU)
        planes = [(V((math.cos(a) * 0.55, math.sin(a) * 0.55, 1)), V((0, 0, long - r * 0.5))), (V((math.cos(a + 2.3), math.sin(a + 2.3), 1)), V((0, 0, long - r * 0.25)))]
    else:
        apex = V((rng.uniform(-0.3, 0.3) * r, rng.uniform(-0.3, 0.3) * r, long))
        for i in range(6):
            a = (around[i][0] + around[(i + 1) % 6][0] + (TAU if i == 5 else 0)) / 2
            e = math.radians(steep + rng.uniform(-4, 4))
            n = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            planes.append((n, apex + n * r * (rng.uniform(0, 0.05) if i % 2 else rng.uniform(0.12, 0.34))))
    for _ in range(notches):  # a corner has split off along the crystal
        a, z = rng.uniform(0, TAU), rng.uniform(0.3, 0.8) * long
        out = V((math.cos(a), math.sin(a), rng.choice((-1, 1)) * 0.9 * r / long))
        planes.append((out.normalized(), V((math.cos(a) * r * 0.78, math.sin(a) * r * 0.78 * flat, z))))
    for n, at in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at, plane_no=n, clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02 * r)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.03, verts=bm.verts, edges=bm.edges)
    return bm


def crystal(core, shell, foot, way, long, r, seed, tones=CYAN, cell=None, taper=0.84, steep=40, deep=1.0, snapped=False, notches=0, glow=1.0, cloud=1.0, cracks=0):
    """One crystal into both skins. `cell` studs between painted points, `cracks`: bright lines that climb from the foot."""
    rng = random.Random(seed)
    bm = prism(rng, r, long, deep, taper, steep, snapped=snapped, notches=notches)
    place = Matrix.Translation(foot) @ UP.rotation_difference(V(way).normalized()).to_matrix().to_4x4()
    worn = bm.copy()
    bmesh.ops.scale(worn, vec=(1.05, 1.05, 1.0), verts=worn.verts)
    edges = set()
    for q in worn.faces:
        q.material_index = 0
    for q in bmesh.ops.bevel(worn, geom=list(worn.edges), offset=0.055 * r ** 0.8, segments=1, affect="EDGES", clamp_overlap=True)["faces"]:
        q.material_index = 1
    worn.transform(place)
    worn.normal_update()
    for q in worn.faces:
        if q.calc_area() < 1e-4 or q.normal.dot(V(way).normalized()) < -0.9:
            continue
        tone = mix(ramp(tones, 0.75), (1, 1, 1), 0.62 if q.material_index else 0.2)
        shell.face([v.co for v in q.verts], tone)
    worn.free()
    cell = cell or max(r * 0.9, long / 9)
    z = cell * 0.5
    while z < long:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, z), plane_no=(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 1))
        z += cell * rng.uniform(0.8, 1.2)
    if r > 3:
        for i in range(3):
            a = i * TAU / 6 + rng.uniform(0, 1)
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, 0), plane_no=(math.cos(a), math.sin(a), 0.03))
    layer = bm.verts.layers.float.new("up")
    for v in bm.verts:
        v[layer] = min(max(v.co.z / long, 0), 1)
    bm.transform(place)
    bm.normal_update()
    shift = V((seed * 3.7, seed * 1.3, 0))
    def tint(p, up, n, fresh=False):
        c = ramp(tones, up ** 0.8)
        if glow != 1:
            c = mix(ramp(tones, 0.45), c, glow)
        murk = pn.noise(p / max(r * 1.5, 0.8) + shift) * 0.75 + pn.noise(p / max(r * 0.6, 0.4) + shift) * 0.35
        c = mix(c, tuple(x * q for x, q in zip(c, (0.5, 0.56, 0.66))), min(max(murk * 1.3, 0), 0.75) * cloud)
        c = mix(c, tones[1], min(max(-murk * 0.8 - 0.05, 0), 0.45) * cloud)
        side = 0.8 + 0.34 * max(n.dot(MOON), 0) + 0.1 * n.z
        c = tuple(x * side for x in c)
        return mix(c, tones[0], 0.35) if fresh else c
    for q in bm.faces:
        if q.calc_area() < 1e-5 or q.normal.dot(V(way).normalized()) < -0.9:
            continue
        fresh = snapped and q.normal.dot(V(way).normalized()) > 0.5
        core.face([v.co for v in q.verts], [tint(v.co, v[layer], q.normal, fresh) for v in q.verts])
    if cracks:
        tree = __import__("mathutils").bvhtree.BVHTree.FromBMesh(bm)
        for i in range(cracks):
            a, p = rng.uniform(0, TAU), []
            top = long * rng.uniform(0.3, 0.72)
            h, widths, colors, normal = long * rng.uniform(0.0, 0.1), [], [], None
            while h < top:
                out = place.to_3x3() @ V((math.cos(a), math.sin(a), 0))
                hit, n, _, _ = tree.ray_cast(place @ V((math.cos(a) * r * 3, math.sin(a) * r * 3, h)), -out)
                if hit is None:
                    break
                if normal is None:
                    normal = n
                if n.dot(normal) < 0.96:
                    break
                t = h / top
                p.append(hit + n * 0.06 * r ** 0.5)
                widths.append(0.02 + 0.16 * r ** 0.75 * (1 - t) * rng.uniform(0.4, 1.3))
                colors.append(mix(mix(tones[0], (1, 1, 1), 0.3), ramp(tones, 0.3), t))
                h += r * rng.uniform(0.35, 1.0)
                a += rng.uniform(-0.22, 0.22)
            if len(p) > 3:
                widths[0] *= 0.2
                D.ribbon(core, p, widths, colors, normal)
    bm.free()


def slates(b, at, count, size, rng, spread, rise=0.0, tilt=5, tone=1.0, turn=None, dip=True):
    """Broken plates on a pile, all lying with the beds."""
    for i in range(count):
        wide = size * rng.uniform(0.6, 1.3)
        poly = plate(rng, wide, wide * rng.uniform(0.5, 0.85))
        where = V(at) + V((rng.uniform(-1, 1) * spread[0], rng.uniform(-1, 1) * spread[1], rise * i))
        m = Matrix.Translation(where) @ (DIP if dip else Matrix()) @ Matrix.Rotation(math.radians(rng.uniform(-tilt, tilt)), 4, "X") @ Matrix.Rotation(math.radians(rng.uniform(-tilt, tilt)), 4, "Y") @ Matrix.Rotation(rng.uniform(0, TAU) if turn is None else turn, 4, "Z")
        b.drum(poly, 0, wide * rng.uniform(0.1, 0.2), worn=min(0.1, wide * 0.03), matrix=m, tone=tone * rng.uniform(0.85, 1.15))


def plate(rng, a, c, corners=7):
    angles = sorted(rng.uniform(0, TAU) for _ in range(corners))
    angles = [i * TAU / corners + rng.uniform(-0.3, 0.3) for i in range(corners)]
    return np.array([(math.cos(t) * a / 2 * rng.uniform(0.8, 1.1), math.sin(t) * c / 2 * rng.uniform(0.8, 1.1)) for t in angles])


class stone(R.Basalt):
    def object(self, name="Slate"):
        return solid(self, name)


def slate():
    return D.other_stone(SLATE, SLATE_EDGE, SLATE_DARK)


def made(core=None, shell=None, rock=None, reach=3, **more):
    out = {}
    if rock is not None and rock.f:
        out["rock"] = (g.dress(rock.object(), 30, **{**COOL, "reach": reach}), "Slate")
    if core is not None:
        out["core"] = (flat(solid(core, "Core")), "Neon")
        out["shell"] = (flat(solid(shell, "Shell")), "Glass")
    return {**out, **more}


def flat(ob):
    ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
    return ob


# Crystals ---------------------------------------------------------------------------------------------------------

def sister(seed, long, r, lean, small, tones=CYAN):
    core, shell, rock = R.Basalt(seed), R.Basalt(seed), stone(seed)
    rng = random.Random(seed)
    crystal(core, shell, V((0, 0, -4)), (*lean, 1), long + 4, r, seed, tones, cell=r * 0.62, taper=0.8, steep=52, deep=2, notches=3, cracks=9)
    for i, (a, far, high, thick, out) in enumerate(small):  # daughters grow out of the foot and keep close to the mother
        foot = V((math.cos(a) * r * far, math.sin(a) * r * far * 0.9, -2))
        crystal(core, shell, foot, (lean[0] + math.cos(a) * out, lean[1] + math.sin(a) * out, 1), high + 2, thick, seed + 7 + i, tones, cell=thick * 0.9, steep=46, notches=1, cracks=3, snapped=i == len(small) - 1)
    with slate():
        for i in range(26):
            a, far = i * 2.4, r * rng.uniform(0.95, 1.75)
            slates(rock, (math.cos(a) * far, math.sin(a) * far, rng.uniform(-0.9, 0.5) * (2.2 - far / r)), 1, r * rng.uniform(0.35, 0.75), rng, (0.3, 0.3), tilt=16)
        return made(core, shell, rock, reach=4)


def gh_sister_a():
    FACTS["gh_sister_a"] = {"colliders": [block((0, 0, 30), (17, 15, 68)), block((-9, 4, 10), (9, 9, 24), 20), block((9, 5, 8), (9, 9, 20), -15)]}
    return sister(31, 120, 10.5, (0.0, 0.02), [(0.5, 1.05, 34, 3.6, 0.12), (2.6, 1.1, 44, 4.2, 0.1), (3.9, 1.15, 17, 2.4, 0.22), (5.3, 1.2, 12, 1.9, 0.3), (1.6, 1.25, 20, 2.6, 0.2), (4.6, 1.2, 9, 2.3, 0.12)])


def gh_sister_b():
    FACTS["gh_sister_b"] = {"colliders": [block((4, 0, 22), (15, 12, 50))]}
    return sister(47, 86, 7.4, (0.17, 0.03), [(3.4, 1.1, 24, 3.0, 0.12), (4.4, 1.25, 12, 2.0, 0.25), (1.2, 1.15, 17, 2.3, 0.15), (5.6, 1.1, 9, 1.9, 0.1)])


def gh_sister_c():
    FACTS["gh_sister_c"] = {"colliders": [block((-5, 0, 20), (14, 12, 44))]}
    return sister(53, 74, 6.8, (-0.24, 0.04), [(0.3, 1.1, 27, 2.9, 0.12), (5.4, 1.2, 10, 1.9, 0.25), (2.2, 1.2, 14, 2.1, 0.2), (4.0, 1.15, 7, 1.7, 0.1)])


def cluster(seed, needles, tones, piles, notch=0.3, size=1.0):
    """needles: (x, y, lean x, lean y, long, radius). piles: (x, y, z, count, size, spread)"""
    core, shell, rock, rng = R.Basalt(seed), R.Basalt(seed), stone(seed), random.Random(seed)
    for i, (x, y, lx, ly, long, r) in enumerate(needles):
        crystal(core, shell, V((x, y, -0.6)), (lx, ly, 1), long + 0.6, r, seed * 7 + i, tones, taper=rng.uniform(0.78, 0.95), steep=rng.uniform(36, 50), snapped=i % 5 == 4, notches=int(rng.random() < notch and r > 0.8), cracks=2 if r > 1.1 else 0)
    with slate():
        for x, y, z, count, big, spread in piles:
            slates(rock, (x, y, z), count, big, rng, (spread, spread), rise=big * 0.07, tilt=12)
        return made(core, shell, rock, reach=2)


def gh_violet_a():
    """Old crystals that lean out of the slope towards the middle of the geode."""
    FACTS["gh_violet_a"] = {"colliders": [block((0, 0, 8), (7, 6, 18)), block((-4, -2, 4), (6, 6, 10)), block((4.5, -1, 5), (5, 6, 11))]}
    return cluster(61, [(0, 0.5, 0.06, -0.16, 25, 2.5), (-3, 0.2, -0.24, -0.2, 18.5, 1.9), (3.2, 0.4, 0.3, -0.12, 20, 2.0), (1.4, -2.2, 0.16, -0.42, 12.5, 1.5), (-1.8, -2.4, -0.12, -0.5, 9, 1.5), (-5.2, 0.6, -0.5, -0.1, 11, 1.3),
                        (5.6, 0.2, 0.62, -0.2, 10, 1.2), (-4.3, -2.3, -0.5, -0.55, 6.5, 0.9), (4.2, -2.2, 0.55, -0.6, 7.5, 1.0), (0.2, -3.8, 0.05, -0.8, 5, 1.0), (-0.9, 2.3, -0.1, 0.2, 14, 1.6), (6.6, -1.4, 0.85, -0.5, 4.6, 0.7)],
                   VIOLET, [(0, -1, -0.4, 9, 5.5, 3.4), (-5, -1, -0.5, 5, 3.6, 2.0), (5, -1, -0.5, 5, 3.6, 2.0), (0, -5, -0.4, 5, 2.6, 2.6)])


def gh_violet_b():
    FACTS["gh_violet_b"] = {"colliders": [block((0.5, 0, 5), (6, 5, 12))]}
    return cluster(67, [(0, 0, 0.3, -0.1, 15, 1.7), (2.2, 0.4, 0.55, 0.0, 11, 1.3), (-1.6, 0.2, 0.0, -0.1, 12, 1.4), (0.6, -1.8, 0.25, -0.5, 7.4, 1.0), (-2.9, -0.6, -0.35, -0.3, 6.2, 0.9), (3.4, -1.1, 0.8, -0.4, 5.6, 0.8), (-0.8, -2.4, -0.1, -0.8, 3.8, 0.7), (1.2, 1.9, 0.3, 0.35, 7, 1.0)],
                   VIOLET, [(0, 0, -0.4, 7, 4.2, 2.6), (1, -2.5, -0.5, 4, 2.4, 1.8)])


def gh_cyan_a():
    FACTS["gh_cyan_a"] = {"colliders": [block((0, 0, 4), (4.4, 4, 9))]}
    return cluster(71, [(0, 0, 0.05, -0.06, 11.5, 1.35), (-1.5, -0.2, -0.28, -0.1, 7.8, 1.05), (1.6, 0.1, 0.34, 0.0, 8.6, 1.1), (0.4, -1.5, 0.1, -0.45, 5.4, 0.85), (-0.9, 1.2, -0.2, 0.35, 5.8, 0.85), (-2.5, -1.0, -0.65, -0.35, 3.8, 0.6), (2.6, -0.9, 0.7, -0.45, 3.6, 0.6), (-0.7, -2.0, -0.2, -0.8, 2.8, 0.5)],
                   CYAN, [(0, 0, -0.3, 6, 3.2, 2.0), (0.5, -2.2, -0.4, 4, 1.9, 1.6)])


def gh_cyan_b():
    return cluster(73, [(0, 0, 0.12, -0.1, 4.6, 0.62), (0.8, 0.1, 0.5, 0, 3.3, 0.5), (-0.7, 0, -0.35, -0.15, 3.6, 0.5), (0.2, -0.8, 0.1, -0.7, 2.3, 0.4), (-0.3, 0.7, -0.2, 0.5, 2.6, 0.4), (1.4, -0.5, 1.0, -0.5, 1.7, 0.3)], CYAN, [(0, 0, -0.25, 5, 1.7, 1.1)])


def gh_cyan_c():
    """Low rosette for the edge of ways."""
    return cluster(79, [(0, 0, 0.25, -0.3, 1.9, 0.34), (0.4, 0.2, 0.9, 0.1, 1.6, 0.28), (-0.4, 0, -0.8, -0.1, 1.5, 0.3), (0, 0.5, 0.0, 0.9, 1.3, 0.24), (0.1, -0.4, 0.3, -1.3, 1.2, 0.24)], CYAN, [(0, 0, -0.2, 4, 1.0, 0.6)])


def straws(seed, count, reach, tall, tones, patches):
    """Hip-high field of thin crystal straws: cover one can hide in. Tufts with gaps, all leaning a little to one middle."""
    core, shell, rock, rng = R.Basalt(seed), R.Basalt(seed), stone(seed), random.Random(seed)
    for i in range(count):
        px, py, pr = patches[i % len(patches)]
        a, far = rng.uniform(0, TAU), pr * math.sqrt(rng.random())
        x, y = px + math.cos(a) * far, py + math.sin(a) * far
        edge = math.hypot(x / reach[0], y / reach[1])
        long = tall * rng.uniform(0.55, 1.1) * (1.1 - 0.5 * edge)
        needle(core, V((x, y, -0.3)), (-x * 0.02 + rng.uniform(-0.2, 0.2), -y * 0.02 + rng.uniform(-0.2, 0.2), 1), long, rng.uniform(0.13, 0.26), rng, tones)
    with slate():
        for px, py, pr in patches:
            slates(rock, (px, py, -0.2), 3, pr * 1.3, rng, (pr * 0.5, pr * 0.5), tilt=8)
        out = made(None, None, rock, reach=1.5)
    out["core"] = (flat(solid(core, "Core")), "Neon")
    return out


def needle(b, foot, way, long, r, rng, tones):
    """Thin four-sided straw: 12 triangles, painted from a bright foot to a clear tip."""
    way = V(way).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    a = rng.uniform(0, TAU)
    ring = [side * math.cos(a + i * TAU / 4) * r + other * math.sin(a + i * TAU / 4) * r for i in range(4)]
    own, tip = rng.uniform(0.75, 1.15), foot + way * long + side * r * rng.uniform(-0.5, 0.5)
    for i in range(4):
        n = (ring[i] + ring[(i + 1) % 4]).normalized()
        lit = own * (0.72 + 0.4 * max(n.dot(MOON), 0))
        c = [tuple(x * lit for x in ramp(tones, t)) for t in (0.1, 0.42, 1.0)]
        p0, p1 = foot + ring[i], foot + ring[(i + 1) % 4]
        q0, q1 = foot + way * long * 0.8 + ring[i] * 0.85, foot + way * long * 0.8 + ring[(i + 1) % 4] * 0.85
        b.face([p0, p1, q1, q0], [c[0], c[0], c[1], c[1]])
        b.face([q0, q1, tip], [c[1], c[1], c[2]])


def gh_shards_a():
    return straws(83, 120, (4.2, 4.2), 3.5, CYAN, [(0, 0, 1.9), (-2.4, 1.4, 1.3), (2.3, 1.8, 1.4), (1.6, -2.4, 1.3), (-1.8, -2.2, 1.2)])


def gh_shards_b():
    return straws(89, 84, (4.2, 3.4), 2.8, CYAN, [(-1.2, 0.3, 1.7), (1.8, 0.8, 1.3), (0.6, -1.9, 1.2), (-2.9, -1.4, 0.8)])


MODELS = [gh_sister_a, gh_sister_b, gh_sister_c, gh_violet_a, gh_violet_b, gh_cyan_a, gh_cyan_b, gh_cyan_c, gh_shards_a, gh_shards_b]


def export(name, pieces, folder):
    low, high, count = [1e9] * 3, [-1e9] * 3, {}
    for suffix, (ob, material) in pieces.items():
        ob.name = f"{name}_{suffix}" if suffix else name
        k.export(ob, folder / f"{ob.name}.json", {"material": material})
        count[ob.name] = len(ob.data.loop_triangles)
        for v in ob.data.vertices:
            for i in range(3):
                low[i], high[i] = min(low[i], v.co[i]), max(high[i], v.co[i])
    print("TOTAL", name, sum(count.values()), list(count.values()), "size", *(round(q - p, 1) for p, q in zip(low, high)))
    facts = FACTS.get(name, {})
    path = Path(__file__).parents[2] / "world" / "anchors" / "hollow.json"
    book = json.loads(path.read_text()) if path.exists() else {}
    book[name] = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "anchors": facts.get("anchors", {}), "colliders": facts.get("colliders", [])}
    path.write_text(json.dumps(book, indent=1))


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    every = {m.__name__: m for m in MODELS}
    for name in [a for a in arguments[1:] if a[0] != "-"] or list(every):
        k.reset()
        export(name, every[name](), folder)


if __name__ == "__main__":
    main()
