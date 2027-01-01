"""blender -b --factory-startup --python tools/model/rockets.py -- OUT_DIR hopper|ranger|ring [views ...] [--nopics]

The player's other three ships, same maker as glider.py (tier 1, "Scout", untouched): bolted light plates on a dark frame, orange
only as warning colour, outside tanks, honest mechanics. Templates: docs/konzept-art/rocket_0, _2, _3 (tools/concept/rocket.mjs).
Same contract as the glider in all ships: origin = middle of the physics box (6 x 5 x 12), ground at y = -3.4, seat point (0, 1.1, 0.5).
Front is -Y here and -Z in Roblox; concept (x, y, z) = Blender (x, -z, y).

Pieces: <ship>_metal, _legs_metal (hidden in flight), _glow, _glass. Ring cruiser also _wheel_metal, _wheel_glow (turn around the
axis in the points file) and _dish_metal (turns around its pivot). All pieces share the ship's origin.

Where the models leave the templates, and why:
- All: seat cushion in the glider's canvas instead of orange (orange only warns), service hatch, keel pipe and drain on the belly.
- Hopper: windscreen 0.4 further forward and the frame behind it at y -1.9 instead of -1.2, so that the pilot's legs fit behind the
  pane; engine 0.4 further back and a slim feed line, so that one sees through the stern; ball tanks 0.2 further out, clear of the
  truss, in level rings with a gauge (upright straps made eyes of them from behind); the ladder hangs on a step plate and folds away with the legs; lettering only on the left side.
- Ranger: fin 0.35 lower, because the chase camera looks exactly over it; third engine 0.1 higher and slimmer, to clear the two
  below; boosters with a filler pipe instead of a dark round cap (from the front two dark caps looked like eyes); hatch in front of
  the wing instead of under it; the probe sits above the lamp on a bracket; luggage beside the fin; a small light at the front of each wing tip.
- Ring cruiser: machine house behind the pilot and four struts carry the axle; small engines one up, two down (the other way round
  the stern was a face) and further out, clear of the large one; dish smaller, 0.6 higher and further back, clear of roll bar and
  wheel at every bearing (not below 25 degrees, there it meets its mast), without a light; side tanks lower and quite outside the hull, each with a feed line; orange bands on five of the
  eight cabins, dark ones on three, every cabin fitted out differently, no paired windows; ring 0.05 smaller for clearance above the ground.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bpy
from mathutils import Euler, Matrix, Vector, noise

import glider as g
import kit as k
import outpost as o
from glider import CREAM, DARK, GROUND, GUN, PAINT, SEAT, STEEL, hull_plates, outward, scrape, section, sheet, stern
from outpost import C, GLOW, METAL, TAU, beam, bolts, box, flat, lathe, make, mat, mix, panel, put, recolor, rod, tint, tube, worn

LEGS, GLASS = "legs_metal", "glass"
SOOT, RUBBER, PAD = C["soot"], C["rubber"], mix(C["canvas"], C["bark"], 0.45)
BOX = (6, 5, 12)  # physics box of the flight code, Roblox x, y, z
SCOUT = {y: row for y, *row in g.HULL}  # the frames of the glider; the larger ships are built on the same ones
UP = Vector((0, 0, 1))
BELLY = mix(STEEL, CREAM, 0.5)


def frame(y):
    return (y, *SCOUT[y])


# ---------------------------------------------------------------- parts all ships share

def hull_core(rows, well, seat_row):
    """Closed dark body under the plates with the seat well let into the deck between frame `seat_row` and the next."""
    g.HULL = rows
    w, y0, y1, floor = well
    n = len(rows)
    verts = [Vector((p.x * 0.97, p.y, p.z * 0.94 if p.z < 0 else p.z - 0.07)) for row in rows for p in section(row[0])]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in range(n - 1) for i in range(8) if not (i == 3 and j == seat_row)]
    faces += [tuple(range(8)), tuple(range((n - 1) * 8, n * 8))]
    z = lambda y: section(y)[3].z
    a = len(verts)
    verts += [Vector((w, y0, z(y0))), Vector((-w, y0, z(y0))), Vector((-w, y1, z(y1))), Vector((w, y1, z(y1)))]
    verts += [Vector((s * (w - 0.1), y, floor)) for s, y in ((1, y0), (-1, y0), (-1, y1), (1, y1))]
    j = seat_row
    outer = [j * 8 + 3, j * 8 + 4, (j + 1) * 8 + 4, (j + 1) * 8 + 3]
    for i in range(4):
        e = (i + 1) % 4
        faces += [(outer[i], outer[e], a + e, a + i), (a + i, a + e, a + 4 + e, a + 4 + i)]
    faces.append((a + 4, a + 5, a + 6, a + 7))
    return make(verts, faces, SOOT)


def rib(y, *more, **options):
    """The glider's frame, its inner edges drawn into the dark body: seen from below no slit stays open beside it."""
    ob = g.rib(y, *more, **options)
    ring = section(y)
    middle = sum((p.z for p in ring), 0.0) / 8
    for i in (*range(8), *range(24, 32)):
        v = ob.data.vertices[i]
        v.co.x, v.co.z = v.co.x * 0.9, middle + (v.co.z - middle) * 0.88
    ob.data.update()
    return ob


def nose_floor(y0, y1, rng):
    """Riveted plate under the bow."""
    out = hull_plates(y0, y1, (7,), BELLY, rng)
    a, b = section(y0), section(y1)
    pts = [Vector((s * (p.x - 0.14), p.y + d, p.z - 0.115)) for p, d in ((a[0], 0.13), (b[0], -0.13)) for s in (-1, 0, 1)]
    return out + [rivets(pts, (0, 0, -1), 0.05)]


def skin(y, z, s, lift=0.0):
    """Point on the outside of the upright side plates; s = 1 is +x."""
    return Vector((s * (section(y)[1].x + 0.11 + lift), y, z))


def rivets(points, normal, radius=0.045, color=None):
    """Low round heads, one mesh, no hidden undersides."""
    n = Vector(normal).normalized()
    turn = n.to_track_quat("Z", "Y").to_matrix()
    verts, faces, paints = [], [], []
    c = color or mix(STEEL, CREAM, 0.25)
    for p in points:
        i = len(verts)
        for r, h in ((radius, -0.01), (radius * 0.72, radius * 0.6)):
            verts += [Vector(p) + turn @ Vector((math.cos(q / 5 * TAU) * r, math.sin(q / 5 * TAU) * r, h)) for q in range(5)]
        paints += [mix(c, DARK, 0.45)] * 5 + [worn(c)] * 5
        faces += [(i + q, i + (q + 1) % 5, i + 5 + (q + 1) % 5, i + 5 + q) for q in range(5)] + [tuple(range(i + 5, i + 10))]
    return make(verts, faces, c, paints, face_out=n, name="Rivets")


def plate_rivets(y0, y1, face, sides=(-1, 1), count=4, inset=0.16, lift=0.115):
    """A row of heads along both cross edges of a hull plate. Faces as in `hull_plates` (1 side, 2 shoulder, 3 deck)."""
    out = []
    for s in sides if face != 3 else (1,):
        pts, normal = [], None
        for y in (y0 + inset, y1 - inset):
            ring = section(y)
            a, b = ring[face], ring[(face + 1) % 8]
            n = Vector((b.z - a.z, 0, a.x - b.x)).normalized()
            n = n if n.dot(Vector((a.x + b.x, 0, a.z + b.z))) > 0 else -n
            for i in range(count):
                p = a.lerp(b, (i + 0.5) / count) + n * lift
                pts.append(Vector((p.x * s, p.y, p.z)))
            normal = Vector((n.x * s, 0, n.z))
        out.append(rivets(pts, normal))
    return out


def bell(y, mouth, rng, sides=16, ribs=6, vanes=3):
    """Engine bell on a nacelle that ends at y: collar, heat colours outside, soot inside, hot ring around a dark plug. Upright, for `stern`.
    Returns parts, glow, place of the mouth."""
    s = mouth / g.MOUTH_R
    at = lambda rows: [(r * s, y + (z - 4.95) * s) for r, z in rows]
    heat = rng.uniform(0.15, 0.4)
    rows = at([(0.8, 4.8), (0.94, 4.96), (0.94, 5.1), (0.74, 5.2), (0.79, 5.45), (1.04, 6.18), (1.04, 6.3), (0.96, 6.3), (0.82, 5.8), (0.66, 5.35)])
    colors = [DARK, STEEL, STEEL, SOOT, mix(C["rust"], STEEL, 0.75), mix(C["rust"], STEEL, heat), worn(CREAM), worn(STEEL), SOOT, mix(C["rust"], PAINT, 0.5)]
    out = [lathe(rows, DARK, sides, colors)]
    for q in range(ribs):
        a = (q + 0.5) / ribs * TAU
        d = Vector((math.cos(a), math.sin(a), 0))
        out.append(beam(d * 0.78 * s + UP * (y + 0.35 * s), d * 1.05 * s + UP * (y + 1.21 * s), 0.1 * s, GUN, 0.12 * s, bevel=0))
    out.append(lathe(at([(0.34, 5.3), (0.34, 5.62), (0, 6.12)]), DARK, 8, [SOOT, worn(STEEL), DARK]))
    for q in range(vanes):
        a = (q / vanes + 0.25) * TAU
        d = Vector((math.cos(a), math.sin(a), 0))
        out.append(beam(d * 0.3 * s + UP * (y + 0.57 * s), d * 0.72 * s + UP * (y + 0.57 * s), 0.1 * s, DARK, 0.26 * s, bevel=0))
    hot = lathe(at([(0.66, 5.37), (0.3, 5.34)]), C["lamp"], sides, [mix(C["lamp"], PAINT, 0.6), mix(C["lamp"], (1, 1, 0.92), 0.5)])
    hot.data.update()
    if hot.data.polygons[0].normal.z < 0:
        hot.data.flip_normals()
    return out, mat(GLOW, hot), y + 1.35 * s


def motor(at, r, y0, y1, mouth, rng, hidden=(), n=10, sides=16, rows=1, odd=None, ribs=6):
    """Nacelle of plates with an orange row before the flange, then the bell. Lies along Y at (x, z). Facet 0 is the top one."""
    a, b, c, d = y0 + 0.42 * r, y1 - 0.86 * r, y1 - 0.6 * r, y1 - 0.07 * r
    body = [lathe([(r * 0.62, y0), (r * 0.97, a), (r * 0.97, c + 0.1), (r * 0.76, y1)], SOOT, n, [GUN, GUN, SOOT, SOOT], start=0.5)]
    for i in range(rows):
        p, q = a + 0.03 + (b - a) * i / rows, a + 0.03 + (b - a) * (i + 1) / rows - (0.05 if i < rows - 1 else 0)
        body += o.ring_panels((r, p), (r * 1.02, q), n, CREAM, rng, hidden, {odd: mix(STEEL, CREAM, 0.3)} if odd is not None and i == 0 else None, thick=0.09, amount=0.06, rim=0.1)
    body += o.ring_panels((r * 1.02, c + 0.02), (r * 0.9, d), n, PAINT, rng, hidden, thick=0.08, rim=0)
    body.append(lathe([(r * 0.95, b + 0.02), (r * 1.2, b + 0.04), (r * 1.2, c - 0.02), (r * 0.95, c)], DARK, n, [DARK, worn(DARK), worn(DARK), DARK], start=0.5))
    parts, hot, end = bell(y1, mouth, rng, sides, ribs)
    place = (at[0], 0, at[1])
    return stern(body + parts, place), stern(hot, place), (at[0], end, at[1])


def nose_lamp(r, at, seed=0):
    """The one search lamp: dark housing, bright bezel, pane behind two bars. Looks to -Y."""
    ring = lathe([(r * 1.32, -0.1), (r * 1.32, 0.12), (r * 1.2, 0.2), (r * 1.02, 0.22), (r * 0.96, 0.08)], DARK, 14, [DARK, worn(DARK), STEEL, worn(STEEL), SOOT], start=0.5)
    pane = lathe([(0, 0.1), (r * 0.98, 0.09)], C["lamp"], 14, [mix(C["lamp"], (1, 1, 0.92), 0.55), mix(C["lamp"], PAINT, 0.3)], start=0.5)
    pane.data.update()
    if pane.data.polygons[0].normal.z < 0:
        pane.data.flip_normals()
    bars = [box((s * r * 0.36, 0, 0.17), (0.07, r * 1.95, 0.07), DARK, bevel=0) for s in (-1, 1)]
    parts = put([ring] + bars, at, pitch=90)
    return parts, mat(GLOW, put(pane, at, pitch=90))


def nose_face(y):
    """Dark end plate of the bow."""
    return panel([Vector((p.x, y, p.z)) for p in section(y)], DARK, 0.1, 0, 0.05, 0.3, out=(0, -1, 0))  # edge reaches in under the plates, no daylight


def hatch(y, z, s, wide=1.1, high=0.92, color=STEEL):
    """Side hatch with two hinges at the front and an orange grip at the back."""
    w, h = wide / 2, high / 2
    out = [panel([skin(y - w, z - h, s), skin(y + w, z - h, s), skin(y + w, z + h, s), skin(y - w, z + h, s)], color, 0.07, 0, 0.03, 0.09, out=(s, 0, 0))]
    out += [box(tuple(skin(y - w, z + q * h * 0.58, s, 0.05)), (0.1, 0.16, 0.2), DARK, bevel=0) for q in (-1, 1)]
    out.append(box(tuple(skin(y + w - 0.2, z, s, 0.1)), (0.09, 0.1, 0.36), PAINT, bevel=0))
    out.append(rivets([skin(y + q * (w - 0.1), z + e * (h - 0.1), s, 0.07) for q in (-1, 1) for e in (-1, 1)], (s, 0, 0), 0.04, DARK))
    return out


def rail(a, b, s, color=PAINT):
    """Hand rail on two feet that reach into the hull."""
    a, b = Vector(a), Vector(b)
    return [rod(a, b, 0.06, color, 5)] + [rod(p, p - Vector((s * 0.32, 0, 0.2)), 0.05, DARK, 4) for p in (a.lerp(b, 0.07), b.lerp(a, 0.07))]


def step(y, z, s, wide=0.62):
    """Fixed foot rung: bar on two feet."""
    out = skin(y, z, s, 0.26)
    a, b = out - Vector((0, wide / 2, 0)), out + Vector((0, wide / 2, 0))
    return [rod(a, b, 0.055, STEEL, 5)] + [rod(p, Vector((s * (abs(p.x) - 0.36), p.y, p.z + 0.02)), 0.05, DARK, 4) for p in (a, b)]


def whip(x, y, z, h=2.05):
    """Aerial, bent back by the wind."""
    return [box((x, y, z), (0.34, 0.34, 0.4), GUN, bevel=0.05), rod((x, y, z + 0.15), (x + 0.06, y + 0.3, z + h * 0.52), 0.05, DARK, 5, 0.04), rod((x + 0.06, y + 0.3, z + h * 0.52), (x + 0.12, y + 0.95, z + h), 0.04, DARK, 5, 0.02)]


def tank(r, l, n=10, band=0.25, hoops=(-0.24, 0.3)):
    """Pressure tank along Z around the origin: blunt ends, orange band, dark straps."""
    h = l / 2
    pale = mix(CREAM, STEEL, 0.25)
    rows = [(0, -h, pale), (r * 0.34, -h, pale), (r * 0.34, -h + r * 0.14, pale), (r * 0.72, -h + r * 0.24, CREAM), (r, -h + r * 0.72, worn(CREAM)), (r, l * 0.02, CREAM), (r, l * 0.02 + 0.02, PAINT), (r, l * 0.02 + l * band * 0.6, PAINT), (r, l * 0.02 + l * band * 0.6 + 0.02, CREAM), (r, h - r * 0.72, worn(CREAM)), (r * 0.72, h - r * 0.24, CREAM), (r * 0.3, h - r * 0.1, GUN), (r * 0.3, h, GUN), (0, h, GUN)]
    out = [lathe([(a, z) for a, z, _ in rows], CREAM, n, [c for *_, c in rows], start=0.5)]
    return out + [lathe([(r - 0.03, l * t - 0.1), (r + 0.07, l * t - 0.09), (r + 0.07, l * t + 0.09), (r - 0.03, l * t + 0.1)], DARK, n, [DARK, worn(DARK), worn(DARK), DARK], start=0.5) for t in hoops]


def landing_legs(spots, zs=-1.42):
    """(x, y, reach) per pair. Sockets stay with the hull and are closed; the rest folds away in flight."""
    sockets, out = [], []
    for s in (-1, 1):
        for x, y, reach in spots:
            way = -1 if y < 0 else 1
            top, foot = Vector((s * x, y, zs)), Vector((s * (x + reach), y + way * 0.35, GROUND + 0.34))
            sockets.append(box(tuple(top + Vector((0, 0, -0.12))), (0.95, 1.25, 0.5), DARK, bevel=0.1))
            sockets.append(rivets([top + Vector((s * 0.476, q * 0.4, -0.1)) for q in (-1, 1)], (s, 0, 0), 0.06, STEEL))
            joint = top.lerp(foot, 0.5)
            out += [rod(top, joint, 0.3, CREAM, 6, 0.27), rod(joint + (top - joint) * 0.12, joint - (top - joint) * 0.1, 0.35, PAINT, 6), rod(joint, foot, 0.16, STEEL, 6)]
            out.append(put(lathe([(0, 0), (0.74, 0.04), (0.74, 0.16), (0.24, 0.42), (0, 0.46)], STEEL, 8, [C["earth"], C["earth"], worn(STEEL), DARK, DARK]), (foot.x, foot.y, GROUND)))
            out.append(rod(top + Vector((0, -0.9 * way, -0.1)), joint.lerp(foot, 0.25), 0.1, GUN, 5))
            sockets.append(box(tuple(top + Vector((0, -0.9 * way, -0.06))), (0.34, 0.4, 0.34), DARK, bevel=0))
    return sockets, out


def belly(hatch_at, drain):
    """What one sees when the ship comes down: service hatch with its frame, a pipe along the keel, a drain cock. (x, y) places on the floor."""
    floor = lambda x, y, d=0.11: Vector((x, y, section(y)[0].z - d))
    (x, y), down, out = hatch_at, (0, 0, -1), []
    x = x * 0.3
    quad = [(x - 0.42, y - 0.5), (x + 0.42, y - 0.5), (x + 0.42, y + 0.5), (x - 0.42, y + 0.5)]
    out += [panel([floor(*p) for p in quad], STEEL, 0.07, 0, 0.03, 0.08, out=down), rivets([floor(x + a * 0.32, y + b * 0.4, 0.18) for a in (-1, 1) for b in (-1, 1)], down, 0.05, DARK)]
    out.append(box(tuple(floor(x, y + 0.28, 0.22)), (0.34, 0.09, 0.08), PAINT, bevel=0))
    a, b = floor(0.55, -1.75, 0.2), floor(0.55, 1.7, 0.2)
    out += [rod(a, b, 0.075, GUN, 6)] + [box(tuple(floor(0.55, q, 0.16)), (0.3, 0.14, 0.14), DARK, bevel=0) for q in (-1.72, -0.5, 0.6, 1.67)]
    p = floor(*drain)
    return out + [rod(p + Vector((0, 0, 0.05)), p - Vector((0, 0, 0.16)), 0.13, DARK, 8), rod(p - Vector((0, 0, 0.14)), p - Vector((0, 0, 0.24)), 0.06, STEEL, 6)]


def weather(parts, stern_y, bow_y, top=1.5):
    """Soot around the nozzles, dust on the belly, grit on the nose."""
    def f(p, c):
        hot = (p.y - stern_y) / 1.6 + noise.noise(p * 1.3) * 0.5 if p.z < top else 0
        c = mix(c, SOOT, 0.35 * min(max(hot, 0), 1))
        low = (0.05 - p.z) / 1.3 + noise.noise(p * 0.9) * 0.6 if p.y < 2.2 else (-0.5 - p.z) / 1.5
        c = mix(c, C["earth"], 0.38 * min(max(low, 0), 1))
        blown = (bow_y - p.y) / 2.2 + noise.noise(p * 1.7) * 0.7
        return mix(c, mix(C["earth"], STEEL, 0.5), 0.3 * min(max(blown, 0), 1))
    return recolor(flat(parts), f)


def finish(metal, glow, glass, feet):
    o.dust(feet, GROUND, GROUND + 1.0, amount=0.45)
    return o.done(flat(metal) + flat(glow) + flat(glass) + mat(LEGS, feet), reach=1.4, shade=0.5, ground=0.0, smooth=22)


# ---------------------------------------------------------------- tier 0: Hopper

HOPPER = [
    (-3.9, 0.75, 1.1, 0.75, -1.0, -0.6, 0.1, 0.32),
    (-2.9, 1.2, 1.8, 1.3, -1.3, -0.75, 0.45, 0.9),
    (-1.9, 1.47, 2.12, 1.68, -1.43, -0.8, 0.77, 1.3),
    (1.9, 1.35, 1.92, 1.5, -1.3, -0.75, 0.8, 1.32),
]
STROKES = {  # 4 x 6 grid, cut corners
    "S": [(4, 4.5), (4, 5.0), (3.0, 6), (1.0, 6), (0, 5.0), (0, 4.2), (0.8, 3.35), (3.2, 2.65), (4, 1.8), (4, 1.0), (3.0, 0), (1.0, 0), (0, 1.0), (0, 1.5)],
    "-": [(0.8, 3), (3.2, 3)],
    "0": [(4, 3), (4, 1.2), (2.8, 0), (1.2, 0), (0, 1.2), (0, 4.8), (1.2, 6), (2.8, 6), (4, 4.8), (4, 3)],
}


def stencil(text, high, y, z, s, lift=0.012):
    """Flat painted letters on the upright side plates, readable from outside."""
    u, out, w = high / 6, [], 0.45
    wide = (len(text) * 5.6 - 1.6) * u
    place = lambda p: skin(y + (p.x * u - wide / 2) * s, z + (p.y - 3) * u, s, lift)
    for i, ch in enumerate(text):
        pts = [Vector((a + i * 5.6, b)) for a, b in STROKES[ch]]
        loop = (pts[0] - pts[-1]).length < 1e-6
        rows = []
        for j, p in enumerate(pts):
            d1 = (p - pts[j - 1]).normalized() if j else (pts[-1] - pts[-2]).normalized() if loop else (pts[1] - p).normalized()
            d2 = (pts[j + 1] - p).normalized() if j < len(pts) - 1 else (pts[1] - pts[0]).normalized() if loop else d1
            n = Vector((-d1.y, d1.x)) + Vector((-d2.y, d2.x))
            n *= 2 / n.length_squared * w
            rows.append((place(p + n), place(p - n)))
        out.append(make([q for row in rows for q in row], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(rows) - 1)], DARK, face_out=(s, 0, 0), name="Letter"))
    return out


def small_cockpit():
    """The Hopper's seat: same parts as in the glider, narrower, on a lower deck."""
    w, y0, y1, _ = HOPPER_WELL
    z = lambda y: section(y)[3].z
    c, out = 0.38, []
    loop = [(w - c, y0), (w, y0 + c), (w, y1 - c), (w - c, y1), (c - w, y1), (-w, y1 - c), (-w, y0 + c), (c - w, y0)]
    ring = [(x * 1.13, y + math.copysign(0.2, y)) for x, y in loop]
    rows = [[Vector((x, y, z(min(y, 1.9)) - 0.15)) for x, y in ring], [Vector((x, y, z(min(y, 1.9)) + 0.18)) for x, y in ring], [Vector((x * 0.985, y, z(y) + 0.22)) for x, y in loop], [Vector((x * 0.97, y * 0.98, z(y) - 0.35)) for x, y in loop]]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in range(3) for i in range(8)]
    rim = make([p for r in rows for p in r], faces, RUBBER, [DARK] * 8 + [GUN] * 8 + [worn(RUBBER)] * 8 + [SOOT] * 8)
    rim.data.update()
    if sum(p.area * p.normal.z for p in rim.data.polygons) < 0:
        rim.data.flip_normals()
    out.append(rim)
    out += [box((0, 0.3, 0.92), (1.8, 1.5, 0.36), PAD, bevel=0), box((0, 1.3, 1.85), (1.7, 0.26, 1.9), DARK, (-6, 0, 0), bevel=0.08), box((0, 1.15, 1.8), (1.35, 0.2, 1.55), PAD, (-6, 0, 0), bevel=0.07)]
    out += [box((0, 1.05, z_), (1.4, 0.06, 0.06), mix(PAD, DARK, 0.5), (-6, 0, 0), bevel=0) for z_ in (1.55, 2.0)]  # seams of the cushion
    out.append(box((0, y0 + 0.16, 1.46), (1.9, 0.46, 0.42), DARK, (24, 0, 0), bevel=0))
    glow = mat(GLOW, box((0.35, y0 + 0.37, 1.58), (0.62, 0.05, 0.2), C["glow"], (24, 0, 0), bevel=0))
    out += [rod((-0.35 - q * 0.3, y0 + 0.36, 1.58), (-0.35 - q * 0.3, y0 + 0.43, 1.61), 0.09, STEEL, 6) for q in (0, 1)]  # two dials
    low = [Vector(p) for p in ((-1.56, -1.1, z(-1.1) + 0.2), (-0.98, y0 - 0.16, z(y0 - 0.16) + 0.16), (0.98, y0 - 0.16, z(y0 - 0.16) + 0.16), (1.56, -1.1, z(-1.1) + 0.2))]
    high = [Vector(p) for p in ((-1.46, -0.72, 2.24), (-0.86, -1.18, 2.52), (0.86, -1.18, 2.52), (1.46, -0.72, 2.24))]
    glass = []
    for i in range(3):
        quad = [low[i], low[i + 1], high[i + 1], high[i]]
        n = (quad[1] - quad[0]).cross(quad[3] - quad[0]).normalized()
        n = n if n.y < 0 else -n
        glass += mat(GLASS, make([p + n * h for h in (-0.03, 0.03) for p in quad], [(0, 1, 2, 3), (4, 5, 6, 7)] + [(q, (q + 1) % 4, 4 + (q + 1) % 4, 4 + q) for q in range(4)], g.rgb_glass()))
    out += [rod(a - (b - a) * 0.08, b, 0.07, DARK, 5) for a, b in zip(low, high)]
    out += [rod(a, b, 0.08, GUN, 5) for a, b in zip(high, high[1:])] + [rod(a, b, 0.1, DARK, 5) for a, b in zip(low, low[1:])]
    bar = [(-1.4, 1.84, 1.3), (-1.3, 1.88, 2.25), (-0.8, 1.9, 2.72), (0.8, 1.9, 2.72), (1.3, 1.88, 2.25), (1.4, 1.84, 1.3)]
    out += [rod(a, b, 0.12, PAINT, 6) for a, b in zip(bar, bar[1:])] + [box((s * 1.4, 1.84, 1.42), (0.44, 0.44, 0.34), DARK, bevel=0) for s in (-1, 1)]
    return out, glow, glass


HOPPER_WELL = (1.5, -1.72, 1.66, 0.78)
TRUSS = ((1.0, 0.92), (1.0, -0.95), (-1.0, -0.95), (-1.0, 0.92))  # corners, x and z
TA, TB, TD = 1.95, 3.2, 4.42  # frames of the truss along Y


def hopper():
    rng = random.Random(23)
    metal = [hull_core(HOPPER, HOPPER_WELL, 2)]
    low = {0: GUN}
    metal += hull_plates(-3.82, -2.97, (0, 1, 2, 3), PAINT, rng, rim=0, colors=low) + nose_floor(-3.82, -2.97, rng) + [rib(-3.80, 0.14, 0.05)]
    metal += hull_plates(-2.83, -1.98, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07)
    metal += hull_plates(-1.82, 1.79, (1, 2), CREAM, rng, cuts=2, amount=0.07, odd=5)
    metal += hull_plates(-1.82, 1.79, (0,), GUN, rng)
    metal += hull_plates(-2.83, -1.98, (7,), BELLY, rng) + hull_plates(-1.82, 1.79, (7,), BELLY, rng, cuts=2)
    metal += belly((-1.3, 0.3), (1.05, 0.95))
    metal += [rib(-2.9, 0.18, 0.15), rib(-1.9, 0.2, 0.17), rib(1.87, 0.24)]
    metal.append(panel([Vector((p.x * 0.92, 1.95, p.z * 0.92)) for p in section(1.9)], GUN, 0.07, 0, 0.04, 0.12, out=(0, 1, 0)))
    metal += plate_rivets(-1.82, 1.79, 2, count=3) + plate_rivets(-2.83, -1.98, 1, count=3) + plate_rivets(-1.82, 1.79, 1, count=4)
    seat, glow, glass = small_cockpit()
    metal += seat
    lamp, lit = nose_lamp(0.4, (0, -3.98, -0.34))
    metal += [nose_face(-3.9)] + lamp
    metal.append(rivets([Vector((x, -4.0, z)) for x, z in ((-0.62, 0.02), (0.62, 0.02), (-0.72, -0.72), (0.72, -0.72))], (0, -1, 0), 0.05, STEEL))
    glow += lit

    # open stern: four longerons on shoes, two frames, wire-thin diagonals, sockets at the corners
    for i, (x, z) in enumerate(TRUSS):
        u, v = TRUSS[(i + 1) % 4]
        metal += [rod((x, TA - 0.05, z), (x * 0.96, TD, z * 0.96), 0.09, STEEL, 6), box((x, TA + 0.06, z), (0.36, 0.16, 0.36), DARK, bevel=0)]
        metal += [rod((x, TB, z), (u, TB, v), 0.07, STEEL, 5), rod((x * 0.96, TD, z * 0.96), (u * 0.96, TD, v * 0.96), 0.1, PAINT, 6)]
        metal += [rod((x, TA + 0.1, z), (u, TB, v), 0.05, DARK, 4)]
        metal += [box((x, TB, z), (0.24, 0.24, 0.24), DARK, bevel=0), box((x * 0.96, TD, z * 0.96), (0.27, 0.27, 0.27), DARK, bevel=0)]
        metal.append(beam((x * 0.97, TB + 0.02, z * 0.97), (x * 0.56, TB + 0.38, z * 0.56), 0.13, GUN, bevel=0))  # carries the engine
    parts, hot, nozzle = motor((0, 0), 0.84, 3.1, 4.86, 0.9, rng, odd=2)
    metal += parts
    glow += hot
    metal += stern([lathe([(0.2, 1.9), (0.2, 2.35)], STEEL, 8), lathe([(0.18, 2.28), (0.34, 2.3), (0.34, 2.56), (0.18, 2.58)], DARK, 8, [DARK, worn(DARK), worn(DARK), DARK]), lathe([(0.2, 2.5), (0.2, 2.8), (0.5, 3.14)], STEEL, 8, [STEEL, STEEL, GUN])], (0, 0, 0))  # feed line with its valve
    metal += [rod((0.32, 2.43, 0), (0.56, 2.43, 0), 0.05, STEEL, 5), box((0.58, 2.43, 0), (0.08, 0.34, 0.34), PAINT, bevel=0)]
    metal.append(tube([(-0.45, 1.98, 0.5), (-0.5, 2.4, 0.3), (-0.42, 2.9, 0.42), (-0.4, 3.35, 0.5)], 0.045, RUBBER, 4, 3))

    # two ball tanks, each clamped to the truss by a hoop and two arms, and to the hull by a strut
    for s in (-1, 1):
        r, at = 0.86, Vector((s * 1.93, 3.2, 0.02))
        rows = [(math.cos(a) * r, math.sin(a) * r) for a in [math.radians(-90 + 180 * i / 9) for i in range(10)]]
        ball = lathe(rows, CREAM, 18, [CREAM] * 4 + [worn(CREAM)] * 2 + [CREAM] * 4)
        metal += put([ball], tuple(at))
        hoop = lathe([(0.74, -0.1), (0.89, -0.09), (0.91, 0.09), (0.78, 0.1)], PAINT, 18, [PAINT, worn(PAINT), worn(PAINT), PAINT])
        metal += put([hoop], (at.x, at.y, at.z - 0.3))  # the tank sits in a level ring, held by a bracket on the upright of the truss
        metal.append(box((s * 1.04, TB, at.z - 0.3), (0.28, 0.34, 0.26), DARK, bevel=0))
        for e, z in ((1, 0.92), (-1, -0.95)):
            metal += [beam((s * 1.0, TB, z), (s * 1.95, TB, z), 0.15, DARK, bevel=0), box((s * 1.9, TB, 0.02 + e * 0.89), (0.42, 0.4, 0.14), GUN, bevel=0)]
        if s > 0:  # small pressure gauge on the outside, with its line to the valve; the two tanks must not look like a pair of eyes
            face = Vector((0.82, 0.5, 0.28)).normalized()
            p = at + face * 0.84
            metal += [rod(p - face * 0.06, p + face * 0.1, 0.16, DARK, 10), rod(p + face * 0.1, p + face * 0.115, 0.125, CREAM, 10), rod(p + face * 0.125 - UP * 0.04, p + face * 0.125 + Vector((-0.03, 0.03, 0.07)), 0.016, PAINT, 4)]
            metal.append(tube([p + UP * 0.1, at + Vector((0.42, 0.34, 0.7)), at + Vector((0.08, 0.14, 0.92))], 0.035, STEEL, 4, 3))
        else:  # a riveted repair sheet, high and crooked
            face = Vector((-0.5, 0.62, 0.62)).normalized()
            turn = face.to_track_quat("Z", "Y") @ Euler((0, 0, 0.16)).to_quaternion()
            spot = lambda u, v, d: at + turn @ Vector((u, v, d))
            metal.append(panel([spot(u, v, 0.85) for u, v in ((-0.34, -0.19), (0.34, -0.19), (0.34, 0.19), (-0.34, 0.19))], STEEL, 0.05, 0, 0.03, 0.12, out=face))
            metal.append(rivets([spot(u, v, 0.9) for u in (-0.25, 0, 0.25) for v in (-0.11, 0.11)], face, 0.032, DARK))
        metal += put([lathe([(0.2, 0.8), (0.2, 0.96), (0.12, 0.98), (0.12, 1.1), (0, 1.1)], DARK, 8, [GUN, worn(GUN), DARK, DARK, DARK])], tuple(at))
        metal.append(tube([(at.x, 3.2, 1.05), (at.x, 3.05, 1.24), (s * 1.66, 2.6, 1.28), (s * 1.3, 2.2, 1.05), (s * 1.24, 1.9, 0.95)], 0.07, STEEL, 5, 3))
        metal.append(box((s * 1.24, 1.98, 0.95), (0.26, 0.14, 0.26), DARK, bevel=0))
        metal.append(rod((s * 0.68, 1.9, 2.66), (s * 1.0, TB, 1.0), 0.065, STEEL, 5))  # roll bar stands on the truss too
    metal += whip(1.72, 1.5, 1.2, 2.3)

    # way in on the left: step plate, ladder (folds away with the legs), rail
    metal += [box((2.72, -0.35, -0.72), (1.3, 0.62, 0.1), GUN, bevel=0)] + [box((2.5 + q * 0.28, -0.35, -0.65), (0.07, 0.56, 0.05), DARK, bevel=0) for q in range(4)]
    metal += [rod((3.2, y, -0.76), (1.75, y, -1.16), 0.05, DARK, 4) for y in (-0.6, -0.1)]
    metal += rail((1.98, -1.1, 1.2), (1.96, 0.5, 1.22), 1)
    metal += hatch(-0.85, 0.02, 1) + hatch(0.9, 0.0, -1)
    metal += stencil("S-0", 0.5, 0.92, 0.1, 1)
    # mended: a riveted patch on the bow deck and one on the bare plate's side
    n = Vector((0, -0.38, 0.925)).normalized()
    f = lambda x, y: Vector((x, y, 0.9 + (y + 2.9) * 0.4)) + n * 0.11
    patch = [(-0.95, -2.68), (-0.28, -2.62), (-0.32, -2.12), (-0.9, -2.08)]
    metal += [panel([f(*p) for p in patch], STEEL, 0.05, 0, 0.015, 0.07, out=n), rivets([f(x + (0.1 if x < -0.5 else -0.1), y + (0.1 if y < -2.4 else -0.1)) + n * 0.05 for x, y in patch], n, 0.05, GUN)]
    metal += [scrape(skin(-1.35, 0.45, -1, 0.0), (-1, 0, 0), 0.16, 3), scrape(skin(0.25, -0.5, 1, 0.0), (1, 0, 0), 0.13, 4), scrape(f(0.7, -2.5), n, 0.15, 5)]

    sockets, feet = landing_legs(((1.3, -1.9, 1.1), (1.5, 1.3, 1.1)), -1.38)
    metal += sockets
    top, foot = -0.74, GROUND + 0.1
    for x in (2.46, 3.2):
        feet.append(rod((x, -0.68, top + 0.06), (x + 0.3, -0.86, foot), 0.06, PAINT, 5))
    for i in range(6):
        t = 0.1 + i * 0.165
        feet.append(rod((2.46 + 0.3 * t, -0.68 - 0.18 * t, top + (foot - top) * t), (3.2 + 0.3 * t, -0.68 - 0.18 * t, top + (foot - top) * t), 0.045, STEEL, 4))
    weather(metal, 4.5, -2.6)
    points = {"BeamMount": (0, -4.3, -0.34), "NoseLamp": (0, -4.2, -0.34), "lamps": [("Nose", (0, -4.2, -0.34), -1, "search")], "nozzles": [("Nozzle", nozzle, 0.9, "main")]}
    return finish(metal, glow, glass, feet), points


# ---------------------------------------------------------------- tier 2: Ranger

RANGER = [(-7.5, 0.6, 0.78, 0.5, -0.8, -0.55, -0.15, 0.02), (-5.7, 1.1, 1.5, 1.05, -1.15, -0.72, 0.16, 0.56), frame(-4.1), frame(-2.45), frame(1.45), frame(3.1)]
BOOST_X, BOOST_Y, BOOST_Z, BOOST_R = 3.95, 1.55, 1.78, 0.88


def scout_hull(rows, seat_row, rng, odd):
    """Plates of the middle section, equal in all three larger ships, and the glider's own cockpit on top."""
    low = {0: GUN}
    out = [hull_core(rows, g.WELL, seat_row)]
    out += hull_plates(-2.35, 0.62, (1, 2), CREAM, rng, cuts=2, amount=0.07)
    out += hull_plates(0.68, 1.35, (1, 2), PAINT, rng, rim=0)
    out += hull_plates(-2.35, 1.35, (0,), GUN, rng) + hull_plates(-2.35, 1.35, (7,), BELLY, rng, cuts=2)
    last = rows[-1][0]
    out += hull_plates(1.55, last - 0.1, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07, odd=odd) + hull_plates(1.55, last - 0.1, (7,), BELLY, rng)
    out += [rib(-2.45, skip=(3,)), rib(1.45), rib(last - 0.05, 0.24)]
    out += plate_rivets(-2.35, 0.62, 2, count=3) + plate_rivets(1.55, last - 0.1, 1, count=3)
    return out


def wide_cockpit(rng):
    """The glider's own seat, screen and roll bar; only the dashboard is narrower, so that its corners stay inside the panes."""
    parts, glow, glass = g.cockpit(rng)
    dash = max(parts[1:5], key=lambda ob: ob.dimensions.x)
    dash.data.transform(Matrix.Diagonal((0.8, 1, 1, 1)))
    return parts, glow, glass


def booster(s, rng):
    """Strapped-on solid motor: a blunt tank in three rows of plates, no fins, no tip. Carried by a pylon on the wing and two struts."""
    r, n = BOOST_R, 10
    at = (s * BOOST_X, BOOST_Y, BOOST_Z)
    pale = mix(CREAM, STEEL, 0.2)
    cap = [(0, -3.46, pale), (0.34, -3.46, pale), (0.38, -3.32, worn(pale)), (0.42, -3.3, CREAM), (0.68, -3.14, CREAM), (0.84, -2.84, worn(CREAM)), (r, -2.5, CREAM), (r, -2.48, PAINT), (r, -2.16, PAINT), (r * 0.9, -2.12, SOOT), (r * 0.9, 2.4, SOOT), (r * 0.76, 3.06, SOOT), (r * 0.66, 3.22, DARK)]
    body = [lathe([(a, z) for a, z, _ in cap], CREAM, n, [c for *_, c in cap], start=0.5)]
    body += [rod((0, -0.16, -3.44), (0, -0.16, -3.58), 0.1, STEEL, 6), tube([(0, -0.16, -3.54), (0, -0.5, -3.5), (0, -0.86, -2.95), (0, -0.96, -2.3), (0, -0.9, -2.0)], 0.06, STEEL, 5, 2)]  # filler pipe from the cap to the top duct
    body += o.ring_panels((r * 0.93, -2.1), (r * 0.94, 0.04), n, CREAM, rng, (), {3 if s > 0 else 8: mix(STEEL, CREAM, 0.35)}, thick=0.07, amount=0.06, rim=0.09)
    body += o.ring_panels((r * 0.94, 0.16), (r * 0.94, 2.16), n, CREAM, rng, (), thick=0.07, amount=0.06, rim=0.09)
    body += o.ring_panels((r * 0.94, 2.42), (r * 0.82, 3.02), n, PAINT, rng, (), thick=0.07, rim=0)
    for z in (-2.05, 0.1, 2.29):
        body.append(lathe([(r * 0.9, z - 0.11), (r * 1.12, z - 0.1), (r * 1.12, z + 0.1), (r * 0.9, z + 0.11)], DARK, n, [DARK, worn(DARK), worn(DARK), DARK], start=0.5))
    parts, hot, end = bell(3.2, 0.72, rng, 14, ribs=4)
    body += parts
    for a, c, w in ((52, DARK, 0.15), (128, GUN, 0.1)) if s > 0 else ((128, DARK, 0.15), (40, GUN, 0.1)):  # cable ducts on the upper side
        t = math.radians(-a)  # local -Y becomes up
        d = Vector((math.cos(t), math.sin(t), 0)) * (r * 1.04)
        body.append(beam(d + UP * -1.95, d + UP * 2.2, w, c, 0.13, bevel=0))
    x = s * (r * 0.94 + 0.085)
    body.append(box((x - s * 0.06, 0, -1.05), (0.13, 0.42, 0.94), DARK, bevel=0))
    body.append(panel([(x, -0.19, -1.5), (x, 0.19, -1.5), (x, 0.19, -0.6), (x, -0.19, -0.6)], STEEL, 0.05, 0, 0.02, 0.06, out=(s, 0, 0)))
    body += [box((x + s * 0.07, 0, -0.75), (0.07, 0.24, 0.08), PAINT, bevel=0), rivets([(x + s * 0.045, q, z) for q in (-0.13, 0.13) for z in (-1.4, -1.0)], (s, 0, 0), 0.035, DARK)]
    out = put(body, at, pitch=-90)
    # saddle on the wing, struts to the shoulder of the hull
    out += [box((s * BOOST_X, 1.75, 0.68), (0.5, 2.7, 0.52), DARK, bevel=0.1), box((s * BOOST_X, 0.25, 0.6), (0.36, 0.5, 0.34), GUN, (-18, 0, 0), bevel=0)]
    out += [box((s * BOOST_X, y, 0.9), (0.95, 0.24, 0.22), GUN, bevel=0) for y in (0.9, 2.7)]
    for y, x0, z0 in ((1.35, 2.42, 1.5), (-0.5, 2.44, 1.4)):
        b = Vector((s * (BOOST_X - 0.84), BOOST_Y + 0.1 if y > 0 else -0.5, BOOST_Z + 0.02))
        out += [rod((s * x0, y, z0), b, 0.12, STEEL, 7), box((s * x0, y, z0), (0.3, 0.42, 0.42), DARK, bevel=0), box(tuple(b), (0.22, 0.42, 0.42), DARK, bevel=0)]
    return out, put(hot, at, pitch=-90), (s * BOOST_X, BOOST_Y + end, BOOST_Z)


def swept_wing(s, rng):
    """Wing of ribs and plates in two bays, orange flaps, end plate."""
    root = [Vector((s * 2.2, y, z)) for y, z in ((-2.2, 0.16), (-1.3, 0.5), (3.2, 0.55), (4.6, 0.3), (3.2, 0.0), (-1.3, -0.05))]
    tip = [Vector((s * 6.9, y, z)) for y, z in ((2.9, 0.3), (3.2, 0.42), (4.6, 0.44), (5.2, 0.34), (4.6, 0.22), (3.2, 0.2))]
    out = [make(root + tip, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [tuple(range(6)), tuple(range(6, 12))], SOOT)]
    for i, c, way in ((0, GUN, 1), (1, CREAM, 1), (2, PAINT, 1), (3, PAINT, -1), (4, BELLY, -1), (5, GUN, -1)):
        e = (i + 1) % 6
        for p, q in ((0.07, 0.38), (0.38, 0.71), (0.71, 1)) if i in (1, 4) else ((0.07, 0.52), (0.52, 1)):
            quad = [root[i].lerp(tip[i], p), root[e].lerp(tip[e], p), root[e].lerp(tip[e], q), root[i].lerp(tip[i], q)]
            paint = mix(STEEL, CREAM, 0.3) if i == 1 and s < 0 and p == 0.71 else tint(c, rng, 0.05)
            out.append(panel(quad, paint, 0.07, 0.03, 0.03, 0.1 if i in (1, 4) else 0, out=(0, 0, way)))
    top = lambda x, y, d=0.08: Vector((s * x, y, 0.5 + (x - 2.2) / 4.7 * -0.08 + (y - (-1.3 + (x - 2.2) / 4.7 * 4.5)) * 0.011 + d))
    out.append(rivets([top(x, y, 0.075) for x, y in ((4.25, 1.1), (4.25, 2.0), (4.25, 2.9), (5.3, 2.1), (5.3, 3.1), (5.3, 4.0), (5.7, 2.5), (5.7, 4.1), (6.6, 3.4), (6.6, 4.2))], (0, 0, 1), 0.05))
    out += [box(tuple(top(x, 4.16 + (x - 2.2) * 0.06, 0.06)), (0.12, 0.44, 0.1), DARK, bevel=0) for x in (3.3, 5.0, 6.1)]  # flap hinges
    # end plate with an orange cap
    fin = [(2.9, -0.25), (5.2, -0.25), (5.5, 0.75), (5.28, 1.9), (4.12, 1.9)]
    out += sheet([(s * 6.95, *p) for p in fin], 0.2, CREAM, (s, 0, 0), rim=0.12)
    out += sheet([(s * 6.95, *p) for p in [(4.1, 1.87), (5.29, 1.87), (5.2, 2.3), (4.34, 2.3)]], 0.25, PAINT, (s, 0, 0), rim=0)
    out += [box((s * 6.95, 4.72, 0.8), (0.28, 0.14, 1.7), DARK, (-7, 0, 0), bevel=0), box((s * 6.86, 4.1, 0.33), (0.3, 1.9, 0.34), DARK, bevel=0)]
    out.append(box((s * 6.95, 2.9, 0.34), (0.3, 0.5, 0.28), DARK, bevel=0))  # position light, forward
    return out, mat(GLOW, box((s * 6.95, 2.64, 0.34), (0.2, 0.06, 0.18), C["lamp"], bevel=0)) + mat(GLOW, box((s * 6.95, 5.5, 0.72), (0.13, 0.1, 0.34), C["lamp"], bevel=0))


def ranger():
    rng = random.Random(37)
    g.HULL = RANGER
    low = {0: GUN}
    metal = scout_hull(RANGER, 3, rng, 5)
    metal += hull_plates(-7.4, -5.78, (0, 1, 2, 3), PAINT, rng, rim=0.1, colors=low) + nose_floor(-7.4, -5.78, rng) + [rib(-7.38, 0.14, 0.05)]
    metal += hull_plates(-5.62, -4.17, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07) + hull_plates(-4.03, -2.55, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07)
    metal += hull_plates(-5.62, -4.17, (7,), BELLY, rng) + hull_plates(-4.03, -2.55, (7,), BELLY, rng)
    metal += [rib(-5.7, 0.18, 0.15), rib(-4.1, 0.14, 0.13)] + plate_rivets(-5.62, -4.17, 3, count=4) + plate_rivets(-5.62, -4.17, 1, count=3) + plate_rivets(-4.03, -2.55, 2, count=3)
    metal += belly((1.2, 0.5), (-0.9, 0.9))
    glow, glass, nozzles = [], [], []
    for part, into in zip(wide_cockpit(rng), (metal, glow, glass)):
        into += part

    # bow: lamp, measuring probe on its own bracket, two strakes
    lamp, lit = nose_lamp(0.32, (0, -7.56, -0.47))
    metal += [nose_face(-7.5)] + lamp
    glow += lit
    metal += [box((0, -7.3, 0.14), (0.3, 0.6, 0.26), DARK, bevel=0), rod((0, -7.3, 0.17), (0, -8.3, 0.17), 0.085, STEEL, 6), rod((0, -8.25, 0.17), (0, -9.05, 0.17), 0.05, DARK, 5)]
    metal += [stern(lathe([(0, -9.22), (0.09, -9.16), (0.12, -9.06), (0.05, -8.94)], PAINT, 8), (0, 0, 0.17)), rod((-0.3, -8.5, 0.17), (0.3, -8.5, 0.17), 0.03, STEEL, 4)]
    metal += [box((x * 0.92, -4.9, 0.97), (0.11, 1.25, 0.13), DARK, (18.6, 0, -x * 8), bevel=0) for x in (-1, 1)]

    # stern: two engines side by side, the small third one on a steel box between them
    for s in (-1, 1):
        parts, hot, mouth = motor((s * 1.29, 0.05), 1.04, 2.2, 5.0, 0.95, rng, hidden=(7, 8) if s > 0 else (2, 3), odd=1 if s < 0 else None)
        metal += parts
        glow += hot
        nozzles.append(("NozzleLeft" if s > 0 else "NozzleRight", mouth, 0.95, "main"))
    parts, hot, mouth = motor((0, 1.5), 0.64, 2.75, 4.66, 0.6, rng, hidden=(4, 5, 6), sides=14)
    metal += parts + [box((0, 3.5, 0.86), (1.9, 1.5, 0.95), STEEL, bevel=0.1, edge=True)]
    glow += hot
    nozzles.append(("NozzleTop", mouth, 0.6, "main"))
    for s in (-1, 1):
        metal += [box((s * 0.62, y, 1.36), (0.34, 0.2, 0.5), DARK, bevel=0) for y in (3.1, 3.95)]
        metal.append(tube([(s * 0.9, 3.35, 1.1), (s * 1.0, 3.3, 1.55), (s * 0.95, 2.9, 1.75), (s * 0.8, 2.6, 1.7)], 0.06, STEEL, 5, 3))

    # tail: fin, rudder on hinges, orange cap, clamps on the deck and on the engine
    fin = [(2.1, 1.7), (3.1, 1.75), (4.52, 2.0), (5.44, 4.0), (4.68, 4.0)]
    metal += sheet([(0, *p) for p in fin], 0.26, CREAM, (1, 0, 0), rim=0.13)
    metal += sheet([(0, *p) for p in [(4.58, 2.1), (4.98, 2.3), (5.78, 4.0), (5.5, 4.0)]], 0.16, mix(STEEL, CREAM, 0.5), (1, 0, 0), rim=0.06)
    metal += sheet([(0, *p) for p in [(4.66, 3.97), (5.8, 3.97), (5.94, 4.36), (4.98, 4.36)]], 0.31, PAINT, (1, 0, 0), rim=0)
    metal += [box((0, 4.75 + t * 0.62, 2.35 + t * 1.35), (0.3, 0.3, 0.13), DARK, (-25, 0, 0), bevel=0) for t in (0, 1)]
    metal += [box((0, 2.5, 1.78), (0.62, 0.9, 0.24), DARK, (-13, 0, 0), bevel=0.05), box((0, 3.75, 2.14), (0.6, 0.8, 0.2), DARK, bevel=0)]
    metal.append(rivets([(x * 0.131, *p) for x in (1,) for p in ((3.0, 2.0), (3.7, 2.2), (4.3, 2.3), (4.6, 3.7), (4.95, 3.7))], (1, 0, 0), 0.045))
    metal.append(rivets([(-0.131, *p) for p in ((3.0, 2.0), (3.7, 2.2), (4.3, 2.3), (4.6, 3.7), (4.95, 3.7))], (-1, 0, 0), 0.045))
    glow += mat(GLOW, box((0, 5.9, 4.16), (0.14, 0.12, 0.2), PAINT, bevel=0))
    # shoes of the roll bar and what goes along on a long trip, strapped down left and right of the fin
    metal += [box((s * 0.95, 2.92, 1.94), (0.3, 0.34, 0.66), DARK, bevel=0) for s in (-1, 1)]
    cloth, strap = C["canvas"], C["bark_dark"]
    roll = [lathe([(0, -0.5), (0.26, -0.48), (0.34, -0.36), (0.34, 0.36), (0.26, 0.48), (0, 0.5)], cloth, 8, [mix(cloth, strap, 0.4), cloth, cloth, cloth, cloth, mix(cloth, strap, 0.4)])]
    roll += [lathe([(0.33, z - 0.06), (0.38, z - 0.05), (0.38, z + 0.05), (0.33, z + 0.06)], strap, 8) for z in (-0.22, 0.22)]
    metal += put(roll, (-1.3, 2.3, 2.05), pitch=-103)
    metal += put([box((0, 0, 0), (0.78, 1.0, 0.5), mix(C["olive"], GUN, 0.3), bevel=0.07, edge=True), box((0, 0, 0.06), (0.82, 1.04, 0.06), DARK, bevel=0), box((0, -0.25, 0.02), (0.84, 0.11, 0.56), strap, bevel=0), box((0, 0.25, 0.02), (0.84, 0.11, 0.56), strap, bevel=0)], (1.42, 2.3, 2.0), pitch=-13)

    for s in (-1, 1):
        parts, lit = swept_wing(s, rng)
        metal += parts
        glow += lit
        parts, hot, mouth = booster(s, rng)
        metal += parts
        glow += hot
        nozzles.append(("BoosterLeft" if s > 0 else "BoosterRight", mouth, 0.72, "booster"))
        metal += rail((s * 2.5, -1.9, 1.45), (s * 2.66, 0.1, 1.58), s) + step(-2.0, -0.55, s, 0.5)
    metal += hatch(-3.4, -0.12, 1, 0.95, 0.78) + hatch(-3.2, -0.15, -1, 0.7, 0.6, mix(STEEL, DARK, 0.3))
    metal += [scrape(skin(-4.75, -0.3, 1), (1, -0.25, 0), 0.15, 3), scrape(skin(-0.9, -0.55, -1), (-1, 0, 0), 0.14, 4), scrape((1.0, -3.35, 1.49), (0, -0.35, 0.94), 0.17, 5), scrape((-0.5, -5.2, 0.87), (0, -0.32, 0.95), 0.16, 6)]
    sockets, feet = landing_legs(((1.3, -3.6, 0.95), (1.5, 2.2, 0.95)))
    metal += sockets
    weather(metal, 4.9, -5.2)
    return finish(metal, glow, glass, feet), {"BeamMount": (0, -7.95, -0.47), "NoseLamp": (0, -7.8, -0.47), "nozzles": nozzles, "lamps": [
        ("Nose", (0, -7.8, -0.47), -1, "search"), ("WingLeftFront", (6.95, 2.6, 0.34), -1, "position"), ("WingRightFront", (-6.95, 2.6, 0.34), -1, "position"),
        ("WingLeftRear", (6.95, 5.56, 0.72), 1, "position"), ("WingRightRear", (-6.95, 5.56, 0.72), 1, "position"), ("FinRear", (0, 5.97, 4.16), 1, "position")]}


# ---------------------------------------------------------------- tier 3: Ring Cruiser

CRUISER = [(-7.0, 0.7, 0.9, 0.6, -0.85, -0.55, -0.16, 0.02), (-6.0, 1.1, 1.5, 1.0, -1.15, -0.72, 0.1, 0.4), (-4.5, 1.5, 2.1, 1.55, -1.42, -0.85, 0.42, 0.98), frame(-2.45), frame(1.45), (2.9, 1.5, 2.3, 1.7, -1.35, -0.8, 0.85, 1.5)]
WHEEL, WHEEL_R = (0, 4.9, 1.4), 4.0  # middle of the axle; the axis points to the stern
DISH = (-2.25, 2.65, 3.75)


def window(at, across, up, out, wide, high, lit=True):
    """Framed pane on a flat wall. Returns frame, pane."""
    at, a, u, n = (Vector(v) for v in (at, across, up, out))
    quad = lambda w, h, d: [at + a * (x * w / 2) + u * (y * h / 2) + n * d for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pane = make(quad(wide, high, 0.052), [(0, 1, 2, 3)], C["lamp"] if lit else DARK, face_out=n, name="Pane")
    if lit:
        recolor(pane, lambda p, c: mix(mix(C["lamp"], PAINT, 0.3), mix(C["lamp"], (1, 1, 0.9), 0.35), 0.5 + (p - at).dot(a) / wide))
        pane = mat(GLOW, pane)[0]
    return [panel(quad(wide + 0.13, high + 0.13, 0), DARK, 0.05, 0, 0.03, 0, out=n), pane]


def cabin(i, rng):
    """One room of the wheel: x points outwards, y along the ring, z along the axle. No two are fitted out alike."""
    f = 0.84
    ring = lambda q: [(0.58 * q, -0.9 * q), (0.74 * q, -0.6 * q), (0.74 * q, 0.6 * q), (0.58 * q, 0.9 * q), (-0.5 * q, 0.9 * q), (-0.62 * q, 0.6 * q), (-0.62 * q, -0.6 * q), (-0.5 * q, -0.9 * q)]
    shell = CREAM if i != 5 else mix(STEEL, CREAM, 0.45)
    shell = tint(shell, rng, 0.07)
    verts, paints = [], []
    for z, q, c in ((-0.74, 0.84, shell), (-0.6, 1, worn(shell)), (0.6, 1, worn(shell)), (0.74, 0.84, shell)):
        verts += [Vector((x * f, y * f, z * f)) for x, y in ring(q)]
        paints += [c] * 8
    faces = [(j * 8 + a, j * 8 + (a + 1) % 8, (j + 1) * 8 + (a + 1) % 8, (j + 1) * 8 + a) for j in range(3) for a in range(8)] + [tuple(range(8)), tuple(range(24, 32))]
    out = [make(verts, faces, shell, paints, name="Cabin")]
    strap = PAINT if i in (0, 2, 3, 5, 6) else DARK
    way = 1 if i % 2 else -1
    out.append(box((0.05 * f, way * 0.5 * f, 0), (1.44 * f, 0.2 * f, 1.56 * f), strap, bevel=0.04))
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    wide, square, three = [(-0.14, 0.62, 0.0)], [(-0.1, 0.36, 0.0)], [(-0.44, 0.13, 0.05), (-0.13, 0.3, 0.0), (0.2, 0.13, 0.09)]  # place and length along the ring, offset
    rows = {0: wide, 1: square, 2: three, 3: square, 4: wide, 5: square, 6: three, 7: wide}[i]
    for q, (y, long, off) in enumerate(rows):
        y *= -way
        if rows is wide:  # round the corner from the wide one: small and off the middle, so that the two never pair up
            out += window((0.74 * f, 0.3 * way * f, 0.16), Z, Y, X, 0.24, 0.24 * f)
        else:
            out += window((0.74 * f, y * f, off), Z, Y, X, 0.34 if rows is not square else 0.46, long * f)
        for s in (-1, 1):
            if i in (4, 7) and s > 0:  # a small one instead, off the middle
                out += window(((0.06 + 0.16 * way) * f, -0.3 * way * f, s * 0.74 * f), X, Y, Z * s, 0.2, 0.2)
            else:
                out += window(((0.06 + off) * f, y * f, s * 0.74 * f), X, Y, Z * s, 0.26 if rows is not square else 0.4, long * f, lit=not (i == 6 and q == 2))
    if i in (1, 5):  # air lock on the rear side, and a grip
        out += [box((-0.34 * f, 0, 0.77 * f), (0.14, 0.7, 0.05), GUN, bevel=0)]
    if i in (3, 7):  # radiator towards the axle
        out += [box((-0.66 * f, q * 0.24, 0), (0.1, 0.07, 0.8), STEEL, bevel=0) for q in (-1, 0, 1)]
    if i in (2, 4):  # bottle on the roof
        out.append(put(lathe([(0, -0.34), (0.1, -0.3), (0.12, -0.2), (0.12, 0.2), (0.1, 0.3), (0, 0.34)], STEEL, 7, [GUN, STEEL, STEEL, STEEL, STEEL, GUN]), (-0.64 * f, 0.1, 0.12))[0])
    for s in (-1, 1):  # sleeve where the ring enters
        out.append(put(lathe([(0.34, 0.0), (0.36, 0.04), (0.33, 0.16), (0.24, 0.17)], DARK, 10, [DARK, worn(DARK), DARK, DARK]), (0, s * 0.74, 0), pitch=-90 * s)[0])
    return out


def wheel(rng):
    """Living ring around the axle, built around Z and laid down at the end; its own piece."""
    R, out = WHEEL_R, []
    for i in range(8):
        a = i * 45
        out += put(put(cabin(i, rng), (R, 0, 0)), yaw=a)
        # ring tube to the next cabin: three straight lengths, flange in the middle
        pts = [Vector((math.cos(t) * R, math.sin(t) * R, 0)) for t in [math.radians(a + d) for d in (10.5, 18.5, 26.5, 34.5)]]
        rings = [[p + p.normalized() * math.cos(q / 8 * TAU) * 0.24 + UP * math.sin(q / 8 * TAU) * 0.24 for q in range(8)] for p in pts]
        out += [make(u + v, [(q, 8 + q, 8 + (q + 1) % 8, (q + 1) % 8) for q in range(8)], STEEL if (i + j) % 5 else mix(STEEL, CREAM, 0.5), name="Tube") for j, (u, v) in enumerate(zip(rings, rings[1:]))]
        t = math.radians(a + 22.5)
        d, along = Vector((math.cos(t) * R, math.sin(t) * R, 0)), Vector((-math.sin(t), math.cos(t), 0))
        out.append(rod(d - along * 0.1, d + along * 0.1, 0.34, DARK, 8))
    for i in range(4):
        d = Vector((math.cos((i + 0.5) * math.pi / 2), math.sin((i + 0.5) * math.pi / 2), 0))
        out += [rod(d * 1.4, d * (R - 0.45), 0.15, CREAM, 8), rod(d * 2.3, d * 2.56, 0.31, PAINT, 10), rod(d * (R - 0.75), d * (R - 0.48), 0.3, DARK, 8), rod(d * 1.5, d * 1.74, 0.3, DARK, 8)]
        out += [rod(d * 1.5 + UP * s * 0.5, d * 2.34 + UP * s * 0.2, 0.055, DARK, 5) for s in (-1, 1)]  # end inside the clamp
        if i % 2:  # lift cable or pipe along two of the spokes
            side = Vector((-d.y, d.x, 0)) * 0.2
            out.append(rod(d * 1.55 + side, d * (R - 0.5) + side, 0.045, STEEL, 4))
    n = 16
    out.append(lathe([(1.0, -0.62), (1.42, -0.62), (1.54, -0.48), (1.54, 0.48), (1.42, 0.62), (1.0, 0.62), (1.0, -0.62)], DARK, n, [SOOT, worn(DARK), DARK, DARK, worn(DARK), SOOT, SOOT], start=0.5))
    out += o.ring_panels((1.54, -0.46), (1.54, -0.16), n, CREAM, rng, thick=0.07, rim=0, amount=0.07) + o.ring_panels((1.54, 0.16), (1.54, 0.46), n, CREAM, rng, thick=0.07, rim=0, amount=0.07)
    out.append(lathe([(1.5, -0.13), (1.66, -0.12), (1.66, 0.12), (1.5, 0.13)], PAINT, n, [PAINT, worn(PAINT), worn(PAINT), PAINT], start=0.5))
    for s in (-1, 1):
        out.append(rivets([(math.cos(q / 8 * TAU) * 1.24, math.sin(q / 8 * TAU) * 1.24, s * 0.62) for q in range(8)], (0, 0, s), 0.085, STEEL))
    return put(out, WHEEL, pitch=-90)


def dish():
    """Directional aerial on a fork; turns around DISH."""
    n = 16
    bowl = [(0.0, 0.0), (0.45, 0.07), (0.9, 0.3), (1.22, 0.66), (1.26, 0.7), (1.26, 0.62), (0.92, 0.2), (0.45, -0.05), (0.0, -0.1)]
    out = [lathe(bowl[::-1], CREAM, n, [STEEL, mix(STEEL, CREAM, 0.5), CREAM, CREAM, worn(CREAM), worn(STEEL), STEEL, STEEL, GUN][::-1])]
    out += [rod((math.cos(a) * 0.92, math.sin(a) * 0.92, 0.32), (math.cos(a) * 0.07, math.sin(a) * 0.07, 1.14), 0.035, DARK, 5) for a in (0.5, 0.5 + TAU / 3, 0.5 + TAU / 1.5)]
    out += [lathe([(0, 1.02), (0.14, 1.04), (0.16, 1.18), (0.09, 1.3), (0, 1.32)], PAINT, 8, [STEEL, STEEL, PAINT, PAINT, worn(PAINT)])]
    out += [lathe([(0.24, -0.34), (0.3, -0.3), (0.3, -0.06), (0.5, 0.0)], DARK, 10, [DARK, worn(DARK), DARK, DARK]), lathe([(0, -0.36), (0.24, -0.34)], GUN, 10)]
    out += [beam(Vector((math.cos(a), math.sin(a), 0)) * 0.25 + UP * -0.1, Vector((math.cos(a), math.sin(a), 0)) * 0.94 + UP * 0.17, 0.07, GUN, 0.1, bevel=0) for a in (0, TAU / 4, TAU / 2, TAU * 0.75)]
    way = Vector((-0.45, -0.52, 0.73)).normalized()  # bow, up and a little to the side
    turn = Matrix.Translation(Vector(DISH) + way * 0.24) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Scale(0.92, 4)  # so small that it clears wheel and roll bar at every angle
    for ob in flat(out):
        ob.data.transform(turn)
    return out, way


def solar(s, rng):
    """Two-leaf solar wing on a hinge; frame, cells, ribs on the underside."""
    u = lambda x: s * x
    out = [box((u(0.36), 0, 0), (0.9, 0.2, 0.2), DARK, bevel=0), box((u(0.12), 0, 0), (0.34, 0.8, 0.46), DARK, bevel=0)]
    cell = mix(DARK, C["teal_deep"], 0.55)
    for i in range(2):
        x = 1.42 + i * 1.44
        out += [box((u(x), 0, 0), (1.34, 1.72, 0.09), STEEL, bevel=0)]
        for a in (-1, 1):
            for j, y in enumerate((-0.55, 0, 0.55)):
                c = mix(cell, STEEL, 0.25 * rng.random())
                out.append(panel([(u(x + a * 0.32 + p * 0.28), y + q * 0.23, 0.045) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], c, 0.02, 0, 0.01, 0, out=(0, 0, 1)))
        out += [box((u(x), y, -0.08), (1.3, 0.09, 0.09), DARK, bevel=0) for y in (-0.5, 0.5)]
    out += [box((u(2.14), y, 0), (0.18, 0.24, 0.16), DARK, bevel=0) for y in (-0.5, 0.5)]
    out.append(rod((u(0.2), 0, -0.14), (u(1.5), 0, -0.1), 0.05, GUN, 5))
    out += [box((u(3.55), y, 0), (0.08, 0.3, 0.11), PAINT, bevel=0) for y in (-0.72, 0.72)]
    return put(out, (s * 2.62, 0, 0.2), roll=-12 * s)


def cruiser():
    rng = random.Random(53)
    g.HULL = CRUISER
    low = {0: GUN}
    metal = scout_hull(CRUISER, 3, rng, 1)
    metal += hull_plates(-6.9, -6.08, (0, 1, 2, 3), PAINT, rng, rim=0, colors=low) + nose_floor(-6.9, -6.08, rng) + [rib(-6.88, 0.14, 0.05)]
    metal += hull_plates(-5.92, -4.58, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07) + hull_plates(-4.42, -2.55, (0, 1, 2, 3), CREAM, rng, colors=low, amount=0.07)
    metal += hull_plates(-5.92, -4.58, (7,), BELLY, rng) + hull_plates(-4.42, -2.55, (7,), BELLY, rng)
    metal += [rib(-6.0, 0.16, 0.14), rib(-4.5, 0.18, 0.15)] + plate_rivets(-4.42, -2.55, 3, count=5) + plate_rivets(-5.92, -4.58, 3, count=4) + plate_rivets(-4.42, -2.55, 2, count=3)
    metal += belly((-0.9, 0.5), (1.1, 0.9))
    metal.append(panel([Vector((p.x * 0.92, 2.95, p.z * 0.92)) for p in section(2.9)], GUN, 0.07, 0, 0.04, 0.12, out=(0, 1, 0)))
    glow, glass = [], []
    for part, into in zip(wide_cockpit(rng), (metal, glow, glass)):
        into += part
    lamp, lit = nose_lamp(0.34, (0, -7.06, -0.44))
    metal += [nose_face(-7.0)] + lamp
    glow += lit

    # machine house behind the pilot; it carries the axle
    metal += [box((0, 2.5, 1.95), (2.1, 1.35, 1.2), STEEL, bevel=0.12, edge=True)]
    metal += put(o.louvre(0.9, 0.6, 3, GUN), (1.05, 2.5, 2.0), yaw=90)
    metal += [panel([(-1.05, 2.5 + a * 0.45, 2.0 + b * 0.38) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], CREAM, 0.06, 0, 0.02, 0.08, out=(-1, 0, 0)), box((-1.13, 2.72, 2.0), (0.06, 0.08, 0.3), PAINT, bevel=0)]
    n, z0 = 12, WHEEL[2]
    spine = [lathe([(1.2, 2.6), (1.24, 3.0), (1.24, 3.5), (1.24, 3.9), (0.9, 3.92), (0.9, 5.88), (1.2, 5.9), (1.2, 6.5)], SOOT, n, start=0.5)]
    spine += o.ring_panels((1.26, 2.98), (1.26, 3.42), n, CREAM, rng, thick=0.08, rim=0.07, amount=0.06)
    for y, r, w in ((3.56, 1.5, 0.2), (4.04, 1.4, 0.22), (5.76, 1.4, 0.22)):
        spine.append(lathe([(0.9, y - w / 2), (r - 0.05, y - w / 2), (r, y - w / 2 + 0.05), (r, y + w / 2 - 0.05), (r - 0.05, y + w / 2), (0.9, y + w / 2)], DARK, 16, [DARK, DARK, worn(DARK), worn(DARK), DARK, DARK], start=0.5))
    spine += o.ring_panels((1.22, 5.9), (1.22, 6.3), n, CREAM, rng, thick=0.07, rim=0.07, amount=0.06)
    spine.append(lathe([(1.0, 6.3), (1.98, 6.32), (2.06, 6.4), (2.06, 6.56), (1.98, 6.64), (0.9, 6.66)], DARK, n, [GUN, DARK, worn(DARK), worn(DARK), STEEL, mix(STEEL, DARK, 0.4)], start=0.5))
    spine.append(rivets([(math.cos((q + 0.5) / 12 * TAU) * 1.72, math.sin((q + 0.5) / 12 * TAU) * 1.72, 6.31) for q in range(0, 12, 2)], (0, 0, -1), 0.07, STEEL))
    for a in (20, 88, 200, 270):  # gussets between neck and thrust plate
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        spine.append(beam(d * 1.28 + UP * 5.95, d * 1.85 + UP * 6.34, 0.12, GUN, bevel=0))
    # its back is what other players see most: six riveted plates in a frame of ribs, a hatch, a cable, a pipe
    polar = lambda a, r, z=6.655: Vector((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, z))
    for a in (30, 150, 270, 90, 210, 330):
        spine.append(beam(polar(a, 0.95, 6.72), polar(a, 1.98 if a in (90, 210, 330) else 1.4, 6.69), 0.13, GUN, 0.16, bevel=0))
    for i, a in enumerate((72, 108, 192, 228, 312, 348)):
        c = (CREAM, mix(STEEL, CREAM, 0.4), CREAM, CREAM, mix(STEEL, CREAM, 0.4), CREAM)[i]
        w = 15.5
        spine.append(panel([polar(a - w, 1.1), polar(a + w, 1.1), polar(a + w, 2.0), polar(a - w, 2.0)], tint(c, rng, 0.05), 0.07, 0, 0.03, 0.08, out=UP))
        spine.append(rivets([polar(a + q, 1.86, 6.725) for q in (-11, 11)] + [polar(a, 1.27, 6.725)], UP, 0.045, mix(STEEL, DARK, 0.5)))
    spine += [panel([polar(228 + q, t, 6.72) for q, t in ((-8, 1.38), (8, 1.38), (7, 1.76), (-7, 1.76))], GUN, 0.05, 0, 0.02, 0.05, out=UP), beam(polar(224, 1.57, 6.8), polar(232, 1.57, 6.8), 0.06, PAINT, bevel=0)]
    spine.append(tube([polar(118, 1.15, 6.75), polar(112, 1.5, 6.84), polar(128, 1.8, 6.84), polar(139, 1.8, 6.62)], 0.055, RUBBER, 4, 2))
    spine.append(tube([polar(300, 1.1, 6.78), polar(308, 1.55, 6.84), polar(348, 1.55, 6.84), polar(356, 1.5, 6.66)], 0.05, PAINT, 4, 2))
    metal += stern(spine, (0, 0, z0))
    for s in (-1, 1):
        metal += [rod((s * 1.35, 2.95, -0.85), (s * 0.72, 3.56, 0.2), 0.11, STEEL, 6), rod((s * 1.95, 2.95, 0.35), (s * 1.3, 3.56, 0.85), 0.11, STEEL, 6)]
        metal += [box((s * 1.35, 3.02, -0.85), (0.36, 0.16, 0.36), DARK, bevel=0), box((s * 1.95, 3.02, 0.35), (0.36, 0.16, 0.36), DARK, bevel=0)]
    metal.append(tube([(0.3, 3.0, -0.3), (0.35, 3.3, -0.35), (0.3, 3.55, -0.1), (0.25, 3.62, 0.1)], 0.07, RUBBER, 5, 3))

    # one large engine, three small ones around it: one on top, two below
    parts, hot, mouth = motor((0, z0), 1.05, 6.3, 8.3, 1.2, rng, sides=18, ribs=8)
    metal += parts
    glow += hot
    nozzles = [("Nozzle", mouth, 1.2, "main")]
    for name, a in (("NozzleTop", 90), ("NozzleRight", 210), ("NozzleLeft", 330)):
        at = (math.cos(math.radians(a)) * 1.86, z0 + math.sin(math.radians(a)) * 1.86)
        parts, hot, mouth = motor(at, 0.52, 6.3, 7.6, 0.55, rng, n=8, sides=12, ribs=4)
        metal += parts
        glow += hot
        nozzles.append((name, mouth, 0.55, "main"))

    # mast of the dish with its brace
    mx, my, mz = DISH
    metal += [box((-1.72, 2.55, 1.35), (0.5, 0.5, 0.36), DARK, (0, -40, 0), bevel=0), rod((-1.74, 2.58, 1.35), (mx, my, mz - 0.2), 0.12, STEEL, 7), rod((-1.0, 2.75, 2.35), (mx * 0.965, my * 0.99, mz - 0.75), 0.06, DARK, 5)]
    metal += [rod((mx, my, mz - 0.32), (mx, my, mz + 0.02), 0.2, DARK, 8), rod((mx - 0.02, my, mz - 0.5), (mx, my, mz - 0.4), 0.17, PAINT, 8)]
    metal += whip(1.72, 1.98, 1.95)
    for s in (-1, 1):
        metal += solar(s, rng)
        # side tanks low beside the bow, each on two brackets, feed line into the hull
        metal += put(tank(0.5, 2.5, 12, hoops=(-0.26, 0.28)), (s * 2.7, -4.3, -0.28), yaw=-13 * s, pitch=-90)
        metal += [box((s * x, y, -0.28), (0.5, 0.3, 0.44), DARK, (0, 0, -13 * s), bevel=0) for x, y in ((2.1, -4.95), (2.42, -3.62))]
        metal.append(tube([(s * 2.42, -5.5, -0.28), (s * 2.34, -5.78, -0.3), (s * 2.0, -5.84, -0.34), (s * 1.5, -5.72, -0.36)], 0.07, STEEL, 5, 3))
        metal += rail((s * 2.5, -1.9, 1.45), (s * 2.66, 0.3, 1.6), s)
        metal += step(-1.45, -0.68, s)
    metal += hatch(-1.45, 0.05, 1) + hatch(-1.45, 0.05, -1) + hatch(2.18, 0.0, 1, 0.7, 0.6, mix(STEEL, DARK, 0.3))
    metal += [scrape((-0.8, -5.3, 0.78), (0, -0.36, 0.93), 0.16, 3), scrape((0.9, -3.3, 1.51), (0, -0.34, 0.94), 0.14, 4), scrape(skin(0.3, -0.5, 1), (1, 0, 0), 0.13, 5), scrape(skin(-2.1, -0.4, -1), (-1, 0, 0), 0.15, 7)]
    sockets, feet = landing_legs(((1.3, -3.6, 0.95), (1.5, 1.9, 0.95)))
    metal += sockets
    weather(metal, 6.9, -4.9, 4.0)
    made = finish(metal, glow, glass, feet)
    ring = o.done(wheel(rng), reach=1.0, shade=0.45, ground=0.0, smooth=24)  # shaded alone: it turns
    made["wheel_metal"], made["wheel_glow"] = ring[METAL], ring[GLOW]
    bowl, way = dish()
    made["dish_metal"] = o.done(bowl, reach=1.0, shade=0.45, ground=0.0, smooth=30)[METAL]
    extra = {
        "Wheel": {"pieces": ["ring_ship_wheel_metal", "ring_ship_wheel_glow"], "axisPoint": spot(WHEEL), "axisDirection": [0, 0, 1], "storeUnrotated": True, "lowestPoint": -3.29, "radius": round(max(math.hypot(v.co.x, v.co.z - WHEEL[2]) for v in made["wheel_metal"].data.vertices), 2)},
        "Dish": {"pieces": ["ring_ship_dish_metal"], "pivot": spot(DISH), "looksAt": spot(way), "bearingAxis": [0, 1, 0], "elevationAxis": [1, 0, 0], "minElevation": 25, "sweepRadius": round(max((v.co - Vector(DISH)).length for v in made["dish_metal"].data.vertices), 2)},
    }
    return made, {"BeamMount": (0, -7.5, -0.44), "NoseLamp": (0, -7.3, -0.44), "lamps": [("Nose", (0, -7.3, -0.44), -1, "search")], "nozzles": nozzles, "extra": extra}


SHIPS = {"hopper": ("hopper_ship", hopper), "ranger": ("ranger_ship", ranger), "ring": ("ring_ship", cruiser)}


# ---------------------------------------------------------------- pictures

def pilot():
    """Grey avatar of 5 studs with big hair, seated by the game: root 1.5 above the seat point, legs forward."""
    x, y, z = SEAT
    grey = (0.5, 0.5, 0.52)
    parts = [box((0, y, z + 1.5), (2, 1, 2), grey, bevel=0.1), box((0, y, z + 3.1), (1.2, 1.2, 1.15), (0.62, 0.6, 0.58), bevel=0.25), box((0, y + 0.15, z + 3.45), (1.75, 1.75, 1.2), (0.33, 0.31, 0.32), bevel=0.35)]
    parts += [box((s * 0.5, y - 1.0, z + 0.5), (0.95, 2, 0.95), (0.4, 0.4, 0.43), bevel=0.08) for s in (-1, 1)]
    parts += [box((s * 1.5, y - 0.35, z + 1.6), (0.95, 0.95, 2), (0.58, 0.57, 0.56), (-35, 0, 0), bevel=0.08) for s in (-1, 1)]
    return k.keep(parts, "Pilot")


# flat views in the frames of the concept sheet: yaw, pitch, panel size, padding
SUNS = {"front": (0.9, 0, 0.5), "side": (0.9, 0, -1.1), "back": (0.9, 0, 2.7), "top": (0.5, 0.3, 0)}
SHEET = {"front": (0, 0), "side": (-90, 0), "back": (180, 0), "top": (-90, 89.9)}
STAND, FLY, NIGHT = (0.5, 0.66, 0.8), (0.02, 0.03, 0.07), (0.01, 0.015, 0.04)
# name: camera place (distances for a ship of 13 studs, scaled with the ship), target, field of view, legs, sky, engines on, fixed distance
VIEWS = {
    "behind": ((5.5, 15.5, 8.5), (0, 0.4, 0.5), 42, False, STAND, False),
    "rear_left": ((11, 13, 4.5), (0, 0.8, 0.2), 40, True, STAND, False),
    "rear_right": ((-11, 13, 4.5), (0, 0.8, 0.2), 40, True, STAND, False),
    "bow_left": ((9.5, -14.5, 4.6), (0, 0, 0.1), 40, True, STAND, False),
    "bow_right": ((-9.5, -14.5, 4.6), (0, 0, 0.1), 40, True, STAND, False),
    "belly": ((7, 11, -11), (0, 0, 0), 44, False, STAND, False),
    "belly_bow": ((-7, -12, -10), (0, 0, 0), 44, True, STAND, False),
    "above": ((4, 6, 19), (0, 0, 0), 42, True, STAND, False),
    "flight": ((7, 17, 7.5), (0, 1, 0.2), 44, False, FLY, True),
    "night": ((-9.5, -14.5, 4.6), (0, 0, 0.1), 40, True, NIGHT, False),
    "night_rear": ((11, 13, 4.5), (0, 0.8, 0.2), 40, True, NIGHT, True),
}
FIXED = {  # as the game looks at it, and close-ups: not scaled
    "game": ((0, 27, 8.5), (0, -18, 0), 70, False, FLY, True),
    "landing": ((0, 20, 30), (0, 0, 0), 30, True, STAND, False),
    "cockpit": ((3.6, 7.0, 7.4), (0, 0, 1.6), 42, False, STAND, False),
    "eyes": ((0, 0.3, 4.2), (0, -12, 0.2), 75, False, STAND, False),
    "seat_side": ((7.5, -5.5, 4.2), (0, 0, 1.9), 42, False, STAND, False),
}
CLOSE = {
    "hopper_ship": {"c_stern": ((6.0, 9.5, 3.4), (0.4, 3.4, 0.1), 34), "c_side": ((9.5, -2.5, 1.6), (1.4, -0.3, -0.3), 34), "c_nose": ((-4.2, -9.5, 2.6), (0, -2.8, 0.2), 34), "c_bell": ((1.6, 11.5, 0.6), (0, 4.5, 0), 26), "c_screen": ((5.0, -5.5, 4.2), (0.4, -1.2, 1.7), 30), "c_belly": ((3, 4, -8), (0, 0.5, 0), 40), "c_bow_low": ((-3, -8, -4.5), (0, -2.6, -0.8), 34), "c_back": ((0, 15, 1.2), (0, 0, 0.4), 32)},
    "ranger_ship": {"c_stern": ((6.5, 13.5, 6.0), (0.6, 3.6, 1.2), 38), "c_booster": ((11.5, -4.5, 4.2), (4.2, 1.2, 1.3), 36), "c_bells": ((1.6, 14.5, 1.6), (0, 4.5, 1.0), 42), "c_nose": ((-5.0, -13.5, 3.0), (0, -5.0, 0.2), 32), "c_tail": ((-6.5, 7.5, 6.2), (0, 3.4, 2.3), 34), "c_belly": ((4, 6, -10), (0.5, 0.5, 0), 48), "c_bow_low": ((-4, -12, -5.5), (0, -5.6, -0.5), 34), "c_strut": ((6.5, -5.5, 4.0), (3.0, 0.3, 1.4), 30)},
    "ring_ship": {"c_stern": ((7.5, 15.5, 5.0), (0, 6.4, 1.2), 38), "c_wheel": ((9.5, 0.5, 6.5), (2.2, 4.9, 2.2), 38), "c_cabin": ((4.6, -1.0, 8.2), (1.4, 4.9, 4.9), 30), "c_bells": ((1.4, 18.5, 2.2), (0, 7.5, 1.3), 34), "c_nose": ((-5.5, -13.0, 3.0), (0, -4.8, 0.2), 34), "c_dish": ((-8.0, -3.5, 6.0), (-1.6, 2.4, 2.8), 30), "c_solar": ((9.0, -5.5, 4.5), (3.4, -0.2, 0.4), 32), "c_belly": ((4, 7, -11), (0, 0.8, 0), 48), "c_bow_low": ((-4, -12, -5.5), (0, -5.4, -0.5), 34), "c_back": ((0, 21, 2.2), (0, 6, 1.4), 32), "c_plate": ((3.6, 11.5, 4.0), (0.6, 6.6, 1.9), 34), "c_axle": ((6.0, 1.0, 4.0), (0.3, 4.3, 1.4), 32)},
}


class Rig:
    """Camera, light, floor and figure around the pieces of a ship."""

    def __init__(self, pieces, folder, nozzles=()):
        self.pieces, self.folder = pieces, Path(folder)
        self.scene = scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.view_settings.view_transform = "Standard"
        scene.eevee.taa_render_samples = 24
        world = scene.world = bpy.data.worlds.new("Sky")
        world.use_nodes = True
        self.sky = world.node_tree.nodes["Background"]
        self.sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        self.sun.data.angle, self.sun.data.color = 0.05, (1, 0.93, 0.82)
        bpy.context.collection.objects.link(self.sun)
        self.eye = scene.camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
        bpy.context.collection.objects.link(self.eye)
        self.man = pilot()
        bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, GROUND))
        self.floor = bpy.context.object
        k._paint(self.floor, [(0.4, 0.44, 0.31)] * 4)
        self.fires = []
        for _, at, r, _kind in nozzles:
            s = r / 0.96
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(at[0], at[1] + 0.9 * s, at[2]), scale=(0.66 * s, 3.0 * s, 0.66 * s))
            self.fires.append(bpy.context.object)
            k._paint(self.fires[-1], [(1, 0.75, 0.47)] * len(self.fires[-1].data.vertices))
            g.look_of(self.fires[-1], GLOW)
        self.black = None
        points = [v.co for kind, ob in pieces.items() for v in ob.data.vertices]
        self.points = points
        self.size = max(max(p[i] for p in points) - min(p[i] for p in points) for i in range(3))

    def dress(self, black):
        if self.black == black:
            return
        self.black = black
        for kind, ob in {**self.pieces, "pilot": self.man, "floor": self.floor}.items():
            g.look_of(ob, GLOW if kind.endswith("glow") else kind, black)

    def shoot(self, name, size, legs=True, sky=STAND, fire=False, man=True, floor=True, black=False, sun=(0.75, 0.25, 0.55), samples=None):
        self.dress(black)
        for kind, ob in self.pieces.items():
            ob.hide_render = kind == LEGS and not legs or black and kind == GLASS
        self.man.hide_render = not man
        self.floor.hide_render = black or not legs or not floor
        for ob in self.fires:
            ob.hide_render = black or not fire
        dark = sky == NIGHT
        self.sky.inputs[0].default_value = (1, 1, 1, 1) if black else (*sky, 1)
        self.sky.inputs[1].default_value = 1.0 if black else 1.5 if dark else 3.0 if sky == FLY else 0.65
        self.sun.data.energy = 0.12 if dark else 3.4
        self.sun.rotation_euler = sun
        self.scene.render.resolution_x, self.scene.render.resolution_y = size
        self.scene.render.filepath = str(self.folder / f"{name}.png")
        bpy.ops.render.render(write_still=True)

    def look(self, place, target, view):
        self.eye.data.type, self.eye.data.sensor_fit = "PERSP", "VERTICAL"
        self.eye.data.angle, self.eye.data.shift_x, self.eye.data.shift_y = math.radians(view), 0, 0
        self.eye.location = place
        self.eye.rotation_euler = (Vector(target) - Vector(place)).to_track_quat("-Z", "Y").to_euler()

    def flat(self, yaw, pitch, size, pad, points=None, dist=0, scale=None):
        """Camera of the concept sheets (draw.mjs), fitted to `points`. Returns pixels per stud."""
        points = points or self.points
        a, b = math.radians(yaw), math.radians(pitch)
        to = lambda x, y, z: Vector((x, -z, y))
        e, r = to(math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)), to(math.cos(a), 0, -math.sin(a))
        u = e.cross(r)
        c = Vector([(min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)])
        rows = []
        for p in points:
            q = p - c
            f = dist / (dist - q.dot(e)) if dist else 1
            rows.append((q.dot(r) * f, q.dot(u) * f))
        x0, x1, y0, y1 = min(p[0] for p in rows), max(p[0] for p in rows), min(p[1] for p in rows), max(p[1] for p in rows)
        w, h = size
        s = scale or min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0))
        cam = self.eye.data
        cam.sensor_fit, cam.clip_end = "HORIZONTAL", 500
        cam.type = "PERSP" if dist else "ORTHO"
        if dist:
            cam.angle = 2 * math.atan(w / s / 2 / dist)
        else:
            cam.ortho_scale = w / s
        cam.shift_x, cam.shift_y = (x0 + x1) / 2 / (w / s), (y0 + y1) / 2 / (w / s)
        self.eye.matrix_world = Matrix((r, u, e)).transposed().to_4x4()
        self.eye.location = c + e * (dist or 60)
        return s


def flat_views(rig, ship):
    """The model in the cameras of its concept sheet, in colour and in black."""
    size = (1016, 604)
    hero = (42 if ship == "ring_ship" else 38, 18)
    one = min(rig.flat(*v, size, 52) for v in SHEET.values())
    for name, v in SHEET.items():
        rig.flat(*v, size, 52, scale=one)
        rig.shoot("s_" + name, size, sky=(0.78, 0.82, 0.86), man=False, floor=False, sun=SUNS[name])
    rig.flat(*hero, (1240, 1262), 215, dist=rig.size * 5)
    rig.shoot("s_hero", (1240, 1262), sky=(0.09, 0.13, 0.19), man=False, floor=False, sun=(0.75, 0.25, 0.9))
    for name, v in {**SHEET, "hero": hero}.items():
        rig.flat(*v, (640, 480), 40, dist=rig.size * 5 if name == "hero" else 0)
        rig.shoot("k_" + name, (640, 480), black=True, man=False)


def pictures(rig, ship, names, size=(960, 720)):
    grow = rig.size / 13
    every = {**VIEWS, **FIXED, **{n: (*v, True, STAND, False) for n, v in CLOSE.get(ship, {}).items()}}
    for name in names or [*every, "flat"]:
        if name == "flat":
            flat_views(rig, ship)
            continue
        place, target, view, legs, sky, fire = every[name]
        rig.look(Vector(place) * (grow if name in VIEWS else 1), target, view)
        rig.shoot(name, (1280, 720) if name == "game" else size, legs, sky, fire, man=name in ("cockpit", "seat_side", "flight", "game", "behind", "landing"))


# ---------------------------------------------------------------- export

def spot(p):
    return [round(-p[0], 3) + 0.0, round(p[2], 3) + 0.0, round(p[1], 3) + 0.0]


def export(ship, pieces, points, target):
    """Meshes and the places the game needs, in Roblox axes."""
    material = lambda kind: "Neon" if kind.endswith("glow") else "Glass" if kind == GLASS else "Metal"
    triangles, spans = {}, {}
    for kind, piece in pieces.items():
        piece.name = f"{ship}_{kind}"
        k.export(piece, target / f"{ship}_{kind}.json", {"material": material(kind)})
        triangles[piece.name] = len(piece.data.loop_triangles)
        rows = [spot(v.co) for v in piece.data.vertices]
        spans[piece.name] = [[round(f(p[i] for p in rows), 2) for i in range(3)] for f in (min, max)]
    low = [min(s[0][i] for s in spans.values()) for i in range(3)]
    high = [max(s[1][i] for s in spans.values()) for i in range(3)]
    data = {
        "ship": ship, "axes": "Roblox, relative to the middle of the physics box, nose -Z", "ground": GROUND,
        "SeatPoint": spot(SEAT), "BeamMount": spot(points["BeamMount"]), "NoseLamp": spot(points["NoseLamp"]),
        "Nozzles": [{
            "name": n, "kind": kind, "position": spot(p), "radius": r, "direction": [0, 0, 1],
            # two eggs as in glider_stock.py, scaled from the glider's mouth of 0.96; boosters only burn while the player boosts
            "flames": [{"part": part, "size": [round(wide * r / 0.96, 2)] * 2 + [round(long * r / 0.96, 2)], "position": spot((p[0], p[1] + 0.3 * r / 0.96, p[2]))} for part, wide, long in (("outer", 1.15, 6), ("core", 0.65, 4))],
        } for n, p, r, kind in points["nozzles"]],
        "Lamps": [{"name": n, "position": spot(p), "direction": [0, 0, -1 if way < 0 else 1], "kind": kind} for n, p, way, kind in points["lamps"]],
        **points.get("extra", {}),
        "physicsBox": list(BOX), "reach": {"min": low, "max": high, "size": [round(b - a, 2) for a, b in zip(low, high)]},
        "beyondBox": {"front": round(-low[2] - 6, 2), "back": round(high[2] - 6, 2), "left": round(-low[0] - 3, 2), "right": round(high[0] - 3, 2), "up": round(high[1] - 2.5, 2), "down": round(-low[1] - 2.5, 2)},
        "spans": spans, "triangles": {**triangles, "total": sum(triangles.values())},
    }
    (target / f"{ship}_points.json").write_text(json.dumps(data, indent=1))
    print("SHIP", ship, data["triangles"], data["beyondBox"])


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    target, which = Path(arguments[0]), arguments[1]
    target.mkdir(parents=True, exist_ok=True)
    k.reset()
    ship, build = SHIPS[which]
    made, places = build()
    export(ship, made, places, target)
    if "--nopics" not in arguments:
        folder = target / "work" / which
        folder.mkdir(parents=True, exist_ok=True)
        pictures(Rig(made, folder, places["nozzles"]), ship, [a for a in arguments[2:] if not a.startswith("--")])
