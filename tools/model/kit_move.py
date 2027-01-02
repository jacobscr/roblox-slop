"""blender -b --factory-startup --python tools/model/kit_move.py -- OUT_DIR [models] [--nopics] [--count]

Everything that travels, and the small things one picks up: station tram (engine, car), survey balloon, reed boat, track cart,
service bot, star shard, golden capsule, glowing moss. They replace the egg-shaped parts in TrafficController and ShardController
and keep their origins, seats and riders. Researchers' things speak the language of glider.py, the reed boat is made by the locals.

Blender front is -Y, up is +Z; Roblox = (-x, z, y). One mesh per Roblox material: <model>_<material>.json.
POINTS holds the places the game needs (Blender space here, printed in Roblox space).
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Vector, noise

import capsule2
import glider as g
import kit as k
import outpost as o
from outpost import C, FABRIC, GLOW, METAL, STONE, TAU, WOOD, beam, bolts, box, cloth, flat, hang, lathe, make, mat, mix, panel, put, recolor, rgb, rod, tint, tube, warp, worn

LEAVES, GLASS = "leaves", "glass"
ROBLOX = {**o.ROBLOX, LEAVES: "SmoothPlastic", GLASS: "Glass"}
OWN = {"star_shard_stone": "SmoothPlastic"}  # Slate would put a rock grain on the crystal
CREAM, STEEL, DARK, PAINT, SOOT, LAMP = C["metal"], C["steel"], C["metal_dark"], C["paint"], C["soot"], C["lamp"]
GUN = mix(DARK, STEEL, 0.35)
OLIVE = mix(C["olive"], GUN, 0.35)
PAD = mix(C["canvas"], C["bark"], 0.35)
STRAP = C["bark_dark"]
BRASS, BRASS_DARK = rgb(188, 130, 48), rgb(104, 68, 34)
REED = (rgb(112, 92, 56), rgb(164, 140, 86), rgb(196, 172, 112))
MOSS = (rgb(50, 70, 44), rgb(82, 108, 58), rgb(122, 136, 72))
UP = Vector((0, 0, 1))


# ---------------------------------------------------------------- shared pieces

def core(rows, color=SOOT):
    """Closed dark body under the plates of a hull (sections as in glider.HULL, which is set here as well)."""
    g.HULL = rows
    verts, faces = [], []
    for row in rows:
        verts += [Vector((p.x * 0.97, p.y, p.z - 0.04)) for p in g.section(row[0])]
    for j in range(len(rows) - 1):
        faces += [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for i in range(8)]
    last = (len(rows) - 1) * 8
    return make(verts, faces + [tuple(range(8)), tuple(range(last, last + 8))], color)


def end_plate(y, way, color, rim=0.12):
    """Closes a hull at its first or last section."""
    return panel([Vector((p.x, y, p.z)) for p in g.section(y)], color, 0.1, 0.02, 0.04, rim, out=(0, way, 0))


def wheel(at, r, w, side, sides=10, hub=STEEL):
    """Solid tyre on a dished rim, the good side looks out (side = -1 or 1)."""
    t = C["rubber"]
    rows = [(0, -w / 2), (r, -w / 2), (r, w / 2 - 0.07), (r * 0.66, w / 2), (r * 0.56, w / 2 - 0.1), (0, w / 2 - 0.02)]
    return put(lathe(rows, t, sides, [SOOT, t, worn(t), hub, DARK, worn(hub)]), at, roll=90 * side)


def vent(slats=3):
    """Air vent looking to -Y, 0.9 wide and 0.66 high."""
    return [box((0, 0, 0), (0.94, 0.12, 0.7), SOOT, bevel=0)] + [box((0, -0.06, -0.33 + (i + 0.5) * 0.66 / slats), (0.94, 0.06, 0.5 / slats), GUN, (-30, 0, 0), bevel=0) for i in range(slats)]


def finish(parts, **how):
    """outpost.done without points that belong to no face: they would spoil the box Studio computes."""
    parts = flat(parts)
    for ob in parts:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    return o.done(parts, **how)


def lamp_box(width, height, bars):
    """Slit lamp in a dark frame like the nose of the glider: a tool, never an eye."""
    return o.porthole(width, height, GUN, 0.1, bars=bars)


def bar_loop(points, radius, color, sides=5):
    return [rod(a, b, radius, color, sides) for a, b in zip(points, points[1:])]


def pad(at, size, color=PAD, turn=(0, 0, 0)):
    return mat(FABRIC, box(at, size, color, turn, bevel=0.07))


def grime(parts, low, high, amount=0.45):
    """Road dust that climbs up from the wheels."""
    def f(p, c):
        t = 1 - (p.z - low) / (high - low) + noise.noise(p * 0.9) * 0.5
        return mix(c, C["earth"], amount * min(max(t, 0), 1))
    return recolor([p for p in flat(parts) if p.get("mat") != GLOW], f)


def double(quad, color, out, back=None, thick=0.1, rim=0.14):
    """Wall plate with a plain back."""
    return [panel(quad, color, thick, 0, 0.04, rim, out=out), make(quad, [(0, 1, 2, 3)], back or mix(color, DARK, 0.5), face_out=-Vector(out))]


# ---------------------------------------------------------------- station tram

def tram_engine():
    """Battery tractor: low hood, raised stand under a sun roof, one slit lamp. Wheels stand at z = -0.9 (the tram hovers 0.9)."""
    rng = random.Random(21)
    out = [core([
        (-2.8, 1.45, 1.66, 1.2, 0.1, 0.4, 1.2, 1.6),
        (-2.0, 1.7, 2.0, 1.5, 0.05, 0.35, 1.75, 2.28),
        (-0.68, 1.75, 2.08, 1.62, 0.05, 0.35, 1.98, 2.58),
        (1.8, 1.75, 2.08, 1.62, 0.05, 0.35, 1.98, 2.58),
        (2.7, 1.6, 1.88, 1.4, 0.1, 0.4, 1.6, 2.1),
    ])]
    out += g.hull_plates(-2.76, -2.1, (1, 2, 3), PAINT, rng, rim=0)
    out += g.hull_plates(-1.92, -0.78, (1, 2, 3), CREAM, rng, amount=0.06)
    out += g.hull_plates(-0.58, 1.7, (1,), CREAM, rng, cuts=2, amount=0.07, rim=0) + g.hull_plates(-0.58, 1.7, (2,), CREAM, rng, rim=0)
    out += g.hull_plates(1.9, 2.66, (1, 2, 3), CREAM, rng, amount=0.06, odd=4, rim=0)
    out += [g.rib(y, 0.17, 0.15, skip=(0, 6, 7)) for y in (-2.01, -0.68, 1.8)]
    out += [end_plate(-2.8, -1, GUN, 0), end_plate(2.7, 1, GUN, 0)] + put(vent(), (0.0, 2.84, 0.78), yaw=180)
    out += put(lamp_box(1.5, 0.4, 2), (0, -2.98, 1.0))
    # bumper, skirts over the wheels, steps
    out += [box((0, -3.0, 0.1), (3.7, 0.3, 0.42), DARK, bevel=0), box((0, -3.17, 0.1), (1.9, 0.06, 0.24), PAINT, bevel=0)]
    for s in (-1, 1):
        out += [wheel((s * 1.72, y, -0.28), 0.62, 0.56, s, 8) for y in (-1.72, 1.55)]
        out += [box((s * 2.1, 0, 0.1), (0.12, 5.1, 0.56), GUN, bevel=0), box((s * 2.18, 0, 0.3), (0.08, 5.1, 0.12), PAINT, bevel=0)]
        out += [box((s * 2.34, 0.55, -0.24), (0.5, 1.0, 0.12), STEEL, bevel=0), box((s * 2.3, 0.55, 0.78), (0.36, 0.8, 0.1), STEEL, bevel=0)]
        out += [beam((s * 2.3, 0.55, 0.8), (s * 2.36, 0.55, -0.26), 0.3, DARK, 0.08, bevel=0)]
        out += put(vent(2), (s * 2.14, -1.35, 1.08), yaw=90 * s)
        out += bar_loop([(s * 1.55, -1.9, 2.05), (s * 1.78, -1.75, 2.72), (s * 1.78, -0.7, 2.98), (s * 1.42, -0.52, 2.98)], 0.06, PAINT, 4)
    # stand: seat top at 3.3 for the driver, console in front
    out += [box((0, 0.6, 2.8), (2.75, 2.35, 0.56), GUN, bevel=0.08), box((0, 1.66, 3.7), (1.7, 0.16, 0.95), DARK, (-8, 0, 0), bevel=0)]
    out += pad((0, 0.62, 3.18), (1.75, 1.7, 0.24)) + mat(FABRIC, box((0, 1.54, 3.78), (1.55, 0.18, 0.8), PAD, (-8, 0, 0), bevel=0))
    out += [box((0, -0.5, 3.3), (1.5, 0.36, 0.62), DARK, (20, 0, 0), bevel=0), rod((0.48, -0.42, 3.5), (0.5, -0.15, 4.05), 0.05, STEEL, 5), rod((0.5, -0.15, 4.03), (0.5, -0.12, 4.18), 0.09, PAINT, 6)]
    # roof on four posts, middle sheet faded orange
    for s in (-1, 1):
        out += [rod((s * 1.5, y0, 2.45), (s * 1.34, y1, 5.66), 0.09, DARK, 5) for y0, y1 in ((-0.52, -0.78), (1.72, 1.9))]
        out += [rod((s * 1.5, 1.72, 3.5), (s * 1.42, -0.62, 3.95), 0.055, PAINT, 4), beam((s * 1.34, -0.98, 5.64), (s * 1.34, 2.1, 5.64), 0.13, DARK, bevel=0)]
    xs, zs = (-1.62, -0.56, 0.56, 1.62), (5.64, 5.9, 5.9, 5.64)
    for i in range(3):
        quad = [(xs[i], -1.12, zs[i]), (xs[i + 1], -1.12, zs[i + 1]), (xs[i + 1], 2.22, zs[i + 1]), (xs[i], 2.22, zs[i])]
        way = Vector((zs[i] - zs[i + 1], 0, xs[i + 1] - xs[i]))
        out += [panel(quad, tint(PAINT if i == 1 else CREAM, rng, 0.05), 0.11, 0.015, 0.04, 0.14, out=way), make(quad, [(0, 1, 2, 3)], DARK, face_out=-way)]
    # tool chest on the back, coupling, tail light, aerial
    out += [box((0, 2.2, 2.55), (1.9, 0.72, 0.6), mix(C["olive"], C["canvas"], 0.25), bevel=0)] + [box((s * 0.6, 2.2, 2.52), (0.13, 0.78, 0.66), STRAP, bevel=0) for s in (-1, 1)]
    out += [box((0, 3.0, 0.0), (0.42, 0.7, 0.24), DARK, bevel=0), rod((0, 3.22, -0.25), (0, 3.22, 0.3), 0.14, STEEL, 7)]
    out += mat(GLOW, box((0, 2.84, 1.25), (0.9, 0.08, 0.13), PAINT, bevel=0))
    out += [rod((1.3, 1.95, 5.75), (1.36, 2.1, 6.7), 0.045, DARK, 4, 0.03), rod((1.36, 2.1, 6.7), (1.42, 2.4, 7.5), 0.03, DARK, 4, 0.015)]
    grime(out, -0.9, 1.1)
    return finish(out, reach=1.2, shade=0.5, ground=0.0, smooth=22)


def tram_car():
    """Open car: player bench in front (cushion top 1.15), guest bench behind (1.2), door gaps on both sides, two roll hoops."""
    rng = random.Random(22)
    out = [box((0, 0, -0.07), (4.1, 5.7, 0.24), GUN, bevel=0), box((0, 0, -0.34), (2.5, 5.0, 0.34), SOOT, bevel=0)]
    for s in (-1, 1):
        out += [wheel((s * 1.72, y, -0.36), 0.54, 0.5, s, 8) for y in (-1.95, 1.95)]
        # flared side wall in three plates, open at the front as the door
        ys = (-1.3, 0.1, 1.5, 2.85)
        for i in range(3):
            quad = [(s * 2.1, ys[i], -0.18), (s * 2.1, ys[i + 1], -0.18), (s * 2.36, ys[i + 1], 1.18), (s * 2.36, ys[i], 1.18)]
            out.append(panel(quad, tint(PAINT if i == 1 else CREAM, rng, 0.06), 0.1, 0.03, 0.04, 0.13, out=(s, 0, -0.19)))
        whole = [(s * 2.1, ys[0], -0.18), (s * 2.1, ys[3], -0.18), (s * 2.36, ys[3], 1.18), (s * 2.36, ys[0], 1.18)]
        out += [make(whole, [(0, 1, 2, 3)], GUN, face_out=(-s, 0, 0)), make([(x + s * 0.06 * (x != 0), y, z) for x, y, z in whole], [(0, 1, 2, 3)], SOOT, face_out=(s, 0, 0))]
        out += [beam((s * 2.38, -1.36, 1.22), (s * 2.38, 2.95, 1.22), 0.2, DARK, 0.14, bevel=0), beam((s * 2.13, -1.33, -0.2), (s * 2.4, -1.33, 1.25), 0.16, DARK, bevel=0)]
        # hand rail, a little outside so that arms fit
        rail = [(s * 2.42, -1.33, 1.2), (s * 2.5, -1.2, 1.92), (s * 2.5, 2.72, 1.92), (s * 2.42, 2.86, 1.2)]
        out += bar_loop(rail, 0.065, PAINT, 4) + [rod((s * 2.41, 0.75, 1.2), (s * 2.5, 0.75, 1.9), 0.05, DARK, 4)]
        out += [box((s * 2.18, -2.05, -0.27), (0.8, 1.25, 0.12), STEEL, bevel=0)]
    # front and back wall
    for y, way, wide in ((-2.82, -1, 2.02), (2.85, 1, 2.1)):
        high, flare = (1.5, 0.1) if way < 0 else (1.2, 0.3)  # the back wall closes the corners of the side walls
        quad = [(-wide, y, -0.18), (wide, y, -0.18), (wide + flare, y + way * 0.1, high), (-wide - flare, y + way * 0.1, high)]
        out += double(quad, CREAM, (0, way, 0), GUN)
        out += [beam((-wide - flare - 0.06, y + way * 0.08, high + 0.02), (wide + flare + 0.06, y + way * 0.08, high + 0.02), 0.14, DARK, 0.2, bevel=0)]
    out += bar_loop([(-1.9, -2.88, 1.5), (-1.7, -2.84, 2.1), (1.7, -2.84, 2.1), (1.9, -2.88, 1.5)], 0.065, PAINT)
    out += [box((0, -2.98, 0.7), (1.5, 0.08, 0.5), STEEL, bevel=0), box((0, -3.0, -0.12), (0.46, 0.5, 0.22), DARK, bevel=0), box((0, 3.05, -0.05), (0.42, 0.62, 0.22), DARK, bevel=0), rod((0, 3.22, -0.28), (0, 3.22, 0.22), 0.13, STEEL, 6)]
    # benches: chest below, cushions, backs on brackets
    for y, deep, top in ((-0.4, 1.62, 1.15), (1.52, 1.4, 1.2)):
        out += [box((0, y + 0.1, (top - 0.24) / 2), (3.9, deep - 0.3, top - 0.24), STEEL, bevel=0), box((0, y, top - 0.26), (4.08, deep, 0.1), DARK, bevel=0)]
        out += [pad((s * 1.02, y, top - 0.11), (1.94, deep - 0.06, 0.22)) for s in (-1, 1)]
    for y, z, tall in ((0.58, 1.9, 1.15), (2.52, 1.95, 1.2)):
        out += [mat(FABRIC, box((s * 1.02, y, z), (1.9, 0.2, tall - 0.1), PAD, (-7, 0, 0), bevel=0)) for s in (-1, 1)] + [beam((s * 1.7, y - 0.07, 0.0), (s * 1.7, y + 0.18, 2.5), 0.14, DARK, 0.1, bevel=0) for s in (-1, 1)]
    # roll hoops and ties
    for y in (0.82, 2.68):
        hoop = [(-2.3, y, 1.1), (-2.28, y, 4.9), (-1.55, y, 5.85), (1.55, y, 5.85), (2.28, y, 4.9), (2.3, y, 1.1)]
        out += bar_loop(hoop, 0.11, DARK, 5)
        out += [box((s * 2.3, y, 1.3), (0.34, 0.36, 0.3), GUN, bevel=0) for s in (-1, 1)]
    for s in (-1, 1):
        out += [rod((s * 1.62, 0.8, 5.76), (s * 1.62, 2.7, 5.76), 0.08, DARK, 4), rod((s * 2.28, 0.84, 4.8), (s * 2.28, 2.66, 3.3), 0.06, DARK, 4)]
    # sun sail, rolled up on the rear hoop, and the lamp under the front one
    roll = [lathe([(0, -1.35), (0.2, -1.33), (0.26, -1.2), (0.24, 0), (0.27, 1.2), (0.2, 1.33), (0, 1.35)], C["canvas"], 6, [STRAP, C["canvas"], C["canvas"], mix(C["canvas"], C["earth"], 0.25), C["canvas"], C["canvas"], STRAP])]
    out += mat(FABRIC, put(roll, (0, 2.66, 6.12), roll=90)) + mat(FABRIC, [box((x, 2.66, 6.02), (0.1, 0.58, 0.58), STRAP, bevel=0) for x in (-0.85, 0.85)])
    out += [rod((0, 0.82, 5.85), (0, 0.82, 5.6), 0.06, DARK, 5), box((0, 0.82, 5.56), (1.1, 0.4, 0.14), GUN, bevel=0)] + mat(GLOW, box((0, 0.82, 5.46), (0.9, 0.26, 0.1), LAMP, bevel=0))
    grime(out, -0.9, 0.9)
    return finish(out, reach=1.1, shade=0.5, ground=0.0, smooth=22)


# ---------------------------------------------------------------- survey balloon

SKIN = [(0.5, 4.95), (1.15, 5.5), (2.15, 6.6), (3.0, 7.85), (3.5, 9.0), (3.68, 10.1), (3.45, 11.3), (2.7, 12.4), (1.5, 13.15), (0.3, 13.42)]


def envelope(rng, gores=8):
    """Drop of sewn gores: every gore bulges between two dark seams. Ring 4 to 5 is the orange band."""
    verts, faces, colors = [], [], []
    seam = 0.075
    cloths = [tint(rgb(214, 207, 192), rng, 0.05) for _ in range(gores)]

    def strip(rows, paints):
        start, wide = len(verts), len(rows[0])
        for row, c in zip(rows, paints):
            verts.extend(row)
            colors.extend([c] * wide)
        for j in range(len(rows) - 1):
            faces.extend((start + j * wide + i, start + j * wide + i + 1, start + (j + 1) * wide + i + 1, start + (j + 1) * wide + i) for i in range(wide - 1))

    def dot(a, r, z):
        return (math.cos(a) * r, math.sin(a) * r, z)

    for q in range(gores):
        a0, a1 = q / gores * TAU, (q + 1) / gores * TAU
        rows, lines = [], []
        for r, z in SKIN:
            d = min(seam / r, 0.12)
            rows.append([dot(a0 + d, r * 0.965, z), dot((a0 + a1) / 2, r * 1.025, z), dot(a1 - d, r * 0.965, z)])
            lines.append([dot(a0 - d, r * 0.965, z), dot(a0 + d, r * 0.965, z)])
        c = cloths[q]
        for a, b, tone in ((0, 4, c), (4, 5, PAINT), (5, 9, c)):
            low = [mix(tone, C["earth"], 0.16 * max(0, 1 - i / 3)) for i in range(a, b + 1)]
            strip(rows[a : b + 1], low)
        strip(lines, [mix(C["canvas"], C["bark"], 0.55)] * len(lines))
    skin = make(verts, faces, CREAM, colors, face_out=None, name="Envelope")
    skin.data.update()  # every strip is an open sheet: turn each face by itself
    for p in skin.data.polygons:
        if p.normal.dot(p.center - Vector((0, 0, 9))) < 0:
            p.flip()
    skin.data.update()
    return skin


def survey_balloon():
    """Small gas balloon that measures the air. Floor for the passenger at z = 1.0."""
    rng = random.Random(23)
    out = mat(FABRIC, [envelope(rng)])
    ring = C["bark_dark"]
    out += mat(FABRIC, lathe([(0, 4.88), (0.52, 4.88), (0.6, 5.12), (0.48, 5.14)], ring, 8, [SOOT, ring, ring, ring]))
    out += [lathe([(0.44, 13.28), (0.42, 13.5), (0, 13.58)], GUN, 8, [DARK, STEEL, GUN])]
    # ropes run along the seams of the lower skin to the load ring
    gore = lambda i, far, h: Vector((math.cos(i / 8 * TAU) * far, math.sin(i / 8 * TAU) * far, h))
    rope = C["rope"]
    out += mat(FABRIC, [rod(gore(i, 1.0, 4.3), gore(i, 2.3, 6.84), 0.05, rope, 3) for i in range(8)])
    verts = [gore(i, 1.0 + 0.1 * math.cos(q / 3 * TAU), 4.3 + 0.1 * math.sin(q / 3 * TAU)) for i in range(8) for q in range(3)]
    out += [make(verts, [(i * 3 + q, i * 3 + (q + 1) % 3, (i + 1) % 8 * 3 + (q + 1) % 3, (i + 1) % 8 * 3 + q) for i in range(8) for q in range(3)], STEEL)]
    # basket: eight-cornered, woven in waves
    shape = [(1.3, 0.62), (1.3, -0.62), (0.62, -1.3), (-0.62, -1.3), (-1.3, -0.62), (-1.3, 0.62), (-0.62, 1.3), (0.62, 1.3)]
    w0, w1, w2 = mix(C["bark"], C["bark_dark"], 0.4), mix(C["bark"], C["canvas"], 0.55), mix(C["bark"], C["canvas"], 0.15)
    rows = [(0.88, -0.1, w0), (1.0, 0.08, w1), (0.95, 0.42, w2), (1.06, 0.72, w1), (1.0, 1.08, w2), (1.08, 1.38, w1), (1.03, 1.68, w2), (1.17, 1.9, worn(w1)), (0.96, 1.92, w1), (0.9, 1.0, w0)]
    verts = [(x * s, y * s, h) for s, h, _ in rows for x, y in shape]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i) for j in range(len(rows) - 1) for i in range(8)] + [tuple(range(8)), tuple(range(72, 80))]
    out += mat(WOOD, [make(verts, faces, w1, [c for *_, c in rows for _ in range(8)])])
    out += mat(FABRIC, [rod((sx * 1.16, sy * 1.16, 1.75), (sx * 0.72, sy * 0.72, 4.3), 0.05, rope, 3) for sx in (-1, 1) for sy in (-1, 1)])
    # instruments: recorder with a lit dial on the front rim, wind cups on a boom, probe below, gas bottle
    out += [box((0, -1.62, 1.3), (1.1, 0.5, 0.8), CREAM, bevel=0.06), box((0, -1.89, 1.62), (1.16, 0.1, 0.14), PAINT, bevel=0)] + mat(GLOW, box((0.2, -1.885, 1.3), (0.44, 0.05, 0.2), LAMP, bevel=0))
    tip = Vector((-3.05, 0.25, 2.5))
    out += [rod((-1.3, 0.1, 1.35), tip, 0.06, DARK, 5), rod((-1.35, 0.1, 0.5), (-2.2, 0.17, 1.9), 0.045, DARK, 4), rod(tip - UP * 0.15, tip + UP * 0.55, 0.05, STEEL, 4)]
    for q in range(3):
        d = Vector((math.cos(q / 3 * TAU + 0.4), math.sin(q / 3 * TAU + 0.4), 0))
        out += [rod(tip + UP * 0.5, tip + UP * 0.5 + d * 0.5, 0.03, DARK, 3)] + put(lathe([(0, -0.12), (0.17, 0.08), (0, 0.04)], PAINT, 5, [PAINT, worn(PAINT), SOOT]), tip + UP * 0.5 + d * 0.55, yaw=math.degrees(math.atan2(d.y, d.x)), pitch=90)
    out += put(lathe([(0, -0.62), (0.26, -0.46), (0.26, 0.4), (0.08, 0.6), (0, 0.74)], PAINT, 7, [STEEL, PAINT, PAINT, worn(PAINT), DARK]), (1.62, 0.15, 1.0))
    out += [box((1.45, 0.15, z), (0.42, 0.62, 0.1), DARK, bevel=0) for z in (0.75, 1.25)]
    out += [rod((0, 0, 0.0), (0, 0, -0.5), 0.34, GUN, 6, 0.26), rod((0, 0, -0.5), (0, 0, -1.25), 0.04, DARK, 3)] + put(lathe([(0, -0.25), (0.15, 0.0), (0, 0.2)], STEEL, 5, [DARK, PAINT, STEEL]), (0, 0, -1.3))
    # ballast bags
    for x, y in ((0.55, 1.62), (-0.5, 1.6)):
        bag = [lathe([(0, 0), (0.26, 0.16), (0.25, 0.4), (0.08, 0.72), (0, 0.86)], C["canvas"], 6, [C["earth"], C["canvas"], C["canvas"], STRAP, C["canvas"]])]
        out += mat(FABRIC, put(bag, (x, y, rng.uniform(0.35, 0.55)), yaw=rng.uniform(0, 60)) + [rod((x, y, 1.1), (x * 0.94, y * 0.94, 1.8), 0.035, rope, 3)])
    return finish(out, reach=1.3, shade=0.5, ground=0.0, smooth=58)


# ---------------------------------------------------------------- reed boat

def reed_bundle(path, sides, rng, turn=0.0):
    """Tied reeds along (x, y, z, radius), higher than wide: sharp ridges, light on the ridge and dark in the groove."""
    verts, colors = [], []
    grain = [rng.uniform(-0.15, 0.15) for _ in range(sides)]
    for i, p in enumerate(path):
        at = Vector(p[:3])
        ahead = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        side = ahead.cross(UP).normalized()
        up = side.cross(ahead)
        for j in range(sides):
            a = (j + turn) / sides * TAU
            r = p[3] * (1.13 if j % 2 else 0.82)
            verts.append(at + side * math.cos(a) * r + up * math.sin(a) * r * TALL)
            colors.append(k.mix(REED[0], REED[2], min(max((0.9 if j % 2 else 0.1) + grain[j] + rng.uniform(-0.1, 0.1), 0), 1)))
    n = len(path)
    faces = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    return make(verts, faces + [tuple(range(sides)), tuple(range((n - 1) * sides, n * sides))], REED[1], colors, name="Reeds")


TALL = 1.5  # the bundles are higher than wide: the boat bobs and must not show its bottom
KEEL = k.curve([(-3.95, 2.95, 0.09, 0.02), (-3.05, 1.5, 0.27, 0.18), (-1.9, 0.52, 0.5, 0.44), (-0.25, 0.2, 0.6, 0.55), (1.35, 0.3, 0.56, 0.5), (2.5, 0.95, 0.36, 0.27), (3.45, 2.05, 0.13, 0.06)], 6)


def keel(y):
    """Height of the bundles' middle, their radius and distance from the middle line."""
    for a, b in zip(KEEL, KEEL[1:]):
        if y <= b[0] + 1e-6:
            q = (y - a[0]) / (b[0] - a[0])
            return [m + (n - m) * q for m, n in zip(tuple(a)[1:], tuple(b)[1:])]
    return tuple(KEEL[-1])[1:]


def reed_boat():
    """Two bundles of reed, tied together and bent up at both ends. Water line z = 0, deck mat at 1.1 before the mast."""
    rng = random.Random(24)
    ys = (-3.95, -3.3, -2.6, -1.7, -0.5, 0.9, 1.9, 2.75, 3.45)
    wood = []
    for s in (-1, 1):
        wood.append(reed_bundle([(s * keel(y)[2], y, keel(y)[0], keel(y)[1]) for y in ys], 10, rng))
    # bindings around both bundles
    rope = mix(C["bark"], C["rust"], 0.35)
    ties = []
    for y in (-2.95, -0.1, 1.75, 2.85):
        z, r, x = keel(y)
        slope = math.atan2(keel(y + 0.1)[0] - keel(y - 0.1)[0], 0.2)
        h = r * TALL
        ring = [(x + r * 0.76, 0.76 * h), (x + r * 1.1, 0), (x + r * 0.7, -0.84 * h), (-x - r * 0.7, -0.84 * h), (-x - r * 1.1, 0), (-x - r * 0.76, 0.76 * h), (-x * 0.9, h * 1.07), (x * 0.9, h * 1.07)]
        verts = [Vector((px * q, y + dy * math.cos(slope) - pz * math.sin(slope), z + pz * q * math.cos(slope) + dy * math.sin(slope))) for dy, q in ((-0.11, 0.98), (-0.06, 1.07), (0.06, 1.07), (0.11, 0.98)) for px, pz in ring]
        ties.append(make(verts, [(j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i) for j in range(3) for i in range(8)], rope, [STRAP] * 8 + [rope] * 16 + [STRAP] * 8))
        g.outward(ties[-1], (0, y, z))
    # deck mat
    mat_rows = [[(x, y, 1.06 + 0.06 * (abs(x) > 0.5) + 0.14 * max(0, -1.6 - y)) for x in (-0.78, -0.26, 0.26, 0.78)] for y in (-2.25, -1.5, -0.75, 0.0)]
    wood.append(cloth(mat_rows, 0.1, REED[2], lambda i, j: mix(REED[2], REED[0], 0.5 * ((i * 3) % 2) + 0.15)))
    wood += [box((0, 1.35, 1.14), (1.7, 0.34, 0.14), C["wood"], bevel=0), box((0, 0.6, 1.02), (1.25, 0.4, 0.28), C["bark"], bevel=0)]
    # mast, yard, boom
    top = Vector((0, 0.72, 6.15))
    wood += [rod((0, 0.58, 0.7), top, 0.12, C["wood"], 6, 0.07), rod((0.1, 0.0, 5.0), (0.1, 3.05, 6.05), 0.06, C["bark"], 5, 0.045), rod((0.1, 0.25, 1.95), (0.1, 3.3, 2.25), 0.06, C["bark"], 5, 0.045)]
    dye = mix(C["paint"], C["canvas"], 0.25)
    rows = []
    for i in range(5):
        t = i / 4
        a, b = Vector((0.1, 0.28, 2.06)).lerp(Vector((0.1, 0.05, 4.95)), t), Vector((0.1, 3.22, 2.32)).lerp(Vector((0.1, 2.98, 5.95)), t)
        rows.append([a.lerp(b, j / 3) + Vector((0.62 * math.sin(math.pi * (0.12 + 0.8 * t)) * math.sin(math.pi * j / 3 * 0.9 + 0.1), 0, 0)) for j in range(4)])
    sail = cloth(rows, 0.05, C["canvas"], lambda i, j: mix(dye, C["earth"], 0.25) if i < 0.3 else mix(mix(C["canvas"], CREAM, 0.45), C["earth"], 0.16 * (j > 0.9) + 0.1 * (i > 0.9)))
    ties += [sail, rod(top - UP * 0.15, (0, -2.75, 1.65), 0.03, C["rope"], 3), rod(top - UP * 0.15, (0, 3.1, 1.75), 0.03, C["rope"], 3), rod((0.1, 3.25, 2.25), (0.2, 2.7, 1.3), 0.03, C["rope"], 3)]
    # lantern on a short arm before the mast
    hook = Vector((0, 0.1, 5.95))
    metal = [rod(top - UP * 0.22, hook, 0.04, DARK, 4), rod(hook, hook - UP * 0.2, 0.025, DARK, 3)]
    metal += put([lathe([(0, 0.14), (0.22, 0.14), (0, 0.32)], BRASS_DARK, 6, [SOOT, BRASS, BRASS]), lathe([(0, -0.28), (0.2, -0.26), (0.2, -0.16), (0, -0.16)], BRASS_DARK, 6)] + [rod((math.cos(a) * 0.17, math.sin(a) * 0.17, -0.2), (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.18), 0.022, BRASS_DARK, 3) for a in (0.5, 2.6, 4.7)], hook - UP * 0.48)
    light = mat(GLOW, put(lathe([(0, -0.17), (0.12, -0.15), (0.13, 0.08), (0, 0.15)], LAMP, 6), hook - UP * 0.48))

    def wet(p, c):
        return mix(c, mix(C["teal_deep"], C["bark_dark"], 0.5), 0.6 * min(max((0.3 - p.z + noise.noise(p * 1.5) * 0.25) / 0.45, 0), 1))
    recolor(flat([wood, ties]), wet)
    return finish(mat(WOOD, wood) + mat(FABRIC, ties) + mat(METAL, metal) + light, reach=0.9, shade=0.5, ground=0.0, smooth=27)


# ---------------------------------------------------------------- track cart

def track(s):
    """Rubber belt with cleats around three road wheels, guard above."""
    x0, x1 = s * 0.92, s * 1.62
    path = [(-3.15, 0.62), (-2.9, 0.24), (-2.4, 0.08), (2.05, 0.08), (2.55, 0.24), (2.8, 0.62), (2.62, 1.02), (2.3, 1.14), (-2.65, 1.14), (-2.97, 1.02)]
    n, t = len(path), C["rubber"]
    hub = lambda y: Vector((min(max(y, -2.45), 2.1), 0.6))
    inner = [Vector(p) + (hub(p[0]) - Vector(p)).normalized() * 0.17 for p in path]
    verts = [(x, p[0], p[1]) for x, row in ((x0, path), (x1, path), (x1, inner), (x1 - s * 0.14, inner)) for p in row]
    faces = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(3) for i in range(n)] + [tuple(range(3 * n, 4 * n)), tuple(range(n))]
    out = [make(verts, faces, t, [worn(t)] * (2 * n) + [t] * n + [SOOT] * n)]
    # cleats where one sees them: under the belt and up both ends
    spots = [(Vector((-2.1 + i * 0.64, 0.08)), Vector((0, -1))) for i in range(7)]
    for a, b in ((path[0], path[1]), (path[1], path[2]), (path[3], path[4]), (path[4], path[5]), (path[9], path[0])):
        m = (Vector(a) + Vector(b)) / 2
        spots.append((m, (m - hub(m.x)).normalized()))
    for p, way in spots:
        along = Vector((-way.y, way.x))
        prism = [p - along * 0.14 - way * 0.02, p + way * 0.1, p + along * 0.14 - way * 0.02]
        out.append(make([(x, q.x, q.y) for x in (x0, x1 + s * 0.02) for q in prism], [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 5), (0, 2, 1)], worn(t)))
    for y, r in ((-2.42, 0.4), (-0.15, 0.36), (2.08, 0.4)):
        out += put(lathe([(r, -0.04), (r * 0.9, 0.13), (0, 0.03)], STEEL, 8, [DARK, worn(STEEL), DARK]), (x1 - s * 0.14, y, 0.6), roll=90 * s)
    return out + [box((s * 1.3, -0.15, 1.27), (0.86, 5.3, 0.1), GUN, bevel=0), box((s * 1.74, -0.15, 1.24), (0.06, 5.3, 0.16), PAINT, bevel=0)]


def bale(at, size, rng, yaw=0.0):
    """Pressed leaves under two ropes, tips stick out at the ends."""
    tones = (C["teal_deep"], mix(C["olive"], C["teal"], 0.45), C["olive"])
    w, d, h = size
    block = box((0, 0, 0), size, tones[1], crook=0.05, bevel=min(size) * 0.16, seed=rng.randint(0, 99))
    warp([block], lambda p: p + noise.noise_vector(p * 2.3 + Vector(at)) * 0.07)
    recolor([block], lambda p, c: mix(mix(tones[0], tones[2], min(max(p.z / h + 0.5 + noise.noise(p * 4) * 0.5, 0), 1)), C["canvas"], 0.12))
    verts, faces, paints = [], [], []
    for i in range(8):
        s = -1 if i % 2 else 1
        p = Vector((s * w * 0.46, rng.uniform(-0.4, 0.4) * d, rng.uniform(-0.3, 0.42) * h))
        way, side = Vector((s, rng.uniform(-0.5, 0.5), rng.uniform(-0.6, 0.3))).normalized(), Vector((0, rng.uniform(0.5, 1), rng.uniform(-1, 1))).normalized()
        b = len(verts)
        verts += [p - side * 0.1, p + side * 0.1, p + way * rng.uniform(0.24, 0.36)]
        faces.append((b, b + 1, b + 2))
        paints += [tones[1], tones[1], mix(tones[2], C["canvas"], rng.uniform(0, 0.5))]
    tips = make(verts, faces, tones[1], paints, face_out=(0, 0, 1))
    ropes = [box((x * w, 0, 0), (0.1, d + 0.1, h + 0.1), C["rope"], bevel=0) for x in (-0.24, 0.24)]
    return put(mat(LEAVES, [block, tips]) + mat(FABRIC, ropes), at, yaw=yaw)


def track_cart():
    """Small carrier on rubber tracks that drives by itself. Ground z = 0, the passenger stands on the plate at 1.7."""
    rng = random.Random(25)
    out = track(-1) + track(1)
    out += [box((0, -0.15, 0.95), (1.9, 5.5, 0.7), SOOT, bevel=0), box((0, 0.3, 1.38), (3.3, 5.1, 0.16), GUN, bevel=0)]
    # drive housing at the nose, lamp and lens bar
    body = [core([(-3.45, 1.0, 1.15, 0.85, 0.75, 0.92, 1.4, 1.62), (-2.85, 1.2, 1.4, 1.05, 0.72, 0.9, 1.85, 2.18), (-1.75, 1.2, 1.4, 1.05, 0.72, 0.9, 1.95, 2.3)])]
    body += g.hull_plates(-3.42, -2.93, (1, 2, 3), PAINT, rng, rim=0) + g.hull_plates(-2.78, -1.78, (1, 2, 3), CREAM, rng, amount=0.06, rim=0)
    body += [g.rib(-2.85, 0.14, 0.13, skip=(0, 6, 7)), end_plate(-3.45, -1, GUN, 0)]
    out += body + put(lamp_box(0.9, 0.24, 0), (0, -3.6, 1.16))
    # mast with a caged work light: the cart drives at night
    pole = [(1.05, -1.55, 1.4), (1.05, -1.5, 3.6), (0.7, -2.1, 4.0)]
    out += bar_loop(pole, 0.06, DARK, 4) + [box((0.66, -2.2, 3.93), (0.42, 0.56, 0.14), GUN, bevel=0)] + mat(GLOW, box((0.66, -2.2, 3.83), (0.3, 0.42, 0.1), LAMP, bevel=0))
    # cargo in front of the passenger: two cases
    out += [box((-0.72, -0.98, 1.88), (1.35, 1.05, 0.84), OLIVE, (0, 0, 3), bevel=0), box((0.72, -0.95, 1.76), (1.15, 1.0, 0.6), mix(CREAM, C["canvas"], 0.4), (0, 0, -4), bevel=0)]
    out += mat(FABRIC, [box((-0.72, -0.98, 1.89), (0.14, 1.1, 0.88), STRAP, (0, 0, 3), bevel=0)])
    # passenger plate with a grip, rails along the bed
    out += [box((0, 0.66, 1.56), (2.2, 1.75, 0.28), STEEL, bevel=0)]
    for s in (-1, 1):
        out += bar_loop([(s * 1.55, -1.5, 1.4), (s * 1.55, -1.42, 2.0), (s * 1.55, 2.68, 2.0), (s * 1.55, 2.76, 1.4)], 0.06, PAINT, 3) + [rod((s * 1.55, 0.62, 1.4), (s * 1.55, 0.62, 2.0), 0.05, DARK, 3)]
    # leaf bales behind, across the bed, the upper one aslant
    out += bale((0, 2.2, 1.9), (2.7, 1.0, 0.88), rng, 2) + bale((0.14, 2.16, 2.68), (2.05, 0.85, 0.72), rng, -9)
    out += mat(GLOW, [box((s * 1.2, 2.88, 1.38), (0.34, 0.06, 0.1), PAINT, bevel=0) for s in (-1, 1)])
    grime(out, 0, 1.5, 0.5)
    return finish(out, reach=1.0, shade=0.5, ground=0.0, smooth=25)


# ---------------------------------------------------------------- service bot

def service_bot():
    """Flat carrier on four wheels (they stand at z = -0.2, the bot hovers 0.2), a strapped case, one lens on a short mast."""
    rng = random.Random(26)
    out = [core([(-1.5, 0.62, 0.78, 0.55, 0.2, 0.32, 0.55, 0.72), (-1.02, 0.66, 0.92, 0.7, 0.16, 0.3, 0.72, 0.95), (1.35, 0.66, 0.92, 0.7, 0.16, 0.3, 0.72, 0.95), (1.55, 0.62, 0.8, 0.6, 0.2, 0.32, 0.65, 0.84)])]
    out += g.hull_plates(-1.48, -1.08, (1, 2, 3), PAINT, rng, rim=0, thick=0.07) + g.hull_plates(-0.96, 1.33, (1, 2), CREAM, rng, rim=0, thick=0.07) + g.hull_plates(-0.96, -0.42, (3,), CREAM, rng, rim=0.07, thick=0.07)
    out += [end_plate(-1.5, -1, GUN, 0), box((0, 1.58, 0.52), (1.3, 0.08, 0.36), GUN, bevel=0)]
    for s in (-1, 1):
        for y in (-0.92, 0.95):
            out += [wheel((s * 1.02, y, 0.24), 0.44, 0.36, s, 8), box((s * 1.02, y, 0.76), (0.44, 0.8, 0.07), DARK, bevel=0)]
    out += [box((0, -1.64, 0.36), (1.3, 0.12, 0.2), DARK, bevel=0)] + mat(GLOW, box((0, 1.66, 0.56), (0.6, 0.05, 0.09), PAINT, bevel=0))
    # case with lid seam, two straps and a label plate
    wood = mix(C["olive"], GUN, 0.3)
    out += [box((0, 0.5, 1.38), (1.5, 1.5, 0.86), wood, bevel=0.08), box((0, 0.5, 1.6), (1.56, 1.56, 0.07), DARK, bevel=0), box((-0.1, -0.27, 1.28), (0.5, 0.05, 0.3), CREAM, bevel=0)]
    out += mat(FABRIC, [box((s * 0.48, 0.5, 1.39), (0.13, 1.57, 0.92), STRAP, bevel=0) for s in (-1, 1)])
    # mast, set off the middle, with the camera
    foot, neck = Vector((-0.28, -0.72, 0.9)), Vector((-0.28, -0.78, 2.15))
    out += [rod(foot, foot + UP * 0.16, 0.2, DARK, 7), rod(foot, neck, 0.075, STEEL, 6), rod(foot + Vector((0.1, 0, 0)), neck + Vector((0.07, 0.08, -0.25)), 0.025, C["rubber"], 3)]
    head = [box((0, 0.08, 0), (0.56, 0.62, 0.46), CREAM, bevel=0.07), box((0, -0.12, 0.27), (0.66, 0.76, 0.06), PAINT, (-6, 0, 0), bevel=0)]
    head += put(lathe([(0.2, 0), (0.23, 0.16), (0.19, 0.24), (0.15, 0.14), (0, 0.13)], DARK, 9, [DARK, STEEL, worn(STEEL), SOOT, SOOT]), (0, -0.2, 0), pitch=90)
    head += mat(GLOW, put(lathe([(0.1, 0.15), (0, 0.19)], C["glow"], 7), (0, -0.2, 0), pitch=90))
    out += put(head, neck + UP * 0.22, yaw=8, pitch=7)
    # whip with a pennant, so that one sees it behind grass
    a, b = Vector((0.66, 1.3, 0.85)), Vector((0.72, 1.62, 3.2))
    out += [rod(a, b, 0.035, DARK, 4, 0.02)] + mat(FABRIC, cloth([[b - UP * 0.08, b + Vector((0.05, 0.3, -0.14)), b + Vector((-0.04, 0.62, -0.2))], [b - UP * 0.46, b + Vector((0.06, 0.28, -0.42)), b + Vector((-0.02, 0.6, -0.3))]], 0.03, PAINT))
    grime(out, -0.2, 0.9, 0.5)
    return finish(out, reach=0.7, shade=0.5, ground=0.0, smooth=25)


# ---------------------------------------------------------------- things to pick up

def splinter(rows, color, sides, seed, twist=0.35, colors=None):
    """Closed crystal: (x, y, z, radius) from tip to tip, first and last are points."""
    rng = random.Random(seed)
    bias = [rng.uniform(0.72, 1.2) for _ in range(sides)]
    verts, paints = [Vector(rows[0][:3])], [colors[0]]
    for i, (x, y, z, r) in enumerate(rows[1:-1]):
        for j in range(sides):
            a = (j / sides + rng.uniform(-0.03, 0.03)) * TAU + twist * i
            verts.append(Vector((x + math.cos(a) * r * bias[j], y + math.sin(a) * r * bias[j] * 0.8, z + rng.uniform(-0.1, 0.1))))
            paints.append(mix(colors[i + 1], color, rng.uniform(0, 0.4)))
    verts.append(Vector(rows[-1][:3]))
    paints.append(colors[-1])
    n, last = len(rows) - 2, len(verts) - 1
    faces = [(0, 1 + (j + 1) % sides, 1 + j) for j in range(sides)] + [(last, 1 + (n - 1) * sides + j, 1 + (n - 1) * sides + (j + 1) % sides) for j in range(sides)]
    faces += [(1 + i * sides + j, 1 + i * sides + (j + 1) % sides, 1 + (i + 1) * sides + (j + 1) % sides, 1 + (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    return make(verts, faces, color, paints)


def star_shard():
    """Long amber splinter, cracked lengthwise: a blade of light fills the crack and shows on both sides. Origin in the middle."""
    deep, amber, light = rgb(140, 62, 20), rgb(222, 126, 36), rgb(255, 200, 98)
    big = splinter([(0.05, 0.03, -1.1, 0), (-0.13, 0, -0.52, 0.27), (-0.2, 0.02, 0.12, 0.36), (-0.14, 0, 0.62, 0.25), (-0.02, 0.03, 1.1, 0)], amber, 5, 4, colors=[deep, deep, amber, amber, light])
    small = splinter([(0.11, -0.02, -0.92, 0), (0.33, 0, -0.4, 0.19), (0.31, 0, 0.16, 0.21), (0.24, 0.03, 0.74, 0)], amber, 5, 9, colors=[deep, amber, amber, light])
    hot, edge = rgb(255, 190, 78), rgb(255, 140, 40)
    blade = make([(0.1, 0, -0.84), (0.13, -0.25, -0.12), (0.24, 0, 0.0), (0.14, 0.27, 0.06), (0.02, 0, 0.0), (0.13, 0, 0.86)], [(0, (i + 1) % 4 + 1, i + 1) for i in range(4)] + [(5, i + 1, (i + 1) % 4 + 1) for i in range(4)], hot, [edge, hot, hot, hot, hot, edge])
    return finish(mat(STONE, [big, small]) + mat(GLOW, [blade]), reach=0.25, shade=0.35, ground=0.0, smooth=10)


def golden_capsule():
    """Sample capsule of the researchers: glass barrel between rounded brass caps, three guard bars, screw top, a lit grain on a pin."""
    n, edge = 8, worn(BRASS)
    low = lathe([(0, -1.0), (0.3, -0.94), (0.5, -0.72), (0.56, -0.4), (0.5, -0.34), (0, -0.34)], BRASS, n, [BRASS_DARK, BRASS_DARK, BRASS, edge, BRASS, BRASS_DARK])
    high = lathe([(0, 0.34), (0.5, 0.34), (0.56, 0.4), (0.5, 0.7), (0.3, 0.88), (0, 0.92)], BRASS, n, [BRASS_DARK, BRASS, edge, BRASS, edge, BRASS])
    metal = [low, high, rod((0, 0, 0.86), (0, 0, 1.0), 0.2, BRASS_DARK, 6, 0.17)]
    for q in range(3):
        a = (q / 3 + 1 / 16) * TAU
        metal.append(beam((math.cos(a) * 0.5, math.sin(a) * 0.5, -0.4), (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.4), 0.1, BRASS_DARK, bevel=0))
    metal.append(rod((0, 0, -0.36), (0.01, 0, -0.1), 0.045, BRASS_DARK, 4))
    grain = mat(GLOW, [splinter([(0, 0, -0.24, 0), (0.02, 0, 0.0, 0.19), (0.03, 0, 0.27, 0)], LAMP, 5, 3, colors=[PAINT, LAMP, LAMP])])
    solid = finish(metal + grain, reach=0.4, shade=0.45, ground=0.0, smooth=32)
    barrel = lathe([(0.43, -0.36), (0.45, 0), (0.43, 0.36)], g.rgb_glass(), n)
    pane = finish(mat(GLASS, [barrel]), reach=0.1, shade=0.0, ground=0.0, smooth=60)
    return {**solid, **pane}


def glow_moss(seed):
    """Flat moss cushions grown into each other, ragged border, three or four tiny lit caps. Marks the rim of a catching place."""
    rng = random.Random(seed)
    humps = [(Vector((rng.uniform(-0.34, 0.34), rng.uniform(-0.22, 0.22))), rng.uniform(0.34, 0.5), rng.uniform(0.13, 0.2)) for _ in range(3)]
    stretch = rng.uniform(0.62, 0.8)

    def ground(x, y):
        return max([0.0] + [high * max(1 - ((Vector((x, y)) - at).length / size) ** 2, 0) ** 0.6 for at, size, high in humps])

    sides = 13
    border = [rng.uniform(0.66, 1.0) for _ in range(sides)]
    verts, paints = [Vector((0, 0, ground(0, 0) + 0.03))], [MOSS[1]]
    for ring, rest in ((0.5, 0), (1.0, 0.5)):
        for j in range(sides):
            a = (j + rest) / sides * TAU
            r = 0.9 * ring * (border[j] if ring == 1 else 1)
            x, y = math.cos(a) * r, math.sin(a) * r * stretch
            verts.append(Vector((x, y, max(ground(x, y) + rng.uniform(0.0, 0.08), 0.05) if ring < 1 else -0.06)))
            paints.append(mix(MOSS[1], MOSS[2], rng.uniform(0, 1)) if ring < 1 else mix(MOSS[0], C["earth"], 0.35))
    faces = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for j in range(sides):
        e = (j + 1) % sides
        faces += [(1 + j, 1 + sides + j, 1 + e), (1 + e, 1 + sides + j, 1 + sides + e)]
    leaves = [make(verts, faces, MOSS[1], paints, face_out=(0, 0, 1))]
    glow = []
    places = rng.sample(range(sides), 3)
    for q, j in enumerate(places):
        p = verts[1 + j].lerp(verts[0], rng.uniform(0.05, 0.5))
        high, lean = (0.24, 0.17, 0.13)[q], Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0))
        tip = Vector((p.x, p.y, max(p.z - 0.03, 0.02))) + lean + UP * high
        tip.z = min(tip.z, 0.3)
        leaves.append(make([p + Vector((math.cos(a), math.sin(a), 0)) * 0.022 - UP * 0.05 for a in (0, 2.1, 4.2)] + [tip], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], MOSS[2], face_out=(0, 0, 1)))
        r = (0.075, 0.058, 0.045)[q]
        cap = make([tip + Vector((math.cos(a / 5 * TAU) * r, math.sin(a / 5 * TAU) * r, -0.03)) for a in range(5)] + [tip + UP * 0.05], [(a, (a + 1) % 5, 5) for a in range(5)] + [(0, 1, 2, 3, 4)], C["glow"])
        glow.append(cap)
    sprigs = []
    for i in range(22):  # short tufts on the cushions and over the border, rooted in the moss
        j = rng.randrange(sides)
        root = verts[1 + j].lerp(verts[1 + sides + j], rng.uniform(0.05, 0.45))
        out_way = Vector((root.x, root.y, 0)).normalized()
        side, way = Vector((-out_way.y, out_way.x, 0)), (out_way * 1.1 + UP * rng.uniform(0.3, 0.7) + Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0))).normalized()
        sprigs.append(make([root - side * 0.05, root + side * 0.05, root + way * rng.uniform(0.13, 0.2)], [(0, 1, 2)], MOSS[1], [MOSS[1], MOSS[1], mix(MOSS[2], C["canvas"], rng.uniform(0.1, 0.45))], face_out=(0, 0, 1)))
    return finish(mat(LEAVES, leaves + sprigs) + mat(GLOW, glow), reach=0.25, shade=0.4, ground=0.0, smooth=70)


def _tram_car():
    import tram_car2  # riveted plates, frame and couplings; `tram_car` above is the first version
    return tram_car2.tram_car()


# model: (function, most triangles)
BUILD = {
    "tram_engine": (tram_engine, 1800), "tram_car": (_tram_car, 3500), "survey_balloon": (survey_balloon, 1200), "reed_boat": (reed_boat, 900),
    "track_cart": (track_cart, 1200), "service_bot": (service_bot, 900), "star_shard": (star_shard, 60), "golden_capsule": (capsule2.golden_capsule, 3000),
    "glow_moss_a": (lambda: glow_moss(31), 120), "glow_moss_b": (lambda: glow_moss(37), 120), "glow_moss_c": (lambda: glow_moss(44), 120),
}
POINTS = {
    "tram_engine": {"Driver": (0, 0.6, 3.3), "Lamp": (0, -3.1, 1.0), "TailLight": (0, 2.9, 1.25), "WheelsOnGround": (0, 0, -0.9)},
    "tram_car": {"SeatA": (1.05, -0.5, 1.15), "SeatB": (-1.05, -0.5, 1.15), "Guest": (0, 1.5, 1.2), "Lamp": (0, 0.82, 5.4), "WheelsOnGround": (0, 0, -0.9)},
    "survey_balloon": {"Rider": (0, 0, 1.0), "Lamp": (0.2, -1.95, 1.3)},
    "reed_boat": {"Rider": (0, -1.4, 1.1), "Lamp": (0, 0.1, 5.47), "Water": (0, 0, 0)},
    "track_cart": {"Rider": (0, 0.7, 1.7), "Lamp": (0, -3.7, 1.16), "WorkLight": (0.66, -2.2, 3.75)},
    "service_bot": {"Lens": (-0.28, -1.2, 2.4), "WheelsOnGround": (0, 0, -0.2)},
}


# ---------------------------------------------------------------- pictures

def figure(x, y, z):
    """Seated player: root 1.9 above the cushion as in TrafficController."""
    shirt, skin, trousers = (0.25, 0.36, 0.5), (0.78, 0.62, 0.48), (0.2, 0.2, 0.24)
    parts = [box((x, y, z + 1.9), (1.8, 0.9, 1.9), shirt, bevel=0.1), box((x, y, z + 3.4), (1.1, 1.1, 1.1), skin, bevel=0.2)]
    parts += [box((x + s * 0.48, y - 0.9, z + 0.6), (0.85, 1.9, 0.8), trousers, bevel=0.08) for s in (-1, 1)] + [box((x + s * 1.15, y - 0.2, z + 1.9), (0.6, 0.7, 1.9), skin, (-20, 0, 0), bevel=0.08) for s in (-1, 1)]
    return parts


def animal(x, y, z):
    """Stand-in for a tiny alien, 1.3 high and 1.5 long."""
    c = (0.42, 0.5, 0.4)
    return [k.blob((x, y + 0.1, z + 0.62), (0.95, 1.3, 0.75), c, detail=2), k.blob((x, y - 0.5, z + 1.0), (0.6, 0.65, 0.6), c, detail=2)] + [rod((x + sx * 0.3, y + sy * 0.4, z + 0.5), (x + sx * 0.32, y + sy * 0.42, z), 0.12, c, 6) for sx in (-1, 1) for sy in (-1, 1)]


FLOOR = {"tram_engine": -0.9, "tram_car": -0.9, "survey_balloon": None, "reed_boat": 0.0, "service_bot": -0.2, "star_shard": -1.9, "golden_capsule": -1.7}
GUESTS = {
    "tram_engine": lambda: animal(0, 0.6, 3.3), "tram_car": lambda: figure(1.05, -0.5, 1.15) + animal(0, 1.5, 1.2), "survey_balloon": lambda: animal(0, 0, 1.0),
    "reed_boat": lambda: animal(0, -1.4, 1.1), "track_cart": lambda: animal(0, 0.7, 1.7),
}
VIEWS = {"front": (0, -1, 0.12), "front34": (0.75, -1, 0.42), "side": (1, 0.02, 0.1), "back34": (-0.7, 1, 0.55), "top": (0.25, -0.5, 1.1)}


def shot_look(ob, kind, plain=None):
    m = bpy.data.materials.new("Look")
    m.use_nodes = True
    m.use_backface_culling = kind not in (LEAVES, FABRIC)
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.5 if kind == METAL else 0.8
    if plain:
        shader.inputs["Base Color"].default_value = (*plain, 1)
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
        if kind == GLOW:
            tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.0
        if kind == GLASS:
            shader.inputs["Alpha"].default_value = 0.3
            shader.inputs["Roughness"].default_value = 0.1
            m.surface_render_method = "BLENDED"
    ob.data.materials.clear()
    ob.data.materials.append(m)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))


def pictures(name, pieces, folder, size=640):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"
    world = scene.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.66, 0.8, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.05, (1, 0.93, 0.82)
    sun.rotation_euler = (0.75, 0.2, 0.7)
    bpy.context.collection.objects.link(sun)
    camera = scene.camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.lens, camera.data.clip_start = 60, 0.02
    bpy.context.collection.objects.link(camera)
    points = [v.co for ob in pieces.values() for v in ob.data.vertices]
    low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
    middle, reach = (low + high) / 2, (high - low).length
    floor = FLOOR.get(name, 0.0)
    if floor is not None:
        bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, floor))
        shot_look(bpy.context.object, "floor", (0.03, 0.1, 0.12) if name == "reed_boat" else (0.13, 0.16, 0.075))
    for kind, ob in pieces.items():
        shot_look(ob, kind)
    if name in GUESTS:
        shot_look(k.keep(GUESTS[name](), "Guest"), "guest")
    for key, view in VIEWS.items():
        away = Vector(view).normalized() * reach * 1.72
        camera.location = middle + away
        camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x = scene.render.resolution_y = size
        scene.render.filepath = str(folder / f"{name}_{key}.png")
        bpy.ops.render.render(write_still=True)
    away = Vector(VIEWS["front34"]).normalized() * reach * 1.72  # as small as it is in the game from afar
    camera.location = middle + away
    camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x = scene.render.resolution_y = 72
    scene.render.filepath = str(folder / f"{name}_small.png")
    bpy.ops.render.render(write_still=True)


def check(name, pieces, most):
    """Budget, size, and pieces whose skin looks inwards (signed volume of every closed part)."""
    total, bad = 0, 0
    for ob in pieces.values():
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        seen = set()
        for f in bm.faces:
            if f.index in seen:
                continue
            stack, part = [f], []
            seen.add(f.index)
            while stack:
                x = stack.pop()
                part.append(x)
                for e in x.edges:
                    for y in e.link_faces:
                        if y.index not in seen:
                            seen.add(y.index)
                            stack.append(y)
            if all(len(e.link_faces) == 2 for x in part for e in x.edges):
                volume = 0
                for x in part:
                    c = [v.co for v in x.verts]
                    volume += sum(c[0].dot(c[i].cross(c[i + 1])) for i in range(1, len(c) - 1))
                bad += volume < 0
        bm.free()
        ob.data.calc_loop_triangles()
        total += len(ob.data.loop_triangles)
    points = [v.co for ob in pieces.values() for v in ob.data.vertices]
    low, high = ([round(f(p[i] for p in points), 2) for i in range(3)] for f in (min, max))
    print("TOTAL", name, total, "of", most, "OVER" if total > most else "ok", "roblox from", (-high[0], low[2], low[1]), "to", (-low[0], high[2], high[1]), "inside-out", bad, {m: len(ob.data.loop_triangles) for m, ob in pieces.items()})


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        function, most = BUILD[name]
        pieces = function()
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}"
            k.export(ob, folder / f"{ob.name}.json", {"material": OWN.get(ob.name, ROBLOX[m])})
        check(name, pieces, most)
        for key, p in POINTS.get(name, {}).items():
            print("POINT", name, key, (round(-p[0], 2), round(p[2], 2), round(p[1], 2)))
        if "--nopics" not in arguments:
            pictures(name, pieces, folder)
