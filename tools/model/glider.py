"""blender -b --factory-startup --python tools/model/glider.py -- OUT_DIR [--fast]

The player's ship: a one-seat research glider of the same make as the lander in outpost.py (bolted light plates on a dark frame,
orange accents, outside tanks). Seen from behind and above most of the time, so stern, engines and back carry the detail.

Origin = middle of the physics box (6 x 5 x 12). Front is -Y, up is +Z; in Roblox (-x, z, y), so the front is -Z there.
Pieces: glider_metal, glider_legs_metal (hidden in flight), glider_glow, glider_glass. POINTS holds the places the game needs.
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bpy
from mathutils import Matrix, Vector, noise

import kit as k
import outpost as o
from outpost import C, GLOW, METAL, TAU, beam, bolts, box, flat, lathe, make, mat, mix, panel, put, recolor, rod, tint, tube, worn

LEGS, GLASS = "legs_metal", "glass"
ROBLOX = {METAL: "Metal", LEGS: "Metal", GLOW: "Neon", GLASS: "Glass"}
CREAM, STEEL, DARK, PAINT = C["metal"], C["steel"], C["metal_dark"], C["paint"]
GUN = mix(DARK, STEEL, 0.35)

GROUND = -3.4
ENGINE_X, ENGINE_Z = 1.78, 0.1
MOUTH_Y, MOUTH_R = 6.3, 0.96
SEAT = (0, 0.5, 1.1)
LAMP = (0, -6.5, -0.4)
POINTS = {  # Blender places; the log prints them in Roblox space
    "SeatPoint": SEAT, "NozzleRight": (-ENGINE_X, MOUTH_Y, ENGINE_Z), "NozzleLeft": (ENGINE_X, MOUTH_Y, ENGINE_Z), "NoseLamp": LAMP,
}

# hull sections: y, half widths of floor, side and deck, heights of floor, lower edge, upper edge, deck
HULL = [
    (-6.2, 0.8, 1.05, 0.76, -0.95, -0.64, -0.1, 0.12),
    (-5.45, 1.15, 1.6, 1.18, -1.2, -0.75, 0.16, 0.56),
    (-4.1, 1.45, 2.1, 1.6, -1.42, -0.85, 0.46, 1.1),
    (-2.45, 1.65, 2.5, 2.08, -1.55, -0.88, 0.76, 1.72),
    (1.45, 1.7, 2.7, 2.25, -1.6, -0.88, 0.92, 2.0),
    (3.1, 1.5, 2.4, 1.7, -1.35, -0.8, 0.85, 1.6),
]


def section(y):
    """The eight corners of the hull at y, from the floor on the right counter-clockwise seen from behind."""
    for a, b in zip(HULL, HULL[1:]):
        if y <= b[0] + 1e-6:
            break
    t = (y - a[0]) / (b[0] - a[0])
    _, fl, side, deck, z0, z1, z2, z3 = [p + (q - p) * t for p, q in zip(a, b)]
    return [Vector(p) for p in ((fl, y, z0), (side, y, z1), (side, y, z2), (deck, y, z3), (-deck, y, z3), (-side, y, z2), (-side, y, z1), (-fl, y, z0))]


def stern(objects, at):
    """Turned forms are made upright; this lays them down with their top to the stern."""
    return put(objects, at, pitch=-90)


def hull_plates(y0, y1, faces, color, rng, cuts=1, colors=None, rim=0.13, amount=0.03, thick=0.11, odd=None):
    """Plates on the hull between two sections. Faces: 0 lower bevel, 1 side, 2 shoulder, 3 deck, 7 floor; both sides alike,
    except for the face `odd`: a replaced plate without paint."""
    out = []
    a, b = section(y0), section(y1)
    for f in faces:
        for i in ([f] if f in (3, 7) else [f, 6 - f]):
            quad = [a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]]
            mid = sum(quad, Vector()) / 4
            c = mix(STEEL, CREAM, 0.3) if i == odd else (colors or {}).get(f, color)
            edge = 0 if f == 0 else rim  # nobody looks at the lower bevel
            for s in range(cuts):
                p, q = s / cuts, (s + 1) / cuts
                part = [quad[0].lerp(quad[3], p), quad[1].lerp(quad[2], p), quad[1].lerp(quad[2], q), quad[0].lerp(quad[3], q)]
                out.append(panel(part, tint(c, rng, amount), thick, 0.035, 0.05, edge, out=(mid.x, 0, mid.z)))
    return out


def rib(y, wide=0.2, high=0.17, color=DARK, skip=()):
    """Frame that stands out between two rows of plates."""
    ring = section(y)
    middle = Vector((0, y, sum(p.z for p in ring) / 8))
    rows = []
    for lift, dy in ((-0.1, -wide / 2), (high, -wide / 2 + 0.04), (high, wide / 2 - 0.04), (-0.1, wide / 2)):
        row = []
        for p in ring:
            out = Vector((math.copysign(1, p.x), 0, math.copysign(0.8, p.z - middle.z)))
            row.append(p + out * lift * 0.85 + Vector((0, dy, 0)))
        rows.append(row)
    verts = [p for row in rows for p in row]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in range(3) for i in range(8) if i not in skip]
    ob = make(verts, faces, color, [color] * 8 + [worn(color)] * 16 + [color] * 8)
    return outward(ob, middle)


def outward(ob, middle):
    middle = Vector(middle)
    ob.data.update()
    if sum(p.area * p.normal.dot(p.center - middle) for p in ob.data.polygons) < 0:
        ob.data.flip_normals()
    return ob


def sheet(points, thick, color, normal, rim=0.1, back=None, bevel=0.05):
    """Free plate with two good sides."""
    n = Vector(normal).normalized()
    halves = [panel(points, color, thick / 2, 0, bevel, rim, out=n), panel(points, back or color, thick / 2, 0, bevel, rim, out=-n)]
    for ob in halves:  # `panel` darkens its foot for the gap to a wall; here that would be a stain around the edge
        for d in list(ob.data.color_attributes["Col"].data)[: len(points)]:
            d.color = (*worn(color), 1)
    return halves


def scrape(at, normal, size, seed, color=STEEL):
    """Spot where the paint is gone."""
    rng = random.Random(seed)
    n = Vector(normal).normalized()
    turn = n.to_track_quat("Z", "Y").to_matrix()
    pts = [Vector(at) + turn @ Vector((math.cos(q / 7 * TAU) * size * rng.uniform(0.4, 1), math.sin(q / 7 * TAU) * size * 0.6 * rng.uniform(0.4, 1), 0.012)) for q in range(7)]
    return make(pts, [tuple(range(7))], color, face_out=n)


# ---------------------------------------------------------------- pieces

WELL = (1.98, -2.0, 1.25, 0.78)  # half width, front, back, floor


def core():
    """Closed dark body under the plates, with the seat well let into it."""
    w, y0, y1, floor = WELL
    verts, faces = [], []
    rows = [section(s[0]) for s in HULL]
    for row in rows:
        verts += [Vector((p.x * 0.97, p.y, p.z * 0.94 if p.z < 0 else p.z - 0.07)) for p in row]  # twisted faces must not come through the plates
    top = 3
    for j in range(len(rows) - 1):
        for i in range(8):
            if i == top and j == 3:
                continue
            faces.append((j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i))
    faces += [tuple(range(8)), tuple(range(40, 48))]
    z = lambda y: section(y)[3].z
    a = len(verts)
    verts += [Vector((w, y0, z(y0))), Vector((-w, y0, z(y0))), Vector((-w, y1, z(y1))), Vector((w, y1, z(y1)))]
    verts += [Vector((s * (w - 0.1), y, floor)) for s, y in ((1, y0), (-1, y0), (-1, y1), (1, y1))]
    outer = [3 * 8 + 3, 3 * 8 + 4, 4 * 8 + 4, 4 * 8 + 3]
    for i in range(4):
        e = (i + 1) % 4
        faces += [(outer[i], outer[e], a + e, a + i), (a + i, a + e, a + 4 + e, a + 4 + i)]
    faces.append((a + 4, a + 5, a + 6, a + 7))
    return make(verts, faces, C["soot"])


def cockpit(rng):
    w, y0, y1, floor = WELL
    out, glow, glass = [], [], []
    z = lambda y: section(y)[3].z
    # padded rim around the well
    c = 0.42
    loop = [(w - c, y0), (w, y0 + c), (w, y1 - c), (w - c, y1), (c - w, y1), (-w, y1 - c), (-w, y0 + c), (c - w, y0)]
    out_loop = [(x * 1.13, y + (0.24 if y > 0 else -0.24)) for x, y in loop]
    rows = [[Vector((x, y, z(y) - 0.15)) for x, y in out_loop], [Vector((x, y, z(y) + 0.2)) for x, y in out_loop], [Vector((x * 0.985, y, z(y) + 0.24)) for x, y in loop], [Vector((x * 0.97, y * 0.98, z(y) - 0.35)) for x, y in loop]]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in range(3) for i in range(8)]
    rubber = C["rubber"]
    rim = make([p for r in rows for p in r], faces, rubber, [DARK] * 8 + [GUN] * 8 + [worn(rubber)] * 8 + [C["soot"]] * 8)
    rim.data.update()
    if sum(p.area * p.normal.z for p in rim.data.polygons) < 0:
        rim.data.flip_normals()
    out.append(rim)
    # seat: pan, back with side wings, head pad
    pad = mix(C["canvas"], C["bark"], 0.45)
    out += [box((0, 0.3, 0.92), (1.9, 1.5, 0.36), pad, bevel=0), box((0, 1.3, 2.0), (1.9, 0.3, 2.0), DARK, (-6, 0, 0), bevel=0.08), box((0, 1.14, 1.95), (1.55, 0.2, 1.7), pad, (-6, 0, 0), bevel=0.07)]
    # dashboard with one lit screen that faces the pilot
    out += [box((0, y0 + 0.12, 1.72), (3.1, 0.6, 0.62), DARK, (24, 0, 0), bevel=0)]
    glow += mat(GLOW, box((0, y0 + 0.4, 1.86), (1.0, 0.06, 0.3), C["glow"], (24, 0, 0), bevel=0))
    # windscreen: three panes in a dark frame, low enough to look over
    low = [Vector(p) for p in ((-1.95, -1.25, z(-1.25) + 0.18), (-1.2, -2.42, z(-2.42) + 0.16), (1.2, -2.42, z(-2.42) + 0.16), (1.95, -1.25, z(-1.25) + 0.18))]
    high = [Vector(p) for p in ((-1.82, -0.72, 2.72), (-1.02, -1.72, 3.0), (1.02, -1.72, 3.0), (1.82, -0.72, 2.72))]
    for i in range(3):
        quad = [low[i], low[i + 1], high[i + 1], high[i]]
        n = (quad[1] - quad[0]).cross(quad[3] - quad[0]).normalized()
        n = n if n.y < 0 else -n
        verts = [p + n * h for h in (-0.03, 0.03) for p in quad]
        glass += mat(GLASS, make(verts, [(0, 1, 2, 3), (4, 5, 6, 7)] + [(q, (q + 1) % 4, 4 + (q + 1) % 4, 4 + q) for q in range(4)], rgb_glass()))
    for a, b in zip(low, high):
        out.append(rod(a - (b - a) * 0.08, b, 0.075, DARK, 5))
    for a, b in zip(high, high[1:]):
        out.append(rod(a, b, 0.085, GUN, 5))
    for a, b in zip(low, low[1:]):
        out.append(rod(a, b, 0.11, DARK, 5))
    # roll bar behind the head, with a searchlight on one end
    bar = [(-1.72, 1.72, 1.95), (-1.6, 1.78, 2.75), (-1.05, 1.82, 3.12), (1.05, 1.82, 3.12), (1.6, 1.78, 2.75), (1.72, 1.72, 1.95)]
    out += [rod(a, b, 0.12, PAINT, 6) for a, b in zip(bar, bar[1:])]
    out += [box((s * 1.72, 1.72, 2.1), (0.5, 0.5, 0.34), DARK, bevel=0) for s in (-1, 1)]
    out += [rod((s * 0.75, 1.82, 3.08), (s * 0.95, 2.95, 2.2), 0.07, STEEL, 5) for s in (-1, 1)]
    return out, glow, glass


def rgb_glass():
    return mix(C["teal"], (0.8, 0.95, 1), 0.55)


def engines(rng):
    out, glow = [], []
    for s in (-1, 1):
        at = (s * ENGINE_X, 0, ENGINE_Z)
        n = 10
        hidden = (5, 6, 7, 8) if s > 0 else (2, 3, 4, 5)  # towards the service pack
        body = [lathe([(0.9, 2.2), (1.17, 2.7), (1.17, 4.4), (0.9, 4.95)], C["soot"], n, [GUN] + [C["soot"]] * 3, start=0.5)]
        body += o.ring_panels((1.19, 2.72), (1.21, 4.0), n, CREAM, rng, hidden, thick=0.1, amount=0.05, rim=0.1)
        body += o.ring_panels((1.21, 4.26), (1.04, 4.86), n, PAINT, rng, hidden, thick=0.09, rim=0)
        body.append(lathe([(1.12, 3.98), (1.4, 4.0), (1.4, 4.24), (1.12, 4.26)], DARK, n, [DARK, worn(DARK), worn(DARK), DARK], start=0.5))
        # bell: collar, heat colours outside, soot inside
        bell = [(0.8, 4.84), (0.94, 4.96), (0.94, 5.1), (0.74, 5.2), (0.79, 5.45), (MOUTH_R + 0.08, MOUTH_Y - 0.12), (MOUTH_R + 0.08, MOUTH_Y), (MOUTH_R, MOUTH_Y), (0.82, 5.8), (0.66, 5.35)]
        heat = [DARK, STEEL, STEEL, C["soot"], mix(C["rust"], STEEL, 0.75), mix(C["rust"], STEEL, 0.25), worn(CREAM), worn(STEEL), C["soot"], mix(C["rust"], PAINT, 0.5)]
        body.append(lathe(bell, DARK, 18, heat))
        for q in range(6):
            a = (q + 0.5) / 6 * TAU
            d = Vector((math.cos(a), math.sin(a), 0))
            body.append(beam(d * 0.78 + Vector((0, 0, 5.3)), d * 1.05 + Vector((0, 0, 6.16)), 0.1, GUN, 0.12, bevel=0))
        # plug in the middle, held by three vanes: the heat shows as a broken ring, not as an eye
        body.append(lathe([(0.34, 5.3), (0.34, 5.62), (0, 6.12)], DARK, 8, [C["soot"], worn(STEEL), DARK]))
        for q in range(3):
            a = (q / 3 + 0.25) * TAU
            d = Vector((math.cos(a), math.sin(a), 0))
            body.append(beam(d * 0.3 + Vector((0, 0, 5.52)), d * 0.72 + Vector((0, 0, 5.52)), 0.1, DARK, 0.26, bevel=0))
        out += stern(body, at)
        hot = lathe([(0.66, 5.37), (0.3, 5.34)], C["lamp"], 18, [mix(C["lamp"], PAINT, 0.6), mix(C["lamp"], (1, 1, 0.92), 0.5)])
        hot.data.update()
        if hot.data.polygons[0].normal.z < 0:
            hot.data.flip_normals()
        glow += mat(GLOW, stern(hot, at))
    return out, glow


def deck(rng):
    """Behind the pilot: tanks in cradles over the engines, between them the service pack with strapped luggage, the aerial."""
    out, glow = [], []
    tx, tz = 1.22, 1.98
    for s in (-1, 1):
        r = 0.6
        rows = [(0, 1.98, STEEL), (0.34, 2.0, STEEL), (r, 2.3, worn(CREAM)), (r, 3.28, CREAM), (r, 3.3, PAINT), (r, 3.74, PAINT), (r, 3.76, CREAM), (r, 4.5, worn(CREAM)), (0.34, 4.84, CREAM), (0.18, 4.86, GUN), (0.18, 5.0, GUN), (0, 5.0, GUN)]
        tank = [lathe([(a, z) for a, z, _ in rows], CREAM, 10, [c for *_, c in rows], start=0.5)]
        tank += [lathe([(r - 0.03, z - 0.11), (r + 0.08, z - 0.1), (r + 0.08, z + 0.1), (r - 0.03, z + 0.11)], DARK, 10, start=0.5) for z in (2.8, 4.2)]
        out += stern(tank, (s * tx, 0, tz))
        out += [tube([(s * tx, 4.95, tz), (s * tx, 5.2, tz - 0.1), (s * 0.95, 5.2, 1.45), (s * 0.5, 4.85, 1.2)], 0.085, STEEL, 5, 2)]
        out += [box((s * tx, y, 1.42), (0.9, 0.26, 0.36), DARK, bevel=0) for y in (2.8, 4.2)]
    # service pack with air vent and tail light
    out += [box((0, 3.85, 0.4), (1.2, 2.2, 2.1), STEEL, bevel=0.1, edge=True)]
    out += put(o.louvre(0.8, 1.05, 4, GUN), (0, 4.97, 0.25), yaw=180)
    glow += mat(GLOW, box((0, 4.98, 1.16), (0.66, 0.1, 0.12), PAINT, bevel=0))
    # luggage: bed roll and instrument case, each under two straps
    cloth, strap = C["canvas"], C["bark_dark"]
    roll = [lathe([(0, -0.58), (0.3, -0.56), (0.4, -0.42), (0.4, 0.42), (0.3, 0.56), (0, 0.58)], cloth, 8, [mix(cloth, strap, 0.4), cloth, cloth, cloth, cloth, mix(cloth, strap, 0.4)])]
    roll += [lathe([(0.39, z - 0.06), (0.44, z - 0.05), (0.44, z + 0.05), (0.39, z + 0.06)], strap, 8) for z in (-0.26, 0.26)]
    out += put(put(roll, roll=90), (0, 2.5, 2.1))
    out += [box((0, 3.75, 1.78), (1.02, 1.5, 0.7), mix(C["olive"], GUN, 0.3), bevel=0.09, edge=True), box((0, 3.75, 1.86), (1.07, 1.55, 0.07), DARK, bevel=0)]
    out += [box((0, y, 1.8), (1.09, 0.13, 0.78), strap, bevel=0) for y in (3.35, 4.15)]
    # whip aerial, bent back by the wind
    out += [box((1.72, 1.95, 2.1), (0.34, 0.34, 0.4), GUN, bevel=0.05), rod((1.72, 1.95, 2.25), (1.78, 2.25, 3.3), 0.05, DARK, 5, 0.04), rod((1.78, 2.25, 3.3), (1.84, 2.95, 4.3), 0.04, DARK, 5, 0.02)]
    return out, glow


def sides(rng):
    """Running boards, hand rails, hatch: one climbs in from the side."""
    out = []
    for s in (-1, 1):
        x = s * 2.72
        out += [box((x, -0.75, -0.92), (0.62, 4.3, 0.24), GUN, bevel=0.07)]
        out += [box((x + s * 0.02, y, -0.79), (0.44, 0.1, 0.05), DARK, bevel=0) for y in (-1.9, -0.85, 0.2)]
        out += [box((s * 2.5, y, -1.06), (0.7, 0.2, 0.34), DARK, bevel=0) for y in (-2.2, 0.7)]
        a, b = Vector((s * 2.5, -1.9, 1.45)), Vector((s * 2.66, 0.3, 1.6))
        out += [rod(a, b, 0.06, PAINT, 5)] + [rod(p, p - Vector((s * 0.3, 0, 0.2)), 0.05, DARK, 4) for p in (a.lerp(b, 0.06), b.lerp(a, 0.06))]
        # hatch with two hinges and a grip
        at = lambda y, z: Vector((s * (2.62 + (y + 0.75) * 0.05 + 0.1), y, z))
        out.append(panel([at(-0.72, -0.5), at(0.44, -0.5), at(0.44, 0.48), at(-0.72, 0.48)], STEEL, 0.07, 0, 0.03, 0.1, out=(s, 0, 0)))
        out += [box(tuple(at(-0.72, z) + Vector((s * 0.06, 0, 0))), (0.1, 0.16, 0.2), DARK, bevel=0) for z in (-0.28, 0.28)]
        out.append(box(tuple(at(0.24, 0) + Vector((s * 0.1, 0, 0))), (0.1, 0.1, 0.4), PAINT, bevel=0))
    # searchlight on the roll bar, right side only
    out += [box((-1.3, 1.62, 3.05), (0.5, 0.42, 0.46), DARK, bevel=0.06)]
    lit = mat(GLOW, box((-1.3, 1.4, 3.05), (0.36, 0.04, 0.32), C["lamp"], bevel=0))
    # patch and scratches
    n = Vector((0, -0.34, 0.94)).normalized()
    f = lambda x, y: Vector((x, y, 1.1 + (y + 4.1) * 0.376)) + n * 0.115
    out += [panel([f(0.25, -3.8), f(1.0, -3.75), f(0.95, -3.1), f(0.2, -3.05)], STEEL, 0.05, 0, 0.015, 0.08, out=n)]
    out += bolts([f(x, y) + n * 0.05 for x, y in ((0.35, -3.68), (0.9, -3.65), (0.85, -3.2), (0.3, -3.16))], n, 0.055)
    m = Vector((0, -0.37, 0.93)).normalized()
    g = lambda x, y: Vector((x, y, 0.56 + (y + 5.45) * 0.4)) + m * 0.115
    out += [scrape(g(-0.7, -5.15), m, 0.2, 3), scrape(g(-0.3, -4.95), m, 0.12, 4), scrape(g(0.55, -4.5), m, 0.16, 5)]
    out += [scrape((x, y, z), (-0.045 if x > 0 else 0.045, 0.032, 1), size, seed) for x, y, z, size, seed in ((3.3, 2.6, 0.752, 0.2, 6), (-3.7, 2.5, 0.778, 0.15, 7), (-3.1, 2.9, 0.734, 0.1, 8))]
    return out, lit


def wings(rng):
    out, glow = [], []
    root = [Vector((2.3, y, z)) for y, z in ((0.9, 0.3), (1.5, 0.66), (3.35, 0.6), (4.45, 0.36), (3.35, 0.02), (1.5, -0.04))]
    tip = [Vector((4.3, y, z)) for y, z in ((2.1, 0.52), (2.5, 0.74), (3.75, 0.7), (4.5, 0.56), (3.75, 0.36), (2.5, 0.32))]
    for s in (-1, 1):
        a, b = ([Vector((p.x * s, p.y, p.z)) for p in row] for row in (root, tip))
        out.append(make(a + b, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [tuple(range(6)), tuple(range(6, 12))], C["soot"]))
        for i, c, way in ((0, GUN, 1), (1, CREAM, 1), (2, PAINT, 1), (3, PAINT, -1), (4, STEEL, -1), (5, GUN, -1)):
            e = (i + 1) % 6
            out.append(panel([a[i], a[e], b[e], b[i]], tint(c, rng, 0.03), 0.07, 0.03, 0.03, 0.1 if way > 0 else 0, out=(0, 0, way)))
        # end plate, leaning out
        lean = lambda y, z: Vector((s * (4.34 + (z - 0.6) * 0.12), y, z))
        fin = [(2.15, 0.35), (2.5, 0.02), (4.55, 0.02), (4.8, 0.27), (4.8, 1.2), (2.75, 1.2), (2.15, 0.8)]
        normal = Vector((s, 0, -0.12))
        out += sheet([lean(*p) for p in fin], 0.24, CREAM, normal, rim=0.12)
        cap = [(2.74, 1.17), (4.8, 1.17), (4.8, 1.5), (4.55, 1.74), (3.5, 1.74)]
        out += sheet([lean(*p) for p in cap], 0.25, PAINT, normal, rim=0)
        out += [box(tuple(lean(4.3, 0.62)), (0.34, 0.16, 1.14), DARK, (0, math.degrees(0.12) * s, 0), bevel=0)]
        glow += mat(GLOW, box(tuple(lean(4.82, 0.9)), (0.12, 0.08, 0.34), C["lamp"], bevel=0))
    return out, glow


def nose(rng):
    out, glow = [], []
    y = -6.2
    face = [Vector((p.x, y, p.z)) for p in section(y)]
    out.append(panel(face, DARK, 0.1, 0, 0.05, 0, out=(0, -1, 0)))
    lamp = put(o.porthole(1.15, 0.46, GUN, 0.1, bars=2), (0, y - 0.16, LAMP[2]))
    out += [p for p in lamp if p.get("mat") != GLOW]
    glow += [p for p in lamp if p.get("mat") == GLOW]
    return out, glow


def legs(rng):
    """Four short legs; the sockets stay with the hull and are closed."""
    sockets, out = [], []
    for s in (-1, 1):
        for y, x, zs in ((-3.3, 1.3, -1.42), (2.2, 1.5, -1.42)):
            top = Vector((s * x, y, zs))
            foot = Vector((s * (x + 0.95), y + (-0.35 if y < 0 else 0.35), GROUND + 0.34))
            sockets.append(box(tuple(top + Vector((0, 0, -0.12))), (0.95, 1.25, 0.5), DARK, bevel=0.1))
            joint = top.lerp(foot, 0.5)
            out += [rod(top, joint, 0.3, CREAM, 6, 0.27), rod(joint + (top - joint) * 0.12, joint - (top - joint) * 0.1, 0.35, PAINT, 6), rod(joint, foot, 0.16, STEEL, 6)]
            out.append(put(lathe([(0, 0), (0.74, 0.04), (0.74, 0.16), (0.24, 0.42), (0, 0.46)], STEEL, 8, [C["earth"], C["earth"], worn(STEEL), DARK, DARK]), (foot.x, foot.y, GROUND)))
            out.append(rod(top + Vector((0, 0.9 if y < 0 else -0.9, -0.1)), joint.lerp(foot, 0.25), 0.1, GUN, 5))
    return sockets, mat(LEGS, out)


def glider():
    rng = random.Random(11)
    metal = [core()]
    low = {0: GUN}
    metal += hull_plates(-6.12, -5.52, (0, 1, 2, 3), PAINT, rng, rim=0, colors=low)
    metal += hull_plates(-5.38, -4.16, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07)
    metal += hull_plates(-4.04, -2.55, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07)
    metal += hull_plates(-2.35, 0.62, (1, 2), CREAM, rng, cuts=2, amount=0.07)
    metal += hull_plates(0.68, 1.35, (1, 2), PAINT, rng, rim=0)
    metal += hull_plates(-2.35, 1.35, (0,), GUN, rng)
    metal += hull_plates(1.55, 3.0, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07, odd=4)
    metal += hull_plates(-5.38, -2.55, (7,), GUN, rng, rim=0) + hull_plates(-2.35, 1.35, (7,), GUN, rng, rim=0) + hull_plates(1.55, 3.0, (7,), GUN, rng, rim=0)
    metal += [rib(-5.45), rib(-4.1, 0.14, 0.13), rib(-2.45, skip=(3,)), rib(1.45), rib(3.05, 0.24)]
    seat, glow, glass = cockpit(rng)
    metal += seat
    for piece in (engines, deck, sides, wings, nose):
        a, b = piece(rng)
        metal += a
        glow += b
    sockets, feet = legs(rng)
    metal += sockets

    def wear(p, c):  # soot around the nozzles, dust on the belly
        hot = (p.y - 4.9) / 1.6 + noise.noise(p * 1.3) * 0.5 if p.z < 1.5 else 0
        c = mix(c, C["soot"], 0.35 * min(max(hot, 0), 1))
        low = (0.05 - p.z) / 1.3 + noise.noise(p * 0.9) * 0.6 if p.y < 2.2 else (-0.5 - p.z) / 1.5
        c = mix(c, C["earth"], 0.38 * min(max(low, 0), 1))
        blown = (-4.0 - p.y) / 2.2 + noise.noise(p * 1.7) * 0.7  # grit on the nose
        return mix(c, mix(C["earth"], STEEL, 0.5), 0.3 * min(max(blown, 0), 1))
    recolor(flat(metal), wear)
    o.dust(feet, GROUND, GROUND + 1.0, amount=0.45)
    return o.done(metal + glow + glass + feet, reach=1.4, shade=0.5, ground=0.0, smooth=22)


# ---------------------------------------------------------------- pictures

def pilot():
    """Roblox-sized figure as the game seats it: root 1.5 above the seat point, legs forward."""
    x, y, z = SEAT
    shirt, skin, trousers = (0.25, 0.36, 0.5), (0.78, 0.62, 0.48), (0.2, 0.2, 0.24)
    parts = [box((0, y, z + 1.5), (2, 1, 2), shirt, bevel=0.1), box((0, y, z + 3.1), (1.2, 1.2, 1.15), skin, bevel=0.25)]
    parts += [box((s * 0.5, y - 1.0, z + 0.5), (0.95, 2, 0.95), trousers, bevel=0.08) for s in (-1, 1)]
    parts += [box((s * 1.5, y - 0.35, z + 1.6), (0.95, 0.95, 2), skin, (-35, 0, 0), bevel=0.08) for s in (-1, 1)]
    return k.keep(parts, "Pilot")


def look_of(ob, kind, black=False):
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
        shader.inputs["Roughness"].default_value = 0.5 if "metal" in kind else 0.8
        if kind == GLOW:
            tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.2
        if kind == GLASS:
            shader.inputs["Alpha"].default_value = 0.4
            shader.inputs["Roughness"].default_value = 0.1
            m.surface_render_method = "BLENDED"
    ob.data.materials.clear()
    ob.data.materials.append(m)


# name: camera place, target, vertical field of view, legs shown, sky
STAND, FLY = (0.5, 0.66, 0.8), (0.02, 0.03, 0.07)
VIEWS = {
    "behind": ((5.5, 15.5, 8.5), (0, 0.4, 0.5), 42, False, STAND),
    "game": ((0, 27, 8.5), (0, -18, 0), 70, False, FLY),
    "chase": ((0, 27, 8.5), (0, 0, 0.6), 24, False, FLY),
    "flight": ((7, 17, 7.5), (0, 1, 0.2), 42, False, FLY),
    "stern": ((-4.5, 15, 3.2), (0, 1, 0.4), 40, True, STAND),
    "front": ((-9.5, -14.5, 4.6), (0, 0, 0.1), 42, True, STAND),
    "side": ((19, -0.2, 1.2), (0, 0, 0.1), 42, True, STAND),
    "top": ((0, 0.6, 21), (0, 0, 0), 42, False, STAND),
    "left": ((9, 12, 6.5), (1, 2, 0.6), 30, False, STAND),
    "right": ((-9, 11, 6.5), (-1, 2, 0.6), 30, False, STAND),
    "landing": ((0, 20, 30), (0, 0, 0), 30, True, STAND),
    "belly": ((7, 11, -11), (0, 0, 0), 46, False, STAND),
    "cockpit": ((3.2, 7.5, 7.2), (0, 0, 1.6), 42, False, STAND),
}


def pictures(pieces, folder, names, size=(1100, 820)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    world = scene.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    sky = world.node_tree.nodes["Background"]
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.angle, sun.data.color = 0.05, (1, 0.93, 0.82)
    sun.rotation_euler = (0.75, 0.25, 0.55)
    bpy.context.collection.objects.link(sun)
    camera = scene.camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.sensor_fit = "VERTICAL"
    bpy.context.collection.objects.link(camera)
    man = pilot()
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, GROUND))
    floor = bpy.context.object
    k._paint(floor, [(0.4, 0.44, 0.31)] * 4)
    flames = []  # as the game draws them: an egg around the mouth
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(s * ENGINE_X, MOUTH_Y + 1.0, ENGINE_Z), scale=(0.7, 3.2, 0.7))
        flames.append(bpy.context.object)
        k._paint(flames[-1], [(1, 0.75, 0.47)] * len(flames[-1].data.vertices))
        look_of(flames[-1], GLOW)
    ships = {**pieces, "pilot": man}
    for black in (False, True):
        for kind, ob in {**ships, "floor": floor}.items():
            look_of(ob, kind, black)
        for name in names:
            place, target, view, standing, color = VIEWS[name]
            if black and name not in ("behind", "side", "top", "stern"):
                continue
            pieces[LEGS].hide_render = not standing
            floor.hide_render = black or not standing
            for fire in flames:
                fire.hide_render = black or name not in ("game", "flight")
            pieces[GLASS].hide_render = black
            sky.inputs[0].default_value = (1, 1, 1, 1) if black else (*color, 1)
            sky.inputs[1].default_value = 1.0 if black or color == FLY else 0.65
            if color == FLY and not black:
                sky.inputs[1].default_value = 3.0
            sun.data.energy = 3.4
            camera.data.angle = math.radians(view)
            camera.location = place
            way = Vector(target) - Vector(place)
            camera.rotation_euler = way.to_track_quat("-Z", "Y").to_euler()
            if name == "top":
                camera.rotation_euler = (0, 0, 0)
                camera.location = (0, 0, 21)
            scene.render.resolution_x, scene.render.resolution_y = (440, 328) if black else (1600, 900) if name in ("game", "chase") else size
            scene.render.filepath = str(folder / (f"black_{name}.png" if black else f"{name}.png"))
            bpy.ops.render.render(write_still=True)


MODELS = {f"glider_{m}": (lambda m=m: glider()[m]) for m in ROBLOX}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    target = Path(arguments[0])
    target.mkdir(parents=True, exist_ok=True)
    k.reset()
    made = glider()
    total = 0
    for kind, piece in made.items():
        piece.name = f"glider_{kind}"
        k.export(piece, target / f"glider_{kind}.json", {"material": ROBLOX[kind]})
        total += len(piece.data.loop_triangles)
        points = [v.co for v in piece.data.vertices]
        low, high = ([round(f(p[i] for p in points), 2) for i in range(3)] for f in (min, max))
        print("SPAN", kind, "roblox", [-high[0], low[2], low[1]], "to", [-low[0], high[2], high[1]])
    print("TOTAL", total)
    for key, p in POINTS.items():
        print("POINT", key, (round(-p[0], 2), round(p[2], 2), round(p[1], 2)))
    if "--nopics" not in arguments:
        pictures(made, target, [a for a in arguments[1:] if a in VIEWS] or list(VIEWS))
