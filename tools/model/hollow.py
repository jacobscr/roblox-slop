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
from mathutils.kdtree import KDTree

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
SLATE, SLATE_EDGE, SLATE_DARK = rgb(86, 87, 92), rgb(140, 140, 142), rgb(54, 54, 60)
COOL = dict(shade=0.62, shade_color=(0.42, 0.42, 0.48), light=0.03, ground=0.0)
CYAN = (rgb(120, 205, 205), rgb(104, 192, 202), rgb(92, 176, 196), rgb(100, 186, 200), rgb(128, 212, 208), rgb(176, 236, 226), rgb(96, 158, 206))  # petrol, times the grey picture: foot, middle ... tip, edge, deep blue
FILM = rgb(112, 236, 226)  # the light in cracks and along edges
VIOLET = (rgb(176, 128, 212), rgb(164, 118, 204), rgb(148, 106, 190), rgb(158, 114, 200), rgb(182, 138, 218), rgb(222, 186, 240), rgb(104, 92, 176))
SHARD = (rgb(20, 40, 46), rgb(22, 48, 54), rgb(24, 54, 62), rgb(28, 62, 70), rgb(38, 80, 86), rgb(74, 140, 138))  # the cover: dull petrol, paler towards the tip
PAINTED = []  # corner points and picture coordinates of every crystal triangle of the model at work
FILM_V = rgb(206, 160, 246)
MOON = V((0.55, -0.5, 0.67)).normalized()
DIP = Matrix.Rotation(math.radians(25), 4, V((1, -1, 0)).normalized())  # lays a level plate onto the beds: it falls towards -x, -y


def prism(rng, r, long, deep, taper, tip, flat=0.86, notches=0):
    """Six-sided crystal along +Z with uneven sides. `tip`: "point" skew point of large and small faces, "chisel" two faces meet in an
    edge, "snap" broken across, "ruin" broken in steps with one side still standing."""
    bm = bmesh.new()
    turn = rng.uniform(0, TAU)
    around = [(turn + (i + rng.uniform(-0.2, 0.2)) * TAU / 6, rng.uniform(0.82, 1.12)) for i in range(6)]
    ring = lambda z, s: [bm.verts.new((math.cos(a) * r * m * s, math.sin(a) * r * m * s * flat, z)) for a, m in around]
    low, high = ring(-deep, 1.0), ring(long * 1.02, taper)
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    for i in range(6):
        bm.faces.new((low[i], low[(i + 1) % 6], high[(i + 1) % 6], high[i]))
    planes = []
    slant = lambda a, e, p: planes.append((V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))), p))
    a0 = rng.uniform(0, TAU)
    if tip in ("snap", "ruin"):
        slant(a0, math.radians(rng.uniform(40, 62)), V((0, 0, long - r * 0.7)))
        slant(a0 + 2.2, math.radians(rng.uniform(28, 46)), V((0, 0, long - r * 0.2)))
        slant(a0 + 4.1, math.radians(rng.uniform(55, 75)), V((0, 0, long - r * 0.35)))
    elif tip == "chisel":
        for a, e in ((a0, 38), (a0 + math.pi, 58), (a0 + 1.5, 74), (a0 + 4.6, 66)):
            slant(a, math.radians(e), V((0, 0, long)))
    else:
        apex = V((rng.uniform(-0.45, 0.45) * r, rng.uniform(-0.45, 0.45) * r, long))
        for i in range(6):
            a = (around[i][0] + around[(i + 1) % 6][0] + (TAU if i == 5 else 0)) / 2
            e = math.radians(rng.uniform(26, 50))
            n = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            planes.append((n, apex + n * r * (rng.uniform(0, 0.05) if i % 2 else rng.uniform(0.15, 0.5))))
    for _ in range(notches):  # a corner has split off along the crystal
        a, z = rng.uniform(0, TAU), rng.uniform(0.35, 0.85) * long
        out = V((math.cos(a), math.sin(a), rng.choice((-1, 1)) * rng.uniform(0.9, 2.2) * r / long))
        planes.append((out.normalized(), V((math.cos(a) * r * 0.74, math.sin(a) * r * 0.74 * flat, z))))
    for n, at in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at, plane_no=n, clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02 * r)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.03, verts=bm.verts, edges=bm.edges)
    return bm


def crystal(core, film, foot, way, long, r, seed, tones=CYAN, cell=None, taper=0.84, tip="point", deep=1.0, notches=0, light=1.0, veins=True):
    """A cloudy crystal. `core`: the painted body, lit by the world: murky heart, growth lines across it, every face in another tone, a worn
    edge. `film`: the little that shines by itself, where cracks run through the murk, and short stretches of an edge near the foot."""
    rng = random.Random(seed)
    bm = prism(rng, r, long, deep, taper, tip, notches=notches)
    for q in bm.faces:
        q.material_index = 0
    if r > 0.35:
        for q in bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_length() > r * 0.25], offset=0.05 * r ** 0.75, segments=1, affect="EDGES", clamp_overlap=True)["faces"]:
            q.material_index = 1
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    group, faces = bm.faces.layers.int.new("side"), list(bm.faces)
    sides = {}
    for i, q in enumerate(faces):
        q[group] = i
        sides[i] = (q.normal.copy(), rng.uniform(0.62, 1.22), q.material_index)
    cell = cell or max(r * 0.55, long / 14)
    cut = lambda co, no: bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no)
    z, lines = 0.0, []
    while z < long and False:  # growth lines are in the picture now (crystal_murk.py)
        z += cell * max(0.25, 1 + 1.1 * pn.noise(V((z / (r * 2.5), seed * 0.37, 0)))) * rng.uniform(0.6, 1.3)
        lines.append(z)
        cut((0, 0, z), (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 1))
    place = Matrix.Translation(foot) @ UP.rotation_difference(V(way).normalized()).to_matrix().to_4x4()
    size, shift = max(r, 0.9), V((seed * 3.7, seed * 1.3, seed * 0.7))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    tile = 6.5 * size  # studs of crystal in one repeat of the picture (tools/paint/crystal_murk.py): clouds, growth lines, cracks
    for q in bm.faces:
        if q.calc_area() < 1e-5 or q.normal.z < -0.9:
            continue
        n, tone, edge = sides.get(q[group], (q.normal, 1, 0))
        across = UP.cross(n).normalized() if abs(n.z) < 0.98 else V((1, 0, 0))
        up = n.cross(across)
        own = (q[group] * 0.37 + seed * 0.13) % 1  # every face shows another part of the inside, the growth lines go round
        tints = []
        for v in q.verts:
            high = min(max(v.co.z / long, 0), 1)
            c = mix(ramp(tones, high), tones[5], 0.30)
            c = mix(c, tones[6], min(max(0.5 + 1.1 * pn.noise(v.co / size * 0.5 + shift), 0), 1) * 0.6)
            c = tuple(x * tone for x in c)
            tints.append(tuple(min(x * 1.35, 1) for x in mix(c, tones[5], 0.7)) if edge else tuple(min(x, 1) for x in c))
        core.face([place @ v.co for v in q.verts], tints)
        corners = [(v.co.dot(across) / tile + own, 1 - ((v.co.dot(up) if abs(n.z) < 0.9 else v.co.dot(up) + long) / tile + seed * 0.21)) for v in q.verts]
        if edge:  # worn edges lie on the shining strip of the picture
            corners = [(0.99, y) for _, y in corners]
        PAINTED.append(([tuple(place @ v.co) for v in q.verts], corners))
    bm.free()


def rooted(rock, at, r, rng, way=(0, 0, 1), count=14, size=1.0):
    """Slate that the crystal broke open: plates stand up around its foot and lean away from it, rubble between them."""
    at = V(at)
    for i in range(count):
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        ring = i % 3
        far = r * (1.02 + 0.42 * ring + rng.uniform(0, 0.25))
        long = r * rng.uniform(0.9, 1.9) * (1.15 - 0.27 * ring) * size
        lean = math.radians((22, 42, 62)[ring] + rng.uniform(-12, 12))
        out = V((math.cos(a), math.sin(a), 0))
        poly = plate(rng, r * rng.uniform(0.5, 1.15) * size, long, 8)
        m = Matrix.Translation(at + out * far + UP * (long * 0.24 * math.cos(lean) - 0.1 * r)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Rotation(-(math.pi / 2 - lean) if False else -lean, 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, "Z")
        rock.drum(poly, -0.05 * r, rng.uniform(0.05, 0.14) * r ** 0.8 + 0.06, worn=0.1 if r > 5 and ring == 0 else 0, matrix=m, tone=rng.uniform(0.75, 1.2))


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

def grown(core=None, film=None, rock=None, reach=3, **more):
    out = {}
    if rock is not None and rock.f:
        out["rock"] = (g.dress(rock.object(), 30, **{**COOL, "reach": reach}), "Slate")
    if core is not None and core.f:
        out["body"] = (flat(solid(core, "Body")), "Glass")
    if film is not None and film.f:
        out["core"] = (flat(solid(film, "Film")), "Neon")
    return {**out, **more}


def sister(seed, long, r, lean, small, tip, tones=CYAN):
    """A giant with daughters at its foot and others grown fast to its sides."""
    core, film, rock = R.Basalt(seed), R.Basalt(seed), stone(seed)
    rng = random.Random(seed)
    axis = V((*lean, 1)).normalized()
    crystal(core, film, V((0, 0, -4)), (*lean, 1), long + 4, r, seed, tones, cell=r * 1.0, taper=0.72, tip=tip, deep=2, notches=4)
    for i, (a, far, high, thick, out, climb) in enumerate(small):
        foot = V((math.cos(a) * r * far, math.sin(a) * r * far * 0.9, -2)) + axis * climb
        crystal(core, film, foot, (lean[0] + math.cos(a) * out, lean[1] + math.sin(a) * out, 1), high + 2, thick, seed + 7 + i, tones, cell=thick * 2, taper=rng.uniform(0.7, 0.9), tip=("point", "snap", "chisel", "ruin")[i % 4], notches=1)
    with slate():
        rooted(rock, (0, 0, -0.5), r * 1.05, rng, count=30, size=0.85)
        for i, (a, far, high, thick, out, climb) in enumerate(small):
            if climb == 0:
                rooted(rock, (math.cos(a) * r * far, math.sin(a) * r * far * 0.9, -0.2), thick * 1.1, rng, count=9)
        for i in range(16):
            a, far = i * 2.4, r * rng.uniform(1.3, 2.3)
            slates(rock, (math.cos(a) * far, math.sin(a) * far, rng.uniform(-0.5, 0.1)), 2, r * rng.uniform(0.2, 0.5), rng, (0.8, 0.8), rise=0.3, tilt=16)
        return grown(core, film, rock, reach=4)


def gh_sister_a():
    FACTS["gh_sister_a"] = {"colliders": [block((0, 0, 30), (17, 15, 68)), block((-9, 4, 10), (9, 9, 24), 20), block((9, 5, 8), (9, 9, 20), -15)]}
    return sister(31, 120, 10.5, (0.0, 0.02), [(0.5, 1.05, 34, 3.6, 0.12, 0), (2.6, 1.1, 46, 4.4, 0.1, 0), (3.9, 1.15, 17, 2.6, 0.26, 0), (5.3, 1.1, 24, 3.0, 0.3, 0), (1.6, 1.25, 20, 2.6, 0.2, 0), (4.6, 1.3, 10, 2.0, 0.5, 0),
                                                (5.9, 0.72, 20, 2.3, 0.34, 27), (3.5, 0.74, 15, 1.9, 0.42, 44), (4.8, 0.7, 11, 1.5, 0.5, 18), (0.3, 0.66, 13, 1.7, 0.4, 62)], "point")


def gh_sister_b():
    FACTS["gh_sister_b"] = {"colliders": [block((4, 0, 22), (15, 12, 50))]}
    return sister(47, 86, 7.4, (0.17, 0.03), [(3.4, 1.1, 26, 3.0, 0.12, 0), (4.4, 1.2, 14, 2.2, 0.3, 0), (1.2, 1.15, 17, 2.3, 0.15, 0), (5.6, 1.15, 11, 1.9, 0.35, 0), (5.0, 0.7, 13, 1.7, 0.45, 22), (3.3, 0.7, 10, 1.3, 0.5, 38)], "ruin")


def gh_sister_c():
    FACTS["gh_sister_c"] = {"colliders": [block((-5, 0, 20), (14, 12, 44))]}
    return sister(53, 74, 6.8, (-0.24, 0.04), [(0.3, 1.1, 28, 2.9, 0.12, 0), (5.4, 1.2, 12, 2.0, 0.3, 0), (2.2, 1.2, 15, 2.1, 0.2, 0), (4.0, 1.15, 9, 1.8, 0.3, 0), (4.5, 0.7, 12, 1.5, 0.45, 20), (6.0, 0.7, 9, 1.2, 0.5, 33)], "chisel")


def cluster(seed, needles, tones, piles):
    """needles: (x, y, lean x, lean y, long, radius). piles: (x, y, z, count, size, spread)"""
    core, film, rock, rng = R.Basalt(seed), R.Basalt(seed), stone(seed), random.Random(seed)
    for i, (x, y, lx, ly, long, r) in enumerate(needles):
        long *= rng.uniform(0.8, 1.15)
        crystal(core, film, V((x, y, -0.6)), (lx + rng.uniform(-0.06, 0.06), ly, 1), long + 0.6, r, seed * 7 + i, tones, cell=max(r * 2, long / 4), taper=rng.uniform(0.62, 0.95), tip=("point", "ruin", "point", "chisel", "snap")[i % 5], notches=int(r > 0.8), veins=r > 0.5)
        if r > 1.2:  # a small one sits on its side
            a, at = rng.uniform(3.4, 6.0), rng.uniform(0.25, 0.5) * long
            crystal(core, film, V((x, y, 0)) + V((lx, ly, 1)).normalized() * at + V((math.cos(a), math.sin(a), 0)) * r * 0.6, (lx + math.cos(a) * 0.5, ly + math.sin(a) * 0.5, 1), long * rng.uniform(0.2, 0.32), r * 0.36, seed * 9 + i, tones, tip="point", veins=False)
    with slate():
        for i, (x, y, lx, ly, long, r) in enumerate(needles):
            if r > 0.45:
                rooted(rock, (x, y, -0.15), r * 1.1, rng, count=6 if r < 1.2 else 8)
        for x, y, z, count, big, spread in piles:
            slates(rock, (x, y, z), count, big, rng, (spread, spread), rise=big * 0.05, tilt=16)
        return grown(core, film, rock, reach=2)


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


def tufts(seed, count, reach, tall, tones):
    """Cover: clumps of crystal needles, each spreads from one crack; long and short, most of them dull, only tips shine."""
    core, film, rock, rng = R.Basalt(seed), R.Basalt(seed), stone(seed), random.Random(seed)
    for i in range(count):
        a, far = i * 2.39996 + rng.uniform(-0.4, 0.4), math.sqrt((i + 0.3) / count)
        x, y = math.cos(a) * far * reach[0], math.sin(a) * far * reach[1]
        big = tall * rng.choice((1.15, 0.8, 0.55, 0.3)) * rng.uniform(0.9, 1.1)
        tilt = V((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
        n = rng.randint(6, 13)
        for j in range(n):
            b, out = j * 2.39996 + i, (j / n) ** 0.7
            long = big * (1.0 - 0.62 * out) * rng.uniform(0.7, 1.12)
            way = tilt + V((math.cos(b), math.sin(b), 0)) * (0.1 + 0.95 * out) + UP
            straw(core, film if j % 3 == 0 and big > tall * 0.5 else None, V((x + math.cos(b) * 0.22 * big * 0.35, y + math.sin(b) * 0.22 * big * 0.35, -0.25)), way, long, (0.07 + 0.034 * big) * rng.uniform(0.6, 1.25), rng, tones)
    with slate():
        for i in range(count // 2):
            a, far = i * 2.39996 * 2, math.sqrt((i + 0.3) / count * 2)
            slates(rock, (math.cos(a) * far * reach[0], math.sin(a) * far * reach[1], -0.15), 2, rng.uniform(0.6, 1.5), rng, (0.5, 0.5), rise=0.1, tilt=20)
        return grown(core, film, rock, reach=1.5)


def straw(b, film, foot, way, long, r, rng, tones):
    """Needle of five uneven sides that runs out into a slanting point."""
    way = V(way).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    a, n = rng.uniform(0, TAU), 5
    ring = [(side * math.cos(a + i * TAU / n) + other * math.sin(a + i * TAU / n)) * r * rng.uniform(0.8, 1.15) for i in range(n)]
    own, neck = rng.uniform(0.45, 1.05), rng.uniform(0.62, 0.82)
    tip = foot + way * long + ring[0] * rng.uniform(-0.6, 0.6)
    for i in range(n):
        u, w = ring[i], ring[(i + 1) % n]
        lit = own * rng.uniform(0.65, 1.3)
        c = [tuple(min(x * lit, 1) for x in ramp(tones, q)) for q in (0.45, 0.75, 1.0)]
        p0, p1, q0, q1 = foot + u, foot + w, foot + way * long * neck + u * 0.8, foot + way * long * neck + w * 0.8
        b.face([p0, p1, q1, q0], [c[0], c[0], c[1], c[1]])
        b.face([q0, q1, tip], [c[1], c[1], c[2]])
        if film is not None:
            k0, k1 = q0.lerp(tip, 0.35) * 1.0, q1.lerp(tip, 0.35)
            up = (u + w).normalized() * 0.02
            film.face([k0 + up, k1 + up, tip + way * 0.03], [ramp(tones, 1.0), ramp(tones, 1.0), FILM])


def gh_shards_a():
    return tufts(83, 17, (4.4, 4.2), 4.1, SHARD)


def gh_shards_b():
    return tufts(89, 12, (4.0, 3.2), 3.2, SHARD)


def needle(b, foot, way, long, r, rng, tones):
    straw(b, None, V(foot), way, long, r, rng, tones)


# Mushrooms --------------------------------------------------------------------------------------------------------

CAP, CAP_TOP, CAP_RIM = rgb(44, 50, 72), rgb(82, 92, 116), rgb(104, 128, 140)
GILL = (rgb(66, 150, 138), rgb(132, 214, 190), rgb(70, 142, 138))
STALK = (rgb(46, 60, 80), rgb(72, 98, 112), rgb(96, 132, 138))


def grid(b, rows, tones, close=True, flip=False):
    """Skin through rings of points."""
    n = len(rows[0])
    for i in range(len(rows) - 1):
        for j in range(n if close else n - 1):
            o = (j + 1) % n
            quad, tone = [rows[i][j], rows[i][o], rows[i + 1][o], rows[i + 1][j]], [tones[i][j], tones[i][o], tones[i + 1][o], tones[i + 1][j]]
            b.face(quad[::-1] if flip else quad, tone[::-1] if flip else tone)


def mushroom(cap, gills, stalk, foot, high, wide, thick, seed, lean=(0, 0), sides=28, folds=44, bite=None, collar=True):
    """Dark cap with a rolled, uneven rim; below it real folds that shine softly; a ribbed stalk with a wide foot."""
    rng = random.Random(seed)
    foot = V(foot)
    head = foot + V((lean[0] * high, lean[1] * high, high))
    tip = Matrix.Rotation(rng.uniform(0.04, 0.12), 4, V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized())
    waves = [(rng.randint(2, 3), 0.07, rng.uniform(0, TAU)), (rng.randint(4, 6), 0.045, rng.uniform(0, TAU)), (9, 0.015, rng.uniform(0, TAU))]
    edge = lambda a: wide * (1 + sum(m * math.sin(n * a + s) for n, m, s in waves) - (0.16 * max(0, 1 - abs((a - bite + math.pi) % TAU - math.pi) / 0.22) if bite is not None else 0))
    droop = lambda a: wide * 0.05 * math.sin(2 * a + seed) + wide * 0.03 * math.sin(5 * a + seed * 2)
    def at(a, share, z):
        r = edge(a) * share if share > 0.35 else wide * share
        return head + tip @ V((math.cos(a) * r, math.sin(a) * r, z + droop(a) * share ** 2))
    high_cap = wide * 0.34
    profile = [(0.0, 1.0), (0.16, 0.99), (0.34, 0.9), (0.54, 0.7), (0.74, 0.43), (0.9, 0.17), (0.985, 0.0), (1.0, -0.1), (0.965, -0.17), (0.9, -0.15)]
    if wide < 9:
        profile = [profile[i] for i in ((0, 2, 3, 5, 6, 8, 9) if wide > 2.5 else (0, 3, 5, 7, 9))]
    angles = [j * TAU / sides for j in range(sides)]
    rows, tones = [], []
    for share, z in profile:
        row, tone = [], []
        for a in angles:
            lump = pn.noise(V((math.cos(a) * share * 2.6 + seed, math.sin(a) * share * 2.6, share))) * 0.16 * (1 - share * 0.5)
            p = at(a, share, (z + lump) * high_cap)
            row.append(p)
            c = mix(CAP, CAP_TOP, min(max(0.25 + 1.5 * lump / 0.16 * 0.4 + 0.25 * (1 - share), 0), 1))
            spot = pn.noise(V((math.cos(a) * share * 7 + seed * 3, math.sin(a) * share * 7, 5)))
            c = mix(c, CAP_RIM, 0.5 * min(max(spot * 3 - 0.7, 0), 1) * (share > 0.2))
            tone.append(mix(c, CAP_RIM, 0.55) if share > 0.95 else c)
        rows.append(row)
        tones.append(tone)
    grid(cap, rows, tones, flip=True)
    # folds: every second one is short
    deep, inner = high_cap * 0.2, thick * 0.9 / wide
    n = folds * 2
    shares = (0.9, 0.62, 0.36, inner)
    rows, tones = [], []
    for i, share in enumerate(shares):
        row, tone = [], []
        for j in range(n):
            a = j * TAU / n
            low = j % 2 == 0 and (j % 4 == 0 or i < 2)
            z = -0.15 * high_cap + (0.1 + 0.24 * (1 - share)) * high_cap - (deep * (1.0 - 0.45 * abs(share - 0.6)) if low else 0)
            row.append(at(a, share, z))
            c = ramp(GILL, 1 - share)
            tone.append(tuple(x * (1.0 if low else 0.45) for x in c))
        rows.append(row)
        tones.append(tone)
    grid(gills, rows, tones, flip=True)
    # stalk
    top = head + tip @ V((0, 0, 0.3 * high_cap))
    bend = V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * high * 0.05
    rows, tones, ribs, ring = [], [], rng.randint(7, 9), 18 if wide > 9 else (12 if wide > 2.5 else 6)
    for t, r in ((-0.06, 2.1), (0.0, 1.75), (0.05, 1.3), (0.14, 1.05), (0.32, 0.92), (0.55, 0.86), (0.78, 0.86), (0.93, 1.02), (1.0, 1.3)):
        middle = foot.lerp(top, t) + bend * math.sin(min(max(t, 0), 1) * math.pi)
        row, tone = [], []
        for j in range(ring):
            a = j * TAU / ring
            rib = 1 + 0.07 * math.sin(ribs * a + t * 3) + (0.12 * math.sin(4 * a + seed) if t < 0.06 else 0)
            row.append(middle + V((math.cos(a), math.sin(a), 0)) * thick * r * rib)
            tone.append(mix(ramp(STALK, max(t, 0)), GILL[1], 0.35 * max(t - 0.75, 0) * 4 * 0.6) if rib > 1 else tuple(x * 0.82 for x in ramp(STALK, max(t, 0))))
        rows.append(row)
        tones.append(tone)
    grid(stalk, rows, tones)
    if collar:  # remains of the skin that once closed the cap
        rows, tones = [], []
        for share, drop in ((0.85, 0.0), (1.22, -0.22), (1.36, -0.75)):
            row, tone = [], []
            for j in range(20):
                a = j * TAU / 20
                middle = foot.lerp(top, 0.74) + bend * math.sin(0.74 * math.pi)
                row.append(middle + V((math.cos(a) * thick * share, math.sin(a) * thick * share, (drop + 0.1 * math.sin(a * 5 + seed) * share - (0.3 * (j % 3 == 0) + 0.25 * math.sin(a * 2 + seed) if share > 1.3 else 0)) * thick)))
                tone.append(mix(STALK[1], CAP, 0.5 if share > 1.3 else 0.2))
            rows.append(row)
            tones.append(tone)
        grid(stalk, rows, tones, flip=True)
        grid(stalk, [[p - UP * 0.06 * thick for p in row] for row in rows], [[tuple(x * 0.6 for x in c) for c in row] for row in tones])


def smooth_skin(b, name, angle=50, reach=4, **light):
    ob = solid(b, name)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bm.to_mesh(ob.data)
    bm.free()
    return g.dress(ob, angle, **{**COOL, "reach": reach, **light})


def caps(seed, rows, **more):
    cap, gills, stalk = R.Basalt(seed), R.Basalt(seed), R.Basalt(seed)
    for i, (x, y, high, wide, thick, lx, ly) in enumerate(rows):
        big = wide > 9
        mushroom(cap, gills, stalk, (x, y, 0), high, wide, thick, seed + i * 3, (lx, ly), sides=36 if big else (18 if wide > 2.5 else 10), folds=48 if big else (18 if wide > 2.5 else 6), bite=rows and 1.1 if i == 0 else None, collar=wide > 2.5)
    cap.v += [p for p in stalk.v]
    at = len(cap.v) - len(stalk.v)
    cap.c += stalk.c
    cap.f += [tuple(i + at for i in q) for q in stalk.f]
    return {"": (smooth_skin(cap, "Cap"), "SmoothPlastic"), "gills": (flat(solid(gills, "Gills")), "Neon")}


def gh_cap_a():
    """One walks under it: 34 high, its roof 30 wide."""
    FACTS["gh_cap_a"] = {"colliders": [block((0.4, 0, 15), (5.4, 5.4, 34)), {**block((0.9, 0, 35), (20, 20, 4)), "walk": True}]}
    return caps(101, [(0, 0, 32, 15.5, 2.6, 0.03, -0.02), (-7, -3.5, 13, 6.2, 1.15, -0.08, -0.05), (5.5, -5, 7.5, 3.9, 0.75, 0.12, -0.12)])


def gh_cap_b():
    FACTS["gh_cap_b"] = {"colliders": [block((0, 0, 8), (3, 3, 18))]}
    return caps(113, [(0, 0, 17, 8.2, 1.4, -0.04, -0.03), (3.6, -1.5, 9, 4.4, 0.8, 0.14, -0.05), (-2.6, -2.4, 5, 2.7, 0.55, -0.15, -0.15)])


def gh_cap_c():
    return caps(127, [(0, 0, 6.5, 3.2, 0.6, 0.05, 0), (1.9, -0.8, 4, 2.1, 0.42, 0.15, -0.1), (-1.5, -0.9, 3, 1.7, 0.36, -0.15, -0.1), (0.5, -1.9, 1.7, 1.0, 0.25, 0.05, -0.2)])


def gh_cap_d():
    return caps(131, [(0, 0, 2.2, 1.15, 0.24, 0.06, 0), (0.8, -0.3, 1.5, 0.8, 0.18, 0.15, -0.1), (-0.6, -0.4, 1.2, 0.7, 0.16, -0.15, -0.1), (0.2, -0.8, 0.8, 0.5, 0.13, 0, -0.2), (-0.3, 0.7, 1.0, 0.6, 0.14, 0, 0.1)])


# Plants -----------------------------------------------------------------------------------------------------------

FERN = (rgb(30, 58, 78), rgb(46, 98, 116), rgb(78, 146, 150), rgb(132, 196, 184))


def gh_fern_a(seed=141, fronds=13, long=4.6):
    """Hip-high blue fern in a bowl; the youngest are still rolled up."""
    s = f.Skin(seed)
    rng = s.rng
    for i in range(fronds):
        a = i * 2.39996 + rng.uniform(-0.2, 0.2)
        size = long * rng.uniform(0.75, 1.1)
        out, rise = (0.35 + 0.5 * (i / fronds)), 1.0
        way = f.polar(a)
        path = []
        for j in range(9):
            t = j / 8
            path.append(way * (0.15 + size * out * t) + UP * (size * (0.95 * t - (0.25 + 0.55 * i / fronds) * t * t) * rise) + way.cross(UP) * 0.25 * math.sin(t * 2 + i))
        s.stick([(p, 0.085 * (1 - 0.7 * j / 8)) for j, p in enumerate(path)], [FERN[0], FERN[1]])
        for j in range(15):
            t = 0.16 + 0.82 * j / 14
            q = min(t * 8, 7.999)
            p = path[int(q)].lerp(path[int(q) + 1], q % 1)
            ahead = (path[int(q) + 1] - path[int(q)]).normalized()
            side = ahead.cross(UP).normalized()
            n = side.cross(ahead)
            width = size * 0.27 * math.sin(math.pi * (0.16 + 0.84 * t) ** 0.8) + 0.1
            for d in (-1, 1):
                s.leaf(p, side * d * 0.95 + ahead * 0.5 - UP * 0.08, n, width, 0.42, mix(FERN[0], FERN[1], t), mix(FERN[2], FERN[3], t * rng.uniform(0.4, 1.0)), V((0, 0, -1)), droop=0.16)
    for i in range(3):
        a = i * 2.1 + 0.5
        foot = f.polar(a) * 0.2
        path = [foot + UP * 2.1 * t for t in (0, 0.35, 0.7)] + [foot + UP * 2.1 + f.polar(a) * 0.32 * math.sin(q) + UP * 0.32 * (math.cos(q)) for q in (0, 1.1, 2.2, 3.4)]
        s.stick([(p, 0.09 - 0.007 * j) for j, p in enumerate(path)], [FERN[1], FERN[3]], sides=4)
    return {"leaves": (s.object("Fern"), "Grass")}


def gh_fern_b():
    return gh_fern_a(149, 9, 3.3)


def gh_moss():
    """Curtain that hangs from an edge; origin = its root. Threads of uneven length, dew at a few tips."""
    s, low = f.Skin(157), f.SUNK
    f.SUNK = -40
    rng, drops = s.rng, R.Basalt(1)
    for i in range(34):
        x = (i / 33 - 0.5) * 6.4 + rng.uniform(-0.15, 0.15)
        long = (2.2 + 5.4 * max(pn.noise(V((x * 0.55, 3.3, 0))) + 0.45, 0.05)) * rng.uniform(0.6, 1.15)
        root = V((x, rng.uniform(-0.1, 0.5), rng.uniform(0, 0.3)))
        out = rng.uniform(0.2, 0.7)
        path = [root, root + V((0, -out, -0.15))] + [root + V((0.12 * math.sin(i + t * 4), -out - 0.1 * t, -long * t)) for t in (0.3, 0.6, 1.0)]
        s.strip(path, (1, 0.2 * math.sin(i), 0), rng.uniform(0.22, 0.42), [FERN[1], FERN[0], FERN[1], FERN[2]], V((0, -1, 0.3)).normalized())
        if i % 5 == 2:
            p = path[-1]
            for q in range(4):
                a, o = q * TAU / 4, (q + 1) * TAU / 4
                u, v = V((math.cos(a) * 0.09, math.sin(a) * 0.09, 0)), V((math.cos(o) * 0.09, math.sin(o) * 0.09, 0))
                drops.face([p + u, p + v, p + UP * 0.2], [CYAN[1]] * 3)
                drops.face([p + v, p + u, p - UP * 0.16], [CYAN[0]] * 3)
    ob = s.object("Moss")
    f.SUNK = low
    return {"leaves": (ob, "Grass"), "core": (flat(solid(drops, "Dew")), "Neon")}


def gh_reed():
    """Stalks at the water with soft lights at the tip: Pool Edge."""
    s, tips = f.Skin(163), R.Basalt(1)
    rng = s.rng
    for i in range(46):
        a, far = rng.uniform(0, TAU), 2.6 * math.sqrt(rng.random())
        foot = V((math.cos(a) * far, math.sin(a) * far * 0.7, -0.5))
        high = rng.uniform(2.6, 5.4) * (1.1 - far * 0.12)
        lean = V((math.cos(a), math.sin(a), 0)) * rng.uniform(0.1, 0.9)
        path = [foot, foot + lean * 0.3 + UP * high * 0.45, foot + lean + UP * high]
        if i % 3:
            s.strip([foot, path[1], path[1].lerp(path[2], 0.5), path[2] + lean * 0.6], (-math.sin(a), math.cos(a), 0), 0.24, [FERN[0], FERN[1], FERN[2]], V((math.cos(a), math.sin(a), 0.4)).normalized())
        else:
            s.stick([(path[0], 0.07), (path[1], 0.06), (path[2], 0.04)], [FERN[0], FERN[1], FERN[2]])
            needle(tips, path[2] - UP * 0.15, lean * 0.3 + UP, 0.75, 0.1, rng, (SHARD[1], CYAN[0], CYAN[1]))
    return {"leaves": (s.object("Reed"), "Grass"), "core": (flat(solid(tips, "Tips")), "Neon")}


# Slate ------------------------------------------------------------------------------------------------------------

def ragged(rng, long, deep, bite=0.16, points=7):
    """Plan of a long plate: its front (-y) is broken into teeth, the back is straight and hidden."""
    front = []
    for i in range(points):
        x = -long / 2 + long * i / (points - 1) + (rng.uniform(-0.3, 0.3) * long / points if 0 < i < points - 1 else 0)
        front.append((x, -deep / 2 + rng.uniform(-bite, bite) * deep + (0.25 * deep * rng.random() if i in (0, points - 1) else 0)))
    return np.array(front + [(long / 2 * rng.uniform(0.86, 1.0), deep / 2), (-long / 2 * rng.uniform(0.86, 1.0), deep / 2)])


def beds(seed, wide, deep, high, loose=8, top=0.5, over=0.0, thin=(0.22, 0.7), tone=1.0, face=0.0):
    """Slate: long thin plates in bundles, all in one dip, their broken fronts stand out unevenly. `over`: the upper ones reach further out.
    `face`: degrees the broken front is turned (0 looks north, 180 south, -90 east, 90 west); the dip stays the same for all."""
    spin = Matrix.Rotation(math.radians(face), 4, "Z")
    fall = spin.to_3x3().transposed() @ V((math.tan(math.radians(25)) * 0.7071, math.tan(math.radians(25)) * 0.7071, 0))
    b, rng = stone(seed), random.Random(seed)
    turn = math.atan2(1, 1)  # the strike of the beds, as the axis of DIP
    with slate():
        level, bundle, shift, dark = -0.35 * wide, 0, 0.0, 1.0
        while level < high + 0.2 * wide and len(b.f) < 9000:
            if bundle <= 0:
                bundle, shift, dark = rng.randint(3, 8), rng.uniform(-0.13, 0.13) * deep, rng.uniform(0.68, 1.18)
                thickness = rng.choice((thin[0], thin[1], thin[1] * 1.25))
            bundle -= 1
            d = thickness * rng.uniform(0.7, 1.4)
            x = -wide / 2 + rng.uniform(-0.2, 0.1) * wide
            while x < wide / 2:
                long = wide * rng.uniform(0.35, 0.95)
                middle = x + long / 2
                ground = level + fall.x * middle  # height of this plate where it stands
                t = ground / high
                limit = 1 - 0.5 * abs(middle / wide) ** 1.5 * 2 + 0.16 * math.sin(middle * 0.5 + seed)
                if -0.25 < t < limit:
                    out = shift + rng.uniform(-0.08, 0.08) * deep - over * deep * max(t, 0) + top * deep * max(t - 0.55, 0)
                    poly = ragged(rng, long, deep, points=5 if high > 20 else 7)
                    m = Matrix.Translation(spin @ V((middle, out, ground))) @ DIP @ spin @ Matrix.Rotation(rng.uniform(-0.1, 0.1), 4, "Z")
                    b.drum(poly, 0, d * 1.15, worn=min(0.06, d * 0.2), matrix=m, tone=tone * dark * rng.uniform(0.88, 1.12), hidden=-99)
                x += long * rng.uniform(0.8, 1.05)
            level += d
        if high > 20:  # a wall piece stands in the rock: nobody sees the backs
            back = spin.to_3x3() @ V((0, 1, 0))
            n = lambda f: (V(b.v[f[1]]) - V(b.v[f[0]])).cross(V(b.v[f[2]]) - V(b.v[f[0]])).normalized()
            b.f = [f for f in b.f if n(f).dot(back) < 0.55]
        for _ in range(loose):
            slates(b, spin @ V((rng.uniform(-wide / 2, wide / 2), -deep / 2 - rng.uniform(0.3, 0.3 * deep + 1.5), rng.uniform(-0.3, 0.1))), rng.randint(1, 3), rng.uniform(0.9, 3.0), rng, (1.0, 0.6), rise=0.15, tilt=14)
        return {"rock": (g.dress(b.object(), 30, **{**COOL, "reach": 3}), "Slate")}


def cliff(seed, wide, deep, high, over=0.0, face=0.0, thick=(2.6, 7.5), plates=0.3, top=True):
    """Slate as it breaks in a cliff: closed blocks of very unlike height and length with smooth slanting fronts, and only on the ledges
    between them, where the rock splits, a few thin plates that stick out. Same dip and same `face` as `beds`."""
    spin = Matrix.Rotation(math.radians(face), 4, "Z")
    fall = spin.to_3x3().transposed() @ V((math.tan(math.radians(25)) * 0.7071, math.tan(math.radians(25)) * 0.7071, 0))
    b, rng = stone(seed), random.Random(seed)
    def lay(x0, x1, level, d, out, tone, points, planes=(), worn=0.1):
        """One stone between x0 and x1; `level` is the height of the bed in the middle of the piece."""
        middle, long = (x0 + x1) / 2, x1 - x0
        here = level + fall.x * middle
        m = Matrix.Translation(spin @ V((middle, out - over * deep * min(max(here / high, 0), 1), here))) @ DIP @ spin
        b.drum(ragged(rng, long, deep, 0.05 if points < 6 else 0.13, points), 0, d, planes, worn=min(worn, d * 0.2), matrix=m, tone=tone, hidden=-99)
    ends = lambda level, x: -0.3 * high < level + fall.x * x < high * (1 - 0.55 * abs(x / wide * 2) ** 2.2 * 0.5)
    with slate():
        level, side = -0.35 * wide, 1
        while level < high + 0.22 * wide:
            d = rng.uniform(*thick) * (rng.uniform(1.0, 1.35) if rng.random() < 0.3 else rng.uniform(0.6, 1.0))
            split = rng.random() < plates
            if split:
                d *= 0.45
            tone = rng.uniform(0.74, 1.14)
            x = -wide / 2 - rng.uniform(0, 0.12) * wide
            while x < wide / 2:
                long = wide * (rng.uniform(0.55, 0.95) if rng.random() < 0.4 else rng.uniform(0.22, 0.45))
                end = min(x + long, wide / 2 * rng.uniform(0.94, 1.08))
                if end - x < 0.1 * wide:
                    break
                if ends(level, (x + end) / 2):
                    out = rng.uniform(-0.16, 0.16) * deep
                    if split:
                        at = 0.0
                        while at < d:
                            one = rng.uniform(0.28, 0.9)
                            lay(x + rng.uniform(-0.05, 0.1) * long, end - rng.uniform(-0.05, 0.1) * long, level + at, one, out + rng.uniform(-0.16, 0.05) * deep, tone * rng.uniform(0.88, 1.12), 6, worn=0.05)
                            at += one
                    else:
                        planes = []
                        lean = rng.uniform(-0.28, 0.3)  # the whole front is one smooth break
                        planes.append((V((rng.uniform(-0.22, 0.22), -1, lean)).normalized(), V((0, -deep * rng.uniform(0.34, 0.46), d / 2))))
                        if rng.random() < 0.55:  # a corner came off
                            s = rng.choice((-1, 1))
                            planes.append((V((s * rng.uniform(0.5, 1), -rng.uniform(0.5, 1), rng.uniform(-0.3, 0.7))).normalized(), V((s * (end - x) * 0.34, -deep * 0.3, d * 0.5))))
                        lay(x, end, level, d * 1.03, out, tone * rng.uniform(0.9, 1.1), 4, planes, 0.13)
                        if rng.random() < 0.35:  # thin plates left on the ledge
                            lay(x + 0.1 * long, end - rng.uniform(0.1, 0.4) * long, level + d, rng.uniform(0.3, 0.6), out - rng.uniform(0.02, 0.14) * deep, tone * 1.1, 6, worn=0.05)
                x = end + rng.uniform(-0.02, 0.01) * wide
            level += d
        if top and high > 20:  # it stands in the rock: nobody sees the back
            back = spin.to_3x3() @ V((0, 1, 0))
            n = lambda f: (V(b.v[f[1]]) - V(b.v[f[0]])).cross(V(b.v[f[2]]) - V(b.v[f[0]])).normalized()
            b.f = [f for f in b.f if n(f).dot(back) < 0.55]
        return {"rock": (g.dress(b.object(), 30, **{**COOL, "reach": 3}), "Slate")}


def gh_slate_a():
    return cliff(171, 18, 9, 8, thick=(1.2, 3.4), plates=0.35)


def gh_slate_b():
    return cliff(173, 9, 5.5, 3.4, thick=(0.7, 1.7), plates=0.4)


def gh_slate_wall_s():
    """Broken faces for the walls of the geode, some 34 wide and 30 high, leaning out over one's head; one for each side of the bowl."""
    return cliff(179, 30, 13, 30, 0.7, 180)


def gh_slate_wall_e():
    return cliff(181, 30, 13, 30, 0.7, -90)


def gh_slate_wall_w():
    return cliff(187, 30, 13, 30, 0.7, 90)


def gh_slate_wall_n():
    return cliff(191, 30, 13, 30, 0.7, 0)


def gh_slate_scree():
    """Slate Scree: a field of loose plates to hide between, knee to chest high."""
    b, rng = stone(181), random.Random(181)
    with slate():
        for i in range(44):
            a, far = i * 2.4, 5.4 * math.sqrt(i / 44)
            size = rng.uniform(0.8, 2.6) * (1.15 - far / 10)
            stand = i % 4 == 0
            m = Matrix.Translation((math.cos(a) * far, math.sin(a) * far * 0.85, rng.uniform(-0.3, 0.2))) @ (Matrix.Rotation(rng.uniform(0.75, 1.15), 4, V((1, -0.4, 0)).normalized()) if stand else DIP) @ Matrix.Rotation(rng.uniform(-0.2, 0.2), 4, "X") @ Matrix.Rotation(rng.uniform(0, TAU), 4, "Z")
            b.drum(plate(rng, size * 1.4, size), -0.1, size * rng.uniform(0.12, 0.22), worn=0.05, matrix=m, tone=rng.uniform(0.8, 1.2))
        return {"rock": (g.dress(b.object(), 30, **{**COOL, "reach": 2}), "Slate")}


# Camp -------------------------------------------------------------------------------------------------------------

LINEN, LINEN_WARM, ORANGE = rgb(206, 196, 176), rgb(255, 206, 140), rgb(214, 112, 48)


def camp_done(parts, lamps=(), reach=1.6):
    """Kit style: white and grey plates, orange for warnings; what shines goes to `_lamp`."""
    import outpost as o
    out = {{"glow": "lamp", "metal": "metal", "wood": "wood", "fabric": "fabric", "stone": "rock"}[s]: (ob, o.ROBLOX[s]) for s, ob in o.done(o.mat(o.GLOW, list(lamps)) + parts, reach=reach).items()}
    return out


def gh_tent():
    """Ridge tent on a slate floor, 9 wide, 11 long, 8 high, open in front; a lamp hangs inside and its cloth glows at the seams."""
    import outpost as o
    rng = random.Random(191)
    C, parts, wood, cloths = o.C, [], [], []
    w, h, l = 4.6, 7.6, 5.4
    for y in (-l, l):  # crossed poles
        for s in (-1, 1):
            wood.append(o.rod((s * (w + 0.3), y, -0.6), (-s * 0.75, y, h + 1.1), 0.16, o.tint(C["wood"], rng, 0.1), 7))
        cloths.append(k.tube([(0.35 * math.cos(q), y + 0.1 * q - 0.2, h + 0.1 + 0.35 * math.sin(q), 0.07) for q in np.linspace(0, TAU * 1.5, 12)], C["rope"], sides=4, steps=1))
    wood.append(o.rod((0, -l - 1.0, h), (0, l + 0.6, h), 0.15, C["wood"], 7))
    for s in (-1, 1):
        rows = []
        for i in range(8):
            t = i / 7
            rows.append([(s * (0.1 + (w + 0.55) * t) , -l - 0.3 + (2 * l + 0.6) * j / 8, h + 0.14 - h * 0.97 * t - 0.35 * math.sin(math.pi * t) * (1 + 0.35 * math.sin(j / 8 * TAU * 2)) ) for j in range(9)])
        def tone(a, b):
            seam = abs((b * 8) % 2 - 1) > 0.95
            c = mix(LINEN_WARM, LINEN, 0.35 + 0.65 * abs(a - 0.35))
            return mix(mix(c, C["metal_dark"], 0.3 * max(a - 0.8, 0) * 5), ORANGE, 0.0) if not seam else mix(c, C["bark"], 0.35)
        cloths.append(o.cloth(rows if s < 0 else rows[::-1], 0.09, LINEN, tone if s < 0 else lambda a, b: tone(1 - a, b)))
        for y in (-l, 0, l):  # guy ropes
            a, e = V((s * (w + 0.2), y, 0.9)), V((s * (w + 2.0), y * 1.08, 0.1))
            cloths.append(k.tube([(*a, 0.045), (*e, 0.045)], C["rope"], sides=4, steps=1))
            parts.append(o.rod(e - UP * 0.5, e + V((s * 0.12, 0, 0.35)), 0.09, ORANGE, 5))
    back = [[(x * (1 - z / h) * (w + 0.2), l - 0.05, z) for x in (-1, -0.5, 0, 0.5, 1)] for z in (0, h * 0.4, h * 0.75, h * 0.985)]
    cloths.append(o.cloth(back, 0.08, LINEN, lambda a, b: mix(LINEN_WARM, LINEN, 0.3 + 0.7 * abs(a - 0.4))))
    for s in (-1, 1):  # flaps tied back
        rows = [[(s * (0.15 + (w + 0.15) * t), -l + 0.05 - 0.35 * q * math.sin(math.pi * t), h * (1 - t) * 0.98) if q < 0.5 else (s * (0.15 + (w + 0.15) * t - 1.25 * math.sin(math.pi * min(t * 1.1, 1)) * q), -l - 0.25 * math.sin(t * 9), h * (1 - t) * 0.98) for q in (0, 0.5, 1)] for t in np.linspace(0, 1, 7)]
        cloths.append(o.cloth(rows, 0.08, LINEN, lambda a, b: mix(LINEN, LINEN_WARM, 0.35 * (1 - b))))
    for i in range(7):  # floor of planks on slate feet
        wood.append(o.box((-3.9 + i * 1.3, 0, 0.22), (1.22, 2 * l - 0.3, 0.2), o.tint(C["wood"], rng, 0.12), bevel=0.03))
    parts += [o.box((x, 2.6, 0.95), (2.6, 4.6, 0.5), C["metal"], edge=True) for x in (-2.3,)]
    cloths.append(o.box((-2.3, 2.5, 1.4), (2.3, 4.3, 0.45), rgb(70, 96, 128), bevel=0.15))
    cloths.append(o.box((-2.3, 4.0, 1.75), (1.8, 1.0, 0.45), LINEN, bevel=0.15))
    parts += [o.box((2.4, 3.4, 1.15), (2.2, 2.2, 1.7), C["metal"], edge=True), o.box((2.4, 3.4, 2.05), (2.3, 2.3, 0.15), ORANGE, bevel=0.03)]
    parts += [o.rod((0, -1.0, h), (0, -1.0, 6.35), 0.04, C["metal_dark"], 4), o.lathe([(0.1, 6.4), (0.4, 6.3), (0.42, 6.2)], C["metal_dark"], 8), o.lathe([(0.34, 5.35), (0.42, 5.3), (0.3, 5.2), (0.02, 5.2)], C["metal_dark"], 8)]
    for ob in parts[-2:]:
        ob.data.transform(Matrix.Translation((0, -1.0, 0)))
    lamp = o.lathe([(0.02, 5.34), (0.3, 5.4), (0.36, 5.8), (0.3, 6.2), (0.02, 6.24)], rgb(255, 214, 150), 8)
    lamp.data.transform(Matrix.Translation((0, -1.0, 0)))
    FACTS["gh_tent"] = {"colliders": [{**block((3.0, 0, 3.9), (0.6, 11, 9.0)), "turn": [0, 0, 31]}, {**block((-3.0, 0, 3.9), (0.6, 11, 9.0)), "turn": [0, 0, -31]}, block((0, 5.4, 3), (8, 0.5, 6)), {**block((0, 0, 0.1), (9.2, 10.6, 0.5)), "walk": True}, block((-2.3, 2.6, 1), (2.6, 4.6, 1.4)), block((2.4, 3.4, 1.2), (2.3, 2.3, 2))]}
    return camp_done(parts + o.mat(o.WOOD, wood) + o.mat(o.FABRIC, cloths), [lamp])


def gh_lamp():
    """Lantern post 8 high, kit style: slate foot, grey pole with an orange clamp, the lantern hangs over the way from an arm (-Y)."""
    import outpost as o
    C, rng = o.C, random.Random(197)
    stones = [o.box((math.cos(a) * 0.55, math.sin(a) * 0.5, 0.1 + 0.28 * i % 0.5), (1.1, 0.8, 0.3), mix(SLATE, SLATE_EDGE, rng.random() * 0.5), (rng.uniform(-6, 6), rng.uniform(-6, 6), math.degrees(a)), bevel=0.04, crook=0.1, seed=i) for i, a in enumerate((0.3, 1.5, 2.8, 4.0, 5.2))]
    parts = [o.rod((0, 0, -1), (0, 0, 4.2), 0.17, C["metal"], 8), o.rod((0, 0, 4.0), (0, 0, 8.2), 0.13, C["steel"], 8), o.lathe([(0.17, 3.8), (0.27, 3.85), (0.27, 4.4), (0.14, 4.45)], ORANGE, 8), o.rod((0, 0.5, 7.75), (0, -1.9, 7.95), 0.09, C["steel"], 6), o.rod((0, 0, 6.7), (0, -1.05, 7.82), 0.06, C["steel"], 5), o.lathe([(0.02, 8.3), (0.18, 8.2), (0.18, 8.05)], ORANGE, 8)]
    lantern = [o.rod((0, 0, 7.9), (0, 0, 7.45), 0.035, C["metal_dark"], 4), o.lathe([(0.03, 7.5), (0.22, 7.42), (0.5, 7.2), (0.52, 7.1), (0.3, 7.1)], C["metal_dark"], 8), o.lathe([(0.3, 6.15), (0.46, 6.12), (0.42, 5.98), (0.02, 5.94)], C["metal_dark"], 8)] + [o.rod((math.cos(a) * 0.41, math.sin(a) * 0.41, 6.1), (math.cos(a) * 0.41, math.sin(a) * 0.41, 7.15), 0.035, C["metal_dark"], 4) for a in (0.4, 1.97, 3.54, 5.11)]
    lamp = o.lathe([(0.02, 6.14), (0.3, 6.18), (0.35, 6.6), (0.3, 7.05), (0.02, 7.1)], rgb(255, 214, 150), 8)
    for ob in lantern + [lamp]:
        ob.data.transform(Matrix.Translation((0, -1.7, 0)))
    FACTS["gh_lamp"] = {"colliders": [block((0, 0, 4), (0.6, 0.6, 9))]}
    return camp_done(parts + lantern + o.mat(o.STONE, stones), [lamp])


def gh_grinder():
    """Crystal grinder's bench: a slate wheel in a steel frame with a crank, water tin above it, cut crystals in a tray."""
    import outpost as o
    C, rng = o.C, random.Random(199)
    parts, core = [], R.Basalt(199)
    for x in (-2.6, 2.6):
        for y in (-1.1, 1.1):
            parts.append(o.beam((x, y * 1.15, 0), (x * 0.96, y, 3.0), 0.24, C["steel"], bevel=0.03))
        parts.append(o.beam((x, -1.2, 0.6), (x, 1.2, 0.6), 0.16, C["steel"], bevel=0.02))
    wood = [o.box((0, -0.95 + i * 0.64, 3.12), (6.4, 0.6, 0.22), o.tint(C["wood"], rng, 0.1), bevel=0.03) for i in range(4) ]
    wheel = o.lathe([(0.1, -0.24), (1.25, -0.24), (1.32, -0.15), (1.32, 0.15), (1.25, 0.24), (0.1, 0.24)], SLATE_EDGE, 20)
    stones = o.put([wheel], (-1.4, 0, 4.5), pitch=90)
    for y in (-0.45, 0.45):
        parts += [o.beam((-2.2, y, 3.2), (-1.4, y, 4.6), 0.16, C["metal"], bevel=0.02), o.beam((-0.6, y, 3.2), (-1.4, y, 4.6), 0.16, C["metal"], bevel=0.02)]
    parts += [o.rod((-1.4, -0.9, 4.5), (-1.4, 0.7, 4.5), 0.1, C["metal_dark"], 7), o.beam((-1.4, -0.9, 4.5), (-0.75, -0.9, 4.95), 0.13, ORANGE, bevel=0.02), o.rod((-0.75, -0.9, 4.95), (-0.75, -1.5, 4.95), 0.1, C["wood"], 6)]
    parts += [o.beam((-2.3, 0.8, 3.2), (-2.3, 0.8, 6.9), 0.14, C["steel"], bevel=0.02), o.beam((-2.3, 0.8, 6.8), (-1.4, 0.1, 6.8), 0.12, C["steel"], bevel=0.02), *o.put([o.lathe([(0.02, 6.1), (0.1, 6.15), (0.42, 6.5), (0.45, 7.1), (0.4, 7.1), (0.3, 6.6)], C["metal"], 10)], (-1.4, 0.1, 0)), o.rod((-1.4, 0.1, 6.15), (-1.4, 0.1, 5.95), 0.04, C["metal_dark"], 4)]
    parts += [o.box((1.5, 0, 3.3), (2.4, 1.7, 0.1), C["metal_dark"], bevel=0)] + [o.box((1.5, s * 0.85, 3.42), (2.5, 0.09, 0.34), C["metal"], bevel=0.02) for s in (-1, 1)] + [o.box((1.5 + s * 1.22, 0, 3.42), (0.09, 1.7, 0.34), C["metal"], bevel=0.02) for s in (-1, 1)]
    for i, (x, y) in enumerate(((0.8, -0.3), (1.35, 0.25), (1.9, -0.25), (2.25, 0.35), (1.1, 0.5))):
        crystal(core, None, V((x, y, 3.4)), (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1), rng.uniform(0.7, 1.15), 0.2, 200 + i, CYAN if i % 2 == 0 else VIOLET, deep=0.1)
    FACTS["gh_grinder"] = {"colliders": [block((0, 0, 1.6), (6.4, 2.6, 3.3)), block((-1.4, 0, 4.6), (2.8, 1, 2.8))]}
    out = camp_done(parts + o.mat(o.WOOD, wood) + o.mat(o.STONE, stones))
    out["body"] = (flat(solid(core, "Body")), "Glass")
    return out


MODELS = [gh_sister_a, gh_sister_b, gh_sister_c, gh_violet_a, gh_violet_b, gh_cyan_a, gh_cyan_b, gh_cyan_c, gh_shards_a, gh_shards_b,
          gh_cap_a, gh_cap_b, gh_cap_c, gh_cap_d, gh_fern_a, gh_fern_b, gh_moss, gh_reed, gh_slate_a, gh_slate_b, gh_slate_wall_s, gh_slate_wall_e, gh_slate_wall_w, gh_slate_wall_n, gh_slate_scree, gh_tent, gh_lamp, gh_grinder]


def export(name, pieces, folder):
    low, high, count = [1e9] * 3, [-1e9] * 3, {}
    for suffix, (ob, material) in pieces.items():
        ob.name = f"{name}_{suffix}" if suffix else name
        k.export(ob, folder / f"{ob.name}.json", {"material": material})
        count[ob.name] = len(ob.data.loop_triangles)
        for v in ob.data.vertices:
            for i in range(3):
                low[i], high[i] = min(low[i], v.co[i]), max(high[i], v.co[i])
    if "body" in pieces and PAINTED and "shards" not in name:
        picture(folder / f"{name}_body.json")
    print("TOTAL", name, sum(count.values()), list(count.values()), "size", *(round(q - p, 1) for p, q in zip(low, high)))
    facts = FACTS.get(name, {})
    path = Path(__file__).parents[2] / "world" / "anchors" / "hollow.json"
    book = json.loads(path.read_text()) if path.exists() else {}
    book[name] = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "anchors": facts.get("anchors", {}), "colliders": facts.get("colliders", [])}
    path.write_text(json.dumps(book, indent=1))


def picture(path):
    """Gives the crystal triangles of an exported model their coordinates in the picture."""
    data = json.loads(path.read_text())
    tree = KDTree(len(PAINTED))
    for i, (points, _) in enumerate(PAINTED):
        tree.insert(sum((V(p) for p in points), V()) / 3, i)
    tree.balance()
    uv, rows = [], []
    for f in data["f"]:
        points = [V((-data["v"][i][0], data["v"][i][2], data["v"][i][1])) for i in f[:3]]
        _, i, _ = tree.find(sum(points, V()) / 3)
        row = []
        for p in points:
            j = min(range(3), key=lambda j: (V(PAINTED[i][0][j]) - p).length)
            row.append(len(uv))
            uv.append([round(x, 4) for x in PAINTED[i][1][j]])
        rows.append(row)
    data["uv"], data["t"] = uv, rows
    data["info"]["paint"] = "murk"
    path.write_text(json.dumps(data, separators=(",", ":")))


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    every = {m.__name__: m for m in MODELS}
    for name in [a for a in arguments[1:] if a[0] != "-"] or list(every):
        k.reset()
        PAINTED.clear()
        export(name, every[name](), folder)


if __name__ == "__main__":
    main()
