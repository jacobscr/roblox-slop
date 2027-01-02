"""blender -b --factory-startup --python tools/model/dunes_life.py -- OUT_DIR [models] [--clay] [--black] [--dry]

Plants, sand and village of Pink Dunes (docs/welt/pompom_dunes_fassung4.md, style sample). The wind comes from the west:
everything leans, trails and bends to the east. Blender (x, y, z) stands at Roblox (-x, z, y), so world east is -X here.
Front is -Y, origin = ground middle, roots and posts go 1 stud below it. One mesh per material, `<model>_<material>`:
_wood, _leaves, _fabric, _metal, _glow, and _rock for everything mineral (clay, stone, sand; info.material says which).
Writes the JSON models and one contact sheet with a 5 stud figure: sheet.jpg (--clay: sheet_clay.jpg, --black: sheet_black.jpg).
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import cover as c
import flora2 as f
import kit as k
import outpost as o
import stage6_village as s6

V, UP, TAU, EAST = Vector, Vector((0, 0, 1)), math.tau, Vector((-1, 0, 0))
mix, rgb, polar, ramp, even = k.mix, k.rgb, f.polar, f.ramp, f.even
box, rod, beam, hang, put, mat, tint, cloth, lathe, make, recolor, worn = (
    o.box, o.rod, o.beam, o.hang, o.put, o.mat, o.tint, o.cloth, o.lathe, o.make, o.recolor, o.worn)
METAL, WOOD, FABRIC, GLOW, ROCK = o.METAL, o.WOOD, o.FABRIC, o.GLOW, "rock"

f.SUNK = c.ROOT = -1.0
SAND, SAND_LIGHT, SAND_LOW = rgb(214, 160, 122), rgb(230, 182, 144), rgb(180, 124, 92)
SOFT, SOFT_LIGHT, SOFT_LOW = rgb(150, 88, 68), rgb(176, 110, 86), rgb(116, 64, 52)
WALL, WALL_LIGHT, WALL_LOW = rgb(200, 148, 112), rgb(226, 182, 144), rgb(146, 98, 74)
OCHRE, INDIGO, RUST, LINEN = rgb(188, 134, 66), rgb(58, 72, 94), rgb(158, 82, 50), rgb(198, 172, 134)
DARK_WOOD, WOOD_LIGHT = rgb(84, 62, 50), rgb(136, 106, 80)
WHITE, GREY, ORANGE, SOOT = rgb(206, 200, 188), rgb(128, 128, 126), rgb(206, 104, 44), o.C["soot"]
for book in (f.C, o.C, s6.C):
    book["earth"] = rgb(186, 132, 100)  # dust on everything here is sand


def nz(*p):
    return noise.noise(V(p))


def smooth(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- palms

FAN = (rgb(122, 124, 84), rgb(74, 104, 98), rgb(122, 148, 134), rgb(182, 172, 124))  # hub, blade, outer blade, tip
DEAD = (rgb(92, 66, 46), rgb(148, 110, 74), rgb(184, 146, 100), rgb(202, 170, 126))


def fan(s, hub, way, up, size, tones, segs=13, sweep=2.2, droop=0.16, wind=0.1, centre=None, torn=0.1, join=0.5, pleat=0.045):
    """Stiff pleated fan: blades grown together up to `join` of their length, then free tips. 4 triangles a blade."""
    rng = s.rng
    way, side, n = s.frame(way, up)
    dusk = rng.uniform(-0.12, 0.12)
    tones = [mix(t, (0.9, 0.85, 0.7) if dusk > 0 else (0.06, 0.09, 0.1), abs(dusk)) for t in tones]

    def at(a, r, lift):
        q = r / size
        return hub + (way * math.cos(a) + side * math.sin(a)) * r + n * (lift * size - 0.1 * r * abs(math.sin(a))) - UP * droop * size * q * q + EAST * wind * size * q * q

    def long(a):
        return size * (0.7 + 0.3 * math.cos(a * 0.85))

    points, paints, faces = [hub], [tones[0]], []
    for i in range(segs + 1):
        a = -sweep + 2 * sweep * i / segs
        points.append(at(a, long(a) * join * (1 if 0 < i < segs else 0.7), -pleat))
        paints.append(mix(tones[1], (0.05, 0.07, 0.08), 0.28))
    for i in range(segs):
        a = -sweep + 2 * sweep * (i + 0.5) / segs
        far = long(a) * rng.uniform(0.9, 1.07)
        broken = rng.random() < torn
        points += [at(a, long(a) * join, pleat), at(a + rng.uniform(-0.05, 0.05), far * (0.72 if broken else 1), -0.02) - UP * size * (0.12 if broken else 0.04 * rng.random())]
        paints += [mix(tones[1], tones[2], 0.8), tones[3] if broken else mix(tones[2], tones[3], rng.uniform(0.25, 0.8))]
        v0, v1, ridge, tip = 1 + i, 2 + i, segs + 2 + 2 * i, segs + 3 + 2 * i
        faces += [(0, v0, ridge), (0, ridge, v1), (v0, tip, ridge), (ridge, tip, v1)]
    s.patch(points, faces, paints, n, centre, 0.45)


def crown(s, at, count, size, stalk, top=1.35, low=-0.45, wind=0.3, segs=13, seed=0.0):
    """Leaf head: young fans upright in the middle, old ones hang, all pushed to the lee side."""
    rng = s.rng
    centre = at - UP * size * 0.5
    for i in range(count):
        t = (i + 0.5) / count
        a = seed + i * 2.39996 + rng.uniform(-0.25, 0.25)
        rise = top + (low - top) * t ** 0.8 + rng.uniform(-0.12, 0.12)
        way = (polar(a, rise) + EAST * wind * (0.5 + 0.5 * t)).normalized()
        far = stalk * rng.uniform(0.85, 1.15) * (0.75 + 0.35 * t)
        knee = at + way * far * 0.55 + UP * far * 0.1
        hub = at + way * far - UP * far * 0.1 * t
        s.stick([(at, 0.15), (knee, 0.1), (hub, 0.07)], [mix(FAN[0], DEAD[1], 0.5), FAN[0]])
        ahead = (way - UP * (0.12 + 0.5 * t)).normalized()
        old = t > 0.8
        tones = [mix(x, y, rng.uniform(0.35, 0.7)) for x, y in zip(FAN, DEAD)] if old else FAN
        up = (UP + polar(a + 1.57) * rng.uniform(-0.45, 0.45)).normalized()
        fan(s, hub, ahead, up, size * rng.uniform(0.84, 1.1) * (0.8 + 0.2 * min(t * 4, 1)), tones, segs, droop=0.1 + 0.16 * t, wind=0.12, centre=centre, torn=0.06 + 0.25 * t)


def skirt(s, at, axis, count, size, long, segs=8):
    """Dead fans that never fell: they hang close round the trunk in ragged tiers."""
    rng = s.rng
    for i in range(count):
        t = i / max(count - 1, 1)
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        out = polar(a)
        foot = at + axis * long * t * 0.75
        hub = foot + out * rng.uniform(0.85, 1.2) - UP * rng.uniform(0.3, 0.9)
        s.stick([(foot, 0.09), (hub, 0.06)], DEAD[1])
        way = (-UP + out * rng.uniform(0.1, 0.42) + EAST * 0.16).normalized()
        fan(s, hub, way, out, size * rng.uniform(0.7, 1.08), DEAD, segs, sweep=rng.uniform(0.75, 1.15), droop=0.02, wind=0.06, torn=0.35, join=0.6, pleat=0.07)


def ringed(points, rings, sides, seed, flare=0.0):
    """Palm trunk from (x, y, z, radius): every old leaf left a ledge. Ledges are uneven, tilted and nicked."""
    rng = random.Random(seed)
    path = k.curve([tuple(p) for p in points], 10)
    length = [0.0]
    for a, b in zip(path, path[1:]):
        length.append(length[-1] + (V(b[:3]) - V(a[:3])).length)

    def at(t):
        want, i = t * length[-1], 0
        while i < len(path) - 2 and length[i + 1] < want:
            i += 1
        q = (want - length[i]) / max(length[i + 1] - length[i], 1e-6)
        a, b = V(path[i]), V(path[i + 1])
        return a.lerp(b, q), (V(path[i + 1][:3]) - V(path[i][:3])).normalized()

    steps = [0.0]
    for i in range(rings):
        steps.append(steps[-1] + rng.uniform(0.6, 1.35) * (1.25 - 0.5 * i / rings))
    steps = [x / steps[-1] for x in steps]
    verts, paints, faces = [], [], []
    bark, dark, light = rgb(132, 106, 86), rgb(74, 56, 48), rgb(172, 146, 118)
    for i in range(rings):
        tilt, turn = rng.uniform(0.03, 0.1), rng.uniform(0, TAU)
        tone = rng.uniform(-0.1, 0.12)
        for z, grow, color in ((steps[i] + 0.0005, 0.9, dark), (steps[i] + (steps[i + 1] - steps[i]) * 0.86, 1.08, light)):
            p, ahead = at(z)
            x = ahead.cross(V((0, 1, 0))).normalized()
            y = ahead.cross(x)
            for j in range(sides):
                a = (j + 0.5 * (i % 2)) / sides * TAU
                r = p[3] * (grow + (0.07 * nz(math.cos(a) * 1.7, math.sin(a) * 1.7, i * 1.3 + seed) + (rng.uniform(-0.05, 0.04) if grow > 1 else 0)))
                d = x * math.cos(a) + y * math.sin(a)
                verts.append(V(p[:3]) + d * r + ahead * tilt * p[3] * math.cos(a - turn) * 1.4)
                q = mix(color, bark, 0.45)
                paints.append(mix(q, (1, 0.95, 0.85) if tone > 0 else (0.1, 0.07, 0.07), abs(tone)))
    rows = rings * 2
    for i in range(rows - 1):
        faces += [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for j in range(sides)]
    faces += [tuple(range(sides))[::-1], tuple(range((rows - 1) * sides, rows * sides))]
    return make(verts, faces, bark, paints, name="Trunk")


def timber(parts, reach=1.6, shade=0.6, foot=1.4):
    """Shades grown wood as one piece, sand dust at the foot."""
    ob = k.keep(o.dust(parts, 0, foot, amount=0.6))
    return k.finish(ob, shade=shade, shade_color=f.SHADE, light=0.06, reach=reach, ground=0.05, mottled=0.06, smooth_angle=50)


def palm_roots(at, r, count, rng):
    out = []
    for i in range(count):
        a = i / count * TAU + rng.uniform(-0.35, 0.35)
        far = r * rng.uniform(0.9, 1.9)
        p, q = at + polar(a) * r * 0.75, at + polar(a) * (r * 0.9 + far)
        ob = f.limb([(p.x, p.y, rng.uniform(0.5, 1.0), 0.26), (p.x * 0.55 + q.x * 0.45, p.y * 0.55 + q.y * 0.45, 0.16, 0.24), (q.x, q.y, -0.8, 0.12)], sides=6, steps=2, lobes=2, depth=0.1, seed=i)
        k._paint(ob, [rgb(112, 86, 70)] * len(ob.data.vertices))
        out.append(ob)
    return out


def dates(s, at, a, long, pods=12):
    """Fruit string: thin arched stalk, rust coloured pods in its last half."""
    rng = s.rng
    out = (polar(a) + EAST * 0.35).normalized()
    path = even([at, at + out * long * 0.35 + UP * long * 0.05, at + out * long * 0.6 - UP * long * 0.35, at + out * long * 0.66 - UP * long], 4)
    s.stick([(p, 0.06 - 0.01 * i) for i, p in enumerate(path)], rgb(172, 128, 72))
    for i in range(pods):
        t = 2 + 2 * i / pods
        p = path[int(t)].lerp(path[min(int(t) + 1, 4)], t % 1)
        s.leaf(p, polar(i * 2.4) * 0.8 - UP * 0.7, UP, rng.uniform(0.4, 0.62), 0.26, rgb(120, 56, 40), rgb(178, 92, 54), droop=0.1)


def fan_palm_old():
    """Veteran: the trunk bows before the wind, straightens again, and carries thirty years of dead fans under a wind-shorn head."""
    s, rng = c.Skin(701), random.Random(701)
    line = [(2.6, 0.0, -1.0, 1.75), (2.5, 0.0, 0.4, 1.4), (1.9, 0.1, 3.0, 1.1), (0.1, 0.3, 6.6, 1.02), (-2.0, 0.2, 10.6, 0.92), (-3.0, 0.0, 15.0, 0.85), (-2.8, 0.0, 20.2, 0.72)]
    wood = [ringed(line, 30, 11, 701)] + palm_roots(V((2.5, 0, 0)), 1.5, 6, rng)
    head = V((-2.8, 0, 20.2))
    skirt(s, head - UP * 0.4, V((-0.03, 0, -1)), 19, 3.9, 6.6)
    crown(s, head, 21, 4.5, 3.3, top=1.15, low=-0.5, wind=0.42, seed=0.4)
    for a, long in ((3.5, 4.6), (4.6, 3.8), (2.2, 4.1)):
        dates(s, head - UP * 0.1, a, long)
    return {"wood": timber(wood), "leaves": s.object("Leaves")}


def fan_palm():
    """Two trunks from one foot: the older leads with the wind, the younger leans away to find light."""
    s, rng = c.Skin(702), random.Random(702)
    one = [(0.5, 0.2, -1.0, 1.15), (0.3, 0.2, 0.5, 0.92), (-0.7, 0.3, 4.0, 0.7), (-2.2, 0.4, 8.2, 0.62), (-3.0, 0.4, 12.4, 0.54)]
    two = [(1.0, -0.3, -1.0, 0.95), (1.25, -0.5, 0.5, 0.74), (1.9, -1.2, 3.2, 0.56), (1.9, -1.9, 6.2, 0.5), (1.4, -2.2, 8.4, 0.44)]
    wood = [ringed(one, 18, 9, 7), ringed(two, 12, 9, 8)] + palm_roots(V((0.7, 0, 0)), 1.0, 5, rng)
    a, b = V((-3.0, 0.4, 12.4)), V((1.4, -2.2, 8.4))
    skirt(s, a - UP * 0.3, V((0.1, 0, -1)), 8, 2.4, 2.4, 7)
    skirt(s, b - UP * 0.2, V((-0.1, 0.1, -1)), 4, 1.9, 1.0, 7)
    crown(s, a, 16, 3.5, 2.7, top=1.2, wind=0.4, seed=1.1, segs=13)
    crown(s, b, 11, 2.7, 2.1, top=1.2, wind=0.36, seed=2.6, segs=11, low=-0.3)
    dates(s, a, 4.3, 3.2, 10)
    return {"wood": timber(wood), "leaves": s.object("Leaves")}


def fan_palm_young():
    """Seedling years: fans straight out of the sand, one unopened spear, two dry ones on the ground."""
    s = c.Skin(703)
    rng = s.rng
    for i in range(11):
        t = (i + 0.5) / 11
        a = 0.7 + i * 2.39996
        root = V((0, 0, c.ROOT)) + polar(a) * 0.25
        way = (polar(a, 1.25 - 0.85 * t) + EAST * 0.22).normalized()
        far = rng.uniform(2.6, 3.4) * (1.05 - 0.25 * t)
        hub = V((0, 0, 0.1)) + way * far
        s.stick([(root, 0.13), (V((0, 0, 0.1)) + way * far * 0.5 + UP * 0.2, 0.09), (hub, 0.06)], [mix(DEAD[1], FAN[0], 0.3), FAN[0]])
        fan(s, hub, (way - UP * (0.1 + 0.4 * t)).normalized(), UP + polar(a + 1.57) * rng.uniform(-0.4, 0.4), rng.uniform(1.7, 2.3) * (1 - 0.15 * t), FAN, 10, sweep=1.9, droop=0.14, centre=V((0, 0, -0.5)), torn=0.08)
    s.stick([(V((0, 0, c.ROOT)), 0.16), (V((-0.25, 0, 3.0)), 0.13), (V((-0.7, 0.05, 5.9)), 0.015)], [FAN[0], mix(FAN[2], FAN[0], 0.4)], 5)
    for a, far in ((3.3, 1.5), (2.2, 1.2), (5.2, 1.3)):
        out = polar(a)
        s.stick([(V((0, 0, -0.3)), 0.1), (out * far * 0.6 + UP * 0.55, 0.07), (out * far + UP * 0.32, 0.05)], DEAD[1])
        fan(s, out * far + UP * 0.32, out - UP * 0.12, UP, 1.8, DEAD, 8, sweep=1.3, droop=0.06, torn=0.4)
    for i in range(12):  # fibre of old leaf bases
        a = i * 2.4
        s.leaf(polar(a) * 0.15 - UP * 0.2, polar(a, 1.0), polar(a), rng.uniform(0.8, 1.3), 0.34, DEAD[0], DEAD[2], droop=0.1)
    return {"leaves": s.object("Leaves")}


# ---------------------------------------------------------------- clumps to catch in

REED = (rgb(44, 54, 44), rgb(74, 100, 76), rgb(126, 144, 92), rgb(190, 176, 116))
REED_DRY = (rgb(84, 64, 46), rgb(144, 112, 76), rgb(192, 160, 108), rgb(212, 184, 134))
PLUME = (rgb(124, 84, 68), rgb(206, 176, 142))
STRAW = (rgb(104, 72, 50), rgb(178, 138, 84), rgb(220, 188, 128), rgb(206, 148, 92))
STRAW_RUST = (rgb(92, 60, 44), rgb(168, 118, 72), rgb(206, 158, 100), rgb(170, 88, 52))
RUST_HEAD = (rgb(140, 70, 44), rgb(204, 134, 84))


def streaming(s, path, long, colors, count=9, wide=0.2):
    """Plume that flies like a flag: every slip starts on the stem and blows to the lee side."""
    rng = s.rng
    for i in range(count):
        t = i / (count - 1)
        p = path[-2].lerp(path[-1], 0.35 + 0.65 * t)
        low, tip = c.tone(rng, colors, 0.12)
        s.dart(p, EAST * rng.uniform(0.5, 1.0) + UP * (0.9 - 0.5 * t) + V((0, rng.uniform(-0.45, 0.45), 0)), V((0, -1, 0.5)), long * rng.uniform(0.6, 1.1) * (1 - 0.3 * abs(t - 0.4)), wide * rng.uniform(0.8, 1.3), low, tip)


def oasis_reed():
    """Three stands of reed at the water, wind-bent, pale plumes streaming east at very different heights."""
    s = c.Skin(704)
    rng = s.rng
    spots = [(0.9, 0.5, 1.7, 1.0, -0.13, 0.02), (-1.2, 0.7, 1.5, 0.82, -0.17, 0.03), (0.2, -1.5, 1.45, 0.62, -0.1, -0.06)]
    c.stand(s, spots, 62, lambda p, a, h, lean, ring, i: c.blade(s, p, a, 3.9 * h * rng.uniform(0.5, 1.15), rng.uniform(0.6, 1.6), rng.uniform(0.2, 0.3), c.tone(rng, REED if i % 5 else REED_DRY), 6, 2, rng.uniform(0.05, 0.45), lean))
    c.stand(s, spots, 34, lambda p, a, h, lean, ring, i: c.blade(s, p, a, 6.0 * h * rng.uniform(0.78, 1.05), rng.uniform(0.5, 1.5), rng.uniform(0.2, 0.28), c.tone(rng, REED if i % 7 else REED_DRY), 6.6, 3, rng.uniform(0.05, 0.35), lean, snap=0.55 if i % 8 == 3 else None))

    def cane(p, a, h, lean, ring, i):
        path = c.stem(s, p, a, 7.3 * h ** 0.8 * rng.uniform(0.84, 1.04), rng.uniform(0.1, 0.5), REED if i % 4 else REED_DRY, 6.8, 0.13, lean=lean * 0.9)
        streaming(s, path, rng.uniform(1.0, 1.5), PLUME, 15, 0.15)

    c.stand(s, [spots[0], spots[0], spots[1], spots[2]], 13, cane)
    return {"leaves": s.object("Leaves")}


def dry_grass_a():
    """Uneven tussocks with a hollow between them: dense straw below, stiff blades with rusty tips, few loose heads."""
    s = c.Skin(705)
    rng = s.rng
    spots = [(1.4, 0.7, 1.7, 1.0, -0.12, 0.02), (-1.5, 0.95, 1.6, 0.84, -0.16, 0.05), (-0.5, -1.6, 1.5, 0.7, -0.12, -0.06), (2.0, -1.4, 1.1, 0.52, -0.08, -0.05)]
    c.stand(s, spots, 100, lambda p, a, h, lean, ring, i: c.blade(s, p, a, 3.0 * h * rng.uniform(0.55, 1.2), rng.uniform(0.5, 1.5) * (0.5 + ring), rng.uniform(0.17, 0.27), c.tone(rng, STRAW if i % 3 else STRAW_RUST), 4.0, 2, rng.uniform(0.05, 0.45), lean))
    c.stand(s, spots, 48, lambda p, a, h, lean, ring, i: c.blade(s, p, a, 4.5 * h * rng.uniform(0.8, 1.1), rng.uniform(0.5, 1.4), rng.uniform(0.15, 0.23), c.tone(rng, STRAW_RUST if i % 3 == 0 else STRAW), 4.6, 3, rng.uniform(0.05, 0.3), lean, snap=0.6 if i % 10 == 4 else None))

    def head(p, a, h, lean, ring, i):
        c.feather(s, c.stem(s, p, a, 4.9 * h ** 0.7 * rng.uniform(0.84, 1.03), rng.uniform(0.2, 0.7), STRAW, 5, lean=lean, segs=2), rng.uniform(0.9, 1.3), RUST_HEAD, 6, 0.19)

    c.stand(s, spots[:3], 13, head)
    return {"leaves": s.object("Leaves")}


def dry_grass_b():
    """Combed by the wind: long blades arch over to the east, windward side short and bare, rusty plumes fly above."""
    s = c.Skin(706)
    rng = s.rng
    spots = [(1.5, -0.3, 1.5, 0.78, -0.3, 0.0), (-0.1, 0.9, 1.6, 1.0, -0.36, 0.05), (-0.5, -1.3, 1.5, 0.84, -0.32, -0.05)]
    way = lambda a: math.pi + (((a - math.pi) + math.pi) % TAU - math.pi) * 0.55  # most blades fall to the lee side
    c.stand(s, spots, 84, lambda p, a, h, lean, ring, i: c.blade(s, p, way(a), 2.7 * h * rng.uniform(0.55, 1.2), rng.uniform(0.7, 1.7), rng.uniform(0.17, 0.27), c.tone(rng, STRAW if i % 3 else STRAW_RUST), 3.8, 2, rng.uniform(0.15, 0.6), lean * 0.5))
    c.stand(s, spots, 54, lambda p, a, h, lean, ring, i: c.blade(s, p, way(a), 4.3 * h * rng.uniform(0.78, 1.08), rng.uniform(0.9, 2.0), rng.uniform(0.15, 0.23), c.tone(rng, STRAW_RUST if i % 4 == 0 else STRAW), 4.4, 3, rng.uniform(0.15, 0.5), lean * 0.6))

    def head(p, a, h, lean, ring, i):
        streaming(s, c.stem(s, p, way(a), 4.7 * h ** 0.6 * rng.uniform(0.84, 1.05), rng.uniform(0.2, 0.7), STRAW, 4.8, lean=lean * 0.7, segs=2), rng.uniform(0.6, 0.9), RUST_HEAD, 9, 0.12)

    c.stand(s, spots, 13, head)
    return {"leaves": s.object("Leaves")}


def dry_grass_low():
    """Low old cushion, a bleached ring of dead blades around it."""
    s = c.Skin(707)
    f.tuft(s, 24, 2.0, 1.6, 0.16, REED_DRY[:3], wind=-0.25, segments=2, foot=0.45, broken=0)
    f.tuft(s, 44, 2.9, 1.0, 0.13, (STRAW[0], STRAW[1], STRAW_RUST[3]), wind=-0.5, foot=0.6, broken=0.06)
    f.tuft(s, 14, 2.1, 0.7, 0.12, (STRAW[0], STRAW[1], STRAW[2]), wind=-0.4, segments=2, foot=0.2, broken=0, at=(-1.15, -0.6))
    return {"leaves": s.object("Leaves")}


def spear_grass():
    """Few stiff dark stalks, each with one rust coloured spear. They do not bend, only the whole stand leans."""
    s = c.Skin(708)
    rng = s.rng
    stalk, old = (rgb(44, 36, 36), rgb(78, 62, 54), rgb(112, 84, 62)), (rgb(70, 54, 46), rgb(122, 96, 72), rgb(160, 128, 92))
    for i, (x, y, high, a, far) in enumerate(((0.1, 0.2, 7.0, 3.0, 0.9), (0.5, -0.1, 6.1, 3.6, 0.7), (-0.35, 0.35, 5.5, 2.5, 1.2), (0.2, -0.45, 5.0, 4.3, 0.9), (-0.5, -0.2, 6.4, 3.3, 1.5), (0.65, 0.5, 4.3, 1.2, 0.4), (-0.15, 0.6, 3.6, 1.9, 0.7), (0.9, 0.05, 3.3, 0.2, 0.3))):
        foot, tip = V((x, y, c.ROOT)), V((x, y, high - 1.5)) + polar(a) * far
        mid = foot.lerp(tip, 0.55) - polar(a) * far * 0.12
        s.stick([(foot, 0.1), (mid, 0.085), (tip, 0.06)], list(stalk), 4)
        ahead = (tip - mid).normalized()
        long = 1.5 if i < 5 else 1.1
        c.spindle(s, tip - ahead * 0.15, tip + ahead * long, 0.17, (rgb(112, 50, 36), rgb(184, 92, 52)))
        for q in range(7):  # husks stand off the spear
            p = tip + ahead * long * q / 9
            s.dart(p, ahead + polar(q * 2.4) * 0.35, polar(q * 2.4), 0.55, 0.13, rgb(146, 66, 42), rgb(214, 142, 88))
        if i < 6:  # one clasping leaf
            p = foot.lerp(tip, 0.42)
            b = a + rng.uniform(-1.4, 1.4)
            s.line([p, p + polar(b) * 0.5 + UP * 0.75, p + polar(b) * 1.25 + UP * 1.05], polar(b + 1.57), 0.2, [stalk[1], old[1], old[2]], UP - polar(b) * 0.4, c.body)
    for i in range(26):
        a = i * 2.4
        c.blade(s, polar(a) * rng.uniform(0.1, 0.7), a, rng.uniform(1.0, 2.6), rng.uniform(0.5, 1.3), 0.2, c.tone(rng, (*stalk[:2], old[1], old[2]) if i % 3 else (*old, REED_DRY[3])), 2.6, 2, 0.1, EAST * 0.12)
    return {"leaves": s.object("Leaves")}


def creeper(seed, lines, voxel, triangles, leaves):
    s, rng = c.Skin(seed), random.Random(seed)
    wood = [f.limb(line, sides=9, steps=4, lobes=3, depth=0.16, twist=0.5, seed=i) for i, line in enumerate(lines)]
    trunk = k.fuse(wood, voxel=voxel, triangles=triangles, smooth=1, name="Wood")
    f.barked(trunk, seed, light=rgb(150, 112, 88), dark=rgb(78, 54, 46), reach=0.8, shade=0.5)
    tree = k._tree_of(trunk)
    spots = []
    for line in lines:
        path = k.curve([tuple(p) for p in line], 8)
        spots += [(V(p[:3]), (V(q[:3]) - V(p[:3])).normalized(), p[3]) for p, q in zip(path, path[1:]) if p[2] > 0.0]
    for i in range(leaves):  # they sit in rosettes, most of them on thin wood
        at, ahead, r = rng.choices(spots, [1 / (0.15 + q[2]) for q in spots])[0]
        hit, n, _, _ = tree.ray_cast(at + UP * 3, -UP)
        if hit is None or hit.z < 0.03:
            continue
        for j in range(rng.choice((3, 4, 5))):
            a = rng.uniform(0, TAU) if j else 0
            way = (polar(a) * 0.8 + EAST * 0.35 + UP * rng.uniform(0.35, 1.0)).normalized()
            long = rng.uniform(0.38, 0.72)
            p = hit - n * 0.05
            tone = rng.uniform(0, 1)
            s.thick([p, p + way * long * 0.55, p + way * long + UP * long * 0.12], way.cross(UP), long * 0.5, long * 0.16,
                    [rgb(84, 92, 72), mix(rgb(108, 128, 104), rgb(140, 146, 108), tone), mix(rgb(160, 158, 118), rgb(176, 104, 74), tone)], lambda t: (0.45, 1.0, 0.16)[round(t * 2)])
    return {"wood": trunk, "leaves": s.object("Leaves")}


def creeper_root_a():
    """14 long: surfaces in the west, swims through the sand in three arches, splits, and sends its thin ends east."""
    return creeper(709, [
        [(7.0, 0.5, -0.9, 0.5), (5.8, 0.3, 0.1, 0.52), (4.2, -0.3, 0.55, 0.48), (2.5, -0.6, 0.15, 0.44), (1.6, -0.5, -0.45, 0.42), (0.6, 0.0, 0.0, 0.4), (-0.9, 0.6, 0.75, 0.36), (-2.6, 0.9, 0.3, 0.3), (-4.2, 0.6, 0.1, 0.24), (-5.6, 0.0, 0.35, 0.17), (-7.0, -0.2, -0.3, 0.09)],
        [(4.4, -0.2, 0.45, 0.3), (3.2, 0.8, 0.5, 0.27), (1.6, 1.7, 0.12, 0.22), (0.0, 2.2, 0.28, 0.17), (-1.8, 2.5, -0.35, 0.1)],
        [(-0.8, 0.5, 0.6, 0.26), (-2.0, -0.6, 0.5, 0.22), (-3.6, -1.5, 0.1, 0.18), (-5.0, -1.7, 0.25, 0.12), (-6.1, -2.1, -0.35, 0.07)],
        [(5.6, 0.2, 0.15, 0.24), (4.6, -1.3, 0.25, 0.19), (3.0, -2.1, 0.08, 0.14), (1.6, -2.3, -0.3, 0.08)],
    ], 0.085, 1500, 40)


def creeper_root_b():
    """9 long: one knotted bow over the sand, a broken stump, short side arms."""
    return creeper(710, [
        [(4.5, -0.4, -0.9, 0.42), (3.5, -0.2, 0.25, 0.44), (2.0, 0.3, 1.05, 0.38), (0.4, 0.5, 0.85, 0.34), (-0.9, 0.2, 0.15, 0.3), (-1.8, -0.2, -0.3, 0.26), (-2.7, -0.3, 0.15, 0.2), (-3.6, 0.0, 0.3, 0.14), (-4.5, 0.3, -0.4, 0.08)],
        [(2.3, 0.2, 0.9, 0.24), (1.7, -0.8, 1.15, 0.19), (1.2, -1.4, 1.5, 0.14)],
        [(3.4, -0.2, 0.2, 0.25), (2.4, -1.4, 0.3, 0.19), (0.8, -2.0, 0.1, 0.14), (-0.6, -2.0, -0.35, 0.08)],
        [(0.3, 0.5, 0.75, 0.22), (-0.7, 1.5, 0.5, 0.17), (-2.2, 1.9, 0.1, 0.12), (-3.2, 2.2, -0.35, 0.07)],
    ], 0.075, 1200, 28)


# ---------------------------------------------------------------- sand

def sheet_of(rows, colors, name="Sand"):
    """Open skin from rows of points, looks up."""
    ni, nj = len(rows), len(rows[0])
    faces = [(i * nj + j, i * nj + j + 1, (i + 1) * nj + j + 1, (i + 1) * nj + j) for i in range(ni - 1) for j in range(nj - 1)]
    return make([p for r in rows for p in r], faces, colors[0][0], [q for r in colors for q in r], face_out=(0, 0, 1), name=name)


def soft_sand(ob, angle=80):
    k._select([ob])
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return ob


def ripples(seed, step, high, tones, wander, bow, cells):
    """Wind ripples. Gentle side to the west, steep side to the east; crests wander, run out and begin again."""
    wide, deep = 14.0, 10.0
    low, body, light = tones
    shape = ((0.0, 0.0), (0.3, 0.42), (0.62, 1.0), (0.8, 0.5)) if cells[1] == 4 else ((0.0, 0.0), (0.55, 1.0), (0.8, 0.35))
    count = int(wide / step) + 1
    rows, colors = [], []
    for j in range(cells[0] + 1):
        y = (j / cells[0] - 0.5) * deep
        row, paint = [], []
        for i in range(count):
            strong = smooth(0.62 + 1.25 * nz(i * 0.37 + seed, y * 0.22, 3.1))
            for q, z in shape:
                x = wide / 2 - (i + q) * wide / count
                border = (abs(x) / (wide / 2)) ** 2.4 + (abs(y) / (deep / 2)) ** 2.4
                fade = smooth((1.0 - border + 0.13 * nz(x * 0.35, y * 0.35, seed)) * 1.15)
                inner = smooth(1.4 - border)
                px = x + inner * (wander * nz((i + q) * 0.16, y * 0.3, seed + 7) + bow * math.sin(y * 0.55 + i * 0.1))
                h = high * (0.72 + 0.45 * nz(x * 0.3, y * 0.5, seed + 2)) * strong * z
                row.append((px, y, fade * (0.07 + h) - 0.32 * (1 - fade)))
                tone = mix(low, body, 0.35 + 0.65 * min(z * 1.6, 1)) if z < 0.5 else mix(body, light, (z - 0.45) * (0.25 + 0.9 * strong))
                tone = mix(body, tone, fade)
                m = 1 + 0.07 * nz(x * 0.8, y * 0.8, seed + 5)
                paint.append(tuple(min(v * m, 1) for v in tone))
        rows.append(row)
        colors.append(paint)
    return {ROCK: soft_sand(sheet_of(rows, colors))}


def sand_ripples():
    return ripples(711, 1.2, 0.36, (SAND_LOW, SAND, SAND_LIGHT), 1.5, 0.12, (17, 4))


def sand_ripples_soft():
    return ripples(712, 0.72, 0.19, (SOFT_LOW, SOFT, SOFT_LIGHT), 1.5, 0.75, (20, 3))


def sand_drift():
    """Tongue of sand in the lee of a rock (the rock stands at its west end): sharp winding crest, one steep flank, small ripples below."""
    rows, colors = [], []
    nx, ny = 34, 16
    for i in range(nx + 1):
        t = i / nx
        x = 6.0 - 12.0 * t
        high = 1.6 * smooth(t / 0.16) ** 0.8 * (1 - smooth((t - 0.14) / 0.86)) ** 0.8
        half = (2.9 * (1 - t) ** 0.75 + 0.35) * smooth((t + 0.07) / 0.14) + 0.1
        crest = 0.45 * math.sin(t * 5.2 + 0.4) * (0.3 + t) - 0.25
        row, paint = [], []
        for j in range(ny + 1):
            u = j / ny * 2 - 1
            side = abs(u)
            rim = crest + u * half * (1.0 if u < 0 else 0.82)
            z = (1 - side) ** (1.12 if u < 0 else 1.45)
            wave = 0.06 * math.sin(x * 5.0 + 1.3 * math.sin(u * 2.5) + 2 * nz(x * 0.4, u, 1)) * smooth(side * 2.2) * smooth((1 - side) * 4) * smooth(t * 6)
            row.append((x, rim + 0.12 * nz(x * 0.5, u * 2, 4), high * z + wave - 0.34 * smooth((side - 0.72) / 0.28) - 0.34 * (1 - smooth(t / 0.07)) * (1 - z) - 0.3 * smooth((t - 0.9) / 0.1)))
            tone = mix(SAND, SAND_LIGHT, smooth(1 - side * 3.5) * 0.7 + max(wave, 0) * 3)
            paint.append(mix(tone, SAND_LOW, 0.4 * smooth(u * 2.4) * (1 - side) * 1.6 + max(-wave * 5, 0)))
        rows.append(row)
        colors.append(paint)
    return {ROCK: soft_sand(sheet_of(rows, colors), 42)}


def mound(at, rx, ry, high, tail=0.0, tones=(SAND_LOW, SAND, SAND_LIGHT), seed=1, rings=6, sides=18):
    """Blown sand against something that stands: low heap whose edge runs under the ground, `tail` studs longer to the east."""
    verts, paints, faces = [V(at) + UP * high], [tones[2]], []
    for i in range(1, rings + 1):
        t = i / rings
        for j in range(sides):
            a = j / sides * TAU
            rag = 1 + 0.22 * nz(math.cos(a) * 1.3, math.sin(a) * 1.3, seed)
            x, y = math.cos(a) * rx * t * rag, math.sin(a) * ry * t * rag
            if x < 0 and tail:
                x *= 1 + tail / rx
                y *= 1 - 0.45 * (math.cos(a) ** 2) * t
            z = high * (0.45 * (1 - t) + 0.55 * (1 - smooth(t))) * (1 + 0.25 * nz(x * 0.7, y * 0.7, seed + 3)) - 0.34 * smooth((t - 0.7) / 0.3)
            verts.append(V(at) + V((x, y, z)))
            paints.append(mix(mix(tones[1], tones[2], 0.5 * (1 - t)), tones[0], max(0.35 * nz(x * 1.1, y * 1.1, seed + 9), 0)))
    faces += [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    faces += [(1 + (i - 1) * sides + j, 1 + i * sides + j, 1 + i * sides + (j + 1) % sides, 1 + (i - 1) * sides + (j + 1) % sides) for i in range(1, rings) for j in range(sides)]
    return mat(ROCK, make(verts, faces, tones[1], paints, face_out=(0, 0, 1), name="Mound"))[0]


# ---------------------------------------------------------------- village

def finish(parts, reach=1.3, shade=0.55, smooth_angle=38):
    parts = o.flat(parts)
    for ob in parts:
        if ob.get("mat") == o.STONE:
            ob["mat"] = ROCK
    return o.done(parts, reach=reach, ground=0.02, shade=shade, smooth=smooth_angle)


def log(a, b, r, seed=0, color=None, sides=7, thin=0.85, bend=0.0):
    a, b = V(a), V(b)
    m = a.lerp(b, 0.5) + V((bend, bend * 0.6, 0))
    ob = f.limb([(*a, r), (*m, r * (1 + thin) / 2), (*b, r * thin)], sides=sides, steps=2, lobes=3, depth=0.12, twist=0.25, seed=seed)
    tone = tint(color or DARK_WOOD, random.Random(seed), 0.14)
    k._paint(ob, [mix(tone, WOOD_LIGHT, 0.35) if (v.co - a).length < 0.02 + r * 1.3 or (v.co - b).length < r * 1.3 else tone for v in ob.data.vertices])
    return mat(WOOD, ob)[0]


def clay_block(at, a, b, z0, z1, courses, cols, seed, taper=0.06, rim=0.9, roof=0.8, power=5, rough=1.0):
    """Thick wall raised by hand in courses: every course bulges a little, the edge is worn round, the flat roof lies behind it."""
    fine = []
    for i in range(720):
        t = i / 720 * TAU
        r = (abs(math.cos(t) / a) ** power + abs(math.sin(t) / b) ** power) ** (-1 / power)
        fine.append(V((math.cos(t) * r, math.sin(t) * r)))
    far = [0.0]
    for p, q in zip(fine, fine[1:] + fine[:1]):
        far.append(far[-1] + (q - p).length)
    outline, j = [], 0
    for i in range(cols):
        while far[j + 1] < far[-1] * i / cols:
            j += 1
        outline.append(fine[j % 720])
    rows, high = [], (z1 - z0) / courses
    for n in range(courses):
        rows += [(0.0, z0 + n * high, 0), (-0.11, z0 + (n + 0.5) * high, 0)]
    rows += [(0.06, z1 - 0.02, 1), (0.3, z1 + 0.14, 1), (rim - 0.2, z1 + 0.1, 1), (rim, z1 - 0.2, 1), (rim + 0.12, z1 - roof, 0)]
    verts, faces = [], []
    for n, (inset, z, top) in enumerate(rows):
        for i, p in enumerate(outline):
            d = p.normalized()
            lump = rough * 0.2 * nz(p.x * 0.28 + seed, p.y * 0.28, z * 0.22) + 0.06 * nz(p.x * 1.1, p.y * 1.1, z * 1.3 + seed)
            q = p * (1 - taper * max(z - 0, 0) / max(z1, 1)) - d * (inset - lump)
            sag = rough * (0.28 if top else 0.1) * nz(p.x * 0.35, p.y * 0.35, seed + n // 2 * (0 if top else 0.9))
            verts.append((at[0] + q.x, at[1] + q.y, z + sag))
    count = len(rows)
    for n in range(count - 1):
        faces += [(n * cols + i, n * cols + (i + 1) % cols, (n + 1) * cols + (i + 1) % cols, (n + 1) * cols + i) for i in range(cols)]
    verts += [(at[0], at[1], z0), (at[0], at[1], z1 - roof + 0.1)]
    faces += [(len(verts) - 2, (i + 1) % cols, i) for i in range(cols)] + [(len(verts) - 1, (count - 1) * cols + i, (count - 1) * cols + (i + 1) % cols) for i in range(cols)]
    return mat(ROCK, make(verts, faces, WALL, name="Clay"))[0]


def hollow(ob, at, size, turn=(0, 0, 0)):
    tool = box(at, size, WALL, turn, bevel=min(size) * 0.16)
    m = ob.modifiers.new("Hollow", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", tool, "EXACT"
    k._select([ob])
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool)


def clay_paint(objects, high, holes, seed=0):
    """Every course was mixed on another day; joints hold shade, the windward side is sanded pale, rain left streaks under the edge."""
    def g(p, _):
        n = math.floor((p.z + 1) / high)
        part = (p.z + 1) / high % 1
        tone = mix(WALL, WALL_LIGHT if n * 37 % 5 > 2 else WALL_LOW, 0.1 + 0.05 * (n * 53 % 4))
        tone = mix(tone, WALL_LOW, 0.6 * max(1 - min(part, 1 - part) / 0.2, 0))
        tone = mix(tone, WALL_LIGHT, 0.26 * smooth(p.x / 9) + 0.3 * max(nz(p.x * 0.35, p.y * 0.35, p.z * 0.35 + seed), 0))
        tone = mix(tone, WALL_LOW, 0.5 * max(nz(p.x * 1.5, p.y * 1.5, p.z * 0.16 + seed + 4), 0))
        tone = mix(tone, SAND, 0.5 * (1 - smooth(p.z / 1.6)))
        for q, size in holes:
            d = p - V(q)
            if all(abs(d[i]) < size[i] / 2 + 0.02 for i in range(3)):
                deep = min(size[i] for i in range(3))
                tone = mix(tone, rgb(58, 38, 34), 0.75 if max(abs(d[i]) - size[i] / 2 for i in range(3)) > -0.25 * deep else 0.9)
        return tone
    return recolor(objects, g)


def clay_house():
    """Thick walls raised by hand, closed to the west and open to the east. The scoop on the higher room drinks the wind, cools it in
    the shaft and lets it out through the door cloth. A buttress holds the corner that once began to lean."""
    rng = random.Random(714)
    wood, fabric, glow = [], [], []
    main = clay_block((0, 0, 0), 7.9, 6.0, -1, 7.6, 10, 46, 1)
    room = clay_block((3.3, 0.4, 0), 3.7, 4.2, 6.0, 10.2, 5, 30, 2, taper=0.04, rim=0.7, roof=0.6, power=4.5)
    shaft = clay_block((4.1, 1.1, 0), 2.1, 1.9, 9.2, 11.7, 3, 28, 3, taper=0.0, rim=0.5, roof=-0.1, power=6, rough=0.3)
    o.warp(shaft, lambda p: V((p.x + 0.12 * (p.z - 9.2), p.y, p.z + max(p.z - 9.6, 0) * (p.x - 4.1) * 0.22)))
    holes = [((-5.7, -5.4, 3.7), (1.5, 3.0, 1.15)), ((0.7, -5.5, 4.5), (1.0, 3.0, 1.6)), ((5.0, -3.5, 8.3), (0.9, 2.2, 1.2)), ((-7.5, 3.4, 4.3), (3.0, 0.95, 1.3))]
    door = ((-7.6, -0.7, 2.5), (3.4, 2.9, 5.6))
    for h in (*holes[:2], holes[3], door):
        hollow(main, *h)
    hollow(room, *holes[2])
    hollow(shaft, (6.3, 1.1, 11.2), (2.9, 2.6, 1.55), (0, -12, 0))
    clay = [main, room, shaft]
    # buttress: leans on the front, stepped by its courses
    rows = []
    for n in range(8):
        for z, out in ((n * 0.8 - 1, 0.0), (n * 0.8 - 0.6, 0.1)):
            t = (z + 1) / 6.4
            deep, half = 3.1 * (1 - t) ** 0.85 + 0.35 + out, 1.25 - 0.4 * t + out
            x = 4.9 + 0.35 * t
            rows.append([(x + sx * half * w, -5.0 - deep * d + 0.1 * nz(sx * 2, z, d), z + 0.07 * nz(z * 3, sx, 1)) for sx, w, d in ((1, 1, -0.3), (1, 1, 0.5), (1, 0.75, 0.92), (1, 0.0, 1.0), (-1, 0.75, 0.92), (-1, 1, 0.5), (-1, 1, -0.3))])
    verts = [p for r in rows for p in r]
    faces = [(i * 7 + j, i * 7 + (j + 1) % 7, (i + 1) * 7 + (j + 1) % 7, (i + 1) * 7 + j) for i in range(len(rows) - 1) for j in range(7)] + [tuple(range(7))[::-1], tuple(range(len(verts) - 7, len(verts)))]
    clay.append(mat(ROCK, make(verts, faces, WALL, name="Buttress"))[0])
    clay_paint(clay, 0.86, holes + [door, ((6.3, 1.1, 11.2), (2.9, 2.6, 1.7))])
    # beam ends of the two ceilings, no two alike
    for i, x in enumerate((-6.2, -3.9, -3.3, -0.7, 0.9, 2.6)):
        wood.append(log((x, -4.4, 6.55 + 0.1 * nz(i, 1, 1)), (x + rng.uniform(-0.1, 0.1), -6.3 - rng.uniform(0.1, 0.9), 6.5 + rng.uniform(-0.1, 0.1)), rng.uniform(0.2, 0.28), i))
        if i not in (4,):
            wood.append(log((x, 4.6, 6.5), (x, 6.45 + rng.uniform(0.1, 0.7), 6.48), rng.uniform(0.2, 0.27), i + 20))
    for i, y in enumerate((-2.1, -0.6, 1.3, 2.9)):
        wood.append(log((0.9, y, 9.25), (-0.75 - rng.uniform(0, 0.6), y + 0.05, 9.2), rng.uniform(0.17, 0.23), i + 40))
    # lintels, bars, spout of the roof
    for (x, y, z), (w, _, h) in holes[:2]:
        wood += [log((x - w / 2 - 0.45, -5.75, z + h / 2 + 0.12), (x + w / 2 + 0.5, -5.72, z + h / 2 + 0.16), 0.2, round(x * 7) + 90)]
        wood += [rod((x + q * w, -5.2, z - h / 2 - 0.1), (x + q * w + 0.03, -5.2, z + h / 2 + 0.1), 0.07, DARK_WOOD, 5) for q in (-0.17, 0.18)]
    wood += [log((4.3, -3.75, 9.0), (5.75, -3.73, 9.02), 0.17, 77), log((-7.55, 2.65, 5.1), (-7.5, 4.2, 5.06), 0.18, 78), rod((-7.1, 3.4, 3.5), (-7.1, 3.42, 5.0), 0.07, DARK_WOOD, 5)]
    wood += [log((-7.55, -2.85, 5.42), (-7.5, 1.35, 5.5), 0.3, 79), log((-7.2, -2.7, 5.5), (-7.1, 1.2, 5.45), 0.24, 80)]
    wood += [rod((5.95, -0.3, 10.62 + 0.38 * i), (6.0, 2.5, 10.64 + 0.38 * i), 0.07, WOOD_LIGHT, 5) for i in range(4)]
    spout = [(-4.9, -5.2, 7.15), (-4.9, -7.2, 6.95)]
    wood += [s6.board((spout[0][0] + d, spout[0][1], spout[0][2] + z), (spout[1][0] + d, spout[1][1], spout[1][2] + z), 0.16 if d else 0.5, 0.3 if d else 0.1, rng, DARK_WOOD) for d, z in ((0, 0), (-0.24, 0.1), (0.24, 0.1))]
    # ladder to the roof
    foot, top = V((-2.3, -8.3, -0.3)), V((-2.15, -5.75, 8.7))
    wood += [log(foot + V((d, 0, 0)), top + V((d * 0.8, 0, 0.25 * (d > 0))), 0.13, 60 + round(d * 10), sides=6) for d in (-0.75, 0.75)]
    for i in range(8):
        p = foot.lerp(top, 0.1 + 0.112 * i)
        wood.append(rod(p + V((-0.95, -0.1, rng.uniform(-0.05, 0.05))), p + V((0.95, -0.1, rng.uniform(-0.05, 0.05))), 0.085, tint(WOOD_LIGHT, rng, 0.15), 5))
        if i % 2 == 0:
            fabric += [s6.wrap(p + V((d * (1 - 0.02 * i), -0.05, 0)), 0.12, rng, 2, 0.06, (1, 0, 0.1), sides=5) for d in (-0.75, 0.75)]
    # door cloth hangs from a pole and is blown out a little; one side is tucked up
    wood.append(log((-8.15, -2.6, 5.3), (-8.1, 1.25, 5.34), 0.1, 81, WOOD_LIGHT, 6))
    grid = []
    for i in range(10):
        t = i / 9
        row = []
        for j in range(13):
            u = j / 12
            z = 5.3 - t * (4.75 - 0.9 * max(u - 0.6, 0) ** 1.2 * 2)
            row.append((-8.2 - 0.95 * t ** 1.8 * (0.5 + 0.5 * math.sin(u * 2.6 + 0.3)) - 0.13 * math.sin(u * 17 + t * 1.5) * (0.25 + t), -2.25 + 3.0 * u + 0.1 * math.sin(t * 4), z))
        grid.append(row)
    fabric += mat(FABRIC, s6.banded(grid, 0.07, [(2, INDIGO), (3, LINEN), (8, INDIGO), (9, OCHRE), (12, INDIGO)]))
    fabric += [s6.wrap((-8.13, y, 5.32), 0.1, rng, 2, 0.05, (0, 1, 0), sides=6) for y in (-2.1, -0.7, 0.6)]
    # steps, lantern, jars in the lee
    stone = [s6.stone((-9.0, -0.7, -0.15), (1.9, 3.0, 0.8), rng, rgb(150, 104, 84), (1, 0, 4)), s6.stone((-10.4, -0.4, -0.3), (1.3, 2.2, 0.8), rng, rgb(168, 118, 92), (-1, 1, -12))]
    wood.append(log((-7.3, 1.75, 5.0), (-8.75, 1.8, 5.25), 0.1, 82, sides=6))
    lamp = [lathe([(0.05, 0.62), (0.3, 0.45), (0.3, 0.4), (0.05, 0.4)], DARK_WOOD, 7), lathe([(0.05, -0.05), (0.27, -0.05), (0.27, 0.03), (0.05, 0.03)], DARK_WOOD, 7)] + [rod(polar(a) * 0.24, polar(a) * 0.24 + UP * 0.42, 0.03, DARK_WOOD, 4) for a in (0, 1.57, 3.14, 4.71)]
    wood += mat(WOOD, put(lamp, (-8.6, 1.8, 4.1)))
    glow += mat(GLOW, put([lathe([(0.06, 0.04), (0.16, 0.1), (0.15, 0.3), (0.05, 0.38)], o.C["lamp"], 6)], (-8.6, 1.8, 4.1)))
    fabric.append(hang((-8.6, 1.8, 4.7), (-8.6, 1.8, 5.2), 0, 0.03, LINEN, 3, 1))
    stone += s6.vessel((-8.9, 3.6, -0.06), 1.35, "jar", rng, rgb(150, 86, 62)) + s6.vessel((-9.5, 4.9, -0.06), 1.1, "wide", rng, rgb(118, 76, 62), lid=False) + s6.vessel((-3.9, 2.4, 6.8), 1.1, "tall", rng, rgb(160, 98, 70))
    sand = [mound((8.0, 0.4, -0.05), 2.1, 6.2, 1.25, seed=4), mound((6.6, -5.9, -0.05), 2.4, 1.6, 0.7, seed=6), mound((-6.9, 6.0, -0.05), 2.6, 1.5, 0.75, 1.5, seed=8)]
    o.dust(wood, 0, 1.2)
    return finish(clay + stone + sand + mat(WOOD, wood) + mat(FABRIC, fabric) + glow, reach=1.7, shade=0.55)


def dune_well():
    """Round well of split sandstone with a basalt foot. The researchers set a hand pump on the beam, the trough is for everybody."""
    rng = random.Random(715)
    wood, metal, rocks, fabric = [], [], [], []
    well = V((-1.35, 0.3, 0))
    bands = (rgb(74, 66, 66), rgb(178, 122, 92), rgb(200, 148, 112), rgb(164, 104, 78))
    for row, (z, r, n, high) in enumerate(((-0.25, 1.95, 11, 1.5), (0.78, 1.85, 10, 0.62), (1.36, 1.84, 11, 0.56))):
        for i in range(n):
            a = 360 * (i + 0.5 * row) / n + rng.uniform(-3, 3)
            size = (0.8 * rng.uniform(0.9, 1.1), TAU * r / n * 1.0, high * rng.uniform(0.95, 1.07))
            rocks.append(s6.stone(well + polar(math.radians(a)) * r + UP * z, size, rng, bands[row], (rng.uniform(-2, 2), rng.uniform(-2, 2), a), crook=0.06, amount=0.2))
    for i in range(9):  # coping, worn by ropes
        a = 40 * i + rng.uniform(-3, 3)
        rocks.append(s6.stone(well + polar(math.radians(a)) * 1.86 + UP * (1.78 + rng.uniform(-0.03, 0.03)), (1.15, 1.3, 0.34), rng, rgb(206, 158, 124), (rng.uniform(-1, 1), rng.uniform(-2, 2), a), crook=0.06, amount=0.12))
    metal.append(s6.sheet([well + polar(i / 14 * TAU) * 1.6 + UP * 0.72 for i in range(14)], rgb(26, 44, 48)))
    rocks.append(mat(ROCK, lathe([(1.52, 0.6), (1.52, 1.7)], rgb(60, 44, 42), 14))[0])
    rocks[-1].data.flip_normals()
    put(rocks[-1:], well)
    # beam over the mouth, carries the pump
    wood += [log(well + V((0.15, -2.35, 2.12)), well + V((0.2, 2.35, 2.14)), 0.24, 3, sides=8), log(well + V((0.75, -2.3, 2.1)), well + V((0.7, 2.3, 2.12)), 0.21, 4, sides=8)]
    p = well + V((0.45, 0, 0))
    metal += put([
        lathe([(0.55, 2.3), (0.55, 2.42), (0.3, 2.46), (0.3, 2.62), (0.34, 2.64), (0.34, 2.9), (0.3, 2.92), (0.3, 3.62), (0.4, 3.66), (0.4, 3.84), (0.3, 3.88), (0.3, 4.3), (0.38, 4.34), (0.38, 4.5), (0.12, 4.62), (0, 4.62)], WHITE, 12,
              [GREY, GREY, GREY, WHITE, ORANGE, ORANGE, WHITE, WHITE, GREY, GREY, WHITE, WHITE, GREY, worn(GREY), GREY, GREY]),
        rod((0, 0, 0.6), (0, 0, 2.35), 0.14, o.C["steel"], 7)], (p.x, p.y, 0))
    metal += o.bolts([p + polar(a) * 0.45 + UP * 2.42 for a in (0.4, 1.97, 3.54, 5.11)], UP, 0.07)
    metal += [rod(p + UP * 4.5, p + UP * 5.25, 0.06, o.C["steel"], 6), beam(p + V((-0.3, 0.16, 4.1)), p + V((-0.72, 0.16, 5.0)), 0.08, GREY, 0.2), beam(p + V((-0.3, -0.16, 4.1)), p + V((-0.72, -0.16, 5.0)), 0.08, GREY, 0.2)]
    metal += [o.tube([p + V((0.1, 0, 5.22)), p + V((-0.7, 0, 4.95)), p + V((-1.7, -0.1, 4.4)), p + V((-2.35, -0.2, 3.55))], 0.085, o.C["steel"], 6), rod(p + V((-0.72, -0.24, 4.93)), p + V((-0.72, 0.24, 4.93)), 0.08, GREY, 6), rod(p + V((0.06, -0.14, 5.2)), p + V((0.06, 0.14, 5.2)), 0.07, GREY, 6)]
    fabric.append(s6.wrap(p + V((-2.22, -0.18, 3.74)), 0.09, rng, 5, 0.06, (0.6, 0.1, 0.8), INDIGO))
    spout = V((2.0, 0.3, 2.85))
    metal += [k.tube([(p.x + 0.25, p.y, 3.4, 0.17), (p.x + 1.1, p.y, 3.5, 0.16), (spout.x - 0.3, p.y, 3.42, 0.16), (spout.x, p.y, 3.15, 0.17), (spout.x, p.y, 2.8, 0.19)], GREY, sides=8, steps=3)]
    metal += put([lathe([(0.17, 0), (0.25, 0.02), (0.25, 0.16), (0.17, 0.18)], ORANGE, 8)], (p.x + 1.0, p.y, 3.49), roll=90)
    metal += [beam((1.5, 0.3, 0.3), (1.5, 0.3, 3.3), 0.13, GREY)]
    # trough, hollowed sandstone, wet, with a notch on the lee side
    shape = [(0.95, -1.5), (1.9, -1.72), (3.1, -1.6), (3.45, -0.6), (3.4, 0.9), (3.1, 1.95), (2.0, 2.1), (1.05, 1.95), (0.82, 0.4)]
    rocks.append(s6.tub(shape, -0.9, 1.25, 0.34, 0.5, rgb(186, 132, 102), rng, notch=((1.9, -1.72), 0.6, 0.3)))
    mid = V((2.15, 0.15))
    metal.append(s6.sheet([(*(mid + (V(q) - mid) * 0.74), 0.92) for q in shape], rgb(48, 84, 86)))
    splash = lambda q: max(1.15 - (V((q.x, q.y)) - V((2.1, -0.6))).length * 0.45, 0) * (1 if q.x > 0.6 else 0.3)
    s6.wet(rocks, lambda q: splash(q) - 0.1, 0.3)
    # pail, rope, step
    pail = s6.bucket((-1.55, -2.75, 0.14), 0.55, 1.0, rng, 20)
    wood += pail
    rocks += [s6.stone((-1.5, -2.8, -0.25), (2.0, 1.3, 0.8), rng, rgb(172, 120, 94), (1, -1, 6)), s6.stone((0.5, -2.4, -0.27), (1.5, 1.1, 0.8), rng, rgb(120, 92, 84), (0, 1, -14)), s6.stone((3.0, -2.5, -0.35), (1.2, 1.0, 0.8), rng, rgb(158, 110, 86), (1, 1, 30))]
    fabric.append(s6.coil(well + V((-1.55, -0.95, 1.96)), 0.42, rng, 3, 0.09, LINEN, tall=1.0))
    o.dust(metal[2:], 0, 1.4)
    o.dust(rocks, -0.4, 0.9, amount=0.7)
    return finish(rocks + mat(WOOD, wood) + mat(METAL, metal) + mat(FABRIC, fabric), reach=1.0)


def sail_roof():
    """Shade sail, twisted so that its low corner meets the wind: it presses the cloth down instead of lifting it. Mended many times."""
    rng = random.Random(716)
    wood, fabric, rocks = [], [], []
    nx, ny = 19, 13
    tops = {(0, 0): 7.0, (0, 1): 9.3, (1, 0): 10.2, (1, 1): 7.6}  # (west 0 / east 1, front 0 / back 1)

    def at(u, w):
        z = sum(tops[i, j] * (u if i else 1 - u) * (w if j else 1 - w) for i in (0, 1) for j in (0, 1))
        bow = 4 * u * (1 - u), 4 * w * (1 - w)
        x = (0.5 - u) * 18 * (1 - 0.13 * bow[1])
        y = (w - 0.5) * 14 * (1 - 0.15 * bow[0])
        z -= 0.75 * bow[0] * bow[1] + 0.35 * max(bow[0] * (1 - bow[1]), bow[1] * (1 - bow[0]))
        edge = 1 - min(u, 1 - u, w, 1 - w) * 2
        z += 0.1 * math.sin(u * 21 + w * 5) * bow[1] * (0.4 + edge) + 0.1 * nz(u * 4, w * 4, 2)
        return V((x, y, z))

    grid = [[at(i / (nx - 1), j / (ny - 1)) for i in range(nx)] for j in range(ny)]
    faded = mix(OCHRE, LINEN, 0.4)
    fabric += s6.banded(grid, 0.09, [(3, faded), (6, OCHRE), (7, LINEN), (10, INDIGO), (13, mix(OCHRE, RUST, 0.3)), (14, LINEN), (18, faded)])
    recolor(fabric, lambda p, q: mix(mix(q, SAND_LIGHT, 0.28 * max(nz(p.x * 0.3, p.y * 0.3, 1) + 0.25, 0)), rgb(70, 48, 44), 0.35 * max(nz(p.x * 0.8, p.y * 0.25, 7), 0)))
    for u, w, wide, deep, color in ((0.2, 0.34, 0.12, 0.2, INDIGO), (0.5, 0.7, 0.1, 0.16, mix(OCHRE, LINEN, 0.3)), (0.82, 0.3, 0.14, 0.17, RUST), (0.72, 0.78, 0.09, 0.2, mix(INDIGO, LINEN, 0.35)), (0.34, 0.86, 0.11, 0.13, LINEN)):
        turn = rng.uniform(-0.25, 0.25)
        rows = [[at(u + (a - 0.5) * wide + turn * (b - 0.5) * deep, w + (b - 0.5) * deep - turn * (a - 0.5) * wide) for a in (0, 0.33, 0.67, 1)] for b in (0, 0.33, 0.67, 1)]
        fabric.append(cloth(rows, 0.24, color, lambda s, t, q=color: mix(q, LINEN, 0.3) if min(s, t, 1 - s, 1 - t) < 0.05 else q))
    # hem rope
    for line in ([at(i / 12, 0) for i in range(13)], [at(i / 12, 1) for i in range(13)], [at(0, i / 10) for i in range(11)], [at(1, i / 10) for i in range(11)]):
        fabric.append(k.tube([(*p, 0.1) for p in line], tint(LINEN, rng, 0.1), sides=5, steps=1))
    for (i, j), z in tops.items():
        corner = at(i, j)
        out = V((1 - 2 * i, 2 * j - 1, 0)).normalized()
        foot, top = corner - out * 0.5, corner + out * 0.75 + UP * 0.95
        foot.z = -1.0
        pole = f.limb([(*foot, 0.34), (*(foot.lerp(top, 0.45) + V((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0))), 0.28), (*top, 0.2)], sides=8, steps=4, lobes=3, depth=0.14, seed=i * 2 + j)
        tone = tint(DARK_WOOD, rng, 0.15)
        k._paint(pole, [mix(tone, WOOD_LIGHT, 0.5 * smooth((v.co.z - 1) / 3) * smooth((4.6 - v.co.z) / 2) + 0.2 * max(nz(v.co.x * 3, v.co.y * 3, v.co.z * 0.5), 0)) for v in pole.data.vertices])
        wood.append(pole)
        tie = foot.lerp(top, (corner.z + 0.35 - foot.z) / (top.z - foot.z))
        fabric += [s6.wrap(tie, 0.24, rng, 4, 0.08, top - foot), hang(corner, tie, 0.02, 0.08, LINEN, 5, 2), hang(corner + UP * 0.02, tie + UP * 0.18, 0.05, 0.06, LINEN, 4, 2)]
        knot = lathe([(0.02, -0.16), (0.2, -0.06), (0.22, 0.06), (0.02, 0.17)], LINEN, 7)
        fabric += put([knot], corner)
        for turn, far in ((0.35, 4.3), (-0.5, 3.6)) if (i, j) != (1, 1) else ((0.1, 4.4),):
            way = Matrix.Rotation(turn, 3, "Z") @ out
            peg = V((foot.x, foot.y, 0)) + way * (far + 0.5)
            head = peg + UP * 0.35
            fabric.append(hang(tie + UP * 0.1, head, 0.12, 0.055, tint(LINEN, rng, 0.12), 4, 7))
            fabric.append(s6.wrap(head.lerp(tie, 0.2), 0.05, rng, 4, 0.06, tie - head, sides=5))
            wood.append(log(peg - way * 0.25 - UP * 1.0, peg + way * 0.18 + UP * 0.62, 0.13, rng.randint(0, 99), WOOD_LIGHT, 6, 1.1))
            fabric.append(s6.wrap(head, 0.14, rng, 2, 0.055, way * 0.43 + UP * 1.6, sides=6))
        for q in range(4):
            a = q * 1.6 + i + j * 2 + rng.uniform(-0.3, 0.3)
            size = rng.uniform(0.6, 1.05)
            rocks.append(s6.stone(V((foot.x, foot.y, size * 0.12)) + out * 0.05 + polar(a) * (0.42 + size * 0.45), (size, size * 0.8, size * 0.75), rng, rng.choice((rgb(70, 62, 62), rgb(168, 116, 90), rgb(92, 78, 74))), crook=0.2, amount=0.15))
    for i, (u, w) in enumerate(((1, 0.3), (1, 0.55), (1, 0.8))):  # loose ends fly to the east
        p = at(u, w)
        long = rng.uniform(1.2, 2.1)
        fabric.append(cloth([[p + EAST * long * t + V((0, s + 0.25 * math.sin(t * 5 + i), -0.5 * long * t * t + 0.1 * math.sin(t * 7)))for s in (-0.13 * (1 - 0.5 * t), 0.13 * (1 - 0.5 * t))] for t in (0, 0.25, 0.5, 0.75, 1)], 0.05, (INDIGO, RUST, LINEN)[i]))
    o.dust(wood, 0, 1.5)
    o.dust(rocks, -0.2, 0.7, amount=0.7)
    return finish(mat(WOOD, wood) + mat(FABRIC, fabric) + rocks, reach=1.4, shade=0.5)


def scales(p, rng):
    """Balance: carved post, brass beam, two pans on threads, one is lower because something lies in it."""
    brass, wood, metal, fabric = rgb(162, 118, 62), [], [], []
    wood += [box((0, 0, 0.07), (0.95, 0.55, 0.14), DARK_WOOD, bevel=0.03), lathe([(0.1, 0.14), (0.07, 0.3), (0.09, 0.7), (0.055, 0.85), (0.06, 1.5), (0.02, 1.62)], DARK_WOOD, 7)]
    a, b = V((-0.85, 0, 1.58)), V((0.85, 0, 1.34))
    metal += [k.tube([(*a, 0.03), (-0.4, 0, 1.53, 0.045), (0, 0, 1.47, 0.06), (0.4, 0, 1.42, 0.045), (*b, 0.03)], brass, sides=5, steps=2), lathe([(0.02, 1.38), (0.1, 1.42), (0.1, 1.52), (0.02, 1.56)], brass, 7)]
    for q, drop, full in ((a, 0.95, False), (b, 0.95, True)):
        base = q - UP * drop
        metal += put([lathe([(0.03, -0.08), (0.24, -0.05), (0.36, 0.04), (0.33, 0.045), (0.2, -0.02), (0, -0.04)], brass, 10)], base)
        fabric += [rod(base + polar(t) * 0.34 + UP * 0.03, q, 0.014, LINEN, 3) for t in (0.5, 2.6, 4.7)]
        if full:
            metal += [box(base + V(d) + UP * 0.07, (0.2, 0.16, 0.18), rgb(112, 76, 62), (20, 10, d[0] * 400), bevel=0.03, crook=0.15) for d in ((0.06, 0.05, 0), (-0.09, -0.06, 0), (0.02, -0.12, 0.02))]
    return [put(mat(WOOD, wood) + mat(METAL, metal) + mat(FABRIC, fabric), p, yaw=14)]


def trader_place():
    """A seat in the shade: rug, low table, scales. What is for sale stands around the place where the trader sits."""
    rng = random.Random(717)
    wood, metal, fabric, rocks = [], [], [], []
    grid = []
    for j in range(8):
        y = -3.0 + 5.9 * j / 7
        grid.append([V((4.35 - 8.7 * i / 16 + 0.1 * nz(j, i * 0.2, 3), y + 0.16 * math.sin(i * 0.5 + 1), 0.1 + 0.05 * nz(i * 0.6, j * 0.7, 5) + (0.13 * math.sin(j * 1.1) if i in (0, 1) else 0) + 0.12 * max(1 - abs(i - 12.5) / 1.5, 0) * (j < 4))) for i in range(17)])
    fabric += s6.banded(grid, 0.12, [(1, LINEN), (3, RUST), (4, INDIGO), (6, OCHRE), (7, INDIGO), (9, mix(RUST, INDIGO, 0.25)), (10, INDIGO), (12, OCHRE), (13, INDIGO), (15, RUST), (16, LINEN)])
    for side, i in ((1, 0), (-1, 16)):
        for q in range(22):
            t = (q + 0.5) / 22 * 7
            p = grid[int(t)][i].lerp(grid[min(int(t) + 1, 7)][i], t % 1)
            far = rng.uniform(0.3, 0.5)
            fabric.append(make([p + V((0, -0.08, 0)), p + V((0, 0.08, 0)), p + V((side * far, rng.uniform(-0.1, 0.1), -0.02 - p.z * 0.7))], [(0, 1, 2)], tint(LINEN, rng, 0.15), face_out=(0, 0, 1)))
    # table: three boards, two carved trestles
    wood += [s6.board((-2.55, -1.0 + 0.62 * i, 1.42), (1.75, -1.0 + 0.62 * i + rng.uniform(-0.04, 0.04), 1.42), 0.6, 0.16, rng, WOOD_LIGHT if i == 1 else mix(DARK_WOOD, WOOD_LIGHT, 0.5)) for i in range(3)]
    for x in (-2.0, 1.2):
        wood += [o.beam((x, -1.15, 1.26), (x, 0.4, 1.26), 0.2, DARK_WOOD, 0.16), log((x + 0.05, -1.05, 0.05), (x, -0.75, 1.24), 0.13, 5, sides=6), log((x - 0.05, 0.3, 0.05), (x, 0.0, 1.24), 0.13, 6, sides=6), rod((x, -0.9, 0.55), (x, 0.16, 0.55), 0.07, DARK_WOOD, 5)]
    wood.append(rod((-2.0, -0.38, 0.55), (1.2, -0.38, 0.55), 0.07, DARK_WOOD, 5))
    for part in scales((-1.5, -0.35, 1.5), rng):
        {WOOD: wood, METAL: metal, FABRIC: fabric}[part["mat"]].append(part) if not isinstance(part, list) else [{WOOD: wood, METAL: metal, FABRIC: fabric}[q["mat"]].append(q) for q in part]
    # runner over the end of the table, bowls with goods, a cord with tokens
    rows = [[V((x, y, z)) for x in (0.35, 0.7, 1.05, 1.4)] for y, z in ((-1.5, 0.75), (-1.37, 1.2), (-1.3, 1.5), (-1.0, 1.54), (-0.4, 1.54), (0.2, 1.54), (0.5, 1.5), (0.58, 1.15))]
    fabric.append(cloth(rows, 0.06, INDIGO, lambda a, b: mix(INDIGO, OCHRE, 0.85) if a < 0.1 or a > 0.9 else INDIGO))
    for x, y, size, tone in ((0.6, -0.95, 0.62, rgb(150, 86, 62)), (1.1, -0.35, 0.72, rgb(112, 78, 66)), (0.55, 0.15, 0.55, rgb(168, 116, 84))):
        rocks += s6.vessel((x, y, 1.56), size, "bowl", rng, tone)
        rocks += [box((x + polar(q * 2.1).x * 0.13 * size, y + polar(q * 2.1).y * 0.13 * size, 1.56 + 0.36 * size), (0.2 * size,) * 3, tint(tone, rng, 0.3), (q * 40, q * 25, q * 60), bevel=0.02, crook=0.2) for q in range(4)]
    # cushion, sacks in the lee of the trader, jars, folded crate of the researchers
    seat = lathe([(0.3, 0.14), (0.95, 0.18), (1.12, 0.38), (0.9, 0.58), (0.35, 0.56), (0, 0.5)], mix(RUST, LINEN, 0.15), 14, [RUST, RUST, OCHRE, RUST, mix(RUST, LINEN, 0.2), DARK_WOOD])
    o.warp(seat, lambda p: V((p.x * (1 + 0.1 * math.cos(3 * p.y)), p.y * 0.86, p.z + 0.05 * nz(p.x * 2, p.y * 2, 1))))
    fabric += put([seat], (-0.5, 1.65, 0))
    fabric += [s6.sack((-3.2, 1.75, 0.1), 0.85, 2.25, rng, LINEN, 20, -3, -5), s6.sack((-3.7, 0.25, 0.1), 0.78, 1.75, rng, mix(LINEN, RUST, 0.3), 80, 4, -7)]
    # third sack is rolled open
    n, prof = 11, ((0.7, 0.0), (1.0, 0.15), (1.02, 0.5), (0.86, 0.86), (0.98, 0.98), (0.96, 1.1), (0.78, 1.08), (0.72, 0.92), (0.0, 1.02))
    heap = rgb(126, 74, 52)
    verts = [(math.cos(j / n * TAU) * r * 0.82 * (1 + 0.07 * nz(j * 1.7, i * 0.6, 2)), math.sin(j / n * TAU) * r * 0.76 * (1 + 0.07 * nz(j * 1.3, i * 0.5, 9)), z * 1.15 + 0.05 * nz(j * 0.9, i, 4)) for i, (r, z) in enumerate(prof) for j in range(n)]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(7) for j in range(n)] + [tuple(range(n))[::-1]]
    verts.append((0.1, 0, 1.25))
    faces += [(7 * n + j, 7 * n + (j + 1) % n, len(verts) - 1) for j in range(n)]
    used = verts[: 8 * n] + [verts[-1]]
    faces = [tuple(len(used) - 1 if q == len(verts) - 1 else q for q in face) for face in faces]
    fabric += put([make(used, faces, LINEN, [mix(LINEN, OCHRE, 0.25)] * (7 * n) + [heap] * (n + 1), name="Open")], (-2.35, 2.1, 0.1))
    for kind, x, y, size, tone in (("tall", 2.9, 1.75, 1.15, rgb(156, 90, 64)), ("jar", 2.0, 2.05, 1.2, rgb(94, 70, 64)), ("wide", 3.55, 0.8, 0.95, rgb(176, 120, 88))):
        rocks += s6.vessel((x, y, 0.1), size, kind, rng, tone, lid=kind != "wide")
    crate = [box((0, 0, 0.14), (2.0, 1.45, 0.16), GREY, bevel=0.03, edge=True)]
    for i, (w, d, tone) in enumerate(((1.86, 1.32, WHITE), (1.82, 1.28, mix(WHITE, GREY, 0.35)), (1.86, 1.3, WHITE))):  # the walls lie folded on the floor
        crate.append(box((0.02 * (i - 1), 0.02, 0.29 + 0.13 * i), (w, d, 0.1), tone, (0, 0.8 * (i - 1), 0), bevel=0.02, edge=True))
    crate += [box((sx * 0.94, sy * 0.66, 0.3), (0.2, 0.2, 0.46), ORANGE if sx * sy > 0 else o.C["metal_dark"], bevel=0.03) for sx in (-1, 1) for sy in (-1, 1)]
    crate += [rod((x - 0.2, -0.7, 0.3 + 0.13 * (q % 2)), (x + 0.2, -0.7, 0.3 + 0.13 * (q % 2)), 0.06, o.C["steel"], 6) for q, x in enumerate((-0.5, 0.0, 0.5))]
    crate += [box((x, 0.05, 0.62), (0.5, 0.16, 0.05), GREY, bevel=0) for x in (-0.45, 0.45)]
    metal += put(crate, (3.05, -1.45, 0.06), yaw=-16)
    o.dust(fabric[:1], 0, 0.3, amount=0.35)
    o.dust(metal + wood, 0, 0.7, amount=0.35)
    return finish(mat(WOOD, wood) + mat(METAL, metal) + mat(FABRIC, fabric) + rocks, reach=0.8)


def dust_filter():
    """Research machine that drinks the west wind: funnel, elbow, drum with the filter, hopper, tray of fine dark sand. Clean air leaves
    in the east. Plugged together from parts, flanges and bolts at every joint."""
    rng = random.Random(718)
    m, sand = [], []
    dark, steel = o.C["metal_dark"], o.C["steel"]
    legs = [(x, y) for x in (-1.25, 1.25) for y in (-1.05, 1.05)]
    for x, y in legs:  # frame
        out = 1.28
        m += [beam((x * out, y * out, -1.0), (x, y, 5.1), 0.2, GREY, bevel=0.03), box((x * out, y * out, 0.1), (0.75, 0.75, 0.14), dark, bevel=0.04)]
        m += o.bolts([(x * out + a * 0.25, y * out + b * 0.25, 0.17) for a in (-1, 1) for b in (-1, 1)], UP, 0.06)
    for z, s in ((1.75, 1.18), (5.1, 1.0)):
        corner = [(x * s, y * s, z) for x, y in (legs[0], legs[1], legs[3], legs[2])]
        m += [beam(a, b, 0.15, GREY) for a, b in zip(corner, corner[1:] + corner[:1])]
    m += [rod((a * 1.47, y * 1.17, 1.85), (-a * 1.25, y, 5.0), 0.055, steel, 5) for y in (1.05,) for a in (-1, 1)] + [rod((1.45, -1.2, 1.85), (1.25, 1.05, 5.0), 0.055, steel, 5), rod((-1.45, 1.2, 1.85), (-1.25, -1.05, 5.0), 0.055, steel, 5)]
    # drum, axis west to east
    skin = [(0.0, -2.05, dark), (0.8, -2.05, dark), (1.15, -1.95, GREY), (1.38, -1.8, WHITE), (1.38, -1.25, WHITE), (1.5, -1.22, GREY), (1.5, -1.05, GREY), (1.38, -1.02, WHITE), (1.38, -0.55, WHITE), (1.385, -0.54, ORANGE), (1.385, -0.28, ORANGE), (1.38, -0.27, WHITE), (1.38, 0.95, WHITE), (1.5, 0.98, GREY), (1.5, 1.15, GREY), (1.38, 1.18, WHITE), (1.38, 1.7, WHITE), (1.1, 1.9, GREY), (0.0, 1.95, GREY)]
    m += put([lathe([(r, z) for r, z, _ in skin], WHITE, 18, [q for _, _, q in skin])], (0, 0, 6.35), roll=90)
    for x in (-1.13, 1.06):
        m += o.bolts([(x + (0.1 if x > 0 else -0.1), math.cos(a) * 1.44, 6.35 + math.sin(a) * 1.44) for a in [q / 9 * TAU for q in range(9)]], (1 if x > 0 else -1, 0, 0), 0.06)
        m += [box((x, y, 5.15), (0.34, 0.5, 0.5), dark, bevel=0.05) for y in (-0.9, 0.9)]
    m += put([o.box((0, 0, 0), (1.15, 0.14, 1.0), GREY, bevel=0.04, edge=True)] + o.bolts([(x * 0.46, -0.07, z * 0.38) for x in (-1, 1) for z in (-1, 1)], (0, -1, 0), 0.06) + [rod((-0.2, -0.16, 0), (0.2, -0.16, 0), 0.05, ORANGE, 5)], (0.38, -1.36, 6.35))
    m += put(o.louvre(1.25, 1.1, 5, GREY), (-2.08, 0, 6.35), yaw=-90)  # clean air leaves in the lee
    # elbow and funnel
    m += [k.tube([(0.35, 0, 7.5, 0.62), (0.35, 0, 8.3, 0.62), (0.5, 0, 9.0, 0.62), (1.0, 0, 9.4, 0.62), (1.55, 0, 9.45, 0.62)], mix(WHITE, GREY, 0.3), sides=12, steps=3)]
    m += put([lathe([(0.6, -0.1), (0.8, -0.1), (0.8, 0.1), (0.6, 0.1)], GREY, 12)], (0.35, 0, 7.85)) + o.bolts([(0.35 + math.cos(a) * 0.72, math.sin(a) * 0.72, 7.95) for a in [q / 8 * TAU for q in range(8)]], UP, 0.05)
    neck, wide = [(1.45, y * 0.62, 9.45 + z * 0.62) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3.1, y * 1.75, 9.45 + z * 1.2) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    inner = [(3.1, p[1] * 0.94, 9.45 + (p[2] - 9.45) * 0.92) for p in wide]
    for i in range(4):
        j = (i + 1) % 4
        out = (V(wide[i]) + V(wide[j])) / 2 - V((3.1, 0, 9.45))
        m.append(o.panel([neck[i], neck[j], wide[j], wide[i]], tint(WHITE, rng, 0.06), 0.09, 0.03, 0.04, 0.14, out=out))
        m.append(make([inner[i], inner[j], neck[j], neck[i]], [(0, 1, 2, 3)], mix(GREY, SOOT, 0.45), face_out=-out))
        a, b = V(wide[i]), V(wide[j])
        cells = 7 if i % 2 == 0 else 5
        for q in range(cells):  # warning edge
            m.append(beam(a.lerp(b, q / cells), a.lerp(b, (q + 1) / cells), 0.24, ORANGE if q % 2 == 0 else dark, 0.24))
    m.append(box((1.52, 0, 9.45), (0.16, 1.5, 1.5), GREY, bevel=0.03))
    m.append(box((1.72, 0, 9.45), (0.06, 1.2, 1.2), SOOT, bevel=0))
    m += [box((2.9, 0, 9.45 - 0.9 + 0.36 * i), (0.34, 3.2, 0.05), mix(GREY, SAND, 0.25), (0, 24, 0), bevel=0) for i in range(6)]
    m += [rod((3.02, y, 8.32), (3.02, y, 10.58), 0.05, steel, 5) for y in (-0.58, 0.58)]
    m += [rod((1.25, y * 1.66, 5.1), (2.9, y * 1.66, 8.3), 0.085, GREY, 6) for y in (-1, 1)] + [beam((1.25, -1.8, 5.1), (1.25, 1.8, 5.1), 0.17, GREY), rod((2.05, -1.66, 6.65), (2.05, 1.66, 6.65), 0.05, steel, 5)]
    m += [rod((0.5, 0, 10.0), (0.5, 0, 10.85), 0.045, steel, 5), rod((0.2, 0, 10.8), (0.8, 0, 10.8), 0.03, steel, 4), rod((0.5, -0.3, 10.8), (0.5, 0.3, 10.8), 0.03, steel, 4)] + [box((0.5 + x * 0.3, y * 0.3, 10.8), (0.16, 0.16, 0.2), ORANGE if x > 0 else GREY, bevel=0) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    # hopper under the drum, slide, tray
    cone = [(0.95, 5.2, GREY), (0.95, 4.95, GREY), (0.9, 4.9, WHITE), (0.34, 3.5, WHITE), (0.4, 3.46, ORANGE), (0.4, 3.3, ORANGE), (0.3, 3.26, GREY), (0.3, 2.7, GREY), (0.24, 2.7, SOOT), (0.0, 2.9, SOOT)]
    m += [lathe([(r, z) for r, z, _ in cone][::-1], WHITE, 12, [q for _, _, q in cone][::-1]), box((0, -0.5, 3.0), (0.5, 0.5, 0.1), steel, bevel=0), rod((0, -0.75, 3.0), (0, -1.0, 3.0), 0.05, ORANGE, 5)]
    tray = [(-1.15, -0.9), (1.15, -0.9), (1.15, 0.9), (-1.15, 0.9)]
    for i in range(4):
        a, b = V((*tray[i], 0)), V((*tray[(i + 1) % 4], 0))
        m.append(box((a + b) / 2 + UP * 0.72, (abs(a.x - b.x) + 0.12 or 0.1, abs(a.y - b.y) + 0.12 or 0.1, 1.1), mix(GREY, WHITE, 0.4), bevel=0.02, edge=True))
        m.append(box((a + b) / 2 + UP * 1.3, (abs(a.x - b.x) + 0.24, abs(a.y - b.y) + 0.24, 0.12), dark, bevel=0.02))
    m += [box((x, 0, 0.1), (0.25, 2.0, 0.24), dark, bevel=0.03) for x in (-0.8, 0.8)]
    sand.append(mound((0.05, 0, 1.12), 1.35, 1.1, 0.75, tones=(SOFT_LOW, SOFT, SOFT_LIGHT), seed=11, rings=5, sides=14))
    o.warp(sand[-1:], lambda p: V((min(max(p.x, -1.08), 1.08), min(max(p.y, -0.84), 0.84), p.z)))
    # tank for the water that washes the filter, on the lee side
    tank = [(0.0, 1.9, GREY), (0.5, 1.92, GREY), (0.72, 2.1, WHITE), (0.72, 2.6, WHITE), (0.78, 2.62, GREY), (0.78, 2.76, GREY), (0.72, 2.78, WHITE), (0.72, 4.0, WHITE), (0.78, 4.02, GREY), (0.78, 4.16, GREY), (0.72, 4.18, WHITE), (0.7, 4.6, WHITE), (0.45, 4.85, GREY), (0.12, 4.9, GREY), (0.12, 5.08, ORANGE), (0, 5.08, ORANGE)]
    m += put([lathe([(r, z) for r, z, _ in tank], WHITE, 13, [q for _, _, q in tank])], (-2.25, -0.2, 0)) + [rod((-2.25 + math.cos(a) * 0.55, -0.2 + math.sin(a) * 0.55, 2.1), (-2.25 + math.cos(a) * 0.8, -0.2 + math.sin(a) * 0.8, -1.0), 0.08, dark, 6) for a in (1.6, 3.1, 4.7)]
    m += [beam((-1.4, y, z), (-1.75, -0.2 + y * 0.3, z), 0.12, GREY) for y in (-0.95, 0.95) for z in (2.69, 4.09)]
    m += [o.tube([(-2.25, -0.2, 5.0), (-2.3, -0.5, 5.6), (-1.9, -1.1, 5.9), (-1.2, -1.45, 5.6), (-0.9, -1.35, 5.85)], 0.09, o.C["rubber"], 6), o.tube([(-2.25, -0.75, 2.3), (-2.3, -1.3, 1.6), (-1.6, -1.7, 0.5), (-0.6, -1.75, 0.14), (0.9, -2.1, 0.1), (1.9, -2.6, 0.08)], 0.09, o.C["rubber"], 6)]
    m += put([lathe([(0.24, 0), (0.24, 0.12), (0.19, 0.14), (0, 0.14)], dark, 10, [dark, dark, LINEN, LINEN])], (-0.65, -1.38, 5.75), pitch=90)
    for x in (-0.38, 0.38):  # ladder at the back to the hatch of the drum
        m.append(rod((x, 1.95, -0.6), (x, 1.5, 6.3), 0.06, GREY, 5))
    m += [rod((-0.38, 1.91 - 0.45 * i / 9.8, 0.75 + 0.68 * i), (0.38, 1.91 - 0.45 * i / 9.8, 0.75 + 0.68 * i), 0.045, steel, 5) for i in range(8)]
    # wear: the windward side is sanded grey, rust runs down from the joints, dust lies on top
    def wear(p, q):
        rub = smooth((p.x - 0.5) / 3) * (0.5 + 0.9 * nz(p.x * 2, p.y * 2, p.z * 2))
        q = mix(q, steel, 0.5 * max(rub, 0))
        q = mix(q, rgb(130, 78, 52), 0.55 * max(nz(p.x * 1.6, p.y * 1.6, p.z * 0.45 + 3) * 1.5 - 0.25, 0))
        return mix(q, SAND, 0.18 + 0.2 * max(nz(p.x * 0.7, p.y * 0.7, p.z * 0.7), 0))
    recolor(m, wear)
    o.dust(m, 0, 2.0, amount=0.6)
    sand += [mound((0.2, 0.2, -0.08), 2.5, 2.3, 0.5, 3.0, seed=3, rings=7, sides=22), mound((-3.0, 0.2, -0.05), 1.3, 1.3, 0.75, 1.8, seed=5)]
    return finish(mat(METAL, m) + sand, reach=1.1)


# ---------------------------------------------------------------- list, export, sheet

MODELS = {q.__name__: q for q in (fan_palm_old, fan_palm, fan_palm_young, oasis_reed, dry_grass_a, dry_grass_b, dry_grass_low, spear_grass, creeper_root_a, creeper_root_b,
                                  sand_ripples, sand_ripples_soft, sand_drift, clay_house, dune_well, sail_roof, trader_place, dust_filter)}
MATERIAL = {WOOD: "Wood", "leaves": "SmoothPlastic", FABRIC: "Fabric", METAL: "Metal", GLOW: "Neon", ROCK: "Sand"}
STONE = {"dune_well": "Sandstone", "sail_roof": "Slate", "trader_place": "Sandstone"}  # what _rock is in these models
LOOK = {"dust_filter": (0.75, -1), "clay_house": (-0.8, -1), "sand_ripples": (0.25, -1), "sand_ripples_soft": (0.25, -1), "dune_well": (0.3, -1), "trader_place": (0.1, -1), "fan_palm_old": (0.1, -1)}
LIFT = {"sand_ripples": 9, "sand_ripples_soft": 9, "sand_drift": 6, "trader_place": 7, "sail_roof": 9, "dry_grass_low": 3, "creeper_root_a": 6, "creeper_root_b": 6}


def look(kind, mode):
    m = bpy.data.materials.new("Look")
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.55 if kind == METAL else 0.9
    if mode == "black":
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
    elif mode == "clay":
        shader.inputs["Base Color"].default_value = (0.42, 0.41, 0.4, 1)
    else:
        node, gamma = m.node_tree.nodes.new("ShaderNodeVertexColor"), m.node_tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        m.node_tree.links.new(node.outputs[0], gamma.inputs[0])
        m.node_tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
        if kind == GLOW:
            m.node_tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.0
    m.use_backface_culling = kind not in ("leaves", FABRIC)  # shows wrong faces the way Roblox does
    return m


def shoot(name, pieces, path, mode, size=(640, 520)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = size
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.86, 1) if mode != "black" else (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75 if mode != "black" else 1
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.0, 0.03, (1, 0.93, 0.82)
    sun.rotation_euler = (0.85, -0.45, -0.3)
    scene.collection.objects.link(sun)
    points = [v.co for ob in pieces.values() for v in ob.data.vertices if v.co.z > -0.1]
    low, high = (V([fn(p[i] for p in points) for i in range(3)]) for fn in (min, max))
    for kind, ob in pieces.items():
        ob.data.materials.clear()
        ob.data.materials.append(look(kind, mode))
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    way = V((*LOOK.get(name, (-0.3, -1)), 0)).normalized()
    right = V((-way.y, way.x, 0))
    spot = (low + high) / 2 + right * (max(abs((p - (low + high) / 2).dot(right)) for p in points) + 1.9)
    spot.z = 0
    for at, s in (((0, 0, 3), (2, 1, 2)), ((-0.5, 0, 1), (0.95, 0.95, 2)), ((0.5, 0, 1), (0.95, 0.95, 2)), ((-1.5, 0, 3), (0.95, 0.95, 2)), ((1.5, 0, 3), (0.95, 0.95, 2)), ((0, 0, 4.5), (1.1, 1.1, 1.0))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=spot + V(at))
        bpy.context.object.scale = s
        bpy.context.object.data.materials.append(look("figure", "clay" if mode == "color" else mode))
    bpy.ops.mesh.primitive_plane_add(size=3000)
    ground = look("ground", "clay")
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(v ** 2.2 for v in SAND), 1) if mode == "color" else (0.6, 0.6, 0.6, 1)
    bpy.context.object.data.materials.append(ground)
    bpy.context.object.hide_render = mode == "black"
    frame = points[:: max(len(points) // 900, 1)] + [spot, spot + UP * 5]
    middle = V([(min(p[i] for p in frame) + max(p[i] for p in frame)) / 2 for i in range(3)])
    reach = max((p - middle).length for p in frame)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = V((middle.x, middle.y, LIFT.get(name, 5))) + way * (reach * 2.1 + 3)
    camera.rotation_euler = (middle - camera.location).to_track_quat("-Z", "Y").to_euler()
    turn = camera.rotation_euler.to_matrix().transposed()
    wide = max(max(abs(q.x / q.z), abs(q.y / q.z) * size[0] / size[1]) for q in (turn @ (p - camera.location) for p in frame))
    camera.data.angle = 2 * math.atan(wide * 1.05)
    scene.render.use_stamp, scene.render.use_stamp_note, scene.render.stamp_note_text, scene.render.stamp_font_size = True, True, name, 20
    for key in ("date", "time", "render_time", "frame", "scene", "camera", "filename"):
        setattr(scene.render, f"use_stamp_{key}", False)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def sheet(folder, names, mode, columns):
    cells = []
    for name in names:
        image = bpy.data.images.load(str(folder / "shots" / f"{name}_{mode}.png"))
        cells.append(np.array(image.pixels[:], dtype=np.float32).reshape(image.size[1], image.size[0], 4)[::-1])
    cells += [np.ones_like(cells[0])] * (-len(cells) % columns)
    full = np.concatenate([np.concatenate(cells[i : i + columns], 1) for i in range(0, len(cells), columns)])[::-1]
    image = bpy.data.images.new("Sheet", full.shape[1], full.shape[0])
    image.pixels.foreach_set(full.ravel())
    image.filepath_raw, image.file_format = str(folder / ("sheet.jpg" if mode == "color" else f"sheet_{mode}.jpg")), "JPEG"
    image.save()


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    (folder / "shots").mkdir(parents=True, exist_ok=True)
    names = [a for a in arguments[1:] if a[0] != "-"] or list(MODELS)
    if any(a.startswith("--from=") for a in arguments):  # other side, for a check: --from=0.5,1
        LOOK.update({n: tuple(float(q) for q in next(a for a in arguments if a.startswith("--from="))[7:].split(",")) for n in names})
    modes = [q for q in ("clay", "black") if f"--{q}" in arguments] or ["color"]
    for name in names:
        k.reset()
        pieces = MODELS[name]()
        for kind, ob in pieces.items():
            ob.name = f"{name}_{kind}"
            k.export(ob, folder / f"{ob.name}.json", {"material": STONE.get(name, MATERIAL[kind]) if kind == ROCK else MATERIAL[kind]})
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([round(fn(p[i] for p in points), 1) for i in range(3)] for fn in (min, max))
        count = {kind: len(ob.data.loop_triangles) for kind, ob in pieces.items()}
        print("TOTAL", name, sum(count.values()), count, "x", low[0], high[0], "y", low[1], high[1], "z", low[2], high[2])
        for mode in [] if "--dry" in arguments else modes:
            shots = set(bpy.data.objects)
            shoot(name, pieces, folder / "shots" / f"{name}_{mode}.png", mode)
            for ob in set(bpy.data.objects) - shots:
                bpy.data.objects.remove(ob)
    for mode in [] if "--dry" in arguments else modes:
        sheet(folder, [q for q in MODELS if (folder / "shots" / f"{q}_{mode}.png").exists()], mode, 6 if mode == "black" else 5)


if __name__ == "__main__":
    main()
