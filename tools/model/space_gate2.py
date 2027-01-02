"""The landing gate and the photo spot in the kit style (docs/STIL.md, "Technik im Baukasten-Stil"). space_harbour.py registers them under
the old names `space_gate` and `space_photo`, so its scenes (facts, small, fars, colliders, count) work as before.

Alone: blender -b --factory-startup --python tools/model/space_gate2.py -- OUT_DIR [space_gate] [space_photo]
writes only the meshes of these two (with space_gate_far) to OUT_DIR, and no anchors file.

Gate: 16 straight modules between 16 coupling rings, origin = middle of the opening, flown through along Y, nothing within 60.5 of the axis.
Photo spot: opening 56 x 40 (X, Z), the camera and the place to stop are on the +Y side.
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
from mathutils import Matrix, Vector, noise

import kit as k
import outpost as o
import quarter_lake as q
from outpost import GLOW, METAL, flat, lathe, make, mat, put, recolor, tint
from quarter_lake import bar

mix, rgb, TAU, V = k.mix, k.rgb, math.tau, Vector
UP, X, Y = V((0, 0, 1)), V((1, 0, 0)), V((0, 1, 0))
HULL, GREY, DARK, SOOT = rgb(234, 230, 219), rgb(146, 149, 150), rgb(70, 76, 84), rgb(36, 38, 44)
ORANGE, WARM, RUST, PETROL = rgb(217, 105, 47), rgb(255, 194, 122), rgb(122, 74, 52), rgb(70, 96, 100)
STEEL, CELL, EARTH = mix(GREY, HULL, 0.4), rgb(44, 58, 84), rgb(120, 104, 84)
PALE = mix(HULL, (1, 1, 1), 0.3)
h = None  # space_harbour, which sets this when it registers the two: raw, quads, loft, cap, section, truss, nozzle, far_done

# ---------------------------------------------------------------- shared pieces


def block(at, size, color, turn=(0, 0, 0), skip=(), tilt=1.0):
    """Plain box whose hidden sides (out of "xXyYzZ") are left away; the edges on top are lighter. tilt < 1 draws the top in."""
    w, d, t = (s / 2 for s in size)
    verts = [V((x * w * s, y * d * s, z * t)) for z, s in ((-1, 1), (1, tilt)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    sides = {"y": (0, 1, 5, 4), "X": (1, 2, 6, 5), "Y": (2, 3, 7, 6), "x": (3, 0, 4, 7), "Z": (4, 5, 6, 7), "z": (3, 2, 1, 0)}
    ob = h.raw(verts, [f for key, f in sides.items() if key not in skip], [mix(color, SOOT, 0.3)] * 4 + [o.worn(color)] * 4, "Block")
    r = [math.radians(a) for a in turn]
    ob.data.transform(Matrix.Translation(at) @ Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[0], 4, "X"))
    return ob


def turned(rows, sides=10, at=(0, 0, 0), way=UP, start=0.5):
    """Turned piece along `way`, rows of (radius, height, colour) from behind to the front."""
    ob = lathe([(r, z) for r, z, _ in rows], DARK, sides, [c for *_, c in rows], start=start)
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def hoop(rows, color, edge=None):
    """Band around a body: rows of points from one side to the other."""
    light = edge or o.worn(color)
    tones = [light if i == len(rows) // 2 - 1 else color for i in range(len(rows))]
    return h.loft(rows, lambda i, j: (tones[i], False), 0, name="Band")


def bell(at, way, size, sides=10):
    """Engine bell: throat, heat colours outside, soot inside."""
    s = size
    return turned([(0.42 * s, -0.4 * s, DARK), (0.5 * s, 0.35 * s, mix(RUST, GREY, 0.5)), (0.95 * s, 1.7 * s, mix(RUST, GREY, 0.3)), (1.06 * s, 1.95 * s, o.worn(GREY)), (0.94 * s, 1.95 * s, SOOT), (0.34 * s, 0.35 * s, SOOT), (0, 0.35 * s, mix(SOOT, RUST, 0.4))], sides, at, way)


def jets(at, out, side, size=1.0, color=DARK, arms=((1, 0), (-1, 0), (0, 1), (0, -1))):
    """Steering block on a foot: a housing with up to four small nozzles across `out`."""
    out, side = V(out).normalized(), V(side).normalized()
    other = out.cross(side)
    m = Matrix((side, other, out)).transposed().to_4x4()
    body = [block((0, 0, 0.9 * size), (2.5 * size, 2.5 * size, 1.9 * size), color, skip="z", tilt=0.8)]
    for a, b in arms:
        w = V((a, b, 0))
        body.append(turned([(0.42 * size, 1.1 * size, GREY), (0.78 * size, 2.3 * size, mix(RUST, GREY, 0.35)), (0.6 * size, 2.3 * size, SOOT), (0, 1.5 * size, SOOT)], 5, V((0, 0, 0.95 * size)), w))
    for ob in body:
        ob.data.transform(Matrix.Translation(at) @ m)
    return body


def spots(points, normal, size, color):
    """Bolt heads as little flat-topped pyramids."""
    n = V(normal).normalized()
    m = n.to_track_quat("Z", "Y").to_matrix()
    verts, faces, paints = [], [], []
    for p in points:
        i = len(verts)
        verts += [V(p) + m @ V((x * size * s, y * size * s, z * size)) for s, z in ((1, 0), (0.62, 0.6)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        paints += [mix(color, SOOT, 0.5)] * 4 + [o.worn(color)] * 4
        faces += [(i + e, i + (e + 1) % 4, i + 4 + (e + 1) % 4, i + 4 + e) for e in range(4)] + [(i + 4, i + 5, i + 6, i + 7)]
    return h.raw(verts, faces, paints, "Bolts")


def ladder(a, b, side, wide=1.5, step=1.45, color=ORANGE, thick=0.14):
    a, b, side = V(a), V(b), V(side).normalized() * wide / 2
    n = max(int((b - a).length / step), 2)
    return [bar(a + side * s, b + side * s, thick, color, 4) for s in (-1, 1)] + [bar(a.lerp(b, (i + 0.5) / n) - side, a.lerp(b, (i + 0.5) / n) + side, thick * 0.8, STEEL, 3) for i in range(n)]


def railing(points, high, gap, color=ORANGE):
    """Posts stand in the deck, two bars run through them."""
    out, points = [], [V(p) for p in points]
    for i, (a, b) in enumerate(zip(points, points[1:])):
        n = max(round((b - a).length / gap), 1)
        out += [bar(a.lerp(b, j / n) - UP * 0.1, a.lerp(b, j / n) + UP * high, 0.17, GREY, 4) for j in range(n + (i == len(points) - 2))]
        out += [bar(a + UP * high, b + UP * high, 0.2, color, 4), bar(a + UP * high * 0.52, b + UP * high * 0.52, 0.12, GREY, 3)]
    return out


def lamp_head(at, way, size):
    """Work lamp: dark shade, lit pane that stands back in it."""
    metal = turned([(0, -0.9 * size, DARK), (0.5 * size, -0.8 * size, DARK), (1.0 * size, 0, o.worn(DARK)), (0.86 * size, 0, SOOT), (0.7 * size, -0.3 * size, SOOT)], 8, at, way)
    pane = turned([(0.78 * size, -0.16 * size, (1, 1, 1)), (0, -0.14 * size, (1, 1, 1))], 8, at, way)
    return [metal], [pane]


# ---------------------------------------------------------------- gate: the ring

N, STEP = 16, 22.5
R0, R1, HALF = 61.0, 69.8, 4.2  # a module from its inner to its outer face, and half its depth along Y
LEAN = math.tan(math.radians(STEP / 2))


def on_ring(objects, a):
    """Local frame of a module: X along the ring, Y as it is, Z = distance from the middle of the opening."""
    a = math.radians(a)
    m = Matrix(((math.sin(a), 0, math.cos(a)), (0, 1, 0), (-math.cos(a), 0, math.sin(a)))).to_4x4()
    objects = flat(objects)
    for ob in objects:
        ob.data.transform(m)
    return objects


def ring_point(a, r, y=0.0, along=0.0):
    a = math.radians(a)
    return V((math.cos(a) * r + math.sin(a) * along, y, math.sin(a) * r - math.cos(a) * along))


def cut(u, grow=0.0, r0=R0, r1=R1, half=HALF, c=1.7):
    """Section of a module, u = -1 .. 1 from end to end. The ends lean, so that they lie flat against the coupling rings."""
    mid, high = (r0 + r1) / 2, r1 - r0
    return [V((u * ((mid + z) * LEAN - 0.9), y, mid + z)) for y, z in h.section(half * 2 + grow * 2, high + grow * 2, c)]


def coupling(rng, grip=STEEL, open_=(True, True)):
    """Ring between two modules, with a clamp across it on both flanks. open_: on which side one can look into the module beside it."""
    w = 1.25
    f = lambda x, g: [V((x, y, (R0 + R1) / 2 + 0.2 + z)) for y, z in h.section(HALF * 2 + g * 2, R1 - R0 + g * 2, 1.9)]
    rows = [f(-w, -0.1), f(-w, 0.6), f(w, 0.6), f(w, -0.1)]
    parts = [h.loft(rows, lambda i, j: (tint(mix(DARK, GREY, 0.35 if i == 1 else 0), rng, 0.08), False), 0), *(h.cap(rows[-1 if s > 0 else 0], X * s, DARK) for s, o_ in zip((-1, 1), open_) if o_)]
    for s in (-1, 1):
        parts.append(block((0, s * (HALF + 0.75), 65.6), (3.4, 1.7, 0.9), grip, (-90 * s, 0, 0), "z", 0.75))
    return parts


def light_trays(lit=(-9.2, 9.2)):
    """Guiding lights: on the two inner edges of every module, so that one sees them from both sides of the gate."""
    metal, glow = [], []
    for s in (-1, 1):
        n = V((0, s, -1)).normalized()
        e = V((0, s, 1)).normalized()
        mid = V((0, s * (HALF - 0.85), R0 + 0.85))
        a, b = lit
        def strip(x0, x1, w0, w1, z0, z1, color, edge, ends=True):
            low, top = [[mid + n * z + e * y + X * x for x, y in ((x0, -w), (x1, -w), (x1, w), (x0, w))] for w, z in ((w0, z0), (w1, z1))]
            sides = [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4) if ends or j in (0, 2)]
            ob = make(low + top, sides + [(4, 5, 6, 7)], color, [color] * 4 + [edge] * 4, face_out=n)
            return ob
        metal.append(strip(-11.35, 11.35, 1.0, 0.95, -0.1, 0.34, DARK, o.worn(DARK), False))
        glow.append(strip(a, b, 0.62, 0.56, 0.3, 0.58, (1, 1, 1), (1, 1, 1), False))
    return metal, glow


def hull_module(rng, color=HULL, bays=2, odd=None, skip=()):
    """Closed module: bolted plates between ribs. Sides of its section: 0 inner face, 1 and 7 inner edges (under the lights),
    2 flank +Y, 4 outer face, 6 flank -Y, 3 and 5 the edges between them."""
    parts, edge = [], [-1 + 2 * i / bays for i in range(bays + 1)]

    def tone(i, j):
        if (i, j) in skip:
            return None
        if j in (1, 7):
            return (GREY, False)
        c = odd[1] if odd and (i, j) in odd[0] else color
        return (tint(mix(color, GREY, 0.55), rng, 0.07), False) if j in (0, 3, 5) else tint(c, rng, 0.07)
    parts.append(h.loft([cut(u) for u in edge], tone, 0.34, 0.16))
    for u in edge[1:-1]:
        w = 0.035
        rib = [cut(u - w, 0.0), cut(u - w, 0.42), cut(u + w, 0.42), cut(u + w, 0.0)]
        parts.append(h.loft(rib, lambda i, j: None if j in (0, 1, 7) else (o.worn(DARK) if i == 1 else DARK, False), 0))
    return parts


def conduit(s, z=67.3, ends=(-9.4, 9.4), color=GREY):
    """Pipe on a flank (s = side of Y) from one junction box to the other, held in the middle."""
    y = s * (HALF + 0.62)
    return [bar((ends[0], y, z), (ends[1], y, z), 0.36, color, 4)] + [block((x, s * (HALF + 0.6), z), (1.5, 1.2, 1.5), DARK, skip="yY"[s < 0]) for x in ends]


def flank_hatch(x, s, wide=3.6, high=4.0, z=65.2, color=STEEL, grip=ORANGE):
    """Service hatch on a flank: frame, lid, a grip."""
    y = s * (HALF + 0.14)
    parts = [block((x, y + s * 0.16, z), (wide, high, 0.42), DARK, (-90 * s, 0, 0), "z", 0.94), block((x, y + s * 0.42, z), (wide - 0.7, high - 0.7, 0.3), color, (-90 * s, 0, 0), "z", 0.92)]
    parts.append(block((x + wide * 0.28, y + s * 0.75, z), (0.4, 1.5, 0.45), grip, (-90 * s, 0, 0), "z"))
    return parts


def truss_module(rng, color=STEEL, hose=ORANGE):
    """Open module: four tubes, cross bars, and inside what runs around the ring: a feed pipe and a cable that hangs a little."""
    parts, bays = [], 3
    y, r0, r1 = 3.35, R0 + 0.85, R1 - 1.2
    corner = [(-2.9, r0 + 0.45), (2.9, r0 + 0.45), (y, r1), (-y, r1)]  # the inner tubes lie behind the light trays
    at = lambda u, i: V((u * (corner[i][1] * LEAN - 0.9), *corner[i]))
    for i in range(4):
        parts.append(bar(at(-1, i), at(1, i), 0.64, color, 4))
    dark = mix(color, DARK, 0.55)
    for n in range(bays):
        u, v = -1 + 2 * n / bays, -1 + 2 * (n + 1) / bays
        for i in range(1, 4):  # the inner side stays open, the lights are there
            j = (i + 1) % 4
            p, s = (i, j) if (n + i) % 2 else (j, i)
            parts.append(bar(at(u, p), at(v, s), 0.34, dark, 3))
    parts += [bar(at(0, i), at(0, (i + 1) % 4), 0.4, dark, 3) for i in range(4)]
    end = lambda r, s: s * (r * LEAN - 0.9)
    parts.append(bar((end(65, -1), 0.9, 65.0), (end(65, 1), 0.9, 65.0), 0.95, HULL, 6))
    points = [(end(66.5, -1), -1.4, 66.5)] + [(x, -1.6, z) for x, z in ((-6.5, 64.4), (0, 63.6), (6.5, 64.6))] + [(end(66.5, 1), -1.4, 66.5)]
    parts += [bar(a, b, 0.3, hose, 3) for a, b in zip(points, points[1:])]
    parts.append(bar(at(0, 0) + Y * 1.75, at(0, 3) + Y * 1.75, 0.3, dark, 3))  # carries pipe and cable
    return parts


def tank_module(rng, color=HULL):
    """Two keel beams with a long pressure tank strapped on them."""
    parts = [bar((-(62.45 * LEAN - 0.9), y, 62.45), (62.45 * LEAN - 0.9, y, 62.45), 0.75, STEEL, 4) for y in (-2.75, 2.75)]
    r, l, z = 3.7, 10.4, 67.2
    parts.append(turned([(0, -l, GREY), (r * 0.5, -l + 0.5, color), (r * 0.86, -l + 1.5, color), (r, -l + 3.1, o.worn(color)), (r, l - 3.1, o.worn(color)), (r * 0.86, l - 1.5, color), (r * 0.5, l - 0.5, color), (0, l, GREY)], 10, (0, 0, z), X))
    parts.append(turned([(r - 0.05, -1.7, ORANGE), (r + 0.16, -1.65, ORANGE), (r + 0.16, 1.65, ORANGE), (r - 0.05, 1.7, ORANGE)], 10, (0, 0, z), X))
    for x in (-5.4, 5.4):  # straps on saddles, the saddles on the keel
        parts.append(turned([(r - 0.05, -0.55, DARK), (r + 0.34, 0, o.worn(DARK)), (r - 0.05, 0.55, DARK)], 10, (x, 0, z), X))
        parts.append(block((x, 0, 63.1), (1.5, 7.2, 2.4), DARK))
    for s in (-1, 1):  # the necks go into the couplings
        parts.append(bar((s * (l - 0.4), 0, z), (s * (z * LEAN - 0.9), 0, z), 0.9, GREY, 6))
    return parts


def ring_gear(i, rng):
    """What each closed module carries, no two the same."""
    out, top = [], R1 + 0.14
    if i == 3:  # the orange one comes out for repairs: two pale bands, grab rails on the flanks, large levers over its ends
        out += [h.loft([cut(u - 0.045, 0.24), cut(u + 0.045, 0.24)], lambda a, j: None if j in (0, 1, 7) else (PALE, False), 0) for u in (-0.84, 0.84)]
        for s in (-1, 1):
            out += [bar((-3.0, s * (HALF + 1.1), 65.4), (3.0, s * (HALF + 1.1), 65.4), 0.3, GREY, 5)] + [block((x, s * (HALF + 0.6), 65.4), (0.8, 1.2, 0.9), DARK, skip="yY"[s < 0]) for x in (-3.0, 3.0)]
            out += conduit(s, 63.5, (-8.6, 8.6), DARK)[:1] + [block((x, s * (HALF + 0.55), 63.5), (1.3, 1.1, 1.3), DARK, skip="yY"[s < 0]) for x in (-8.6, 8.6)]
        out.append(block((0, 0, top + 0.3), (4.4, 3.4, 0.7), DARK, skip="z", tilt=0.9))
    if i == 5:  # listens: dish and whip aerials
        out += conduit(-1) + flank_hatch(-4.2, 1)
        out += [bar((-3, 0, top - 0.2), (-3, 0, top + 2.8), 0.5, GREY, 5), block((-3, 0, top + 0.2), (2.4, 2.4, 0.7), DARK, skip="z")]
        bowl = [turned([(0, 0.0, DARK), (1.9, 0.5, GREY), (3.5, 1.9, o.worn(HULL)), (3.3, 2.0, HULL), (1.8, 0.85, HULL), (0, 0.4, GREY)], 10), bar((0, 0, 0.3), (0, 0, 3.0), 0.14, DARK, 3), block((0, 0, 3.0), (0.6, 0.6, 0.6), ORANGE)]
        out += [put(bowl, (-3, 0, top + 2.6), pitch=35)]
        out += [block((5.6, 0, top + 0.3), (2.2, 2.2, 0.8), DARK, skip="z")] + [bar((5.6, y, top + 0.5), (5.6, y * 1.6, top + 6.5), 0.16, GREY, 3, 0.07) for y in (-0.6, 0.6)]
    if i == 7:
        out += conduit(-1, 67.2) + conduit(1, 67.2) + flank_hatch(4.4, 1, z=64.4, high=3.0)
        out += [block((x, -HALF - 0.55, 64.2), (2.6, 2.2, 0.8), GREY, (90, 0, 0), "z", 0.85) for x in (-4.5,)]
    if i == 9:  # patched up after a hit
        out += conduit(1, 67.2, color=ORANGE)
        out += [block((-5.6, -HALF - 0.22, 65.3), (5.2, 4.2, 0.24), mix(STEEL, RUST, 0.15), (90, 0, 7), "z", 0.97), spots([(-5.6 + x, -HALF - 0.36, 65.3 + z) for x in (-2.1, 2.1) for z in (-1.6, 1.6)], -Y, 0.24, DARK)]
        out += [block((5.4, 0.3, top + 0.1), (5.4, 3.4, 0.24), STEEL, (0, 0, -6), "z", 0.97)]
    if i == 12:  # store with a cargo door on the front and cooling ribs below
        out += [block((0, -HALF - 0.3, 65.4), (8.6, 4.8, 0.5), DARK, (90, 0, 0), "z", 0.97), block((-2.1, -HALF - 0.55, 65.4), (3.9, 4.0, 0.35), HULL, (90, 0, 0), "z", 0.94), block((2.1, -HALF - 0.55, 65.4), (3.9, 4.0, 0.35), HULL, (90, 0, 0), "z", 0.94)]
        out += [block((x, -HALF - 0.9, 65.4), (0.4, 2.2, 0.5), ORANGE, (90, 0, 0), "z") for x in (-0.7, 0.7)]
        out += conduit(1, 66.9) + [block((x, 0, top + 0.5), (0.55, 5.4, 1.3), GREY, skip="z") for x in (-2.7, -1.35, 0, 1.35, 2.7)]
    if i == 14:
        out += conduit(-1) + flank_hatch(-3.6, 1) + flank_hatch(3.6, -1, z=64.2, high=3.0)
    if i == 0:
        out += conduit(-1, 67.2) + flank_hatch(-3.0, 1, z=64.6, high=3.2)
    if i == 8:
        out += conduit(-1, 63.6) + conduit(1, 63.6)
    if i == 0:
        out += flank_hatch(3.8, -1, z=64.3, high=3.0)
    return out


# ---------------------------------------------------------------- gate: tower, platform, counterweight

TX = -72.2


def round_rows(stations, n=10, at=(TX, 0)):
    return [[V((at[0] + math.cos((i + 0.5) / n * TAU) * r, at[1] + math.sin((i + 0.5) / n * TAU) * r, z)) for i in range(n)] for z, r in stations]


def stage(z0, z1, r0, r1, rng, color=HULL, n=10, odd=(), rows=1, plain=False):
    st = [(z0 + (z1 - z0) * i / rows, r0 + (r1 - r0) * i / rows) for i in range(rows + 1)]
    return h.loft(round_rows(st, n), lambda i, j: (tint(color, rng, 0.1), False) if plain else tint(mix(color, DARK, 0.45) if (i, j) in odd else color, rng, 0.06), 0.3, 0.14)


def belt(z, r, half=0.7, grow=0.45, color=DARK, n=10, at=(TX, 0)):
    return hoop(round_rows([(z - half, r - 0.1), (z - half, r + grow), (z + half, r + grow), (z + half, r - 0.1)], n, at), color)


def tower(rng):
    """Control tower of the gate: hub on the ring, tank and lattice mast above it, fuel and main engines below."""
    parts, glow = [], []
    # hub: shut between the two couplings of its module
    shape = h.section(8.4, 11.4, 1.8)
    rows = [[V((TX + x * s, y * s, z)) for x, y in shape] for z, s in ((-11.2, 0.9), (-10.2, 1.0), (1.6, 1.0), (10.2, 1.0), (11.2, 0.9))]
    parts.append(h.loft(rows, lambda i, j: (DARK, False) if i in (0, 3) else tint(mix(HULL, DARK, 0.5) if (i, j) == (1, 5) else HULL, rng, 0.07), 0.34, 0.16))
    parts += [h.cap(rows[0], -UP, DARK), h.cap(rows[-1], UP, DARK)]
    parts.append(hoop([[V((TX + x * s, y * s, 1.6 + d)) for x, y in shape] for d, s in ((-0.4, 0.98), (-0.4, 1.07), (0.4, 1.07), (0.4, 0.98))], DARK))
    # upper half
    parts.append(h.loft(round_rows([(11.0, 3.0), (17.0, 3.0)]), lambda i, j: (mix(DARK, GREY, 0.3 if j % 2 else 0.0), False), 0))
    parts += [belt(17.6, 3.9, 0.8, 0.5), stage(18.2, 29.0, 3.9, 3.9, rng, odd=((0, 4),)), stage(29.4, 32.8, 3.9, 3.9, rng, ORANGE), belt(33.4, 3.9, 0.8, 0.5, GREY), stage(34.0, 38.5, 3.9, 2.5, rng, STEEL, plain=True)]
    parts.append(h.cap(round_rows([(38.5, 2.9)])[0], UP, DARK))
    parts.append(belt(38.3, 2.5, 0.5, 0.5))
    mast = h.truss((TX, 0, 38.3), (TX, 0, 71.4), 4.0, 4.0, 5, STEEL, 0.5, 0.3, up=Y, end=0.62)
    parts += mast
    # lower half
    parts.append(h.loft(round_rows([(-17.0, 3.0), (-11.0, 3.0)]), lambda i, j: (mix(DARK, GREY, 0.3 if j % 2 else 0.0), False), 0))
    parts += [stage(-20.4, -17.0, 4.3, 3.0, rng, STEEL, plain=True), belt(-20.6, 4.3, 0.7, 0.5), stage(-44.0, -21.0, 4.3, 4.3, rng), belt(-32.5, 4.3, 0.5), belt(-44.5, 4.3, 0.8, 0.5, GREY), stage(-52.0, -45.0, 4.3, 4.3, rng, ORANGE), belt(-52.4, 4.3, 0.6, 0.5), stage(-58.0, -53.0, 3.4, 4.3, rng, GREY, plain=True)]
    parts.append(h.cap(round_rows([(-58.0, 3.4)])[0], -UP, SOOT))
    parts.append(bell((TX, 0, -57.6), -UP, 4.4, 12))
    for s in (-1, 1):  # boosters in front and behind
        y = s * 7.0
        parts.append(turned([(0, -51.5, SOOT), (1.1, -51.5, GREY), (1.5, -49.6, mix(RUST, GREY, 0.4)), (1.1, -48.4, DARK), (2.2, -47.4, DARK), (2.45, -46.4, GREY), (2.45, -25.6, HULL), (1.9, -23.8, HULL), (1.9, -23.78, ORANGE), (1.5, -22.9, ORANGE), (0, -21.9, ORANGE)], 8, (TX, y, 0)))
        parts += [block((TX, s * 4.7, z), (1.7, 1.6, 1.3), DARK) for z in (-32.5, -44.5)]
        parts += [belt(z, 2.45, 0.4, 0.28, n=8, at=(TX, y)) for z in (-32.5, -44.5)]
    # arms that hold the ring
    for s in (-1, 1):
        for y in (-2.6, 2.6):
            tip = ring_point(180 - s * 33.75, 70.6, y)
            root = V((TX + 2.0, y * 0.8, tip.z))
            parts += [bar(root, tip, 0.62, ORANGE, 5), bar(V((TX + 2.0, y * 0.8, tip.z - s * 9)), tip, 0.42, GREY, 4)]
        parts.append(block((ring_point(180 - s * 33.75, 71.0)), (2.4, 7.4, 2.6), DARK))
    # hub: window on the front, door on the back, ladder up the mast
    parts.append(block((TX - 0.2, -5.95, 6.8), (5.4, 0.9, 3.4), DARK, skip="Y"))
    glow.append(h.quads([([(TX + a, -6.46, 5.7), (TX + b, -6.46, 5.7), (TX + b, -6.46, 7.9), (TX + a, -6.46, 7.9)], -Y, (1, 1, 1), 0, 0) for a, b in ((-2.5, -0.35), (-0.05, 2.1))]))
    parts += [block((TX, 6.0, 0.0), (4.4, 0.8, 6.0), DARK, skip="y"), block((TX, 6.45, 0.0), (3.5, 0.4, 5.1), STEEL, skip="y"), block((TX + 1.1, 6.8, 0.0), (0.4, 0.5, 1.5), ORANGE, skip="y")]
    parts += ladder((TX, -2.45, 38.7), (TX, -1.75, 71.0), X, 1.7, 2.9, ORANGE, 0.17)
    # head
    top = V((TX, 0, 71.4))
    parts += put([turned([(1.5, -0.5, DARK), (3.1, 0.5, DARK), (3.1, 1.2, ORANGE), (2.9, 1.3, DARK), (0, 1.3, DARK)], 8), turned([(0, 7.0, DARK), (2.9, 6.9, DARK), (2.7, 7.5, o.worn(DARK)), (0.9, 8.5, DARK), (0, 8.6, DARK)], 8), bar((0, 0, 8.4), (0, 0, 12.0), 0.22, GREY, 4, 0.1, True)] + [bar((math.cos(a) * 2.45, math.sin(a) * 2.45, 1.2), (math.cos(a) * 2.45, math.sin(a) * 2.45, 7.0), 0.24, DARK, 4) for a in (0.785, 2.356, 3.927, 5.498)], top)
    glow += put(turned([(1.5, 1.3, (1, 1, 1)), (1.9, 2.4, (1, 1, 1)), (1.9, 5.6, (1, 1, 1)), (1.4, 6.95, (1, 1, 1))], 8), top)
    return parts, glow


def solar(at, w, tall, nx, nz, rng, yaw=0.0, pitch=0.0):
    """Cells on a closed grey board in a frame, standing in XZ, front -Y; no light comes through between the cells."""
    edge = lambda y: [(-w / 2, y, -tall / 2), (w / 2, y, -tall / 2), (w / 2, y, tall / 2), (-w / 2, y, tall / 2)]
    items = [(edge(0.0), -Y, mix(GREY, HULL, 0.3), 0, 0), (edge(0.08), Y, mix(GREY, DARK, 0.3), 0, 0)]
    for i in range(nx):
        for j in range(nz):
            x0, z0, x1, z1 = -w / 2 + w * i / nx + 0.14, -tall / 2 + tall * j / nz + 0.14, -w / 2 + w * (i + 1) / nx - 0.14, -tall / 2 + tall * (j + 1) / nz - 0.14
            items.append(([(x0, -0.12, z0), (x1, -0.12, z0), (x1, -0.12, z1), (x0, -0.12, z1)], -Y, tint(rgb(44, 58, 84), rng, 0.2), 0, 0))
    frame = [bar((-w / 2, 0, z), (w / 2, 0, z), 0.24, GREY, 3) for z in (-tall / 2, tall / 2)] + [bar((x, 0, -tall / 2), (x, 0, tall / 2), 0.24, GREY, 3) for x in (-w / 2, w / 2)]
    return put([h.quads(items, "Cells")] + frame, at, yaw=yaw, pitch=pitch)


def wings(rng):
    """Solar wing beside the upper tank, radiator beside the lower one: both on arms of the tower."""
    parts, x0, x1, z0, z1 = [], -77.6, -90.0, 1.6, 26.6
    parts += flat(solar(((x0 + x1) / 2, 0, (z0 + z1) / 2), x0 - x1, z1 - z0, 3, 6, rng))
    parts.append(block((x0 + 0.3, 0, (z0 + z1) / 2), (0.9, 1.0, z1 - z0 + 0.8), DARK))
    parts += [bar((TX - 3.6, 0, z), (x0 + 0.4, 0, z), 0.7, GREY, 5) for z in (6.0, 23.0)]
    parts += [block((x0 - 0.1, 0, z), (1.9, 2.2, 2.2), ORANGE) for z in (6.0, 23.0)]
    x0, x1, z0, z1 = -78.0, -85.5, -41.5, -23.5
    parts.append(block(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x0 - x1, 0.6, z1 - z0), HULL))
    parts += [block(((x0 + x1) / 2, 0, z0 + (z1 - z0) * (i + 0.5) / 4), (x0 - x1 + 0.5, 1.1, 0.5), GREY) for i in range(4)]
    parts += [bar((TX - 4, 0, z), (x0 - 0.2, 0, z), 0.55, GREY, 5) for z in (-26.5, -38.5)]
    return parts


def platform(rng):
    """Work platform on the outer side of module 0: deck on braces, rail, ladder, lamp, crate and bottles."""
    parts, lit = [], []
    x0, x1, y, z = 69.6, 84.6, 7.4, -8.4
    for i in range(3):
        a, b = x0 + (x1 - x0) * i / 3, x0 + (x1 - x0) * (i + 1) / 3
        parts.append(h.quads([([(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)], UP, tint(mix(DARK, GREY, 0.45), rng, 0.1), 0.3, 0.0)]))
    parts.append(h.quads([([(x0, -y, z - 0.9), (x1, -y, z - 0.9), (x1, y, z - 0.9), (x0, y, z - 0.9)], -UP, DARK, 0, 0)] + [([(x0, s * y, z - 0.9), (x1, s * y, z - 0.9), (x1, s * y, z), (x0, s * y, z)], Y * s, ORANGE, 0, 0) for s in (-1, 1)] + [([(x1, -y, z - 0.9), (x1, y, z - 0.9), (x1, y, z), (x1, -y, z)], X, ORANGE, 0, 0)]))
    for s in (-1, 1):
        parts.append(bar((x1 - 3.0, s * 5.6, z - 0.8), (68.8, s * 3.4, -13.8), 0.5, GREY, 5))
    parts += railing([(x0 + 1.6, -y + 0.3, z), (x1 - 0.3, -y + 0.3, z), (x1 - 0.3, y - 0.3, z), (x0 + 1.6, y - 0.3, z)], 3.7, 7.0)
    wall = R1 + 0.16
    # door into the module, and the ladder up to the coupling above
    parts += [block((wall + 0.15, -1.9, z + 3.3), (0.6, 4.2, 6.4), DARK, skip="x"), block((wall + 0.5, -1.9, z + 3.3), (0.4, 3.3, 5.5), ORANGE, skip="x"), block((wall + 0.85, -0.8, z + 3.2), (0.4, 0.4, 1.3), STEEL, skip="x")]
    parts += ladder((wall + 1.2, 2.4, z), (wall + 1.2, 2.4, 11.4), Y, 1.9, 2.0, ORANGE, 0.17)
    parts += [block((wall + 0.6, 2.4, z_), (1.5, 2.1, 0.35), DARK, skip="x") for z_ in (1.2, 11.2)]
    # lamp on a bent post, shines on the deck
    foot, knee = V((x1 - 1.2, -y + 1.1, z)), V((x1 - 1.2, -y + 1.1, z + 9.4))
    tip = knee + V((-3.6, 2.6, 1.0))
    parts += [bar(foot, knee, 0.34, GREY, 5), bar(knee, tip, 0.3, GREY, 5), block(foot + UP * 0.3, (1.3, 1.3, 0.6), DARK, skip="z"), block(knee, (0.9, 0.9, 0.9), DARK)]
    metal, pane = lamp_head(tip - UP * 1.0, V((-0.25, 0.2, -1)), 1.5)
    parts, lit = parts + metal, lit + pane
    # what the crew left here: spare crate under a strap, two gas bottles in a rack, hose to the hull
    parts += [block((x1 - 3.0, 4.3, z + 1.5), (3.6, 3.4, 3.0), mix(HULL, EARTH, 0.25), skip="z"), block((x1 - 3.0, 4.3, z + 1.52), (0.7, 3.6, 3.16), ORANGE, skip="z")]
    for y_ in (-5.6, -4.1):
        parts.append(turned([(0.62, 0, PETROL), (0.62, 2.9, PETROL), (0.3, 3.5, GREY), (0, 3.9, GREY)], 7, (x0 + 4.4, y_, z)))
    parts.append(block((x0 + 4.4, -4.85, z + 1.7), (1.5, 3.1, 0.4), DARK))
    return parts, lit


def counterweight(rng):
    """Trim engine on the outer side of module 14: holds the gate upright against the weight of the tower."""
    top, parts = R1 + 0.1, []
    parts.append(block((0, 0, top + 0.6), (9.4, 7.4, 1.6), DARK, skip="z", tilt=0.9))
    parts.append(turned([(4.1, top + 1.0, DARK), (4.1, top + 1.9, GREY), (3.9, top + 2.0, HULL), (3.9, top + 6.4, o.worn(HULL)), (4.3, top + 6.4, ORANGE), (4.3, top + 7.8, ORANGE), (1.15, top + 9.2, DARK)], 10))
    parts.append(bell((0, 0, top + 9.0), UP, 2.9, 9))
    for s in (-1, 1):
        parts.append(turned([(0, -2.7, GREY), (1.0, -2.3, HULL), (1.45, -1.3, HULL), (1.45, 1.3, HULL), (1.0, 2.3, HULL), (0, 2.7, GREY)], 7, (s * 5.5, 0, top + 4.0)))
        parts += [bar((s * 5.5, 0, top + 6.2), (s * 3.6, 0, top + 7.1), 0.3, GREY, 4), bar((s * 5.0, 0, top + 1.1), (s * 5.5, 0, top + 2.0), 0.6, DARK, 5)]
    return parts


KINDS = {0: "hull", 1: "truss", 2: "tank", 3: "orange", 4: "truss", 5: "hull", 6: "truss", 7: "hull", 8: "hull", 9: "mended", 10: "truss", 11: "tank", 12: "hull", 13: "truss", 14: "hull", 15: "truss"}
JETS = (56.25, 123.75, 236.25, 303.75)


def scuffs():
    """Where ships have touched: bundles of scratches on the inner faces, along the way one flies; most of them low on the right."""
    verts, faces, paints, rng = [], [], [], random.Random(11)
    for a, x in ((-90, -6), (-90, 3), (-45, 4), (-45, -5), (0, 5), (112.5, 2)):
        color = rng.choice((SOOT, mix(ORANGE, RUST, 0.4), DARK))
        for i in range(rng.choice((2, 3))):
            x0, y0, long = x + i * 0.75 + rng.uniform(-0.15, 0.15), rng.uniform(-1.9, -0.6), rng.uniform(1.4, 3.0)
            n = len(verts)
            verts += [ring_point(a, R0 - 0.05, y, u) for u, y in ((x0, y0), (x0 + 0.34, y0 + long * 0.4), (x0 + 0.5, y0 + long), (x0 + 0.05, y0 + long * 0.5))]
            paints += [color] * 4
            faces.append((n, n + 1, n + 2, n + 3))
    ob = h.raw(verts, faces, paints, "Scuffs")
    for f in ob.data.polygons:
        if f.normal.dot(V((f.center.x, 0, f.center.z))) > 0:
            f.flip()
    ob.data.update()
    return [ob]


def weather(parts):
    """Soot at the nozzles, grime in cloudy patches, bleached paint."""
    nozzles = [ring_point(a, R1 + 2) for a in JETS] + [ring_point(-45, 82)]

    def f(p, c):
        t = 0.0
        if abs(p.x - TX) < 9 and p.z < -44:
            t = min((-44 - p.z) / 18, 1) * 0.75
        for n in nozzles:
            t = max(t, 0.5 * (1 - (p - n).length / 8))
        c = mix(c, SOOT, max(t + noise.noise(p * 0.5) * 0.15, 0) if t > 0 else 0)
        dirt = noise.noise(p * 0.09 + V((3, 1, 7))) + 0.5 * noise.noise(p * 0.31)
        c = mix(c, EARTH, 0.24 * min(max(dirt - 0.05, 0), 1))
        if c[0] - c[2] > 0.35:  # orange fades in the sun
            c = mix(c, PALE, 0.3 * min(max(noise.noise(p * 0.22 + V((9, 2, 4))) + 0.15, 0), 1))
        return c
    recolor(parts, f)


def space_gate():
    """Landing gate, 61 free from the middle to the lights: ring of plugged modules, held by a tower with tanks and engines."""
    rng, parts, glow = random.Random(5), [], []
    for i in range(N):
        kind = KINDS[i]
        if kind == "truss":
            body = truss_module(rng)
        elif kind == "tank":
            body = tank_module(rng)
        elif kind == "orange":
            body = hull_module(rng, ORANGE, 3)
        else:
            body = hull_module(rng, odd=({(1, 2), (0, 6), (0, 4)}, GREY) if kind == "mended" else None, skip=((0, 4), (1, 4)) if i == 8 else ())
        body += ring_gear(i, rng)
        metal, lit = light_trays()
        parts += on_ring(body + metal, i * STEP)
        glow += on_ring(lit, i * STEP)
        parts += on_ring(coupling(rng, ORANGE if i in (2, 3) else STEEL, [KINDS[j % N] in ("truss", "tank") for j in (i + 1, i)]), (i + 0.5) * STEP)
    for a in JETS:
        parts += on_ring(jets((0, 0, R1 + 0.6), UP, X, 1.5), a)
    more, lit = tower(rng)
    parts, glow = parts + more, glow + lit
    parts += wings(rng)
    more, lit = platform(rng)
    parts, glow = parts + more, glow + lit
    parts += on_ring(counterweight(rng), 14 * STEP)
    parts += scuffs()
    weather(parts)
    return h.sheet(mat(METAL, parts) + mat(GLOW, glow), 4.0, 0.45)


def gate_far():
    """Seen from 480 studs on: same masses and colours, every module a plain bar. The lights are those of the near gate (SAME)."""
    parts = []

    def square(x0, x1, mid, high, deep, color):
        tones = [mix(color, SOOT, 0.35), color, o.worn(color), color]
        rows = [[V((x, y * deep / 2, mid + z * high / 2)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x in (x0, x1)]
        return h.loft(rows, lambda i, j: (tones[j], False), 0)
    for i in range(N):
        kind = KINDS[i]
        color = {"truss": mix(GREY, DARK, 0.35), "orange": ORANGE, "tank": HULL, "mended": mix(HULL, GREY, 0.4)}.get(kind, HULL)
        if kind == "tank":
            body = [turned([(0, -10.4, GREY), (3.7, -7.6, HULL), (3.7, 7.6, HULL), (0, 10.4, GREY)], 5, (0, 0, 66.6), X), turned([(3.95, -1.7, ORANGE), (3.95, 1.7, ORANGE)], 5, (0, 0, 66.6), X)]
        else:
            body = [square(-11.9, 11.9, 65.6 if kind == "truss" else 66.1, 5.6 if kind == "truss" else 7.5, 5.6 if kind == "truss" else 8.2, color)]
        parts += on_ring(body, i * STEP) + on_ring([square(-1.25, 1.25, 65.6, 10.0, 9.6, DARK)], (i + 0.5) * STEP)
    rows = [(4.4, -66.0, mix(RUST, GREY, 0.3)), (2.2, -58, RUST), (4.3, -52, ORANGE), (4.3, -45, ORANGE), (4.3, -44.8, HULL), (4.3, -20.4, HULL), (3.0, -12, DARK), (5.0, -10.4, HULL), (5.0, 10.4, HULL), (3.0, 12, DARK), (3.9, 18, HULL), (3.9, 29, HULL), (3.9, 29.2, ORANGE), (2.6, 38.5, ORANGE)]
    parts.append(turned(rows, 5, (TX, 0, 0)))
    parts += [turned([(0, -51, SOOT), (2.4, -47, GREY), (2.4, -25.5, HULL), (0, -21.9, ORANGE)], 5, (TX, s * 7.0, 0)) for s in (-1, 1)]
    parts.append(turned([(1.9, 38, GREY), (1.3, 71, GREY), (3.0, 72, DARK), (0, 72.5, DARK)], 4, (TX, 0, 0)))
    parts.append(turned([(0, 78, DARK), (2.9, 78.3, DARK), (0, 80, DARK)], 4, (TX, 0, 0)))
    parts += [block((-83.8, 0, 14.1), (12.4, 0.6, 25), CELL), block((-81.7, 0, -32.5), (7.5, 0.8, 18), HULL), block((77, 0, -8.8), (15, 14.8, 1.2), ORANGE), block((81.6, 4.3, -6.9), (3.6, 3.4, 3.0), HULL, skip="z")]
    parts += on_ring([turned([(4.0, 70, DARK), (4.0, 76, HULL), (4.2, 76.1, ORANGE), (1.3, 79, ORANGE), (3.0, 84, RUST)], 5)], 14 * STEP)
    for s in (-1, 1):
        tip = ring_point(180 - s * 33.75, 70.6)
        parts.append(bar((TX, 0, tip.z), tip, 1.6, ORANGE, 3))
    return h.far_done(mat(METAL, parts))


# ---------------------------------------------------------------- photo spot

CAMERA = V((17, 2.2, 28.4))  # the lens: anchor `camera`, looks to +Y
PAD_Z = -24.4


def plated_beam(x0, x1, mid, size, bays, rng, color=HULL, orange=()):
    """Closed beam along X: plates on its four faces, bare edges, a rib at every joint."""
    shape = h.section(size[0], size[1], 0.7)
    rows = [[V((x0 + (x1 - x0) * i / bays, y, mid + z)) for y, z in shape] for i in range(bays + 1)]
    parts = [h.loft(rows, lambda i, j: (GREY, False) if j % 2 else tint(ORANGE if i in orange else color, rng, 0.07), 0.2, 0.09)]
    for i in range(1, bays):
        x = x0 + (x1 - x0) * i / bays
        rib = [[V((x + d, y * (1 + g / size[0] * 2), mid + z * (1 + g / size[1] * 2))) for y, z in shape] for d, g in ((-0.3, 0), (-0.3, 0.22), (0.3, 0.22), (0.3, 0))]
        parts.append(hoop(rib, DARK))
    return parts


def photo_camera(rng):
    """The camera on its trolley: lens with hood, flash beside it, viewfinder and grip on top, solar panel on its own arm."""
    parts, glow = [], []
    x, top = CAMERA.x, 23.6
    # trolley: two cheeks clasp the upper beam, a turntable and a fork carry the body
    parts += [block((x, 0, top + 0.35), (6.0, 4.6, 0.9), DARK)] + [block((x, s * 2.15, top - 1.3), (5.0, 0.6, 2.6), ORANGE, skip="Z") for s in (-1, 1)]
    parts += [turned([(1.7, top + 0.7, GREY), (1.7, top + 1.3, o.worn(GREY)), (0, top + 1.3, GREY)], 8, (x, 0, 0))]
    parts += [block((x, 0, top + 1.6), (9.0, 1.7, 0.7), DARK)] + [block((x + s * 4.25, 0, top + 3.6), (0.6, 1.7, 4.2), DARK) for s in (-1, 1)]
    parts += [turned([(0.8, -0.2, ORANGE), (0.7, 0.5, ORANGE), (0, 0.5, ORANGE)], 6, (x + s * 4.35, 0, CAMERA.z - 0.3), X * s) for s in (-1, 1)]
    body = []
    shape = h.section(7.4, 5.6, 0.7)
    rows = [[V((a, y, b)) for a, b in shape] for y in (-6.2, -3.4, -1.0)]
    body.append(h.loft(rows, lambda i, j: (GREY, False) if j % 2 else tint(ORANGE if i == 0 and j in (2, 6) else HULL, rng, 0.05), 0.24, 0.1))
    body += [h.cap(rows[0], -Y, mix(DARK, GREY, 0.3), 0.14), h.cap(rows[-1], Y, DARK)]
    body.append(hoop([[V((a * g, -3.4 + d, b * g)) for a, b in shape] for d, g in ((-0.3, 1.0), (-0.3, 1.07), (0.3, 1.07), (0.3, 1.0))], DARK))
    body.append(turned([(2.55, -1.1, DARK), (2.55, -0.2, o.worn(DARK)), (2.1, 0.0, GREY), (2.35, 1.0, ORANGE), (2.35, 1.5, ORANGE), (2.15, 1.6, DARK), (2.5, 2.9, o.worn(DARK)), (2.25, 2.9, SOOT), (1.8, 0.9, SOOT), (1.2, 1.0, PETROL), (0, 1.35, mix(PETROL, HULL, 0.45))], 10, (0, 0, 0), Y))
    body += [block((-1.0, -3.2, 3.4), (2.6, 3.4, 1.5), DARK, skip="z", tilt=0.8), block((-1.0, -5.1, 3.5), (1.5, 0.6, 0.9), SOOT)]  # viewfinder, eyepiece behind
    body += [bar((1.9, -5.0, 2.7), (1.9, -5.0, 4.3), 0.26, GREY, 4), bar((1.9, -1.8, 2.7), (1.9, -1.8, 4.3), 0.26, GREY, 4), block((1.9, -3.4, 4.4), (0.8, 4.2, 0.7), ORANGE)]  # grip
    lit = [block((2.9, -0.85, 2.0), (0.7, 0.5, 0.7), rgb(255, 120, 60), skip="y")]  # recording light
    body.append(block((2.9, -1.0, 2.0), (1.1, 0.3, 1.1), SOOT, skip="y"))
    # flash: a dish of its own on a bracket, lit in the middle
    f = V((-6.6, 0.2, 2.6))
    body += [bar((-3.5, -2.2, 1.4), f + V((0, -1.5, -0.2)), 0.4, GREY, 4), block(f + V((0, -1.3, 0)), (2.2, 1.7, 2.2), DARK)]
    body.append(turned([(0.9, -0.6, DARK), (2.5, 1.0, o.worn(HULL)), (2.3, 1.05, HULL), (1.35, 0.1, mix(HULL, WARM, 0.4))], 10, f, Y))
    lit.append(turned([(1.4, 0.12, WARM), (0.9, 0.5, mix(WARM, PALE, 0.6)), (0, 0.6, mix(WARM, PALE, 0.8))], 10, f, Y))
    for group in (body, lit):
        for ob in group:
            ob.data.transform(Matrix.Translation(CAMERA) @ Matrix.Rotation(math.radians(-11), 4, "X"))
    # solar panel on an arm of the trolley, turned to the sun
    hinge = V((x + 8.4, -1.6, 31.6))
    parts += [bar((x + 2.6, -1.2, top + 0.6), (x + 7.0, -1.2, top + 1.6), 0.42, GREY, 5), bar((x + 7.0, -1.2, top + 1.6), hinge, 0.42, GREY, 5), block((x + 7.0, -1.2, top + 1.6), (1.1, 1.1, 1.1), DARK), block(hinge, (1.4, 1.2, 1.4), ORANGE)]
    parts += flat(put(solar((0, 0, 0), 11.0, 7.0, 4, 2, rng), hinge + V((2.05, 1.27, 1.77)), yaw=168, pitch=-32))
    return parts + body, glow + lit


def stop_pad(rng):
    """Where the ship stops: a short pad in front of the bottom beam, carried by two girders out of the keel box; bumpers and a light bar show where to hold."""
    parts, x1, y0, y1, z = [], 6.6, 7.2, 22.6, PAD_Z
    plate = mix(DARK, GREY, 0.4)
    items = []
    for i in range(2):
        for j in range(3):
            a, b = -x1 + 1.3 + (x1 - 1.3) * i, y0 + (y1 - y0) * j / 3
            items.append(([(a, b, z), (a + x1 - 1.3, b, z), (a + x1 - 1.3, b + (y1 - y0) / 3, z), (a, b + (y1 - y0) / 3, z)], UP, tint(plate, rng, 0.12), 0.18, 0.0))
    for s in (-1, 1):  # warning stripes along both edges, half worn away
        for j in range(6):
            b0, b1 = y0 + (y1 - y0) * j / 6, y0 + (y1 - y0) * (j + 1) / 6
            color = mix(ORANGE if j % 2 else HULL, plate, 0.55 if (j * 7 + s) % 5 == 0 else 0.12)
            items.append(([(s * (x1 - 1.3), b0, z), (s * x1, b0, z), (s * x1, b1, z), (s * (x1 - 1.3), b1, z)], UP, color, 0, 0))
        items.append(([(s * x1, y0, z - 0.8), (s * x1, y1, z - 0.8), (s * x1, y1, z), (s * x1, y0, z)], X * s, GREY, 0, 0))
    items += [([(-x1, y, z - 0.8), (x1, y, z - 0.8), (x1, y, z), (-x1, y, z)], w, GREY, 0, 0) for y, w in ((y0, -Y), (y1, Y))]
    items.append(([(-x1, y0, z - 0.8), (x1, y0, z - 0.8), (x1, y1, z - 0.8), (-x1, y1, z - 0.8)], -UP, DARK, 0, 0))
    items += [([(a - 0.28, b0, z + 0.05), (a + 0.28, b0, z + 0.05), (a + 0.28, b1, z + 0.05), (a - 0.28, b1, z + 0.05)], UP, mix(HULL, plate, 0.25), 0, 0) for a, b0, b1 in ((0, 11, 20.5),)]
    items.append(([(-2.6, 10.4, z + 0.05), (2.6, 10.4, z + 0.05), (2.6, 11.0, z + 0.05), (-2.6, 11.0, z + 0.05)], UP, mix(HULL, plate, 0.25), 0, 0))
    parts.append(h.quads(items))
    for s in (-1, 1):
        parts += [block((s * 4.4, (y1 + 1.5) / 2, z - 1.15), (1.1, y1 - 2.5, 0.8), STEEL, skip="y"), bar((s * 4.4, 2.0, z - 2.5), (s * 4.4, 15.0, z - 1.3), 0.36, GREY, 4)]  # girder and its strut
        parts += [block((s * 4.1, y0 + 0.5, z + 0.9), (1.7, 1.0, 1.9), DARK, skip="z"), block((s * 4.1, y0 + 1.25, z + 1.2), (1.9, 0.7, 1.2), SOOT)]  # bumpers
    parts.append(block((0, y0 + 0.5, z + 0.75), (6.6, 0.8, 0.9), GREY))
    glow = [block((0, y0 + 0.98, z + 0.78), (5.6, 0.24, 0.42), WARM, skip="y")]
    return parts, glow


def ballast(rng):
    """Keel box under the beam: the girders of the pad end in it, and on its other side hang steel plates that keep the frame upright."""
    parts = [block((0, 0, -25.5), (11.6, 4.6, 3.4), DARK)]
    parts += [bar((s * 3.4, -2.0, -25.6), (s * 3.4, -12.9, -25.6), 0.5, STEEL, 4) for s in (-1, 1)]
    for i in range(5):
        y = -7.4 - 1.2 * i
        parts.append(block((0.12 * (i % 2), y, -25.6 + 0.1 * (i % 3)), (10.4, 1.0, 5.0), tint(mix(GREY, DARK, 0.45 + 0.25 * (i % 2)), rng, 0.1)))
    for s in (-1, 1):  # clamp that holds the pack together
        parts.append(block((s * 3.4, -9.8, -22.95), (1.1, 7.0, 0.5), ORANGE))
        parts += [block((s * 3.4, y, -25.6), (1.1, 0.5, 5.8), ORANGE) for y in (-6.55, -13.05)]
    return parts


def space_photo():
    """Floating photo spot. Opening 56 x 40 stays free; the ship stops on the pad at the +Y side and looks up into the camera."""
    rng, parts = random.Random(13), []
    parts += plated_beam(-28.0, 28.0, -22.2, (4.0, 3.4), 4, rng, orange=(0,))
    parts += h.truss((-30.2, 0, -20.4), (-30.2, 0, 20.4), 3.2, 3.2, 4, STEEL, 0.42, 0.24, up=Y)
    # the right post: a closed module (the electrics) between two short lattice pieces
    parts += h.truss((30.2, 0, 7.0), (30.2, 0, 20.4), 3.2, 3.2, 2, STEEL, 0.4, 0.22, up=Y) + h.truss((30.2, 0, -20.4), (30.2, 0, -9.0), 3.2, 3.2, 2, STEEL, 0.4, 0.22, up=Y)
    chest = plated_beam(-9.5, 7.5, 0, (4.2, 3.8), 2, rng)
    shape = h.section(4.2, 3.8, 0.7)
    chest += [h.cap([V((x, y, z)) for y, z in shape], X * w, DARK) for x, w in ((-9.5, -1), (7.5, 1))]
    chest += [block((3.2, 2.25, 0), (4.6, 2.2, 0.3), DARK, (-90, 0, 0), "z", 0.94), block((3.2, 2.42, 0), (4.0, 1.6, 0.2), STEEL, (-90, 0, 0), "z", 0.94), block((4.6, 2.66, 0), (0.3, 0.9, 0.4), ORANGE, (-90, 0, 0), "z")]
    parts += put(chest, (30.2, 0, 0), roll=-90) + [block((30.2, 0, z), (4.3, 4.9, 0.9), DARK) for z in (-9.3, 7.3)]
    parts += h.truss((-28.0, 0, 22.0), (28.0, 0, 22.0), 3.0, 2.8, 5, STEEL, 0.4, 0.22)
    parts += [block((0, y, 23.3), (56.0, 0.5, 0.5), GREY, skip="xX") for y in (-1.5, 1.5)]  # rails of the trolley
    parts += [block((x, 0, 23.75), (0.6, 4.0, 1.1), ORANGE) for x in (8.0, 25.5)]  # its stops
    for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):  # corner knots with their steering jets
        at = V((sx * 30.4, 0, sz * 22.4))
        shape = h.section(5.0, 5.0, 1.1)
        color = ORANGE if i == 2 else HULL
        rows = [[at + V((a * g, y, b * g)) for a, b in shape] for y, g in ((-2.7, 0.9), (-2.3, 1.0), (2.3, 1.0), (2.7, 0.9))]
        parts.append(h.loft(rows, lambda u, j: (DARK, False) if u != 1 else tint(color, rng, 0.06) if j % 2 == 0 else (GREY, False), 0.3, 0.1))
        parts += [h.cap(rows[0], -Y, mix(color, GREY, 0.45)), h.cap(rows[-1], Y, mix(color, GREY, 0.3), 0.18)]
        parts += jets(at + V((sx * 1.9, 0, sz * 1.9)), (sx, 0, sz), Y, 0.9, arms=((1, 0), (-1, 0), (0, 1 if sx * sz > 0 else -1)))
    metal, glow = photo_camera(rng)
    parts += metal
    metal, lit = stop_pad(rng)
    parts, glow = parts + metal + ballast(rng), glow + lit
    # gas for the jets on the left post, its line down to the beam, the cable of the camera along the upper beam
    for z in (-12.6, -4.2):
        parts.append(turned([(0, -3.6, GREY), (1.2, -3.2, HULL), (1.7, -2.2, HULL), (1.7, 2.2, HULL), (1.2, 3.2, HULL), (0, 3.6, GREY)], 8, (-33.9, 0, z)))
        parts += [turned([(1.65, -0.35, DARK), (1.95, 0, o.worn(DARK)), (1.65, 0.35, DARK)], 8, (-33.9, 0, z)), block((-32.2, 0, z), (1.6, 2.0, 1.0), DARK)]
    parts += [bar(a, b, 0.24, ORANGE, 4) for a, b in zip([(-33.9, 0, -16.0), (-33.9, 0, -18.4), (-31.9, 0, -20.4)], [(-33.9, 0, -18.4), (-31.9, 0, -20.4), (-31.4, 0, -21.4)])]
    line = [(x - 0.0, -1.9, z) for x, z in ((14.2, 23.0), (6.0, 21.6), (-3.0, 22.3), (-12.0, 21.5), (-21.0, 22.2), (-28.4, 21.6))]
    parts += [bar(a, b, 0.2, SOOT, 3) for a, b in zip(line, line[1:])]
    # a hit on the beam, patched
    parts += [block((-7.4, 2.16, -22.2), (4.0, 2.1, 0.22), mix(STEEL, RUST, 0.2), (-90, 0, 5), "z", 0.96), spots([(-7.4 + x, 2.26, -22.2 + z) for x in (-1.6, 1.6) for z in (-0.75, 0.75)], Y, 0.17, DARK)]

    def worn(p, c):
        c = mix(c, EARTH, 0.24 * min(max(noise.noise(p * 0.16 + V((3, 1, 7))) + 0.5 * noise.noise(p * 0.5), 0), 1))
        near = max(1 - (p - V((math.copysign(33.6, p.x), 0, math.copysign(25.6, p.z)))).length / 4.5, 0)
        if c[0] - c[2] > 0.35:
            c = mix(c, PALE, 0.28 * min(max(noise.noise(p * 0.4 + V((9, 2, 4))) + 0.15, 0), 1))
        return mix(c, SOOT, 0.5 * near)
    recolor(parts, worn)
    return h.sheet(mat(METAL, parts) + mat(GLOW, glow), 2.0, 0.45)


if __name__ == "__main__":
    import space_harbour  # registers the two and hands itself over

    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in [a for a in arguments[1:] if a[0] != "-"] or ("space_gate", "space_photo"):
        k.reset()
        pieces = space_harbour.q.build(name, folder)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        print("BOUNDS", name, [(round(min(p[i] for p in points), 1), round(max(p[i] for p in points), 1)) for i in range(3)])
        if name in space_harbour.FARS:
            space_harbour.build_fars(name, folder)
