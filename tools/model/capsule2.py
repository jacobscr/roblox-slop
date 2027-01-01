"""The golden capsule (main prize of the shard hunt) as a small pressure capsule in the kit style: gold foil between steel bands, white
plates on the shoulder, a bolted porthole with a lit sample behind it, latches, gas bottle, a worn belt and a tag.

kit_move.py registers it under the old name: blender -b --factory-startup --python tools/model/kit_move.py -- OUT_DIR golden_capsule
Origin = middle, 2 high (z -1 .. 1), porthole looks to -Y. Pieces as before: metal, glass, glow.
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

import glider as g
import kit as k
import outpost as o
import rockets as r
from outpost import C, GLOW, METAL, TAU, box, flat, lathe, make, mat, mix, panel, put, recolor, rgb, rod, tint, tube, worn

GLASS = "glass"
GOLD, GOLD_LIGHT, GOLD_DARK = rgb(255, 158, 50), rgb(255, 204, 100), rgb(208, 104, 42)
CREAM, STEEL, DARK, PAINT, SOOT, LAMP = mix(C["metal"], (1, 1, 1), 0.3), C["steel"], C["metal_dark"], C["paint"], C["soot"], C["lamp"]
STRAP, UP = mix(C["canvas"], C["bark"], 0.25), Vector((0, 0, 1))
R = 0.55  # barrel
WINDOW = Vector((0, 0, -0.05))  # axis of the porthole, along Y
HOLE = 0.27


def spot(a, z, radius=R):
    """Point on the barrel; a in degrees, 270 = front, 90 = back."""
    a = math.radians(a)
    return Vector((math.cos(a) * radius, math.sin(a) * radius, z))


def facing(a):
    return spot(a, 0, 1)


def on_wall(objects, a, z, radius=R):
    """Puts pieces built at the origin, looking to -Y, onto the barrel at the angle a."""
    return put(flat(objects), spot(a, z, radius), yaw=a + 90)


def foil(low, high, columns=24, rows=6):
    """Crinkled gold foil between two bands, every crease a hard edge, with a round hole for the porthole."""
    rng = random.Random(3)
    verts = []
    for i in range(rows + 1):
        v, rim = i / rows, i in (0, rows)
        for j in range(columns):
            a = (j + (0.5 if i % 2 else 0) + (0 if rim else rng.uniform(-0.28, 0.28))) / columns * TAU
            lift = 0.0 if rim else rng.uniform(-0.004, 0.026)
            verts.append(Vector((math.cos(a) * (R + lift), math.sin(a) * (R + lift), low + (high - low) * (v + (0 if rim else rng.uniform(-0.03, 0.03))))))
    near = [p.y < 0 and math.hypot(p.x - WINDOW.x, p.z - WINDOW.z) < HOLE + 0.05 for p in verts]
    faces = []
    for i in range(rows):
        for j in range(columns):
            e, s = (j + 1) % columns, i % 2
            a, b, c, d = i * columns + j, i * columns + e, (i + 1) * columns + e, (i + 1) * columns + j
            faces += [t for t in (((a, b, c), (a, c, d)) if s else ((a, b, d), (b, c, d))) if not all(near[q] for q in t)]
    for q, p in enumerate(verts):  # the edge of the hole lies under the frame
        if near[q]:
            d = Vector((p.x - WINDOW.x, 0, p.z - WINDOW.z)).normalized() * (HOLE + 0.045)
            p.x, p.z = WINDOW.x + d.x, WINDOW.z + d.z
            p.y = -math.sqrt(R * R - p.x * p.x)
    own, paints = [], []
    for t in faces:  # every facet has its own corners: foil has no soft shading
        pts = [verts[q] for q in t]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        mid = sum(pts, Vector()) / 3
        t_ = n.z * 1.6 + rng.uniform(-0.35, 0.35) + 0.1 * noise.noise(mid * 3)
        c = mix(GOLD, GOLD_LIGHT, min(t_, 0.85)) if t_ > 0 else mix(GOLD, GOLD_DARK, min(-t_, 0.8))
        own += pts
        paints += [c] * 3
    ob = make(own, [(i, i + 1, i + 2) for i in range(0, len(own), 3)], GOLD, paints, face_out=None, name="Foil")
    for f in ob.data.polygons:
        if f.normal.dot(Vector((f.center.x, f.center.y, 0))) < 0:
            f.flip()
    ob.data.update()
    return ob


def tapes():
    """Smooth strips of tape over the seams of the foil, pressed down with flat buttons."""
    out = []
    for a in (30, 128, 186, 238):
        pts = [spot(a + s * 3.4, z, R + 0.027) for z in (-0.5, 0.37) for s in (-1, 1)]
        out.append(make(pts, [(0, 1, 3, 2)], GOLD_LIGHT, [mix(GOLD_LIGHT, GOLD, 0.75)] * 2 + [mix(GOLD_LIGHT, GOLD, 0.45)] * 2, face_out=facing(a)))
        if a == 128:
            out.append(r.rivets([spot(a, z, R + 0.025) for z in (-0.35, -0.05, 0.25)], facing(a), 0.02, GOLD_DARK))
    return out


def band(z, half, grow, color, sides=16, radius=R):
    return lathe([(radius - 0.03, z - half), (radius + grow, z - half * 0.8), (radius + grow, z + half * 0.8), (radius - 0.03, z + half)], color, sides, [mix(color, SOOT, 0.4), worn(color), worn(color), mix(color, SOOT, 0.2)])


def latch(a, z):
    """Over-centre latch across the joint of the lid: two lugs, a bow, an orange lever."""
    return on_wall([box((0, -0.05, -0.1), (0.15, 0.08, 0.1), DARK, bevel=0), box((0, -0.045, 0.11), (0.13, 0.08, 0.06), DARK, bevel=0), box((0, -0.1, 0.0), (0.09, 0.035, 0.25), PAINT, (7, 0, 0), bevel=0),
                    rod((-0.06, -0.085, 0.11), (0.06, -0.085, 0.11), 0.02, STEEL, 4), rod((-0.05, -0.075, -0.1), (0.05, -0.075, -0.1), 0.026, worn(STEEL), 4)], a, z)


def porthole():
    """Bolted frame, deep dark well behind it, the sample on its holder. Axis along -Y."""
    metal, deep = [], 0.42
    ring = lathe([(0.355, -0.05), (0.355, 0.17), (0.338, 0.197), (0.295, 0.2), (HOLE, 0.165), (HOLE, -0.02)], STEEL, 18, [DARK, STEEL, worn(STEEL), worn(CREAM), DARK, SOOT])
    warm = mix(LAMP, PAINT, 0.3)
    # the well starts inside the frame and is wider than its edge: no slit between the two
    well = lathe([(HOLE + 0.014, 0.03), (HOLE * 0.99, -deep * 0.5), (HOLE * 0.8, -deep), (0, -deep)], SOOT, 12, [SOOT, mix(SOOT, warm, 0.25), mix(SOOT, warm, 0.5), mix(SOOT, warm, 0.8)])
    well.data.update()
    if sum(p.normal.z for p in well.data.polygons if p.center.z < -deep * 0.9) < 0:
        well.data.flip_normals()
    metal += [ring, well]
    metal.append(r.rivets([(math.cos((q + 0.5) / 8 * TAU) * 0.317, math.sin((q + 0.5) / 8 * TAU) * 0.317, 0.197) for q in range(8)], UP, 0.027, mix(STEEL, DARK, 0.5)))
    for s in (-1, 1):  # holder: two clips, one above, one below (Y here is up once it is turned)
        metal += [rod((0, s * 0.265, -0.16), (0, s * 0.15, -0.16), 0.028, GOLD_DARK, 5), lathe([(0, -0.02), (0.08, -0.02), (0.07, 0.02), (0, 0.02)], GOLD, 6)]
        metal[-1].data.transform(Matrix.Translation((0, s * 0.155, -0.16)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    pane = lathe([(0, 0.168), (HOLE * 0.6, 0.158), (HOLE, 0.13)], mix(g.rgb_glass(), DARK, 0.6), 14)
    pane.data.update()
    if sum(p.normal.z for p in pane.data.polygons) < 0:
        pane.data.flip_normals()
    sample = make([(0, 0.165, -0.16)] + [(math.cos((q + 0.3) / 6 * TAU) * w, y, -0.16 + math.sin((q + 0.3) / 6 * TAU) * w) for y, w in ((0.06, 0.085), (-0.05, 0.1)) for q in range(6)] + [(0.01, -0.165, -0.16)],
                  [(0, 1 + (q + 1) % 6, 1 + q) for q in range(6)] + [(1 + q, 1 + (q + 1) % 6, 7 + (q + 1) % 6, 7 + q) for q in range(6)] + [(13, 7 + q, 7 + (q + 1) % 6) for q in range(6)],
                  LAMP, [mix(LAMP, PAINT, 0.5)] + [mix(LAMP, (1, 1, 0.9), 0.45)] * 6 + [LAMP] * 6 + [mix(LAMP, PAINT, 0.5)])
    turn = lambda obs: put(obs, (WINDOW.x, -0.44, WINDOW.z), pitch=90)
    return turn(metal), turn([sample]), turn([pane])


def bottle():
    """Gas bottle in two clamps on the right, its line goes up to the collar."""
    at = spot(0, -0.1, R + 0.135)
    rows = [(0, -0.36, DARK), (0.07, -0.34, CREAM), (0.115, -0.26, CREAM), (0.115, 0.16, CREAM), (0.115, 0.165, PAINT), (0.05, 0.29, PAINT), (0.045, 0.37, STEEL)]
    parts = put([lathe([(a, z) for a, z, _ in rows], CREAM, 10, [c for *_, c in rows])], at)
    for z in (-0.28, 0.02):
        parts += put([lathe([(0.105, -0.035), (0.135, 0), (0.105, 0.035)], DARK, 10, [DARK, worn(DARK), DARK]), box((-0.13, 0, 0), (0.1, 0.1, 0.07), DARK, bevel=0)], (at.x, at.y, at.z + z + 0.02))
    parts += [box((at.x, 0, at.z + 0.34), (0.06, 0.12, 0.05), PAINT, bevel=0)]
    parts.append(tube([(at.x, 0, at.z + 0.36), (at.x - 0.01, 0, 0.42), (at.x - 0.12, 0, 0.6), (0.42, 0, 0.74), (0.24, 0, 0.8)], 0.02, GOLD_DARK, 4, 2))
    return parts


def belt():
    """Canvas belt around the lower barrel, buckled left of the porthole, its worn end hangs down."""
    low, high, n = -0.57, -0.475, 16
    verts, paints, faces = [], [], []
    for z, grow in ((low, 0.012), (low + 0.008, 0.043), (high - 0.008, 0.043), (high, 0.012)):
        for j in range(n):
            a = j / n * TAU
            sag = 0.012 * math.sin(a * 3 + 1)
            verts.append(Vector((math.cos(a) * (R + grow), math.sin(a) * (R + grow), z + sag)))
            paints.append(mix(STRAP, C["bark_dark"], 0.35 if grow < 0.02 else 0.18 + 0.3 * noise.noise(verts[-1] * 7)))
    for i in range(3):
        faces += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    ob = make(verts, faces, STRAP, paints)
    frame = [box((0, -0.045, s * 0.065), (0.16, 0.03, 0.025), GOLD_DARK, bevel=0) for s in (-1, 1)] + [box((s * 0.07, -0.045, 0), (0.025, 0.03, 0.13), GOLD_DARK, bevel=0) for s in (-1, 1)]
    w, pts = 0.042, [(0.03, -0.05, 0.0), (0.09, -0.062, -0.05), (0.13, -0.085, -0.15), (0.15, -0.075, -0.27)]
    tail, tones = [], []
    for i, (x, y, z) in enumerate(pts):
        side = Vector((0.5, 0, 0.86)) if i == 0 else Vector((0.9, 0, 0.42)) if i == 1 else Vector((1, 0, 0.1 if i == 2 else 0.5))
        for d in (-0.007, 0.007):
            tail += [Vector((x, y + d, z)) - side * w, Vector((x, y + d, z)) + side * w]
            tones += [mix(STRAP, C["bark_dark"], 0.4 if i == 3 else 0.15)] * 2
    sides = [(0, 1, 3, 2), (12, 14, 15, 13)]
    for i in range(3):
        q = i * 4
        sides += [(q, q + 4, q + 5, q + 1), (q + 2, q + 3, q + 7, q + 6), (q, q + 2, q + 6, q + 4), (q + 1, q + 5, q + 7, q + 3)]
    return [ob] + on_wall(frame + [make(tail, sides, STRAP, tones)], 205, (low + high) / 2)


def tag():
    """Worn orange tag on a wire loop below the upper band: pale and dark stripe, lower end bent away from the foil, a corner gone."""
    bend = lambda x, z: -0.03 - 0.3 * max(-z, 0) ** 1.5 - 0.12 * x * x
    low = mix(PAINT, C["bark_dark"], 0.3)
    rows = [(0.17, -0.04, 0.04, PAINT), (0.1, -0.1, 0.1, PAINT), (0.05, -0.1, 0.1, CREAM), (-0.02, -0.1, 0.1, PAINT), (-0.085, -0.1, 0.1, DARK), (-0.115, -0.1, 0.1, low), (-0.185, -0.095, 0.05, None)]
    verts, tones, faces = [], [], []
    for (z0, a0, b0, c), (z1, a1, b1, _) in zip(rows, rows[1:]):  # every stripe has its own corners, so the colours do not run
        n = len(verts)
        verts += [(x, bend(x, z) + d, z) for d in (-0.008, 0.008) for x, z in ((a0, z0), (b0, z0), (b1, z1), (a1, z1))]
        tones += [worn(c), c, c, mix(c, CREAM, 0.15)] + [low] * 4
        faces += [(n, n + 3, n + 2, n + 1), (n + 4, n + 5, n + 6, n + 7), (n, n + 4, n + 7, n + 3), (n + 1, n + 2, n + 6, n + 5)]
        faces += [(n, n + 1, n + 5, n + 4)] if z0 == 0.17 else [(n + 3, n + 7, n + 6, n + 2)] if c == low else []
    plate = make(verts, faces, PAINT, tones)
    eye = put([lathe([(0.012, 0), (0.028, 0.0), (0.028, 0.008), (0.012, 0.008)], STEEL, 6)], (0, bend(0, 0.125) - 0.006, 0.125), pitch=90)
    wire = [rod((0.0, bend(0, 0.125) - 0.016, 0.125), (0.0, -0.062, 0.26), 0.009, STEEL, 4), rod((0.0, -0.062, 0.258), (0.0, 0.0, 0.3), 0.009, STEEL, 4), rod((0.0, bend(0, 0.125) + 0.02, 0.125), (0.0, -0.062, 0.26), 0.009, STEEL, 4)]
    return on_wall([plate] + eye + wire, 212, 0.06, R + 0.035)


def gauge():
    """Sight glass on the back: shows how full the capsule still is, and gives the rear its light."""
    parts = [box((0, -0.03, 0), (0.24, 0.1, 0.62), DARK, bevel=0.018), box((0, -0.075, 0), (0.15, 0.05, 0.5), CREAM, bevel=0)]
    parts += [box((0, -0.115, z), (0.17, 0.08, 0.035), STEEL, bevel=0) for z in (-0.2, 0.0, 0.2)]
    parts.append(r.rivets([(x, -0.08, z) for x in (-0.095, 0.095) for z in (-0.275, 0.275)], (0, -1, 0), 0.016, STEEL))
    lit = [rod((0, -0.108, -0.215), (0, -0.108, 0.215), 0.032, LAMP, 8)]
    recolor(lit, lambda p, c: mix(LAMP, PAINT, 0.45) if p.z > 0 else mix(LAMP, (1, 1, 0.9), 0.3))
    return on_wall(parts, 90, -0.05), on_wall(lit, 90, -0.05)


def lid(rng):
    """Shoulder of white plates on a dark cone, collar with the hatch, a grab bow over it."""
    low, high, n = (0.545, 0.5), (0.335, 0.745), 9
    parts = [lathe([(0.545, 0.38), (0.545, 0.5), (0.325, 0.75)], SOOT, 14, [SOOT, DARK, SOOT])]
    at = lambda i, q: Vector((math.cos((i + 0.2) / n * TAU) * q[0], math.sin((i + 0.2) / n * TAU) * q[0], q[1]))
    for i in range(n):
        quad = [at(i, low), at(i + 1, low), at(i + 1, high), at(i, high)]
        middle = sum(quad, Vector()) / 4
        out = Vector((middle.x, middle.y, 0.45))
        parts.append(panel(quad, PAINT if i == 5 else STEEL if i == 2 else tint(CREAM, rng, 0.05), 0.03, 0.008, 0.008, 0, out=out))
        side = (quad[2] - quad[1]).cross(quad[0] - quad[1]).normalized()
        side = side if side.dot(out) > 0 else -side
        parts.append(r.rivets([quad[0].lerp(quad[1], t).lerp(middle, 0.2) + side * 0.03 for t in ((0.14, 0.86) if i % 3 else (0.14,))], side, 0.016, STEEL))
    parts.append(lathe([(0.32, 0.735), (0.345, 0.755), (0.335, 0.81), (0.285, 0.815), (0.285, 0.85), (0.265, 0.862), (0.17, 0.866), (0.168, 0.867), (0.1, 0.87), (0.09, 0.9), (0, 0.905)], DARK, 13, [DARK, STEEL, worn(STEEL), DARK, PAINT, worn(PAINT), PAINT, DARK, DARK, worn(STEEL), STEEL]))
    bow = [(-0.24, 0, 0.8), (-0.225, 0, 0.91), (-0.15, 0, 0.98), (0.15, 0, 0.98), (0.225, 0, 0.91), (0.24, 0, 0.8)]
    loop = [rod(Vector(a), Vector(b), 0.022, worn(GOLD_DARK), 4) for a, b in zip(bow, bow[1:])] + [box((s * 0.24, 0, 0.83), (0.07, 0.08, 0.07), DARK, bevel=0) for s in (-1, 1)]
    return parts + put(loop, yaw=35)


def golden_capsule():
    rng = random.Random(12)
    metal = [foil(-0.66, 0.38)]
    # closed body under everything; the foil ends in the two bands
    metal += [band(-0.67, 0.05, 0.035, STEEL), band(0.4, 0.045, 0.035, STEEL), lathe([(0.52, 0.455), (0.582, 0.47), (0.582, 0.488), (0.53, 0.5)], DARK, 16, [SOOT, DARK, worn(DARK), DARK])]
    metal.append(lathe([(0.52, -0.69), (0.52, -0.79), (0.63, -0.805), (0.635, -0.85), (0.5, -0.945), (0.2, -1.0), (0, -1.0)][::-1], DARK, 16,
                       [mix(C["rust"], SOOT, 0.5), mix(C["rust"], SOOT, 0.4), mix(SOOT, C["rust"], 0.3), worn(STEEL), DARK, SOOT, SOOT]))
    for a in (30, 150, 270):  # bumpers between heat shield and band
        metal += on_wall([box((0, 0.0, 0), (0.12, 0.08, 0.13), STEEL, bevel=0)], a + 12, -0.765)
    for a in (318, 162, 52):
        metal += latch(a, 0.42)
    frame, sample, pane = porthole()
    metal += frame + tapes() + bottle() + belt() + tag() + lid(rng)
    back, lit = gauge()
    metal += back
    metal += [rod((-0.2, 0.28, 0.66), (-0.23, 0.33, 0.86), 0.022, DARK, 5), rod((-0.23, 0.33, 0.86), (-0.27, 0.4, 1.0), 0.009, STEEL, 4, 0.005)]  # short aerial

    def wear(p, c):
        """Soot from the way down on the shield, dust in the lower folds."""
        t = min(max((-0.6 - p.z) / 0.4, 0), 1) * (0.5 + noise.noise(p * 5))
        c = mix(c, SOOT, 0.45 * min(max(t, 0), 1))
        d = noise.noise(p * 3.1 + Vector((4, 2, 1))) + 0.2
        return mix(c, C["earth"], 0.16 * min(max(d, 0), 1))
    recolor(metal, wear)
    solid = clean(mat(METAL, metal) + mat(GLOW, sample + lit), reach=0.28, shade=0.45, ground=0.0, smooth=24)
    return {**solid, **clean(mat(GLASS, pane), reach=0.1, shade=0.0, ground=0.0, smooth=60)}


def clean(parts, **how):
    """outpost.done without points that belong to no face."""
    for ob in flat(parts):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    return o.done(parts, **how)
