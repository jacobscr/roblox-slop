"""Crystal Hollow, the big and the built pieces: Old Lumen, Split Crown, The Lode, mine, shelters, cave mouths, distance.
blender -b --factory-startup --python tools/model/hollow_big.py -- OUT_DIR [names]      same output as hollow.py
Front -Y; world east is -X here. Yaw 0 keeps the dip of the slate."""
import math
import random
import sys
from pathlib import Path

import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))
import dunes_works as W
import hollow as H
import outpost as o

V, UP, TAU, FACTS, block, mix, rgb = H.V, H.UP, H.TAU, H.FACTS, H.block, H.mix, H.rgb
C, ORANGE, WHITE = o.C, H.ORANGE, rgb(214, 212, 204)
R, stone, slate, crystal, CYAN, VIOLET = H.R, H.stone, H.slate, H.crystal, H.CYAN, H.VIOLET
LAMP = rgb(255, 214, 150)


def lantern(at, size=1.0):
    """Hanging lantern: metal parts, glowing body; `at` is the hook."""
    x, y, z = at
    metal = [o.rod((x, y, z), (x, y, z - 0.45 * size), 0.04, C["metal_dark"], 4)] + o.put([o.lathe([(0.03, 1.55), (0.25, 1.45), (0.5, 1.25), (0.3, 1.12)], C["metal_dark"], 8), o.lathe([(0.3, 0.14), (0.46, 0.12), (0.42, 0.0), (0.02, -0.04)], C["metal_dark"], 8)], (x, y, z - 2.0 * size))
    lamp = o.put([o.lathe([(0.02, 0.12), (0.3, 0.17), (0.36, 0.62), (0.3, 1.07), (0.02, 1.13)], LAMP, 8)], (x, y, z - 2.0 * size))
    return metal, lamp


def gh_lumen():
    """Old Lumen: one mushroom, 84 high, its roof 70 wide. Brackets on the stalk lead up like steps."""
    cap, gills, stalk = (R.Basalt(401) for _ in range(3))
    H.mushroom(cap, gills, stalk, (0, 0, 0), 71, 35, 6.3, 401, (0.05, -0.04), sides=56, folds=84, bite=2.4)
    H.mushroom(cap, gills, stalk, (-13, -6, 0), 24, 9.5, 1.7, 405, (-0.14, -0.1), sides=30, folds=36)
    H.mushroom(cap, gills, stalk, (11, -8, 0), 13, 6.5, 1.2, 409, (0.1, -0.2), sides=24, folds=28)
    at = len(cap.v)
    cap.v += stalk.v
    cap.c += stalk.c
    cap.f += [tuple(i + at for i in q) for q in stalk.f]
    FACTS["gh_lumen"] = {"colliders": [block((0, 0, 14), (12, 12, 32)), block((1.8, -1.4, 50), (10.6, 10.6, 44)), {**block((3.6, -2.8, 76), (56, 42, 6)), "walk": True}, {**block((3.6, -2.8, 76), (42, 56, 6)), "walk": True}, {**block((3.6, -2.8, 80.5), (34, 34, 5)), "walk": True},
                                       block((-14.5, -7, 11), (3, 3, 24)), {**block((-16.4, -8.4, 25.3), (14, 14, 2.4)), "walk": True}, {**block((12.3, -10.6, 13.8), (9.4, 9.4, 1.8)), "walk": True}]}
    return {"": (H.smooth_skin(cap, "Cap"), "SmoothPlastic"), "gills": (H.flat(H.solid(gills, "Gills")), "Neon")}


def tooth(b, rng, foot, high, r, lean, bed=(2.5, 9), flat_side=None, plain=False):
    """A standing splinter of slate: ONE smooth broken rock, tapering, its beds only show as lines and as another grey; here and there
    a plate still sticks out of the joint."""
    import bmesh
    bm = H.prism(rng, r, high, 7, 0.3, "ruin", flat=0.78)
    for i in range(5):  # broken flanks: they only take from the top, the foot stays wide
        a, k = i * 2.4 + rng.uniform(-0.4, 0.4), rng.uniform(0.25, 0.75)
        out = V((math.cos(a), math.sin(a), rng.uniform(0.16, 0.42))).normalized()
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(math.cos(a) * r * (0.95 - 0.55 * k), math.sin(a) * r * 0.78 * (0.95 - 0.55 * k), k * high), plane_no=out, clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    if flat_side is not None:  # the side where it broke away from its neighbour is one plane
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(-flat_side * r * 0.45, 0, 0), plane_no=(-flat_side, 0, 0.03), clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for q in bm.faces:
        q.material_index = 0
    for q in [] if plain else bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_length() > r * 0.3], offset=0.03 * r, segments=1, affect="EDGES", clamp_overlap=True)["faces"]:
        q.material_index = 1
    n = (H.DIP.to_3x3() @ UP).normalized()
    levels, z = [], -7.0
    while z < high + r:
        z += rng.uniform(*bed)
        levels.append(z)
        for gap in (0,) if plain else (0, 0.16):
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, z + gap), plane_no=n)
    tones = [rng.uniform(0.72, 1.16) for _ in range(len(levels) + 1)]
    m = Matrix.Translation(foot) @ UP.rotation_difference(V((*lean, 1)).normalized()).to_matrix().to_4x4()
    bm.normal_update()
    for q in bm.faces:
        if q.calc_area() < 1e-4 or q.normal.z < -0.9:
            continue
        s = q.calc_center_median().dot(n) / n.z
        i = sum(s > k for k in levels)
        joint = any(0 < s - k < 0.16 for k in levels)
        c = H.SLATE_DARK if joint else mix(H.SLATE, H.SLATE_EDGE, 0.45 if q.material_index else 0.06 + 0.1 * max(q.normal.z, 0))
        tone = (0.7 if joint else tones[i]) * rng.uniform(0.96, 1.04)
        b.face([m @ v.co for v in q.verts], tuple(x * tone for x in c))
    bm.free()
    for i in range(4 if plain else 9):  # fallen blocks around the foot
        a, w = i * 0.7 + rng.uniform(-0.2, 0.2), r * rng.uniform(0.35, 0.62)
        b.drum(H.plate(rng, w * 1.6, w * 1.2, 6), -3, w * rng.uniform(0.35, 1.1), [(V((math.cos(a), math.sin(a), 1.1)).normalized(), V((0, 0, w * 0.5)))], worn=0 if plain else 0.02 * r, matrix=Matrix.Translation(V(foot) + V((math.cos(a) * r * 0.95, math.sin(a) * r * 0.75, 0))) @ H.DIP, tone=rng.uniform(0.75, 1.12), hidden=-99)
    for k in levels:
        if 0.05 * high < k < 0.7 * high and rng.random() < 0.45 and not plain:
            a, w = rng.uniform(0, TAU), r * (1 - 0.66 * k / high)
            b.drum(H.plate(rng, w * 1.1, w * 0.8, 7), 0, rng.uniform(0.25, 0.7), worn=0.05, matrix=m @ Matrix.Translation((math.cos(a) * w * 0.62, math.sin(a) * w * 0.5, k)) @ H.DIP, tone=rng.uniform(0.85, 1.15), hidden=-99)


def gh_split_crown():
    """Split Crown: a tooth of slate that the crystal broke in two; violet stands in the gap and leans out to the south."""
    b, body, rng = stone(421), R.Basalt(421), random.Random(421)
    with slate():
        tooth(b, rng, (9.5, 1, 0), 60, 11, (0.13, 0.05), flat_side=1)
        tooth(b, rng, (-9.5, 0, 0), 44, 10, (-0.2, 0.02), flat_side=-1)
        tooth(b, rng, (19, -3, 0), 22, 6, (0.22, -0.05))
        tooth(b, rng, (-19, 2, 0), 17, 5.5, (-0.3, 0.0))
        for i in range(16):
            a = rng.uniform(0, TAU)
            b.drum(H.plate(rng, rng.uniform(2, 5), rng.uniform(1.6, 3.4)), -0.6, rng.uniform(0.5, 1.6), worn=0.07, matrix=Matrix.Translation((math.cos(a) * rng.uniform(15, 25), math.sin(a) * rng.uniform(10, 15), 0)) @ H.DIP, tone=rng.uniform(0.8, 1.15))
    for i, (x, y, lx, ly, long, r, tip) in enumerate(((0.5, 1, 0.02, 0.05, 50, 3.4, "point"), (-2.6, 3, -0.1, 0.12, 38, 2.6, "chisel"), (3.0, 3.6, 0.12, 0.2, 33, 2.4, "snap"), (0.2, 5.4, 0.0, 0.34, 25, 2.1, "point"), (-3.6, -2.6, -0.14, -0.2, 27, 2.0, "point"), (3.4, -2.8, 0.14, -0.28, 23, 2.0, "chisel"),
                                                 (0.4, -5, 0.05, -0.45, 17, 1.6, "point"), (-2.0, 7.4, -0.15, 0.6, 13, 1.4, "snap"), (2.6, 7.6, 0.25, 0.62, 11, 1.2, "point"))):
        crystal(body, None, V((x, y, -2)), (lx, ly, 1), long, r, 430 + i, VIOLET, cell=r * 1.6, tip=tip, notches=1)
    FACTS["gh_split_crown"] = {"colliders": [block((12, 1, 15), (16, 15, 36)), block((15, 2, 44), (10, 9, 26)), block((-12.5, 0, 14), (15, 14, 32)), block((-16, 0, 36), (9, 9, 16)), block((0, 2, 12), (10, 13, 26))]}
    return H.grown(body, None, b, reach=5)


def gh_lode():
    """The Lode: crystals as thick as houses grew from wall to wall. Long axis X, 62 between the banks, the deck of the walkway at 0."""
    b, body, rng = stone(441), R.Basalt(441), random.Random(441)
    rows = (((-44, 2, -17), (43, -1, -5.5), 5.2, "chisel"), ((42, 6, -27), (-43, 3.5, -7.5), 4.6, "point"), ((-42, -7, -30), (36, -12, -12), 3.6, "snap"), ((38, 13, -14), (-20, 16, -25), 3.0, "point"), ((-38, 13, -8), (4, 17, -16), 2.3, "point"), ((36, -10, -24), (-16, -16, -19), 2.5, "chisel"))
    for i, (p, q, r, tip) in enumerate(rows):
        p, q = V(p), V(q)
        crystal(body, None, p, q - p, (q - p).length, r, 445 + i, CYAN, cell=r * 1.5, taper=0.8, tip=tip, notches=2)
    for i in range(16):  # young ones on the backs of the beams, never where one walks
        p, q, r, _ = rows[i % 4]
        t = rng.uniform(0.12, 0.88)
        at = V(p).lerp(V(q), t)
        side = rng.choice((-1, 1))
        crystal(body, None, at, (rng.uniform(-0.5, 0.5), side * 1.1, rng.uniform(-0.3, 0.35)), r + rng.uniform(2, 6), rng.uniform(0.5, 1.0), 470 + i, CYAN, tip=("point", "chisel")[i % 2])
    with slate():
        for p, _, r, _ in rows[:4]:
            H.rooted(b, (p[0] * 0.86, p[1], p[2]), r * 0.9, rng, count=8)
    return H.grown(body, None, b, reach=5)


def gh_lode_walk():
    """Walkway over the beams: gratings on steel frames, clamped to the crystal, orange posts, two ropes. 66 long, 6 wide, rises 1 to the east."""
    rng, metal, wood, cloth = random.Random(481), [], [], []
    at = lambda x, y=0.0, z=0.0: V((x, y, -x / 62 + z))
    for y in (-2.7, 2.7):
        metal.append(o.beam(at(-33, y, -0.45), at(33, y, -0.45), 0.34, C["steel"], 0.5, bevel=0))
    for i in range(33):
        x = -32 + i * 2
        metal.append(o.box(at(x, 0, -0.1), (1.86, 5.9, 0.2), o.tint(WHITE if i % 5 else C["metal"], rng, 0.1), bevel=0))
    posts = [-32.5 + i * 7.22 for i in range(10)]
    for i, x in enumerate(posts):
        for y in (-2.95, 2.95):
            metal += [o.rod(at(x, y, -0.6), at(x, y, 3.5), 0.11, ORANGE if i % 2 else C["steel"], 6), o.lathe([(0.02, 0.12), (0.17, 0.05), (0.17, -0.06)], ORANGE, 6)]
            metal[-1].data.transform(Matrix.Translation(at(x, y, 3.5)))
    for a, c in zip(posts, posts[1:]):
        for y in (-2.95, 2.95):
            cloth += [o.hang(at(a, y, h), at(c, y, h), 0.16, 0.07, C["rope"], 4, 4) for h in (3.35, 1.75)]
    for x, deep in ((-22, 7), (-8, 5.5), (6, 6), (20, 7.5)):  # clamps that grip the beams
        for y in (-2.5, 2.5):
            metal += [o.beam(at(x, y, -0.5), at(x + 1.5, y * 0.8, -deep), 0.3, C["metal"], bevel=0), o.beam(at(x + 3, y, -0.5), at(x + 1.5, y * 0.8, -deep), 0.3, C["metal"], bevel=0)]
        metal.append(o.box(at(x + 1.5, 0, -deep), (1.0, 5.4, 0.9), ORANGE, bevel=0.05))
    FACTS["gh_lode_walk"] = {"colliders": [{**block((0, 0, -0.3), (67, 6.2, 0.6)), "turn": [0, 0, 0.92], "walk": True}, {**block((0, -3.0, 1.7), (66, 0.35, 3.6)), "turn": [0, 0, 0.92]}, {**block((0, 3.0, 1.7), (66, 0.35, 3.6)), "turn": [0, 0, 0.92]}]}
    return H.camp_done(metal + o.mat(o.FABRIC, cloth))


def wheel(r, color, spokes=8, wide=0.5):
    """Wheel in the x-z plane with a groove for the cable."""
    rim = o.lathe([(r * 0.86, -wide / 2), (r, -wide / 2), (r * 0.93, 0), (r, wide / 2), (r * 0.86, wide / 2)], color, 20)
    hub = o.lathe([(0.02, -wide * 0.8), (r * 0.16, -wide * 0.8), (r * 0.16, wide * 0.8), (0.02, wide * 0.8)], C["metal_dark"], 10)
    return o.put([rim, hub] + [o.rod((math.cos(a) * r * 0.12, math.sin(a) * r * 0.12, 0), (math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, 0), 0.1, C["steel"], 5) for a in np.arange(spokes) * TAU / spokes], pitch=90)


def gh_headframe():
    """Headframe over the shaft of the gem mine, 27 high: four legs, two stays to the winch house behind (+Y), a wheel, orange guards.
    The shaft is open to the front (-Y)."""
    rng, metal, lamps = random.Random(491), [], []
    for x in (-5.6, 5.6):
        for y in (-5.2, 5.2):
            metal += [o.beam((x, y, -1.5), (x * 0.5, y * 0.42, 22), 0.55, WHITE, bevel=0.05), o.box((x, y, 0.3), (1.7, 1.7, 1.0), C["metal"], edge=True)]
    at = lambda sx, sy, z: V((sx * (5.6 - 2.8 * z / 22), sy * (5.2 - 3.0 * z / 22), z))
    for z, z2 in ((10.5, 16.5), (16.5, 21.6)):
        for a, c in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            metal += [o.beam(at(*a, z), at(*c, z), 0.3, C["steel"], bevel=0), o.rod(at(*a, z), at(*c, z2), 0.11, C["steel"], 5), o.rod(at(*c, z), at(*a, z2), 0.11, C["steel"], 5)]
    for s in (-1, 1):  # side braces and stays
        metal += [o.rod(at(s, -1, 1), at(s, 1, 10.5), 0.13, C["steel"], 5), o.rod(at(s, 1, 1), at(s, -1, 10.5), 0.13, C["steel"], 5), o.beam(at(s, 1, 21), (s * 3.4, 17, -1), 0.5, WHITE, bevel=0.05)]
    metal += [o.box((0, 0, 22.2), (7.2, 6.0, 0.5), C["metal"], edge=True), o.beam((-1.2, -0.6, 22.3), (-1.2, -0.6, 25), 0.45, ORANGE, bevel=0.03), o.beam((1.2, -0.6, 22.3), (1.2, -0.6, 25), 0.45, ORANGE, bevel=0.03)]
    metal += o.put(wheel(2.5, C["metal_dark"], 8, 0.6), (0, -0.6, 25), yaw=90)
    metal += [o.rod((0, -3.0, 25), (0, -3.0, 9), 0.09, C["rubber"], 5), o.rod((0, 1.8, 25.4), (0, 15, 3.2), 0.09, C["rubber"], 5)]
    metal += [o.box((0, 16, 2.6), (8.5, 6, 5.2), WHITE, edge=True), o.box((0, 16, 5.5), (9.3, 7, 0.5), C["metal"], edge=True), o.box((0, 12.95, 2.4), (3.0, 0.2, 4.2), C["metal_dark"], bevel=0.03), o.box((3.1, 12.9, 3.0), (1.4, 0.2, 1.2), ORANGE, bevel=0.03)]
    metal += [o.rod((-3, 17.5, 5.4), (-3, 17.5, 9.4), 0.42, C["metal"], 8), o.lathe([(0.42, 9.3), (0.62, 9.4), (0.62, 9.9), (0.05, 10.1)], ORANGE, 8)]
    metal[-1].data.transform(Matrix.Translation((-3, 17.5, 0)))
    for s in (-1, 1):  # guards beside and behind the shaft, open to the front
        metal += [o.rod((s * 6.4, y, -0.5), (s * 6.4, y, 3.4), 0.13, ORANGE, 6) for y in (-5.5, 0, 6.2)] + [o.rod((s * 6.4, -5.5, z), (s * 6.4, 6.2, z), 0.1, ORANGE, 5) for z in (1.7, 3.3)]
    metal += [o.rod((-6.4, 6.2, z), (6.4, 6.2, z), 0.1, ORANGE, 5) for z in (1.7, 3.3)]
    a, l = lantern((3.8, -5.0, 10.4))
    metal, lamps = metal + a, lamps + l
    FACTS["gh_headframe"] = {"colliders": [block((s * 5.0, y, 5), (1.3, 1.3, 13)) for s in (-1, 1) for y in (-4.6, 4.6)] + [block((s * 6.4, 0.3, 1.6), (0.4, 11.8, 4)) for s in (-1, 1)] + [block((0, 6.2, 1.6), (12.8, 0.4, 4)), block((0, 16, 2.8), (9, 6.6, 6))]}
    return H.camp_done(metal, lamps)


def gh_rail():
    """Track for the mine cart, 12 long along Y, 3.4 wide."""
    rng = random.Random(501)
    metal = [o.box((x, 0, 0.42), (0.26, 12.05, 0.34), C["steel"], bevel=0.03) for x in (-1.45, 1.45)]
    wood = [o.box((rng.uniform(-0.1, 0.1), -5 + i * 2, 0.1), (4.4, 0.7, 0.36), o.tint(C["wood"], rng, 0.12), (0, 0, rng.uniform(-3, 3)), bevel=0.04) for i in range(6)]
    metal += [o.box((x, -5 + i * 2, 0.32), (0.55, 0.5, 0.1), C["rust"], bevel=0) for x in (-1.45, 1.45) for i in range(6)]
    return H.camp_done(metal + o.mat(o.WOOD, wood))


def gh_telescope():
    """Telescope of the surveyor, 11 high: white tube of ring sections on a fork, gear wheel, orange counterweight, seat behind it."""
    metal = [o.lathe([(0.05, 0.9), (2.0, 0.9), (2.3, 0.6), (2.3, -0.6), (0.05, -0.6)], C["metal"], 12), o.lathe([(0.05, 3.4), (0.55, 3.3), (0.75, 1.2), (1.4, 0.85)], C["steel"], 10)]
    for s in (-1, 1):
        metal += [o.beam((s * 1.45, 0, 3.2), (s * 1.45, 0, 6.6), 0.42, ORANGE, 0.8, bevel=0.05), o.rod((s * 1.1, 0, 6.3), (s * 1.8, 0, 6.3), 0.4, C["metal_dark"], 10)]
    metal.append(o.box((0, 0, 3.2), (3.4, 1.0, 0.5), C["steel"], bevel=0.05))
    tube = [o.lathe([(0.05, -4.2), (0.75, -4.2), (0.8, -1.2)], C["metal"], 14), o.lathe([(0.98, -1.2), (1.02, -1.1), (1.02, 2.6), (0.98, 2.7)], WHITE, 14), o.lathe([(0.8, -1.25), (1.1, -1.2), (1.1, -0.9), (0.9, -0.85)], ORANGE, 14),
            o.lathe([(1.0, 2.6), (1.12, 2.65), (1.12, 2.95), (1.08, 3.0), (1.16, 5.6), (1.28, 5.7), (1.28, 6.0), (1.1, 6.0), (1.0, 5.2), (0.05, 5.1)], WHITE, 14), o.lathe([(0.02, -5.3), (0.3, -5.3), (0.34, -4.1)], C["metal_dark"], 8),
            o.rod((0, 1.3, -2.4), (0, 1.3, 2.6), 0.16, C["metal_dark"], 7), o.box((0, 1.12, 1.6), (0.3, 0.3, 0.5), C["steel"], bevel=0), o.box((0, -1.25, -3.0), (1.1, 0.9, 1.5), ORANGE, bevel=0.06)]
    metal += o.put(tube, (0, 0, 6.3), pitch=50)
    metal += o.put(wheel(1.15, C["steel"], 6, 0.25), (2.0, 0, 6.3), yaw=90)
    metal += [o.box((0, 4.4, 1.9), (1.7, 1.3, 0.25), C["paint"], bevel=0.05), o.rod((0, 4.4, 0), (0, 4.4, 1.8), 0.16, C["steel"], 7), o.beam((0, 1.8, 0.2), (0, 4.6, 0.2), 0.3, C["steel"], bevel=0.02)]
    FACTS["gh_telescope"] = {"colliders": [block((0, 0, 1.6), (4, 4, 3.6)), block((0, 0, 5.4), (3.6, 2.4, 4)), block((0, 4.4, 1), (1.7, 1.4, 2))]}
    return H.camp_done(metal)


def gh_shelter():
    """Storm shelter, 13 wide, 9 deep: roof of white plates on four posts, wall of slate slabs at the back, an arrester on a mast that
    leads the strike into the ground, bench, lantern. One sees from afar that this is a roof: orange rim."""
    rng, metal, wood, stones = random.Random(511), [], [], []
    top = lambda x, y: 9.0 - 0.16 * y + 0.02 * x
    for x in (-5.6, 5.6):
        for y in (-3.6, 3.6):
            metal += [o.beam((x, y, -1), (x, y, top(x, y)), 0.45, C["steel"], bevel=0.04), o.box((x, y, 0.2), (1.1, 1.1, 0.7), C["metal"], bevel=0.05), o.beam((x, y, top(x, y) - 2), (x * 0.68, y, top(x, y) - 0.1), 0.2, C["steel"], bevel=0)]
    for i in range(5):
        x = -5.6 + i * 2.8
        metal.append(o.box((x, 0, top(x, 0) + 0.35), (2.72, 9.4, 0.28), o.tint(WHITE, rng, 0.08), (9.1, 0, 0), bevel=0.04))
    metal += [o.box((0, y, top(0, y) + 0.3), (14.3, 0.3, 0.6), ORANGE, (9.1, 0, 0), bevel=0.04) for y in (-4.75, 4.75)]
    for i in range(7):  # slabs of slate set on edge
        x = -5.1 + i * 1.7
        stones.append(o.box((x, 4.1, 2.6 + 0.3 * math.sin(i * 2.4)), (1.78, 0.5, 6.6), mix(H.SLATE, H.SLATE_EDGE, rng.random() * 0.45), (rng.uniform(-2, 2), rng.uniform(-3, 3), rng.uniform(-4, 4)), bevel=0.06, crook=0.1, seed=i))
    wood += [o.box((0, 2.5 + i * 0.62, 1.75), (9.6, 0.56, 0.22), o.tint(C["wood"], rng, 0.1), bevel=0.03) for i in range(2)]
    stones += [o.box((x, 2.8, 0.8), (0.8, 1.2, 1.7), H.SLATE, bevel=0.06, crook=0.08, seed=9) for x in (-3.6, 3.6)]
    metal += [o.rod((6.2, 0, 8.4), (6.2, 0, 16.5), 0.14, C["metal"], 7), o.lathe([(0.02, 17.7), (0.1, 17.2), (0.5, 16.6), (0.1, 16.3)], ORANGE, 8), *[o.lathe([(0.1, z), (0.42, z + 0.1), (0.42, z + 0.3), (0.1, z + 0.4)], C["paint"], 8) for z in (10.2, 11.0, 11.8)]]
    for ob in metal[-4:]:
        ob.data.transform(Matrix.Translation((6.2, 0, 0)))
    metal.append(H.k.tube([(6.3, 0, 10, 0.09), (6.9, 0.3, 8.6, 0.09), (6.9, 0.2, 3, 0.09), (7.6, 0.4, 0.3, 0.09), (9.4, 0.8, -0.3, 0.09)], C["rust"], sides=5, steps=2))
    a, lamps = lantern((-2.5, -3.2, 9.2))
    FACTS["gh_shelter"] = {"colliders": [block((x, y, 4), (0.8, 0.8, 9.5)) for x in (-5.6, 5.6) for y in (-3.6, 3.6)] + [block((0, 4.1, 2.9), (12.2, 0.8, 6.8)), block((0, 2.8, 0.95), (9.8, 1.5, 2.0)), {**block((0, 0, 9.4), (14.4, 9.8, 0.6)), "tilt": -9.1}]}
    return H.camp_done(metal + a + o.mat(o.WOOD, wood) + o.mat(o.STONE, stones), lamps)


def gh_vent():
    """Air shaft half-way down the gas: fan under a hood pushes clean air into a small open cabin. 11 wide, 9 deep, 17 high."""
    rng, metal = random.Random(521), []
    for i in range(4):
        metal.append(o.box((-3.9 + i * 2.6, 0, 0.15), (2.52, 8.4, 0.5), o.tint(C["metal"], rng, 0.08), bevel=0.04))
    for x in (-5.2, 5.2):
        for y in (-4.0, 4.0):
            metal.append(o.beam((x, y, 0), (x, y, 8.4), 0.45, C["steel"], bevel=0.04))
        metal += [o.box((x, 0.6, 2.4), (0.3, 6.6, 4.0), WHITE, edge=True), o.box((x, 0, 8.3), (0.5, 8.6, 0.5), ORANGE, bevel=0.03)]
    metal += [o.box((0, 4.0, 4.1), (10.2, 0.35, 7.8), WHITE, edge=True), o.box((0, 0, 8.8), (11.4, 9.2, 0.5), C["metal"], edge=True), o.box((0, 3.7, 1.0), (8.6, 1.5, 0.3), C["paint"], bevel=0.05), *[o.box((x, 3.7, 0.5), (0.4, 1.3, 1.0), C["steel"], bevel=0) for x in (-3.6, 3.6)]]
    metal += [o.lathe([(1.9, 9.0), (1.9, 13.0), (2.5, 13.6), (2.5, 14.6), (2.2, 14.6), (2.0, 13.9), (0.05, 13.8)], WHITE, 16), o.lathe([(1.95, 10.2), (2.1, 10.3), (2.1, 10.8), (1.95, 10.9)], ORANGE, 16), o.lathe([(0.05, 17.2), (1.2, 16.9), (3.0, 16.0), (3.0, 15.8), (0.05, 16.2)], C["metal"], 16)]
    metal += [o.rod((math.cos(a) * 2.35, math.sin(a) * 2.35, 14.4), (math.cos(a) * 2.35, math.sin(a) * 2.35, 16.2), 0.1, C["steel"], 5) for a in np.arange(5) * TAU / 5]
    metal += [o.beam((math.cos(a) * 0.1, math.sin(a) * 0.1, 14.3), (math.cos(a) * 2.0, math.sin(a) * 2.0, 14.5), 0.1, C["metal_dark"], 0.7, bevel=0) for a in np.arange(5) * TAU / 5 + 0.3]
    metal += [o.lathe([(0.85, 8.9), (0.85, 7.4), (1.3, 7.0), (1.3, 6.8), (0.7, 6.9)], ORANGE, 12), o.lathe([(0.05, 7.4), (0.6, 7.3), (0.6, 1.2), (0.05, 1.1)], C["metal"], 10)]
    metal[-1].data.transform(Matrix.Translation((4.1, 3.0, 0)))
    metal += [o.box((-3.2, 3.7, 5.2), (2.2, 0.25, 1.5), C["metal_dark"], bevel=0.04), *o.put([o.lathe([(0.02, 0.12), (0.5, 0.12), (0.55, 0.0)], WHITE, 12)], (-3.7, 3.55, 5.3), pitch=90), *o.put([o.lathe([(0.02, 0.12), (0.34, 0.12), (0.38, 0.0)], ORANGE, 10)], (-2.6, 3.55, 5.3), pitch=90)]
    a, lamps = lantern((-3.6, -3.2, 8.6))
    b, more = lantern((3.6, -3.2, 8.6))
    FACTS["gh_vent"] = {"colliders": [{**block((0, 0, 0.1), (10.6, 8.6, 0.7)), "walk": True}, block((-5.2, 0.5, 4), (0.6, 7.4, 8.4)), block((5.2, 0.5, 4), (0.6, 7.4, 8.4)), block((0, 4.1, 4), (10.8, 0.6, 8.4)), block((0, 0, 8.9), (11.4, 9.2, 0.7)), block((0, 3.7, 0.8), (8.6, 1.5, 1.2)), block((0, 0, 12), (4.6, 4.6, 6))]}
    return H.camp_done(metal + a + b, lamps + more)


def gh_mouth():
    """Mouth of a cave: a thick frame of closed slate blocks around an opening 12 wide and 11 high. It goes 7 studs into the hill (+Y)."""
    b, rng = stone(531), random.Random(531)
    with slate():
        for s in (-1, 1):
            z = -3.0
            while z < 12.5:
                d = rng.uniform(2.4, 4.8)
                wide = rng.uniform(6.0, 8.5)
                inner = 6.1 + rng.uniform(-0.3, 0.7) + 0.05 * abs(z - 5)
                poly = np.array([(s * inner, -3.6 + rng.uniform(-0.9, 0.6)), (s * (inner + wide), -2.6 + rng.uniform(-1.2, 1.4)), (s * (inner + wide * 0.95), 7.5), (s * inner, 7.5)])
                if s < 0:
                    poly = poly[::-1]
                planes = [(V((-s * 0.7, -0.7, rng.uniform(-0.3, 0.3))).normalized(), V((s * (inner + 0.5), -3.0, d / 2)))]
                b.drum(poly, z, z + d * 1.04, planes, worn=0.14, tone=rng.uniform(0.76, 1.12), hidden=-99)
                z += d
        for i, (x, z, long, d, out) in enumerate(((1.0, 11.6, 24, 3.2, -4.4), (-2.4, 14.4, 21, 2.6, -3.4), (3.0, 16.6, 15, 2.8, -2.4), (-4.0, 16.9, 9, 1.0, -4.6))):
            poly = H.ragged(rng, long, 11, 0.07, 5)
            m = Matrix.Translation((x, 7.5 + out - 1.2, z)) @ Matrix.Rotation(math.radians(-5), 4, "Y") @ Matrix.Rotation(math.radians(4), 4, "X")
            b.drum(poly, 0, d, (), worn=0.14, matrix=m, tone=rng.uniform(0.8, 1.1), hidden=-99)
        for x, y, s in ((9.5, -5.2, 2.6), (-10.4, -5.0, 2.0), (-8.2, -6.2, 1.3), (12.4, -4.6, 1.5)):
            b.drum(H.plate(rng, s * 1.5, s * 1.2), -0.8, s * 0.6, worn=0.07, matrix=Matrix.Translation((x, y, 0)) @ H.DIP, tone=rng.uniform(0.8, 1.15))
    FACTS["gh_mouth"] = {"colliders": [block((9.8, 2, 5), (7, 10.5, 15)), block((-9.8, 2, 5), (7, 10.5, 15)), block((0, 2, 15.2), (24, 10.5, 6.6))]}
    return {"rock": (H.g.dress(b.object(), 30, **{**H.COOL, "reach": 3}), "Slate")}


def far_teeth(seed, rows, crystals=()):
    b, body, rng = stone(seed), R.Basalt(seed), random.Random(seed)
    with slate():
        for x, y, high, r, lx in rows:
            tooth(b, rng, (x, y, 0), high, r, (lx, 0.04), (high * 0.1, high * 0.3), plain=True)
    for i, (x, y, long, r, lx) in enumerate(crystals):
        crystal(body, None, V((x, y, -6)), (lx, -0.1, 1), long, r, seed + 20 + i, VIOLET if i % 2 else CYAN, cell=long)
    return H.grown(body if crystals else None, None, b, reach=20)


def gh_far_a():
    """Slate needles with two crystals between them, some 200 wide: stands out in the sea of clouds."""
    return far_teeth(541, ((-70, 0, 62, 26, -0.12), (-34, 8, 118, 34, 0.05), (4, -4, 84, 30, 0.1), (46, 6, 142, 36, 0.14), (84, 0, 58, 26, 0.2)), ((-10, -22, 74, 7, 0.2), (22, -20, 104, 9, -0.12)))


def gh_far_b():
    return far_teeth(551, ((-92, 0, 44, 32, -0.1), (-52, 4, 86, 40, 0.06), (-4, 0, 66, 44, 0.12), (50, 6, 104, 42, 0.1), (100, 0, 50, 34, 0.2)))


H.MODELS = [gh_lumen, gh_split_crown, gh_lode, gh_lode_walk, gh_headframe, gh_rail, gh_telescope, gh_shelter, gh_vent, gh_mouth, gh_far_a, gh_far_b]
if __name__ == "__main__":
    H.main()
