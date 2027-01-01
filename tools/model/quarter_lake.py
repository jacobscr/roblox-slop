"""blender -b --factory-startup --python tools/model/quarter_lake.py -- OUT_DIR [lighthouse arch stacks village bridges water colliders] [--quick] [--shot=NAME]

Crater Lake (east quarter of Bubble Meadow, docs/STIL.md version 2). The lake fills a crater: the walls are layered rock, what stands in the
water is the hard plug of the old volcano, basalt in upright columns.

lighthouse: a fishing lamp for a whole lake. The plug of the volcano leans to one side, a lattice crook of the researchers leans against it
from the other side and holds the lens cage out over the water; between rock and crook the sky shows through, that gap is its silhouette.
Plankton below answers the light. Residents cut the lower stair into the column tops, above it hangs on timber, the last flight is steel.

Same table as quarter_terraces.py: BUILD[name] = (function returning {material: mesh}, materials), FAR[name] = one light mesh.
All pieces of a model share one origin. Blender (x, y, z) arrives in Roblox as (-x, z, y). Front is -Y.
Plan: lighthouse stands at (245, -25, -6) with yaw 90, its front (-Y here) looks west. `anchors()` writes world/anchors/lake.json.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import flora2 as fl
import geology as geo
import kit as k
import outpost as o
import quarter_terraces as t
from outpost import C, FABRIC, GLOW, METAL, STONE, WOOD, beam, bolts, box, cloth, done, dust, flat, hang, lathe, make, mat, put, recolor, rod, tint
from quarter_terraces import BONE, LOG, ROPE, RUSTY, SILVER, cable, collar, lantern, lashing, log, plank, rail, ramp_box, rail_box, rope, solid, spot, timber, trunk_box, turnbuckle

mix, TAU, V = k.mix, math.tau, Vector
ROCK, LEAVES, GLASS = "rock", "leaves", "glass"
ROBLOX = {METAL: "Metal", WOOD: "Wood", FABRIC: "Fabric", GLOW: "Neon", STONE: "Slate", ROCK: "Slate", LEAVES: "SmoothPlastic", GLASS: "Glass", "mud": "Mud"}
UP = V((0, 0, 1))
PALE = mix(C["glow"], C["metal"], 0.72)  # glass
WET = k.rgb(70, 64, 58)


# ---------------------------------------------------------------- helpers

def around(r, a, z=0.0, c=(0, 0)):
    a = math.radians(a)
    return V((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z))


def wedge(r0, r1, a0, a1, z, thick, color, c=(0, 0), material=WOOD, lean=0.0):
    """Board between two angles (degrees) and two radii."""
    pts = [around(r, a, 0, c) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
    top = [z - lean, z + lean, z + lean * 0.4, z - lean * 0.7]
    verts = [p + UP * q for p, q in zip(pts, top)] + [p + UP * (q - thick) for p, q in zip(pts, top)]
    return mat(material, make(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], color, name="Board"))[0]


def hewn(r0, r1, a0, a1, z, thick, color, rng, c=(0, 0)):
    """Stone step: the same shape with broken edges and a hollow where everybody walks."""
    ob = wedge(r0, r1, a0, a1, z, thick, color, c, STONE)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        v.co += V([rng.uniform(-0.09, 0.09) for _ in range(3)])
    bm.to_mesh(ob.data)
    bm.free()
    k._paint(ob, [mix(color, geo.LIGHT, 0.3 if v.normal.z > 0.5 else 0.0) for v in ob.data.vertices])
    return ob


# ---------------------------------------------------------------- light versions of the shared helpers: a landmark may cost 14,000 triangles

def bar(a, b, radius, color, sides=3, end=None, cap=False):
    """Round bar without its hidden ends."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    u = way.orthogonal().normalized()
    w = way.cross(u)
    dots = [(math.cos(q / sides * TAU), math.sin(q / sides * TAU)) for q in range(sides)]
    verts = [p + (u * x + w * y) * rad for p, rad in ((a, radius), (b, end or radius)) for x, y in dots]
    faces = [(q, (q + 1) % sides, sides + (q + 1) % sides, sides + q) for q in range(sides)] + ([tuple(range(sides, 2 * sides))] if cap else [])
    return make(verts, faces, color, name="Bar")


def rod(a, b, radius, color, sides=6, end=None):
    return bar(a, b, radius, color, 3 if radius < 0.2 else min(sides, 5), end, radius >= 0.12)


def box(at, size, color, turn=(0, 0, 0), bevel=None, crook=0.0, taper=1.0, edge=False, cuts=0, seed=0):
    ob = o.box(at, size, color, turn, 0, crook, taper, False, cuts, seed)
    rng = random.Random(seed * 13 + int(at[0] * 7 + at[2] * 3))  # no side is one flat tone
    return recolor(ob, lambda p, c: tint(c, rng, 0.14))[0]


def beam(a, b, width, color, depth=None, edge=False, bevel=None, **more):
    if bevel == 0 and not edge:  # steel section: both ends sit in something else
        ob = make([(x * width / 2, y * (depth or width) / 2, z * (V(b) - V(a)).length / 2) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(q, (q + 1) % 4, 4 + (q + 1) % 4, 4 + q) for q in range(4)], color, name="Section")
        rng = random.Random(int(V(a).length * 9))
        return o.along(recolor(ob, lambda p, c: tint(c, rng, 0.12))[0], a, b)
    return o.along(box((0, 0, 0), (width, depth or width, (V(b) - V(a)).length), color, **more), a, b)


def panel(points, color, thick=0.12, rim=0, **more):
    return o.panel(points, color, thick, rim=rim, **more)


def log(points, sides=8, steps=2, seed=0, color=None, **more):
    big = max(q[3] for q in points)
    return t.log(points, sides=min(sides, 6 if big > 0.6 else 5 if big > 0.24 else 4), steps=1, seed=seed, color=color, **more)


def timber(a, b, width, seed=0, depth=None, color=None, edge=False, crook=0.03):
    rng = random.Random(seed * 7 + 3)
    return mat(WOOD, beam(a, b, width, color or tint(LOG, rng, 0.14), depth, crook=crook, seed=seed))[0]


def lashing(at, way, radius, turns=3, thick=0.13, sides=8):
    """Rope round a joint: one waisted roll, two tones."""
    h, dull = turns * thick * 0.85, mix(ROPE, C["bark"], 0.4)
    ob = lathe([(radius, -h), (radius * 1.1 + thick * 0.7, -h * 0.75), (radius * 1.1 + thick * 0.6, h * 0.75), (radius, h)], ROPE, 6, [C["bark_dark"], dull, mix(dull, C["bark_dark"], 0.3), C["bark_dark"]])
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(FABRIC, ob)[0]


def lantern(at, high=0.9):
    x, y, z = at
    dark = C["metal_dark"]
    out = mat(METAL, [lathe([(0.05, 0.1), (0.44, -0.2), (0.3, -0.3)], dark, 5), lathe([(0.34, -0.22 - high), (0.3, -0.4 - high), (0.0, -0.42 - high)], dark, 5)] + [bar((math.cos(a) * 0.33, math.sin(a) * 0.33, -0.25), (math.cos(a) * 0.33, math.sin(a) * 0.33, -0.25 - high), 0.04, dark) for a in (0.4, 2.5, 4.6)])
    out += mat(GLOW, lathe([(0.2, -0.26), (0.27, -0.3 - high * 0.5), (0.22, -0.24 - high)], C["lamp"], 5))
    return put(out, (x, y, z - 0.1))


def cable(a, b, sag=0.0, radius=0.07, color=None, sides=3, cells=5):
    if not sag:
        return mat(METAL, bar(a, b, radius, color or C["metal_dark"], 3))[0]
    return mat(METAL, hang(a, b, sag, radius, color or C["metal_dark"], 3, cells))[0]


def rope(a, b, sag, radius=0.08, cells=4, sides=3):
    return mat(FABRIC, hang(a, b, sag, radius, ROPE, 3, cells) if sag else bar(a, b, radius, ROPE, 3))[0]


def rail(points, rng, high=3.3, wires=1):
    """Hand rail: grown posts, a smooth pole on top, two steel cables below."""
    parts, points = [], [V(p) for p in points]
    for p in points:
        off = V((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), high + rng.uniform(0.05, 0.4)))
        parts.append(mat(WOOD, bar(p - UP * 0.9, p + off, 0.22, tint(LOG, rng, 0.18), 4, 0.15, True))[0])
    for a, b in zip(points, points[1:]):
        parts.append(mat(WOOD, bar(a + UP * (high - 0.1 + rng.uniform(-0.06, 0.06)), b + UP * (high - 0.1 + rng.uniform(-0.06, 0.06)), 0.17, tint(mix(LOG, SILVER, 0.7), rng, 0.12), 4))[0])
        parts += [cable(a + UP * h, b + UP * h, 0, 0.055, C["steel"]) for h in ((1.05, 2.1) if wires == 2 else (1.6,))]
    return parts


def coil(at, r=0.6, rows=3):
    """Rope laid down in rings."""
    profile, colors = [(r * 0.55, 0.0)], [C["bark_dark"]]
    for i in range(rows):
        profile += [(r * (1.05 - 0.06 * i), 0.1 + 0.17 * i), (r * (0.93 - 0.06 * i), 0.19 + 0.17 * i)]
        colors += [tint(ROPE, random.Random(i + int(at[0] * 9)), 0.15), mix(ROPE, C["bark_dark"], 0.55)]
    profile.append((r * 0.5, 0.12))
    colors.append(C["bark_dark"])
    return put(mat(FABRIC, lathe(profile[1:], ROPE, 9, colors[1:])), at)


def steel_rail(points, rng, high=3.4, color=None, lines=(1.75,)):
    color = color or C["metal"]
    points, parts = [V(p) for p in points], []
    for p in points:
        parts.append(bar(p - UP * 0.5, p + UP * high, 0.14, color, 3, None, True))
    for a, b in zip(points, points[1:]):
        parts.append(bar(a + UP * high, b + UP * high, 0.15, o.worn(color), 4))
        parts += [rod(a + UP * h, b + UP * h, 0.055, C["steel"], 3) for h in lines]
    return mat(METAL, parts)


def frames(path, side):
    """Across and out directions along a path whose `side` stays level."""
    out = []
    for i, p in enumerate(path):
        way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        u = (side - way * side.dot(way)).normalized()
        out.append((way, u, way.cross(u)))
    return out


def girder(points, count, width, color, rng, side, chord=0.2, lace=0.1):
    """Curved lattice with four chords. width(0..1)."""
    path = fl.even([V(p) for p in points], count)
    fr = frames(path, side)
    corner = lambda i, q: path[i] + (fr[i][1] * (1 if q in (0, 3) else -1) + fr[i][2] * (1 if q in (0, 1) else -1)) * width(i / count) / 2
    parts = [k.tube([(*corner(i, q), chord * (1 - 0.35 * i / count) * 1.15) for i in range(count + 1)], color, sides=3, steps=1) for q in range(4)]
    dark = mix(color, C["steel"], 0.55)
    for i in range(count):
        for q in range(4):
            a, b = (q, (q + 1) % 4) if (i + q) % 2 else ((q + 1) % 4, q)
            parts.append(rod(corner(i, a), corner(i + 1, b), lace, dark, 4))
            if i % 4 == 0:
                parts.append(rod(corner(i, q), corner(i, (q + 1) % 4), lace, dark, 4))
    return mat(METAL, parts), path, corner


def blades(skin, at, count, high, spread, width, tones, out=None, hang_=0.0):
    """Tuft on a ledge; `out`: direction away from the wall, blades fall over that way."""
    rng, at = skin.rng, V(at)
    for i in range(count):
        d = fl.polar(i * 2.4 + rng.uniform(-0.4, 0.4))
        if out is not None:
            d = (d * 0.7 + out).normalized()
        tall, far = high * rng.uniform(0.6, 1.1), spread * rng.uniform(0.5, 1.1)
        p = at + d * 0.15 * rng.random() - UP * 0.15
        pts = [p, p + d * far * 0.34 + UP * tall * (0.68 - hang_ * 0.1), p + d * far * 1.05 + UP * tall * (1.02 - hang_ * 1.5)]
        skin.strip(pts, V((-d.y, d.x, 0)), width * rng.uniform(0.7, 1.2), tones, (UP + d * 0.6).normalized())


TEAL = (C["teal_deep"], C["teal"], mix(C["teal"], C["olive"], 0.55))
OLIVE = (mix(C["teal_deep"], C["bark_dark"], 0.3), C["olive"], k.rgb(156, 148, 92))


# ---------------------------------------------------------------- basalt: the cooled plug of the volcano, upright columns

def cells(sites, spacing):
    """Outline of every column: the space that is nearer to it than to its neighbours. Every corner knows which neighbour its side faces."""
    out = []
    for i, a in enumerate(sites):
        poly = [(V((a.x + x * spacing * 1.5, a.y + y * spacing * 1.5)), None) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for j, b in enumerate(sites):
            if i == j or (b - a).length > spacing * 2.7:
                continue
            n, m = b - a, (a + b) / 2
            new = []
            for (p, e), (q, _) in zip(poly, poly[1:] + poly[:1]):
                dp, dq = (p - m).dot(n), (q - m).dot(n)
                if dp <= 0:
                    new.append((p, e))
                    if dq > 0 and dp != dq:
                        new.append((p.lerp(q, dp / (dp - dq)), j))
                elif dq <= 0:
                    new.append((p.lerp(q, dp / (dp - dq)), e))
            poly = new or poly
        kept = []
        for p, e in poly:
            if kept and (p - kept[-1][0]).length <= spacing * 0.16:
                kept[-1] = (kept[-1][0], e)
            else:
                kept.append((p, e))
        if len(kept) > 3 and (kept[0][0] - kept[-1][0]).length <= spacing * 0.16:
            kept.pop()
        out.append(([p for p, _ in kept], [e for _, e in kept]))
    return out


def basalt(top, radius, spacing, floor, bend, seed, water=None, moss=0.35, joints=(7, 15), turf=None):
    """`top(x, y, rng)` -> (height, flat?) or None; `bend(x, y, z)` -> place of that column at this height. Only what can be seen is built."""
    rng = random.Random(seed)
    sites, n = [], int(radius / spacing) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p = V(((i + 0.5 * (j % 2)) * spacing, j * spacing * 0.866)) + V((rng.uniform(-1, 1), rng.uniform(-1, 1))) * spacing * 0.27
            if p.length < radius + spacing * 2:
                sites.append(p)
    tops = [top(p.x, p.y, random.Random(seed * 991 + i)) if p.length < radius else None for i, p in enumerate(sites)]
    verts, faces, paints = [], [], []
    for i, (poly, near) in enumerate(cells(sites, spacing)):
        if tops[i] is None:
            continue
        here = random.Random(seed * 77 + i)
        high, level = tops[i]
        beside = [tops[j][0] if j is not None and tops[j] else floor for j in near]
        low = max(min(beside + [high]) - 1.8, floor)
        m, count = sites[i], len(poly)
        tone = mix(mix(geo.STONE, geo.DARK, here.uniform(0.0, 0.85)), geo.WARM, here.uniform(0, 0.4))
        rim = mix(tone, geo.LIGHT, 0.5)
        tilt = V((here.uniform(-1, 1), here.uniform(-1, 1))) * (0.0 if level else 0.16)
        rows, z, shift = [(low, 0.01, V((0, 0)), 0.5)], low, V((0, 0))  # height, inset, shift, darkness
        while True:
            z += here.uniform(*joints)
            if z > high - 2.0:
                break
            shift = V((here.uniform(-1, 1), here.uniform(-1, 1))) * 0.13 * spacing / 3
            rows.append((z, 0.02, shift.copy(), 0.3))
            if here.random() < 0.3:  # the edge above a joint has flaked off
                rows.append((z + here.uniform(0.5, 1.2), 0.0, shift.copy(), 0.0))
        rows.append((high - 0.2, 0.01, shift.copy(), 0.0))
        rows.append((high, 0.10, shift.copy(), 0.0))
        place = lambda q, z_, inset: V((*bend(*(m + (q - m) * (1 - inset)), z_), z_))
        start = len(verts)
        for r, (z_, inset, s, dark) in enumerate(rows):
            last = r >= len(rows) - 2
            for q in poly:
                p = place(q + s, z_, inset)
                if last:
                    p.z += (q - m).dot(tilt)
                verts.append(p)
                c = mix(rim if r == len(rows) - 1 else tone, geo.GAP, dark)
                if water is not None:
                    c = mix(c, WET, min(max((water + 1.7 - p.z) / 1.2 + noise.noise(p * 0.5) * 0.3, 0), 0.85))
                paints.append(c)
        for r in range(len(rows) - 1):
            a, b = start + r * count, start + (r + 1) * count
            faces += [(a + q, a + (q + 1) % count, b + (q + 1) % count, b + q) for q in range(count) if rows[r + 1][0] > beside[q] - 1.3]
        cap = len(verts)
        ring = [verts[start + (len(rows) - 1) * count + q].copy() for q in range(count)]
        middle = sum(ring, V((0, 0, 0))) / count
        grown = not level and noise.noise(V((m.x * 0.11, m.y * 0.11, high * 0.07 + seed))) + here.uniform(-0.25, 0.25) > 0.35 - moss and high > (water if water is not None else floor) + 2.5
        c = mix(mix(C["olive"], geo.MOSS, here.uniform(0.5, 1)), geo.STONE, here.uniform(0.1, 0.5)) if grown else mix(tone, geo.TOP, here.uniform(0.5, 0.9))
        if water is not None and high < water + 1.2:
            c = mix(c, WET, 0.45)
        verts += ring + [middle + UP * (0.16 if grown else here.uniform(-0.1, 0.05))]
        paints += [mix(c, geo.GAP, 0.12)] * count + [c]
        faces += [(cap + q, cap + (q + 1) % count, cap + count) for q in range(count)]
        if turf is not None and grown:
            turf.append(middle + UP * 0.1)
    mesh = bpy.data.meshes.new("Basalt")
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.validate()
    mesh.update()
    ob = bpy.data.objects.new("Basalt", mesh)
    bpy.context.collection.objects.link(ob)
    ob["color"] = geo.STONE
    k._paint(ob, paints)
    return ob


def fallen_column(a, b, r, seed):
    """Piece of a column that lies at the foot."""
    rng = random.Random(seed)
    n = 6
    ring = [(math.cos(i / n * TAU + rng.uniform(-0.15, 0.15)) * r * rng.uniform(0.85, 1.1), math.sin(i / n * TAU) * r * rng.uniform(0.85, 1.1)) for i in range(n)]
    far = (V(b) - V(a)).length / 2
    verts, paints = [], []
    tone = mix(geo.STONE, geo.DARK, rng.uniform(0, 0.4))
    for z, s, c in ((-far, 0.84, geo.LIGHT), (-far + 0.25, 1, tone), (far - 0.25, 1, tone), (far, 0.84, geo.LIGHT)):
        verts += [(x * s, y * s, z + (x * 0.15 if abs(z) == far else 0)) for x, y in ring]
        paints += [mix(tone, c, 0.5)] * n
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]
    return o.along(make(verts, faces, tone, paints, name="Fallen"), a, b)


def rock_done(parts, reach=5.0, shade=0.62, angle=26, seed=3):
    ob = k.keep(flat(parts), "Rock")
    ob.data.materials.clear()
    return k.finish(ob, shade=shade, shade_color=(0.45, 0.42, 0.5), light=0.05, reach=reach, ground=0.0, mottled=0.07, smooth_angle=angle, seed=seed)


# ---------------------------------------------------------------- lighthouse

QUAY, TERRACE, WATCH = 1.0, 39.4, 62.0
TURNS = [(-50, QUAY), (5, 10.35), (21, 10.35), (107, 24.96), (123, 24.96), (208, TERRACE)]  # lower stair: angle, height
LOW_IN, LOW_OUT = 13.0, 19.0
MID = (-3.6, 2.2)  # middle of the upper stair
HIGH_IN, HIGH_OUT = 7.4, 13.4
HIGH = [(-20, TERRACE), (160, WATCH)]
STONE_END = 62  # up to this angle the stair is cut into the rock
CROOK = [(25.5, 6.4, 3.0), (24.8, 6.3, 13), (22.4, 5.7, 27), (18.6, 4.5, 42), (13.9, 2.5, 56), (9.0, -0.4, 68), (3.2, -4.0, 78.3), (-2.8, -7.6, 83.9), (-6.9, -9.9, 84.4), (-9.0, -11.0, 82.0)]
CROOK_SIDE = V((-0.47, 0.88, 0)).normalized()
CELLS = 15  # fields of the lattice
CAGE = V((-9.0, -11.0, 73.6))  # the lens turns here
DECK = (-4.6, 2.2)
OUTER = [(-17.4, -9.2), (-15.6, -13.6), (-9.5, -17.0), (-4.3, -15.2), (4.3, -15.2), (10.6, -14.4), (14.2, -9.6), (14.6, -4.2)]  # edge of the terrace


def lean(z):
    f = max(z, 0) / 62
    return V((-4.6 * f**1.3, 2.4 * f**1.3))


def grow(z):
    return float(np.interp(z, [-6, 0, 10, 40, 62], [1.16, 1.07, 1.0, 0.82, 0.68]))


def plug(x, y, z):
    c, s = lean(z), grow(z)
    return V((c.x + x * s, c.y + y * s))


def table_at(rows, a):
    for (a0, z0), (a1, z1) in zip(rows, rows[1:]):
        if a <= a1:
            return z0 + (z1 - z0) * min(max((a - a0) / (a1 - a0), 0), 1)
    return rows[-1][1]


def angle_of(p):
    a = math.degrees(math.atan2(p.y, p.x))
    return a + 360 if a < -90 else a


def rock_top(x, y, rng):
    r = math.hypot(x, y)
    bundle = noise.noise(V((x * 0.16, y * 0.16, 3.3)))  # neighbours break off together
    if r < 7.1:
        return (61.2, True) if r < 5.4 else (61.2 - rng.choice((0.3, 0.6, 2.5)), False)
    p = plug(x, y, 1)
    a, b = V((14.4, -23.0)), V((10.5, -12.5))
    s = min(max((p - a).dot(b - a) / (b - a).length_squared, 0), 1)
    if (p - a.lerp(b, s)).length < 4.6:
        return QUAY - 0.04, True
    p = plug(x, y, 4)
    far = (p - V((25.5, 6.4))).length
    if far < 5.2:
        return (2.7, True) if far < 3.3 else (rng.uniform(0.2, 2.2), False)
    z = 10.0
    for _ in range(4):
        p = plug(x, y, z)
        a = angle_of(p)
        z = table_at(TURNS, a)
    rp = p.length
    front = a > 208 or a < -56
    if not front and a <= STONE_END + 3 and 11.6 < rp < 19.8:
        return z - 1.0, True
    if not front and a <= STONE_END + 3 and rp >= 19.8:
        h = z * (1 - (rp - 19.8) / 6.5) * (0.62 + 0.5 * bundle) + rng.uniform(-1.6, 0.8)
        return (max(h, -0.8), False) if rp < 24.5 else None
    if a < -22 and not front and rp <= 12.2:  # carries the right half of the terrace
        return 27.5 + 5 * bundle + rng.uniform(-2.5, 2) - max(rp - 9, 0) * 1.5, False
    if not front and rp <= 11.6:
        high = z + 3.5 + 6 * abs(bundle) + rng.uniform(0, 4)
        return max(min(high, 27 if a < 75 else 45 - (rp > 9.5) * 7), z + 2.0), False
    if front and rp <= 11.8:
        return TERRACE - 1.25, True
    wall = np.interp(rp, [11.6, 14.5, 17.5, 20.5, 23.5], [34, 26, 14, 5.5, 0.2] if front else [15, 9, 5, 2, 0])
    h = float(wall) * (1 + 0.85 * bundle) + rng.uniform(-2.2, 2.2)
    if rp > 24.2 or (rp > 21 and rng.random() < 0.35):
        return None
    return max(min(h, 36 if front else z - 3.5), -0.9), False


def lower_stair(rng):
    parts, stones = [], []
    for (a0, z0), (a1, z1) in zip(TURNS, TURNS[1:]):
        level = z1 == z0
        n = round((z1 - z0) / 1.07) if not level else 5
        for i in range(n):
            b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            z = z0 + (z1 - z0) * (i + 0.5) / n
            if b1 <= STONE_END + 2:
                cut = rng.uniform(15.2, 17.0)
                for r0, r1 in ((LOW_IN - 0.7, cut - 0.05), (cut + 0.05, LOW_OUT + rng.uniform(-0.1, 0.5))):
                    stones.append(hewn(r0, r1, b0 + 0.15, b1 + 0.5, z + rng.uniform(-0.05, 0.05), 1.3, tint(mix(geo.STONE, geo.WARM, rng.random()), rng, 0.1), rng))
            else:
                color = tint(mix(LOG, SILVER, rng.uniform(0.1, 0.75)), rng, 0.1)
                parts.append(wedge(LOW_IN + rng.uniform(-0.2, 0.15), LOW_OUT + rng.uniform(-0.15, 0.3), b0 + 0.2, b1 + (0.9 if not level else -0.2), z, 0.34, color, lean=rng.uniform(-0.05, 0.05)))
    line = lambda r, a, dz=0.0: around(r, a, table_at(TURNS, a) + dz)
    marks = [STONE_END + 1, 84, 107, 123, 151, 180, 208]
    for r in (LOW_IN + 0.5, LOW_OUT - 0.5):
        for a, b in zip(marks, marks[1:]):
            parts.append(timber(line(r, a, -0.85), line(r, b, -0.85), 0.42, int(a + r), 0.85, edge=False, crook=0))
    for i, a in enumerate(marks[1:]):  # brackets: a beam into the rock, a bent strut below it
        z = table_at(TURNS, a)
        parts.append(timber(around(8.4, a, z - 1.5), around(LOW_OUT + 0.5, a, z - 1.5), 0.6, 400 + i, 0.7))
        parts.append(log([(*root(around(LOW_OUT - 0.8, a, z - 1.9), around(3.0, a, z - 11)), 0.55), (*around(LOW_OUT - 0.8, a, z - 1.9), 0.42)], sides=6, steps=2, seed=410 + i))
    for a in (74, 107, 151, 190):  # long legs where the rock is far below
        z, foot = table_at(TURNS, a), around(20.4, a, 0)
        parts.append(log([(*foot - UP * 2.5, 0.72), (*(around(19.6, a + 1.5, z * 0.5)), 0.6), (*around(LOW_OUT - 0.3, a, z - 1.2), 0.44)], sides=7, steps=2, seed=430 + a))
    # rails: rope along the stone part, poles along the timber
    parts += rail([line(LOW_OUT - 0.35, a) for a in (-27, -11, 5, 21, 40, 59, 76, 92, 107, 123, 140, 157, 174, 191, 207)], rng)
    parts += rail([line(LOW_IN + 0.2, a) for a in (150, 169, 188, 206)], rng)
    parts += mat(STONE, stones)
    # bench and lamp on the back landing
    z = TURNS[3][1]
    parts.append(log([(*around(13.9, 109, z + 1.5), 0.42), (*around(13.7, 121, z + 1.45), 0.46)], sides=7, steps=1, seed=451))
    parts += [log([(*around(13.9, a, z - 0.3), 0.3), (*around(13.9, a, z + 1.3), 0.26)], sides=6, steps=1, seed=452 + a) for a in (111, 119)]
    return parts


def outer_edge(x):
    for (x0, y0), (x1, y1) in zip(OUTER, OUTER[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return OUTER[0][1] if x < 0 else OUTER[-1][1]


def terrace(rng):
    parts, z = [], TERRACE - 0.17
    n = 17
    step = (OUTER[-1][0] - OUTER[0][0]) / n
    inner = lambda x: np.interp(x, [-17.4, -11.4, -10.6, 4.4, 5.2, 9.6, 10.2, 14.6], [-9.0, -5.9, -2.5, -2.5, -0.9, -2.4, -3.6, -3.6])
    for i in range(n):
        x = OUTER[0][0] + (i + 0.5) * step
        far, near = outer_edge(x) - rng.choice((0.0, 0.1, 0.25, 0.4)), float(inner(x))
        if abs(x) < 4.4:
            far = -15.1
        if near - far < 0.6:
            continue
        parts.append(plank((x, (far + near) / 2, z), (step - 0.09, near - far, 0.34), rng))
    for (a, b), (c, d) in zip(OUTER, OUTER[1:]):  # edge beam
        parts.append(timber((a, b + 0.5, TERRACE - 0.7), (c, d + 0.5, TERRACE - 0.7), 0.6, int(a * 3 + 99), 0.8))
    for y, x0, x1 in ((-11.6, -15.6, 13.2), (-7.2, -15.6, 14.2)):
        parts.append(timber((x0, y, TERRACE - 0.75), (x1, y, TERRACE - 0.75), 0.6, int(-y * 10), 0.8, edge=False))
    for i, (x, y, fx, fy, fz) in enumerate(((-15.8, -11.8, -10.6, -7.4, 27), (-9.8, -15.9, -6.2, -11.6, 26), (-3.8, -14.6, -3.4, -11.9, 27.5), (3.8, -14.6, 2.6, -11.9, 27), (9.9, -13.8, 5.6, -8.4, 24), (13.4, -9.4, 6.4, -5.8, 24), (13.9, -4.6, 5.4, -2.6, 28))):
        end = V((x, y, TERRACE - 1.0))
        fx, fy, fz = root(end, (lean(24).x + fx * 0.25, lean(24).y + fy * 0.25, min(fz, 25)))
        parts.append(log([(fx, fy, fz, 0.66), (*V((fx, fy, fz)).lerp(end, 0.5) - UP * 1.0, 0.6), (*end, 0.46)], sides=7, steps=2, seed=500 + i))
        parts.append(lashing(end - UP * 0.35, end - V((fx, fy, fz)), 0.52, 3, 0.16, 7))
    e = lambda i: V((*OUTER[i], TERRACE)) + V((0, 0.35, 0))
    parts += rail([V((-17.1, -9.3, TERRACE)), e(1), V((-12.6, -14.9, TERRACE)), e(2), V((-4.7, -14.9, TERRACE))], rng)
    parts += rail([V((4.7, -14.8, TERRACE)), V((7.6, -14.4, TERRACE)), e(5), e(6) - V((0.1, 0, 0)), V((14.3, -4.4, TERRACE)), V((10.4, -3.8, TERRACE))], rng)
    for s in (-1, 1):  # gate of the bridge: two grown posts, a lamp on the left one
        parts.append(log([(s * 4.55, -14.9, TERRACE - 2.0, 0.42), (s * 4.7, -14.9, TERRACE + 4.5, 0.36), (s * 4.2, -15.1, TERRACE + 8.3, 0.24)], sides=7, steps=2, seed=520 + s))
    parts.append(log([(-5.2, -15.1, TERRACE + 7.7, 0.2), (0, -15.0, TERRACE + 8.35, 0.25), (5.4, -15.0, TERRACE + 8.1, 0.17)], sides=6, steps=2, seed=523))
    parts += [lashing((s * 4.3, -15.05, TERRACE + 7.95), (1, 0, 0), 0.31, 3, 0.13, 7) for s in (-1, 1)]
    return parts


def upper_stair(rng):
    """Steel grating on brackets that are clamped round the needle."""
    parts = []
    (a0, z0), (a1, z1) = HIGH
    n = round((z1 - z0) / 1.07)
    steel, dark = mix(C["metal"], C["steel"], 0.4), C["metal_dark"]
    line = lambda r, a, dz=0.0: around(r, a, table_at(HIGH, a) + dz, MID)
    for i in range(n):
        b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        z = z0 + (z1 - z0) * (i + 0.5) / n
        color = tint(steel if i % 7 != 3 else mix(steel, C["rust"], 0.5), rng, 0.1)
        parts.append(wedge(HIGH_IN + 0.1, HIGH_OUT - 0.1, b0 + 0.3, b1 - 1.2, z, 0.16, color, MID, METAL))
    marks = [a0 + (a1 - a0) * i / 7 for i in range(8)]
    for r in (HIGH_IN, HIGH_OUT):
        for a, b in zip(marks, marks[1:]):
            parts += mat(METAL, beam(line(r, a, -0.35), line(r, b, -0.35), 0.18, dark, depth=0.95, bevel=0))
    for i, a in enumerate(marks[1:-1]):
        z = table_at(HIGH, a) - 0.95
        root = V((*(plug(0, 0, z - 5)), z - 5)) + around(4.2, a)
        parts += mat(METAL, [beam(around(3.5, a, z, MID), around(HIGH_OUT, a, z, MID), 0.34, dark, depth=0.45, bevel=0), beam(root, around(HIGH_OUT - 1.2, a, z - 0.2, MID), 0.3, dark, bevel=0)])
    parts += steel_rail([line(HIGH_OUT - 0.1, a) for a in marks], rng)
    parts += steel_rail([line(HIGH_IN + 0.1, a) for a in marks[5:]], rng)
    for z in (45.0, 53.5):  # clamps
        c = plug(0, 0, z)
        r = 7.0 * grow(z) + 1.25
        rust = mix(dark, C["rust"], 0.35)
        parts += put(mat(METAL, lathe([(r - 0.15, -0.45), (r + 0.15, -0.42), (r + 0.15, 0.42), (r - 0.15, 0.45)], rust, 11, [dark, rust, o.worn(rust), dark])), (c.x, c.y, z))
    return parts


def watch_radius(a):
    a = a % 360
    return 11.0 if a >= 182 or a <= 18 else 13.4 if a >= 158 else 7.4


def watch_deck(rng):
    """Look-out round the watch hut on top of the needle."""
    parts, z = [], WATCH
    dark = C["metal_dark"]
    step = 12
    for i in range(30):
        a = i * step
        parts.append(wedge(3.0, watch_radius(a + step / 2) + rng.uniform(-0.15, 0.2), a + 0.2, a + step - 0.2, z + rng.uniform(-0.03, 0.03), 0.3, tint(mix(LOG, SILVER, rng.uniform(0.2, 0.8)), rng, 0.1), DECK))
    for i in range(9):
        a = i * 40 + 8
        r = watch_radius(a) - 0.4
        parts += mat(METAL, beam(around(2, a, z - 0.6, DECK), around(r, a, z - 0.6, DECK), 0.3, dark, depth=0.55, bevel=0))
        c = plug(0, 0, 55)
        if r > 8:
            parts += mat(METAL, beam(V((c.x, c.y, 54.5)) + around(4.6, a), around(r - 0.8, a, z - 0.9, DECK), 0.34, dark, bevel=0))
    rim = [around(watch_radius(a) - 0.25, a, z, DECK) for a in (184, 207, 230, 253, 276, 299, 322, 346, 377)]
    for p, q in zip(rim, rim[1:]):
        parts += mat(METAL, beam(p - UP * 0.5, q - UP * 0.5, 0.3, dark, depth=0.6, bevel=0))
    parts += steel_rail([around(13.1, 162, z, DECK), around(13.1, 181, z, DECK)] + rim, rng, 3.5)
    parts += steel_rail([rim[-1]] + [around(7.2, a, z, DECK) for a in (24, 56, 88, 120, 152)], rng, 3.5)
    return parts


def hut(rng):
    """Watch hut: a bent steel frame with worn panels, big window to the lamp, monopitch roof with a solar sheet."""
    parts, z, c = [], WATCH, V((DECK[0] + 0.2, DECK[1] + 0.5, 0))
    shape = [(-2.9, -2.3), (1.9, -2.9), (3.1, -0.4), (2.3, 2.6), (-2.2, 2.9), (-3.5, 0.6)]
    top = lambda x, y: 7.2 + 0.24 * -y + 0.1 * x
    for i, (a, b) in enumerate(zip(shape, shape[1:] + shape[:1])):
        a, b = V((*a, 0)) + c, V((*b, 0)) + c
        p = lambda s, h: a.lerp(b, s) + UP * (z + h)
        ta, tb = top(*(a - c).xy), top(*(b - c).xy)
        out = V(((b - a).y, -(b - a).x, 0)).normalized()
        color = C["metal"] if i not in (3,) else C["paint"]
        parts += mat(METAL, beam(p(0, -0.1), p(0, ta + 0.2), 0.34, C["metal_dark"], edge=True))
        if i == 0:  # door side
            parts += mat(METAL, [panel([p(0.62, 0.1), p(0.97, 0.1), p(0.97, tb), p(0.62, ta)], color, out=out), panel([p(0.03, 7.0), p(0.62, 7.0), p(0.62, ta), p(0.03, ta)], color, out=out), beam(p(0.62, 0), p(0.62, 7.3), 0.25, C["metal_dark"], bevel=0)])
            leaf = [p(0.03, 0.15), p(0.03, 0.15) + out * 2.2 - (b - a).normalized() * 1.7]
            parts += mat(METAL, panel([leaf[0], leaf[1], leaf[1] + UP * 6.7, leaf[0] + UP * 6.7], C["paint"], 0.16, out=-(b - a)))
            parts += mat(METAL, panel([leaf[1], leaf[0], leaf[0] + UP * 6.7, leaf[1] + UP * 6.7], mix(C["paint"], C["rust"], 0.4), 0.16, out=(b - a)))
        elif i in (1, 5):  # windows
            parts += mat(METAL, [panel([p(0.02, 0.1), p(0.98, 0.1), p(0.98, 2.7), p(0.02, 2.7)], color, out=out), panel([p(0.02, 5.9), p(0.98, 5.9), p(0.98, tb), p(0.02, ta)], color, out=out)])
            parts += mat(METAL, [beam(p(0.02, h), p(0.98, h), 0.26, C["metal_dark"], bevel=0) for h in (2.7, 5.9)] + [beam(p(0.5, 2.7), p(0.5, 5.9), 0.16, C["metal_dark"], bevel=0)])
            pane = make([p(0.03, 2.8), p(0.97, 2.8), p(0.97, 5.8), p(0.03, 5.8)], [(0, 1, 2, 3)], C["lamp"], [mix(C["lamp"], C["paint"], 0.5)] * 2 + [C["lamp"]] * 2, face_out=out)
            parts += mat(GLOW, pane)
        else:
            parts += mat(METAL, [panel([p(0.02, 0.1), p(0.98, 0.1), p(0.98, 3.4), p(0.02, 3.4)], tint(color, rng, 0.06), out=out), panel([p(0.02, 3.4), p(0.98, 3.4), p(0.98, tb), p(0.02, ta)], tint(C["metal"], rng, 0.08), out=out)])
    roof = [(x * 1.28, y * 1.3) for x, y in shape]
    verts = [V((x, y, z + top(x, y) + 0.15)) + c for x, y in roof] + [V((x, y, z + top(x, y) + 0.5)) + c for x, y in roof]
    faces = [tuple(range(6))[::-1], tuple(range(6, 12))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]
    parts += mat(METAL, make(verts, faces, C["metal_dark"], [C["metal_dark"]] * 6 + [o.worn(C["metal_dark"])] * 6))
    for i in range(3):  # solar sheet
        x0 = -2.6 + i * 1.75
        q = lambda x, y: V((x, y, z + top(x, y) + 0.62)) + c
        parts += mat(METAL, panel([q(x0, -2.4), q(x0 + 1.65, -2.4), q(x0 + 1.65, 1.2), q(x0, 1.2)], mix(C["teal_deep"], C["soot"], 0.35), 0.1, rim=0.08, edge=C["steel"], out=UP))
    parts += mat(METAL, [rod(c + V((2.2, 2.0, z + 6.8)), c + V((2.3, 2.1, z + 12.5)), 0.1, C["metal"], 5, 0.05), rod(c + V((1.5, 2.05, z + 10.6)), c + V((3.1, 2.1, z + 10.6)), 0.05, C["steel"], 4), rod(c + V((1.7, 2.05, z + 9.4)), c + V((2.9, 2.1, z + 9.4)), 0.05, C["steel"], 4)])
    parts += mat(METAL, [box(c + V((0.7, 1.9, z + 1.5)), (3.4, 1.3, 3.0), C["metal_dark"], (0, 0, -5), edge=True), box(c + V((0.2, 1.1, z + 3.5)), (1.5, 0.3, 1.0), C["steel"], (-20, 0, -5), edge=True)])
    parts += mat(GLOW, box(c + V((0.2, 0.93, z + 3.5)), (1.1, 0.06, 0.65), C["glow"], (-20, 0, -5), bevel=0))
    return parts


def crook(rng):
    """The lattice that leans against the needle and carries the lens cage."""
    parts = []
    width = lambda s: float(np.interp(s, [0, 0.12, 0.5, 0.8, 1], [4.4, 3.7, 3.1, 2.4, 1.1]))
    lat, path, corner = girder(CROOK, CELLS, width, C["metal"], rng, CROOK_SIDE, 0.27, 0.12)
    parts += lat
    dark = C["metal_dark"]
    foot = path[0]
    parts += mat(METAL, [box(foot + V((0, 0, -0.1)), (6.2, 6.2, 0.7), dark, (0, 0, 28), edge=True)])
    parts += put(mat(STONE, [box((0, 0, 0), (7.4, 7.0, 1.6), geo.DULL, bevel=0.3, crook=0.06, seed=5)]), foot - UP * 1.0, yaw=24)
    # shoulder that grips the needle below the look-out
    for z, r in ((57.6, 4.6), (53.0, 4.9)):
        p = min(path, key=lambda q: abs(q.z - z) + (q.x < 5) * 50)
        c = V((*plug(0, 0, z - 1), z - 1))
        for s in (-1, 1):
            parts += mat(METAL, beam(p + CROOK_SIDE * s * 1.4, c + around(r, 15 + s * 42), 0.55, mix(dark, C["rust"], 0.2), depth=0.7, edge=True))
    # bow string: spreader and long back stays make the curve stand out from afar
    tip, heel = path[13], V((29.3, 8.6, 1.6))
    out = V((0.83, 0.43, 0.3)).normalized()
    s1, s2 = path[5] + out * 5.6, path[9] + out * 6.2
    for m, q in ((path[5], s1), (path[9], s2)):
        parts += mat(METAL, [beam(m + CROOK_SIDE * s * 1.2, q, 0.3, dark, bevel=0) for s in (-1, 1)] + [rod(m - UP * 4.5, q, 0.1, C["steel"], 4)])
    for p, q in ((heel, s1), (s1, s2), (s2, tip)):
        for s in (-0.28, 0.28):
            parts.append(cable(p + CROOK_SIDE * s, q + CROOK_SIDE * s, 0, 0.11, C["steel"], 4))
    parts += turnbuckle(heel, s1, 0.1, 2.2)
    parts += mat(STONE, box(heel - UP * 1.0, (3.0, 2.8, 2.4), geo.DULL, (0, 8, 20), bevel=0.25, crook=0.08, seed=8))
    # worn paint on the swan neck, service rungs, cable along the lattice
    for i in (12, 13):
        ring = [corner(i, q) for q in range(4)]
        ring2 = [corner(i + 1, q) for q in range(4)]
        for q in range(4):
            p = [ring[q], ring[(q + 1) % 4], ring2[(q + 1) % 4], ring2[q]]
            out_ = sum(p, V()) / 4 - (path[i] + path[i + 1]) / 2
            parts += mat(METAL, panel(p, C["paint"] if i == 12 else mix(C["paint"], C["rust"], 0.5), 0.1, out=out_))
    power = [corner(i, 2) - CROOK_SIDE * 0.25 for i in range(0, CELLS + 1, 2)]
    parts += mat(METAL, strands([power], 0.17, C["rubber"]))
    # head block
    end = V(CROOK[-1])
    parts += mat(METAL, [box(end + UP * 0.1, (2.0, 2.0, 1.5), dark, (0, 0, 30), edge=True), rod(end, CAGE + UP * 6.2, 0.26, C["steel"], 7)])
    parts += lantern(path[3] - V((1.6, 1.2, 0.3)), 1.1)
    return parts


def cage(rng):
    """Like a trap for lobsters: ribs bulge low, rings bind them. The lens turns inside (own model)."""
    parts, dark = [], C["metal_dark"]
    shape = [(1.2, 6.6), (2.5, 5.9), (3.9, 3.4), (4.9, 0.2), (5.4, -2.4), (4.6, -4.9), (2.6, -6.1)]
    for i in range(9):
        a = i * 40 + 6
        parts += mat(METAL, strands([[CAGE + around(r, a, z) for r, z in shape]], 0.2, C["metal"] if i % 4 else mix(C["metal"], C["rust"], 0.5)))
    for r, z, w in ((2.5, 5.9, 0.26), (4.2, 2.6, 0.16), (5.42, -2.4, 0.28), (2.6, -6.1, 0.3)):
        ring = lathe([(r - w, 0), (r + w, -w), (r + w, w), (r - w, 0)], dark, 12, [dark, dark, o.worn(dark), o.worn(dark)])
        parts += put(mat(METAL, ring), CAGE + UP * z)
    hood = lathe([(3.7, 4.6), (3.85, 4.85), (2.5, 6.3), (1.2, 7.0), (0.9, 7.9), (0.35, 8.1)], C["paint"], 10, [C["rust"], o.worn(C["paint"]), C["paint"], C["paint"], C["rust"], dark])
    parts += put(mat(METAL, hood), CAGE) + put(mat(METAL, lathe([(0.3, 6.0), (2.3, 6.1), (3.7, 4.6)][::-1], C["soot"], 10)), CAGE)
    hatch = mat(METAL, lathe([(1.5, 0.0), (1.5, 0.45), (1.15, 0.45), (1.1, 0.06), (0, 0.06)], dark, 8, [dark, o.worn(C["paint"]), C["paint"], C["soot"], C["soot"]]))
    parts += put(hatch, (CAGE.x, CAGE.y, TERRACE))  # the bottles come up through the deck
    # sounding line: from the cage down to the plankton
    parts += put(mat(METAL, [lathe([(0.5, -7.7), (1.3, -7.4), (1.4, -6.5), (2.5, -6.2), (2.5, -5.9), (0, -5.8)], dark, 10, [C["rust"], dark, o.worn(dark), dark, dark, dark]), rod((0, 0, -75.5), (0, 0, -7.5), 0.09, C["steel"], 4)]), CAGE)
    for z in (-14, -55):
        x, y = CAGE.x, CAGE.y
        bottle = [lathe([(0.25, -0.9), (0.55, -0.8), (0.3, -0.6)], dark, 6), lathe([(0.3, 0.6), (0.55, 0.7), (0.16, 1.1)], dark, 6)] + [rod((math.cos(a) * 0.5, math.sin(a) * 0.5, -0.7), (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.7), 0.05, C["steel"], 3) for a in (0, 2.1, 4.2)]
        parts += put(mat(METAL, bottle) + mat(GLOW, lathe([(0.1, -0.6), (0.34, -0.5), (0.34, 0.1 + 0.3 * rng.random()), (0.1, 0.5)], C["glow"], 6)), (x, y, CAGE.z + z), roll=rng.uniform(-3, 3))
    return parts


def terrace_gear(rng):
    """What people do up here: raise samples, keep plankton alive, look which colour it answers."""
    parts, z, dark = [], TERRACE, C["metal_dark"]
    frame = []
    for x in (-2.9, 0, 2.9):  # rack with two sample tanks
        for y in (-0.8, 0.8):
            frame.append(beam((x, y, 0), (x, y, 5.6), 0.2, C["metal"] if x else dark, bevel=0))
    for h in (0.5, 5.5):
        frame += [beam((-2.9, y, h), (2.9, y, h), 0.2, dark, bevel=0) for y in (-0.8, 0.8)] + [beam((x, -0.8, h), (x, 0.8, h), 0.2, dark, bevel=0) for x in (-2.9, 0, 2.9)]
    rack = mat(METAL, frame)
    for i, x in enumerate((-1.45, 1.45)):
        high = 4.0 if i else 4.3
        rack += mat(METAL, [lathe([(0.9, 0.6), (1.1, 0.7), (1.1, 1.0), (0.95, 1.05)], dark, 9), lathe([(0.95, high + 0.9), (1.1, high + 0.95), (1.1, high + 1.2), (0.5, high + 1.35), (0, high + 1.35)], C["paint"] if i else dark, 9)])
        rack += mat(GLASS, lathe([(0.92, 1.0), (0.95, 2.5), (0.92, high + 0.95)], PALE, 9))
        for _ in range(9 if i else 5):  # swarm
            p = around(rng.uniform(0.1, 0.72), rng.uniform(0, 360), rng.uniform(1.3, high + 0.4), (x, 0))
            rack += mat(GLOW, mote(p, 0.13))
    rack += mat(METAL, strands([[(1.45, 0.2, 5.4), (1.4, 0.5, 6.2), (0.4, 0.8, 6.5), (-0.8, 0.7, 6.3), (-1.45, 0.3, 5.7)]], 0.13, C["rubber"]))
    parts += put(rack, (10.9, -9.2, z), yaw=-62)
    parts += put(mat(WOOD, [box((0, 0, 2.7), (4.2, 1.9, 0.28), tint(LOG, rng, 0.1), bevel=0.05, crook=0.02)] + [beam((x, y, 0), (x * 0.94, y * 0.9, 2.6), 0.28, LOG, bevel=0) for x in (-1.8, 1.8) for y in (-0.7, 0.7)]) + mat(METAL, [box((-1.1, 0.2, 3.2), (1.2, 0.9, 0.8), C["metal"], (0, 0, 8), edge=True), rod((0.6, 0.2, 2.85), (0.6, 0.2, 3.9), 0.1, dark, 5), rod((0.6, 0.35, 3.8), (0.5, -0.5, 4.1), 0.16, dark, 6), box((1.5, -0.2, 2.95), (0.8, 1.1, 0.1), C["canvas"], (0, 0, -12), bevel=0)]), (-8.6, -6.6, z), yaw=24)
    # awning over the bench, bound to the rock
    rows = [[V((-13.4 + 2.4 * i, -11.6 + 1.1 * i * 0.3 + 2.5 * j, z + 7.9 + 0.85 * j - 0.5 * math.sin(math.pi * i / 3) - 0.35 * math.sin(math.pi * j / 3) + 0.15 * i)) for j in range(4)] for i in range(4)]
    parts += t.sheets(rows, [mix(C["canvas"], BONE, 0.3), mix(C["teal_deep"], C["canvas"], 0.45), mix(C["canvas"], BONE, 0.2)], 0.1)
    parts += [log([(-13.4, -11.6, z - 0.6, 0.2), (-13.45, -11.7, z + 8.0, 0.14)], sides=5, steps=1, seed=561), log([(-6.2, -10.6, z - 0.6, 0.2), (-6.2, -10.7, z + 8.3, 0.14)], sides=5, steps=1, seed=562)]
    parts += [rope(rows[0][0], (-15.4, -13.3, z + 3.3), 0, 0.06, 1), rope(rows[3][0], (-5.2, -14.8, z + 3.4), 0, 0.06, 1), rope(rows[0][3], (-9.4, -1.0, z + 11.5), 0, 0.06, 1), rope(rows[3][3], (-4.6, -2.6, z + 12), 0, 0.06, 1)]
    parts += lantern((-10.0, -8.6, z + 7.7), 0.9)
    parts += mat(WOOD, [box((-13.6, -9.6, z + 0.75), (2.3, 1.7, 1.5), C["wood"], (0, 0, 24), bevel=0.06, crook=0.03, seed=3), box((-14.6, -11.7, z + 0.55), (1.6, 1.5, 1.1), LOG, (0, 0, -10), bevel=0.06, crook=0.03, seed=4)])
    parts += mat(FABRIC, lathe([(0.9, 0), (1.15, 0.15), (1.15, 0.32), (0.8, 0.45), (0.45, 0.32), (0.45, 0.0)], ROPE, 10, [ROPE, tint(ROPE, rng), mix(ROPE, C["bark_dark"], 0.3), ROPE, C["bark_dark"], C["bark_dark"]]))[0:0]
    parts += lantern((-4.5, -15.3, z + 7.5), 1.0) + lantern((4.2, -15.3, z + 7.7), 0.9)
    parts += lantern(around(18.2, 115, TURNS[3][1] + 5.6), 0.9) + [log([(*around(18.9, 115, TURNS[3][1] - 0.8), 0.26), (*around(18.8, 115, TURNS[3][1] + 5.2), 0.2), (*around(17.8, 115, TURNS[3][1] + 6.0), 0.13)], sides=6, steps=2, seed=571)]
    foot = V((7.0, -19.6, QUAY))  # lamp post at the landing
    parts += [log([(*(foot - UP * 1.5), 0.36), (*(foot + V((0.2, 0, 4.5))), 0.28), (*(foot + V((1.5, 0, 7.4))), 0.18)], sides=6, steps=2, seed=572)] + lantern(foot + V((1.5, 0, 7.2)), 1.0)
    return parts


def mote(p, r, color=None):
    """Smallest spark: four triangles."""
    return make([p + V((r, 0, -r * 0.6)), p + V((-r * 0.5, r * 0.87, -r * 0.6)), p + V((-r * 0.5, -r * 0.87, -r * 0.6)), p + UP * r], [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)], color or C["glow"], name="Mote")


def root(end, goal, sink=0.9, fallback=None):
    """Where a strut that starts at `end` and runs towards `goal` enters the rock."""
    end, goal = V(end), V(goal)
    way = (goal - end).normalized()
    hit = root.tree.ray_cast(end + way * 0.6, way)[0]
    return (hit or goal) + way * sink


def core(rows, n=8):
    """Dark heart of the plug: no daylight between the columns."""
    verts = [V((*plug(math.cos(i / n * TAU) * q, math.sin(i / n * TAU) * q, z), z)) for z, q in rows for i in range(n)]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)]
    return make(verts, faces, mix(geo.DARK, geo.GAP, 0.7), name="Core")


def light_rock():
    turf = []
    parts = [core([(-2, 17), (4, 14), (9, 11.4), (22, 10.6), (36, 7.0), (50, 6.2), (60.5, 6.4)], 9), basalt(rock_top, 27, 4.05, -4.0, plug, 11, water=-1.0, turf=turf, joints=(11, 22))]
    rng = random.Random(6)
    for i, (a, r, long, turn, thick) in enumerate(((236, 24.5, 7.5, 20, 1.5), (226, 22.8, 5, 75, 1.3), (252, 25.5, 4.2, -30, 1.4), (150, 24, 6.5, 60, 1.4), (166, 26, 4, 10, 1.2), (40, 25, 5, 100, 1.4))):
        p, d = around(r, a, 0.1), around(long / 2, turn, 0.5)
        parts.append(fallen_column(p - d, p + d, thick, i))
    return rock_done(parts), turf


def lighthouse():
    rng = random.Random(17)
    rock, turf = light_rock()
    root.tree = tree_of(rock)
    parts = lower_stair(rng) + terrace(rng) + upper_stair(rng) + watch_deck(rng) + hut(rng) + crook(rng) + cage(rng) + terrace_gear(rng)
    out = done(parts, reach=4, ground=0.0, shade=0.6)
    out[ROCK] = rock
    skin = fl.Skin(31)
    for i, p in enumerate(turf):
        if (p.z > TERRACE - 2 and p.y < 0) or i % 3 or p.z > 34:
            continue
        d = V((p.x - lean(p.z).x, p.y - lean(p.z).y, 0)).normalized()
        blades(skin, p, skin.rng.randint(8, 11), skin.rng.uniform(1.6, 3.0), 1.7, 0.27, TEAL if i % 3 else OLIVE, d, 0.5)
    out[LEAVES] = skin.object("Leaves")
    return out


def prism(r0, r1, z, tooth):
    return [(r0, z), (r1 - 0.04, z + tooth), (r1, z)]


def lighthouse_lens():
    """Three bull's eyes of different size round a flask of plankton and a lamp; the fourth side carries the counterweight."""
    parts, dark = [], C["metal_dark"]
    brass = mix(k.rgb(150, 112, 62), C["metal_dark"], 0.2)
    parts += mat(METAL, [lathe([(0.5, -4.9), (2.3, -4.8), (2.3, -4.4), (0.7, -4.2), (0.6, -2.6), (0, -2.6)], dark, 8, [dark, o.worn(dark), dark, dark, brass, brass]), lathe([(0, 2.9), (0.6, 2.9), (0.7, 3.5), (1.8, 3.7), (1.8, 4.0), (0.4, 4.3), (0.25, 5.1)], dark, 8, [brass, brass, dark, dark, o.worn(dark), dark, dark])])
    parts += mat(GLOW, lathe([(0.3, -2.6), (0.72, -2.0), (0.9, -0.4), (0.62, 1.2), (0.45, 2.4), (0.3, 2.9)], C["glow"], 6, [C["lamp"], mix(C["lamp"], C["glow"], 0.3), C["glow"], C["glow"], mix(C["glow"], (1, 1, 1), 0.4), (1, 1, 0.95)]))
    for i in range(4):
        a = i / 4 * TAU
        parts += mat(METAL, rod((math.cos(a) * 1.05, math.sin(a) * 1.05, -2.7), (math.cos(a) * 0.95, math.sin(a) * 0.95, 3.0), 0.07, brass, 4))
    for a, size, z in ((-90, 2.75, 0.0), (22, 2.2, -0.5), (150, 1.75, 0.6)):
        profile, colors = [(0.0, 0.62)], [mix(PALE, (1, 1, 1), 0.5)]
        steps = 3 if size > 2.5 else 2
        profile.append((size * 0.3, 0.34))
        colors.append(PALE)
        for q in range(steps):
            r0, r1 = size * (0.3 + 0.7 * q / steps), size * (0.3 + 0.7 * (q + 1) / steps)
            profile += [(r0 + 0.03, 0.02), (r1 - 0.02, 0.34)]
            colors += [mix(PALE, C["teal"], 0.55), mix(PALE, (1, 1, 1), 0.25)]
        profile += [(size, 0.0), (size, -0.1), (0, -0.1)]
        colors += [PALE, PALE, PALE]
        glass = lathe(profile, PALE, 12, colors)
        rim = lathe([(size, -0.25), (size + 0.24, -0.25), (size + 0.24, 0.4), (size, 0.4), (size, -0.25)], brass, 12, [brass, brass, o.worn(brass), o.worn(brass), brass])
        bars = [beam((s * 0.9, size, -0.1), (s * 0.35, 4.0 - z if size > 2.5 else 3.9 - z, -2.0), 0.16, dark, bevel=0) for s in (-1, 1)] + [beam((s * 0.9, -size, -0.1), (s * 0.5, -4.5 - z, -2.0), 0.16, dark, bevel=0) for s in (-1, 1)]
        out = put(mat(GLASS, glass) + mat(METAL, [rim] + bars), (0, 0, 0), pitch=90)
        # front of the disc looks along -Y after the pitch, then it moves out and turns
        put(out, (0, -3.0, z))
        parts += put(out, yaw=a + 90)
    parts += put(mat(METAL, [box((0, -2.9, -3.2), (1.6, 0.9, 1.5), C["rust"], edge=True), beam((0, 0, -4.5), (0, -2.9, -3.9), 0.3, dark, bevel=0)]), yaw=176)
    return done(parts, reach=1.5, ground=0.0, shade=0.4)


def lighthouse_far():
    parts = []
    slate = mix(geo.STONE, geo.DARK, 0.5)
    slate = tuple(x * y for x, y in zip(slate, (0.62, 0.68, 0.78)))  # far mesh carries its slate itself
    def ring(z, r, n=9, squash=1.0, dx=0.0, dy=0.0, a0=0):
        c = lean(z)
        return [(c.x + dx + math.cos(i / n * TAU + a0) * r, c.y + dy + math.sin(i / n * TAU + a0) * r * squash, z) for i in range(n)]
    def loft(rings, color):
        n = len(rings[0])
        verts = [v for r in rings for v in r]
        faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)] + [tuple(range((len(rings) - 1) * n, len(rings) * n))]
        return make(verts, faces, color)
    rock = basalt(rock_top, 27, 6.6, -4.0, plug, 11, joints=(98, 99))
    recolor(rock, lambda p, c: mix(tuple(x * y for x, y in zip(c, (0.62, 0.68, 0.78))), C["olive"], 0.0))
    parts += [rock, core([(-2, 17), (9, 10), (22, 9.0), (36, 7.0), (60, 5.6)], 6)]
    wood, grey = mix(LOG, SILVER, 0.4), mix(C["metal"], C["steel"], 0.35)
    for rows, r, c, a_list, col in ((TURNS, 16, (0, 0), (-50, -20, 5, 21, 42, 64, 86, 107, 123, 144, 166, 188, 208), wood), (HIGH, 10.4, MID, (-20, 10, 40, 70, 100, 130, 160), grey)):
        pts = [around(r, a, table_at(rows, a), c) for a in a_list]
        for p, q in zip(pts, pts[1:]):
            parts.append(beam(p - UP * 0.5, q - UP * 0.5, 5.6, col, depth=0.9, bevel=0))
    parts[-1:]
    edge = [V((x, y, TERRACE)) for x, y in OUTER] + [V((6, 0, TERRACE)), V((-10, -2, TERRACE))]
    verts = edge + [p - UP * 1.1 for p in edge]
    n = len(edge)
    parts.append(make(verts, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], wood))
    deck = [around(watch_radius(a), a, WATCH, DECK) for a in range(0, 360, 30)]
    verts = deck + [p - UP * 1.0 for p in deck]
    parts.append(make(verts, [tuple(range(12)), tuple(range(12, 24))[::-1]] + [(i, 12 + i, 12 + (i + 1) % 12, (i + 1) % 12) for i in range(12)], wood))
    rim = [around(10.8, a, WATCH + 3.4, DECK) for a in range(182, 380, 33)]
    parts += [beam(p, q, 0.35, grey, bevel=0) for p, q in zip(rim, rim[1:])]
    parts.append(box((DECK[0] + 0.2, DECK[1] + 0.4, WATCH + 3.7), (6.0, 5.4, 7.6), C["metal"], (0, 0, 10), bevel=0))
    path = fl.even([V(p) for p in CROOK], 9)
    wide = [2.1 - 0.15 * i for i in range(len(path))]
    chords = [[p + CROOK_SIDE * w * s_ + V((0.45, 0.25, 0)) * w * d for p, w in zip(path, wide)] for s_, d in ((-1, -1), (1, -1), (0, 1))]
    parts += [beam(p, q, 0.45, grey, bevel=0) for chord in chords for p, q in zip(chord, chord[1:])]
    parts += [beam(a_, b_, 0.3, grey, bevel=0) for i in range(len(path) - 1) for a_, b_ in ((chords[i % 3][i], chords[(i + 1) % 3][i + 1]), (chords[(i + 2) % 3][i], chords[i % 3][i + 1]))]
    full = fl.even([V(p) for p in CROOK], CELLS)
    out = V((0.83, 0.43, 0.3)).normalized()
    s1, s2 = full[5] + out * 5.6, full[9] + out * 6.2
    parts += [beam(p, q, 0.35, C["steel"], bevel=0) for p, q in ((V((29.3, 8.6, 1.6)), s1), (s1, s2), (s2, full[13]), (full[5], s1), (full[9], s2))]
    parts.append(put(lathe([(0.4, 8.5), (1.3, 7.0), (3.8, 4.7), (3.7, 4.6), (5.2, 0.6), (5.5, -2.0), (5.4, -2.4), (2.6, -6.1), (2.4, -7.5), (0, -7.6)], grey, 8, [C["steel"], C["paint"], C["paint"], mix(C["glow"], C["steel"], 0.62), mix(C["glow"], C["steel"], 0.5), mix(PALE, C["steel"], 0.5), C["metal_dark"], C["steel"], C["metal_dark"], C["metal_dark"]]), CAGE)[0])
    return t.one_mesh(parts, 1450, "Far", reach=10)


# ---------------------------------------------------------------- arch and stacks: origin on the lake bed, water at 2.5

LAKE = 2.5


def wet_foot(ob, line=LAKE, tone=WET):
    """Dark and cool where the waves reach."""
    return recolor(ob, lambda p, c: mix(c, tone, 0.85 * min(max((line + 2.0 - p.z) / 1.4 + noise.noise(p * 0.45) * 0.5, 0), 1)))


def tree_of(ob):
    return k._tree_of(ob)


def down(tree, x, y, top=60):
    hit = tree.ray_cast(V((x, y, top)), V((0, 0, -1)))
    return hit[0], hit[1]


def ledges(ob, skin, count, low, seed, sizes=(1.2, 2.6), keep_off=()):
    """Tufts on faces that look up, mostly near an edge where dust collects."""
    rng = random.Random(seed)
    faces = [f for f in ob.data.polygons if f.normal.z > 0.75 and f.center.z > low and f.area > 0.15]
    rng.shuffle(faces)
    taken = []
    for f in faces:
        p = V(f.center)
        if len(taken) >= count:
            break
        if any((p - q).length < 3.2 for q in taken) or any((p - V(q)).length < r for q, r in keep_off):
            continue
        taken.append(p)
        d = V((p.x, p.y, 0)).normalized() if abs(p.y) < 0.8 else V((0.2 * p.x, p.y, 0)).normalized()
        high = rng.uniform(*sizes)
        blades(skin, p, rng.randint(8, 12), high, high * 0.75, 0.26, TEAL if rng.random() < 0.65 else OLIVE, d, rng.uniform(0.2, 0.7))
    return taken


def nest(at, r, seed):
    """Twigs laid in a ring, seaweed in the middle."""
    rng, parts, at = random.Random(seed), [], V(at)
    for i in range(16):
        a = rng.uniform(0, 360)
        h = rng.uniform(0.0, 0.55)
        q = r * (0.8 + 0.3 * h)
        p = at + around(q, a, h)
        d = around(1, a + 90 + rng.uniform(-24, 24), rng.uniform(-0.25, 0.25)) * r * rng.uniform(0.5, 0.95)
        parts.append(rod(p - d, p + d, 0.07, tint(mix(LOG, SILVER, rng.random()), rng, 0.15), 3))
    parts.append(put(lathe([(r * 1.05, 0.0), (r * 0.95, 0.5), (r * 0.7, 0.35), (0, 0.15)], mix(C["bark_dark"], C["olive"], 0.3), 9), at)[0])
    return mat(WOOD, parts)


ARCH_NESTS = [(-12.2, 0.6, 1.2), (6.6, 0.4, 0.95), (14.4, -0.4, 1.0)]


def sea_arch():
    """What is left of a headland: heavy left leg with a high shoulder, the span thins out to the right and hangs over the slim right leg."""
    strata = geo.Strata(-14, [(9, 0, 0), (9.2, 0.25, 0), (0.9, 1.0, 1), (6.4, -0.1, 0), (1.3, 0.55, 0), (4.6, 0, 0), (0.8, 0.9, 1), (5.2, -0.25, 0), (1.5, 0.5, 0), (3.2, -0.2, 0), (0.7, 0.8, 1), (4.6, 0.1, 0), (9, 0, 0)], (-9, 4), 27, [(-9.5, 0.08, 1.5), (8.5, -0.1, -1.2)], 1.0, 0.5)
    over = [(-21.4, -3), (-19.8, 3), (-18.4, 9), (-19.2, 14), (-17.4, 19.6), (-17.9, 25.5), (-15.4, 31), (-11.6, 35.2), (-6.4, 36), (-4.2, 33), (-0.5, 31.4), (5.0, 30.6), (8.6, 31.4), (13.4, 29.8), (17.6, 27.2), (19.4, 23.4), (17.2, 18.4), (16.4, 11), (18.4, 5), (20.8, -3)]
    under = [(11.2, -3), (10.4, 3), (9.8, 9), (9.4, 14), (7.4, 19), (3.6, 22.4), (-0.6, 23.2), (-4.2, 20.6), (-6.4, 16), (-7.0, 9), (-7.8, 3), (-9.4, -3)]

    def field(p):
        x, y, z, h = p[..., 0], p[..., 1], p[..., 2], strata.height(p)
        face = geo.outline(x[:, 0, :], z[:, 0, :], over + under)[:, None, :]
        half = np.interp(x, [-20, -13, -6, 1, 7, 13, 19], [5.4, 7.2, 5.2, 3.6, 3.7, 5.0, 4.4]) + np.interp(z, [-3, 0, 6, 14, 24, 36], [2.6, 1.6, 0.4, 0, 0, -1.4])
        middle = np.interp(x, [-20, -8, 2, 14], [0.8, -0.8, 0.9, -0.6])
        thick = np.abs(y - middle) - half
        lost = 1.3 + 0.8 * np.sin(strata.index(h) * 2.4) + 0.5 * geo.noise(p, 7, 3)
        d = np.maximum(np.maximum(face, thick), (face + thick) * 0.7071 + lost)
        firm = np.clip(-(np.abs(x - 2) - 9) / 5, 0, 1)
        d = d + strata.eaten(p, h) * (1 - 0.3 * firm) + strata.blocks(x + y * 0.3, h, (4.5, 10), 0.8) * (1 - 0.6 * firm)
        d = d + 1.25 * np.exp(-(((z - LAKE - 0.2) / 1.3) ** 2))  # the waves cut a notch
        for values in ((-13.2, 0.08, 4, 30, 0.8, 4), (-3.4, -0.2, 21, 32, 0.4, 2), (14.0, -0.08, 6, 20, 0.55, 3)):
            d = geo.fissure(d, p, *values)
        for values in (((-17, -4.6, 17), (-0.5, -0.8, 0.25), (9, 10), -12), ((17, -3.4, 24), (0.7, -0.6, 0.35), (8, 7), 10), ((-8, 4.6, 27), (0.1, 0.9, 0.4), (10, 9), 6)):
            d = geo.smax(d, -geo.chip(p, *values), 0.15)
        d = np.minimum(d, geo.facets(p, (-14.5, 0, -2.6), (17, 20, 7.0), 22, 9, 0.4, cut=(0.9, 1)))
        d = np.minimum(d, geo.facets(p, (15.6, 0.5, -2.6), (13, 16, 6.4), 20, 4, 0.4, cut=(0.9, 1)))
        return np.maximum(d, -2.6 - z)

    stones = [((8.0, -6.6, 0.6), (4.4, 3.6, 3.4), (16, 20, 20)), ((-5.6, -8.4, 0.5), (4.0, 3.4, 4.6), (-12, 10, 70)), ((11.6, -9.6, 0.3), (2.8, 2.4, 2.4), (8, -20, 0)), ((-20, -7.0, 0.6), (4.0, 3.0, 3.6), (0, 14, 30)), ((20.6, 6.0, 0.4), (3.4, 2.8, 2.8), (12, 0, 50)), ((-8.6, 9.0, 0.3), (3.0, 2.4, 2.6), (10, 0, 20))]
    rock = geo.quarry(field, strata, (-23, -11, -2.6), (23, 11, 38), 0.36, 3900, lambda c: c[:, 2] < -2.3, 27, geo.growth(27), geo.tumbled(stones, 27), reach=6, cover=0.3)
    wet_foot(rock)
    tree = tree_of(rock)
    twigs, homes = [], []
    for i, (x, y, r) in enumerate(ARCH_NESTS):
        p, n = down(tree, x, y)
        homes.append(p)
        twigs += nest(p - UP * 0.1, r, 40 + i)
    sea_arch.nests = homes
    sea_arch.tree = tree
    wood = done(twigs, reach=1, ground=0, shade=0.5)[WOOD]
    skin = fl.Skin(23)
    ledges(rock, skin, 13, 7, 5, keep_off=[(p, 2.4) for p in homes])
    for i, (x, z) in enumerate(((-5.2, 20.2), (-2.4, 23.0), (1.6, 23.4), (5.4, 21.4), (8.4, 17.2))):  # roots and moss hang from the arch
        for y in (-2.2, 0.4, 2.4):
            hit = tree.ray_cast(V((x, y, z - 8)), UP)[0]
            if hit:
                fl.beard(skin, hit, skin.rng.uniform(1.6, 4.4), TEAL[::-1] if i % 2 else OLIVE, 0.2, 3)
    return {ROCK: rock, WOOD: wood, LEAVES: skin.object("Leaves")}


def less(rock, triangles):
    """The real rock with few faces, slate painted in, because far meshes get no tint."""
    ob = k.keep([rock], "Far")
    ob.data.materials.clear()
    ob.data.calc_loop_triangles()
    weld = ob.modifiers.new("Weld", "WELD")
    weld.merge_threshold = 0.02
    bpy.ops.object.modifier_apply(modifier=weld.name)
    ob.data.calc_loop_triangles()
    m = ob.modifiers.new("Less", "DECIMATE")
    m.ratio = triangles / len(ob.data.loop_triangles)
    bpy.ops.object.modifier_apply(modifier=m.name)
    for f in ob.data.polygons:
        f.use_smooth = False
    return recolor(ob, lambda p, c: tuple(x * y for x, y in zip(c, (0.55, 0.64, 0.76))))[0]


def sea_arch_far():
    return less(sea_arch()[ROCK], 900)


STACK_A, STACK_B = 30.0, 22.5


def sea_stack_a():
    """Needle of layered rock, 30 high: the soft seam under the cap is nearly gone; a shoulder half way up."""
    strata = geo.Strata(-14, [(9, 0, 0), (8.0, 0.2, 0), (0.8, 0.9, 1), (5.6, -0.15, 0), (1.3, 0.5, 0), (6.4, 0.1, 0), (0.8, 0.9, 1), (6.6, -0.1, 0), (1.6, 1.5, 1), (12, -0.5, 0), (9, 0, 0)], (0.0, 0.0), 12, [(-1.5, 0.08, 1.2)], 0.9, 0.6)

    def block(p, x, y, sides, top, worn, seed):
        rng = random.Random(seed)
        planes = [((math.cos(math.radians(a)), math.sin(math.radians(a)), w), (x + math.cos(math.radians(a)) * r, y + math.sin(math.radians(a)) * r, top)) for a, r, w in sides]
        return geo.hew(p, planes + [((rng.uniform(-0.02, 0.02), 0.0, 1), (x, y, top))], worn)

    def field(p):
        z, h = p[..., 2], strata.height(p)
        q = p - np.stack([np.interp(z, [0, 14, 30], [0, 0.9, -0.5]), np.zeros_like(z), np.zeros_like(z)], -1).astype(np.float32)
        d = block(q, 0, 0, [(8, 3.9, 0.03), (62, 3.6, 0.02), (118, 3.8, 0.04), (172, 4.1, 0.05), (226, 3.7, 0.03), (284, 3.6, 0.05), (330, 4.0, 0.02)], STACK_A, 0.2, 1)
        d = d + strata.eaten(p, h) * geo.step(STACK_A - 0.2, STACK_A - 1.2, z)
        side = block(p, -4.0, -1.0, [(20, 3.4, 0.05), (95, 3.0, 0.06), (160, 2.6, 0.12), (215, 2.8, 0.1), (270, 2.9, 0.08), (325, 3.0, 0.06)], 16.2, 0.2, 2)
        side = np.minimum(side, block(p, 4.4, 1.2, [(0, 2.4, 0.16), (60, 2.6, 0.12), (130, 2.8, 0.06), (200, 3.0, 0.05), (270, 2.5, 0.1), (320, 2.5, 0.14)], 8.4, 0.2, 3))
        side = np.minimum(side, block(p, 0.6, -4.2, [(0, 2.6, 0.1), (80, 2.6, 0.05), (180, 2.4, 0.1), (240, 2.1, 0.18), (300, 2.1, 0.16)], 5.2, 0.2, 4)) + strata.eaten(p, h) * 0.6
        d = np.minimum(d, side) + strata.blocks(p[..., 0] + p[..., 1] * 0.5, h, (2.2, 5), 0.42) * geo.step(STACK_A - 0.1, STACK_A - 1.0, z)
        d = d + 1.0 * np.exp(-(((z - LAKE - 0.2) / 1.1) ** 2))
        d = geo.fissure(d, p, 1.6, -0.06, 9, 27, 0.4, 2)
        d = geo.smax(d, -geo.chip(p, (3.0, -2.9, 21), (0.62, -0.75, 0.2), (5, 7), 8), 0.12)
        d = np.minimum(d, geo.facets(p, (-0.4, 0, -2.4), (17, 14, 6.0), 20, 5, 0.3, cut=(0.9, 1)))
        return np.maximum(d, -2.6 - z)

    stones = [((6.4, -6.0, 0.5), (3.2, 2.6, 3.0), (12, 16, 20)), ((-7.6, -5.4, 0.3), (2.6, 2.2, 2.6), (0, 20, 60)), ((3.4, 7.4, 0.3), (2.4, 2.0, 2.0), (8, 0, 10))]
    rock = geo.quarry(field, strata, (-10, -9, -2.6), (10, 9, 31.5), 0.24, 2000, lambda c: c[:, 2] < -2.3, 12, geo.growth(12), geo.tumbled(stones, 12), reach=4, cover=0.35)
    wet_foot(rock)
    skin = fl.Skin(28)
    ledges(rock, skin, 9, 5, 3, (1.0, 2.0), keep_off=[((-0.5, 0, STACK_A), 2.6)])
    return {ROCK: rock, LEAVES: skin.object("Leaves")}


def sea_stack_a_far():
    return less(sea_stack_a()[ROCK], 450)


def sea_stack_b():
    """Small brother of the lighthouse rock: a bundle of basalt, one side has dropped away in steps. Top at 22.5 = 20 above the water (LP-02)."""
    bend = lambda x, y, z: V((x * np.interp(z, [-3, 0, 23], [1.12, 1.05, 0.86]) + 1.2 * (max(z, 0) / 22) ** 1.5, y * np.interp(z, [-3, 0, 23], [1.12, 1.05, 0.86])))

    def top(x, y, rng):
        r = math.hypot(x, y)
        if r < 4.9:
            return STACK_B - 0.02, True
        a = math.degrees(math.atan2(y, x)) % 360
        bundle = noise.noise(V((x * 0.2, y * 0.2, 7.7)))
        steep = 1.0 if 60 < a < 210 else 0.0
        h = np.interp(r, [4.9, 7.2, 9.4, 11.6], [20.5, 15, 8, 1.0] if steep else [16.5, 9.5, 4.8, 0.6]) * (1 + 0.6 * bundle) + rng.uniform(-1.4, 1.4)
        return (float(min(max(h, 0.2), 21.6)), False) if r < 11.4 and (r < 9 or rng.random() < 0.7) else None

    turf = []
    heart = [V((*bend(math.cos(i / 7 * TAU) * q, math.sin(i / 7 * TAU) * q, z), z)) for z, q in ((-2, 9), (4, 7), (12, 4.6), (21.8, 4.2)) for i in range(7)]
    parts = [make(heart, [(j * 7 + i, j * 7 + (i + 1) % 7, j * 7 + 7 + (i + 1) % 7, j * 7 + 7 + i) for j in range(3) for i in range(7)], mix(geo.DARK, geo.GAP, 0.7), name="Core"), basalt(top, 12, 2.45, -2.6, bend, 23, water=LAKE, turf=turf, moss=0.3), fallen_column((8.6, -7.4, 0.7), (12.6, -4.6, 1.6), 1.1, 3), fallen_column((-9.6, -7.0, 0.4), (-6.6, -9.8, 0.6), 1.0, 4)]
    skin = fl.Skin(29)
    for p in turf[::2]:
        blades(skin, p, skin.rng.randint(9, 14), skin.rng.uniform(1.0, 2.0), 1.2, 0.18, TEAL, V((p.x, p.y, 0)).normalized(), 0.5)
    return {ROCK: rock_done(parts, 4), LEAVES: skin.object("Leaves")}


# ---------------------------------------------------------------- stilt village: origin in the middle of the deck top, water at -1.6, bed at -4.1

MOSSY = mix(C["teal_deep"], C["bark_dark"], 0.45)


def soaked(parts, line=-1.6):
    """Piles are dark and green up to the water line."""
    return recolor([p for p in flat(parts) if p.get("mat") == WOOD], lambda p, c: mix(c, MOSSY, 0.8 * min(max((line + 0.9 - p.z) / 0.9 + noise.noise(p * 1.3) * 0.4, 0), 1)))


def pile(x, y, top=-0.3, seed=0, r=0.42, deep=-9.0, lean_=(0, 0)):
    return log([(x + lean_[0], y + lean_[1], deep, r * 1.1), (x + lean_[0] * 0.4, y + lean_[1] * 0.4, -2.6, r), (x, y, top, r * 0.84)], sides=7, steps=1, seed=seed)


def strands(lines, radius, color, rng=None):
    """Thin three-sided cord along many lines, one mesh."""
    verts, faces, paints = [], [], []
    for line in lines:
        line = [V(p) for p in line]
        rows = []
        for i, p in enumerate(line):
            way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            a = way.orthogonal().normalized() if not rows else (a - way * a.dot(way)).normalized()
            b = way.cross(a)
            rows.append(len(verts))
            for q in range(3):
                verts.append(p + (a * math.cos(q * TAU / 3) + b * math.sin(q * TAU / 3)) * radius)
                paints.append(color)
        for m, n in zip(rows, rows[1:]):
            faces += [(m + q, m + (q + 1) % 3, n + (q + 1) % 3, n + q) for q in range(3)]
    return make(verts, faces, color, paints, face_out=None, name="Cord")


def net(f, nu, nv, color=None, radius=0.05):
    """Knotted net over the surface f(u, v): flat cords, fabric is drawn from both sides."""
    color = color or mix(ROPE, C["teal_deep"], 0.3)
    verts, faces, paints = [], [], []
    def cord(a, b, wide=1.0):
        p, q = f(*a), f(*b)
        e = 0.02
        across = (f(min(a[0] + e, 1), a[1]) - f(max(a[0] - e, 0), a[1])).cross(f(a[0], min(a[1] + e, 1)) - f(a[0], max(a[1] - e, 0)))
        side = (q - p).cross(across).normalized() * radius * wide
        n = len(verts)
        verts.extend([p - side, p + side, q + side, q - side])
        dark = mix(color, C["bark_dark"], 0.3)
        paints.extend([dark, color, color, dark])
        faces.append((n, n + 1, n + 2, n + 3))
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = (i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)
            cord(a, c)
            cord(b, d)
        cord((i / nu, 0), ((i + 1) / nu, 0), 1.6)
        cord((i / nu, 1), ((i + 1) / nu, 1), 1.6)
    return mat(FABRIC, make(verts, faces, color, paints, face_out=(0, -1, 0), name="Net"))


def gourd(at, size, rng, color=None):
    """Dried fruit that keeps the net afloat."""
    c = color or mix(C["rust"], C["canvas"], rng.uniform(0.2, 0.7))
    ob = lathe([(0.0, -0.5), (0.42, -0.14), (0.24, 0.26), (0.0, 0.62)], c, 5, [mix(c, C["bark_dark"], 0.5), c, o.worn(c), c, mix(c, C["bark_dark"], 0.2), C["bark_dark"], C["bark_dark"]][:4])
    for v in ob.data.vertices:
        v.co *= size
    return put(mat(WOOD, ob), at, yaw=rng.uniform(0, 360), pitch=rng.uniform(60, 120))


def boardwalk_straight():
    rng = random.Random(71)
    parts = []
    y = -6.0
    while y < 5.9:
        d = min(rng.choice((1.0, 1.2, 1.35)), 6 - y)
        if 6 - y - d < 0.6:
            d = 6 - y
        parts.append(plank((rng.uniform(-0.15, 0.15), y + d / 2, -0.17), (7 + rng.uniform(-0.2, 0.5), d - 0.09, 0.34), rng))
        y += d
    for x in (-2.5, 2.5):
        parts.append(log([(x, -6.2, -0.68, 0.36), (x + 0.1, 0, -0.7, 0.4), (x, 6.2, -0.68, 0.34)], sides=7, steps=1, seed=int(x * 3)))
    for i, y in enumerate((-3.8, 3.8)):
        parts.append(log([(-3.9, y, -1.25, 0.3), (3.9, y + 0.1, -1.2, 0.34)], sides=6, steps=1, seed=20 + i))
        for x, top in ((-3.2, 2.9 if i else -0.3), (3.2, -0.3 if i else 1.3)):
            s = 1 if x > 0 else -1
            xx = x + s * (0.55 if top > 0 else 0)
            parts.append(pile(xx, y, top, 30 + i + int(x), 0.4, lean_=(s * 0.5, rng.uniform(-0.2, 0.2))))
            parts.append(lashing((xx, y, -1.2), (0, 0, 1), 0.4, 3, 0.14, 7))
            if top > 0:
                parts.append(lashing((xx, y, top - 0.5), (0, 0, 1), 0.35, 2, 0.12, 7))
        parts.append(timber((-3.3, y + 0.3, -3.8), (3.3, y + 0.3, -1.6), 0.28, 40 + i, edge=False))
    parts.append(rope((-3.75, 3.8, 2.4), (-3.75, -6, 1.6), 0.5, 0.08))
    parts.append(pile(-3.75, -5.9, 2.3, 47, 0.32))
    parts += coil((2.4, 4.3, 0.0), 0.62, 2)  # somebody left it here
    soaked(parts)
    return done(parts, reach=2, ground=0, shade=0.55)


BEND_R = 14.0


def bend_at(r, a, z=0.0):
    """Middle of the bend lies at (+14, 0); a = 0 is the origin, the walk turns to the right when one goes to +Y."""
    return V((BEND_R - math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, z))


def boardwalk_bend():
    rng = random.Random(72)
    parts, n = [], 7
    for i in range(n):
        a0, a1 = -15 + 30 * i / n + 0.15, -15 + 30 * (i + 1) / n - 0.15
        r0, r1 = BEND_R - 3.5 + rng.uniform(-0.2, 0.1), BEND_R + 3.5 + rng.uniform(-0.1, 0.3)
        pts = [bend_at(r0, a0), bend_at(r1, a0), bend_at(r1, a1), bend_at(r0, a1)]
        c = tint(mix(LOG, SILVER, rng.uniform(0.1, 0.75)), rng, 0.1)
        z = rng.uniform(-0.04, 0.02)
        parts.append(mat(WOOD, make([p + UP * z for p in pts] + [p - UP * 0.34 for p in pts], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], c))[0])
    for r in (BEND_R - 2.5, BEND_R + 2.5):
        parts.append(log([(*bend_at(r, a, -0.68), 0.36) for a in (-15.5, 0, 15.5)], sides=7, steps=2, seed=int(r)))
    for i, a in enumerate((-8, 8)):
        p, q = bend_at(BEND_R - 3.7, a, -1.22), bend_at(BEND_R + 3.9, a, -1.25)
        parts.append(log([(*p, 0.3), (*q, 0.34)], sides=6, steps=1, seed=50 + i))
        parts.append(pile(*bend_at(BEND_R - 3.1, a).xy, -0.3, 52 + i, 0.38))
    parts.append(pile(*bend_at(BEND_R + 3.9, -8).xy, 2.6, 55, 0.36, lean_=(-0.5, 0)))
    post = bend_at(BEND_R + 3.9, 8)
    parts.append(log([(post.x - 0.5, post.y, -9.0, 0.46), (post.x, post.y, -2, 0.42), (post.x - 0.1, post.y, 5.2, 0.3), (post.x + 0.9, post.y - 0.1, 7.6, 0.2), (post.x + 1.6, post.y - 0.1, 7.9, 0.12)], sides=7, steps=2, seed=57))
    for a in (-8, 8):
        p = bend_at(BEND_R + 3.9, a, -1.2)
        parts.append(lashing(p, (0, 0, 1), 0.4, 3, 0.14, 7))
    parts.append(rope(bend_at(BEND_R + 3.9, -8, 2.2), bend_at(BEND_R + 3.9, 8, 2.5), 0.45, 0.08))
    parts += lantern((post.x + 1.4, post.y - 0.1, 7.7), 1.0)
    soaked(parts)
    return done(parts, reach=2, ground=0, shade=0.55)


def boardwalk_end():
    """Landing: one steps into the water or into a boat here. +Y joins the walk, ladder at the front."""
    rng = random.Random(73)
    parts = []
    for i in range(9):
        x = -5.5 + 11 * (i + 0.5) / 9
        parts.append(plank((x, rng.uniform(-0.1, 0.1), -0.17), (1.13, 9 + rng.uniform(-0.1, 0.5), 0.34), rng))
    for y in (-3.4, 0.2, 3.6):
        parts.append(log([(-5.6, y, -0.66, 0.33), (0, y + 0.1, -0.7, 0.38), (5.6, y, -0.66, 0.34)], sides=7, steps=1, seed=int(y * 5)))
    for i, (x, y, top) in enumerate(((-5.2, -3.9, 2.0), (5.3, -3.8, 1.5), (-5.2, 3.6, -0.4), (5.2, 3.6, 2.6), (0.4, 0.4, -0.6))):
        s = 1 if x > 0 else -1
        parts.append(pile(x + (s * 0.45 if top > 0 else 0), y, top, 80 + i, 0.44, lean_=(s * 0.4, 0)))
        if top > 1:
            parts.append(lashing((x + s * 0.45, y, top - 0.45), (0, 0, 1), 0.38, 3, 0.12, 7))
    for s in (-1, 1):  # ladder
        x = -1.4 + s * 1.25
        parts.append(log([(x + s * 0.15, -5.3, -5.4, 0.24), (x, -4.75, -0.6, 0.22), (x, -4.5, 2.3, 0.18), (x, -3.7, 2.9, 0.16)], sides=6, steps=2, seed=90 + s))
    for i in range(6):
        h = -4.6 + i * 0.85
        y = -5.2 + 0.1 * (h + 4.6)
        parts.append(log([(-2.8, y - 0.1, h, 0.15), (0.0, y - 0.1, h + 0.05, 0.16)], sides=5, steps=1, seed=95 + i))
    post = V((5.75, 3.6, 0))
    parts.append(log([(post.x, post.y, 2.0, 0.34), (post.x - 0.1, post.y, 6.0, 0.26), (post.x - 1.0, post.y - 0.4, 8.0, 0.16), (post.x - 1.7, post.y - 0.7, 8.2, 0.1)], sides=6, steps=2, seed=99))
    parts += lantern(post + V((-1.5, -0.6, 8.0)), 1.0)
    soaked(parts)
    return done(parts, reach=2, ground=0, shade=0.55)


def fish_trap(at, yaw, rng, size=1.0):
    """Basket of bent canes with a funnel mouth, lies on its side."""
    shape = [(0.72, -1.5), (0.8, -0.2), (0.36, 1.5)]
    parts = [strands([[around(r * size, a, z * size) for r, z in shape] for a in range(0, 360, 45)], 0.055, tint(LOG, rng, 0.1))]
    parts.append(strands([[around(r * size, a, z * size) for a in range(0, 361, 60)] for r, z in ((0.74, -1.5), (0.8, -0.3), (0.4, 1.4))], 0.07, tint(SILVER, rng, 0.1)))
    parts.append(strands([[around(0.72 * size, a, -1.5 * size), around(0.25 * size, a, -0.6 * size)] for a in range(0, 360, 90)], 0.05, LOG))
    return put(mat(WOOD, parts), at, yaw=yaw, pitch=88)


def hull_skin(s, v, side):
    """Upturned boat: s -1..1 along X, v 0 keel .. 1 gunwale. Stem and stern droop, the left end is higher."""
    half = 6.5 * (1 - abs(s) ** 2.8) + 0.12
    keel = 12.0 - 3.3 * abs(s) ** 2.6 + 0.5 * (s < 0) * abs(s)
    eave = 7.1 - 1.3 * abs(s) ** 2.2
    a = v * 1.32
    y = half * (math.sin(a) / math.sin(1.32)) ** 0.86
    z = keel - (keel - eave) * ((1 - math.cos(a)) / (1 - math.cos(1.32))) ** 0.95
    return V((s * 9.0, 0.6 + side * y, z))


def stilt_house():
    """Fishers' house: when the old lake boat leaked too much it was turned over and became the roof. Nets dry on the left, traps and floats wait inside."""
    rng = random.Random(77)
    parts = []
    n = 11
    for i in range(n):  # floor, front edge uneven
        x = -7 + 14 * (i + 0.5) / n
        parts.append(plank((x, rng.uniform(-0.1, 0.15), -0.17), (14 / n - 0.08, 12 + rng.uniform(-0.1, 0.5), 0.34), rng))
    for y in (-5.0, -1.2, 2.4, 5.4):
        parts.append(log([(-7.2, y, -0.68, 0.34), (0, y, -0.72, 0.4), (7.2, y, -0.66, 0.35)], sides=7, steps=1, seed=int(y * 7)))
    for i, (x, y) in enumerate(((-6.2, -5), (0.3, -5), (6.2, -5), (-6.2, 5.4), (0, 5.4), (6.2, 5.4), (-6.2, 0.6), (6.2, 0.6))):
        s = 0 if abs(x) < 1 else (1 if x > 0 else -1)
        parts.append(pile(x, y, -0.5, 100 + i, 0.46, lean_=(s * 0.7, 0.4 if y > 0 else -0.4)))
        parts.append(lashing((x, y, -1.1), (0, 0, 1), 0.46, 3, 0.15, 7))
    parts += [timber((-6.4, 5.5, -3.8), (0, 5.5, -1.2), 0.3, 110, edge=False), timber((6.6, -5.1, -3.8), (0.3, -5.1, -1.2), 0.3, 111, edge=False), timber((6.5, -5, -1.4), (6.9, 5.4, -3.9), 0.3, 112, edge=False)]
    # posts that carry the boat
    posts = [(-5.4, -4.4), (5.5, -4.3), (-5.6, 5.0), (5.6, 5.0), (0.2, 5.5)]
    for i, (x, y) in enumerate(posts):
        top = hull_skin(x / 9, 0.93, 1 if y > 0 else -1).z + 0.15
        parts.append(log([(x, y, -0.6, 0.36), (x + rng.uniform(-0.1, 0.1), y, 3, 0.32), (x * 0.99, y, top, 0.27)], sides=7, steps=2, seed=120 + i))
    plate = {-1: [], 1: []}
    for side, y in ((-1, -4.4), (1, 5.1)):
        pts = [(-6.4, 6.35), (-5.4, 6.55), (0, 7.1), (5.5, 6.5), (6.6, 6.3)]
        parts.append(log([(x, y, z + 0.1, 0.27) for x, z in pts], sides=6, steps=2, seed=130 + side))
        parts += [lashing((x, y, 6.55), (0, 0, 1), 0.34, 3, 0.13, 7) for x in (-5.4, 5.5)]
    # the hull: lapped planks, keel, stems, ribs
    rows = 5
    cells_ = [-1, -0.94, -0.8, -0.55, -0.2, 0.2, 0.34, 0.66, 0.86, 0.95, 1]
    for side in (-1, 1):
        for r in range(rows):
            v0, v1 = 0.02 + r * 0.195, 0.02 + (r + 1) * 0.195 + 0.035
            old = rng.uniform(0.1, 0.9)
            base = tint(mix(mix(C["bark"], C["teal_deep"], 0.25 if r < 4 else 0.0), SILVER, 0.25 + 0.45 * old), rng, 0.12)
            if r == 3:
                base = mix(base, C["paint"], 0.32)  # what is left of a painted strake
            verts, paints = [], []
            for s in cells_:
                wob = 0.05 * math.sin(s * 9 + r * 2 + side)
                lift = UP * 0.16 + V((0, side * 0.16, 0))
                a, b = hull_skin(s, v0, side), hull_skin(s, v1, side)
                verts += [a + lift * 0.3, b + lift * (1 + wob), b, a - lift * 0.2]
                worn_ = mix(base, MOSSY, min(max(noise.noise(V((s * 4, r, side * 3.0))) * 1.2, 0), 0.6))
                paints += [mix(worn_, C["bark_dark"], 0.3), o.worn(worn_), C["bark_dark"], C["bark_dark"]]
            faces = []
            for i in range(len(cells_) - 1):
                p, q = i * 4, i * 4 + 4
                if side > 0 and r == 2 and i == 6:
                    continue  # the leak
                for j in range(4):
                    faces.append((p + j, p + (j + 1) % 4, q + (j + 1) % 4, q + j))
            ob = make(verts, faces, base, paints, name="Strake")
            parts.append(mat(WOOD, ob)[0])
    hole = [[hull_skin(s, v, 1) + V((0, 0.28, 0.3)) for v in (0.36, 0.5, 0.64)] for s in (0.34, 0.5, 0.66)]
    parts += t.sheets(hole, [mix(C["canvas"], BONE, 0.2)], 0.08)  # patched with sail cloth
    parts.append(log([(-9.0, 0.6, 5.4, 0.2), (-9.25, 0.6, 7.4, 0.26), *[(s * 9.05, 0.6, hull_skin(s, 0, 1).z + 0.1, 0.3) for s in (-0.98, -0.8, -0.4, 0, 0.4, 0.8, 0.98)], (9.25, 0.6, 7.2, 0.26), (9.0, 0.6, 5.3, 0.2)], sides=6, steps=2, seed=140))
    for s in (-0.62, -0.31, 0.0, 0.31, 0.62):
        for side in (-1, 1):
            parts.append(mat(WOOD, strands([[hull_skin(s, v, side) - V((0, side * 0.12, 0.26)) for v in (0.03, 0.35, 0.7, 0.97)]], 0.17, tint(LOG, rng, 0.1)))[0])
    for side in (-1, 1):  # gunwale
        parts.append(mat(WOOD, k.tube([(*(hull_skin(s, 1.0, side) + V((0, side * 0.1, 0))), 0.17) for s in cells_[1:-1]], SILVER, sides=3, steps=1))[0])
    parts += [rope((x, y * 1.02, 7.3), (x * 1.25, y * 1.28, -0.2), 0, 0.07, 1) for x, y in ((-5.6, 5.0), (5.6, 5.0), (5.6, -4.4))]
    # walls: reed mats in a frame, left one shorter
    def mat_wall(a, b, high, seed):
        a, b = V(a), V(b)
        out = V(((b - a).y, -(b - a).x, 0)).normalized()
        r_ = random.Random(seed)
        bands, cols = 13, max(round((b - a).length / 1.5), 3)
        straw = mix(C["canvas"], C["bark"], 0.3)
        spot_ = lambda i, j: a.lerp(b, i / cols) + UP * (0.15 + high * j / bands) + out * (0.05 * math.sin(i * 2.1 + j * 1.3 + seed))
        verts, faces, paints = [], [], []
        for i in range(cols):  # plaited: strips go over and under each other, so every second field lies back
            for j in range(bands):
                over = (i + j) % 2
                c = tint(mix(straw, SILVER, 0.15 + 0.3 * r_.random()) if over else mix(straw, C["bark_dark"], 0.16 + 0.12 * r_.random()), r_, 0.1)
                if r_.random() < 0.04:
                    c = mix(c, C["rust"], 0.4)
                n = len(verts)
                verts += [spot_(*q) + out * 0.0 for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                paints += [mix(c, C["bark_dark"], 0.15), mix(c, C["bark_dark"], 0.15), c, c]
                faces.append((n, n + 1, n + 2, n + 3))
        sheet = mat(FABRIC, make(verts, faces, straw, paints, face_out=out, name="Mat"))
        bars = [mat(WOOD, rod(a.lerp(b, q) + out * 0.16, a.lerp(b, q) + out * 0.16 + UP * (high + 0.2), 0.11, tint(LOG, r_, 0.1), 5))[0] for q in (0.02, 0.33, 0.66, 0.98)]
        bars += [mat(WOOD, rod(a + out * 0.2 + UP * h, b + out * 0.2 + UP * h, 0.09, tint(SILVER, r_, 0.1), 5))[0] for h in (1.3, high * 0.55, high - 0.3)]
        return sheet + bars
    parts += mat_wall((5.5, 5.15, 0), (0.2, 5.5, 0), 6.9, 1) + mat_wall((0.2, 5.5, 0), (-5.5, 5.15, 0), 6.8, 2)
    parts += mat_wall((5.7, -1.0, 0), (5.7, 5.0, 0), 6.5, 3) + mat_wall((-5.7, 5.0, 0), (-5.7, 0.8, 0), 6.5, 4)
    # rolled blind over the open front
    roll = k.tube([(-5.0, -4.75, 6.5, 0.3), (0, -4.85, 6.75, 0.36), (4.9, -4.7, 6.35, 0.28)], mix(C["canvas"], C["bark"], 0.25), sides=7, steps=3)
    parts += mat(FABRIC, recolor(roll, lambda p, c: mix(c, C["bark_dark"], 0.2 + 0.2 * math.sin(p.x * 5))))
    parts += [lashing((x, -4.8, 6.62), (1, 0, 0), 0.34, 2, 0.1, 7) for x in (-3, 0.4, 3.2)]
    # net over a pole beside the porch, floats on its rim
    parts.append(log([(-7.7, -5.6, -0.9, 0.3), (-7.9, -5.7, 4, 0.25), (-7.7, -5.8, 7.4, 0.17)], sides=6, steps=2, seed=150))
    parts.append(log([(-7.6, -6.0, 6.9, 0.16), (-7.3, -1.5, 7.3, 0.19), (-6.2, 3.8, 7.2, 0.15)], sides=6, steps=2, seed=151))
    hung = lambda u, v: V((-7.6 + 0.9 * u * u - 0.5 * v, -5.6 + 8.2 * u, 7.05 + 0.3 * math.sin(u * 3) - v * (5.2 + 0.9 * math.sin(u * 7)))) + V((-0.45 * math.sin(v * 3) * math.sin(u * 9 + 1), 0.25 * math.sin(v * 5 + u * 4), 0))
    parts += net(hung, 12, 8)
    for i in range(5):
        parts += gourd(hung(0.05 + i * 0.22, 1.0), 0.8, rng)
    # inside: bunk, chest, traps, a stove of stone, a hanging lamp
    parts += mat(WOOD, [box((3.9, 3.0, 1.2), (3.0, 4.0, 0.3), LOG, bevel=0.05, crook=0.03)] + [beam((x, y, 0), (x, y, 2.3 if y > 3 else 1.3), 0.3, LOG, bevel=0) for x in (2.6, 5.2) for y in (1.2, 4.8)])
    bed = [[V((2.6 + 2.6 * i / 3, 1.2 + 3.6 * j / 5, 1.5 + 0.12 * math.sin(i * 2 + j))) for j in range(6)] for i in range(4)]
    parts += mat(FABRIC, cloth([row[::2] + row[-1:] for row in bed[::3]], 0.25, mix(C["teal"], C["canvas"], 0.35), lambda u, v: mix(C["teal_deep"], C["canvas"], 0.6 if v > 0.75 else 0.25))) + mat(FABRIC, k.tube([(2.8, 4.4, 1.85, 0.3), (3.9, 4.5, 1.9, 0.38), (5.0, 4.4, 1.85, 0.3)], mix(C["canvas"], BONE, 0.4), sides=6, steps=2))
    parts += mat(WOOD, [box((-3.9, 4.0, 0.95), (2.6, 1.6, 1.5), C["wood"], (0, 0, 6), edge=True), box((-3.9, 4.0, 1.85), (2.8, 1.8, 0.35), SILVER, (0, 0, 6), bevel=0.08)])
    parts += fish_trap((-4.3, 1.6, 0.8), 80, rng, 1.05) + fish_trap((-3.3, 2.0, 0.78), 60, rng, 0.95)
    parts += [stone_ for stone_ in [t.stone((-0.4 + 0.95 * math.cos(a), 3.6 + 0.85 * math.sin(a), 0.35), (1.0, 0.8, 0.8), 400 + i, (4, 6, math.degrees(a)), worn=0) for i, a in enumerate((0.2, 1.3, 2.4, 3.6, 5.2))]]
    parts += mat(GLOW, box((-0.4, 3.6, 0.3), (0.7, 0.6, 0.25), C["lamp"], (0, 0, 20), bevel=0)) + mat(METAL, lathe([(0.3, 0.85), (0.75, 1.05), (0.82, 1.75), (0.7, 1.75), (0.6, 1.1), (0, 1.0)], C["metal_dark"], 9))[:1]
    parts[-1].data.transform(Matrix.Translation((-0.4, 3.6, 0)))
    for i in range(4):
        parts += gourd((1.2 + 0.25 * i, 5.0, 4.9 - 0.55 * i), 0.7, rng)
    parts.append(rope((1.2, 5.0, 6.6), (2.0, 5.0, 3.0), 0, 0.05, 1))
    parts += lantern((0.4, -1.6, 9.4), 1.0) + [rope((0.4, -1.6, 11.3), (0.4, -1.6, 9.4), 0, 0.05, 1)]
    parts += lantern((5.6, -5.3, 6.1), 0.9) + [log([(5.5, -4.4, 6.0, 0.12), (5.6, -5.6, 6.2, 0.09)], sides=5, steps=1, seed=160)]
    soaked([p for p in parts if min(v.co.z for v in p.data.vertices) < -0.9])
    return done(parts, reach=3, ground=0, shade=0.6)


def net_rack():
    """Drying rack: two crotches of driftwood and a pole, the net half mended."""
    rng = random.Random(79)
    parts = []
    for s, x in ((-1, -4.3), (1, 4.2)):
        top = V((x, 0, 5.9 + 0.3 * s))
        for q in (-1, 1):
            parts.append(log([(x + s * 0.5, q * 1.9, -0.5, 0.3), (x + 0.15 * s, q * 0.7, 3.4, 0.25), (x, -q * 0.35, top.z + 0.9, 0.16)], sides=6, steps=2, seed=int(x) + q))
        parts.append(lashing(top - UP * 0.35, (1, 0, 0.0), 0.44, 3, 0.16, 7))
        parts += [t.stone((x + s * 0.6, q * 2.1, 0.0), (1.1, 0.9, 0.9), 420 + s + q, (5, 8, 40 * q), worn=0) for q in (-1,)]
    bar = lambda u: V((-5.6 + 11.3 * u, 0.05 * math.sin(u * 7), 5.95 + 0.6 * u - 0.5 * math.sin(math.pi * u)))
    parts.append(log([(*bar(u), 0.22 - 0.06 * u) for u in (0, 0.33, 0.66, 1)], sides=7, steps=2, seed=170))
    front = lambda u, v: bar(0.13 + 0.7 * u) + V((0.25 * math.sin(v * 4 + u * 5), -0.25 - 1.1 * v**1.4 - 0.25 * math.sin(u * 11) * v, 0.1 - v * (4.9 - 1.9 * max(u - 0.62, 0) / 0.38 + 0.35 * math.sin(u * 8))))
    back = lambda u, v: bar(0.13 + 0.7 * u) + V((0.1 * math.sin(v * 5), 0.25 + 0.9 * v + 0.2 * math.sin(u * 9 + 2) * v, 0.1 - v * (2.6 + 0.5 * math.sin(u * 6))))
    parts += net(front, 9, 4) + net(back, 7, 3, mix(ROPE, C["rust"], 0.3))
    for u in (0.02, 0.28, 0.55, 0.72):
        parts += gourd(front(u, 1.02), 0.8, rng)
    parts.append(rope(bar(0.97), (7.4, -0.6, 0.0), 0, 0.06, 1))
    parts += put(mat(WOOD, lathe([(0.7, 0), (0.95, 0.6), (1.0, 1.15), (0.86, 1.15), (0.75, 0.5), (0, 0.4)], LOG, 7, [C["bark_dark"], LOG, SILVER, SILVER, C["bark_dark"], C["bark_dark"]])), (2.3, -2.5, 0))
    return done(parts, reach=1.5, ground=0.05, shade=0.5)


def boat():
    """Dugout with one outrigger to the left, origin in the water line. The bow (-Y) is higher, a clay lamp bowl of plankton hangs there at night."""
    rng = random.Random(80)
    parts = []
    def section(s, grow_=0.0):
        """s -1 bow .. 1 stern, points from left gunwale under the keel to the right one"""
        w = 1.3 * (1 - abs(s) ** (2.3 if s < 0 else 3.0)) + 0.07 - grow_ * (1 - 0.5 * abs(s))
        keel = -0.62 + 1.25 * abs(s) ** 3.4 * (1.5 if s < 0 else 0.85) + grow_ * 1.3
        gun = 0.92 + (1.5 if s < 0 else 0.6) * abs(s) ** 2.8
        return [V((w * math.sin(a), s * 6.6, keel + (gun - keel) * (1 - math.cos(a)) / (1 - math.cos(1.62)))) for a in (-1.62, -1.2, -0.75, -0.3, 0.3, 0.75, 1.2, 1.62)]
    ss = (-1, -0.92, -0.72, -0.36, 0, 0.36, 0.72, 0.92, 1)
    verts, paints, faces, n = [], [], [], 8
    dark = mix(C["bark"], C["bark_dark"], 0.35)
    for s in ss:
        verts += section(s)
        paints += [SILVER if i in (0, 7) else mix(dark, MOSSY, 0.5) if i in (3, 4) else dark for i in range(n)]
    for s in ss[1:-1]:
        verts += [p + UP * 0.02 for p in section(s * 0.985, 0.17)]
        paints += [SILVER if i in (0, 7) else mix(LOG, C["bark_dark"], 0.35) for i in range(n)]
    m = len(ss)
    for j in range(m - 1):
        faces += [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for i in range(n - 1)]
    base = m * n
    for j in range(m - 3):
        faces += [(base + j * n + i, base + j * n + i + 1, base + (j + 1) * n + i + 1, base + (j + 1) * n + i) for i in range(n - 1)]
    for e in (0, 7):  # gunwale
        for j in range(1, m - 2):
            faces.append((j * n + e, (j + 1) * n + e, base + j * n + e, base + (j - 1) * n + e))
    faces += [tuple([n + i for i in range(n)] + [])[:0]] * 0
    faces.append((n + 0, *[base + i for i in range(n)], n + 7))  # inner end pieces
    last = base + (m - 3) * n
    faces.append(((m - 2) * n + 7, *[last + i for i in range(n)][::-1], (m - 2) * n + 0))
    faces.append((0, n, n + 7, 7))
    faces.append(((m - 2) * n, (m - 1) * n, (m - 1) * n + 7, (m - 2) * n + 7))
    faces += [tuple(range(n)), tuple(range((m - 1) * n, m * n))[::-1]]
    hull = make(verts, faces, dark, paints, name="Hull")
    parts += mat(WOOD, hull)
    for y, h in ((-1.9, 0.62), (1.9, 0.6), (4.2, 0.72)):
        parts.append(plank((0, y, h), (2.0 if y < 4 else 1.5, 0.8, 0.16), rng))
    float_x = -5.0
    parts.append(log([(float_x + 0.2, -4.6, 0.35, 0.12), (float_x, -3.6, -0.02, 0.34), (float_x, 0.3, -0.12, 0.4), (float_x, 3.6, 0.0, 0.3), (float_x + 0.1, 4.2, 0.15, 0.14)], sides=7, steps=2, seed=180, color=SILVER))
    for y in (-2.5, 2.7):
        parts.append(log([(1.35, y, 1.05, 0.13), (-1.3, y, 1.15, 0.16), (-3.2, y + 0.05, 1.5, 0.15), (-4.7, y, 0.9, 0.13), (float_x, y, 0.3, 0.12)], sides=6, steps=2, seed=int(y * 9)))
        parts += [lashing((float_x, y, -0.02), (0, 1, 0), 0.4, 3, 0.1, 7)]
    paddle = [rod((0.6, -3.6, 1.1), (-0.5, 1.6, 1.0), 0.09, LOG, 5), make([(-0.5, 1.5, 1.05), (-0.95, 2.0, 1.02), (-1.0, 3.0, 0.98), (-0.72, 3.5, 0.96), (-0.42, 3.05, 1.0), (-0.3, 2.1, 1.04), (-0.5, 1.5, 0.95), (-0.95, 2.0, 0.92), (-1.0, 3.0, 0.88), (-0.72, 3.5, 0.86), (-0.42, 3.05, 0.9), (-0.3, 2.1, 0.94)], [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)], SILVER)]
    parts += mat(WOOD, paddle)
    parts.append(log([(0, -4.9, 0.6, 0.14), (0.05, -5.3, 3.2, 0.11), (-0.1, -6.5, 4.2, 0.07)], sides=6, steps=2, seed=185))
    parts += lantern((-0.1, -6.4, 4.15), 0.75)
    heap = lambda u, v: V((-0.75 + 1.5 * u, 2.6 + 1.1 * v, 0.35 + 0.5 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.1 * math.sin(u * 13 + v * 9)))
    parts += net(heap, 5, 3) + gourd((0.3, 3.1, 0.85), 0.7, rng)
    return done(parts, reach=1.5, ground=0, shade=0.55)


# ---------------------------------------------------------------- bridges: origin in the middle of the deck top

def bridge_long():
    """Trussed segment, 12 long, 8 wide. Residents laid the boards, the researchers hung steel under them."""
    rng = random.Random(83)
    parts, steel, dark = [], C["steel"], C["metal_dark"]
    y = -6.0
    for i in range(10):
        wide = 8 + (rng.uniform(-0.1, 0.5) if i % 9 else 0.3)
        parts.append(plank((rng.uniform(-0.1, 0.1), y + 0.6, -0.17), (wide, 1.11, 0.34), rng))
        y += 1.2
    parts.append(plank((0, -6.0, 0.0), (7.2, 0.8, 0.14), rng, color=SILVER))  # covers the joint when the bridge bends
    for s in (-1, 1):
        x = s * 3.35
        parts.append(timber((x, -6.15, -0.72), (x, 6.15, -0.72), 0.55, 200 + s, 0.8))
        for q in (-2.2, 2.2):
            parts += mat(METAL, [rod((x, q, -1.0), (x, q, -2.9), 0.16, dark, 6), box((x, q, -2.95), (0.5, 0.7, 0.24), C["rust"], bevel=0)])
        for a, b in (((x, -5.9, -0.85), (x, -2.2, -2.9)), ((x, -2.2, -2.9), (x, 2.2, -2.9)), ((x, 2.2, -2.9), (x, 5.9, -0.85))):
            parts.append(cable(a, b, 0, 0.1, steel, 4))
        parts += turnbuckle((x, -2.2, -2.9), (x, 2.2, -2.9), 0.5, 0.8)
    for q in (-5.2, -2.2, 2.2, 5.2):
        parts.append(timber((-3.9, q, -1.25), (3.9, q, -1.25), 0.4, int(210 + q), 0.45, edge=False))
    for s in (-1, 1):
        parts += mat(METAL, rod((s * 3.3, -2.2, -2.8), (-s * 3.3, 2.2, -1.3), 0.06, steel, 3))
        parts += rail([(s * 3.95, q, 0) for q in (-6, -2, 2)] + [(s * 3.95, 6, 0)], rng, wires=2)
    return done(parts, reach=2.5, ground=0, shade=0.55)


PYLON_DEEP = -52.0  # the lake is up to 50 deep under the deck


def bridge_long_pylon():
    """Stands under every third joint: two leaning masts of bound trunks, steel stays carry the next joints on both sides."""
    rng = random.Random(84)
    parts, steel = [], C["steel"]
    def at_leg(s, z):
        x = float(np.interp(z, [PYLON_DEEP, -20, 0, 12.5], [9.6, 7.0, 4.95, 3.5]))
        return V((s * x + 0.25 * math.sin(z * 0.3 + s), 0.2 * math.sin(z * 0.21 + s * 2), z))
    tops = {-1: 12.6, 1: 11.2}
    for s in (-1, 1):
        zs = [PYLON_DEEP, -36, -18, -5, 5, tops[s]]
        parts.append(log([(*at_leg(s, z), float(np.interp(z, [PYLON_DEEP, 0, 12], [1.05, 0.72, 0.38]))) for z in zs], sides=8, steps=1, seed=220 + s))
        for q in (-1, 1):  # raking side trunks carry it against the wind
            parts.append(log([(*(at_leg(s, PYLON_DEEP) + V((s * 0.5, q * 5.2, 0))), 0.72), (*(at_leg(s, -24) + V((s * 0.3, q * 2.6, 0))), 0.62), (*(at_leg(s, -5.5) + V((0, q * 0.75, 0))), 0.46)], sides=6, steps=2, seed=230 + s * 2 + q))
        for z in (-6.5,):
            parts.append(lashing(at_leg(s, z), (0, 0, 1), 0.98, 4, 0.17, 8))
        parts.append(collar(at_leg(s, 10.1), (0, 0, 1), 0.44, 0.55, C["metal_dark"], METAL, 8))
        for y_ in (-11.85, 11.85, -5.9, 5.9):  # stays
            a, b = at_leg(s, 10.1), V((s * 4.05, y_, -0.5))
            parts.append(cable(a, b, 0, 0.1, steel, 4))
            parts += turnbuckle(b, a, 0.16, 0.8) if abs(y_) > 8 else []
    for z, thick in ((-1.35, 0.95), (-15, 0.7), (-31, 0.75)):
        a, b = at_leg(-1, z), at_leg(1, z + 0.3)
        w = (b - a).normalized()
        parts.append(timber(a - w * 1.5, b + w * 1.5, thick, int(240 - z), thick * 1.25))
    for z0, z1 in ((-15, -2.4), (-31, -15.6), (-49, -31.6)):
        for s in (-1, 1):
            a, b = at_leg(s, z0), at_leg(-s, z1)
            parts.append(cable(a, b, 0, 0.11, steel, 4))
    parts.append(log([(*(at_leg(-1, 9.0) - V((1.5, 0, 0))), 0.26), (0, 0, 9.5, 0.32), (*(at_leg(1, 9.1) + V((1.1, 0, 0))), 0.24)], sides=7, steps=2, seed=250))
    parts += lantern((-2.0, 0, 9.15), 1.0)
    return done(parts, reach=3.5, ground=0, shade=0.55)


def bridge_long_pylon_far():
    parts = []
    for s in (-1, 1):
        parts.append(beam((s * 9.6, 0, PYLON_DEEP), (s * 5, 0, 0), 1.9, LOG, bevel=0))
        parts.append(beam((s * 5, 0, 0), (s * 3.5, 0, 12), 1.0, LOG, bevel=0))
        parts += [beam((s * 10, q * 5.2, PYLON_DEEP), (s * 5.4, q * 0.7, -5.5), 1.1, LOG, bevel=0) for q in (-1, 1)]
        parts += [beam((s * 3.8, 0, 10.1), (s * 4.05, y, -0.5), 0.2, C["steel"], bevel=0) for y in (-11.85, 11.85)]
        parts += [beam((s * a, 0, z0), (-s * b, 0, z1), 0.22, C["steel"], bevel=0) for a, z0, b, z1 in ((6.4, -15, 5, -2), (8, -29, 6.4, -15), (9.4, -42, 8, -29))]
    parts += [beam((-w, 0, z), (w, 0, z), 0.9, LOG, bevel=0) for w, z in ((6.5, -1.35), (7.9, -15), (9.5, -29), (5, 9.3))]
    return t.one_mesh(parts, 500, "Far", reach=4)


def arch_z(y):
    return 1.7 * (1 - (y / 10) ** 2)


def bridge_wood():
    """Brook bridge: two stems that grew in a bow, boards between them, rail of branches."""
    rng = random.Random(85)
    parts = []
    y = -10.0
    for i in range(16):
        d = 20 / 16
        m = y + d / 2
        parts.append(plank((rng.uniform(-0.12, 0.12), m, arch_z(m) - 0.17), (7 + rng.uniform(-0.1, 0.5), d * 1.02 - 0.07, 0.34), rng, (math.degrees(math.atan(-0.034 * m)), 0, 0)))
        y += d
    for s in (-1, 1):
        x = s * 2.7
        parts.append(log([(x, q, arch_z(q) - 0.85 - 0.02 * abs(q), 0.55 - 0.012 * abs(q)) for q in (-10.6, -6, 0, 6, 10.6)], sides=8, steps=2, seed=260 + s))
        pts = [-9.4, -4.9, 0.2, 5.0, 9.4]
        tops = []
        for i, q in enumerate(pts):
            foot, high = V((s * 3.55, q, arch_z(q))), 2.55 + rng.uniform(-0.15, 0.25)
            parts.append(log([(*(foot - UP * 1.0), 0.26), (*(foot + V((s * 0.18, 0, 1.2))), 0.22), (*(foot + V((s * 0.05, 0, high + 0.25))), 0.16)], sides=6, steps=1, seed=270 + i + s))
            tops.append(foot + V((s * 0.06, 0, high)))
            i % 2 or parts.append(lashing(tops[-1] - UP * 0.02, (0, 1, 0), 0.24, 2, 0.1, 6))
        parts.append(log([(*(tops[0] - V((0, 1.0, 0.2))), 0.13)] + [(*(p + UP * 0.05), 0.19) for p in tops] + [(*(tops[-1] + V((0, 0.9, -0.2))), 0.12)], sides=6, steps=2, seed=280 + s, color=SILVER))
        for a, b in zip(tops, tops[1:]):  # branches cross below the rail, every field another way
            lo, hi = a - UP * 2.3, b - UP * 0.15
            lo2, hi2 = b - UP * 2.3, a - UP * 0.15
            pair = ((lo, hi), (lo2, hi2)) if rng.random() < 0.6 else ((lo, hi),)
            parts += [log([(*p, 0.11), (*(p.lerp(q, 0.5) + V((s * 0.1, 0, rng.uniform(-0.25, 0.25)))), 0.12), (*q, 0.08)], sides=5, steps=1, seed=rng.randrange(999)) for p, q in pair]
    for e in (-1, 1):
        parts += [t.stone((x, e * 10.3, -1.1 + 0.15 * math.sin(x)), (2.9, 2.0, 1.9), int(440 + x * 3 + e), (3, -2, 14 * x), worn=0.0) for x in (-3.0, 0.1, 3.1)]
        parts.append(t.stone((0.2, e * 10.45, -0.42), (5.6, 1.5, 0.84), 450 + e, (0, 0, 2), worn=0.0))
    parts.append(log([(3.6, -9.6, 1.0, 0.24), (3.9, -9.8, 5.6, 0.19), (3.3, -9.7, 7.4, 0.14), (2.0, -9.6, 7.5, 0.09)], sides=6, steps=2, seed=290))
    parts += lantern((2.1, -9.6, 7.4), 0.9)
    return done(parts, reach=2.5, ground=0, shade=0.55)


# ---------------------------------------------------------------- things on the water: origin in the water line

def pad(r, high, at, seed, notch, bite=(), old=0.3, sides=30, lift=0.0, yaw=0.0):
    """Floating leaf: thin rim turned up unevenly, ribs fan out from the stalk, a slit to the edge. Closed below."""
    rng = random.Random(seed)
    at = V(at)
    verts, paints, faces = [], [], []
    rings = (0.2, 0.55, 0.85, 1.0)
    green, light, dark, rusty = mix(C["teal"], C["olive"], 0.35), mix(C["olive"], k.rgb(156, 148, 92), 0.25), mix(C["teal_deep"], C["moss"] if "moss" in C else geo.MOSS, 0.4), mix(C["rust"], C["bark"], 0.35)
    angles = [notch / 2 + (360 - notch) * i / sides for i in range(sides + 1)]
    wave = [noise.noise(V((math.cos(math.radians(a)) * 1.6, math.sin(math.radians(a)) * 1.6, seed * 3.3))) for a in angles]
    def edge(i):
        a, q = angles[i], 1 + 0.1 * wave[i]
        for where, wide, deep in bite:
            q -= deep * max(1 - abs((a - where)) / wide, 0) ** 0.7
        return r * q * (0.93 if i in (0, sides) else 1)
    def height(i, q):
        rib = 0.05 * r * 0.2 * (1 if i % 2 == 0 else -1) * min(q * 2, 1) * (q < 0.9)
        up = max((q - 0.8) / 0.2, 0) ** 1.5 * high * (0.55 + 0.9 * max(wave[i] + 0.25, 0))
        return 0.15 + rib + up + 0.1 * math.sin(math.radians(angles[i]) * 2 + seed) * q
    verts.append(V((0, 0, 0.2)))
    paints.append(mix(light, dark, 0.3))
    for q in rings:
        for i in range(sides + 1):
            p = around(edge(i) * q, angles[i], height(i, q))
            verts.append(p)
            c = mix(green, light, 0.75 - 0.35 * q) if i % 2 == 0 else mix(green, dark, 0.45)
            dead = max(noise.noise(V((p.x * 0.5, p.y * 0.5, seed))) + old - 0.45, 0) * 3
            c = mix(c, rusty, min(dead + (0.5 if q > 0.95 else 0.12 if q > 0.8 else 0), 0.85))
            paints.append(c)
    n = sides + 1
    faces += [(0, 1 + i, 2 + i) for i in range(sides)]
    for j in range(len(rings) - 1):
        faces += [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + i + 1, 1 + j * n + i + 1) for i in range(sides)]
    low = len(verts)
    for q, z in ((1.0, None), (0.84, -0.18)):
        for i in range(n):
            verts.append(around(edge(i) * q, angles[i], height(i, 1.0) - 0.07 if z is None else z))
            paints.append(mix(rusty, C["bark_dark"], 0.35))
    verts.append(V((0, 0, -0.3)))
    paints.append(C["bark_dark"])
    last = 1 + (len(rings) - 1) * n
    faces += [(last + i, low + i, low + i + 1, last + i + 1) for i in range(sides)] + [(low + i, low + n + i, low + n + i + 1, low + i + 1) for i in range(sides)] + [(low + n + i, len(verts) - 1, low + n + i + 1) for i in range(sides)]
    for i in (0, sides):  # sides of the slit
        column = [0] + [1 + j * n + i for j in range(len(rings))] + [low + i, low + n + i, len(verts) - 1]
        faces.append(tuple(column if i else column[::-1]))
    ob = make(verts, faces, green, paints, name="Pad")
    ob.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(lift, 4, "X"))
    return mat(LEAVES, ob)


def stalk_down(at, far, seed, r=0.16):
    rng = random.Random(seed)
    a = rng.uniform(0, 360)
    return mat(LEAVES, k.tube([(*V(at), r), (*(V(at) + around(far * 0.5, a, -1.2)), r), (*(V(at) + around(far, a, -2.6)), r * 1.2)], mix(C["rust"], C["teal_deep"], 0.6), sides=5, steps=2))


def leafy(parts, reach=1.5):
    for p in flat(parts):
        p["mat"] = LEAVES if p.get("mat") != GLOW else GLOW
    return done(parts, reach=reach, ground=0, shade=0.45, smooth=40)


def lily_pad_a():
    """9 wide, carries a jumper; a younger leaf crowds its edge."""
    parts = pad(4.4, 0.5, (0, 0, 0), 3, 16, ((205, 16, 0.13), (222, 9, 0.1)), 0.32, 24) + pad(1.5, 0.28, (4.7, -3.6, 0.03), 5, 24, (), 0.15, 12, 0.0, 140)
    parts += stalk_down((0, 0, -0.2), 1.0, 1, 0.24) + stalk_down((4.7, -3.6, -0.2), 1.6, 2)
    return leafy(parts)


def lily_pad_b():
    """5 wide and older: torn on one side, snails have been at it; its flower has closed for the day."""
    parts = pad(2.55, 0.34, (0, 0, 0), 8, 20, ((95, 13, 0.3), (118, 8, 0.2), (300, 10, 0.16)), 0.62, 22, 0.0, 60) + stalk_down((0, 0, -0.2), 0.8, 4, 0.18)
    parts += mat(LEAVES, k.tube([(2.2, 1.6, -2.4, 0.11), (2.55, 1.9, 0.4, 0.1), (2.3, 2.0, 1.5, 0.09)], mix(C["rust"], C["teal"], 0.5), sides=5, steps=2))
    skin = fl.Skin(5)
    top = V((2.3, 2.0, 1.45))
    for i in range(9):
        a = i * 2.4
        d = (fl.polar(a) * (0.16 if i < 5 else 0.34) + UP).normalized()
        skin.leaf(top + fl.polar(a) * 0.08, d, fl.polar(a), 1.15 if i < 5 else 0.85, 0.5, mix(C["teal"], C["olive"], 0.6), mix(C["metal"], C["rust"], 0.25) if i < 5 else mix(C["olive"], C["rust"], 0.5), droop=-0.12, broad=True, fold=0.4)
    parts += mat(LEAVES, skin.object("Bud")) + mat(GLOW, put(lathe([(0.06, 0), (0.12, 0.3), (0.03, 0.75)], C["glow"], 5), top + UP * 0.35))
    return leafy(parts)


def water_plant():
    """Stands in the shallows, 7 high: jointed stems lean with the wind, spores ripen in the split tips and glow."""
    skin, rng, glow = fl.Skin(91), random.Random(91), []
    for i in range(8):
        a = i * 2.4
        r = 1.15 * math.sqrt((i + 0.4) / 8)
        tall = (7.4, 5.2, 6.4, 3.6, 5.8, 4.4, 6.9, 2.9, 4.9, 3.9, 5.4)[i]
        foot = fl.polar(a) * r - UP * 2.7
        bow = V((1.1, 0.25, 0)) * (tall / 7) + fl.polar(a) * (0.5 + 0.35 * r)
        path = fl.even([foot, foot + bow * 0.2 + UP * (2.7 + tall * 0.35), foot + bow * 0.6 + UP * (2.7 + tall * 0.75), foot + bow * 1.25 + UP * (2.7 + tall * 0.96)], 4)
        skin.stick([(p, 0.13 * (1 - 0.1 * q)) for q, p in enumerate(path)], [mix(C["teal_deep"], C["bark_dark"], 0.3), C["teal"], mix(C["teal"], C["olive"], 0.6)], 4)
        way = (path[-1] - path[-2]).normalized()
        if i not in (3, 7, 9):
            size = 0.95 + 0.07 * tall
            glow.append(fl.drop(path[-1] - way * 0.05, way, size, 0.15, C["glow"], mix(C["glow"], C["teal"], 0.6), 4))
            for q in range(3):
                b = fl.polar(q * TAU / 3 + i)
                b = (b - way * b.dot(way)).normalized()
                skin.leaf(path[-1] - way * 0.12 + b * 0.08, way + b * (0.16 + 0.1 * (q == i % 3)), b, size * (1.15 if q else 0.8), 0.3, C["teal"], mix(C["rust"], C["olive"], 0.35), droop=-0.05)
        else:
            skin.leaf(path[-1], way, UP, 1.0, 0.3, C["teal"], C["olive"])
        for q in (2, 3):
            if rng.random() < 0.85:
                b = fl.polar(a + q * 2.1 + rng.uniform(-0.4, 0.4))
                long = rng.uniform(1.5, 2.9)
                p = path[q]
                skin.strip([p - UP * 0.2, p + b * long * 0.28 + UP * long * 0.5, p + b * long * 0.95 + UP * long * 0.55], V((-b.y, b.x, 0)), 0.34, TEAL if rng.random() < 0.8 else OLIVE, (UP + b * 0.7).normalized(), shape=lambda u: 0.75 + 0.5 * u)
    leaves = skin.object("Leaves")
    tips = k.keep(glow)
    return {LEAVES: leaves, GLOW: tips}


def dock_gear():
    """What lies about where people fish: two traps, a basket with the net still wet, floats, a cleaning block with the knife in it."""
    rng = random.Random(88)
    parts = fish_trap((-1.6, 0.8, 0.8), 20, rng, 1.0)
    parts += put(mat(WOOD, lathe([(0.85, 0), (1.15, 0.6), (1.2, 1.3), (1.02, 1.3), (0, 0.95)], LOG, 9, [C["bark_dark"], LOG, SILVER, SILVER, C["bark_dark"]])), (1.5, 0.5, 0))
    parts += mat(WOOD, [bar(around(1.17, a, 1.25, (1.5, 0.5)), around(1.17, a + 180, 1.25, (1.5, 0.5)) + UP * 0.02, 0.05, ROPE) for a in ()])
    heap = lambda u, v: V((0.55 + 1.9 * u, -0.45 + 1.9 * v, 1.0 + 0.9 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.12 * math.sin(u * 11 + v * 8)))
    parts += net(heap, 6, 5) + gourd((1.0, 0.1, 1.85), 0.75, rng) + gourd((2.6, -0.6, 0.3), 0.8, rng) + gourd((2.9, 0.1, 0.28), 0.7, rng)
    parts.append(log([(0.2, -1.5, 0, 0.62), (0.22, -1.5, 0.75, 0.56), (0.2, -1.52, 1.45, 0.58)], sides=7, seed=881))
    parts += mat(METAL, make([(0.0, -1.55, 1.45), (0.5, -1.53, 1.5), (0.62, -1.5, 2.15), (0.42, -1.51, 2.2), (0.5, -1.47, 1.5), (0.62, -1.44, 2.15), (0.42, -1.48, 2.2)], [(0, 1, 2, 3), (0, 6, 5, 4), (1, 4, 5, 2), (2, 5, 6, 3), (0, 4, 1), (0, 3, 6)], C["steel"], [mix(C["steel"], (1, 1, 1), 0.25), C["steel"], C["steel"], mix(C["steel"], (1, 1, 1), 0.2), *[mix(C["steel"], C["soot"], 0.2)] * 3])) + mat(WOOD, bar((0.5, -1.48, 2.15), (0.72, -1.44, 2.75), 0.09, C["bark"], 4, None, True))
    parts += coil((-0.9, -1.3, 0), 0.66)
    return done(parts, reach=1.2, ground=0, shade=0.55)


# ---------------------------------------------------------------- the seam of the lake: origin on the water line, +Y is land, long side along X

def pebble(at, r, high, rng, color):
    """Water-worn stone: squashed, five or six corners, pale on top."""
    n = rng.choice((5, 5, 6))
    a0, flat_ = rng.uniform(0, 6), rng.uniform(0.62, 0.95)
    ring = lambda s, z: [V((math.cos(a0 + i / n * TAU) * r * s * (1 + 0.14 * math.sin(i * 2.7 + a0)), math.sin(a0 + i / n * TAU) * r * s * flat_, z)) for i in range(n)]
    verts = ring(1, 0) + ring(0.66, high * 0.85) + [V((0.06 * r, 0, high))]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    ob = make(verts, faces, color, [mix(color, geo.GAP, 0.45)] * n + [mix(color, geo.LIGHT, 0.3)] * (n + 1), face_out=UP, name="Pebble")
    ob.data.transform(Matrix.Translation(at) @ Matrix.Rotation(rng.uniform(0, 6), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, "X"))
    return ob


def bank(long, deep, high, seed, colors, cols=12, rows=5):
    """Low tongue of gravel or mud; its rim dives below water and ground, so no edge hangs."""
    verts, paints = [], []
    for j in range(rows + 1):
        v = j / rows
        for i in range(cols + 1):
            u = i / cols
            end = math.sin(math.pi * min(max(u * 0.94 + 0.03, 0), 1)) ** 0.5
            y = (-deep * 0.55 + deep * v) * (0.35 + 0.65 * end) + 0.7 * noise.noise(V((u * 4, seed, 0)))
            z = high * math.sin(math.pi * min(v * 0.72 + 0.1, 1)) * end - 0.55 * (1 - min(v * 3, 1)) + 0.16 * noise.noise(V((u * 9, v * 5, seed)))
            if i in (0, cols) or j == rows:
                z -= 0.9
            p = V(((u - 0.5) * long, y, z))
            verts.append(p)
            paints.append(mix(colors[0], colors[1], min(max((z + 0.05 + 0.25 * noise.noise(p * 1.1)) / 0.6, 0), 1)))
    w = cols + 1
    faces = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(rows) for i in range(cols)]
    return make(verts, faces, colors[1], paints, face_out=UP, name="Bank")


def shore_pebbles():
    """Twelve studs of shingle: the waves have sorted it, coarse at the back, fine in front, a line of weed marks the last high water."""
    rng = random.Random(5)
    parts = [bank(12, 4.6, 0.3, 5.0, (WET, mix(geo.DULL, geo.LIGHT, 0.45)), 10, 4)]
    taken = []
    for i in range(300):
        v = rng.random()
        r = rng.uniform(0.16, 0.34) + (0.75 * rng.random() ** 2 if v > 0.45 else 0.1 * rng.random())
        p = V((rng.uniform(-5.4, 5.4) * (1 - 0.25 * abs(v - 0.5)), -2.3 + 4.2 * v, 0))
        if len(taken) >= 32 or any((p - q).length < (r + s) * 0.86 for q, s in taken):
            continue
        taken.append((p, r))
        p = p + UP * (0.3 * math.sin(math.pi * (v * 0.72 + 0.1)) - 0.12 - 0.3 * max(0.3 - v, 0))
        tone = mix(mix(geo.STONE, geo.DARK, rng.random() * 0.7), geo.LIGHT, 0.7 * rng.random())
        parts.append(pebble(p, r * 1.15, r * rng.uniform(0.7, 1.05), rng, mix(tone, WET, 0.55 if v < 0.35 else 0)))
    ob = k.keep(parts, "Rock")
    ob.data.materials.clear()
    return {ROCK: k.finish(ob, shade=0.5, shade_color=(0.45, 0.42, 0.5), light=0.04, reach=1.2, ground=-0.6, mottled=0.07, smooth_angle=30, seed=3)}


MUD = ("mud", mix(C["bark_dark"], k.rgb(58, 62, 58), 0.6), mix(C["bark"], k.rgb(104, 104, 92), 0.72))


def shore_mud():
    """Silt bank with sword rushes: the tracks of a wader cross it, one stone has sunk in."""
    rng = random.Random(6)
    ground = bank(11, 5.2, 0.34, 9.0, MUD[1:], 12, 6)
    prints = []
    for i in range(7):
        at, a = V((-3.6 + i * 0.95, -0.9 + 0.3 * math.sin(i) + 0.45 * (i % 2), 0.0)), 0.3 + 0.1 * i
        at.z = (down(tree_of(ground), at.x, at.y)[0] or at).z + 0.02
        for q in (-0.6, 0, 0.6):
            d = V((math.cos(a + q), math.sin(a + q), 0))
            n = V((-d.y, d.x, 0)) * 0.05
            prints.append(make([at - n, at + n, at + d * 0.5], [(0, 1, 2)], mix(MUD[1], C["soot"], 0.5), face_out=UP))
    stones = [pebble((2.9, 0.9, 0.1), 0.85, 0.6, rng, geo.STONE), pebble((3.9, 0.1, -0.05), 0.5, 0.35, rng, geo.DARK), pebble((-4.2, -0.2, 0.0), 0.45, 0.3, rng, geo.DARK)]
    ob = k.keep([ground, *prints, *stones], "Mud")
    ob.data.materials.clear()
    k.finish(ob, shade=0.45, shade_color=(0.45, 0.42, 0.5), light=0.03, reach=1.2, ground=-0.6, mottled=0.06, smooth_angle=50, seed=4)
    skin = fl.Skin(61)
    for x, y, n, high in ((-3.4, 1.2, 11, 2.6), (-2.2, 1.6, 9, 3.3), (0.8, 1.5, 10, 2.2), (4.3, 1.2, 8, 2.9), (-4.6, 0.6, 6, 1.6)):
        blades(skin, (x, y, 0.15), n, high, high * 0.4, 0.24, TEAL if x < 2 else OLIVE)
    return {"mud": ob, LEAVES: skin.object("Leaves")}


def shore_reeds():
    """Belt of bulrush in front of the bank, eight long: the wind has combed it, brown heads stand above, two blades are broken."""
    skin = fl.Skin(62)
    rng = skin.rng
    wind = V((0.9, 0.15, 0))
    for i in range(74):
        u = (i + rng.random()) / 74
        x = -4.0 + 8.0 * u
        y = rng.uniform(-1.1, 1.2) * (0.5 + 0.5 * math.sin(math.pi * u))
        tall = (4.1 + 1.9 * noise.noise(V((x * 0.45, 2.2, 0))) + rng.uniform(-0.9, 1.0)) * (0.7 + 0.3 * math.sin(math.pi * u))
        foot, off = V((x, y, -1.6)), wind * tall * rng.uniform(0.08, 0.22) + fl.polar(rng.uniform(0, 6)) * 0.45
        face = fl.polar(rng.uniform(-0.9, 0.9) - 1.57)
        side = V((-face.y, face.x, 0))
        colors = (mix(C["teal_deep"], C["bark_dark"], 0.35), TEAL[1], mix(OLIVE[1], OLIVE[2], rng.random())) if rng.random() < 0.72 else OLIVE
        top = foot + off + UP * (tall + 1.4)
        if i % 31 == 9:
            skin.strip([foot, foot + off * 0.5 + UP * (1.4 + tall * 0.6), foot + off + wind * 1.6 + UP * (1.4 + tall * 0.35)], side, 0.3, colors, face, shape=lambda q: 1)
        else:
            skin.strip([foot, foot + off * 0.35 + UP * (tall * 0.6 + 1.0), top], side, rng.uniform(0.22, 0.34), colors, face, shape=lambda q: 1 - 0.15 * q)
    for i in range(7):
        x = -3.3 + 6.6 * (i + 0.9 * rng.random()) / 7
        foot, tall = V((x, rng.uniform(-0.6, 0.6), -1.6)), rng.uniform(4.3, 6.9)
        top = foot + wind * tall * 0.12 + UP * (tall + 1.0)
        skin.stick([(foot, 0.06), (top, 0.045)], [OLIVE[0], OLIVE[1]], 3)
        way = (top - foot).normalized()
        brown = mix(C["bark"], C["rust"], 0.35)
        skin.stick([(top - way * 0.1, 0.07), (top + way * 0.12, 0.13), (top + way * (0.5 + tall * 0.06), 0.12), (top + way * (0.8 + tall * 0.07), 0.03)], [C["bark_dark"], brown, brown, mix(brown, C["canvas"], 0.4)], 4)
    return {LEAVES: skin.object("Leaves")}


def shore_ledge():
    """Foot of the cliff: a bed of slate has slid into the water, slab over slab, moss above the splash line."""
    rng = random.Random(12)
    parts = []
    for i, (x, y, z, size, turn) in enumerate((
        (-4.2, 0.9, -0.6, (5.2, 3.8, 1.9), (7, -5, 8)), (-3.4, 1.9, 0.45, (4.0, 3.0, 1.2), (5, -7, -14)), (0.3, 1.1, -0.5, (4.8, 4.2, 2.2), (10, 3, -6)), (1.0, 2.2, 0.8, (3.8, 2.6, 1.3), (8, 6, 12)),
        (4.4, 0.8, -0.7, (4.4, 3.6, 1.7), (9, 8, 16)), (4.9, 1.9, 0.25, (2.9, 2.4, 1.0), (4, 9, -20)), (-1.6, -1.2, -0.9, (3.0, 2.2, 1.2), (14, -12, 30)), (2.6, -1.5, -1.0, (2.6, 2.0, 1.2), (-10, 14, 50)), (-6.0, -0.9, -0.9, (2.0, 1.8, 1.1), (8, 18, 10)))):
        parts.append(t.stone((x, y, z), size, 700 + i, turn, worn=0.0, tone=mix(geo.STONE, geo.DARK, 0.6 * rng.random())))
    parts += [pebble((x, y, -0.25), r, r * 0.8, rng, mix(geo.STONE, WET, 0.5)) for x, y, r in ((-2.9, -1.9, 0.6), (0.6, -2.0, 0.5), (4.6, -1.7, 0.7), (6.3, -0.6, 0.5))]
    ob = k.keep(flat(parts), "Rock")
    ob.data.materials.clear()
    k.finish(ob, shade=0.55, shade_color=(0.45, 0.42, 0.5), light=0.05, reach=2, ground=-1, mottled=0.07, smooth_angle=28, seed=7)
    recolor(ob, lambda p, c: mix(c, WET, 0.8 * min(max((0.55 - p.z) / 0.5 + 0.4 * noise.noise(p), 0), 1)))
    k_up = {v for f in ob.data.polygons if f.normal.z > 0.7 and f.center.z > 0.9 for v in f.vertices}
    layer = ob.data.color_attributes["Col"].data
    for v in k_up:
        p = ob.data.vertices[v].co
        layer[v].color = (*mix(tuple(layer[v].color[:3]), mix(C["olive"], geo.MOSS, 0.6), min(max(0.5 + noise.noise(p * 0.5), 0), 0.8)), 1)
    skin = fl.Skin(63)
    tree = k._tree_of(ob)
    for x, y in ((-4.3, 2.3), (-1.9, 1.2), (1.7, 2.5)):  # rooted in the dust on the slabs
        blades(skin, down(tree, x, y)[0], 9, 1.8, 1.2, 0.24, TEAL, V((0, -1, 0)), 0.4)
    return {ROCK: ob, LEAVES: skin.object("Leaves")}


def driftwood_a():
    """A whole trunk has been washed up, root plate first; polished silver, its bark is long gone."""
    parts = [log([(-5.6, 0.6, 0.35, 0.3), (-3.0, 0.15, 0.55, 0.52), (0.4, 0.0, 0.6, 0.66), (3.2, -0.3, 0.85, 0.82), (4.5, -0.35, 1.1, 1.05)], sides=7, seed=71, color=SILVER)]
    rng = random.Random(7)
    for i in range(7):
        a = i * 51 + rng.uniform(-14, 14)
        d = V((0.45 + 0.3 * rng.random(), math.cos(math.radians(a)), math.sin(math.radians(a))))
        p, long = V((4.4, -0.35, 1.1)), rng.uniform(1.5, 2.7)
        if d.z < -0.2:
            long *= 0.55
        parts.append(log([(*(p + d * 0.3), 0.42), (*(p + d * long * 0.6), 0.25), (*(p + d * long + V((0.3, 0.3 * rng.uniform(-1, 1), 0.35))), 0.08)], sides=4, seed=80 + i, color=mix(SILVER, LOG, 0.4)))
    parts += [log([(-1.4, 0.1, 0.8, 0.28), (-2.2, 0.5, 2.1, 0.2), (-2.5, 0.2, 2.9, 0.1)], sides=4, seed=91, color=SILVER), log([(1.3, -0.2, 0.9, 0.3), (1.0, -1.4, 1.5, 0.17), (0.5, -2.1, 1.6, 0.08)], sides=4, seed=92, color=SILVER)]
    wood = done(parts, reach=1.6, ground=0, shade=0.6)
    return {WOOD: wood[WOOD]}


def driftwood_b():
    """Flotsam: branches pushed into a heap, in them the torn end of a net and its last float."""
    rng = random.Random(8)
    parts = []
    for i, (x0, y0, z0, x1, y1, z1, r) in enumerate(((-3.4, 0.4, 0.15, 2.4, -0.5, 0.5, 0.34), (-2.0, -1.2, 0.1, 2.9, 1.0, 0.95, 0.27), (-1.2, 1.3, 0.1, 1.4, -1.5, 1.25, 0.24), (-3.0, -0.6, 0.35, -0.2, 1.2, 1.35, 0.18), (0.4, 0.9, 0.3, 3.6, -0.9, 0.3, 0.22), (-0.9, -0.4, 0.6, 0.6, 0.5, 2.5, 0.15))):
        a, b = V((x0, y0, z0)), V((x1, y1, z1))
        mid = a.lerp(b, 0.55) + V((0, 0.3 * rng.uniform(-1, 1), 0.25))
        parts.append(log([(*a, r), (*mid, r * 0.85), (*b, r * 0.35)], sides=5, seed=100 + i, color=mix(SILVER, LOG, rng.random() * 0.7)))
        if i < 4:
            parts.append(log([(*mid, r * 0.5), (*(mid + V((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), 1.0))), r * 0.18)], sides=4, seed=120 + i, color=SILVER))
    torn = lambda u, v: V((-1.9 + 3.0 * u, 0.9 - 2.5 * v + 0.3 * math.sin(u * 6), 0.25 + 1.15 * math.sin(math.pi * (0.15 + 0.75 * v)) * (0.75 + 0.25 * math.sin(u * 8)) ))
    parts += net(torn, 7, 5, mix(ROPE, C["rust"], 0.25)) + gourd((-1.5, -1.9, 0.25), 0.85, rng)
    return done(parts, reach=1.2, ground=0, shade=0.55)


# ---------------------------------------------------------------- pictures

BUILD, FAR = {}, {}


def _register(name, function, *materials, far=None):
    BUILD[name] = (function, list(materials))
    if far:
        FAR[name] = far


_register("lighthouse", lighthouse, ROCK, STONE, WOOD, METAL, FABRIC, LEAVES, GLASS, GLOW, far=lighthouse_far)
_register("lighthouse_lens", lighthouse_lens, METAL, GLASS, GLOW)
_register("sea_arch", sea_arch, ROCK, WOOD, LEAVES, far=sea_arch_far)
_register("sea_stack_a", sea_stack_a, ROCK, LEAVES, far=sea_stack_a_far)
_register("sea_stack_b", sea_stack_b, ROCK, LEAVES)
_register("stilt_house", stilt_house, WOOD, FABRIC, METAL, STONE, GLOW)
_register("boardwalk_straight", boardwalk_straight, WOOD, FABRIC)
_register("boardwalk_bend", boardwalk_bend, WOOD, FABRIC, METAL, GLOW)
_register("boardwalk_end", boardwalk_end, WOOD, FABRIC, METAL, GLOW)
_register("net_rack", net_rack, WOOD, FABRIC, STONE)
_register("boat", boat, WOOD, FABRIC, METAL, GLOW)
_register("bridge_long", bridge_long, WOOD, METAL)
_register("bridge_long_pylon", bridge_long_pylon, WOOD, METAL, FABRIC, GLOW, far=bridge_long_pylon_far)
_register("bridge_wood", bridge_wood, WOOD, FABRIC, METAL, STONE, GLOW)
_register("lily_pad_a", lily_pad_a, LEAVES)
_register("lily_pad_b", lily_pad_b, LEAVES, GLOW)
_register("water_plant", water_plant, LEAVES, GLOW)
_register("dock_gear", dock_gear, WOOD, FABRIC, METAL)
_register("shore_pebbles", shore_pebbles, ROCK)
_register("shore_mud", shore_mud, "mud", LEAVES)
_register("shore_reeds", shore_reeds, LEAVES)
_register("shore_ledge", shore_ledge, ROCK, LEAVES)
_register("driftwood_a", driftwood_a, WOOD)
_register("driftwood_b", driftwood_b, WOOD, FABRIC)


def look(name, mode):
    m = t.look(STONE if name == ROCK else "plain" if name in (GLASS, "Water", "mud") else name, mode).copy()
    shader = m.node_tree.nodes["Principled BSDF"]
    if mode == "colour" and name == GLASS:
        shader.inputs["Alpha"].default_value, shader.inputs["Roughness"].default_value = 0.5, 0.1
    if mode == "colour" and name in (ROCK, STONE):  # the slate of the crater, close to the tint in Studio
        next(n for n in m.node_tree.nodes if n.type == "MIX").inputs[7].default_value = (0.42, 0.54, 0.68, 1)
    if name == "Water" and mode != "black":
        shader.inputs["Roughness"].default_value = 0.2
    if name in (FABRIC, LEAVES):  # Studio draws these from both sides
        m.use_backface_culling = False
    return m


def shoot(path, eye, target, lens=30, size=(960, 720), mode="colour"):
    scene, seen = bpy.context.scene, {}
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        base = ob.name.split(".")[0]
        if base == "Water":
            name = "Water"
        else:
            name = next((m for m in ROBLOX if base.endswith("_" + m)), "plain")
        if name not in seen:
            seen[name] = look(name, "colour" if name == "Water" and mode == "clay" else mode)
        ob.data.materials.clear()
        ob.data.materials.append(seen[name])
    sky = scene.world.node_tree.nodes["Background"].inputs
    sky[0].default_value = (1, 1, 1, 1) if mode == "black" else (0.42, 0.62, 0.8, 1)
    for ob in scene.objects:
        if ob.name == "Water":
            ob.hide_render = mode == "black"
    scene.camera.data.lens = lens
    scene.camera.location = eye
    scene.camera.rotation_euler = (V(target) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)


def water(z, size=900, color=(40, 92, 98)):
    ob = make([(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], [(0, 1, 2, 3)], k.rgb(*color), face_out=(0, 0, 1))
    k._paint(ob, [k.rgb(*color)] * 4)
    ob.name = "Water"
    return ob


def shore(radius, top, low, seed=2, color=(122, 116, 104), squash=1.0):
    """Gravel bank or lake bed under a model."""
    n, rings = 40, [0, 0.35, 0.6, 0.8, 0.92, 1.0, 1.1, 1.25, 1.6]
    verts, faces = [], []
    for r in rings:
        for q in range(n):
            a = q / n * TAU
            z = top if r <= 0.85 else top + (low - top) * min((r - 0.85) / 0.5, 1)
            p = V((math.cos(a) * r * radius, math.sin(a) * r * radius * squash, z))
            p.z += noise.noise(p * 0.11 + V((seed, 0, 0))) * 0.5
            verts.append(p)
    faces = [(i * n + q, (i + 1) * n + q, (i + 1) * n + (q + 1) % n, i * n + (q + 1) % n) for i in range(len(rings) - 1) for q in range(n)]
    ob = make(verts, faces, k.rgb(*color), face_out=(0, 0, 1))
    recolor(ob, lambda p, c: mix(c, k.rgb(84, 88, 84), 0.5 + 0.5 * noise.noise(p * 0.2)))
    ob.name = "Shore"
    return ob


def build(name, folder=None):
    pieces = BUILD[name][0]()
    if set(pieces) != set(BUILD[name][1]):
        print("ERROR materials of", name, sorted(pieces))
    count = {}
    for m, ob in pieces.items():
        ob.name = f"{name}_{m}"
        ob.data.calc_loop_triangles()
        count[m] = len(ob.data.loop_triangles)
        if folder:
            k.export(ob, folder / f"{name}_{m}.json", {"material": ROBLOX[m]})
    print("TOTAL", name, sum(count.values()), count)
    return pieces


def place(name, folder, at=(0, 0, 0), yaw=0.0):
    obs = list(build(name, folder).values())
    for ob in obs:
        ob.location, ob.rotation_euler = at, (0, 0, math.radians(yaw))
    return obs


def build_far(name, folder):
    ob = FAR[name]()
    ob.name = name + "_far"
    k.export(ob, folder / f"{name}_far.json", {"material": "SmoothPlastic"})
    return ob


def wanted(args, shots):
    return [a[7:] for a in args if a.startswith("--shot=")] or list(shots)


def lighthouse_scene(folder, args):
    place("lighthouse", folder)
    place("lighthouse_lens", folder, CAGE)
    water(-1)
    shore(36, -0.3, -4)
    t.studio()
    t.dummy((0, -13, TERRACE))
    t.dummy((-4, -7.0, WATCH))
    t.dummy((12.5, -19, QUAY))
    shots = {
        "far": ((-60, -250, -4), (0, 0, 40), 62, (900, 900)),
        "side": ((230, -110, 6), (0, 0, 40), 62, (900, 900)),
        "front": ((-34, -84, 4), (2, 0, 41), 24, (900, 1100)),
        "quay": ((20, -44, 6), (5, 0, 24), 22, (1000, 1000)),
        "terrace": ((-10, -46, 50), (0, 0, 46), 26, (1100, 850)),
        "head": ((-34, -32, 72), (-2, -2, 70), 28, (1000, 900)),
        "back": ((34, 66, 14), (2, 0, 38), 24, (900, 1100)),
        "deck": ((-16, -2, 68), (2, -6, 66), 20, (1100, 800)),
    }
    for n in wanted(args, shots):
        shoot(folder / f"lighthouse_{n}", *shots[n])
    if "--quick" not in args:
        shoot(folder / "lighthouse_black", *shots["far"][:3], (700, 700), "black")
        shoot(folder / "lighthouse_blackside", *shots["side"][:3], (700, 700), "black")
        shoot(folder / "lighthouse_clay", *shots["front"], "clay")
        for ob in list(bpy.data.objects):
            if ob.name.startswith("lighthouse"):
                bpy.data.objects.remove(ob)
        build_far("lighthouse", folder)
        shoot(folder / "lighthouse_lod", *shots["far"][:3], (700, 700))
        shoot(folder / "lighthouse_lodside", *shots["side"][:3], (700, 700))


def rock_scene(folder, args):
    place("sea_arch", folder)
    place("sea_stack_a", folder, (-32, 10, 0), 20)
    place("sea_stack_b", folder, (34, 4, 0))
    place("boat", None, (1.5, -2, LAKE), 12)
    water(LAKE)
    shore(70, 0, -3)
    t.studio()
    t.dummy((-32.4, 10, STACK_A))
    t.dummy((35.2, 4, STACK_B))
    t.dummy((1.4, 0, LAKE + 0.5))
    shots = {
        "arch": ((-14, -52, 8), (0, 0, 15), 26, (1100, 850)), "archback": ((24, 48, 12), (0, 0, 16), 26, (1100, 850)), "archnear": ((4, -22, 6), (-2, 0, 20), 20, (1000, 900)),
        "stacks": ((0, -62, 10), (0, 4, 15), 20, (1300, 750)), "stack_a": ((-40, -26, 8), (-32, 10, 15), 30, (800, 1000)), "stack_b": ((26, -34, 8), (34.5, 4, 11), 32, (900, 900)), "rockfar": ((-40, -250, 4), (0, 0, 14), 62, (1000, 600)),
    }
    for n in wanted(args, shots):
        shoot(folder / n, *shots[n])
    if "--quick" not in args:
        shoot(folder / "rock_black", *shots["rockfar"][:3], (1000, 600), "black")
        for ob in list(bpy.data.objects):
            if ob.name.startswith("sea_"):
                bpy.data.objects.remove(ob)
        build_far("sea_arch", folder)
        build_far("sea_stack_a", folder).location = (-32, 10, 0)
        shoot(folder / "rock_lod", *shots["rockfar"])


def village_scene(folder, args):
    place("stilt_house", folder)
    straight = place("boardwalk_straight", folder, (-4, -9.5, 0), 90)
    t.copies(straight, (8, -9.5, 0), 270)
    place("boardwalk_bend", folder, (17.3, -10.5, 0), 255)
    place("boardwalk_end", folder, (-14.5, -9.5, 0), 270)
    place("net_rack", folder, (26, 8, -1.2), 20)
    place("boat", folder, (-3, -19, -1.6), 70)
    water(-1.6)
    shore(60, -4.1, -6)
    t.studio()
    t.dummy((1.6, -4.6, 0))
    t.dummy((-15, -9.5, 0))
    shots = {
        "village": ((-22, -36, 8), (1, -3, 3.5), 26, (1300, 850)), "house": ((9, -24, 5.5), (-0.5, 0, 5.2), 26, (1100, 900)), "houseback": ((-20, 20, 8), (0, 0, 5), 28, (1100, 850)),
        "houseinside": ((-1.5, -8.5, 5.2), (0.6, 4, 3.6), 20, (1100, 850)), "walk": ((-2, -18, 5), (2, -9, 0), 24, (1100, 750)), "end": ((-25, -18, 4.5), (-14, -9, 1.5), 28, (1000, 750)), "boat": ((-10, -28, 3.4), (-4, -19, -0.6), 30, (1100, 750)), "rack": ((22, -4, 4), (26, 8, 2), 30, (1000, 750)),
        "bend": ((22, -24, 5), (17, -10, 1), 28, (1000, 750)),
    }
    for n in wanted(args, shots):
        shoot(folder / n, *shots[n])


def bridge_scene(folder, args):
    seg = place("bridge_long", folder, (0, 0, 14))
    p, yaw = V((0, -60, 7)), 24.0
    at = []
    for i in range(10):  # a gentle curve that climbs
        d = V((-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0))
        at.append((p + d * 6, yaw, p.copy()))
        p = p + d * 12 + UP * 0.74
        yaw -= 5.3
    for m, y, _ in at:
        for ob in seg:
            new = bpy.data.objects.new("c" + ob.name, ob.data)
            bpy.context.collection.objects.link(new)
            new.location, new.rotation_euler = m + UP * 0.37, (math.radians(3.5), 0, math.radians(y))
    for ob in seg:
        ob.location.z = -900
    pyl = place("bridge_long_pylon", folder, (0, 0, -900))
    far_at = [(at[i][2], at[i][1] + 2.6) for i in (1, 4, 7)]
    for q, y in far_at:
        t.copies(pyl, q, y)
    place("bridge_wood", folder, (40, -60, 0.9), 60)
    place("lily_pad_a", folder, (-26, -50, 0), 20)
    place("lily_pad_b", folder, (-19, -54, 0))
    place("water_plant", folder, (-31, -44, 0))
    t.copies([ob for ob in bpy.data.objects if ob.name.startswith("water_plant")], (-17, -47, 0), 130)
    water(0)
    shore(20, 0.7, -3).location = (48, -46, 0)
    shore(15, 0.7, -3).location = (30, -74, 0)
    t.studio()
    a, b = at[2][0], at[0][0]
    t.dummy(at[2][0] + UP * 0.3)
    t.dummy((40, -60, 2.6))
    t.dummy((-26, -50, 0.3))
    shots = {
        "bridge": ((-50, -110, 9), (-2, -10, 8), 28, (1300, 750)), "bridgewalk": (at[0][0] + V((1.6, -7, 5.2)), at[4][0] + UP * 3, 22, (1100, 850)), "bridgeunder": ((-34, -58, 3), (-2, -28, 8), 24, (1100, 850)),
        "wood": ((52, -84, 5.5), (40, -60, 1.5), 32, (1100, 750)), "woodnear": ((31, -69, 6.5), (42, -58, 2), 24, (1000, 750)), "lily": ((-21, -65, 5.0), (-23.5, -50, 0.8), 30, (1100, 750)), "plant": ((-32, -57, 4), (-31, -44, 3), 34, (800, 800)),
    }
    for n in wanted(args, shots):
        shoot(folder / n, *shots[n])
    if "--quick" not in args:
        build_far("bridge_long_pylon", folder).location = (60, 0, 20)
        shoot(folder / "bridge_lod", (40, -90, 12), (60, 0, 5), 40, (700, 900))


def count_scene(folder, args):
    for name in BUILD:
        if any(a[7:] in name for a in args if a.startswith("--only=")) or not any(a.startswith("--only=") for a in args):
            try:
                build(name)
            except Exception as error:
                import traceback
                traceback.print_exc()
    for name in FAR:
        ob = FAR[name]()
        ob.data.calc_loop_triangles()
        print("FAR", name, len(ob.data.loop_triangles))


def shore_scene(folder, args):
    """Every piece of the seam once on a beach, then how they stand together."""
    place("shore_pebbles", folder, (-14, 0, 0))
    place("shore_mud", folder, (0, 0, 0))
    place("shore_reeds", folder, (11, -1.5, 0))
    place("shore_ledge", folder, (26, 0.5, 0))
    place("driftwood_a", folder, (-13, 5.5, 0.4), 14)
    place("driftwood_b", folder, (4, 5.5, 0.4), -20)
    place("dock_gear", folder, (13, 7, 0.9), 20)
    place("water_plant", folder, (4.5, -4.5, 0), 40)
    place("lily_pad_b", folder, (16, -7.5, 0), 200)
    place("lily_pad_a", folder, (8, -11, 0), 30)
    water(0)
    ground = bank(90, 60, 0.9, 3.0, (k.rgb(92, 88, 78), k.rgb(104, 112, 84)), 30, 24)
    ground.location = (4, 31, 0.1)
    ground.name = "Shore"
    t.studio()
    t.dummy((-5, 8, 0.7))
    shots = {
        "shore": ((2, -27, 8), (4, 2, 0.5), 22, (1500, 750)), "shore_left": ((-13, -13, 4.5), (-10, 2, 0.5), 24, (1100, 750)), "shore_mid": ((4, -12, 4), (6, 2, 1), 24, (1100, 750)), "shore_right": ((25, -14, 4.5), (22, 2, 1), 24, (1100, 750)),
    }
    for n in wanted(args, shots):
        shoot(folder / n, *shots[n])


# ---------------------------------------------------------------- anchors and collision for world/anchors/lake.json

def solid(at, size, turn=None, walk=False):
    """Box from Blender middle, size and rotation matrix. turn = degrees for CFrame.fromOrientation, as world/Place.luau reads it."""
    m = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    q = m @ (turn or Matrix.Identity(3)) @ m.transposed()
    angles = (math.asin(max(min(-q[1][2], 1), -1)), math.atan2(q[0][2], q[2][2]), math.atan2(q[1][0], q[1][1]))
    return {"at": [round(-at[0], 2) + 0.0, round(at[2], 2) + 0.0, round(at[1], 2) + 0.0], "size": [round(size[0], 2), round(size[2], 2), round(size[1], 2)], "turn": [round(math.degrees(a), 2) + 0.0 for a in angles], "walk": walk}


t.solid = solid  # ramp_box, rail_box and trunk_box of that module build on it (only in this process)


def turned(a):
    return Matrix.Rotation(math.radians(a), 3, "Z")


def sp(p, way=None):
    """Named point; `way` = where its front looks (Blender direction)."""
    out = {"at": [round(-p[0], 2) + 0.0, round(p[2], 2) + 0.0, round(p[1], 2) + 0.0]}
    if way is not None:
        out["yaw"] = round(math.degrees(math.atan2(way[0], -way[1])), 1) + 0.0
    return out


def facts_lighthouse():
    low = lambda a, r=16.0: around(r, a, table_at(TURNS, a))
    high = lambda a, r=10.3: around(r, a, table_at(HIGH, a), MID)
    boxes = []
    c = V((14.4, -23.0, 0)).lerp(V((10.0, -12.0, 0)), 0.5)
    boxes.append(solid((c.x, c.y, QUAY - 1.5), (8.5, 15, 3.0), turned(math.degrees(math.atan2(4.4, 11.0))), True))
    marks = [-51, -23, 5, 21, 42.5, 64, 85.5, 107, 123, 144.3, 165.5, 187, 208.5]
    for a, b in zip(marks, marks[1:]):
        p, q = low(a), low(b)
        way = (q - p).normalized() * 0.35
        boxes.append(t.ramp_box(p - way, q + way, 6.4))
    for a, b in ((21, 42.5), (42.5, 64), (64, 85.5), (85.5, 107), (107, 123), (123, 144.3), (144.3, 165.5), (165.5, 187), (187, 207)):
        boxes.append(t.rail_box(low(a, 18.9), low(b, 18.9), 3.8))
    boxes += [solid((-0.6, -9.4, TERRACE - 0.5), (28.6, 11.4, 1.0), walk=True), solid((-14.4, -9.6, TERRACE - 0.52), (6.2, 7.6, 1.0), walk=True), solid((9.6, -5.6, TERRACE - 0.51), (9.6, 5.4, 1.0), walk=True)]
    z = TERRACE
    for p, q in (((-17.2, -9.4), (-15.4, -13.4)), ((-15.4, -13.4), (-9.5, -16.8)), ((-9.5, -16.8), (-4.6, -15.0)), ((4.6, -15.0), (10.5, -14.1)), ((10.5, -14.1), (14.0, -9.5)), ((14.0, -9.5), (14.4, -4.2))):
        boxes.append(t.rail_box((*p, z), (*q, z), 3.8))
    marks = [-21, 9.5, 39.5, 69.5, 99.5, 129.5, 160.5]
    for a, b in zip(marks, marks[1:]):
        p, q = high(a), high(b)
        way = (q - p).normalized() * 0.3
        boxes += [t.ramp_box(p - way, q + way, 6.0), t.rail_box(high(a, 13.3), high(b, 13.3), 3.8)]
    z = WATCH
    boxes += [solid((DECK[0], DECK[1] - 2.2, z - 0.5), (19.5, 16.5, 1.0), walk=True), solid((DECK[0] - 9.6, DECK[1] + 2.2, z - 0.52), (8.4, 6.2, 1.0), walk=True)]
    rim = [around(10.7, a, z, DECK) for a in (184, 216, 248, 280, 312, 344, 377)]
    boxes += [t.rail_box(p, q, 3.8) for p, q in zip(rim, rim[1:])]
    hx, hy = DECK[0] + 0.2, DECK[1] + 0.5
    boxes += [solid((hx, hy + 1.4, z + 3.6), (6.0, 3.2, 7.2))]
    # the rock: needle, shoulder, skirt
    boxes += [t.trunk_box((*lean(40), 40), (*lean(61), 61), 8.6), t.trunk_box((*lean(-3), -3), (*lean(40), 40), 15.5)]
    for a, r, wide, top in ((232, 14.0, 11, 21), (262, 14.0, 11, 22), (292, 12.6, 9, 24), (220, 19, 9, 7), (250, 19.4, 10, 6.5), (280, 19, 9, 6)):
        p = around(r, a, top / 2 - 1.5)
        boxes.append(solid(p, (wide, 5.0, top + 3), turned(a + 90)))
    boxes.append(t.trunk_box((25.5, 6.4, -1), (23.0, 5.8, 24), 4.4))
    anchors = {
        "bridge": sp((0, -15.1, TERRACE), (0, -1)), "launcher_PC01": sp((2, -12, TERRACE), (0, 1)), "zip_ZB01_arrival": sp((-4, -12.5, TERRACE), (0, 1)), "quay": sp((14.0, -23.0, QUAY), (0.4, -1)),
        "stair_foot": sp((*around(16, -50).xy, QUAY)), "landing_back": sp((*around(16, 115).xy, TURNS[3][1]), (*around(1, 115).xy,)), "terrace": sp((0, -9.5, TERRACE), (0, -1)), "tanks": sp((8.6, -10.4, TERRACE), (1, 0.4)),
        "bench": sp((-8.0, -8.6, TERRACE), (0.4, 1)), "hatch": sp((CAGE.x, CAGE.y, TERRACE)), "stair_2_foot": sp(high(-20)), "watch": sp((DECK[0], DECK[1] - 7.5, WATCH), (-0.4, -1)), "hut_door": sp((DECK[0] - 0.6, DECK[1] - 3.2, WATCH), (-0.2, -1)),
        "lens": sp(CAGE), "crook_foot": sp((25.5, 6.4, 2.7)), "sounding_line": sp((CAGE.x, CAGE.y, -1.0)),
        "lamp_gate_left": sp((-4.5, -15.3, TERRACE + 7.0)), "lamp_gate_right": sp((4.2, -15.3, TERRACE + 7.2)), "lamp_bench": sp((-10.0, -8.6, TERRACE + 7.2)), "lamp_landing": sp(around(18.2, 115, TURNS[3][1] + 5.1)), "lamp_quay": sp((8.5, -19.6, QUAY + 6.7)),
        "lamp_hut": sp((hx, hy - 1.0, WATCH + 4.4)), "lamp_lens": sp(CAGE),
    }
    return anchors, boxes, "Origin = foot of the rock, 1 over the water. yaw 90 at (245, -25, -6): the gate (front) then looks west to the bridge. lighthouse_lens stands on `lens` and turns about its up axis, 6 to 8 degrees a second."


def facts_arch():
    sea_arch()
    boxes = [t.trunk_box((-14.4, 0, -2), (-12.4, 0, 9), 12.0), t.trunk_box((-12.4, 0, 9), (-11.6, 0, 27), 11.4), solid((-9.6, 0, 30.5), (9.0, 7.6, 8.0)), t.trunk_box((15.0, 0, -2), (13.0, 0, 11), 8.0), t.trunk_box((13.0, 0, 11), (13.2, 0, 24), 8.6),
             solid((1.6, 0.6, 27.0), (16.0, 6.4, 6.6), None, True), solid((12.2, 0, 26.6), (10.5, 7.4, 5.0), None, True)]
    anchors = {"nest_%d" % (i + 1): sp(p) for i, p in enumerate(sea_arch.nests)}
    anchors.update({"passage": sp((1.4, 0, LAKE), (0, -1)), "top": sp((1.0, 0.6, 30.6))})
    return anchors, boxes, "Origin on the lake bed, water line 2.5 above it. The passage is 17 wide on the water and 20 high."


def facts_stack_a():
    return {"top": sp((-0.5, 0, STACK_A))}, [t.trunk_box((0, 0, -2), (0.9, 0, 14), 7.4), t.trunk_box((0.9, 0, 14), (-0.4, 0, 28.5), 7.0), solid((-0.5, 0, 29.0), (6.6, 6.4, 2.0), None, True), solid((-4.0, -1.0, 7.0), (5.6, 5.6, 18.2), None, True), solid((4.4, 1.2, 3.1), (5.0, 5.2, 10.4), None, True), solid((0.6, -4.2, 1.5), (4.8, 4.2, 7.2), None, True)], "Origin on the lake bed, water line 2.5 above it. Top 30."


def facts_stack_b():
    return {"top": sp((1.2, 0, STACK_B)), "launcher_LP02": sp((1.2, 0, STACK_B))}, [solid((1.0, 0, 10.0), (8.6, 8.0, 25.0), None, True), solid((0.3, 0, 5.5), (13.0, 12.0, 15.0), turned(18)), solid((0, 0, 1.0), (18.0, 17.0, 7.0), turned(40))], "Origin on the lake bed, water line 2.5 above it. Top 22.5 = 20 over the water."


def facts_house():
    boxes = [solid((0, 0.1, -0.5), (14.2, 12.4, 1.0), walk=True), solid((0, 5.4, 3.5), (11.6, 0.6, 7.0)), solid((5.8, 2.0, 3.3), (0.6, 6.4, 6.6)), solid((-5.8, 2.9, 3.3), (0.6, 4.6, 6.6)), solid((-5.4, -4.4, 3.5), (0.9, 0.9, 7.0)), solid((5.5, -4.3, 3.5), (0.9, 0.9, 7.0)),
             solid((3.9, 3.0, 0.8), (2.8, 3.9, 1.6)), solid((-3.9, 4.0, 1.0), (2.8, 1.9, 2.0)), solid((-0.4, 3.6, 0.8), (2.2, 2.0, 1.6)), solid((0, 0.6, 9.4), (13.0, 8.4, 4.0), None, True)]
    return {"door": sp((0, -5.9, 0), (0, -1)), "inside": sp((0.4, -1.2, 0), (0, -1)), "bunk": sp((3.9, 3.0, 1.6), (0, -1)), "chest": sp((-3.9, 3.0, 0), (0, -1)), "stove": sp((-0.4, 2.0, 0), (0, 1)), "net": sp((-6.6, -1.5, 0), (-1, 0)), "lamp_porch": sp((5.6, -5.3, 5.6)), "lamp_inside": sp((0.4, -1.6, 8.9)), "glow_stove": sp((-0.4, 3.6, 0.5)), "smoke": sp((0.4, 0.6, 12.2))}, boxes, "Origin in the middle of the floor top, level with the boardwalk (y -24.4); the porch edge (front) touches the boardwalk. Piles end 9 below."


def facts_small():
    deck = lambda x, y: solid((0, 0, -0.4), (x, y, 0.8), walk=True)
    bend = [solid(bend_at(BEND_R, a, -0.4), (7.0, 3.78, 0.8), turned(-a), True) for a in (-10, 0, 10)]
    end = lambda a: (bend_at(BEND_R, a), bend_at(1, a + 90) - bend_at(0, 0))
    arch = [-10, -5, 0, 5, 10]
    wood = [t.ramp_box((0, a, arch_z(a)), (0, b, arch_z(b)), 7.0) for a, b in zip(arch, arch[1:])] + [t.rail_box((s * 3.6, a, arch_z(a)), (s * 3.6, b, arch_z(b)), 2.8) for s in (-1, 1) for a, b in ((-10, 0), (0, 10))]
    legs = []
    for s in (-1, 1):
        at_ = lambda z: V((s * float(np.interp(z, [PYLON_DEEP, -20, 0, 12.5], [9.6, 7.0, 4.95, 3.5])), 0, z))
        legs += [t.trunk_box(at_(0), at_(11.5), 1.3), t.trunk_box(at_(PYLON_DEEP), at_(0), 2.0)]
    way = lambda a: V((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))  # along the bend, +Y for a = 0
    return {
        "boardwalk_straight": ({"end_1": sp((0, -6, 0), (0, -1)), "end_2": sp((0, 6, 0), (0, 1))}, [deck(7, 12)], "12 long, origin in the middle of the deck top. Rope and posts stand on one side only."),
        "boardwalk_bend": ({"end_1": sp(bend_at(BEND_R, -15), -way(-15)), "end_2": sp(bend_at(BEND_R, 15), way(15)), "lamp": sp((-2.4, 3.9, 7.2))}, bend, "Turns by 30 degrees on a radius of 14; the chord from end_1 to end_2 is 7.25 long and runs along the depth axis."),
        "boardwalk_end": ({"back": sp((0, 4.5, 0), (0, 1)), "ladder": sp((-1.4, -5.2, 0), (0, -1)), "ladder_foot": sp((-1.4, -5.3, -4.6)), "mooring": sp((5.7, -4.6, 1.2), (0, -1)), "lamp": sp((4.2, 3.0, 7.4))}, [solid((0, 0, -0.4), (11.2, 9.2, 0.8), walk=True), solid((5.75, 3.6, 3), (0.8, 0.8, 6.0))], "Landing, ladder to the water at the front. Put a TrussPart 2 x 8 x 2 on ladder_foot."),
        "net_rack": ({"work": sp((1.0, -3.2, 0), (0, 1))}, [solid((-4.3, 0, 3.0), (1.0, 3.6, 6.0)), solid((4.2, 0, 3.0), (1.0, 3.6, 6.0)), solid((-0.5, -0.5, 3.4), (7.4, 1.4, 5.0))], None),
        "boat": ({"seat": sp((0, 1.9, 0.75), (0, -1)), "seat_front": sp((0, -1.9, 0.75), (0, -1)), "lamp": sp((-0.1, -6.4, 3.6)), "rope": sp((0, -6.4, 1.6))}, [solid((0, 0, 0.1), (2.5, 11.4, 1.0), None, True), solid((-5.0, -0.2, 0.05), (0.8, 8.4, 0.7))], "Origin on the water line, bow = front, outrigger on the right hand of somebody who looks forward from the seat in Roblox axes."),
        "bridge_long": ({"end_1": sp((0, -6, 0), (0, -1)), "end_2": sp((0, 6, 0), (0, 1))}, [deck(8, 12.2), t.rail_box((-3.95, -6, 0), (-3.95, 6, 0), 3.8), t.rail_box((3.95, -6, 0), (3.95, 6, 0), 3.8)], "12 long, origin in the middle of the deck top, a plank covers the joint at the front end."),
        "bridge_long_pylon": ({"deck": sp((0, 0, 0)), "lamp": sp((-2.0, 0, 8.7))}, legs, "Origin on the deck top at a joint. Legs reach 52 below. Stands upright, turned with the bridge, never pitched."),
        "bridge_wood": ({"end_1": sp((0, -10, 0), (0, -1)), "end_2": sp((0, 10, 0), (0, 1)), "middle": sp((0, 0, 1.7)), "lamp": sp((2.1, -9.6, 6.9))}, wood, "20 long, both ends at y 0, middle 1.7 higher."),
        "lily_pad_a": ({"top": sp((0, 0, 0.3))}, [solid((0, 0, 0.0), (6.6, 6.6, 0.6), None, True), solid((0, 0, 0.0), (6.6, 6.6, 0.58), turned(45), True)], "Origin on the water line."),
        "lily_pad_b": ({"top": sp((0, 0, 0.3)), "glow": sp((2.3, 2.0, 2.2))}, [solid((0, 0, 0.0), (3.8, 3.8, 0.6), None, True)], "Origin on the water line."),
        "water_plant": ({"glow": sp((1.0, 0.2, 5.6))}, [], "Origin on the water line, for water 1 to 2.5 deep."),
        "dock_gear": ({}, [solid((-1.6, 0.8, 0.7), (1.8, 3.2, 1.4), turned(20)), solid((1.5, 0.5, 0.7), (2.4, 2.4, 1.4)), solid((0.2, -1.5, 0.7), (1.2, 1.2, 1.4))], None),
        "shore_pebbles": ({}, [], "Seam of the water: origin on the water line, back (+Z) = land, long side along X, 12 long."),
        "shore_mud": ({}, [], "Seam of the water, 11 long, like shore_pebbles."),
        "shore_reeds": ({}, [], "Belt 8 long, stands in water up to 1.5 deep."),
        "shore_ledge": ({}, [solid((-3.6, 1.6, 0.0), (4.8, 3.6, 2.0), turned(-8), True), solid((0.8, 1.9, 0.3), (4.2, 3.4, 2.2), turned(4), True), solid((4.6, 1.6, -0.1), (3.6, 2.8, 1.6), turned(-6), True)], "Foot of a cliff that drops straight into the water, 14 long, back (+Z) against the wall."),
        "driftwood_a": ({}, [t.trunk_box((-5.2, 0.5, 0.35), (4.6, -0.35, 1.0), 1.3)], "Origin on the ground."),
        "driftwood_b": ({}, [solid((0, 0, 0.45), (5.0, 2.0, 0.9), turned(-8))], "Origin on the ground."),
        "lighthouse_lens": ({}, [], "Turns about its origin, belongs on the anchor `lens` of lighthouse."),
    }


def facts_scene(folder, args):
    """Exports every piece and every far mesh into OUT_DIR and writes world/anchors/lake.json from what really came out."""
    table = {"lighthouse": facts_lighthouse, "sea_arch": facts_arch, "sea_stack_a": facts_stack_a, "sea_stack_b": facts_stack_b, "stilt_house": facts_house}
    small, out = facts_small(), {}
    for name, (_, materials) in BUILD.items():
        k.reset()
        pieces = build(name, folder)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        size = [round(max(p[i] for p in points) - min(p[i] for p in points), 1) for i in (0, 2, 1)]
        if name in FAR:
            build_far(name, folder)
        anchors, boxes, note = table[name]() if name in table else small[name]
        triangles = {m: len(pieces[m].data.loop_triangles) for m in materials if m in pieces}
        entry = {"size": size, "triangles": triangles, "materials": {m: ROBLOX[m] for m in triangles}, "far": name in FAR, "anchors": anchors, "colliders": boxes}
        if note:
            entry["note"] = note
        out[name] = entry
        print("FACTS", name, sum(triangles.values()), "boxes", len(boxes), "size", size)
    text = json.dumps(out, indent=1)
    import re
    text = re.sub(r"\[\s+([-\d.,\s]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", text)
    (Path(__file__).parents[2] / "world" / "anchors" / "lake.json").write_text(text + "\n", encoding="utf8")


def collider_scene(folder, args):
    """The boxes alone beside the model, and a probe: how far is the box top from the visible floor?"""
    data = json.loads((Path(__file__).parents[2] / "world" / "anchors" / "lake.json").read_text(encoding="utf8"))
    m = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    def boxes(name, at):
        made = []
        for b in data[name]["colliders"]:
            rx, ry, rz = (math.radians(a) for a in b["turn"])
            turn = Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z")
            q = m.transposed() @ turn @ m
            ob = o.box((0, 0, 0), (b["size"][0], b["size"][2], b["size"][1]), C["teal"] if b["walk"] else C["rust"], bevel=0)
            ob.data.transform(q.to_4x4())
            ob.data.transform(Matrix.Translation(m.transposed() @ V(b["at"]) + V(at)))
            k._paint(ob, [C["teal"] if b["walk"] else C["rust"]] * 8)
            ob.name = "Box"
            made.append(ob)
        return made
    for name in data:
        k.reset()
        pieces = build(name)
        made = boxes(name, (0, 0, 0))
        if not made:
            continue
        floor = tree_of(k.keep([p for n, p in pieces.items() if n not in (LEAVES, GLOW, GLASS)] or list(pieces.values()), "All"))
        walk = [(ob, tree_of(ob)) for ob, b in zip(made, data[name]["colliders"]) if b["walk"]]
        gaps, rng = [], random.Random(1)
        for ob, tree in walk:
            for f in ob.data.polygons:
                if f.normal.z > 0.6:
                    a, b_, c, d = (ob.data.vertices[i].co for i in f.vertices)
                    for _ in range(30):
                        u, v = rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)
                        p = a.lerp(b_, u).lerp(d.lerp(c, u), v)
                        hit = floor.ray_cast(p + UP * 1.6, V((0, 0, -1)), 6)[0]
                        gaps.append((p.z - hit.z) if hit else None)
        seen = sorted(g for g in gaps if g is not None)
        if seen:
            print("PROBE", name, "median %.2f low %.2f high %.2f, no floor %d of %d" % (seen[len(seen) // 2], seen[len(seen) // 20], seen[-len(seen) // 20 - 1], gaps.count(None), len(gaps)))
        for p, a in data[name]["anchors"].items():
            if p.startswith(("lamp", "glow", "lens", "zip", "sound", "smoke", "nest", "rope", "ladder_foot", "crook", "seat", "mooring")):
                continue
            q = m.transposed() @ V(a["at"])
            hits = [h for h in (tree.ray_cast(q + UP * 1.5, V((0, 0, -1)), 4)[0] for _, tree in walk) if h]
            print("ANCHOR", name, p, "over box %.2f" % (q.z - max(h.z for h in hits)) if hits else "no box below")
    for name, eye, goal, lens, size in (("lighthouse", (-40, -84, 30), (0, 0, 34), 26, (900, 1100)), ("lighthouse", (60, 60, 50), (0, 0, 38), 26, (900, 1100)), ("stilt_house", (-16, -24, 12), (0, 0, 4), 30, (900, 700)), ("sea_arch", (-20, -60, 20), (0, 0, 16), 30, (900, 700))):
        k.reset()
        boxes(name, (0, 0, 0))
        t.studio()
        shoot(folder / f"box_{name}{'_back' if eye[1] > 0 else ''}", eye, goal, lens, size)


def quarter_scene(folder, args):
    """All pieces on their places (rows.json) on the measured ground (ground.txt beside the folder), seen with the eyes of somebody who arrives."""
    import sys
    sys.path.insert(0, str(Path(__file__).parents[1]))
    import ground_at
    grid = ground_at.load(str(folder.parent / "ground.txt"))
    xs, zs = range(60, 322, 3), range(-180, 142, 3)
    index, verts, paints = {}, [], []
    high = lambda x, z: (grid.get((x, z)) or (None,))[0]
    for x in xs:
        for z in zs:
            h = high(x, z)
            if h is None:
                continue
            near_ = [high(x + a, z + b) for a, b in ((3, 0), (-3, 0), (0, 3), (0, -3))]
            slope = max(abs(h - (n if n is not None else h)) for n in near_) / 3
            index[(x, z)] = len(verts)
            verts.append(V((-x, z, h)))
            rock = min(max((slope - 0.75) / 0.5, 0), 1)
            flat_ = k.rgb(120, 126, 78) if h > -21 else mix(k.rgb(150, 138, 112), k.rgb(70, 84, 86), min(max((-26 - h) / 5, 0), 1))
            paints.append(mix(flat_, k.rgb(70, 76, 84), rock))
    faces = []
    for x in xs[:-1]:
        for z in zs[:-1]:
            c = [(x, z), (x + 3, z), (x + 3, z + 3), (x, z + 3)]
            if all(q in index for q in c):
                faces.append([index[q] for q in c])
    make(verts, faces, C["bark"], paints, face_out=UP, name="Ground")
    m = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    first = {}
    for row in json.loads((folder / "rows.json").read_text()):
        name = row["model"]
        if name not in first:
            first[name] = list(build(name).values())
            for ob in first[name]:
                ob.hide_render = True
        turn = Matrix.Rotation(math.radians(row["yaw"]), 3, "Y") @ Matrix.Rotation(math.radians(row["pitch"]), 3, "X")
        q = m.transposed() @ turn @ m
        at = m.transposed() @ V((row["x"], row["y"], row["z"]))
        for ob in first[name]:
            new = bpy.data.objects.new("c" + ob.name, ob.data)
            bpy.context.collection.objects.link(new)
            new.matrix_world = Matrix.Translation(at) @ q.to_4x4() @ Matrix.Scale(row["scale"], 4)
    water(-26)
    t.studio()
    eye = lambda x, y, z: (-x, z, y)
    for p in ((136, 5.5, -4.3), (143, -24.4, -36), (206, -24.4, 40.6), (233, 14.4, -7), (168, -6, -62), (222, -24, 9)):
        t.dummy(eye(*p))
    shots = {
        "q_arrive": ((99, 9.5, -2), (245, 20, -6), 24), "q_bridge": ((150, 15, -4.6), (245, 24, -6), 24), "q_walk": ((146, -18, -68), (147, -20, -20), 24), "q_house": ((140.5, -18.5, -40), (152, -19, -18), 22),
        "q_arch": ((196, -18.5, 36), (217, -14, 58), 20), "q_beach": ((232, -18.5, 31), (232, -6, -6), 20), "q_north": ((182, -17, -112), (190, -16, 0), 22), "q_over": ((120, 60, 120), (212, -20, -12), 26),
        "q_over2": ((300, 70, -130), (205, -24, -10), 26), "q_outflow": ((270, 8, 36), (292, 2, 18), 24), "q_shore": ((226, -20, -40), (213, -25, -20), 24), "q_boat": ((196, -22, 20), (235, 10, -2), 22), "q_bay": ((268, -19, -50), (250, -26, -72), 24),
    }
    for n in wanted(args, shots):
        a, b, lens = shots[n]
        shoot(folder / n, eye(*a), eye(*b), lens, (1280, 800))


SCENES = {"quarter": quarter_scene, "facts": facts_scene, "colliders": collider_scene, "shore": shore_scene, "count": count_scene, "lighthouse": lighthouse_scene, "rocks": rock_scene, "village": village_scene, "bridges": bridge_scene}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in [a for a in arguments[1:] if a[0] != "-"] or [n for n in SCENES if n not in ("quarter", "count", "facts", "colliders")]:
        k.reset()
        SCENES[name](folder, arguments)
