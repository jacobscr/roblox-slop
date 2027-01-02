"""Second version of the two machines of the kit in toys.py: steam launcher and air lift (docs/STIL.md, kit style; docs/stil/heldenstuecke.md).

Not run by itself: toys.py takes both functions into its table, so `toys.py -- OUT_DIR steam_launcher air_lift` exports them as before.
Same axes as toys.py: front is -Y here = -Z in Roblox (towards the goal). Origins, heights, boxes and anchors are those of version 1.

Ground lies at 0 to 0.1 and fills every pit in the game, so all that is meant to be seen of a mechanism lies above 0.1.
Painted marks are thin sheets of MARK studs, never a face that lies on another one.
"""
import math
import random

from mathutils import Vector

import geology as geo
import kit as k
import outpost as o
import quarter_terraces as qt
import quarter_village as qv
from outpost import C, FABRIC, GLOW, METAL, box, cloth, dust, lathe, make, mat, put, recolor, rod, tint
from quarter_hill import TIMBER, UP, V, clamp, jar_lamp, mix, pole, rgb, shaded
from quarter_village import OLD, anchor, at, collider

ROCK, MARK = "rock", 0.055
WHITE, GREY, DARK, STEEL, SOOT = rgb(214, 210, 198), C["metal"], C["metal_dark"], C["steel"], C["soot"]
ORANGE, CHROME = rgb(208, 104, 44), rgb(206, 210, 212)
FADED = mix(ORANGE, C["canvas"], 0.28)
RUST = C["rust"]


# ---------------------------------------------------------------- parts of the kit

def turned(profile, p, way, color, sides=8, colors=None, start=0.5):
    """Lathe whose axis starts at p and runs along way."""
    ob = lathe(profile, color, sides, colors, start=start)
    ob.data.transform(k.Matrix.Translation(V(p)) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def pipe(a, b, r, color, sides=6):
    """Straight round bar without lids: both ends are inside other parts."""
    a, b = V(a), V(b)
    return turned([(r, 0), (r, (b - a).length)], a, b - a, color, sides)


def nut(p, way, r=0.09, color=None, high=None, sides=5):
    high = high or r * 0.8
    return turned([(r, -0.03), (r * 0.9, high), (0, high)], p, way, color or DARK, sides)


def flange(p, way, r, color=STEEL, count=4, thick=0.12, start=0.0, sides=7):
    """Two joined discs round a pipe of radius r, with nuts."""
    way = V(way).normalized()
    side = way.orthogonal().normalized()
    wide = r + 0.13
    out = [turned([(r * 0.9, -thick / 2), (wide, -thick / 2), (wide, thick / 2), (r * 0.9, thick / 2)], p, way, color, sides, [DARK, color, o.worn(color), DARK])]
    for i in range(count):
        d = k.Matrix.Rotation(math.tau * (i + start) / count, 3, way) @ side
        out.append(nut(V(p) + d * (r + 0.065) + way * thick / 2, way, 0.055, sides=4))
    return out


def sheet(points, z, color, faces=None, high=MARK, colors=None, sunk=0.06):
    """Painted mark or thin plate: outline (x, y) lying on z, `high` thick, with its rim."""
    n = len(points)
    low = [V((x, y, z - sunk)) for x, y in points]  # reaches down into the joints below it
    top = [V((x, y, z + high)) for x, y in points]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    rim = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    caps = [tuple(n + i for i in f) for f in (faces or [tuple(range(n))])]
    if area < 0:
        rim, caps = [f[::-1] for f in rim], [f[::-1] for f in caps]
    ob = make(low + top, rim + caps, color, [mix(color, DARK, 0.4)] * n + (colors or [color] * n), face_out=UP)
    return ob


def tile(points, color, low=0.06):
    """Cell of a ring, flush with its neighbours: lid and the outer side (third and fourth point)."""
    pts = [V(p) for p in points]
    down = [p - UP * low for p in pts[2:]]
    edge = o.worn(color)
    return [make(pts, [(0, 1, 2, 3)], color, [color, color, edge, edge], face_out=UP), make([pts[2], pts[3], down[1], down[0]], [(0, 1, 2, 3)], color, [edge, edge, mix(color, DARK, 0.4), mix(color, DARK, 0.4)], face_out=pts[2] + pts[3] - UP * 2 * pts[2].z)]


def chevron(y, wide, deep, color, z, thick=0.42, slope_=0.0, **more):
    """Angle that points to -Y; its tip lies at y - deep."""
    pts = [(-wide, y), (0, y - deep), (wide, y), (wide, y + thick), (0, y - deep + thick), (-wide, y + thick)]
    ob = sheet(pts, 0, color, [(0, 1, 4, 5), (1, 2, 3, 4)], **more)
    for v in ob.data.vertices:
        v.co.z += z + (v.co.y - y) * slope_
    return ob


def sector(r0, r1, a0, a1, steps):
    """Outline of a piece of a ring."""
    return [tuple(at(a0 + (a1 - a0) * i / steps, r1)[:2]) for i in range(steps + 1)] + ([tuple(at(a1 - (a1 - a0) * i / steps, r0)[:2]) for i in range(steps + 1)] if r0 else [(0, 0)])


def dial(p, way, r, back=True, needle=35):
    """Round gauge with a white face, orange end of the scale and a needle."""
    way = V(way).normalized()
    quat = way.to_track_quat("Z", "Y").to_matrix().to_4x4()
    parts = [lathe([(0, -0.14), (r, -0.08), (r, 0.14), (r * 0.9, 0.14), (r * 0.86, 0.06), (0, 0.06)], DARK, 9, [DARK, STEEL, GREY, WHITE, WHITE, WHITE])]
    arc = [(math.cos(a) * q, math.sin(a) * q, 0.11) for q, span in ((r * 0.78, (-0.6, -0.1, 0.4)), (r * 0.5, (0.4, -0.1, -0.6))) for a in span]
    parts.append(make(arc, [(0, 1, 4, 5), (1, 2, 3, 4)], ORANGE, face_out=UP))
    for a in (1.0, 1.75, 2.5, 3.25):  # strokes of the scale
        c, s = math.cos(a), math.sin(a)
        parts.append(make([(c * q - s * w, s * q + c * w, 0.11) for q, w in ((r * 0.56, -0.02), (r * 0.78, -0.03), (r * 0.78, 0.03), (r * 0.56, 0.02))], [(0, 1, 2, 3)], SOOT, face_out=UP))
    a = math.radians(needle)
    c, s = math.cos(a), math.sin(a)
    parts.append(make([(c * q - s * w, s * q + c * w, 0.165) for q, w in ((-0.16 * r, 0.07 * r), (-0.16 * r, -0.07 * r), (0.72 * r, 0))], [(0, 1, 2)], RUST, face_out=UP))
    for ob in parts:
        ob.data.transform(k.Matrix.Translation(V(p)) @ quat)
    return parts


def wheel(p, way, r, color=ORANGE, spokes=3):
    """Hand wheel of a valve with hub and stem nut, seen from both sides."""
    way = V(way).normalized()
    ring = []
    count = 9
    for i in range(count):
        a = math.tau * i / count
        ring.append(V((math.cos(a) * r, math.sin(a) * r, 0)))
    verts, faces, colors = [], [], []
    for i, q in enumerate(ring):
        d = q.normalized()
        verts += [q + d * 0.07, q - d * 0.04 + UP * 0.06, q - d * 0.04 - UP * 0.06]
        c = mix(color, GREY, 0.45) if i in (2, 3, 7) else color  # paint gone where hands grip
        colors += [c] * 3
        j = (i + 1) % count
        faces += [(3 * i + s, 3 * j + s, 3 * j + (s + 1) % 3, 3 * i + (s + 1) % 3) for s in range(3)]
    parts = [make(verts, faces, color, colors)]
    for i in range(spokes):
        d = at(360 / spokes * i + 20, 1)
        parts.append(rod(d * 0.05, d * (r - 0.02), 0.045, mix(color, DARK, 0.35), 4))
    parts.append(lathe([(0.1, -0.1), (0.1, 0.12), (0, 0.12)], DARK, 6))
    for ob in parts:
        ob.data.transform(k.Matrix.Translation(V(p)) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return parts


def tank(a, b, r, sides=8, band=0.3):
    """Pressure tank built up from a dark core, white staves on the sides one sees, an orange belt and two domes."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    long = (b - a).length
    core = r - 0.07
    parts = [turned([(0, 0), (r * 0.8, 0.16), (r, 0.42), (core, 0.44), (core, long - 0.44), (r, long - 0.42), (r * 0.8, long - 0.16), (0, long)],
                    a, way, WHITE, sides, [GREY, WHITE, GREY, DARK, DARK, GREY, WHITE, GREY], start=0)]
    quat = way.to_track_quat("Z", "Y").to_matrix()
    spot = lambda s, z, q: a + quat @ V((math.cos(math.tau * s / sides) * q, math.sin(math.tau * s / sides) * q, z))
    m0, m1 = long / 2 - band, long / 2 + band
    rng = random.Random(round(long * 100))
    for s in range(sides):
        out = spot(s + 0.5, 0, 1) - a
        if out.z < -0.1:
            continue
        for z0, z1 in ((0.47, m0), (m1, long - 0.47)):
            c = mix(tint(WHITE, rng, 0.06), C["earth"], 0.3 if out.z < 0 else 0.04)
            low, high = [[spot(s + g, z0 + h, q), spot(s + 1 - g, z0 + h, q), spot(s + 1 - g, z1 - h, q), spot(s + g, z1 - h, q)] for g, h, q in ((0.03, 0.0, core - 0.01), (0.07, 0.03, r + 0.01))]
            parts.append(make(low + high, [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], c, [mix(c, DARK, 0.5)] * 4 + [mix(c, GREY, rng.uniform(0, 0.4)) for _ in range(4)], face_out=out))
    parts.append(turned([(core, -band + 0.02), (r + 0.03, -band + 0.02), (r + 0.03, band - 0.02), (core, band - 0.02)], (a + b) / 2, way, ORANGE, sides, [RUST, ORANGE, FADED, RUST], start=0))
    return parts


# ---------------------------------------------------------------- steam launcher

# What it is: a trap of the researchers over a steam vent. The round plate hangs on a hinge in front and rests on six spring legs. Behind it two
# upright steam cylinders push a yoke up; the yoke pulls the back edge of the plate with two rods, and whoever stands on it flies to the front.
# Mark: the big orange arrow on its post beside the tank, and chevrons that run from the soles over the plate to the apron.

def steam_launcher():
    rng = random.Random(31)
    metal, lights = [], []
    # base ring in the rock and dark space under the plate
    metal.append(lathe([(3.84, -0.2), (3.84, 0.2), (2.9, 0.2)], STEEL, 16, [DARK, GREY, SOOT]))
    # plate: dark carrier, six white segments, hazard band, all lids flush at 0.5
    metal.append(lathe([(3.4, 0.44), (0, 0.44)], DARK, 12, [DARK, DARK]))
    top = 0.44
    for i in range(6):
        a = -120 + 60 * i
        tone = mix((WHITE, GREY, mix(WHITE, GREY, 0.5))[i % 3], STEEL, 0.12) if i != 2 else mix(STEEL, RUST, 0.22)  # one segment never got its paint back
        pts = sector(1.5, 2.86, a + 0.7, a + 59.3, 4)
        metal.append(sheet(pts, top, tone, high=0.06, colors=[mix(tone, SOOT, rng.uniform(0.05, 0.4)) for _ in range(5)] + [mix(tone, DARK, rng.uniform(0, 0.25)) for _ in range(5)]))
    metal.append(sheet([tuple(at(a, 1.45)[:2]) for a in range(0, 360, 30)], top, mix(STEEL, GREY, 0.45), high=0.06))
    cells = 24
    for i in range(cells):  # the band is broken in front: there the chevrons run through
        a = -90 + 360 / cells * (i + 0.5)
        ahead = abs((a + 90 + 180) % 360 - 180)
        c = (tint(WHITE, rng, 0.05) if ahead < 24 else (ORANGE, mix(DARK, SOOT, 0.3))[i % 2])
        c = mix(c, GREY, rng.uniform(0, 0.22))
        if i in (6, 15):
            c = mix(STEEL, C["earth"], 0.25)  # bare metal, the paint is gone
        pts = [at(a - 7.5 + s, r, 0.5) for s, r in ((0, 2.9), (15, 2.9), (15, 3.46), (0, 3.46))]
        metal += tile(pts, c, 0.13)
        recolor(metal[-2], lambda p, q: mix(q, mix(STEEL, C["earth"], 0.4), rng.choice((0, 0, 0.15, 0.5))))
    # six spring legs round the edge; the plate lies on their rods with an ear each
    for a in (-38, 2, 40, 140, 178, 218):
        metal.append(put(lathe([(0.24, 0.16), (0.24, 0.29), (0.14, 0.29), (0.14, 0.42)], CHROME, 6, [RUST, ORANGE, CHROME, CHROME]), at(a, 3.64))[0])
        metal.append(box(at(a, 3.53, 0.49), (0.62, 0.36, 0.14), STEEL, (0, 0, a), bevel=0))
        metal.append(nut(at(a, 3.64, 0.55), UP, 0.13, DARK, 0.06, 4))
    # mat and soles, one foot ahead
    metal.append(sheet([(-1.02, 1.3), (-1.1, 0.1), (-0.85, -0.28), (0.85, -0.28), (1.1, 0.1), (1.02, 1.3)], 0.5, C["rubber"]))
    sole = [(-0.24, 0.05), (-0.34, -0.3), (-0.27, -0.66), (0.02, -0.8), (0.27, -0.6), (0.27, 0.05)]
    heel = [(-0.21, 0.2), (0.23, 0.2), (0.19, 0.56), (-0.17, 0.56)]
    for s, y0 in ((-1, 0.68), (1, 0.52)):
        for part in (sole, heel):
            metal.append(sheet([(s * 0.5 + x * s + 0.1 * y * s, y + y0) for x, y in part], 0.5 + MARK, mix(WHITE, C["earth"], 0.3)))
    # chevrons grow to the front; the last one on the plate is light
    metal.append(chevron(-0.55, 0.95, 0.5, mix(ORANGE, GREY, 0.1), 0.5, 0.36))
    metal.append(chevron(-1.3, 1.25, 0.62, ORANGE, 0.5, 0.42))
    lights.append(chevron(-2.15, 1.5, 0.72, C["lamp"], 0.5, 0.4, sunk=0))
    # apron in front, hinge between both
    slope_ = 0.13
    edge = [(-1.75, -3.52), (1.75, -3.52), (2.0, -4.72), (-2.0, -4.72)]
    apron = o.panel([(x, y, 0.2 + (y + 3.52) * slope_) for x, y in edge], mix(STEEL, GREY, 0.2), 0.12, 0, 0.05, 0, out=UP)
    metal.append(apron)
    metal.append(make([(x * 0.96, y * 0.985, z + (y + 3.52) * slope_ * h) for z, h in ((0.26, 1), (-0.5, 0)) for x, y in edge], [(3, 2, 6, 7), (0, 3, 7, 4), (2, 1, 5, 6)], DARK, face_out=None))
    metal.append(chevron(-3.72, 1.55, 0.72, ORANGE, 0.32 - 0.2 * slope_, 0.42, slope_))
    for s in (-1, 1):
        metal += [rod((s * 1.0 - 0.34, -3.56, 0.42), (s * 1.0 + 0.34, -3.56, 0.42), 0.1, GREY, 5), box((s * 1.0, -3.52, 0.34), (0.34, 0.34, 0.22), ORANGE, bevel=0)]
        metal += [nut((s * 1.78, -4.5, 0.19), UP, 0.1)]
    # skid behind, with cylinders, yoke, tank
    metal.append(box((0.12, 4.42, -0.145), (3.5, 1.5, 0.91), DARK, bevel=0.05))
    for s in (-1, 1):
        x, y = s * 1.0, 3.98
        metal.append(put(lathe([(0.38, 0.3), (0.38, 0.43), (0.28, 0.43), (0.28, 1.42), (0.38, 1.42), (0.38, 1.54), (0.17, 1.56), (0.17, 1.7), (0.12, 1.7), (0.12, 2.3)], WHITE, 7,
                               [DARK, STEEL, mix(WHITE, C["earth"], 0.3), WHITE, STEEL, GREY, DARK, DARK, CHROME, CHROME]), (x, y, 0))[0])
        metal.append(put(lathe([(0.27, 0.78), (0.35, 0.78), (0.35, 1.06), (0.27, 1.06)], ORANGE, 7, [RUST, ORANGE, FADED, RUST]), (x, y, 0))[0])
        metal += [nut(V((x, y, 1.54)) + at(90 * i + 45, 0.3), UP, 0.07, sides=4) for i in range(2, 4)]
        # pull rod down to the back edge of the plate
        foot, head = V((s * 1.46, 3.5, 0.58)), V((s * 1.46, 3.5, 2.32))
        metal += [pipe(foot, head, 0.07, CHROME, 5), rod(foot + UP * 0.28, foot + UP * 0.6, 0.11, DARK, 5)]
        metal += [box((s * 1.36, 3.26, 0.47), (0.36, 0.72, 0.16), ORANGE, (0, 0, -s * 22), bevel=0), rod(foot + V((-0.2, 0, 0.03)), foot + V((0.2, 0, 0.03)), 0.1, GREY, 6)]
        metal += [box((s * 1.34, 3.72, 2.42), (0.34, 0.66, 0.42), ORANGE, bevel=0), nut(head + UP * 0.31, UP, 0.12)]
    metal.append(box((0, 3.98, 2.42), (2.5, 0.3, 0.3), WHITE, bevel=0))
    for x in (-0.55, 0.55):  # stripes of the yoke, sleeves round the beam
        metal.append(box((x, 3.98, 2.42), (0.22, 0.42, 0.42), DARK, bevel=0))
    a, b = V((-1.5, 4.72, 1.02)), V((1.72, 4.72, 1.02))
    metal += tank(a, b, 0.5)
    metal += [box((x, 4.72, 0.45), (0.22, 0.7, 0.42), STEEL, bevel=0) for x in (-0.85, 1.08)]
    # feed: from the tank to both cylinders
    metal += [pipe((-0.75, 3.98, 0.6), (0.75, 3.98, 0.6), 0.11, GREY, 6), pipe((0, 3.98, 0.6), (0, 4.4, 0.75), 0.11, GREY, 6)]
    metal.append(box((0, 3.98, 0.6), (0.34, 0.3, 0.3), ORANGE, bevel=0))
    # two lines from the tank down under the plate
    for s, x in ((-1, a.x), (1, b.x)):
        pts = [(x - s * 0.1, 4.72, 0.95), (x + s * 0.32, 4.68, 0.92), (x + s * 0.42, 4.3, 0.62), (x + s * 0.42, 3.7, 0.44), (x + s * 0.34, 3.0, 0.32), (x + s * 0.2, 2.5, 0.24)]
        if s > 0:  # starts at the foot of the chimney
            pts = [(2.3, 4.5, 0.92), (2.3, 4.2, 0.72), (2.25, 3.7, 0.46), (2.12, 3.0, 0.32), (1.95, 2.5, 0.24)]
        metal.append(o.tube(pts, 0.17, STEEL if s < 0 else GREY, 6, 1))
        metal += flange(V(pts[-3]).lerp(V(pts[-2]), 0.0), V(pts[-2]) - V(pts[-4]), 0.17, ORANGE, 0)
    # chimney with rain hat
    metal += [o.tube([(1.6, 4.72, 1.02), (2.0, 4.7, 1.02), (2.3, 4.5, 1.15), (2.3, 4.45, 1.6)], 0.17, GREY, 7, 1), rod((2.3, 4.49, 0.66), (2.3, 4.49, 1.14), 0.23, STEEL, 7)]
    metal.append(lathe([(0.17, 1.5), (0.17, 2.45), (0.23, 2.45), (0.23, 2.62), (0.15, 2.64), (0.25, 3.38), (0.1, 3.2)], GREY, 7, [GREY, GREY, ORANGE, ORANGE, STEEL, SOOT, SOOT]))
    put(metal[-1], (2.3, 4.45, 0))
    metal.append(put(lathe([(0.0, 3.5), (0.3, 3.5), (0.3, 3.55), (0, 3.7)], SOOT, 7, [SOOT, SOOT, DARK, STEEL]), (2.3, 4.45, 0))[0])
    metal += [pipe(V((2.3, 4.45, 3.3)) + at(120 * i, 0.2), V((2.3, 4.45, 3.54)) + at(120 * i, 0.2), 0.03, DARK, 3) for i in range(3)]
    metal += flange((2.3, 4.45, 1.62), UP, 0.17, STEEL, 0)
    # gauge with two faces, hand valve, post with the arrow
    g = V((-0.72, 4.72, 2.08))
    metal += [pipe(g - UP * 0.62, g - UP * 0.3, 0.1, STEEL, 6), *dial(g + V((0, -0.06, 0)), (0, -1, 0.25), 0.42), *dial(g + V((0, 0.06, 0)), (0, 1, 0.25), 0.42)]
    v = V((0.98, 4.78, 1.98))
    metal += [pipe((0.98, 4.72, 1.45), (0.98, 4.72, 1.75), 0.15, GREY, 6), box((0.98, 4.72, 1.8), (0.36, 0.36, 0.3), STEEL, bevel=0), rod((0.98, 4.72, 1.85), v + V((0, 0.3, 0.12)), 0.05, CHROME, 5), *wheel(v + V((0, 0.3, 0.12)), (0, 0.8, 0.4), 0.38)]
    metal.append(rod((0, 4.85, 1.4), (0, 4.85, 2.72), 0.1, DARK, 6))
    # arrow beside the machine, opposite the chimney: on the middle line it would hide the player from the camera behind
    pin = V((-2.2, 4.9, 2.5))
    metal += [box((-1.98, 4.9, -0.18), (0.84, 0.5, 0.84), STEEL, bevel=0)]
    metal += [pipe((-2.2, 4.9, 0.2), pin, 0.11, STEEL), rod(pin - V((0.2, 0, 0)), pin + V((0.2, 0, 0)), 0.17, DARK, 6)]
    metal += arrow(pin, (0, -1, 1))
    # lamp on an arm of the post
    l = V((0.5, 4.35, 2.3))
    metal += [pipe((0, 4.85, 2.57), (0.56, 4.31, 2.57), 0.05, DARK, 4), turned([(0.24, 2.44), (0.2, 2.56), (0, 2.6)], (0.5, 4.35, 0), UP, DARK, 6), turned([(0.2, 2.45), (0, 2.45)], (0.5, 4.35, 0), UP, SOOT, 6)]
    metal[-1].data.flip_normals()
    lights.append(turned([(0, 2.14), (0.13, 2.18), (0.17, 2.32), (0.13, 2.45)], (0.5, 4.35, 0), UP, C["lamp"], 6))
    dust(metal, 0.0, 0.8, amount=0.28)
    soot_near(metal, [(V((2.3, 4.45, 3.4)), 0.9), (V((-1.9, 2.7, 0.3)), 0.6), (V((1.95, 2.7, 0.3)), 0.6)])
    rocks = rock_ring(rng)
    parts = mat(METAL, metal) + mat(GLOW, lights) + mat(ROCK, rocks)
    c = V((0.35, 4.35, 1.35))
    about = {
        "anchors": {"steam": anchor((0, 0, 0.5)), "stand": anchor((0, 0, 0.5), (0, -1, 0)), "vent": anchor(c + V((1.95, 0.1, 2.35))), "lamp": anchor(c + V((0.15, 0, 0.95)))},
        "colliders": [collider((0, 0, 0.0), (6.3, 3.3, 1.0), (0, a, 0), walk=True) for a in (0, 60, 120)] + [collider(c + V((0, 0, -0.1)), (3.7, 1.6, 2.6))],
        "note": "Arrows point to -Z: turn it to the goal. Round standing place of radius 2.9 at 0.5; rim to radius 3.5, rock to 4.7, vessel up to 5.2 behind. steam = middle of the plate, vent = small exhaust that may hiss."}
    return shaded(parts, reach=0.9, shade=0.45, smooth=36), about


def arrow(pin, way):
    """Pointing arm: a striped beam with two flat swept heads, one across the other. Rises steeply, so it is an arrow from behind, in front and the side."""
    quat = V(way).to_track_quat("Z", "Y").to_matrix().to_4x4()
    parts = [box((0, 0, (z0 + z1) / 2), (0.25, 0.25, z1 - z0), c, bevel=0) for z0, z1, c in ((-0.8, -0.3, ORANGE), (-0.3, 0.25, WHITE), (0.25, 0.8, ORANGE))]
    for turn, wide, thick in ((0, 0.7, 0.07), (90, 0.5, 0.05)):
        n, pts = 4, [(-wide, 0.3), (0, 0.66), (wide, 0.3), (0, 1.5 + turn / 3000)]
        ob = make([(x, y, z) for y in (-thick, thick) for x, z in pts], [(0, 1, 3), (1, 2, 3), (5, 4, 7), (6, 5, 7)] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], ORANGE, [mix(ORANGE, GREY, 0.3), ORANGE, FADED, ORANGE] * 2)
        ob.data.transform(k.Matrix.Rotation(math.radians(turn), 4, "Z"))
        parts.append(ob)
    for ob in parts:
        ob.data.transform(k.Matrix.Translation(pin) @ quat)
    return parts


def soot_near(objects, spots):
    def f(p, c):
        t = max(clamp(1 - (p - q).length / r) for q, r in spots)
        return mix(c, SOOT, clamp(t * 1.5) * 0.8)
    return recolor(objects, f)


def rock_ring(rng):
    """Bed of hewn rock round the base, level with the ground; gap in front for the apron."""
    verts, faces, colors, m = [], [], [], 12
    for i in range(m):
        a = i / m * 360 + rng.uniform(-5, 5)
        far = rng.uniform(4.15, 4.55)
        sunk = 0.14 if abs((a + 90 + 180) % 360 - 180) < 36 else 0  # below the apron
        for r, z, t in ((3.8, 0.13, 0.2), (4.0, 0.2 - sunk + rng.uniform(-0.03, 0.06), 0.9), (far, 0.12 - sunk / 2 + rng.uniform(-0.04, 0.06), 0.75), (far + 0.3, -0.9, 0.0)):
            verts.append(at(a, r, z))
            colors.append(mix(C["rock_dark"], C["rock_light"], t * rng.uniform(0.75, 1)))
    for i in range(m):
        j = (i + 1) % m
        faces += [(4 * i + q, 4 * i + q + 1, 4 * j + q + 1, 4 * j + q) for q in range(3)]
    out = [make(verts, faces, C["rock"], colors, face_out=UP)]
    for i, (a, r, z, size) in enumerate(((160, 4.35, 0.14, (1.2, 1.0, 0.8)), (198, 4.4, 0.08, (0.9, 0.8, 0.6)), (20, 4.35, 0.12, (1.1, 1.0, 0.75)))):
        out.append(geo.piece(at(a, r, z), size, 110 + i, corners=3))
    return out


# ---------------------------------------------------------------- air lift

def streamer(p, long, wide, color, rng, blow):
    """Strip of light cloth that the draught holds up."""
    p, blow = V(p), V(blow)
    turn = rng.uniform(0, 180)
    rows = []
    for i in range(5):
        t = i / 4
        mid = p + UP * long * t + blow * t * t + at(turn, 0.26 * math.sin(t * 6 + turn) * t ** 0.5)
        side = at(turn + 70 * t, wide / 2 * (1 - 0.6 * t))
        rows.append([mid - side, mid + side])
    return mat(FABRIC, cloth(rows, 0.04, color, lambda t, q: mix(color, C["canvas"], 0.1 + 0.45 * t)))


# What it is: the head of an old ventilation shaft. A bolted collar holds a turbine just under the grating; an upright motor turns it by its toothed
# rim, a wide duct feeds it from the side. The residents put up two poles with strips of cloth that show where the draught carries one.

def air_lift():
    rng = random.Random(37)
    top, n = 0.6, 24
    metal, lights, rocks, timber, parts = [], [], [], [], []
    # collar with bolted foot, hazard ring on top
    metal.append(lathe([(4.14, -0.4), (4.14, 0.26), (3.72, 0.26), (3.72, top)], WHITE, n, [DARK, STEEL, GREY, WHITE]))
    metal.append(lathe([(3.2, top), (3.2, 0.06), (0, 0.06)], SOOT, n, [DARK, SOOT, mix(SOOT, DARK, 0.6)]))
    for i in range(n):
        a = 360 / n * (i + 0.5)
        c = mix((ORANGE, mix(DARK, SOOT, 0.3))[i % 2], GREY, rng.uniform(0, 0.25))
        metal.append(make([at(a + q, r, top) for q, r in ((-7.5, 3.2), (7.5, 3.2), (7.5, 3.72), (-7.5, 3.72))], [(0, 1, 2, 3)], c, [c, c, o.worn(c), o.worn(c)], face_out=UP))
    for i in range(16):
        a = 22.5 * i + 11.25
        if min(abs((a - q + 180) % 360 - 180) for q in (90, 270, 197, 340)) > 13:
            metal.append(nut(at(a, 3.92, 0.26), UP, 0.14, DARK, 0.12, 4))
    for a in (45, 135, 225, 315):  # clamps join the halves of the collar
        metal.append(put(box((0, 0, 0), (0.16, 0.62, 0.3), STEEL, bevel=0), at(a, 3.76, 0.4), yaw=a)[0])
    # turbine: seven blades in a toothed rim
    blades = 7
    for i in range(blades):
        a = 360 / blades * i
        rows = []
        for r, lead, trail, z0, z1 in ((0.5, 18, -18, 0.34, 0.16), (1.5, 21, -11, 0.36, 0.15), (2.35, 27, -3, 0.35, 0.16), (2.92, 32, 4, 0.33, 0.18)):
            rows.append((at(a + lead, r, z0), at(a + (lead + trail) / 2, r, (z0 + z1) / 2 + 0.03), at(a + trail, r, z1)))
        for q, (x, y) in enumerate(zip(rows, rows[1:])):
            c = ORANGE if q == 2 else tint(WHITE, rng, 0.04)
            metal.append(make([*x, *y], [(0, 1, 4, 3), (1, 2, 5, 4)], c, [mix(t, C["glow"], 0.3 if q + e == 0 else 0) for e in (0, 1) for t in (c, mix(c, GREY, 0.3), mix(c, DARK, 0.65))], face_out=UP))
    metal.append(lathe([(2.88, 0.14), (2.88, 0.37), (3.0, 0.37), (3.0, 0.14)], STEEL, n, [DARK, CHROME, CHROME, DARK]))
    for i in range(18):
        metal.append(put(make([(-0.07, 0, 0.14), (0.07, 0, 0.14), (0.045, 0.1, 0.14), (-0.045, 0.1, 0.14), (-0.07, 0, 0.35), (0.07, 0, 0.35), (0.045, 0.1, 0.35), (-0.045, 0.1, 0.35)], [(4, 5, 6, 7), (1, 2, 6, 5), (3, 0, 4, 7)], STEEL, face_out=UP), at(20 * i, 2.99), yaw=20 * i - 90)[0])
    metal.append(lathe([(0.66, 0.05), (0.66, 0.31), (0.42, 0.33), (0.36, 0.3)], ORANGE, 10, [DARK, ORANGE, DARK, DARK]))
    lights.append(lathe([(0.37, 0.3), (0.3, 0.37), (0, 0.39)], C["glow"], 10, [C["teal"], C["glow"], C["glow"]]))  # work light in the hub: at night it shows the blades from above
    # grating: slender bars on three bearers
    count, r = 12, 3.17
    for i in range(count):
        x = (i + 0.5) / count * 2 * r - r
        h = math.sqrt(r * r - x * x)
        w, c = 0.075, tint(mix(STEEL, GREY, 0.55), rng, 0.08)
        verts = [(x + a, y, z) for y in (-h, h) for a, z in ((-w, top), (w, top), (0, top - 0.17))]
        metal.append(make(verts, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], c, [c, c, DARK] * 2))
    metal += [box((0, y, top - 0.11), (2 * math.sqrt(r * r - y * y), 0.1, 0.1), DARK, bevel=0) for y in (-1.6, 0, 1.6)]
    # duct on the left: mouth, white pipe, bolted joints, hood over the collar
    d = at(197, 1)
    z = V((0, 0, 0.56))
    side = V((-d.y, d.x, 0))
    metal.append(put(box((0, 0, 0), (0.55, 1.25, 0.95), WHITE, bevel=0.07), d * 3.98 + UP * 0.56, yaw=197)[0])
    metal += [nut(d * 4.0 + side * s + UP * 1.03, UP, 0.07) for s in (-0.42, 0.42)]
    metal.append(turned([(0.46, 0), (0.46, 0.56), (0.47, 0.56), (0.6, 0.9), (0.5, 0.9), (0.42, 0.66), (0, 0.66)], d * 4.2 + z, d, WHITE, 10, [WHITE, WHITE, ORANGE, ORANGE, DARK, SOOT, SOOT]))
    metal += flange(d * 4.36 + z, d, 0.46, STEEL, 4, sides=10)
    metal += [rod(d * 5.08 + z + q * 0.54, d * 5.08 + z - q * 0.54, 0.04, DARK, 4) for q in (side, UP * 0.5 + side * 0.866, UP * 0.5 - side * 0.866)]
    metal.append(box(d * 4.72 + UP * -0.15, (0.3, 0.8, 0.8), DARK, (0, 0, 197), bevel=0))
    # motor on the right, upright, with fins; orange guard over the pinion
    m = at(340, 4.5)
    metal.append(put(box((0, 0, 0), (1.15, 0.74, 0.34), ORANGE, bevel=0.05), at(340, 4.27, 0.4), yaw=340)[0])
    metal += [nut(at(340 + s, 3.9, 0.57), UP, 0.07) for s in (-3.5, 3.5)]
    metal.append(put(lathe([(0.46, -0.5), (0.46, 0.62), (0.33, 0.62), (0.33, 1.22), (0.43, 1.22), (0.43, 1.36), (0, 1.52)], WHITE, 9, [DARK, STEEL, DARK, DARK, WHITE, WHITE, GREY]), m)[0])
    for i in range(9):
        metal.append(put(box((0, 0, 0), (0.14, 0.06, 0.62), GREY, bevel=0), m + at(40 * i + 20, 0.36, 0.92), yaw=40 * i + 20)[0])
    # two poles in steel sockets; strips stand up from hoops
    for s in (-1, 1):
        foot, knee, tip = V((s * 4.35, 0.9, -1.2)), V((s * 4.6, 1.0, 4.6)), V((s * 4.25, 0.9, 9.0 - 0.35 * (s > 0)))
        on = lambda z_: foot.lerp(knee, (z_ + 1.2) / 5.8)
        way = (knee - foot).normalized()
        timber.append(pole([(*on(1.95), 0.32), (*knee, 0.28), (*tip, 0.17)], tint(C["bark"], rng, 0.12), 6, s))
        metal.append(turned([(0.5, -0.9), (0.5, 0.36), (0.4, 0.36), (0.4, 2.0), (0.47, 2.0), (0.47, 2.2), (0.3, 2.2)], on(0.0), way, WHITE, 8,
                            [DARK, STEEL, mix(WHITE, C["earth"], 0.3), WHITE, DARK, STEEL, DARK]))
        metal.append(turned([(0.39, 0), (0.46, 0), (0.46, 0.4), (0.39, 0.4)], on(1.0), way, ORANGE, 8, [RUST, ORANGE, FADED, RUST]))
        for y in (-0.15, 1.75):  # braces down to the foot of the collar
            end = V((s * math.sqrt(3.93**2 - y * y), y, 0.28))
            metal += [pipe(on(1.72) + V((0, 0.3 * (1 if y > 1 else -1), 0)), end, 0.07, STEEL, 5), nut(end - UP * 0.02, UP, 0.15, DARK, 0.1)]
        arm = V((s * 3.25, 0.45, 4.3))
        timber.append(pole([(s * 4.6, 1.0, 4.0, 0.15), (*arm, 0.11)], OLD, 5, s))
        metal.append(turned([(0.36, -0.2), (0.4, -0.16), (0.4, 0.16), (0.36, 0.2)], on(4.0), way, STEEL, 8, [DARK, ORANGE, ORANGE, DARK]))
        ring = arm + V((-s * 0.45, -0.1, 0))
        metal += put(lathe([(0.58, -0.07), (0.55, 0.09), (0.46, 0.0), (0.58, -0.07)], STEEL, 8), ring)
        for i, long in enumerate((3.9, 3.0, 4.5)):
            parts += streamer(ring + UP * 0.05 + at(120 * i + 30, 0.5), long, 0.6, (ORANGE, mix(C["canvas"], C["teal"], 0.5), C["canvas"])[(i + (s > 0)) % 3], rng, (-s * 0.25, 0.25, 0))
        if s > 0:
            parts += jar_lamp((s * 4.42, 0.75, 8.2), rng, 0.95, 0.4)
    # switch box of the motor on the right pole, gauge of the duct on the left one
    metal += [box((4.52, 0.42, 2.95), (0.72, 0.34, 1.0), WHITE, bevel=0.04), box((4.52, 0.22, 2.68), (0.1, 0.16, 0.34), ORANGE, (-25, 0, 0), bevel=0), box((4.52, 0.45, 3.5), (0.86, 0.5, 0.08), DARK, bevel=0)]
    metal += [o.tube([(4.52, 0.44, 2.5), (4.5, 0.36, 1.6), (4.46, 0.1, 0.8), (4.35, -0.7, 0.25), (*m[:2], 0.2)], 0.07, C["rubber"], 5, 1)]
    lights += [turned([(0.11, 0), (0.09, 0.09), (0, 0.1)], (4.52, 0.25, 3.22), (0, -1, 0), C["glow"], 6)]
    g = V((-4.52, 0.36, 2.9))
    metal += [*dial(g, (0, -1, 0.12), 0.42, needle=130), box((-4.52, 0.58, 2.9), (0.3, 0.3, 0.34), STEEL, bevel=0)]
    metal += [o.tube([g + V((0, 0.05, -0.4)), (-4.52, 0.4, 1.8), (-4.5, 0.2, 1.1), d * 4.46 + side * -0.3 + UP * 0.95], 0.05, rgb(150, 104, 66), 5, 2)]
    # wreath of stones with two ways in
    for i, a in enumerate((42, 66, 116, 140, 226, 312)):
        big = (1.0, 1.25, 0.85)[i % 3]
        rocks.append(geo.piece(at(a + rng.uniform(-3, 3), 4.72 + 0.1 * (i % 2), 0.16), (1.1 * big, 1.75, 1.15 * big), 130 + i, turn=(rng.uniform(-6, 6), rng.uniform(-12, 4), a), corners=2))
    rocks += [geo.piece((x, y, 0.0), (2.6, 1.15, 0.7), 150 + i, turn=(0, 0, 4 - 9 * i), corners=3) for i, (x, y) in enumerate(((0.1, 4.6), (-0.1, -4.6)))]
    dust(rocks, -0.2, 0.7, amount=0.3)
    dust(metal, 0.0, 0.9, amount=0.25)
    parts += mat(METAL, metal) + mat(ROCK, rocks) + mat(TIMBER, timber) + mat(GLOW, lights)
    about = {
        "anchors": {"air": anchor((0, 0, top), (0, -1, 0)), "shaft": anchor((0, 0, -1.3)), "lamp": anchor((4.42, 0.75, 7.0)), "exit": anchor((0, -8, 0), (0, -1, 0))},
        "colliders": [collider((0, 0, top - 0.5), (6.9, 3.7, 1.0), (0, a, 0), walk=True) for a in (0, 60, 120)] + [collider((s * 4.5, 0.95, 4.0), (0.7, 0.7, 9.0)) for s in (-1, 1)],
        "note": "Round grating of radius 3.6 at 0.6, free above it up to radius 3.2 (the hoops at 4.3 high reach to 2.3). Flat stones at front and back are the ways in; the stones have no boxes."}
    return shaded(parts, reach=0.9, shade=0.45, smooth=36), about
