"""blender -b --factory-startup --python tools/model/quarter_terraces.py -- OUT_DIR [windworks sunstalk reeds wheel small colliders] [--quick] [--shot=NAME]

Windward Terraces (south quarter of Bubble Meadow, docs/STIL.md version 2): the Windworks and the things of the terraces around it.
Residents work in grown timber, woven fibre and stone, the researchers added steel cable, the generator and instruments.

Same table as outpost.py: BUILD[name] = (function returning {material: mesh}, materials). All pieces of a model share one origin (ground, middle);
rotors have theirs on the axle. FAR[name] = one light mesh for the distance. `anchors()` writes world/anchors/terraces.json in Roblox axes.
Blender (x, y, z) arrives in Roblox as (-x, z, y), because that is what kit.export writes.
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

import flora2 as fl
import geology as geo
import kit as k
import outpost as o
from outpost import C, FABRIC, GLOW, METAL, STONE, WOOD, beam, bolts, box, cloth, done, dust, flat, hang, lathe, make, mat, put, recolor, rod, slab, tint, tube

mix, TAU = k.mix, math.tau
V = Vector
LEAVES = "leaves"
ROBLOX = {**o.ROBLOX, LEAVES: "SmoothPlastic", "water": "SmoothPlastic"}
BONE = k.rgb(214, 207, 192)
SAIL = mix(C["canvas"], BONE, 0.45)
LOG = mix(C["bark"], C["canvas"], 0.22)
SILVER = mix(C["bark"], C["metal"], 0.42)  # timber after years of sun and rain
ROPE = mix(C["canvas"], C["bark"], 0.18)
RUSTY = mix(C["paint"], C["bark_dark"], 0.3)


# ---------------------------------------------------------------- helpers

def log(points, sides=8, steps=2, seed=0, color=None, lobes=3, depth=0.12, twist=0.12):
    """Peeled trunk through (x, y, z, radius): slightly crooked, furrows dark, ribs silver."""
    ob = fl.limb(points, sides=sides, steps=steps, lobes=lobes, depth=depth, twist=twist, seed=seed)
    base = color or LOG
    r = max(p[3] for p in points)
    way = (V(points[-1][:3]) - V(points[0][:3])).normalized()
    axis = k.curve([tuple(p) for p in points], steps)

    def f(p, c):
        near = min(axis, key=lambda q: (V(q[:3]) - p).length_squared)
        out = (p - V(near[:3])).length / max(near[3], 0.05)
        grain = noise.noise(V((p.x, p.y, p.z)) * (1.1 / r) - way * way.dot(p) * (0.9 / r) + V((seed, 0, 0)))
        t = (out - 1) * 4.6 + grain * 0.8
        return mix(mix(base, SILVER, min(t, 1) * 0.75) if t > 0 else mix(base, C["bark_dark"], min(-t, 1) * 0.8), C["earth"], 0.0)
    return mat(WOOD, recolor(ob, f))[0]


def timber(a, b, width, seed=0, depth=None, color=None, edge=True, crook=0.03):
    """Squared beam with broken, sun-bleached edges."""
    rng = random.Random(seed * 7 + 3)
    return mat(WOOD, beam(a, b, width, color or tint(LOG, rng, 0.12), depth, edge=edge, crook=crook, seed=seed))[0]


def plank(at, size, rng, turn=(0, 0, 0), color=None):
    c = color or tint(mix(LOG, SILVER, rng.uniform(0.1, 0.75)), rng, 0.1)
    return mat(WOOD, box(at, size, c, (turn[0] + rng.uniform(-0.5, 0.5), turn[1] + rng.uniform(-0.5, 0.5), turn[2] + rng.uniform(-0.8, 0.8)), bevel=0, crook=0.035, seed=rng.randrange(9999)))[0]


def collar(at, way, radius, high, color, material, sides=9, bulge=0.12):
    """Steel band or rope lashing round a log."""
    ob = lathe([(radius * 0.9, -high / 2), (radius + bulge, -high / 2 + 0.04), (radius + bulge, high / 2 - 0.04), (radius * 0.9, high / 2)], color, sides, [mix(color, C["soot"], 0.4), o.worn(color), color, mix(color, C["soot"], 0.3)])
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(material, ob)[0]


def lashing(at, way, radius, turns=3, thick=0.13, sides=8):
    """Rope wound round a joint: flat coils, light where they stand out."""
    profile, colors = [(radius * 0.92, -turns * thick)], [C["bark_dark"]]
    for i in range(turns):
        z = (i - (turns - 1) / 2) * thick * 1.9
        profile += [(radius + 0.01, z - thick * 0.95)] * (i > 0) + [(radius + thick * 0.75, z)]
        colors += [mix(ROPE, C["bark_dark"], 0.6)] * (i > 0) + [tint(ROPE, random.Random(i + int(at[2] * 7)), 0.14)]
    profile.append((radius * 0.92, turns * thick))
    colors.append(C["bark_dark"])
    ob = lathe(profile, ROPE, sides, colors)
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(FABRIC, ob)[0]


def hoop(at, way, radius, color=None, high=0.22, sides=5):
    """Rope ring, seen from far."""
    ob = lathe([(radius * 0.85, -high), (radius + 0.09, 0), (radius * 0.85, high)], color or ROPE, sides)
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(FABRIC, ob)[0]


def sheets(rows, colors, thick=0.12):
    """Sail sewn from strips: each strip lies between two rows and has one colour, so the seams stay crisp. Seen from both sides, no rim."""
    ni, nj = len(rows), len(rows[0])
    grid = [[V(p) for p in row] for row in rows]
    up = [[(grid[min(i + 1, ni - 1)][j] - grid[max(i - 1, 0)][j]).cross(grid[i][min(j + 1, nj - 1)] - grid[i][max(j - 1, 0)]).normalized() for j in range(nj)] for i in range(ni)]
    out, wide = [], (ni - 1) // len(colors)
    for q, c in enumerate(colors):
        verts, faces, paints, m = [], [], [], wide + 1
        for side in (1, -1):
            for i in range(q * wide, q * wide + m):
                for j in range(nj):
                    verts.append(grid[i][j] + up[i][j] * side * thick / 2)
                    seam = i in (q * wide, q * wide + wide)
                    paints.append(mix(c, C["bark"], (0.2 if seam else 0) + 0.12 * (j in (0, nj - 1)) + 0.07 * math.sin(i * 2.3 + j * 1.9)))
        for side in (0, 1):
            for i in range(wide):
                for j in range(nj - 1):
                    f = [side * m * nj + x for x in (i * nj + j, (i + 1) * nj + j, (i + 1) * nj + j + 1, i * nj + j + 1)]
                    for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):  # the same diagonal on both sides, or they cut through each other
                        faces.append(t[::-1] if side else t)
        bm = bmesh.new()
        points = [bm.verts.new(v) for v in verts]
        for f in faces:
            bm.faces.new([points[i] for i in f])
        ob = k._object("Strip", bm, c)
        k._paint(ob, paints)
        out.append(ob)
    return mat(FABRIC, out)


def patch(rows, i0, i1, j0, j1, color, thick=0.12):
    """Rectangle of other cloth sewn over the sail, on both sides."""
    return sheets([[rows[i][j] for j in range(j0, j1 + 1)] for i in range(i0, i1 + 1)], [color], thick + 0.12)


def cable(a, b, sag=0.0, radius=0.07, color=None, sides=3, cells=5):
    if not sag:
        return mat(METAL, rod(a, b, radius, color or C["metal_dark"], sides))[0]
    return mat(METAL, hang(a, b, sag, radius, color or C["metal_dark"], sides, cells))[0]


def turnbuckle(a, b, t=0.12, size=1.0):
    a, b = V(a), V(b)
    p, w = a.lerp(b, t), (b - a).normalized()
    return mat(METAL, [rod(p - w * 0.55 * size, p + w * 0.55 * size, 0.19 * size, C["rust"], 3)])


def rope(a, b, sag, radius=0.08, cells=5, sides=4):
    return mat(FABRIC, hang(a, b, sag, radius, ROPE, sides, cells))[0]


def stone(at, size, seed, turn=None, worn=0.07, tone=None):
    ob = geo.piece(at, size, seed, turn, tone, worn, None, 5)
    middle = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.dot(f.calc_center_median() - middle) < 0])  # the stone is convex
    bm.to_mesh(ob.data)
    bm.free()
    return mat(STONE, ob)[0]


def lantern(at, high=0.9):
    """Small storm lamp that hangs from `at`."""
    x, y, z = at
    out = mat(METAL, [rod((x, y, z), (x, y, z - 0.25), 0.05, C["metal_dark"], 4), lathe([(0.1, 0), (0.42, -0.18), (0.36, -0.28)], C["metal_dark"], 6), lathe([(0.3, -0.28 - high), (0.38, -0.2 - high), (0.1, -0.4 - high)], C["metal_dark"], 6)])
    put(out[1:], (x, y, z - 0.15))
    out += put(mat(GLOW, lathe([(0.24, -0.3), (0.28, -0.3 - high * 0.5), (0.22, -0.2 - high)], C["lamp"], 6)), (x, y, z - 0.15))
    return out + put(mat(METAL, [rod((math.cos(a) * 0.34, math.sin(a) * 0.34, -0.25), (math.cos(a) * 0.34, math.sin(a) * 0.34, -0.22 - high), 0.035, C["metal_dark"], 3) for a in (0.4, 2.5, 4.6)]), (x, y, z - 0.15))


def lerp_table(table, z):
    for (z0, a), (z1, b) in zip(table, table[1:]):
        if z <= z1:
            return a + (b - a) * max((z - z0) / (z1 - z0), 0)
    return table[-1][1]


def one_mesh(parts, triangles, name, reach=6, shade=0.6):
    """Far mesh: everything in one skin of colours, no materials."""
    ob = k.keep(flat(parts), name)
    ob.data.materials.clear()
    ob.data.calc_loop_triangles()
    have = len(ob.data.loop_triangles)
    if have > triangles:
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = triangles / have
        bpy.ops.object.modifier_apply(modifier=m.name)
    return k.finish(ob, shade=shade, shade_color=(0.45, 0.42, 0.5), light=0.05, reach=reach, ground=0.1, mottled=0.04, smooth_angle=30)


# ---------------------------------------------------------------- the Windworks

HUB = V((0, -13.4, 60))  # axle; the rotor turns here
DECK = 22.0
HALF = 14.2  # half width of the deck
LAND = 11.0  # landing of the stair
STAIR_X = (-15.6, -9.6)  # first flight climbs along the left side
STAIR_Y = (9.6, 15.6)  # second flight along the back
FOOT_Y, TOP_X = -8.2, 6.4  # where the stair starts and where it reaches the deck
WIDTH = [(-3, 12.4), (0, 11.4), (5, 9.7), (11, 8.3), (22, 6.7), (36, 5.3), (46, 4.5), (54, 4.0)]
LEGS = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
SPARS = 8
SPAR = 28.6


def leg_at(sx, sy, z):
    w = lerp_table(WIDTH, z)
    crook = 0.35 * math.sin(z * 0.16 + sx * 1.3 + sy * 2.1) * (1 if 2 < z < 50 else 0)
    return V((sx * w + crook, sy * w + crook * sy * 0.8, z))


def rail(points, rng, high=3.3):
    """Hand rail along points (corners included): grown posts, a smooth pole on top, two steel cables below."""
    parts = []
    points = [V(p) for p in points]
    for i, p in enumerate(points):
        lean = V((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), high + rng.uniform(0, 0.35)))
        parts.append(mat(WOOD, rod(p - V((0, 0, 0.9)), p + lean, 0.21, tint(LOG, rng, 0.15), 5, end=0.16))[0])
    for a, b in zip(points, points[1:]):
        up = V((0, 0, high - 0.1))
        mid = (a + b) / 2 + up + V((0, 0, rng.uniform(-0.12, 0.02)))
        parts.append(mat(WOOD, k.tube([(*(a + up), 0.15), (*mid, 0.17), (*(b + up), 0.15)], tint(mix(LOG, SILVER, 0.7), rng, 0.1), sides=4, steps=1))[0])
        for h in (1.05, 2.1):
            parts.append(cable(a + V((0, 0, h)), b + V((0, 0, h)), 0, 0.055, C["steel"], 3))
    return parts


def trestle(rng):
    """Four bowed legs, ring beams, cable crosses."""
    parts = []
    stations = (-1.2, 2, 5.5, 11, 17, 22, 29, 36, 46, 54.5)
    for i, (sx, sy) in enumerate(LEGS):
        parts.append(log([(*leg_at(sx, sy, z), 1.28 - 0.55 * max(z, 0) / 54 + (0.3 if z < 1 else 0)) for z in stations], sides=8, steps=1, seed=i * 3 + 1))
        # second trunk carries the lower half with it
        out = V((sx, sy * 0.25, 0)).normalized() if i % 2 else V((sx * 0.25, sy, 0)).normalized()
        parts.append(log([(*(leg_at(sx, sy, z) + out * (2.1 - z * 0.03 if z < 20 else 1.2)), 0.72 - z * 0.012) for z in (-1, 2.5, 6, 12, 20, 25)], sides=7, steps=1, seed=i * 5 + 2, color=tint(LOG, rng, 0.2)))
        for z in (3.4, 9.6, 18.4):
            p = leg_at(sx, sy, z) + out * (0.9 - z * 0.014)
            way = (leg_at(sx, sy, z + 1) - leg_at(sx, sy, z - 1)).normalized()
            band = lashing((0, 0, 0), (0, 0, 1), 1.0, 4 if z < 5 else 3, 0.15, 10)
            for v in band.data.vertices:  # an oval that hugs both trunks
                f = V((v.co.x, v.co.y, 0))
                v.co = f * (1.17 - z * 0.011) + out * f.dot(out) * (0.72 - z * 0.012) + way * v.co.z + p
            parts.append(band)
        for z in (7.0, 26.5, 39.5):  # stubs of cut branches
            a = z * 1.7 + i * 2.2
            d = V((math.cos(a), math.sin(a), 0.5))
            p = leg_at(sx, sy, z)
            parts.append(log([(*p, 0.5), (*(p + d * 1.15), 0.34), (*(p + d * 1.55), 0.27)], sides=6, steps=1, seed=int(z) + i))
        for z in (33, 43):
            parts.append(collar(leg_at(sx, sy, z), leg_at(sx, sy, z + 1) - leg_at(sx, sy, z - 1), 0.95, 0.5, C["steel"], METAL))
        # iron shoe on a footing of stones
        foot = leg_at(sx, sy, 0.2) + out * 0.8
        parts += [stone(foot + V((0, 0, -0.35)), (5.4, 5.0, 2.6), 11 + i, (3, -2, 20 * i)), stone(foot + V((sx * 2.4, sy * 1.6, -0.5)), (2.6, 2.2, 1.7), 21 + i, worn=0), stone(foot + V((-sx * 2.2, sy * 2.0, -0.4)), (2.0, 1.7, 1.2), 31 + i, worn=0)]
    for z, thick in ((11, 0.95), (21.2, 1.1), (36, 0.8), (46, 0.75), (53.2, 1.0)):
        for q in range(4):
            a, b = LEGS[q], LEGS[(q + 1) % 4]
            p, r = leg_at(*a, z), leg_at(*b, z)
            way = (r - p).normalized()
            drop = V((0, 0, 0.5 if q % 2 else -0.35))
            if z == 11 and q == 0:
                continue  # the way in stays open and high
            parts.append(timber(p - way * 1.5 + drop, r + way * 1.5 + drop, thick, seed=int(z) + q, edge=z < 30))
            if z < 30:
                parts += [lashing(p + drop, way, thick * 0.78, 2, 0.15, 6)]
    for z0, z1 in ((23, 35.4), (36.8, 45.4), (46.8, 52.6)):
        for q in range(4):
            a, b = LEGS[q], LEGS[(q + 1) % 4]
            for p, r in ((leg_at(*a, z0), leg_at(*b, z1)), (leg_at(*b, z0), leg_at(*a, z1))):
                parts.append(cable(p, r, 0, 0.09, C["steel"]))
                if z0 < 40:
                    parts += turnbuckle(p, r, 0.14)
    for q in (1, 2, 3):  # lower crosses, not over the way in
        a, b = LEGS[q], LEGS[(q + 1) % 4]
        for p, r in ((leg_at(*a, 11.6), leg_at(*b, 20.6)), (leg_at(*b, 11.6), leg_at(*a, 20.6))):
            parts.append(cable(p, r, 0, 0.1, C["steel"]))
            parts += turnbuckle(p, r, 0.16)
    # knee braces bent from young stems frame the way in
    for sx in (-1, 1):
        a, b = leg_at(sx, -1, 9.5), leg_at(sx, -1, 20.7)
        parts.append(log([(*a, 0.5), (a.x - sx * 1.2, a.y, 15.5, 0.46), (b.x - sx * 3.6, b.y, 20.6, 0.4)], sides=7, steps=3, seed=40 + sx))
    return parts


def deck(rng):
    """Balcony all round the tower at 22, cut out in the back left where the stair comes up."""
    parts, z = [], DECK - 0.17
    inner = lerp_table(WIDTH, DECK) + 0.9
    n = 23
    step = 2 * HALF / n
    for i in range(n):  # planks lie across the walkway; front and back runs own the corners
        u = -HALF + (i + 0.5) * step
        far = HALF + rng.choice((0, 0, 0.2, -0.15, 0.35))
        parts.append(plank((u, -(inner + far) / 2, z), (step - 0.08, far - inner, 0.34), rng))
        far = STAIR_Y[1] + rng.uniform(-0.1, 0.2) if u > TOP_X else STAIR_Y[0] - 0.2
        parts.append(plank((u, (inner + far) / 2, z), (step - 0.08, far - inner, 0.34), rng))
        if abs(u) < inner:
            for s in (-1, 1):
                far = HALF + rng.choice((0, 0, 0.2, -0.15, 0.35))
                parts.append(plank((s * (inner + far) / 2, u, z), (far - inner, step - 0.08, 0.34), rng))
    m = 11
    for i in range(m):  # inside the tower, with a hole for the shaft
        u = -inner + (i + 0.5) * 2 * inner / m
        if abs(u) < 1.5:
            parts += [plank((u, s * (inner + 1.5) / 2, z), (2 * inner / m - 0.08, inner - 1.5, 0.34), rng) for s in (-1, 1)]
        else:
            parts.append(plank((u, 0, z), (2 * inner / m - 0.08, 2 * inner, 0.34), rng))
    e = HALF - 0.35
    back = {-1: STAIR_Y[0] - 0.3, 1: STAIR_Y[1] - 0.2}
    for s in (-1, 1):
        parts.append(timber((s * 10.7, -e, z - 0.55), (s * 10.7, back[s], z - 0.55), 0.6, 60 + s, 0.75, edge=False))
        parts.append(timber((s * e, -HALF - 0.5, z - 0.6), (s * e, back[s] + 0.3, z - 0.6), 0.65, 70 + s, 0.85))
        parts.append(timber((-e, s * 9.1, z - 0.7), (e, s * 9.1, z - 0.7), 0.6, 64 + s, 0.75))
    parts.append(timber((-HALF - 0.6, -e, z - 0.6), (HALF + 0.6, -e, z - 0.6), 0.65, 73, 0.85))
    parts.append(timber((TOP_X + 0.3, STAIR_Y[1] - 0.4, z - 0.6), (HALF + 0.4, STAIR_Y[1] - 0.4, z - 0.6), 0.65, 74, 0.85))
    for i, (sx, sy) in enumerate(LEGS):  # raking struts from the legs
        low = leg_at(sx, sy, 12.5)
        ends = [(sx * 12.8, sy * 12.8), (sx * e, sy * 4.4), (sx * 4.4, -e if sy < 0 else 9.1)]
        if i == 3:
            ends[0] = (-e, 8.4)
            ends[1] = (-10.7, 2.0)
        for j, (x, y) in enumerate(ends):
            end = V((x, y, z - 0.9))
            parts.append(log([(*low, 0.55), (*(low.lerp(end, 0.45) - V((0, 0, 0.9))), 0.5), (*end, 0.42)], sides=5, steps=1, seed=80 + i * 3 + j))
        a, b = V((sx * 13.2, sy * 13.2 if i != 3 else 8.8, DECK + 0.1)), leg_at(sx, sy, 47)
        parts.append(cable(a, b, 0, 0.11, C["steel"], 4))  # and it hangs from the tower on steel cables
        parts += turnbuckle(a, b, 0.17)
        parts += mat(METAL, [box(a, (0.9, 0.9, 0.3), C["rust"], bevel=0)])
    h, y0, y1 = HALF - 0.45, STAIR_Y[0] - 0.55, STAIR_Y[1] - 0.35
    f = DECK
    parts += rail([(TOP_X - 0.3, y0, f), (2.6, y0, f), (-1.6, y0, f), (-5.8, y0, f), (-10, y0, f), (-h, y0, f), (-h, 4.6, f), (-h, 0, f), (-h, -4.6, f), (-h, -9.2, f), (-h, -h, f), (-9.2, -h, f), (-4.6, -h, f), (0, -h, f), (4.6, -h, f), (9.2, -h, f), (h, -h, f), (h, -9.2, f), (h, -4.6, f), (h, 0, f), (h, 4.6, f), (h, 10, f), (h, y1, f), (TOP_X + 0.4, y1, f)], rng)
    return parts


def flight(a, b, width, rng, count):
    """Open stair from a to b (middle of the lower and the upper edge): planks between two beams."""
    a, b = V(a), V(b)
    parts, run = [], V((b.x - a.x, b.y - a.y, 0))
    yaw = math.degrees(math.atan2(run.y, run.x)) - 90
    side = V((-run.y, run.x, 0)).normalized()
    for i in range(count):
        p = a.lerp(b, (i + 0.5) / count) + V((0, 0, (b.z - a.z) / count / 2 - 0.13))
        parts.append(plank(p, (width + rng.uniform(-0.1, 0.35), run.length / count * 1.12, 0.26), rng, (0, 0, yaw)))
    for s in (-1, 1):
        q = side * s * (width / 2 - 0.35) - V((0, 0, 0.75))
        parts.append(timber(a + q, b + q, 0.4, 100 + s, 1.0, edge=False))
    return parts


def stairs(rng):
    x, y, m = sum(STAIR_X) / 2, sum(STAIR_Y) / 2, LAND
    x0, x1 = STAIR_X[0] + 0.25, STAIR_X[1] - 0.25
    y0, y1 = STAIR_Y[0] + 0.25, STAIR_Y[1] - 0.25
    parts = flight((x, FOOT_Y, 0.1), (x, STAIR_Y[0] - 1.6, m), 6, rng, 12) + flight((STAIR_X[1], y, m), (TOP_X, y, DECK), 6, rng, 12)
    for i in range(6):  # landing
        parts.append(plank((x, STAIR_Y[0] - 1.6 + (i + 0.5) * 7.6 / 6, m - 0.17), (6.2 + rng.uniform(-0.1, 0.3), 7.6 / 6 - 0.08, 0.34), rng))
    for px, py in ((x0, 8.6), (x0, y1), (x1, y1)):
        parts.append(log([(px * 1.05, py * 1.03, -3, 0.62), (px * 1.02, py, 5, 0.52), (px, py, m + 3.6 if px == x0 or py == y1 else m, 0.36)], sides=6, steps=1, seed=int(px * 3 + py)))
    for a, b in (((x0, 8.6), (x0, y1)), ((x0, y1), (x1, y1)), ((x0, 8.6), (x1, 8.6))):
        parts.append(timber((*a, m - 0.75), (*b, m - 0.75), 0.6, int(a[0] + b[1]), 0.8, edge=False))
    parts.append(cable((x0, 8.6, 1), (x0, y1, m - 1), 0, 0.09, C["steel"]))
    parts.append(cable((x0, y1, 1), (x1, y1, m - 1), 0, 0.09, C["steel"]))
    parts.append(log([(TOP_X - 3, y1, -3.5, 0.6), (TOP_X - 2.6, y1 - 0.1, 8, 0.5), (TOP_X - 2.2, y1 - 0.2, DECK - 2.6, 0.4)], sides=6, steps=1, seed=77))
    parts.append(log([(HALF - 1.2, y1 + 0.2, -3.5, 0.66), (HALF - 0.8, y1, 9, 0.55), (HALF - 0.6, y1 - 0.1, DECK - 0.7, 0.45)], sides=6, steps=1, seed=78))
    rise = lambda t: (0.1 + (m - 0.1) * t)
    ends = STAIR_Y[0] - 1.6 - FOOT_Y
    for px in (x0, x1):  # rails of the first flight, the inner one only where the drop begins
        parts += rail([(px, FOOT_Y + ends * t, rise(t) + 0.3) for t in (0.03, 0.27, 0.51, 0.75, 0.98)][0 if px == x0 else 1 :], rng)
    parts += rail([(x0, 8.6, m), (x0, y1, m), (x1, y1, m)], rng)
    parts += rail([(STAIR_X[1] + (TOP_X - STAIR_X[1]) * t, y1, m + m * t + 0.3) for t in (0.02, 0.26, 0.5, 0.74, 0.98)], rng)
    parts += rail([(STAIR_X[1] + (TOP_X - STAIR_X[1]) * t, y0, m + m * t + 0.3) for t in (0.02, 0.2, 0.38, 0.56)], rng)
    parts.append(stone((x, FOOT_Y - 1.0, -0.35), (7.4, 3.0, 1.2), 51, (0, 0, 4)))
    return parts


def cap(rng):
    """Head of the engine: turntable, bearing frames, gear wheel under a roof of leaf shingles, tail with its vane."""
    parts = [mat(METAL, lathe([(4.2, 54.0), (5.0, 54.05), (5.0, 54.5), (4.4, 54.55), (4.4, 54.95), (3.4, 55.0)], C["steel"], 16, [C["soot"], C["rust"], o.worn(C["steel"]), C["metal_dark"], o.worn(C["steel"]), C["steel"]]))[0]]
    for s in (-1, 1):
        parts.append(log([(s * 2.5, -11.6, 56.7, 0.55), (s * 2.7, -8, 55.9, 0.72), (s * 2.8, 0, 55.6, 0.76), (s * 2.7, 8, 56.2, 0.66), (s * 1.5, 19, 59.2, 0.46), (s * 0.5, 31.5, 63.0, 0.3)], sides=7, steps=1, seed=50 + s))
        for y in (-8.2, 3.4):  # bearing frames
            parts.append(timber((s * 2.7, y, 55.8), (s * 0.9, y, 60.6), 0.75, 110 + int(y) + s))
        parts.append(timber((s * 2.7, -3.2, 56.0), (s * 1.0, -8.2, 59.6), 0.5, 120 + s, edge=False))
    for y in (-9.6, -3.4, 3.4, 8.6):
        parts.append(timber((-3.9, y, 56.0), (3.9, y, 56.0), 0.7, 130 + int(y), edge=False))
    for y in (-8.2, 3.4):
        parts += mat(METAL, [box((0, y, 60), (2.6, 1.3, 2.5), C["metal_dark"], bevel=0.2, edge=True), *bolts([(sx * 0.95, y - 0.65, 60 + sz * 0.9) for sx in (-1, 1) for sz in (-1, 1)], (0, -1, 0), 0.17, C["rust"])])
    axle = lathe([(0.78, -5.2), (0.78, -1.0), (0.95, -0.8), (0.95, 0.4), (0.78, 0.6), (0.78, 12.6)], C["steel"], 9)
    parts += put(mat(METAL, axle), (0, 0, 60), pitch=90)
    # gear wheel with wooden teeth, lantern pinion on the vertical shaft
    wheel = mat(WOOD, lathe([(2.75, -0.35), (3.55, -0.35), (3.55, 0.35), (2.75, 0.35), (2.75, -0.35)], tint(LOG, rng, 0.1), 14))
    for i in range(3):
        a = i / 3 * math.pi
        wheel.append(timber((math.cos(a) * 3, math.sin(a) * 3, 0), (-math.cos(a) * 3, -math.sin(a) * 3, 0), 0.5, 140 + i, 0.4, edge=False))
    for i in range(18):
        a = i / 18 * TAU
        wheel += mat(WOOD, box((math.cos(a) * 3.8, math.sin(a) * 3.8, 0), (0.7, 0.42, 0.55), C["canvas"], (0, 0, math.degrees(a)), bevel=0))
    parts += put(wheel, (0, -2.4, 60), pitch=90)
    parts += mat(METAL, lathe([(0.5, 54), (1.35, 54.6), (1.35, 55.0), (0.8, 55.1), (0.8, 56.4), (1.35, 56.5), (1.35, 56.9), (0.4, 57.2)], C["metal_dark"], 10))
    # roof: ridge falls to the back, eaves swing out; ribs carry it
    ridge = lambda y: 66.4 + 1.5 * math.cos((y + 4) * 0.17) - 0.05 * (y + 4)
    half = lambda y: 5.6 - 0.018 * (y + 1.5) ** 2

    def skin(y, v, s, up=0.0):
        """v = 0 ridge .. 1 eave; the slope bulges like the back of a shell."""
        a = v * 1.18
        x = half(y) * (math.sin(a) / math.sin(1.18)) ** 0.9
        z = ridge(y) - 6.2 * (1 - math.cos(a)) / (1 - math.cos(1.18)) * (0.94 + 0.06 * math.cos(y)) - 0.25 * v
        return V((s * (x + up * v), y, z + up * (1 - 0.5 * v)))
    y0, y1 = -10.8, 8.6
    for s in (-1, 1):
        rows = [[skin(y0 + 0.6 + (y1 - y0 - 1.2) * i / 7, v, s, -0.12) for v in (0, 0.3, 0.6, 0.85, 0.97)] for i in range(8)]
        parts.append(mat(WOOD, cloth(rows, 0.12, mix(C["bark"], C["bark_dark"], 0.55)))[0])
        for y in (-9.4, -3.4, 3.0, 7.6):
            pts = [skin(y, v, s, -0.45) for v in (0, 0.35, 0.7, 1.02)]
            parts.append(mat(WOOD, k.tube([(*p, 0.3) for p in pts], tint(LOG, rng, 0.1), sides=4, steps=1))[0])
            parts.append(timber(pts[-1] + V((0, 0, 0.3)), (s * 2.9, y, 56.1), 0.42, 150 + int(y) + s, edge=False))
        for r in range(6):  # shingles from the eave up
            v1 = 1.06 - r * 0.172
            count = 12 + r % 2
            for i in range(count):
                w = (y1 - y0) / count
                y = y0 + (i + 0.5) * w + rng.uniform(-0.08, 0.08)
                if (s, r, i) in ((1, 2, 4), (-1, 1, 8), (-1, 1, 9)):
                    continue  # blown away
                low, high = min(v1 + rng.uniform(-0.03, 0.03), 1.1), max(v1 - 0.25, 0)
                lift = 0.32 + rng.uniform(0, 0.1)
                hw = w * 0.53
                pts = [skin(y - hw * 0.8, high, s, 0.05), skin(y + hw * 0.8, high, s, 0.05), skin(y + hw, low - 0.06, s, lift - 0.06), skin(y + 0.1, low + 0.025, s, lift), skin(y - hw, low - 0.06, s, lift - 0.06)]
                tone = tint(mix(mix(C["olive"], C["bark"], 0.55), SILVER, rng.uniform(0, 0.55)), rng, 0.14)
                if rng.random() < 0.14:
                    tone = mix(tone, C["teal_deep"], 0.5)
                out = V((s * 0.6, 0, 0.8))
                drop = -out * 0.14
                verts = pts + [p + drop for p in pts[2:]]
                dark, light = mix(tone, C["bark_dark"], 0.45), mix(tone, C["canvas"], 0.25)
                faces = [(0, 1, 2, 3, 4), (2, 3, 6, 5), (3, 4, 7, 6)]
                parts.append(mat(WOOD, make(verts, faces, tone, [dark, dark, light, light, light] + [dark] * 3, face_out=out))[0])
    parts.append(log([(0, y0 - 0.75, ridge(y0) + 0.75, 0.2), (0, y0, ridge(y0) + 0.25, 0.42), (0, -2, ridge(-2) + 0.32, 0.46), (0, 4, ridge(4) + 0.3, 0.42), (0, y1 + 0.8, ridge(y1) + 0.4, 0.3)], sides=6, steps=1, seed=57))
    # tail: king post, upper spar, boom, cloth between them, steel cables
    king = V((0, 5.6, 72.6))
    parts.append(log([(0, 5.4, 56.2, 0.5), (0.1, 5.5, 65, 0.45), (*king, 0.26)], sides=6, steps=1, seed=58))
    top = [V((0, 14.6, 66.2)), V((0.1, 22, 69.4)), V((0, 33.4, 75.0))]
    boom = [V((0, 14.6, 60.2)), V((0, 24, 60.6)), V((0, 35.2, 59.0))]
    parts.append(log([(0, 5.6, 63.5, 0.42), *[(*p, r) for p, r in zip(top, (0.4, 0.34, 0.18))]], sides=5, steps=2, seed=59))
    parts.append(log([(0, 14.6, 59.8, 0.3), (0, 24, 60.5, 0.36), (0, 35.6, 58.8, 0.18)], sides=5, steps=1, seed=60))
    parts.append(log([(0, 14.6, 59.4, 0.3), (0, 14.7, 63, 0.3), (0, 14.5, 66.8, 0.26)], sides=6, steps=1, seed=61))
    parts.append(log([(0, 34.3, 58.6, 0.2), (0, 36.6, 66.5, 0.26), (0, 33.2, 75.4, 0.16)], sides=5, steps=2, seed=62))
    rows = []
    for i in range(9):
        t = i / 8
        a, b = V(k.curve([tuple(p) for p in boom], 8)[min(i * 2, 16)]), V(k.curve([tuple(p) for p in top], 8)[min(i * 2, 16)])
        row = []
        for j in range(7):
            q = 0.045 + 0.91 * j / 6
            p = a.lerp(b, q)
            p.y += (1.7 * math.sin(math.pi * q) * t if i == 8 else 1.2 * math.sin(math.pi * q) * t) - (0.35 if i == 8 else 0) + (0.4 if i == 0 else 0)
            p.x += 0.35 * math.sin(t * math.pi) * math.sin(q * math.pi) + 0.12 * math.sin(t * 9)
            row.append(p)
        rows.append(row)
    parts += sheets(rows, [mix(SAIL, C["canvas"], 0.7), mix(SAIL, C["canvas"], 0.25), mix(SAIL, C["canvas"], 0.5), mix(RUSTY, C["canvas"], 0.22)], 0.14)
    parts += patch(rows, 2, 3, 3, 5, mix(C["teal_deep"], C["canvas"], 0.35), 0.14)
    for t in (2, 4, 6):  # battens
        parts.append(mat(WOOD, k.tube([(*(rows[t][0] + V((-0.16, 0, 0))), 0.13), (*(rows[t][3] + V((-0.18, 0, 0))), 0.15), (*(rows[t][6] + V((-0.16, 0, 0))), 0.13)], tint(LOG, rng, 0.1), sides=4, steps=2))[0])
    for i in range(1, 8):  # laced to the spars
        for j, spar in ((0, boom), (6, top)):
            q = V(k.curve([tuple(p) for p in spar], 8)[min(i * 2, 16)])
            parts.append(hoop(q, (0, 1, 0.25 if j else 0), 0.38 - 0.012 * i))
    parts += [cable(king - V((0, 0, 0.5)), top[2] - V((0, 1, 0.6)), 0.3, 0.08, C["steel"], 3, 4), cable(king - V((0, 0, 0.9)), top[1], 0.2, 0.08, C["steel"], 3, 3)]
    parts += [cable((s * 2.6, 8, 56.3), (0, 34.6, 60.0), 0, 0.07, C["steel"]) for s in (-1, 1)] + [cable(king - V((0, 0, 0.5)), (0, y0 - 0.6, ridge(y0) + 0.8), 0.2, 0.08, C["steel"], 3, 4)]
    parts += lantern((0, y0 - 0.55, ridge(y0) + 0.55), 1.1)
    # lightning rod with three vane cups
    parts += mat(METAL, [rod(king - V((0, 0, 0.6)), king + V((0, 0, 3.4)), 0.09, C["metal_dark"], 5)])
    return parts


def generator(rng):
    """Researchers' machine at the foot: the wooden shaft ends in a gearbox, below it the alternator on a steel cradle."""
    parts = [stone((x, y, -0.4), (5.2, 4.8, 2.6), 60 + i, (0, 0, 40 * i), worn=0) for i, (x, y) in enumerate(((-2.4, -2.2), (2.5, -2.0), (2.2, 2.5), (-2.4, 2.3)))]
    metal = [o.slab([(-3.9, -3.2), (-3.2, -3.9), (3.2, -3.9), (3.9, -3.2), (3.9, 3.2), (3.2, 3.9), (-3.2, 3.9), (-3.9, 3.2)], 0.9, 0.35, C["metal_dark"], 0.08, 0.25)]
    for i in range(4):
        a = math.radians(45 + 90 * i)
        x, y = math.cos(a) * 4.0, math.sin(a) * 4.0
        metal += [beam((x, y, 1.1), (x * 0.82, y * 0.82, 7.4), 0.55, C["metal_dark"], edge=True), box((x, y, 1.2), (1.3, 1.3, 0.35), C["metal_dark"], (0, 0, 45), bevel=0.06)]
        b = math.radians(135 + 90 * i)
        metal.append(beam((x * 0.84, y * 0.84, 7.1), (math.cos(b) * 3.36, math.sin(b) * 3.36, 7.1), 0.45, C["metal_dark"], bevel=0.04))
        if i != 2:
            metal.append(beam((x * 0.99, y * 0.99, 1.6), (math.cos(b) * 3.4, math.sin(b) * 3.4, 6.7), 0.16, C["steel"], bevel=0))
    metal.append(lathe([(2.5, 1.25), (2.7, 1.5), (2.7, 2.0), (2.35, 2.15), (2.35, 4.9), (2.7, 5.05), (2.7, 5.5), (1.9, 5.9), (1.5, 6.6), (1.5, 7.2), (0.9, 7.5), (0.9, 8.6), (0.3, 8.7)], C["metal"], 16,
                       [C["metal_dark"], C["metal_dark"], o.worn(C["metal"]), C["soot"], C["soot"], C["metal"], o.worn(C["metal"]), C["metal"], C["metal_dark"], C["metal_dark"], C["steel"], C["rust"], C["steel"]]))
    for i in range(18):  # cooling fins round the winding
        a = (i + 0.5) / 18 * TAU
        metal.append(box((math.cos(a) * 2.5, math.sin(a) * 2.5, 3.5), (0.55, 0.16, 2.75), tint(C["metal"], rng, 0.07), (0, 0, math.degrees(a)), bevel=0))
    # control cabinet towards the way in, old orange door
    cab = [box((0, 0, 2.6), (2.7, 1.5, 4.4), C["metal"], bevel=0.12, edge=True), box((0, 0, 0.3), (2.3, 1.2, 0.6), C["metal_dark"], bevel=0), o.panel([(-1.15, -0.76, 0.7), (1.15, -0.76, 0.7), (1.15, -0.76, 3.0), (-1.15, -0.76, 3.0)], C["paint"], 0.1, 0.02, 0.04, 0.14, out=(0, -1, 0)), box((0, -0.3, 4.95), (3.1, 2.3, 0.22), C["metal_dark"], (9, 0, 0), bevel=0.05), rod((0.85, -0.98, 1.6), (0.85, -0.98, 2.2), 0.08, C["metal_dark"], 5)]
    cab += [o.chip((-0.7, -0.875, 1.0), 0.3, 3), o.chip((0.6, -0.875, 2.7), 0.2, 5)]
    cab += put(o.louvre(1.6, 1.0, 5, C["metal_dark"]), (1.36, 0, 2.6), yaw=90)
    cab += mat(GLOW, make([(-0.95, -0.84, 3.45), (0.2, -0.84, 3.45), (0.2, -0.84, 4.25), (-0.95, -0.84, 4.25)], [(0, 1, 2, 3)], mix(C["teal"], C["glow"], 0.55), face_out=(0, -1, 0)))
    cab += [box((-0.37, -0.76, 3.85), (1.45, 0.1, 1.1), C["soot"], bevel=0)] + [rod((0.65 + 0.4 * i, -0.72, 4.0), (0.65 + 0.4 * i, -0.86, 4.0), 0.13, C["metal_dark"] if i else C["paint"], 6) for i in range(2)]
    cab = flat(cab)
    for ob in cab:
        ob["mat"] = ob.get("mat", METAL)
    parts += put(cab, (4.6, -4.4, 0.35), yaw=28)
    metal += [tube([(3.9, -3.4, 1.0), (3.4, -3.0, 0.9), (2.9, -2.0, 1.4), (2.4, -1.2, 1.6)], 0.16, C["rubber"], 5, 2)]
    parts += mat(METAL, metal)
    # main shaft: turned log in three lengths with steel couplings
    parts.append(log([(0, 0, 8.4, 0.5), (0.04, 0, 20, 0.56), (0, 0.04, 36, 0.52), (0, 0, 54.6, 0.48)], sides=7, steps=1, seed=70, depth=0.05))
    for z in (9.3, 24.5, 39.5, 53.2):
        parts += mat(METAL, lathe([(0.5, z - 0.8), (0.85, z - 0.7), (0.85, z - 0.1), (1.1, z - 0.08), (1.1, z + 0.08), (0.85, z + 0.1), (0.85, z + 0.7), (0.5, z + 0.8)], C["steel"], 9))
    for z in (21.2, 36.0, 46.0):  # guide bearings between the ring beams
        w = lerp_table(WIDTH, z)
        parts.append(timber((-w, 0.9, z - 0.3), (w, 0.9, z - 0.3), 0.55, 160 + int(z), edge=False))
        parts.append(timber((-w, -0.9, z - 0.3), (w, -0.9, z - 0.3), 0.55, 170 + int(z), edge=False))
        parts += mat(METAL, [box((0, 0, z - 0.1), (2.0, 2.6, 0.6), C["metal_dark"], bevel=0.08)])
    return parts


def yard(rng):
    """Flat stones trodden into the grass, wind break of boards at the weather side."""
    parts = []
    spots = [(-1.5, -15.5, 4.2), (3.0, -14.2, 3.4), (-5.2, -13.4, 3.2), (0.6, -11.4, 3.8), (-3.4, -9.8, 3.0), (4.0, -9.8, 3.0), (0.4, -7.6, 3.2), (-8.4, -11.8, 3.0), (1.0, -19.0, 3.6), (-3.2, -19.2, 2.6), (7.0, -12.4, 2.4), (-12.4, -11.6, 3.2), (-1.0, -22.2, 2.6)]
    for i, (x, y, r) in enumerate(spots):
        n = rng.choice((5, 6, 6, 7))
        turn = rng.uniform(0, TAU)
        pts = [(x + math.cos(turn + q / n * TAU) * r * rng.uniform(0.42, 0.56), y + math.sin(turn + q / n * TAU) * r * rng.uniform(0.38, 0.52)) for q in range(n)]
        shade = tint(mix(C["rock"], C["rock_light"], rng.uniform(0, 0.5)), rng, 0.1)
        parts.append(mat(STONE, slab(pts, -0.4, 0.4 + rng.uniform(0.1, 0.24), shade, 0.13, 0.3, mix(shade, C["rock_light"], 0.4)))[0])
    a, b = leg_at(1, 1, 0) + V((-0.6, 0, 0)), leg_at(-1, 1, 0)
    for i in range(15):  # boards nailed to two rails in the back
        t = (i + 0.5) / 15
        p = a.lerp(b, t)
        if i in (9,):
            continue
        h = 7.4 + 1.1 * math.sin(i * 1.7) + rng.uniform(-0.5, 0.5)
        parts.append(plank((p.x, p.y - 0.5 - h * 0.045, h / 2 - 0.3), (1.28, 0.24, h), rng, (5, 0, 0)))
    for z in (2.2, 6.0):
        parts.append(timber(leg_at(1, 1, z), leg_at(-1, 1, z), 0.45, 180 + int(z), edge=False))
    return parts


def deck_things(rng):
    """What the sail mender left on the balcony: a torn sail over a trestle, a spare roll, the hoist with its basket."""
    f = DECK
    parts = []
    # trestle with the torn sail, right side of the balcony
    x, y = 10.6, -3.4
    for s in (-1, 1):
        for q in (-1, 1):
            parts.append(timber((x + q * 0.9, y + s * 2.6, f), (x, y + s * 2.4, f + 3.0), 0.28, 200 + s + q, edge=False))
    parts.append(log([(x, y - 3.7, f + 3.1, 0.22), (x, y, f + 3.0, 0.26), (x, y + 3.8, f + 3.15, 0.2)], sides=6, steps=1, seed=90))
    rows = []
    for i in range(7):
        yy = y - 2.7 + i * 0.85
        d = 0.12 * math.sin(i * 2.1)
        rows.append([(x - 1.5 - d, yy, f + 0.12), (x - 1.15 + d, yy, f + 0.9 + d), (x - 0.42, yy, f + 2.7), (x, yy, f + 3.32), (x + 0.42, yy, f + 2.7), (x + 0.8 - d, yy + 0.1, f + 1.5 - 0.3 * math.sin(i)), (x + 1.0 + d, yy + 0.2, f + 0.8 - 0.4 * math.sin(i))])
    parts.append(mat(FABRIC, cloth(rows, 0.1, SAIL, lambda t, q: RUSTY if 0.3 < t < 0.7 and 0.05 < q < 0.42 else mix(SAIL, C["canvas"], 0.5 * abs(math.sin(t * 9)))))[0])
    # spare sail, rolled and tied, along the left rail
    roll = k.tube([(-12.6, -9.0, f + 0.55, 0.25), (-12.5, -8.4, f + 0.6, 0.52), (-12.6, -5, f + 0.62, 0.6), (-12.5, -1.6, f + 0.6, 0.55), (-12.6, -0.8, f + 0.5, 0.3)], SAIL, sides=8, steps=2)
    recolor(roll, lambda p, c: mix(c, C["canvas"], 0.4 + 0.5 * math.sin(p.y * 5 + p.x * 9)))
    parts += mat(FABRIC, roll) + [lashing((-12.55, yy, f + 0.61), (0, 1, 0), 0.6, 2, 0.1, 8) for yy in (-7.4, -4.6, -2.2)]
    # hoist: jib over the front right corner, windlass, basket on the way up
    parts.append(log([(9.6, -11.2, f, 0.34), (9.8, -11.4, f + 5, 0.32), (11.2, -13.0, f + 7.4, 0.28), (13.4, -15.4, f + 8.3, 0.2)], sides=7, steps=2, seed=91))
    parts.append(log([(9.7, -11.3, f + 3.6, 0.2), (12.0, -13.9, f + 7.6, 0.18)], sides=5, steps=1, seed=92))
    drum = mat(WOOD, lathe([(0.75, -1.1), (0.75, -0.95), (0.4, -0.9), (0.4, 0.9), (0.75, 0.95), (0.75, 1.1), (0, 1.1)], tint(LOG, rng, 0.1), 9)) + [lashing((0, 0, 0), (0, 0, 1), 0.42, 5, 0.13, 8)] + mat(METAL, [rod((0, 0, 1.1), (0, 0, 1.5), 0.12, C["steel"], 5), beam((0, 0, 1.45), (0.9, 0, 1.45), 0.16, C["steel"], bevel=0), rod((0.9, 0, 1.4), (0.9, 0, 2.1), 0.12, C["bark"], 5)])
    parts += put(drum, (8.6, -10.2, f + 1.9), yaw=45, pitch=90)
    parts += [timber((8.6 + s * 0.85, -10.2 - s * 0.85, f), (8.6 + s * 0.85, -10.2 - s * 0.85, f + 2.4), 0.3, 210 + s, edge=False) for s in (-1, 1)]
    parts += [rope((8.7, -10.5, f + 2.2), (13.3, -15.3, f + 8.2), 0.0, 0.07, 1), rope((13.3, -15.4, f + 8.2), (13.3, -15.4, 13.2), 0, 0.07, 1)]
    weave = [mix(C["canvas"], C["bark"], 0.25 if i % 2 else 0.6) for i in range(9)]
    basket = lathe([(0.7, 0), (1.05, 0.2), (1.12, 0.5), (1.25, 0.8), (1.27, 1.1), (1.38, 1.4), (1.4, 1.7), (1.3, 1.72), (0.9, 0.5)], C["canvas"], 8, weave)
    parts += put(mat(FABRIC, basket), (13.3, -15.4, 9.6)) + [rope((13.3 + math.cos(a) * 1.3, -15.4 + math.sin(a) * 1.3, 11.3), (13.3, -15.4, 13.2), 0, 0.05, 1, 3) for a in (0.3, 2.4, 4.5)]
    # ladder to the head, on the back right leg
    p, q = leg_at(1, 1, DECK) + V((-1.6, -0.6, 0)), leg_at(1, 1, 53) + V((-1.0, -0.3, 0))
    for s in (-1, 1):
        parts.append(mat(METAL, rod(p + V((s * 0.75, 0, 0)), q + V((s * 0.75, 0, 0)), 0.1, C["steel"], 4))[0])
    for i in range(17):
        m = p.lerp(q, (i + 0.5) / 17)
        parts.append(mat(METAL, rod(m - V((0.75, 0, 0)), m + V((0.75, 0, 0)), 0.07, C["steel"], 3))[0])
    # storm lamps
    for at in ((-10.6, -13.2, f + 6.4), (-9.2, FOOT_Y + 0.2, 6.3)):
        base = V((at[0], at[1], at[2] - (6.4 if at[2] > 20 else 6.3)))
        way = V((1.3, 0, 0))
        parts.append(log([(*base, 0.24), (*(base + V((0.1, 0, 4))), 0.22), (*(V(at) + V((0.2, 0, 0.5))), 0.18), (*(V(at) + way + V((0, 0, 0.35))), 0.12)], sides=6, steps=2, seed=int(at[2])))
        parts += lantern(V(at) + way * 0.95 + V((0, 0, 0.35)))
    parts += lantern((1.2, leg_at(1, -1, 11).y + 0.6, 20.3), 1.0)
    return parts


def cable_run(rng):
    """Power leaves the cabinet, climbs the front right leg to insulators and swings over to its pole."""
    foot, leg = V((5.3, -4.0, 3.6)), leg_at(1, -1, 14)
    pole = V((*POLE, 12))
    side = V((0.95, 0, 0))
    parts = mat(METAL, [tube([(5.9, -3.9, 2.4), (6.8, -4.3, 0.5), (8.4, -6.4, 0.15), (9.9, -8.4, 1.2), tuple(leg_at(1, -1, 6) + V((0.4, 1.3, 0))), tuple(leg + V((0.9, 0.5, 0)))], 0.2, C["rubber"], 5, 2)])
    parts += mat(METAL, [beam(leg + V((-0.3, 0, 0.4)), leg + V((2.6, 0, 0.6)), 0.3, C["metal_dark"], bevel=0.03)])
    for i, x in enumerate((1.4, 2.3)):
        p = leg + V((x, 0, 0.7))
        parts += put(mat(METAL, insulator()), p)
        end = pole + V((-1.3 if i == 0 else 1.3, 0, 0.75))
        parts.append(mat(METAL, hang(p + V((0, 0, 0.6)), end, 1.1 + i * 0.3, 0.09, C["rubber"], 3, 5))[0])
        parts.append(mat(METAL, hang(leg + V((0.9, 0.5, 0)), p + V((0, 0, 0.6)), 0.3, 0.09, C["rubber"], 3, 3))[0])
    return parts + put(pole_parts(rng), (*POLE, 0))


POLE = (18.6, -1.5)


def insulator():
    return lathe([(0.12, -0.15), (0.12, 0.1), (0.3, 0.14), (0.16, 0.3), (0.27, 0.36), (0.14, 0.52), (0.2, 0.6), (0, 0.72)], C["metal"], 5, [C["rust"], C["rust"], C["metal"], C["steel"], C["metal"], C["steel"], C["metal"], C["metal"]])


def pole_parts(rng):
    """Crooked trunk with a bolted cross arm; stands in a ring of stones."""
    parts = [log([(0, 0.1, -1.5, 0.52), (0.1, 0, 3, 0.46), (-0.12, 0.05, 7.5, 0.4), (0, 0, 12.9, 0.3)], sides=8, steps=2, seed=95)]
    parts.append(timber((-1.9, -0.32, 12.15), (1.9, -0.32, 11.95), 0.36, 220, 0.42))
    parts += mat(METAL, [beam((-1.3, -0.3, 12.0), (0, -0.25, 10.4), 0.13, C["steel"], bevel=0), beam((1.3, -0.3, 11.9), (0, -0.25, 10.4), 0.13, C["steel"], bevel=0), *bolts([(0, -0.52, 12.05)], (0, -1, 0), 0.17, C["rust"])])
    for x in (-1.3, 1.3):
        parts += put(mat(METAL, insulator()), (x, -0.32, 12.25))
    parts.append(collar((-0.02, 0.03, 9.4), (0, 0, 1), 0.38, 0.4, C["steel"], METAL, 8, 0.05))
    parts += [stone((math.cos(a) * 0.95, math.sin(a) * 0.95, 0.05), (1.3, 1.0, 1.0), 300 + i, (4, 8, math.degrees(a)), worn=0) for i, a in enumerate((0.3, 1.6, 2.7, 3.9, 5.2))]
    return parts


def creeper(paths, seed, size=1.0, step=0.55):
    """Climbing plant: stems in the bark, leaves in pairs that look outwards."""
    skin = fl.Skin(seed)
    rng = skin.rng
    tones = (C["teal_deep"], C["teal"], mix(C["teal"], C["olive"], 0.6))
    for path, outward in paths:
        points = k.curve([tuple(p) for p in path], 5)
        skin.stick([(p, 0.13 * (1 - 0.7 * i / len(points)) + 0.02) for i, p in enumerate(points)], mix(C["bark"], C["olive"], 0.4))
        far = 0.0
        for a, b in zip(points, points[1:]):
            way = (b - a).normalized()
            far += (b - a).length
            while far > step:
                far -= step
                p = a.lerp(b, rng.random())
                out = outward(p)
                side = way.cross(out).normalized()
                for s in rng.sample((-1, 1), rng.choice((1, 2))):
                    d = (side * s + way * rng.uniform(-0.2, 0.7) + out * rng.uniform(0.15, 0.5)).normalized()
                    long = size * rng.uniform(0.7, 1.35)
                    skin.leaf(p + out * 0.1, d, (out + V((0, 0, 0.5))).normalized(), long, long * 0.72, tones[0], tones[rng.choice((1, 1, 2))], p - out * 1.2, broad=long > 1.0 * size, droop=0.25)
    return skin.object("Leaves")


def on_leg(q, z0, z1, turns, start, seed):
    """Stem that winds up a leg."""
    rng = random.Random(seed)
    path = []
    for i in range(9):
        z = z0 + (z1 - z0) * i / 8
        a = start + turns * i / 8 + rng.uniform(-0.3, 0.3)
        c = leg_at(*LEGS[q], z)
        path.append(c + V((math.cos(a), math.sin(a), 0)) * (1.5 - 0.02 * z))
    return path, lambda p: V((p.x - leg_at(*LEGS[q], p.z).x, p.y - leg_at(*LEGS[q], p.z).y, 0)).normalized()


def windworks():
    rng = random.Random(4)
    parts = trestle(rng) + deck(rng) + stairs(rng) + cap(rng) + generator(rng) + yard(rng) + deck_things(rng) + cable_run(rng)
    dust([p for p in flat(parts) if p.get("mat") == WOOD], -0.5, 3.0, "earth", 0.45)
    out = done(parts, reach=4, ground=0.0, shade=0.62)
    out[LEAVES] = creeper([on_leg(1, 0, 17, 5.0, 4.4, 1), on_leg(1, 0, 11, -3.4, 5.4, 2), on_leg(2, 0, 20, 4.0, 0.5, 3), on_leg(2, 0, 13, -3.0, 1.4, 4)], 5, 1.4, 1.15)
    return out


# ---------------------------------------------------------------- the rotor

def sail_grid(i, rng):
    """Jib between spar i and the next: long side on the spar, the free corner sheeted to the neighbour. Returns rows of points."""
    a = i / SPARS * TAU + SPAR_TURN
    u, v = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
    q = math.radians(35.5 + rng.uniform(-1, 1))
    clew = (u * math.cos(q) + v * math.sin(q)) * (20.6 + rng.uniform(-0.6, 0.6)) + V((0, 1.5, 0))
    tip, root = u * (SPAR - 1.4) + V((0, -0.45, 0)) + v * 0.3, u * 4.6 + V((0, -0.6, 0)) + v * 0.3
    middle = (tip + root + clew) / 3
    rows, ni, nj = [], 9, 7
    for r in range(ni):
        s = r / (ni - 1)
        row = []
        for c in range(nj):
            t = c / (nj - 1) * 0.965
            luff = root.lerp(tip, s)
            p = luff.lerp(clew, t)
            edge = abs(2 * s - 1) ** 3
            p = p.lerp(middle, 0.62 * t * (1 - t) * edge)  # hollow free edges
            p.y += 3.1 * math.sin(math.pi * min(t * 1.05, 1)) ** 0.8 * math.sin(math.pi * (0.08 + 0.84 * s)) * (1 - 0.2 * t) + 0.1 * math.sin(s * 19 + t * 4 + i)
            row.append(p)
        rows.append(row)
    return rows, clew, u, v


SPAR_TURN = math.radians(11)
FURLED = 5


def windworks_rotor():
    """Eight spars, seven jibs, one furled because it tore. Bowsprit with steel stays; origin on the axle, front is -Y."""
    rng = random.Random(9)
    parts = []
    tip = V((0, -9.4, 0))
    hub = lathe([(0.9, 1.6), (1.7, 1.45), (1.7, 1.0), (2.5, 0.8), (2.5, -1.4), (1.8, -1.7), (1.5, -2.6), (0.7, -2.8)], C["metal_dark"], 12, [C["soot"], C["rust"], C["metal_dark"], o.worn(C["metal_dark"]), o.worn(C["metal_dark"]), C["metal_dark"], C["steel"], C["metal_dark"]])
    parts += mat(METAL, warp_axis(hub))
    parts.append(log([(0, -2, 0, 0.72), (0.05, -5.5, 0.05, 0.55), (*tip, 0.3)], sides=8, steps=2, seed=1))
    parts += mat(METAL, warp_axis(lathe([(0.3, 8.6), (0.55, 8.7), (0.55, 9.3), (0.3, 9.5), (0, 9.9)], C["rust"], 9)))
    ends = []
    for i in range(SPARS):
        a = i / SPARS * TAU + SPAR_TURN
        u, v = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        long = SPAR + rng.uniform(-0.5, 0.35)
        bow = rng.uniform(-0.25, 0.25)
        parts.append(log([(*(u * 1.2), 0.56), (*(u * 9 + v * bow), 0.5), (*(u * 18 + v * bow * 1.4 + V((0, 0.2, 0))), 0.4), (*(u * long + V((0, 0.5, 0))), 0.2)], sides=7, steps=2, seed=10 + i, color=tint(LOG, rng, 0.14)))
        parts += mat(METAL, [collar(u * 3.0, u, 0.6, 1.5, C["metal_dark"], METAL, 8, 0.12)])
        parts += [lashing(u * 11.8 + v * bow, u, 0.46, 3, 0.16, 6)]
        ends.append(u * (long - 0.5) + V((0, 0.4, 0)))
        parts.append(cable(tip + V((0, 0.3, 0)), u * 19.5 + V((0, -0.2, 0)), 0, 0.08, C["steel"]))
        parts.append(cable(tip + V((0, 0.6, 0)), u * 10.5 + V((0, -0.3, 0)), 0, 0.07, C["steel"]))
    for a, b in zip(ends, ends[1:] + ends[:1]):
        parts.append(cable(a, b, 0, 0.08, C["steel"]))
    for i in range(SPARS):
        rows, clew, u, v = sail_grid(i, rng)
        if i == FURLED:
            pts = [(4.4, 0.2), (5.4, 0.62), (9, 0.95), (13, 0.78), (17.5, 1.0), (21.5, 0.72), (25, 0.5), (27, 0.2)]
            roll = k.tube([(*(u * r + v * 0.35 + V((0, -0.35, 0))), w) for r, w in pts], SAIL, sides=8, steps=3)
            recolor(roll, lambda p, c: mix(c, C["bark_dark"], 0.18 + 0.22 * math.sin(p.dot(u) * 1.1 + 5 * math.atan2(p.y, p.dot(v)))))
            parts += mat(FABRIC, roll) + [lashing(u * r + v * 0.3 + V((0, -0.3, 0)), u, w, 2, 0.12, 8) for r, w in ((6.6, 0.85), (11, 0.9), (15.2, 0.95), (19.5, 0.92), (23.5, 0.68))]
            flap = [[u * (12.4 + 0.9 * c) + v * (0.8 + 0.75 * r) + V((0, 0.3 + 0.3 * math.sin(r * 1.7 + c), 0)) + u * 0.25 * math.sin(r * 2 + c * 3) for c in range(4)] for r in range(5)]
            parts.append(mat(FABRIC, cloth(flap, 0.1, mix(SAIL, C["canvas"], 0.5)))[0])
            continue
        old = rng.uniform(0, 0.45)
        tones = [mix(SAIL, C["canvas"], min(old + rng.uniform(-0.12, 0.3), 1)) for _ in range(4)]
        if i == 2:
            tones[2] = mix(RUSTY, C["canvas"], 0.3)
        if i == 6:
            tones[1] = mix(C["teal_deep"], C["canvas"], 0.38)
        parts += sheets(rows, tones, 0.13)
        if i in (0, 3, 7):
            r, c = {0: (1, 2), 3: (5, 1), 7: (3, 3)}[i]
            parts += patch(rows, r, r + 1, c, c + 2, mix(RUSTY, C["canvas"], 0.35) if i == 7 else mix(C["bark"], C["canvas"], 0.5), 0.13)
        for r in range(7):  # hoops on the spar
            parts.append(hoop(u * (5.2 + (SPAR - 7.2) * r / 6) + V((0, -0.05, 0)), u, 0.55 - 0.03 * r))
        nxt = (i + 1) / SPARS * TAU + SPAR_TURN
        parts.append(rope(rows[4][-1], V((math.cos(nxt), 0, math.sin(nxt))) * 20.8, 0.0, 0.1, 1))
        parts.append(rope(rows[4][-1], V((math.cos(nxt), 0, math.sin(nxt))) * 15.5, 0.0, 0.07, 1))
        # bolt rope along the two free edges
        for r in (0, 8):
            parts.append(mat(FABRIC, k.tube([(*p, 0.1) for p in rows[r][::2]], ROPE, sides=3, steps=1))[0])
    return done(parts, reach=5, ground=0.0, shade=0.5)


def warp_axis(ob):
    """Lathe axis z -> -y."""
    ob.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    return ob


def windworks_far():
    """The tower for the distance, without the rotor."""
    parts = []
    for sx, sy in LEGS:
        for z0, z1 in ((-1.5, 7), (7, 22), (22, 54)):
            parts.append(rod(leg_at(sx, sy, z0), leg_at(sx, sy, z1), 1.5 - z0 * 0.022, LOG, 4, end=1.5 - z1 * 0.016))
        parts.append(rod(leg_at(sx, sy, 13), (sx * 12.5, sy * (12.5 if (sx, sy) != (-1, 1) else 8), DECK - 1), 0.6, LOG, 3))
    for z in (11, 36, 46):
        for q in range(4):
            if z != 11 or q:
                parts.append(rod(leg_at(*LEGS[q], z), leg_at(*LEGS[(q + 1) % 4], z), 0.5, LOG, 3))
    parts += [rod((0, 0, 1), (0, 0, 54), 0.6, LOG, 3), rod((0, 0, 0.5), (0, 0, 7), 2.9, C["steel"], 6, end=2.2)]
    parts.append(box((0, -0.9, DECK - 0.6), (2 * HALF, 26.6, 1.3), mix(LOG, SILVER, 0.4), bevel=0))
    parts.append(box((10.3, 13.9, DECK - 0.6), (7.8, 3.0, 1.3), mix(LOG, SILVER, 0.4), bevel=0))
    e = HALF - 0.45
    for a, b in (((-e, -e), (e, -e)), ((e, -e), (e, 15)), ((-e, -e), (-e, 9)), ((-e, 9), (e, 9))):
        parts.append(beam((*a, DECK + 3.2), (*b, DECK + 3.2), 0.4, SILVER, bevel=0))
        for t in (0, 0.33, 0.66):
            p = V((*a, DECK)).lerp(V((*b, DECK)), t)
            parts.append(rod(p, p + V((0, 0, 3.2)), 0.25, LOG, 3))
    x, y = sum(STAIR_X) / 2, sum(STAIR_Y) / 2
    parts += [beam((x, FOOT_Y, -0.4), (x, 8, LAND - 0.4), 6, LOG, 0.8, bevel=0), beam((STAIR_X[1], y, LAND - 0.4), (TOP_X, y, DECK - 0.4), 0.8, LOG, 6, bevel=0), box((x, 11.8, LAND - 0.4), (6, 7.6, 0.8), LOG, bevel=0)]
    parts += [rod((STAIR_X[0] + 0.3, yy, -3), (STAIR_X[0] + 0.3, yy, LAND + 3), 0.5, LOG, 3) for yy in (8.6, 15.2)] + [rod((HALF - 1, 15.2, -3), (HALF - 1, 15.2, DECK), 0.6, LOG, 3)]
    shingle = mix(mix(C["olive"], C["bark"], 0.55), SILVER, 0.3)
    outline = [(-5.7, 60.6), (-4.6, 64.0), (0, 67.6), (4.6, 64.0), (5.7, 60.6)]
    n = len(outline)
    parts.append(make([(x_, yy, z + dz) for yy, dz in ((-10.8, 0), (8.6, -1.6)) for x_, z in outline], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n)), tuple(range(n, 2 * n))] + [(0, n - 1, 2 * n - 1, n)], shingle))
    parts += [rod((0, 0, 54), (0, 0, 56), 5.0, C["metal_dark"], 6), box((0, 0, 58), (5.6, 17, 4.5), C["bark_dark"], bevel=0), rod((0, -8, 60), (0, -13, 60), 0.9, C["metal_dark"], 4)]
    parts += [rod((s * 2.5, 6, 56.2), (0, 35, 60), 0.5, LOG, 3) for s in (-1, 1)] + [rod((0, 6, 63.5), (0, 33.4, 75), 0.4, LOG, 3), rod((0, 5.5, 60), (0, 5.6, 76), 0.4, LOG, 3), rod((0, 34.5, 58.6), (0, 33.4, 75.4), 0.35, LOG, 3)]
    vane = [(0, 14.6, 60.4), (0, 14.6, 66), (0, 28.5, 72.2), (0, 28.5, 60.2), (0, 35.8, 66.6), (0, 33.2, 74.6), (0, 34.6, 59.2)]
    cream, rust = mix(SAIL, C["canvas"], 0.4), mix(RUSTY, C["canvas"], 0.22)
    for s in (-1, 1):
        shift = [V(p) + V((0.08 * s, 0, 0)) for p in vane]
        parts.append(make([shift[i] for i in (0, 1, 2, 3)], [(0, 1, 2, 3)], cream, face_out=(s, 0, 0)))
        parts.append(make([shift[i] for i in (3, 2, 5, 4, 6)], [(0, 1, 2, 3, 4)], rust, face_out=(s, 0, 0)))
    parts += [log([(9.7, -11.3, DECK, 0.34), (11, -12.8, DECK + 7.2, 0.3), (13.4, -15.4, DECK + 8.3, 0.25)], sides=3, steps=1), rod((*POLE, -1), (*POLE, 12.8), 0.45, LOG, 3), beam((POLE[0] - 1.8, POLE[1], 12.1), (POLE[0] + 1.8, POLE[1], 12.1), 0.35, LOG, bevel=0)]
    return one_mesh(parts, 700, "windworks_far")


def windworks_rotor_far():
    rng = random.Random(9)
    parts = [warp_axis(lathe([(2.2, 1.2), (2.4, -1.4), (0.7, -2.8)], C["metal_dark"], 6)), rod((0, 0, 0), (0, -9.5, 0), 0.7, LOG, 4, end=0.35)]
    for i in range(SPARS):
        rows, clew, u, v = sail_grid(i, rng)
        parts.append(rod(u * 1, u * SPAR + V((0, 0.5, 0)), 0.55, LOG, 3, end=0.28))
        if i == FURLED:
            parts.append(rod(u * 4.6 + v * 0.35, u * 26 + v * 0.35, 1.0, SAIL, 4, end=0.6))
            continue
        some = [[rows[r][c] for c in (0, 3, 6)] for r in (0, 2, 4, 6, 8)]
        tones = [mix(SAIL, C["canvas"], 0.3)] * 4
        if i == 2:
            tones[2] = mix(RUSTY, C["canvas"], 0.3)
        if i == 6:
            tones[1] = mix(C["teal_deep"], C["canvas"], 0.38)
        parts += sheets(some, tones, 0.2)
    return one_mesh(parts, 700, "windworks_rotor_far", shade=0.4)


# ---------------------------------------------------------------- sunstalk

SEED_DARK, SEED = mix(C["bark_dark"], k.rgb(70, 40, 34), 0.5), mix(C["paint"], C["canvas"], 0.5)
HUSK = mix(C["canvas"], C["bark"], 0.35)
DRY = k.rgb(156, 148, 92)


def blade(path, side, width, thick, colors, shape=None, curl=0.0, material=WOOD):
    """Closed leaf with a keel: 8 triangles a step. `side` is the direction across, `curl` lifts the borders."""
    path = [V(p) for p in path]
    n = len(path) - 1
    shape = shape or (lambda t: math.sin(math.pi * min(0.12 + 0.88 * t, 1)) ** 0.7)
    verts, faces, paints = [], [], []
    for i, p in enumerate(path):
        t = i / n
        ahead = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
        across = (V(side) - ahead * ahead.dot(V(side))).normalized()
        up = across.cross(ahead).normalized()
        c = fl.ramp(colors, t)
        if i == n:
            verts.append(p)
            paints.append(c)
            break
        w = width / 2 * max(shape(t), 0.06)
        verts += [p - across * w + up * curl * w, p + up * thick * 0.35, p + across * w + up * curl * w, p - up * thick * 0.65]
        paints += [mix(c, C["canvas"], 0.3), c, mix(c, C["canvas"], 0.3), mix(c, C["bark_dark"], 0.35)]
    for i in range(n - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces += [((n - 1) * 4 + j, (n - 1) * 4 + (j + 1) % 4, n * 4) for j in range(4)] + [(3, 2, 1, 0)]
    return mat(material, make(verts, faces, paints[0], paints, name="Blade"))[0]


def frame_of(at, way):
    return Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4()


def seed_head(at, way, size, rng, gone=lambda r, a: False, seeds=130, rows=3, count=15, open_=1.0, sag=0.85, low=False):
    """Heavy seed head that looks along `way`: husk, spiral of pointed seeds, old bracts that bend back."""
    s = size / 2
    parts = [mat(WOOD, lathe([(0.2 * s, -0.86 * s), (0.34 * s, -0.7 * s), (0.72 * s, -0.42 * s), (0.97 * s, -0.08 * s), (0.99 * s, 0.05 * s), (0.86 * s, 0.1 * s), (0.6 * s, 0.24 * s), (0.28 * s, 0.33 * s), (0, 0.35 * s)], HUSK, 8 if low else 16,
                            [C["bark"], mix(C["bark"], C["bark_dark"], 0.4), HUSK, mix(HUSK, C["bark_dark"], 0.35), HUSK, SEED_DARK, SEED_DARK, SEED_DARK, SEED_DARK]))[0]]
    dome = lambda r: (0.35 - 0.3 * (r / 0.9) ** 2.2) * s
    for i in range(0 if low else seeds):
        r = 0.88 * math.sqrt((i + 0.7) / seeds)
        a = i * 2.399963
        if gone(r, a % TAU):
            continue
        w = s * (0.056 + 0.036 * r)
        out = V((math.cos(a) * r * 0.75, math.sin(a) * r * 0.75, 1)).normalized()
        c = V((math.cos(a) * r * s, math.sin(a) * r * s, dome(r) - 0.04 * s))
        u, v = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        h = s * (0.13 + 0.11 * r) * rng.uniform(0.8, 1.15)
        base = [c + u * w * 1.35, c + v * w, c - u * w * 1.35, c - v * w]
        tone = tint(mix(SEED_DARK, SEED, 0.5 + 0.5 * r), rng, 0.15)
        parts.append(mat(WOOD, make(base + [c + out * h + u * w * 0.5], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], tone, [mix(tone, SEED_DARK, 0.6)] * 4 + [mix(tone, C["canvas"], 0.45)], face_out=out))[0])
    for row in range(rows):
        for i in range(count):
            a = (i + 0.5 * (row % 2) + rng.uniform(-0.18, 0.18)) / count * TAU
            if rng.random() < 0.07:
                continue
            u, v = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            long = s * (0.95 - 0.16 * row) * rng.uniform(0.75, 1.2)
            z0 = (0.02 - 0.2 * row) * s
            r0 = (0.93 - 0.12 * row) * s
            up = (0.32 - 0.42 * row) * open_ + rng.uniform(-0.15, 0.15)
            path = [u * r0 + V((0, 0, z0)), u * (r0 + long * 0.35) + V((0, 0, z0 + long * up * 0.55)), u * (r0 + long * 0.72) + V((0, 0, z0 + long * up * 0.6)) + v * long * rng.uniform(-0.1, 0.1), u * (r0 + long) + V((0, 0, z0 + long * (up * 0.2 - 0.25))) + v * long * rng.uniform(-0.2, 0.2)]
            tones = [mix(C["bark"], C["olive"], 0.3), tint(HUSK, rng, 0.15), mix(HUSK, C["canvas"], 0.6)]
            if row == 0:
                tones = [tint(mix(RUSTY, C["bark"], 0.45), rng, 0.15), mix(RUSTY, C["canvas"], 0.45), mix(C["canvas"], DRY, 0.4)]
            parts.append(blade([path[0], path[1], path[3]] if low else path, v, s * (0.42 if low else 0.36) * rng.uniform(0.85, 1.15), s * 0.05, tones, curl=0.25))
    m = frame_of(at, way)
    for ob in parts:
        ob.data.transform(m)
        if ob.name.startswith("Blade"):  # old bracts hang by their own weight, the more the further out
            a = ob.data.vertices[0].co.copy()
            for v in ob.data.vertices:
                far = (v.co - a).length / s
                v.co.z -= sag * s * far**1.7
                v.co -= (v.co - V((at[0], at[1], v.co.z))) * 0.16 * sag * far**1.5
    return parts


def dry_leaf(at, a, long, wide, rng, fall=0.8, tones=None, steps=7):
    """Big withered leaf that hangs from the stalk, torn at the border."""
    out, side = fl.polar(a), fl.polar(a + math.pi / 2)
    path = k.curve([tuple(V(at)), tuple(V(at) + out * long * 0.28 + V((0, 0, long * 0.14))), tuple(V(at) + out * long * 0.55 - V((0, 0, long * 0.12 * fall))), tuple(V(at) + out * long * 0.72 - V((0, 0, long * 0.52 * fall)) + side * long * rng.uniform(-0.08, 0.08)), tuple(V(at) + out * long * 0.7 - V((0, 0, long * 0.95 * fall)) + side * long * rng.uniform(-0.12, 0.12))], 2)
    jag = [rng.uniform(0.72, 1.1) for _ in range(12)]
    shape = lambda t: (0.1 if t < 0.08 else math.sin(math.pi * min(0.05 + t * 0.95, 1)) ** 0.75) * jag[int(t * 8)]
    return blade(path, side + V((0, 0, rng.uniform(-0.2, 0.2))), wide, 0.3, tones or [C["olive"], DRY, mix(C["canvas"], C["bark"], 0.4)], shape, curl=-0.35, material=LEAVES)


def stalk(points, seed, sides=12, steps=3, roots=7, low=False):
    rng = random.Random(seed)
    base = mix(LOG, DRY, 0.28)
    parts = [log(points, sides=6 if low else sides, steps=1 if low else steps, seed=seed, color=base, lobes=5, depth=0.2, twist=0.07)]
    for i in range(roots):
        a = i / roots * TAU + rng.uniform(-0.25, 0.25)
        d, w = fl.polar(a), fl.polar(a + 1.57)
        far = rng.uniform(5.2, 8.4)
        p = V(points[1][:3])
        r = points[1][3]
        pts = [(*(p + d * r * 0.55 + V((0, 0, rng.uniform(2.0, 4.2)))), 0.75), (*(p + d * (r + 0.55) + V((0, 0, 0.25))), 0.78), (*(p + d * far * 0.72 + w * rng.uniform(-0.8, 0.8) - V((0, 0, 0.95))), 0.5), (*(p + d * far + w * rng.uniform(-1.6, 1.6) - V((0, 0, 1.75))), 0.18)]
        parts.append(log(pts, sides=4 if low else 7, steps=1 if low else 2, seed=seed + i, color=mix(base, C["earth"], 0.3)))
    return parts


def along_stalk(points, z):
    path = k.curve([tuple(p) for p in points], 6)
    p = min(path, key=lambda q: abs(q[2] - z))
    return V(p[:3]), p[3]


def nodes(points, heights, rng, seed):
    """Scars and stubs where leaves broke off."""
    parts = []
    for i, z in enumerate(heights):
        c, r = along_stalk(points, z)
        a = i * 2.4 + seed
        d = V((math.cos(a), math.sin(a), 0.55)).normalized()
        long = rng.choice((0.5, 0.7, 1.3))
        parts.append(log([(*(c + d * r * 0.55 - V((0, 0, 0.5))), 0.75 * r * 0.6), (*(c + d * (r + long * 0.5)), 0.42), (*(c + d * (r + long)), 0.34)], sides=6, steps=1, seed=i, color=mix(LOG, C["bark_dark"], 0.2)))
    return parts


STALK_A = [(0, 0, -1.6, 2.9), (0.05, 0, 1.2, 2.35), (0.6, 0.25, 8, 1.95), (1.15, 0.7, 17, 1.72), (0.7, 1.1, 27, 1.5), (0.0, 0.2, 35, 1.28), (-0.3, -2.6, 40.8, 1.1), (-0.3, -6.4, 43.4, 0.98), (-0.2, -9.2, 42.4, 1.0), (-0.15, -9.9, 40.6, 1.15)]
STALK_B = [(0, 0, -1.6, 2.6), (0, 0.1, 1.2, 2.1), (-0.5, 0.4, 8, 1.75), (-0.7, 0.3, 16, 1.55), (0.3, 0.1, 25, 1.35), (1.6, -0.6, 32.5, 1.15), (3.8, -2.0, 37.6, 0.98), (6.5, -3.5, 38.8, 0.88), (8.3, -4.6, 37.4, 0.9), (8.7, -4.8, 36.0, 1.0)]


def sunstalk_a(low=False):
    """Tallest of the group: one huge head, pecked half empty, looks down on the deck."""
    rng = random.Random(21)
    parts = stalk(STALK_A, 5, low=low)
    head = V((-0.15, -10.2, 38.4))
    parts += seed_head(head, (0.1, -0.36, -0.93), 13.0, rng, lambda r, a: 0.2 < r < 0.82 and 3.6 < a < 5.2, rows=2 if low else 3, count=8 if low else 15, low=low)
    if not low:
        parts += nodes(STALK_A, (5.5, 7.8, 15.2, 18.6, 21.5, 25.0, 28.4, 31.5, 34.5), rng, 0.4)
    for z, a, long, wide, tones in ((25.0, 0.2, 11, 5.0, None), (28.5, 2.5, 10, 4.6, None), (32.0, 4.4, 8.5, 4.0, [C["teal"], C["olive"], DRY]), (35.0, 1.2, 8, 3.6, [C["teal_deep"], C["teal"], C["olive"]]), (22.0, 3.6, 6.5, 3.6, [mix(C["bark"], DRY, 0.4), HUSK, C["bark"]])):
        c, r = along_stalk(STALK_A, z)
        parts.append(dry_leaf(c + fl.polar(a) * r * 0.7, a, long, wide, rng, tones=tones))
    if low:
        return one_mesh(parts, 690, "sunstalk_a_far")
    return done(parts, reach=5, ground=0.04, shade=0.6)


def sunstalk_b(low=False):
    """Slimmer, bent by the wind to one side; a second head never opened."""
    rng = random.Random(33)
    parts = stalk(STALK_B, 8, roots=6, low=low)
    parts += seed_head(V((8.95, -4.95, 34.0)), (0.22, -0.14, -0.96), 10.4, rng, lambda r, a: r < 0.45, seeds=110, rows=2 if low else 3, count=8 if low else 13, low=low)
    c, r = along_stalk(STALK_B, 23)
    arm = [(*c, 1.0), (*(c + V((-2.2, -0.8, 2.6))), 0.75), (*(c + V((-4.6, -1.6, 5.6))), 0.6), (*(c + V((-6.4, -2.2, 5.4))), 0.55)]
    parts.append(log(arm, sides=4 if low else 8, steps=1 if low else 3, seed=4, color=mix(LOG, DRY, 0.28), lobes=4, depth=0.18))
    bud = V(arm[-1][:3]) + V((-1.2, -0.35, -1.1))
    way = V((-0.62, -0.2, -0.76)).normalized()
    m = frame_of(bud, way)
    shell = [mat(WOOD, lathe([(0.45, -1.7), (1.4, -0.9), (1.9, 0.4), (1.5, 1.8), (0.5, 3.0), (0, 3.3)], mix(C["olive"], C["bark"], 0.5), 6 if low else 9))[0]]
    for q in range(2 if low else 3):
        for i in range(6):
            a = (i + 0.5 * q) / 6 * TAU
            u, v = fl.polar(a), fl.polar(a + 1.57)
            z = -1.3 + q * 1.0
            path = [u * 1.0 + V((0, 0, z)), u * 2.15 + V((0, 0, z + 1.3)), u * (1.7 + 0.5 * (q == 0)) + V((0, 0, z + 2.9)), u * (0.9 + 1.5 * (q == 0)) + V((0, 0, z + 4.0))]
            shell.append(blade(path, v, 1.9, 0.3, [mix(C["olive"], C["bark"], 0.6), mix(C["olive"], DRY, 0.4), HUSK], curl=-0.2))
    for ob in shell:
        ob.data.transform(m)
    parts += shell
    if not low:
        parts += nodes(STALK_B, (4.5, 7.2, 10.0, 13.5, 17.5, 20.5, 26.5, 30.0), rng, 1.9)
    for z, a, long, wide, tones in ((18.0, 0.6, 9.5, 4.4, None), (27.5, 5.0, 8.5, 3.8, [C["teal"], C["olive"], DRY]), (31.0, 2.6, 8, 3.6, None), (13.0, 3.3, 7.5, 3.6, [mix(C["bark"], DRY, 0.4), HUSK, C["bark"]])):
        c, r = along_stalk(STALK_B, z)
        parts.append(dry_leaf(c + fl.polar(a) * r * 0.7, a, long, wide, rng, tones=tones))
    if low:
        return one_mesh(parts, 690, "sunstalk_b_far")
    return done(parts, reach=5, ground=0.04, shade=0.6)


RING_IN, RING_OUT, TIER = 2.9, 9.0, 12.0
STEPS = (212, 112)  # degrees: foot of the winding stair, top of it
GATE = -83  # slide


def wedge(r0, r1, a0, a1, z, thick, color):
    pts = [fl.polar(a) * r for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
    verts = [p + V((0, 0, z)) for p in pts] + [p + V((0, 0, z - thick)) for p in pts]
    return mat(WOOD, make(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], color, name="Board"))[0]


def sunstalk_deck():
    """Look-out round the stalk (sunstalk_a) at 12: boards on struts that are bound to the stalk, a winding stair, a chute of bent cane."""
    rng = random.Random(41)
    parts, d = [], math.radians
    wood = lambda: tint(mix(LOG, SILVER, rng.uniform(0.1, 0.75)), rng, 0.1)
    middle, r = along_stalk(STALK_A, TIER)
    n = 40
    for i in range(n):
        a0, a1 = (i + 0.04) / n * TAU, (i + 0.96) / n * TAU
        parts.append(wedge(RING_IN + rng.uniform(-0.1, 0.15), RING_OUT + rng.uniform(-0.2, 0.35), a0, a1, TIER + rng.uniform(-0.03, 0.03), 0.32, wood()))
    m = 9
    for i in range(m):  # struts and joists
        a = (i + 0.3) / m * TAU
        u = fl.polar(a)
        low, r1 = along_stalk(STALK_A, 5.6)
        parts.append(log([(*(low + u * r1 * 0.7), 0.55), (*(u * 5.0 + V((0, 0, 8.2))), 0.5), (*(u * 8.0 + V((0, 0, TIER - 0.7))), 0.38)], sides=6, steps=2, seed=i))
        parts.append(timber(u * 2.3 + V((0, 0, TIER - 0.6)), u * 9.1 + V((0, 0, TIER - 0.6)), 0.45, 300 + i, 0.55, edge=False))
        b = (i + 1.3) / m * TAU
        parts.append(timber(u * 8.3 + V((0, 0, TIER - 1.05)), fl.polar(b) * 8.3 + V((0, 0, TIER - 1.05)), 0.4, 320 + i, 0.5, edge=False))
    for z, k_ in ((5.2, 5), (TIER - 1.0, 4)):
        c, r1 = along_stalk(STALK_A, z)
        parts.append(lashing(c, (0.05, 0.03, 1), r1 * 1.24, k_, 0.2, 12))
    # stair: treads fan out round the ring
    a0, a1 = d(STEPS[0]), d(STEPS[1])
    count, r0, r2 = 14, RING_OUT + 0.3, RING_OUT + 6.3
    for i in range(count):
        t0, t1 = i / count, (i + 1.12) / count
        parts.append(wedge(r0 + rng.uniform(-0.15, 0.1), r2 + rng.uniform(-0.1, 0.25), a0 + (a1 - a0) * t0, a0 + (a1 - a0) * t1, (i + 1) / count * TIER - 0.02, 0.3, wood()))
    line = lambda r_, t, dz=0.0: fl.polar(a0 + (a1 - a0) * t) * r_ + V((0, 0, TIER * t + dz))
    for r_ in (r0 + 0.5, r2 - 0.5):
        for i in range(7):
            parts.append(timber(line(r_, i / 7, -0.75 + 0.3), line(r_, (i + 1) / 7, -0.75 + 0.3), 0.36, 340 + i, 0.8, edge=False, crook=0))
    a2 = d(STEPS[1] - 24)
    for i in range(6):  # landing beside the deck
        parts.append(wedge(RING_OUT - 0.1, r2 + rng.uniform(-0.1, 0.25), a1 + (a2 - a1) * (i + 0.04) / 6, a1 + (a2 - a1) * (i + 0.96) / 6, TIER, 0.32, wood()))
    for t, r_ in ((0.33, r2 - 0.4), (0.62, r2 - 0.4), (0.62, r0 + 0.5), (0.97, r2 - 0.4)):
        p = line(r_, t, -0.9)
        parts.append(log([(p.x * 1.03, p.y * 1.03, -2.5, 0.5), (p.x * 1.01, p.y, p.z * 0.5, 0.42), (*p, 0.34)], sides=6, steps=1, seed=int(t * 30 + r_)))
    p = fl.polar(a2) * (r2 - 0.5)
    parts.append(log([(p.x * 1.04, p.y * 1.04, -3, 0.52), (p.x, p.y, 6, 0.44), (p.x, p.y, TIER - 0.5, 0.36)], sides=6, steps=1, seed=9))
    # rails; open where the stair arrives and at the chute
    ring = lambda a: fl.polar(d(a)) * (RING_OUT - 0.35) + V((0, 0, TIER))
    parts += rail([ring(a) for a in (GATE + 21, GATE + 45, GATE + 69, GATE + 93, GATE + 117, GATE + 141, STEPS[1] - 24)], rng)
    parts += rail([ring(a) for a in (STEPS[1] + 1, 136, 160, 184, 208, 232, GATE + 360 - 21)], rng)
    parts += rail([line(r2 - 0.35, t, 0.4) for t in (0.04, 0.23, 0.42, 0.61, 0.8, 0.98)], rng)
    parts += rail([line(r0 + 0.2, t, 0.4) for t in (0.3, 0.45, 0.6)], rng)
    parts += rail([fl.polar(a1) * (r2 - 0.35) + V((0, 0, TIER)), fl.polar(a2) * (r2 - 0.35) + V((0, 0, TIER)), ring(STEPS[1] - 24)], rng)
    # chute mouth: canes bent over the edge and bound, a bar to swing from
    u, v = fl.polar(d(GATE)), fl.polar(d(GATE + 90))
    for i in range(13):
        q = -1 + 2 * i / 12
        lift = 1.5 * abs(q) ** 3.2
        w = v * q * 3.05
        pts = [u * (RING_OUT - 1.2) + w * 0.98 + V((0, 0, TIER + 0.12 + lift * 0.45)), u * (RING_OUT + 0.6) + w + V((0, 0, TIER + 0.0 + lift)), u * (RING_OUT + 2.6) + w + V((0, 0, TIER - 0.95 + lift)), u * (RING_OUT + 5.2 + rng.uniform(-0.2, 0.3)) + w + V((0, 0, TIER - 2.75 + lift))]
        tone = tint(mix(HUSK, DRY, 0.35), rng, 0.2)
        parts.append(mat(WOOD, recolor(k.tube([(*p, 0.29) for p in pts], tone, sides=6, steps=2), lambda p, c: mix(c, SILVER, 0.35 + 0.35 * noise.noise(p * 1.3))))[0])
    for far, drop in ((0.9, 0.35), (4.3, 2.45)):  # cross pieces below and their lashings
        parts.append(log([(*(u * (RING_OUT + far) + v * q * 3.4 + V((0, 0, TIER - drop - 0.3 + 1.3 * abs(q) ** 3))), 0.26) for q in (-1.05, -0.5, 0.5, 1.05)], sides=6, steps=2, seed=int(far)))
        for q in (-0.8, -0.3, 0.25, 0.75):
            parts.append(lashing(u * (RING_OUT + far) + v * q * 3.2 + V((0, 0, TIER - drop - 0.22 + 1.2 * abs(q) ** 3)), v, 0.33, 2, 0.12, 6))
    for s in (-1, 1):
        foot = u * (RING_OUT - 0.4) + v * s * 3.3
        parts.append(log([(*(foot + V((0, 0, TIER - 1.2))), 0.34), (*(foot + V((0, 0, TIER + 4))), 0.3), (*(foot - v * s * 0.5 + V((0, 0, TIER + 7.4))), 0.24)], sides=7, steps=2, seed=60 + s))
        parts.append(log([(*(along_stalk(STALK_A, 5.9)[0] + u * 1.5 + v * s * 0.8), 0.45), (*(u * (RING_OUT + 4.1) + v * s * 2.6 + V((0, 0, TIER - 2.95))), 0.32)], sides=6, steps=2, seed=70 + s))
    top = u * (RING_OUT - 0.4) + V((0, 0, TIER + 7.0))
    parts.append(log([(*(top - v * 3.7), 0.2), (*(top + V((0, 0, 0.35))), 0.24), (*(top + v * 3.6), 0.2)], sides=6, steps=2, seed=66))
    parts += [lashing(top + v * s * 2.85, v, 0.3, 3, 0.13, 7) for s in (-1, 1)]
    parts += [rope(top + v * q, top + v * q - V((0, 0, 2.0)), 0, 0.09, 1) for q in (-0.7, 0.7)] + [log([(*(top - v * 1.0 - V((0, 0, 2.0))), 0.16), (*(top + v * 1.0 - V((0, 0, 2.0))), 0.16)], sides=6, steps=1, seed=67, color=C["canvas"])]
    parts += lantern(top - v * 3.5 + V((0, 0, -0.1)), 0.9)
    return done(parts, reach=3, ground=0.05, shade=0.6)


# ---------------------------------------------------------------- reed maze

REED = (mix(C["teal_deep"], C["bark_dark"], 0.3), C["teal"], C["olive"], DRY)


def reed_tones(rng, dead=0.1):
    q = rng.random()
    if rng.random() < dead:
        return (mix(C["bark"], C["bark_dark"], 0.4), HUSK, mix(DRY, C["canvas"], 0.5))
    return (mix(REED[0], C["bark_dark"], 0.35), mix(REED[0], REED[1], 0.7), mix(REED[1], REED[2], 0.25 + 0.6 * q), mix(REED[2], REED[3], 0.35 + 0.5 * q))


def reed_stem(skin, points, radius, plume=True, out=(0, 0, 0)):
    """Jointed stem with a drooping brown plume."""
    rng = skin.rng
    path = [V(p) for p in k.curve([tuple(p) for p in points], 2)]
    n = len(path) - 1
    skin.stick([(p, radius * (1 - 0.5 * i / n)) for i, p in enumerate(path)], [mix(C["olive"], C["teal_deep"], 0.55), C["olive"], mix(DRY, C["olive"], 0.3), mix(DRY, C["canvas"], 0.4)], 4)
    if plume:
        way = (path[-1] - path[-2]).normalized()
        for i in range(8):
            p = path[-1] + way * (0.17 * i - 0.3)
            a = i * 2.4 + rng.uniform(-0.3, 0.3)
            d = way * 0.75 + fl.polar(a) * (0.62 - 0.05 * i) + V(out)
            skin.leaf(p, d, fl.polar(a) + V((0, 0, 0.4)), 1.0 - 0.06 * i, 0.27, mix(C["bark"], RUSTY, 0.3), mix(C["canvas"], RUSTY, 0.25), path[-1], droop=0.2)


def reed_leaf(skin, at, lean, bow, high, width, tones, tip=0.0):
    """Blade that rises from `at` by `high`, leans along x, bows out along y and lets its tip fall by `tip`. Looks to its own side."""
    at = V(at)
    s = 1 if bow > 0 else -1
    path = [at + V((lean * t * t, bow * t**1.5, high * (t - tip * max(t - 0.55, 0) ** 2 * 3))) for t in (0, 0.35, 0.68, 0.88, 1)]
    skin.strip(path, (1, 0, -0.15 * lean), width, tones, V((0.25 * lean, s, 0.35)).normalized(), at - V((0, 2.0 * s, -high * 0.3)), shape=lambda t: 0.7 + 0.6 * t - 0.55 * t * t, soft=0.35)


def reed_body(length, seed):
    """Straight piece along X: a thicket of stems and leaves. Returns (leaf skin, [withies])."""
    skin = fl.Skin(seed)
    rng = skin.rng
    half = length / 2
    n = 12
    for s in (-1, 1):  # dark heart, nobody looks through; its border is hidden by the leaves in front
        dots, tones, faces = [], [], []
        for i in range(n + 1):
            x = -half + length * i / n
            top = 5.0 + (0.5 * noise.noise(V((x * 0.9, s, seed))) if 0 < i < n else 0)
            for z, c in ((-0.3, mix(C["teal_deep"], C["bark_dark"], 0.6)), (2.6, mix(C["teal_deep"], C["bark_dark"], 0.35)), (top, mix(C["teal_deep"], C["olive"], 0.4))):
                dots.append(V((x, s * (0.5 - 0.07 * z), z)))
                tones.append(c)
        for i in range(n):
            for j in range(2):
                q = i * 3 + j
                faces += [(q, q + 3, q + 4), (q, q + 4, q + 1)]
        skin.patch(dots, faces, tones, V((0, s, 0.2)).normalized())
    for s in (-1, 1):
        for i in range(9):
            x = -half + (i + 0.5 + rng.uniform(-0.3, 0.3)) * length / 9
            y = s * rng.uniform(0.5, 0.78)
            tall = rng.uniform(5.9, 7.3)
            lean = rng.uniform(-0.3, 0.9)
            reed_stem(skin, [(x, y, -0.3), (x + lean * 0.15, y * 1.05, tall * 0.5), (x + lean, y * 0.6 + rng.uniform(-0.3, 0.3), tall)], rng.uniform(0.11, 0.16), rng.random() < 0.8)
        for layer, count, z, high, wide, off in ((0, 23, (1.4, 3.4), (3.0, 4.2), (0.42, 0.62), 0.3), (1, 25, (-0.3, 0.6), (4.6, 6.4), (0.4, 0.6), 0.62), (2, 19, (-0.3, -0.2), (2.4, 4.3), (0.38, 0.56), 0.86)):
            for i in range(count):
                x = -half + (i + 0.5 + rng.uniform(-0.45, 0.45)) * length / count
                z0 = rng.uniform(*z)
                h = min(rng.uniform(*high), 7.5 - z0)
                reed_leaf(skin, (x, s * off, z0), rng.uniform(-0.5, 1.1), s * rng.uniform(0.12, 0.5) * (1.0 if layer else 0.6), h, rng.uniform(*wide), reed_tones(rng, 0.06 + 0.08 * layer), rng.choice((0, 0.15, 0.5, 0.9)))
    withies = []
    for z in (2.0, 4.6):  # woven in and out; the same height at both ends, so that pieces meet
        for s in (-1, 1):
            m = 10
            for w in (0, 1):
                pts = []
                for i in range(m + 1):
                    x = -half + length * i / m
                    y = s * (1.0 + (0.1 if (i + w) % 2 else -0.14)) if 0 < i < m else s * 1.0
                    pts.append((x, y, z + w * 0.2 + (0.07 * math.sin(i * 1.9 + seed + w) if 0 < i < m else 0), 0.1))
                withies.append(mat(WOOD, open_tube(pts, mix(C["bark"], C["canvas"], 0.25 + 0.3 * w), 4))[0])
    return skin, withies


def reed_done(skin, others, **more):
    out = done(others, **more)
    out[LEAVES] = skin.object("Leaves")
    return out


def open_tube(points, color, sides=4):
    """Tube without caps that starts and ends exactly at its points."""
    verts, faces = [], []
    n = len(points)
    for i, p in enumerate(points):
        ahead = (V(points[min(i + 1, n - 1)][:3]) - V(points[max(i - 1, 0)][:3])).normalized()
        if i in (0, n - 1):
            ahead = V((1, 0, 0))
        up = V((0, 0, 1))
        side = ahead.cross(up).normalized()
        for j in range(sides):
            q = (j + 0.5) / sides * TAU
            verts.append(V(p[:3]) + (side * math.cos(q) + side.cross(ahead) * math.sin(q)) * p[3])
    for i in range(n - 1):
        for j in range(sides):
            faces.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
    return make(verts, faces, color, name="Withy")


def reed_wall():
    skin, withies = reed_body(10.0, 3)
    return reed_done(skin, withies, reach=1.0, ground=0, shade=0.4)


BEND = 18.0


def reed_wall_bent():
    """Middle of the circle lies at y = +18 (Blender), so -Y is the outer side."""
    skin, withies = reed_body(10.0, 8)
    bend = lambda p: V((math.sin(p.x / BEND) * (BEND - p.y), BEND - math.cos(p.x / BEND) * (BEND - p.y), p.z))
    skin.normals = [Matrix.Rotation(p.x / BEND, 3, "Z") @ n for p, n in zip(skin.points, skin.normals)]
    skin.points = [bend(p) for p in skin.points]
    return reed_done(skin, o.warp(withies, bend), reach=1.0, ground=0, shade=0.4)


def reed_gate():
    """Living bundles from both sides are bent over the way and woven into each other. 6 wide, 8 high free."""
    skin = fl.Skin(14)
    rng = skin.rng
    parts = []
    for s in (-1, 1):
        for i in range(12):
            a = i * 2.4
            r = 0.62 * math.sqrt((i + 0.3) / 12)
            x, y = s * (3.95 + r * math.cos(a) * 0.9), r * math.sin(a) * 1.5
            over = rng.uniform(1.6, 5.2)
            peak = 9.0 + rng.uniform(-0.25, 0.75)
            yy = y * 0.5 + 0.35 * math.sin(i * 2.0 + s)
            path = [(x * 1.02, y, -0.3), (x, y * 0.7, 3.0), (s * (3.72 + 0.4 * r * math.cos(a)), y * 0.55, 6.0), (s * 2.7, yy * 0.8, 8.25 + 0.25 * (i % 3)), (s * 0.7, yy, peak), (-s * over * 0.5, -yy, peak - 0.15 - over * 0.05), (-s * over, -yy * 1.4, peak - 0.6 - over * 0.16)]
            reed_stem(skin, path, 0.21 * rng.uniform(0.85, 1.2), i % 3 != 0, (0, 0, -0.35))
        for z, turns in ((1.3, 3), (4.0, 2), (6.5, 3)):
            parts.append(lashing((s * (3.93 if z < 5 else 3.6), 0, z), (-s * (0.02 if z < 5 else 0.3), 0, 1), 0.8 if z < 5 else 0.68, turns, 0.13, 10))
        for i in range(34):  # leaves round the foot and along the bundle, none into the way
            a = rng.uniform(-1.9, 1.9) + (0 if s > 0 else math.pi)
            z0 = rng.choice((-0.3, -0.3, 0.8, 2.2, 4.3, 5.4))
            d = fl.polar(a)
            c = V((s * 3.95, 0, z0)) + V((d.x * 0.55, d.y * 0.85, 0))
            long = rng.uniform(2.4, 4.2)
            tip = rng.choice((0.1, 0.4, 0.8))
            path = [c + d * (0.25 * t + 1.1 * t * t) * long * 0.3 + V((0, 0, long * (t - tip * max(t - 0.5, 0) ** 2 * 2))) for t in (0, 0.35, 0.68, 0.88, 1)]
            skin.strip(path, fl.polar(a + 1.57), rng.uniform(0.38, 0.56), reed_tones(rng), (d + V((0, 0, 0.35))).normalized(), V((s * 3.95, 0, z0)), shape=lambda t: 0.7 + 0.6 * t - 0.55 * t * t, soft=0.35)
    for i in range(44):  # the roof keeps growing: leaves arch to both sides and hang over the edge
        x = -3.7 + 7.4 * (i + rng.random()) / 44
        s = 1 if i % 2 else -1
        c = V((x, s * 0.25, 9.4 - 0.1 * x * x))
        long, side, up = rng.uniform(1.5, 2.9), rng.uniform(-0.9, 0.9) + 0.2 * x, rng.uniform(0.35, 1.2)
        path = [c + V((side * t, s * long * 0.62 * t, long * (up * t - (up + 0.45) * t * t))) for t in (0, 0.25, 0.5, 0.75, 1)]
        skin.strip(path, (1, 0, 0), rng.uniform(0.36, 0.55), reed_tones(rng, 0.15)[1:], V((0.1 * x, s * 0.5, 1)).normalized(), c - V((0, 0, 1)), shape=lambda t: 0.7 + 0.6 * t - 0.55 * t * t, soft=0.4)
    for x in (-1.5, 0.1, 1.6):  # woven cross binding
        parts.append(lashing((x, 0, 9.2 - 0.08 * x * x), (1, 0, -0.16 * x), 0.58, 2, 0.12, 8))
    # spore jar in a net marks the way in at night
    jar = mat(METAL, lathe([(0.15, 0.12), (0.24, 0.08), (0.24, -0.04), (0.17, -0.08)], C["bark"], 7)) + mat(GLOW, lathe([(0.0, -0.78), (0.18, -0.76), (0.27, -0.58), (0.27, -0.3), (0.17, -0.08)], mix(C["glow"], C["teal"], 0.35), 7))
    parts += [rope((-2.2, -0.62, 8.9), (-2.2, -0.78, 8.1), 0, 0.045, 1, 3)] + put(jar, (-2.2, -0.78, 8.05))
    parts += [rope((-2.2 + math.cos(a) * 0.2, -0.78 + math.sin(a) * 0.2, 8.1), (-2.2 + math.cos(a) * 0.31, -0.78 + math.sin(a) * 0.31, 7.4), 0, 0.035, 1, 3) for a in (0.2, 1.7, 3.3, 4.8)]
    return reed_done(skin, parts, reach=1.6, ground=0.0, shade=0.45)


# ---------------------------------------------------------------- water wheel

AXLE = V((0, 0, 7.1))
WHEEL_R = 6.35


def water_wheel_wheel():
    """Undershot wheel that lifts water in buckets. Axle along X, origin on it."""
    rng = random.Random(51)
    parts = []
    n = 12
    ring = lambda x, r, a: V((x, math.cos(a) * r, math.sin(a) * r))
    for s in (-1, 1):
        x = s * 1.25
        for i in range(n):  # felloes overlap like scales
            a0, a1 = (i - 0.04) / n * TAU, (i + 1.04) / n * TAU
            off = 0.05 if i % 2 else -0.05
            verts = [ring(x + dx + off, r, a) for a in (a0, (a0 + a1) / 2, a1) for r, dx in ((WHEEL_R - 0.95, -0.16), (WHEEL_R - 0.95, 0.16), (WHEEL_R - 0.1, 0.16), (WHEEL_R - 0.1, -0.16))]
            faces = [(j * 4 + q, j * 4 + (q + 1) % 4, (j + 1) * 4 + (q + 1) % 4, (j + 1) * 4 + q) for j in range(2) for q in range(4)] + [(0, 1, 2, 3), (8, 9, 10, 11)]
            c = tint(mix(LOG, C["bark_dark"], 0.25), rng, 0.16)
            ob = make(verts, faces, c, name="Felloe")
            parts.append(mat(WOOD, recolor(ob, lambda p, q: mix(q, SILVER, 0.35) if V((p.y, p.z)).length > WHEEL_R - 0.4 else q))[0])
        for i in range(6):  # spokes, pairs beside the axle
            a = i / 6 * TAU + 0.13
            parts.append(timber(ring(x * 0.98, 0.5, a), ring(x, WHEEL_R - 0.5, a), 0.42, 400 + i + s, 0.3, edge=False))
            parts += mat(METAL, bolts([ring(x + s * 0.2, WHEEL_R - 0.55, a)], (s, 0, 0), 0.17, C["rust"]))
        parts.append(mat(WOOD, turn_x(lathe([(0.6, -0.35), (1.15, -0.3), (1.25, 0.0), (1.15, 0.3), (0.6, 0.35)], tint(LOG, rng, 0.1), 10), x))[0])
        parts.append(mat(METAL, turn_x(lathe([(1.2, -0.12), (1.33, -0.1), (1.33, 0.1), (1.2, 0.12)], C["rust"], 10), x))[0])
    for i in range(n):  # paddles and buckets
        a = (i + 0.5) / n * TAU
        u, v = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))
        tone = tint(mix(LOG, C["bark_dark"], 0.3), rng, 0.15) if i != 4 else C["canvas"]
        m = Matrix.Translation(u * (WHEEL_R - 0.45)) @ Matrix((V((1, 0, 0)), v, u)).transposed().to_4x4()
        board = box((0, 0, 0), (2.4, 0.16, 1.5), tone, bevel=0, crook=0.05, seed=i)
        board.data.transform(m)
        parts += mat(WOOD, board)
        if i % 2 == 0:  # bucket hangs outside the rim
            pail = lathe([(0, -0.65), (0.42, -0.65), (0.6, 0.55), (0.5, 0.55), (0.36, -0.4), (0, -0.4)], tint(LOG, rng, 0.12), 8, [C["bark_dark"], C["bark"], SILVER, SILVER, C["bark_dark"], C["bark_dark"]])
            pail = mat(WOOD, pail) + [collar((0, 0, 0.15), (0, 0, 1), 0.55, 0.14, C["rust"], METAL, 8, 0.02)]
            tilt = Matrix((V((1, 0, 0)), u, v)).transposed().to_4x4()
            for ob in pail:
                ob.data.transform(Matrix.Translation(u * (WHEEL_R - 0.25) + V((1.98, 0, 0))) @ tilt)
            parts += pail
            parts.append(timber(u * (WHEEL_R - 0.6) + V((1.2, 0, 0)), u * (WHEEL_R - 0.6) + V((2.3, 0, 0)), 0.2, 430 + i, edge=False))
    parts.append(mat(WOOD, turn_x(lathe([(0.0, -2.9), (0.36, -2.9), (0.42, -2.0), (0.62, -1.9), (0.62, 1.9), (0.42, 2.0), (0.36, 2.9), (0.0, 2.9)], tint(LOG, rng, 0.05), 8), 0))[0])

    def wet(p, c):  # weed and lime where the wheel runs through the water
        r = V((p.y, p.z)).length
        t = max(r - 5.2, 0) / 1.4 + noise.noise(p * 0.8) * 1.1 - 0.15
        return mix(c, mix(C["teal_deep"], C["olive"], 0.55), min(max(t, 0), 1) * 0.5)
    recolor([p for p in parts if p.get("mat") == WOOD], wet)
    return done(parts, reach=1.6, ground=0.0, shade=0.55)


def turn_x(ob, x):
    ob.data.transform(Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    return ob


def water_wheel():
    """Stand of the wheel: two trestles on stone feet, a trough at the top that takes the water to the terraces (+X in Blender)."""
    rng = random.Random(52)
    parts = []
    for s in (-1, 1):
        x = s * 2.95 if s < 0 else 3.35
        for q in (-1, 1):
            parts.append(log([(x * 1.12, q * 4.6, -2.6, 0.6), (x * 1.05, q * 2.7, 2.4, 0.52), (x, q * 0.35, 7.6, 0.42), (x, -q * 0.35, 8.9, 0.34)], sides=8, steps=2, seed=q + s * 3))
            parts.append(stone((x * 1.12, q * 4.7, -0.9), (3.0, 2.8, 2.8), 500 + q + 3 * s, worn=0.06))
            parts.append(stone((x * 1.12 + s * 1.4, q * 4.1 + 1.2, -0.7), (1.7, 1.5, 1.4), 510 + q + 3 * s, worn=0))
        parts.append(timber((x, -3.6, 1.7), (x, 3.6, 1.7), 0.5, 440 + s))
        parts.append(lashing((x, 0, 8.05), (0, 0, 1), 0.56, 3, 0.13, 9))
        parts += mat(METAL, [box((x, 0, 6.45), (0.9, 1.5, 0.45), C["metal_dark"], bevel=0.06), *turn_all([lathe([(0.45, -0.35), (0.72, -0.3), (0.72, 0.3), (0.45, 0.35)], C["steel"], 9)], (x, 0, AXLE.z))])
    # trough on the outer side: catches what the buckets spill at the top
    for q in (-1, 1):
        parts.append(log([(3.7, q * 2.4, -2.4, 0.5), (3.9, q * 2.0, 6, 0.42), (4.05, q * 1.7, 11.0, 0.32)], sides=7, steps=2, seed=80 + q))
    parts.append(timber((3.95, -2.3, 10.3), (3.95, 2.3, 10.3), 0.45, 450))
    y0, x0, x1, z0, z1 = 0.0, 1.62, 12.0, 10.95, 10.1
    for i, (dy, dz, w, h) in enumerate(((0, 0, 2.3, 0.22), (-1.1, 0.5, 0.22, 1.1), (1.1, 0.5, 0.22, 1.1))):
        parts.append(mat(WOOD, beam((x0, y0 + dy, z0 + dz), (x1, y0 + dy, z1 + dz), w, tint(mix(LOG, C["bark_dark"], 0.1), rng, 0.12), h, edge=False, crook=0.02, seed=i))[0])
    parts.append(plank((1.66, 0, z0 + 0.5), (0.2, 2.3, 1.1), rng))
    for t in (0.18, 0.5, 0.85):
        p = V((x0, 0, z0)).lerp(V((x1, 0, z1)), t)
        parts += [timber(p + V((0, -1.6, 1.12)), p + V((0, 1.6, 1.12)), 0.26, 460 + int(t * 10), edge=False), *[timber(p + V((0, s * 1.32, -0.3)), p + V((0, s * 1.32, 1.3)), 0.24, 470 + int(t * 10) + s, edge=False) for s in (-1, 1)], timber(p + V((0, -1.6, -0.22)), p + V((0, 1.6, -0.22)), 0.26, 480 + int(t * 10), edge=False)]
    for q in (-1, 1):
        parts.append(log([(10.6, q * 2.2, -2.4, 0.46), (10.6, q * 1.3, 5, 0.4), (10.6, -q * 0.25, 10.0, 0.3)], sides=6, steps=2, seed=86 + q))
    parts.append(lashing((10.6, 0, 9.2), (0, 0, 1), 0.44, 2, 0.13, 8))
    water = mat(FABRIC, make([(x0 + 0.1, -0.95, z0 + 0.62), (x1, -0.95, z1 + 0.62), (x1, 0.95, z1 + 0.62), (x0 + 0.1, 0.95, z0 + 0.62)], [(0, 1, 2, 3)], k.rgb(79, 163, 160), face_out=(0, 0, 1)))
    for ob in water:
        ob["mat"] = "water"
    parts += water
    # brake pole with a rope, somebody stops the wheel by hand
    parts.append(log([(-3.6, -2.6, 0.6, 0.2), (-3.3, -1.0, 4.2, 0.22), (-3.1, 1.2, 9.6, 0.16)], sides=6, steps=2, seed=88))
    dust([p for p in flat(parts) if p.get("mat") == WOOD], -1, 3.5, "teal_deep", 0.5)
    return done(parts, reach=2.2, ground=0.0, shade=0.58)


def turn_all(objects, at):
    out = []
    for ob in flat(objects):
        turn_x(ob, 0)
        ob.data.transform(Matrix.Translation(at))
        out.append(ob)
    return out


# ---------------------------------------------------------------- stone things

def drystone_wall():
    """12 long, 3 high, 2 thick, no mortar: big blocks below, thin courses above, a row of upright cope stones. One place has slipped."""
    rng = random.Random(61)
    parts = [box((0, 0, 1.0), (11.7, 1.0, 2.6), C["rock_dark"], bevel=0)]
    z, course = -0.35, 0
    for high in (0.95, 0.75, 0.62, 0.52, 0.42):
        for s in (-1, 1):
            x = -6.0
            while x < 5.95:
                w = rng.uniform(0.95, 2.1) * (1.15 if course < 1 else 0.95)
                w = 6.0 - x if x + w > 5.3 else w
                gap = course == 4 and 1.4 < x < 3.8 or course == 3 and 2.0 < x < 3.0
                if not gap:
                    y = s * (0.72 - 0.05 * course + rng.uniform(-0.06, 0.08))
                    c = V((x + w / 2, y, z + high / 2))
                    parts.append(block(c, (w - 0.05, 0.78, high - 0.02), rng))
                x += w
        z += high
        course += 1
    x = -5.95
    while x < 5.6:  # cope stones lean on each other
        w = rng.uniform(0.42, 0.78)
        if not 1.1 < x < 3.9:
            h = rng.uniform(0.7, 1.05)
            parts.append(block(V((x + w / 2, rng.uniform(-0.08, 0.08), z + h * 0.34)), (w, 1.75 * rng.uniform(0.85, 1.05), h), rng, lean=rng.uniform(8, 18)))
        x += w + 0.03
    for i, (x, y, r) in enumerate(((2.0, -1.9, 1.0), (3.2, -1.6, 0.8), (2.7, -2.7, 0.7), (1.2, -1.7, 0.55), (3.9, -2.3, 0.5), (2.6, 0.1, 5.0))):
        if r < 4:
            parts.append(stone((x, y, r * 0.16), (r * 1.4, r, r * 0.7), 620 + i, worn=0))
    mat(STONE, parts)
    skin = fl.Skin(6)  # moss and dry grass in the joints
    for i in range(34):
        x, s = rng.uniform(-5.8, 5.8), rng.choice((-1, 1))
        z_ = rng.choice((0.0, 0.0, 0.6, 1.3, 2.4))
        p = V((x, s * (1.12 - 0.06 * z_), z_ - 0.1))
        for q in range(4):
            d = (V((rng.uniform(-0.7, 0.7), s * 0.7, rng.uniform(0.4, 1.1)))).normalized()
            skin.leaf(p, d, V((0, s, 0.6)), rng.uniform(0.35, 0.8), 0.17, C["teal_deep"], mix(C["olive"], DRY, rng.random()), p - V((0, s, 0)))
    out = done(parts, reach=0.9, ground=0.12, shade=0.6, smooth=25)
    out[LEAVES] = skin.object("Leaves")
    return out


def block(at, size, rng, lean=0.0):
    """Roughly squared stone, its face split flat: 8 corners knocked in, 12 triangles plus one broken corner."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = V([v.co[i] * size[i] * rng.uniform(0.84, 1.0) for i in range(3)])
    corner = rng.choice([e for e in bm.verts])
    bmesh.ops.bevel(bm, geom=[corner], offset=min(size) * rng.uniform(0.25, 0.5), segments=1, affect="VERTICES")
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Rotation(math.radians(rng.uniform(-3, 3)), 4, "X") @ Matrix.Rotation(math.radians(rng.uniform(-3, 3)), 4, "Z")
    bm.transform(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    base = tint(rng.choices((C["rock"], C["rock_light"], mix(C["rock"], C["rock_dark"], 0.5)), (5, 3, 3))[0], rng, 0.1)
    return mat(STONE, k._object("Block", bm, base))[0]


def cairn():
    """Survey mark: a leaning heap of slabs around a steel rod, numbered plate, strip of orange cloth."""
    rng = random.Random(64)
    parts = []
    n = 0
    for z, r, count, size in ((0.15, 2.5, 9, 1.9), (0.95, 1.75, 7, 1.7), (1.65, 1.2, 5, 1.6), (2.3, 0.75, 4, 1.35), (2.9, 0.42, 3, 1.15)):
        for i in range(count):
            a = (i + rng.uniform(-0.2, 0.2) + n * 0.37) / count * TAU
            n += 1
            m = size * rng.uniform(0.8, 1.2)
            parts.append(stone((math.cos(a) * r + z * 0.09, math.sin(a) * r * 0.9, z + rng.uniform(-0.1, 0.12)), (m * 1.25, m, m * 0.58), 700 + n, (rng.uniform(-12, 12), rng.uniform(-12, 12), math.degrees(a) + rng.uniform(-20, 20)), worn=0.05 if z < 0.5 else 0))
    parts += [stone((0.1, 0, 0.8), (2.6, 2.4, 2.6), 760, worn=0), stone((0.25, 0.05, 3.45), (1.7, 1.3, 0.5), 761, (4, -6, 20), worn=0.08), stone((0.5, -0.05, 3.85), (0.95, 0.8, 0.45), 762, (-8, 10, 70), worn=0.08)]
    parts += [stone((3.4, -1.6, 0.05), (1.1, 0.8, 0.6), 763, worn=0), stone((-3.2, -1.2, 0.0), (0.8, 0.7, 0.5), 764, worn=0), stone((3.9, -0.7, 0.0), (0.6, 0.5, 0.4), 765, worn=0)]
    way = V((-0.62, 0.1, 6.6))
    foot = V((-0.35, 0.35, 0.8))
    parts += mat(METAL, [rod(foot, foot + way, 0.1, C["steel"], 6), rod(foot + way * 0.93, foot + way * 1.0, 0.17, C["paint"], 6), rod(foot + way * 0.78, foot + way * 0.84, 0.115, C["paint"], 6)])
    plate_ = put(o.plate([(-0.55, -0.35), (0.55, -0.35), (0.55, 0.35), (-0.55, 0.35)], 0.07, C["metal"], 0.02), (0.32, -2.3, 1.62), pitch=-28, yaw=6)
    parts += mat(METAL, plate_) + mat(METAL, put([box((0, -0.09, 0.1), (0.7, 0.03, 0.09), C["metal_dark"], bevel=0), box((-0.1, -0.09, -0.1), (0.5, 0.03, 0.09), C["metal_dark"], bevel=0)], (0.32, -2.3, 1.62), pitch=-28, yaw=6))
    knot = foot + way * 0.7
    rows = [[knot + V((0.1 + 0.42 * j + 0.05 * i, 0.12 * math.sin(j * 1.3 + i), -0.12 * i * (1 + 0.1 * j) - 0.1 * j * j * 0.4 + 0.1)) for j in range(5)] for i in range(3)]
    parts.append(mat(FABRIC, cloth(rows, 0.05, C["paint"], lambda t, q: mix(C["paint"], C["canvas"], 0.55 * q)))[0])
    parts.append(lashing(knot, way, 0.12, 2, 0.07, 6))
    return done(parts, reach=1.3, ground=0.08, shade=0.6)


# ---------------------------------------------------------------- researchers' small things

def wind_gauge():
    """Anemometer on a guyed tripod mast, 9 high: cups, vane, logger with a small panel."""
    parts = [rod((0, 0, 0.5), (0, 0, 5.2), 0.17, C["steel"], 8), rod((0, 0, 5.0), (0, 0, 8.1), 0.11, C["metal"], 7), lathe([(0.2, 4.95), (0.26, 5.0), (0.26, 5.3), (0.13, 5.35)], C["paint"], 8)]
    for i in range(3):
        a = math.radians(90 + 120 * i)
        u = fl.polar(a)
        parts += [rod(V((0, 0, 3.1)) + u * 0.15, u * 2.1 + V((0, 0, 0.1)), 0.1, C["metal_dark"], 6), rod(V((0, 0, 0.9)), u * 1.55 + V((0, 0, 1.0)), 0.06, C["steel"], 5), put(lathe([(0.42, -0.12), (0.42, 0.06), (0.16, 0.16), (0, 0.16)], C["metal_dark"], 8), u * 2.15)[0]]
        g = fl.polar(a + math.pi / 3)
        parts += [cable(g * 0.1 + V((0, 0, 6.9)), g * 4.0 + V((0, 0, 0.15)), 0, 0.03, C["steel"]), rod(g * 4.1 + V((0, 0, -0.5)), g * 3.95 + V((0, 0, 0.45)), 0.08, C["paint"], 5)]
        parts += turnbuckle(g * 4.0 + V((0, 0, 0.15)), g * 0.1 + V((0, 0, 6.9)), 0.12, 0.3)
    parts += [lathe([(0.16, 3.0), (0.3, 3.05), (0.3, 3.3), (0.16, 3.35)], C["metal_dark"], 8), lathe([(0.16, 0.75), (0.26, 0.8), (0.26, 1.0), (0.16, 1.05)], C["metal_dark"], 8)]
    # cross arm: cups on one side, vane on the other
    parts += [beam((-1.45, 0, 7.35), (1.45, 0, 7.35), 0.13, C["metal_dark"], bevel=0), box((0, 0, 7.35), (0.4, 0.36, 0.36), C["metal_dark"], bevel=0.04)]
    hub = V((1.35, 0, 8.35))
    parts += [rod((1.35, 0, 7.3), hub + V((0, 0, 0.1)), 0.08, C["steel"], 6), lathe([(0.16, 7.85), (0.2, 7.9), (0.2, 8.1), (0.1, 8.15)], C["metal"], 8)]
    put(parts[-1], (1.35, 0, 0))
    parts += put(lathe([(0.13, -0.08), (0.17, 0), (0.1, 0.16), (0, 0.2)], C["metal_dark"], 7), hub)
    for i in range(3):
        a = i / 3 * TAU + 0.5
        u, v = fl.polar(a), fl.polar(a + 1.5708)
        c = hub + u * 0.95
        parts.append(rod(hub, c, 0.035, C["steel"], 4))
        cup = lathe([(0.0, -0.3), (0.2, -0.24), (0.31, -0.08), (0.34, 0.08), (0.29, 0.06), (0.18, -0.13), (0, -0.2)], C["paint"] if i == 0 else C["metal"], 8, None)
        cup.data.transform(frame_of(c, v))
        parts.append(cup)
    vane = V((-1.35, 0, 8.2))
    parts += [rod((-1.35, 0, 7.3), vane + V((0, 0, 0.15)), 0.08, C["steel"], 6), rod(vane + V((0, -1.0, 0)), vane + V((0, 1.1, 0)), 0.05, C["steel"], 5), rod(vane + V((0, -1.0, 0)), vane + V((0, -1.35, 0)), 0.11, C["paint"], 6, end=0.02)]
    fin = [(vane + V((dx, y, z))) for dx in (-0.03, 0.03) for y, z in ((0.55, 0), (1.35, 0.52), (1.55, 0.5), (1.35, 0), (1.55, -0.42), (1.3, -0.42))]
    parts.append(make(fin, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], C["metal"]))
    # logger box, cable, solar panel
    parts += [box((0, -0.42, 4.0), (1.0, 0.5, 1.3), C["metal"], bevel=0.07, edge=True), box((0, -0.7, 4.5), (1.15, 0.12, 0.1), C["metal_dark"], bevel=0), rod((0.28, -0.66, 3.75), (0.28, -0.72, 3.75), 0.09, C["metal_dark"], 6), box((0, -0.12, 4.0), (0.5, 0.2, 0.3), C["metal_dark"], bevel=0)]
    parts += mat(GLOW, box((-0.25, -0.68, 4.2), (0.22, 0.03, 0.1), C["glow"], bevel=0))
    parts += put([box((0, 0, 0), (1.5, 0.08, 1.0), C["metal"], bevel=0), box((0, -0.05, 0), (1.36, 0.04, 0.86), k.rgb(34, 46, 62), bevel=0), *[box((x, -0.075, 0), (0.03, 0.02, 0.86), C["steel"], bevel=0) for x in (-0.34, 0, 0.34)]], (0, -0.62, 5.75), pitch=-42)
    parts += [rod((0, 0, 5.6), (0, -0.6, 5.7), 0.06, C["steel"], 5), tube([(0.2, -0.3, 3.4), (0.3, -0.1, 3.0), (0.14, 0.17, 2.4), (0.18, 0.1, 1.4), (0.5, 0.3, 0.3), (1.0, 0.6, 0.05)], 0.045, C["rubber"], 4, 2)]
    parts.append(mat(FABRIC, cloth([[(1.0 + 0.0 * i, 0.03 + 0.3 * j, 7.3 - 0.13 * i - 0.05 * j * j) for j in range(4)] for i in range(2)], 0.03, C["paint"], lambda t, q: mix(C["paint"], C["canvas"], 0.6 * q)))[0])
    dust([p for p in flat(parts)], 0, 1.4)
    return done(parts, reach=0.8, ground=0.0, shade=0.5)


def power_pole():
    """12 high; the insulators carry the two wires from the Windworks."""
    return done(pole_parts(random.Random(71)), reach=1.5, ground=0.1, shade=0.55)


def bench_log():
    """Seat hewn from a split trunk on two sawn feet: the top is worn pale, the bark is left on below."""
    rng = random.Random(72)
    half = 3.7
    rows, verts, paints = 9, [], []
    sides = 9
    for i in range(rows):
        t = i / (rows - 1)
        x = -half + 2 * half * t + (0.12 if i in (0, rows - 1) else 0) * rng.uniform(-1, 1)
        r = 1.05 + 0.08 * math.sin(t * 5) - 0.12 * t
        dip = 0.1 * math.sin(math.pi * min(max((t - 0.12) / 0.76, 0), 1)) ** 0.6
        y0 = 0.1 * math.sin(t * 4 + 1)
        for j in range(sides):
            a = math.pi + math.pi * j / (sides - 1)
            rib = 1 + 0.06 * math.cos(j * 2.4 + t * 3)
            verts.append((x + 0.1 * math.sin(j * 1.9) * (i in (0, rows - 1)), y0 + math.cos(a) * r * rib, 1.75 + math.sin(a) * r * 0.82 * rib))
            paints.append(mix(C["bark"], C["bark_dark"], 0.5 + 0.4 * math.cos(j * 2.4 + t * 3)))
        for y in (0.72, 0.0, -0.72):
            verts.append((x, y0 + y * r, 1.8 - dip * (1.25 if y == 0 else 0.8)))
            paints.append(mix(C["canvas"], C["bark"], 0.25 + 0.3 * abs(y) + 0.12 * math.sin(x * 5 + y * 3)) if 0 < i < rows - 1 else HUSK)
    n = sides + 3
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rows - 1) for j in range(n)]
    for i in (0, rows - 1):  # sawn ends with a pale heart
        c = len(verts)
        x = verts[i * n][0]
        verts.append((x + (0.05 if i else -0.05), 0.05, 1.42))
        paints.append(mix(C["canvas"], C["paint"], 0.25))
        verts += [V(verts[i * n + j]) for j in range(n)]
        paints += [mix(C["canvas"], C["bark"], 0.45 if j % 2 else 0.25) for j in range(n)]
        faces += [(c, c + 1 + j, c + 1 + (j + 1) % n) for j in range(n)]
    parts = [mat(WOOD, make(verts, faces, C["bark"], paints, name="Seat"))[0]]
    for x, seed in ((-2.3, 1), (2.2, 2)):
        parts.append(log([(x, 0, -0.5, 0.78), (x + 0.03, 0, 0.5, 0.7), (x, 0, 1.15, 0.72)], sides=9, steps=1, seed=seed, lobes=4))
    parts += [stone((-3.1, -0.9, 0.0), (0.9, 0.7, 0.5), 801, worn=0), stone((2.9, 0.8, 0.0), (1.0, 0.8, 0.6), 802, worn=0)]
    # crack held by an iron clamp; a cup somebody forgot
    parts += mat(METAL, [box((3.2, 0.0, 1.76), (0.16, 1.1, 0.07), C["rust"], bevel=0), *bolts([(3.2, y, 1.78) for y in (-0.42, 0.42)], (0, 0, 1), 0.09, C["metal_dark"])])
    parts += put(mat(METAL, lathe([(0, 0), (0.2, 0), (0.22, 0.45), (0.17, 0.45), (0.15, 0.1), (0, 0.1)], C["metal"], 8, [C["metal_dark"], C["metal"], o.worn(C["metal"]), C["metal_dark"], C["soot"], C["soot"]])) + mat(METAL, [box((0.29, 0, 0.24), (0.14, 0.05, 0.24), C["metal"], bevel=0)]), (-2.7, 0.35, 1.74), yaw=30)
    skin = fl.Skin(7)
    for i in range(16):
        a = i * 2.4
        x = -2.3 if i % 2 else 2.2
        p = V((x + math.cos(a) * 0.8, math.sin(a) * 0.75, -0.1))
        for q in range(3):
            skin.leaf(p, (fl.polar(a + rng.uniform(-0.6, 0.6)) * 0.5 + V((0, 0, 1))).normalized(), fl.polar(a), rng.uniform(0.6, 1.1), 0.14, C["olive"], DRY, V((x, 0, 0)))
    out = done(parts, reach=0.9, ground=0.1, shade=0.58, smooth=45)
    out[LEAVES] = skin.object("Leaves")
    return out


# ---------------------------------------------------------------- table and pictures

BUILD = {}


def _register(name, function, *materials):
    BUILD[name] = (function, materials)


_register("windworks", windworks, WOOD, METAL, FABRIC, STONE, GLOW, LEAVES)
_register("windworks_rotor", windworks_rotor, WOOD, METAL, FABRIC)
_register("sunstalk_a", sunstalk_a, WOOD, LEAVES)
_register("sunstalk_b", sunstalk_b, WOOD, LEAVES)
_register("sunstalk_deck", sunstalk_deck, WOOD, METAL, FABRIC, GLOW)
_register("reed_wall", reed_wall, WOOD, LEAVES)
_register("reed_wall_bent", reed_wall_bent, WOOD, LEAVES)
_register("reed_gate", reed_gate, LEAVES, FABRIC, METAL, GLOW)
_register("water_wheel", water_wheel, WOOD, METAL, FABRIC, STONE, "water")
_register("water_wheel_wheel", water_wheel_wheel, WOOD, METAL)
_register("drystone_wall", drystone_wall, STONE, LEAVES)
_register("cairn", cairn, STONE, METAL, FABRIC)
_register("wind_gauge", wind_gauge, METAL, FABRIC, GLOW)
_register("power_pole", power_pole, WOOD, METAL, STONE)
_register("bench_log", bench_log, WOOD, METAL, STONE, LEAVES)


FAR = {"windworks": windworks_far, "windworks_rotor": windworks_rotor_far, "sunstalk_a": lambda: sunstalk_a(True), "sunstalk_b": lambda: sunstalk_b(True)}


def look(name, mode):
    key = f"Look_{name}_{mode}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.use_backface_culling = True
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.5 if name == METAL else 0.85
    if mode == "clay":
        shader.inputs["Base Color"].default_value = (0.5, 0.48, 0.46, 1)
    elif mode == "black":
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        out = gamma.outputs[0]
        if name == STONE:  # Studio tints the rock to slate
            grey = tree.nodes.new("ShaderNodeMix")
            grey.data_type, grey.blend_type = "RGBA", "MULTIPLY"
            grey.inputs[0].default_value = 1
            grey.inputs[7].default_value = (0.52, 0.62, 0.78, 1)
            tree.links.new(out, grey.inputs[6])
            out = grey.outputs[2]
        tree.links.new(out, shader.inputs["Base Color"])
        if name == GLOW:
            tree.links.new(out, shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.2
    return m


def dress(ob, mode):
    name = next((m for m in ROBLOX if ob.name.split(".")[0].endswith("_" + m)), "plain")
    ob.data.materials.clear()
    ob.data.materials.append(look(name, mode))


def dummy(at):
    body = [box((0, 0, 3.0), (2, 1, 2), (0.3, 0.42, 0.55), bevel=0.1), box((0, 0, 4.5), (1.1, 1.1, 1.0), (0.75, 0.62, 0.5), bevel=0.2)]
    body += [box((s * 0.5, 0, 1), (0.95, 0.95, 2), (0.2, 0.22, 0.26), bevel=0.08) for s in (-1, 1)] + [box((s * 1.5, 0, 3), (0.95, 0.95, 2), (0.3, 0.42, 0.55), bevel=0.08) for s in (-1, 1)]
    ob = k.keep(body, "Dummy")
    ob.location = at
    return ob


def ground(radius=None, drop=14.0, slope=16.0, low=0.0):
    """Meadow; with a radius it is a hill top that falls away behind it."""
    n, rings = 48, [0, 8, 16, 21, 24, 28, 34, 44, 60, 90, 140, 400]
    verts, faces = [], []
    for r in rings:
        for q in range(n):
            a = q / n * TAU
            z = low
            if radius and r > radius:
                t = min((r - radius) / slope, 1)
                z -= drop * t * t * (3 - 2 * t)
            p = V((math.cos(a) * r, math.sin(a) * r, z))
            p.z += (noise.noise(p * 0.05) * 1.6 if r > (radius or 40) + 4 else 0) - 0.02
            verts.append(p)
    for i in range(len(rings) - 1):
        for q in range(n):
            faces.append((i * n + q, (i + 1) * n + q, (i + 1) * n + (q + 1) % n, i * n + (q + 1) % n))
    ob = make(verts, faces, k.rgb(94, 122, 66), face_out=(0, 0, 1), name="Floor")
    recolor(ob, lambda p, c: mix(c, k.rgb(120, 134, 76), 0.5 + 0.5 * noise.noise(p * 0.12)))
    bpy.context.view_layer.objects.active = ob
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


def studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.62, 0.8, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.05, (1, 0.93, 0.82)
    sun.rotation_euler = (0.85, 0.1, -0.7)
    bpy.context.collection.objects.link(sun)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.clip_end = 2000
    bpy.context.collection.objects.link(camera)
    scene.camera = camera


def shoot(path, eye, target, lens=30, size=(960, 720), mode="colour"):
    scene = bpy.context.scene
    for ob in scene.objects:
        if ob.type == "MESH":
            dress(ob, mode if ob.name != "Floor" or mode == "black" else "colour")
    sky = scene.world.node_tree.nodes["Background"].inputs
    sky[0].default_value = (1, 1, 1, 1) if mode == "black" else (0.42, 0.62, 0.8, 1)
    scene.camera.data.lens = lens
    scene.camera.location = eye
    scene.camera.rotation_euler = (V(target) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)


def build(name, folder=None, quiet=False):
    pieces = BUILD[name][0]()
    if set(pieces) != set(BUILD[name][1]):
        print("ERROR materials of", name, sorted(pieces))
    total = 0
    for m, ob in pieces.items():
        ob.name = f"{name}_{m}"
        ob.data.calc_loop_triangles()
        total += len(ob.data.loop_triangles)
        if folder:
            k.export(ob, folder / f"{name}_{m}.json", {"material": ROBLOX[m]})
    print("TOTAL", name, total, {m: len(ob.data.loop_triangles) for m, ob in pieces.items()})
    return pieces


def build_far(name, folder):
    ob = FAR[name]()
    ob.name = name + "_far"
    k.export(ob, folder / f"{name}_far.json", {"material": "SmoothPlastic"})
    return ob


def windworks_scene(folder, args):
    build("windworks", folder)
    for ob in build("windworks_rotor", folder).values():
        ob.location = HUB
    ground(21)
    studio()
    dummy((-3, -15, 0.2))
    dummy((3.0, -11.2, DECK))
    shots = {
        "far": ((-40, -250, -8), (0, 0, 42), 60, (900, 900)),
        "side": ((-150, -60, 20), (0, 4, 44), 45, (900, 900)),
        "path": ((-26, -62, -4), (0, 0, 34), 24, (960, 960)),
        "yard": ((-9, -33, 5.5), (1, 0, 12), 24, (1100, 800)),
        "deck": ((12, -36, 34), (0, -4, 27), 28, (1100, 800)),
        "back": ((-48, 52, 16), (0, 2, 34), 26, (960, 960)),
        "cap": ((-34, -36, 72), (0, 2, 62), 40, (1100, 800)),
        "gen": ((3, -21, 5), (2.5, 0, 5), 24, (1100, 800)),
    }
    want = [a[7:] for a in args if a.startswith("--shot=")] or list(shots)
    for n in want:
        eye, target, lens, size = shots[n]
        shoot(folder / f"windworks_{n}", eye, target, lens, size)
    if "--quick" not in args:
        shoot(folder / "windworks_black", *shots["far"][:3], (700, 700), "black")
        shoot(folder / "windworks_blackside", *shots["side"][:3], (700, 700), "black")
        shoot(folder / "windworks_clay", *shots["path"][:3], (960, 960), "clay")
        for ob in list(bpy.data.objects):
            if ob.name.startswith("windworks"):
                bpy.data.objects.remove(ob)
        build_far("windworks", folder)
        build_far("windworks_rotor", folder).location = HUB
        shoot(folder / "windworks_lod", *shots["far"][:3], (700, 700))
        shoot(folder / "windworks_lodside", *shots["side"][:3], (700, 700))


def place(name, folder, at=(0, 0, 0), yaw=0.0, scale=1.0):
    obs = list(build(name, folder).values())
    for ob in obs:
        ob.location, ob.rotation_euler, ob.scale = at, (0, 0, math.radians(yaw)), (scale,) * 3
    return obs


def copies(obs, at, yaw=0.0, scale=1.0):
    for ob in obs:
        new = bpy.data.objects.new(ob.name.replace("_", "x_", 1), ob.data)
        new.name = "c" + ob.name
        bpy.context.collection.objects.link(new)
        new.location, new.rotation_euler, new.scale = at, (0, 0, math.radians(yaw)), (scale,) * 3


def stalks_scene(folder, args):
    a = place("sunstalk_a", folder)
    place("sunstalk_deck", folder)
    b = place("sunstalk_b", folder, (15, 9, -0.6), 25)
    copies(b, (-13, 14, -0.8), 170, 0.8)
    ground(26)
    studio()
    dummy((-2.0, -6.6, TIER))
    dummy((-13.5, -10, 0))
    shots = {"path": ((-24, -46, 5), (1, 0, 22), 26, (960, 960)), "deck": ((-7, -34, 18), (0, 0, 12), 30, (1100, 800)), "head": ((-9, -30, 24), (0, -6, 38), 32, (1000, 800)), "back": ((-34, 34, 9), (0, 0, 17), 26, (960, 960)), "under": ((-1, -26, 5.5), (0, 0, 13), 24, (1000, 900)), "far": ((-60, -240, 6), (0, 0, 22), 90, (800, 800))}
    for n in [x[7:] for x in args if x.startswith("--shot=")] or shots:
        shoot(folder / f"sunstalk_{n}", *shots[n])
    shoot(folder / "sunstalk_black", *shots["far"][:3], (700, 700), "black")
    for ob in list(bpy.data.objects):
        if "sunstalk" in ob.name:
            bpy.data.objects.remove(ob)
    build_far("sunstalk_a", folder)
    build_far("sunstalk_b", folder).location = (15, 9, -0.6)
    shoot(folder / "sunstalk_lod", *shots["far"])


def reed_scene(folder, args):
    w = place("reed_wall", folder)
    b = place("reed_wall_bent", folder)
    g = place("reed_gate", folder)
    for ob in w + b + g:
        ob.location.z = -900
    for r, step, obs in ((10, 36, w), (18, 31.83, b), (26, 22.0, w)):
        n = round(360 / step)
        for i in range(n):
            a = i * 360 / n + 8
            if r == 26 and i in (12, 5) or r == 18 and i == 6 or r == 10 and i == 4:
                if r == 26:
                    copies(g, (math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, 0), a + 90)
                continue
            # -Y of the piece looks outwards
            copies(obs, (math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, 0), a + 90)
    ground()
    studio()
    aa = math.radians(12 * 360 / 16 + 8)
    d = V((math.cos(aa), math.sin(aa), 0))
    dummy(d * 29)
    shoot(folder / "reed_gate", d * 42 + V((3, 0, 5.5)), d * 26 + V((0, 0, 4.5)), 30, (1100, 800))
    shoot(folder / "reed_lane", d * 22 + V((0, 0, 5.5)), d * 21 + V((-20, 4, 4)), 22, (1100, 800))
    shoot(folder / "reed_top", d * 48 + V((0, 0, 34)), (0, 0, 0), 30, (1100, 800))
    shoot(folder / "reed_close", V((0, -34, 5)), V((0.0, -26, 4)), 26, (1100, 800))


def wheel_scene(folder, args):
    place("water_wheel", folder)
    for ob in place("water_wheel_wheel", folder):
        ob.location = AXLE
    ground(low=-0.6)
    river = make([(-5, -40, 1.0), (2.6, -40, 1.0), (2.6, 40, 1.0), (-5, 40, 1.0)], [(0, 1, 2, 3)], k.rgb(50, 110, 115), face_out=(0, 0, 1))
    river.name = "Floor.001"
    studio()
    dummy((-7.5, -5, -0.6))
    shoot(folder / "wheel_a", (-19, -20, 6), (1.5, 0, 6.8), 28, (1100, 900))
    shoot(folder / "wheel_b", (20, -17, 8), (2.5, 0, 6.8), 28, (1100, 900))
    shoot(folder / "wheel_c", (-7, -10, 5), (0, 0, 7), 24, (900, 900))


def small_scene(folder, args):
    w = place("drystone_wall", folder, (0, 6, 0))
    copies(w, (12, 6, 0))
    place("cairn", folder, (-13, 2, 0), 20)
    place("wind_gauge", folder, (12, -3, 0), 15)
    place("power_pole", folder, (-7, 14, 0))
    place("bench_log", folder, (1, -2, 0), -8)
    ground()
    studio()
    dummy((5.6, -1, 0))
    shoot(folder / "small_all", (-4, -27, 6), (0, 2, 4), 26, (1300, 800))
    shoot(folder / "small_wall", (3, -7.5, 5), (2.4, 6, 1.4), 30, (1000, 700))
    shoot(folder / "small_cairn", (-17, -9, 5), (-13, 2, 3), 34, (800, 800))
    shoot(folder / "small_gauge", (7, -14, 5), (12, -3, 4.8), 32, (800, 900))
    shoot(folder / "small_bench", (-3, -10, 4.4), (1, -2, 1), 36, (1000, 700))
    shoot(folder / "small_pole", (-14, 0, 5), (-7, 14, 7), 32, (700, 900))


# ---------------------------------------------------------------- anchors and colliders, written in Roblox axes

def spot(x, y, z, front=None):
    """Point; `front` is a Blender direction (x, y), yaw 0 looks to -Z."""
    out = {"at": [round(-x, 2) + 0.0, round(z, 2), round(y, 2)]}
    if front:
        out["yaw"] = round(math.degrees(math.atan2(front[0], -front[1])), 1) + 0.0
    return out


def solid(at, size, turn=None, walk=False):
    """Box from Blender middle, size and rotation matrix. turn = [rx, ry, rz] for CFrame.Angles."""
    m = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    r = m @ (turn or Matrix.Identity(3)) @ m.transposed()
    angles = (math.atan2(-r[1][2], r[2][2]), math.asin(max(min(r[0][2], 1), -1)), math.atan2(-r[0][1], r[0][0]))
    return {"at": [round(-at[0], 2) + 0.0, round(at[2], 2), round(at[1], 2)], "size": [round(size[0], 2), round(size[2], 2), round(size[1], 2)], "turn": [round(math.degrees(a), 2) + 0.0 for a in angles], "walk": walk}


def ramp_box(a, b, width, thick=0.6, walk=True):
    """Top face runs from the middle of edge a to the middle of edge b."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = V((-way.y, way.x, 0)).normalized()
    up = side.cross(way) * -1
    up = up if up.z > 0 else -up
    turn = Matrix((way.cross(up).normalized(), way, up)).transposed()
    return solid((a + b) / 2 - up * thick / 2, (width, (b - a).length, thick), turn, walk)


def rail_box(a, b, high=3.6):
    """Upright box over a rail from a to b (points on the floor); leans along with a stair."""
    a, b = V(a), V(b)
    flat_ = V((b.x - a.x, b.y - a.y, 0))
    way = (b - a).normalized()
    side = V((-flat_.y, flat_.x, 0)).normalized()
    up = way.cross(side) * -1
    up = up if up.z > 0 else -up
    return solid((a + b) / 2 + V((0, 0, high / 2)), (0.5, (b - a).length, high * up.z), Matrix((way.cross(up).normalized(), way, up)).transposed())


def trunk_box(a, b, width):
    a, b = V(a), V(b)
    way = (b - a).normalized()
    x = V((0, 1, 0)).cross(way).normalized()
    return solid((a + b) / 2, (width, width, (b - a).length), Matrix((x, way.cross(x), way)).transposed())


def anchor_table():
    table = {}
    # Windworks
    boxes = []
    for sx, sy in LEGS:
        for z0, z1, w in ((-1, 7, 2.9), (7, 21.5, 2.5), (22, 54, 1.8)):
            boxes.append(trunk_box(leg_at(sx, sy, z0), leg_at(sx, sy, z1), w))
    x, y, e = sum(STAIR_X) / 2, sum(STAIR_Y) / 2, HALF - 0.45
    y8 = STAIR_Y[0] - 1.6
    boxes += [solid((0, (-HALF + STAIR_Y[0] - 0.2) / 2, DECK - 0.5), (2 * HALF, HALF + STAIR_Y[0] - 0.2, 1.0), walk=True), solid(((TOP_X + HALF) / 2, y - 0.1, DECK - 0.5), (HALF - TOP_X, 6.2, 1.0), walk=True)]
    boxes += [ramp_box((x, FOOT_Y - 0.7, 0), (x, y8 - 0.68, LAND), 6), solid((x, (y8 - 0.68 + STAIR_Y[1]) / 2, LAND - 0.4), (6, STAIR_Y[1] - y8 + 0.68, 0.8), walk=True), ramp_box((STAIR_X[1] - 0.66, y, LAND), (TOP_X - 0.66, y, DECK), 6), solid((TOP_X - 0.2, y, DECK - 0.4), (1.2, 6, 0.8), walk=True)]
    well, far = STAIR_Y[0] - 0.55, STAIR_Y[1] - 0.35
    d = DECK
    boxes += [rail_box((-e, -e, d), (e, -e, d)), rail_box((-e, -e, d), (-e, well, d)), rail_box((e, -e, d), (e, far, d)), rail_box((TOP_X + 0.4, far, d), (e, far, d)), rail_box((-e, well, d), (TOP_X - 0.3, well, d))]
    x0, x1, y0, y1 = STAIR_X[0] + 0.25, STAIR_X[1] - 0.25, STAIR_Y[0] + 0.25, STAIR_Y[1] - 0.25
    boxes += [rail_box((x0, FOOT_Y, 0.2), (x0, y8, LAND)), rail_box((x1, FOOT_Y + 4, 2.9), (x1, y8, LAND)), rail_box((x0, y8, LAND), (x0, y1, LAND)), rail_box((x0, y1, LAND), (x1, y1, LAND)), rail_box((STAIR_X[1], y1, LAND), (TOP_X, y1, DECK)), rail_box((STAIR_X[1], y0, LAND), (TOP_X - 6, y0, LAND + 6.9))]
    for px, py, top in ((x0, 8.6, LAND), (x0, y1, LAND), (x1, y1, LAND), (TOP_X - 2.5, y1, DECK - 3), (HALF - 0.9, y1, DECK - 1)):
        boxes.append(solid((px, py, (top - 3) / 2), (1.1, 1.1, top + 3)))
    boxes += [solid((0, 0, 3.9), (7.6, 7.6, 7.8)), solid((0, 0, 32), (1.8, 1.8, 48)), solid((4.6, -4.4, 2.9), (3.0, 2.2, 5.0), Matrix.Rotation(math.radians(28), 3, "Z"))]
    boxes += [solid((0, 10.4, 3.6), (20, 0.9, 8)), solid((*POLE, 6), (1.1, 1.1, 14)), solid((10.5, -3.4, DECK + 1.7), (2.6, 7.4, 3.4)), solid((-12.55, -4.9, DECK + 0.6), (1.3, 8.2, 1.2)), solid((9.3, -10.9, DECK + 2.5), (2.4, 2.4, 5))]
    table["windworks"] = {"size": [37.3, 79.0, 52.4], "anchors": {
        "rotor": spot(*HUB, (0, -1)), "yard": spot(0, -18, 0.3, (0, -1)), "generator": spot(1.5, -7.6, 0.1, (0, -1)), "cabinet": spot(3.3, -6.9, 0.1, (-0.47, -0.88)), "stair_foot": spot(x, FOOT_Y - 2.5, 0.1, (0, -1)), "landing": spot(x, y, LAND, (-1, 0)),
        "deck": spot(0, -10.6, DECK, (0, -1)), "deck_right": spot(10.6, 5.5, DECK, (1, 0)), "deck_inside": spot(-3.6, 3, DECK, (0, -1)), "sign": spot(-5.5, -17.5, 0, (0, -1)), "hoist_basket": spot(13.3, -15.4, 9.6),
        "lamp_deck": spot(-9.35, -13.2, DECK + 5.6), "lamp_stair": spot(-7.95, FOOT_Y + 0.2, 5.5), "lamp_gate": spot(1.2, -7.6, 19.3), "lamp_cap": spot(0, -11.35, 66.1), "screen": spot(3.9, -5.0, 4.2, (-0.47, -0.88)),
        "pole": spot(*POLE, 0), "cable_out_1": spot(POLE[0] - 1.3, POLE[1] - 0.32, 12.95, (1, 0)), "cable_out_2": spot(POLE[0] + 1.3, POLE[1] - 0.32, 12.85, (1, 0)), "slide_SL04": spot(16.9, -15.3, 4, (0.7, -0.7)), "tail_tip": spot(0, 36, 66)}, "colliders": boxes}
    table["windworks_rotor"] = {"size": [57.0, 57.0, 12.7], "origin": "on the axle; place it at windworks.anchors.rotor, turn round its Z axis", "anchors": {"axle": spot(0, 0, 0, (0, -1)), "radius": 28.9}, "colliders": []}
    # sunstalks
    for name, points, size in (("sunstalk_a", STALK_A, [21, 46.4, 26]), ("sunstalk_b", STALK_B, [27, 41, 20])):
        path = [V(q[:3]) for q in points]
        radii = [q[3] for q in points]
        boxes = [trunk_box(path[i], path[i + 1], (radii[i] + radii[i + 1]) * 0.9) for i in range(len(path) - 1)]
        boxes += [solid((0, 0, 0.3), (7.4, 7.4, 1.8), Matrix.Rotation(math.radians(a), 3, "Z")) for a in (0, 45)]
        head = (-0.15, -10.2, 38.0) if name.endswith("a") else (8.95, -4.95, 33.6)
        table[name] = {"size": size, "anchors": {"head": spot(*head), "foot": spot(0, -7, 0, (0, -1))}, "colliders": boxes}
    r, rad = RING_OUT, math.radians
    boxes = [solid((0, 0, TIER - 0.35), (2 * r, 2 * r * math.tan(math.pi / 8), 0.7), Matrix.Rotation(rad(a), 3, "Z"), True) for a in (0, 45, 90, 135)]
    a0, a1, a2 = rad(STEPS[0]), rad(STEPS[1]), rad(STEPS[1] - 24)
    mid, count = r + 3.3, 14
    line = lambda r_, t, dz=0.0: fl.polar(a0 + (a1 - a0) * t) * r_ + V((0, 0, min(TIER * t + dz, TIER)))
    boxes += [ramp_box(line(mid, max(i / 5, -0.04), 0.43 if i else 0.1), line(mid, (i + 1) / 5 + 0.02, 0.43), 6.0) for i in range(5)]
    boxes.append(solid(fl.polar((a1 + a2) / 2) * (mid - 0.3) + V((0, 0, TIER - 0.35)), (6.6, 5.6, 0.7), Matrix.Rotation((a1 + a2) / 2, 3, "Z"), True))
    ring = lambda a: fl.polar(rad(a)) * (r - 0.35) + V((0, 0, TIER))
    for chain in ((GATE + 21, GATE + 45, GATE + 69, GATE + 93, GATE + 117, GATE + 141, STEPS[1] - 24), (STEPS[1] + 1, 136, 160, 184, 208, 232, GATE + 360 - 21)):
        boxes += [rail_box(ring(a), ring(b)) for a, b in zip(chain, chain[1:])]
    boxes += [rail_box(line(r + 5.95, i / 5), line(r + 5.95, (i + 1) / 5)) for i in range(5)] + [rail_box(line(r + 0.5, 0.3), line(r + 0.5, 0.62))]
    boxes += [rail_box(fl.polar(a1) * (r + 5.95) + V((0, 0, TIER)), fl.polar(a2) * (r + 5.95) + V((0, 0, TIER))), rail_box(fl.polar(a2) * (r + 5.95) + V((0, 0, TIER)), ring(STEPS[1] - 24))]
    u, v = fl.polar(rad(GATE)), fl.polar(rad(GATE + 90))
    up = lambda far, z: u * (r + far) + V((0, 0, TIER + z))
    boxes += [ramp_box(up(-1.2, 0.35), up(0.6, 0.28), 5), ramp_box(up(0.6, 0.28), up(2.6, -0.66), 5), ramp_box(up(2.6, -0.66), up(5.2, -2.46), 5)]
    boxes += [solid(u * (r - 0.4) + v * s * 3.25 + V((0, 0, TIER + 3.4)), (0.7, 0.7, 7.4)) for s in (-1, 1)]
    table["sunstalk_deck"] = {"size": [25.1, 22.6, 30.6], "fits": "sunstalk_a at the same origin and yaw", "anchors": {
        "slide": {**spot(*(u * (r + 5.0) + V((0, 0, TIER - 2.3))), (u.x, u.y)), "pitch": -35}, "slide_gate": spot(*(u * (r - 1.5) + V((0, 0, TIER))), (u.x, u.y)), "stair_foot": spot(*(fl.polar(a0 + 0.14) * mid), (fl.polar(a0 + 1.57).x, fl.polar(a0 + 1.57).y)),
        "deck": spot(-5.6, 0.5, TIER, (-1, 0)), "deck_2": spot(6.2, 1.5, TIER, (1, 0)), "lamp": spot(*(u * (r - 0.4) - v * 3.5 + V((0, 0, TIER + 6.1)))), "swing_bar": spot(*(u * (r - 0.4) + V((0, 0, TIER + 5.0))))}, "colliders": boxes}
    # maze
    table["reed_wall"] = {"size": [10.0, 7.9, 2.4], "anchors": {"end_1": spot(5, 0, 0), "end_2": spot(-5, 0, 0)}, "note": "collider is 10 high so that nobody jumps over; on a circle turn by the angle, 7 pieces at radius 10 (less openings), 16 at radius 26", "colliders": [solid((0, 0, 5), (10, 1.9, 10.4))]}
    table["reed_wall_bent"] = {"size": [10.4, 7.9, 2.8], "anchors": {"end_1": spot(math.sin(5 / BEND) * BEND, BEND - math.cos(5 / BEND) * BEND, 0), "end_2": spot(-math.sin(5 / BEND) * BEND, BEND - math.cos(5 / BEND) * BEND, 0), "circle_middle": spot(0, BEND, 0)}, "note": "bent for radius 18; front (-Z) is the outer side; 11 pieces close the circle with a step of 32.7 degrees and 1.03 in length",
                               "colliders": [solid((math.sin(a) * BEND, BEND - math.cos(a) * BEND, 5), (3.6, 1.9, 10.4), Matrix.Rotation(a, 3, "Z")) for a in (-3.33 / BEND, 0, 3.33 / BEND)]}
    table["reed_gate"] = {"size": [11.6, 10.6, 4.2], "anchors": {"way": spot(0, 0, 0, (0, -1)), "lamp": spot(-2.2, -0.78, 7.6), "wall_1": spot(4.9, 0, 0), "wall_2": spot(-4.9, 0, 0)}, "colliders": [solid((s * 4.0, 0, 5), (1.9, 2.0, 10.4)) for s in (-1, 1)] + [solid((0, 0, 9.3), (6.2, 1.6, 1.6))]}
    # water wheel
    boxes = [trunk_box((3.35 * 1.08 if s > 0 else -2.95 * 1.08, q * 3.9, -1), (3.35 if s > 0 else -2.95, 0, 8.6), 1.1) for s in (-1, 1) for q in (-1, 1)]
    boxes += [solid((3.35 * 1.12 if s > 0 else -2.95 * 1.12, q * 4.7, -0.9), (2.8, 2.6, 2.4)) for s in (-1, 1) for q in (-1, 1)]
    boxes += [solid((3.9, q * 2.0, 4.2), (0.9, 0.9, 13.6)) for q in (-1, 1)] + [ramp_box((1.6, 0, 12.0), (12, 0, 11.2), 2.6, 1.6, False), trunk_box((10.6, -2.0, -2), (10.6, 0.2, 9.8), 0.9), trunk_box((10.6, 2.0, -2), (10.6, -0.2, 9.8), 0.9), solid((0, 0, 7.1), (2.9, 9.0, 9.0), Matrix.Rotation(math.radians(45), 3, "X")), solid((0, 0, 7.1), (2.9, 9.0, 9.0))]
    table["water_wheel"] = {"size": [16.0, 13.7, 12.8], "anchors": {"wheel": spot(*AXLE), "water_line": spot(0, 0, 1.2), "spout": spot(12.0, 0, 10.7, (1, 0)), "brake": spot(-5.2, -2.6, 0, (1, 0))}, "note": "origin stands on the bed of the bank, feet reach 2.4 below; river runs along Z; the last two boxes fill the wheel", "colliders": boxes}
    table["water_wheel_wheel"] = {"size": [5.8, 13.2, 13.2], "origin": "on the axle, axis X; place it at water_wheel.anchors.wheel, at the bottom the paddles move with the river", "anchors": {"axle": spot(0, 0, 0)}, "colliders": []}
    # small things
    table["drystone_wall"] = {"size": [12.0, 3.5, 2.2], "anchors": {"end_1": spot(6, 0, 0), "end_2": spot(-6, 0, 0), "gap": spot(2.5, 0, 2.2)}, "colliders": [solid((-2.5, 0, 1.4), (7, 1.9, 3.6)), solid((2.5, 0, 0.9), (3, 1.9, 2.6)), solid((5, 0, 1.4), (2, 1.9, 3.6))]}
    table["cairn"] = {"size": [7.8, 7.4, 6.9], "anchors": {"plate": spot(0.3, -2.7, 1.75, (0.1, -0.99)), "top": spot(0.5, 0, 4.1)}, "colliders": [solid((0, 0, 0.5), (5.8, 5.2, 1.6)), solid((0.1, 0, 1.9), (3.6, 3.2, 1.6)), solid((0.25, 0, 3.2), (1.9, 1.7, 1.6))]}
    table["wind_gauge"] = {"size": [7.3, 9.0, 6.7], "anchors": {"cups": spot(1.35, 0, 8.35), "screen": spot(-0.25, -0.7, 4.2, (0, -1)), "read": spot(0, -3.2, 0, (0, 1))}, "colliders": [solid((0, 0, 4.2), (0.9, 0.9, 8.4)), solid((0, 0, 0.9), (2.8, 2.8, 1.8))]}
    table["power_pole"] = {"size": [3.8, 13.4, 3.1], "anchors": {"cable_1": spot(-1.3, -0.32, 12.95), "cable_2": spot(1.3, -0.32, 12.85)}, "note": "cross arm lies along X, so the line runs along Z", "colliders": [solid((0, 0, 6), (1.0, 1.0, 14))]}
    table["bench_log"] = {"size": [7.6, 2.3, 2.3], "anchors": {"seat_1": spot(-1.6, 0, 1.75, (0, -1)), "seat_2": spot(1.5, 0, 1.75, (0, -1))}, "colliders": [solid((0, 0, 0.85), (7.4, 2.0, 1.75), walk=True)]}
    for name, entry in table.items():
        entry["materials"] = {m: ROBLOX[m] for m in BUILD[name][1]}
        entry["far"] = name in FAR
    return table


def anchors():
    path = Path(__file__).resolve().parents[2] / "world" / "anchors" / "terraces.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    table = anchor_table()
    rows = []
    for name, entry in table.items():
        inner = [f'    "{key}": ' + (json.dumps(value) if key not in ("anchors", "colliders") or not value else ("{\n" + ",\n".join(f'      "{a}": {json.dumps(b)}' for a, b in value.items()) + "\n    }" if key == "anchors" else "[\n" + ",\n".join("      " + json.dumps(b) for b in value) + "\n    ]")) for key, value in entry.items()]
        rows.append(f'  "{name}": {{\n' + ",\n".join(inner) + "\n  }")
        print("ANCHORS", name, len(entry["colliders"]), "boxes")
    path.write_text("{\n" + ",\n".join(rows) + "\n}\n")


def show_colliders(name, at=(0, 0, 0)):
    """Thin orange (walkable: blue) frames of the boxes, read back from Roblox axes."""
    back = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).transposed()
    for c in anchor_table()[name]["colliders"]:
        rx, ry, rz = (math.radians(a) for a in c["turn"])
        r = Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rz, 3, "Z")
        h = V(c["size"]) / 2
        corner = lambda sx, sy, sz: back @ (V(c["at"]) + r @ V((sx * h.x, sy * h.y, sz * h.z)))
        for a in range(8):
            for bit in (1, 2, 4):
                if not a & bit:
                    p, q = ([(1 if n & b else -1) for b in (1, 2, 4)] for n in (a, a | bit))
                    ob = rod(corner(*p) + V(at), corner(*q) + V(at), 0.09, (0.1, 0.5, 1) if c["walk"] else (1, 0.3, 0), 4)
                    k._paint(ob, [tuple(ob["color"])] * len(ob.data.vertices))
                    ob.name = "Frame"


def collider_scene(folder, args):
    place("windworks", None)
    show_colliders("windworks")
    place("sunstalk_a", None, (60, 0, 0))
    place("sunstalk_deck", None, (60, 0, 0))
    show_colliders("sunstalk_deck", (60, 0, 0))
    show_colliders("sunstalk_a", (60, 0, 0))
    place("water_wheel", None, (100, 0, 0))
    show_colliders("water_wheel", (100, 0, 0))
    ground(low=-0.5)
    studio()
    shoot(folder / "col_wind", (-44, -40, 34), (0, 0, 14), 30, (1100, 900))
    shoot(folder / "col_windback", (-30, 48, 36), (0, 2, 14), 30, (1100, 900))
    shoot(folder / "col_deck", (34, -34, 30), (60, 0, 10), 32, (1100, 900))
    shoot(folder / "col_deckback", (44, 34, 24), (60, 0, 10), 32, (1100, 900))
    shoot(folder / "col_wheel", (86, -24, 14), (102, 0, 6), 32, (900, 800))


SCENES = {"windworks": windworks_scene, "sunstalk": stalks_scene, "reeds": reed_scene, "wheel": wheel_scene, "small": small_scene, "colliders": collider_scene}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    k.reset()
    anchors()
    for name in [a for a in arguments[1:] if a[0] != "-"] or SCENES:
        k.reset()
        SCENES[name](folder, arguments)
