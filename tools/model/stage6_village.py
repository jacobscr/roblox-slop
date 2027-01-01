"""blender -b --factory-startup --python tools/model/stage6_village.py -- OUT_DIR [models] [--dry] [--view=front,high]

Stage 6, small places of Pip Village (tools/model/AUFTRAG6.md): every model is one place where somebody works and stands once on the
map. Residents (3 to 4 studs tall) build with wood, stone and woven fibre, researchers leave metal and canvas.
Blender (x, y, z) stands at Roblox (-x, z, y); front is -Y, ground is z = 0 and level. Facts: world/anchors/stage6_village.json.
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

import flora2 as f
import kit as k
import outpost as o
import quarter_village as v

mix, rgb, TAU, UP, V = k.mix, k.rgb, math.tau, Vector((0, 0, 1)), Vector
C, OLD = v.C, v.OLD
METAL, WOOD, FABRIC, GLOW, STONE = o.METAL, o.WOOD, o.FABRIC, o.GLOW, o.STONE
box, rod, beam, hang, put, mat, tint, cloth, lathe, make, flat, dust, recolor, worn = (
    o.box, o.rod, o.beam, o.hang, o.put, o.mat, o.tint, o.cloth, o.lathe, o.make, o.flat, o.dust, o.recolor, o.worn)
anchor, collider, slope, basket, fruit, at = v.anchor, v.collider, v.slope, v.basket, v.fruit, v.at
CLAY = mix(C["rust"], C["earth"], 0.45)
PALE = mix(C["canvas"], C["bark"], 0.12)  # fresh wood
WATER = mix(C["teal_deep"], C["soot"], 0.25)
SHADOW = mix(C["soot"], C["bark_dark"], 0.35)
ANCHORS = {}


# ---------------------------------------------------------------- helpers

def limb(points, sides=7, steps=3, lobes=3, depth=0.13, twist=0.25, seed=0, color=None):
    ob = f.limb(points, sides=sides, steps=steps, lobes=lobes, depth=depth, twist=twist, seed=seed)
    if color:
        ob["color"] = color
    return ob


def stone(p, size, rng, color=None, turn=None, crook=0.13, amount=0.12):
    color = color or mix(C["rock"], C["rock_dark"], rng.uniform(0.1, 0.55))
    turn = turn if turn is not None else (rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(0, 360))
    return mat(STONE, box(p, size, tint(color, rng, amount), turn, bevel=min(size) * 0.13, crook=crook, seed=rng.randint(0, 999)))[0]


def board(a, b, wide, thick, rng, color=None, sag=0.0, roll=0.0, amount=0.13):
    """Split board from a to b, its broad side up, a little crooked, hollow in the middle when `sag`."""
    a, b = V(a), V(b)
    long = (b - a).length
    ob = box((0, 0, 0), (long, wide, thick), tint(color or OLD, rng, amount), (roll, 0, 0), bevel=0, crook=0.05, cuts=2 if sag else 0, seed=rng.randint(0, 999))
    if sag:
        o.warp([ob], lambda p: V((p.x, p.y, p.z - sag * (1 - (2 * p.x / long) ** 2))))
    way = (b - a).normalized()
    side = UP.cross(way).normalized() if abs(way.z) < 0.99 else V((0, 1, 0))
    up = way.cross(side)
    ob.data.transform(Matrix.Translation((a + b) / 2) @ Matrix((way, side, up)).transposed().to_4x4())
    return ob


def wrap(p, r, rng, turns=3, thick=0.1, way=UP, color=None, sides=7):
    """Rope wound round a pole."""
    h = turns * thick
    row = []
    for i in range(turns):
        z = -h + (2 * i + 1) * thick
        row += [(r, z - thick), (r + thick * 0.95, z)]
    row.append((r, h))
    c = color or C["rope"]
    ob = lathe(row, c, sides, [mix(c, C["bark_dark"], 0.5) if i % 2 == 0 else tint(c, rng, 0.1) for i in range(len(row))])
    ob.data.transform(Matrix.Translation(p) @ V(way).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def coil(p, r, rng, turns=3, thick=0.11, color=None, sides=4, cells=11, pitch=0.0, yaw=0.0, tall=1.0):
    """Rope laid in rings; `pitch` 90 and `tall` > 1 makes the hank that hangs on a peg."""
    n = turns * cells
    path = []
    for i in range(n + 1):
        a = i / cells * TAU
        layer = i / cells
        q = r + 0.14 * r * math.sin(a * 0.37 + 1) + thick * 0.8 * (layer % 2)
        path.append((math.cos(a) * q, math.sin(a) * q * tall, thick * 0.9 + layer * thick * 1.15, thick))
    ob = k.tube(path, color or C["rope"], sides=sides, steps=1)
    return put(ob, p, yaw=yaw, pitch=pitch)[0]


def vessel(p, size, kind, rng, color=None, lid=True):
    """Fired clay of the residents, every kind has its own belly."""
    shapes = {
        "jar": [(0.3, 0), (0.44, 0.2), (0.5, 0.55), (0.4, 0.95), (0.27, 1.1), (0.33, 1.22)],
        "tall": [(0.24, 0), (0.33, 0.3), (0.37, 0.9), (0.3, 1.45), (0.17, 1.68), (0.24, 1.86)],
        "wide": [(0.36, 0), (0.6, 0.22), (0.66, 0.5), (0.5, 0.78), (0.52, 0.86)],
        "flask": [(0.3, 0), (0.48, 0.25), (0.42, 0.6), (0.16, 0.9), (0.13, 1.3), (0.2, 1.4)],
        "bowl": [(0.2, 0), (0.24, 0.05), (0.46, 0.26), (0.52, 0.42)],
    }
    row = shapes[kind]
    c = color or tint(CLAY, rng, 0.14)
    glaze = mix(C["teal_deep"], C["bark"], 0.35)
    colors = [mix(c, C["bark_dark"], 0.3)] + [c if i < len(row) * 0.55 else mix(c, glaze, 0.55) for i in range(1, len(row) - 1)] + [worn(c)]
    r, z = row[-1]
    if kind == "bowl":
        food = rng.choice((C["rust"], C["olive"], C["earth"]))
        row, colors = row + [(r * 0.82, z - 0.06), (0, z - 0.16)], colors + [c, food][:0] + [mix(c, C["bark_dark"], 0.4), food]
        lid = False
    out = []
    if lid:
        row, colors = row + [(r * 0.6, z - 0.1), (0, z - 0.12)], colors + [C["soot"]] * 2
        out.append(lathe([(r * 1.25, z - 0.12), (r * 1.15, z + 0.06), (r * 0.5, z + 0.14), (0, z + 0.13)], C["canvas"], 7, [C["rope"], C["canvas"], mix(C["canvas"], C["earth"], 0.2), C["canvas"]]))
    elif kind != "bowl":
        row, colors = row + [(r * 0.7, z - 0.12), (0, z - 0.3)], colors + [C["soot"]] * 2
    out.append(lathe(row, c, 9, colors))
    for ob in out:
        for q in ob.data.vertices:
            q.co *= size
    lean = rng.uniform(-0.05, 0.05)
    o.warp(out, lambda q: V((q.x * 1.05 + lean * q.z, q.y * 0.96, q.z)))
    return mat(STONE, put(out, p, yaw=rng.uniform(0, 360)))


def sack(p, r, h, rng, color, yaw=0.0, pitch=0.0, roll=0.0, sag=0.25):
    """Full sack: the belly sits low and spreads, folds run to the tied neck."""
    n, rows = 9, ((0.72, 0.0), (1.02, 0.12), (1.05, 0.34), (0.9, 0.6), (0.62, 0.79), (0.24, 0.87), (0.2, 0.91), (0.44, 1.05), (0.1, 0.98))
    verts, paints, faces = [], [], []
    shift = rng.uniform(0, 9)
    for i, (q, z) in enumerate(rows):
        for j in range(n):
            a = j / n * TAU
            fold = 1 + (0.04 + 0.13 * (i > 3)) * math.cos(a * 4 + shift) + 0.1 * noise.noise(V((math.cos(a), math.sin(a), z * 2 + shift)))
            verts.append((math.cos(a) * q * r * fold * 1.12, math.sin(a) * q * r * fold * 0.88, z * h - sag * 0.2 * math.cos(a + shift) * z))
            paints.append(C["rope"] if i in (5, 6) else mix(color, C["earth"], 0.35 if i < 2 else 0.18 * max(math.cos(a * 4 + shift), 0)))
    for i in range(len(rows) - 1):
        faces += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    faces += [tuple(range(n))[::-1], tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return mat(FABRIC, put(make(verts, faces, color, paints, name="Sack"), p, yaw, pitch, roll))[0]


def tub(outline, z0, z1, wall, floor, color, rng, notch=None):
    """Trough hewn from one block: outline [(x, y)], `notch` (point, reach, depth) lowers the rim."""
    n = len(outline)
    mid = V((sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n))
    def ring(by, z, jig, cut=True):
        out = []
        for x, y in outline:
            d = V((x, y)) - mid
            d = d * max(1 - by / d.length, 0.05) + mid
            low = 0
            if notch and cut:
                near = (V((x, y)) - V(notch[0])).length
                low = notch[2] * max(1 - near / notch[1], 0) ** 0.5
            out.append((d.x + rng.uniform(-jig, jig), d.y + rng.uniform(-jig, jig), z - low + rng.uniform(-jig, jig) * 0.6))
        return out
    rows = [(ring(-0.08, z0, 0.05, False), 0.5), (ring(-0.03, (z0 + z1) * 0.6, 0.05, False), 0.15), (ring(0.03, z1 - 0.1, 0.03), 0.0), (ring(0.13, z1, 0.02), -0.3), (ring(wall * 0.85, z1, 0.02), -0.25), (ring(wall, z1 - 0.14, 0.02), 0.3), (ring(wall * 1.15, floor, 0.02, False), 0.7)]
    verts, paints, faces = [], [], []
    for row, dark in rows:
        verts += row
        paints += [mix(color, C["rock_dark"], dark) if dark >= 0 else mix(color, C["rock_light"], -dark) for _ in row]
    for i in range(len(rows) - 1):
        faces += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    faces += [tuple(range(n))[::-1], tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return mat(STONE, make(verts, faces, color, paints, name="Tub"))[0]


def sheet(points, color, material=METAL):
    """Flat patch looking up (water, sawdust, trodden soil)."""
    return mat(material, make(points, [tuple(range(len(points)))], color, face_out=(0, 0, 1), name="Sheet"))[0]


def wet(objects, where, green=0.35):
    """`where(p)` 0..1: soaked wood and stone is dark, with algae at the rim of the wet."""
    def g(p, c):
        t = min(max(where(p) + 0.25 * noise.noise(p * 1.6), 0), 1)
        c = mix(c, mix(C["moss"], C["rock_dark"], 0.35), green * max(1 - abs(t - 0.45) / 0.4, 0))
        return mix(c, tuple(q * 0.42 for q in mix(c, C["teal_deep"], 0.25)), t)
    return recolor(objects, g)


def bucket(p, r, h, rng, yaw=0.0, full=True, sides=10):
    """Stave pail, two withy hoops, rope handle that lies to one side."""
    shape = [(r * 0.8, 0), (r * 0.9, h * 0.4), (r, h), (r * 0.86, h), (r * 0.8, h * 0.72), (0, h * 0.72)]
    pail = lathe(shape, OLD, sides, [C["bark_dark"], C["bark"], OLD, worn(OLD), WATER if full else SHADOW, WATER if full else SHADOW])
    recolor(pail, lambda q, c: mix(c, C["bark_dark"], 0.3 * (int(math.atan2(q.y, q.x) / TAU * sides + 20.5) % 2)) if math.hypot(q.x, q.y) > r * 0.5 else c)
    out = [pail] + [lathe([(r * q - 0.01, h * z - 0.07), (r * q + 0.05, h * z), (r * q, h * z + 0.07)], C["bark_dark"], sides) for z, q in ((0.24, 0.87), (0.78, 0.97))]
    out += [box((s * r * 0.97, 0, h * 1.08), (0.12, 0.34, 0.4), C["bark"], bevel=0) for s in (-1, 1)]
    out.append(k.tube([(-r, 0, h * 1.12, 0.055), (-r * 0.7, -r * 0.55, h * 1.26, 0.055), (0, -r * 0.95, h * 1.2, 0.07), (r * 0.7, -r * 0.55, h * 1.26, 0.055), (r, 0, h * 1.12, 0.055)], C["rope"], sides=4, steps=2))
    return mat(WOOD, put(out, p, yaw=yaw))


def pole_roof(rows, rng, n, wide, tones, thick=0.1, lap=0.16, skip=()):
    """Slabs of bark in courses, every second one turned over like a gutter. rows: ((left low, right low), (left high, right high))."""
    out = []
    for row, ((a, b), (c, d)) in enumerate(rows):
        a, b, c, d = V(a), V(b), V(c), V(d)
        for i in range(n):
            if (row, i) in skip:
                continue
            t = (i + 0.5) / n
            low, high = a.lerp(b, t), c.lerp(d, t)
            way = (high - low).normalized()
            low = low - way * rng.uniform(-0.08, 0.3)
            side = (b - a).normalized()
            up = side.cross(way).normalized()
            up = -up if up.z < 0 else up
            over = i % 2
            w = (b - a).length / n * wide * rng.uniform(0.92, 1.1) * (1.12 if over else 1)
            bow = (0.16 if over else -0.1) * w
            twist, tone = rng.uniform(-0.06, 0.06), tint(tones[rng.randrange(len(tones))], rng, 0.1)
            grid = []
            for q in range(5):
                u = q / 4 * 2 - 1
                ragged = rng.uniform(0, 0.16)
                line = []
                for h in range(3):
                    p = low.lerp(high, h / 2)
                    line.append(p + side * u * w / 2 * (1 - 0.06 * h) + side * twist * h + up * (bow * (1 - u * u) + lap * over + 0.03 * math.sin(h * 2 + i)) - way * (ragged if h == 0 else 0))
                grid.append(line)
            inner = mix(C["bark"], C["canvas"], 0.25)
            out.append(cloth(grid, thick, tone, lambda e, h, tone=tone: mix(mix(tone, C["bark_dark"], 0.32 * h), inner, 0.25 if e in (0, 1) else 0)))
    return out


def banded(grid, thick, tones):
    """Cloth woven in bands with hard borders: `tones` [(last column, colour)]. The border column stands twice, a hair apart."""
    rows, paints = [], []
    for n, row in enumerate(grid):
        line, start = [], 0
        for end, color in tones:
            part = [V(p) for p in row[start : end + 1]]
            part[0] = part[0].lerp(part[1], 0.02) if start else part[0]
            line += part
            if n == 0:
                paints += [mix(color, C["earth"], 0.1 + 0.08 * math.sin(q * 7 + end)) for q in range(len(part))]
            start = end
        rows.append(line)
    last = len(paints) - 1
    return [cloth(rows, thick, paints[0], lambda t, q: mix(paints[round(q * last)], C["earth"], 0.07 + 0.07 * math.sin(t * 9)))]


def wicker(p, r, h, rng, n=11, rows=6, flare=1.18, tone=None, oval=1.0):
    """Woven basket: stakes, withies that pass before and behind them, wound rim. Open, dark inside."""
    tone = tone or mix(OLD, C["canvas"], 0.2)
    out = [lathe([(r * 0.95, 0.02), (r * flare * 0.95, h), (r * flare * 0.88, h), (r * 0.85, h * 0.3), (0, h * 0.28)], C["bark_dark"], n, [C["bark_dark"], C["bark_dark"], C["bark_dark"], SHADOW, SHADOW])]
    for j in range(rows):
        q = (j + 0.5) / rows
        path = []
        for i in range(2 * n + 1):
            a = i / (2 * n) * TAU
            side = (1 if (i // 2 + j) % 2 else -1) if i % 2 == 0 else 0
            rad = r * (1 + (flare - 1) * q) + 0.035 * side
            path.append((math.cos(a) * rad, math.sin(a) * rad, h * q + 0.02 * math.sin(a * 2 + j), h / rows * 0.56))
        out.append(k.tube(path, tint(tone, rng, 0.17), sides=3, steps=1))
    out.append(k.tube([(math.cos(i / n * TAU) * r * flare, math.sin(i / n * TAU) * r * flare, h + 0.03 * math.sin(i * 2.4), 0.085) for i in range(n + 1)], C["bark"], sides=4, steps=1))
    o.warp(out, lambda q: V((q.x, q.y * oval, q.z)))
    return mat(WOOD, put(out, p, yaw=rng.uniform(0, 90)))


def mallet(p, yaw, pitch=0.0, head=None, long=1.3, size=1.0):
    return put([rod((0, 0, 0), (0, 0, long), 0.065 * size, PALE, 5), box((0, 0, long), (0.62 * size, 0.34 * size, 0.34 * size), head or C["bark"], bevel=0.05)], p, yaw=yaw, pitch=pitch)


# ---------------------------------------------------------------- 1 the village pump

def village_pump():
    """Well head of field stones under a board lid, an old cast pump the researchers gave, a lever the residents carved for it.
    Water falls into the can on two bars, what spills runs through the trough and out of its notch into the runnel."""
    rng = random.Random(601)
    wood, metal, rocks = [], [], []
    well, pump, spout = V((-1.75, 0.55, 0)), V((-1.15, 0.55, 0)), V((0.95, 0.5, 2.62))
    for row, (z, r, n, high) in enumerate(((-0.1, 1.28, 9, 1.1), (0.78, 1.2, 9, 0.72))):
        for i in range(n):
            a = 360 * (i + 0.5 * row) / n + rng.uniform(-3, 3)
            p = well + at(a, r, z)
            rocks.append(stone(p, (0.72, TAU * r / n * 1.02, high * rng.uniform(0.95, 1.06)), rng, turn=(rng.uniform(-3, 3), rng.uniform(-4, 4), a), crook=0.1, amount=0.16))
    for i in range(5):  # lid, one board is new
        x = -1.28 + i * 0.64
        half = math.sqrt(max(1.62**2 - x * x, 0.4))
        wood.append(board(well + V((x, -half, 1.22)), well + V((x, half, 1.22)), 0.6, 0.2, rng, PALE if i == 1 else None, roll=rng.uniform(-2, 2)))
    cast = mix(C["teal_deep"], C["teal"], 0.35)
    rim = mix(cast, C["steel"], 0.45)
    body = [(0.66, 1.3), (0.66, 1.44), (0.4, 1.5), (0.33, 1.62), (0.3, 2.5), (0.44, 2.56), (0.44, 2.72), (0.34, 2.78), (0.36, 3.45), (0.5, 3.52), (0.5, 3.68), (0.3, 3.8), (0.1, 3.84)]
    metal += put([lathe(body, cast, 10, [rim, rim, cast, cast, cast, rim, rim, cast, cast, rim, rim, cast, cast])], pump)
    metal += put(o.bolts([at(a, 0.55, 1.44) for a in (30, 120, 210, 300)], UP, 0.08), pump)
    metal.append(k.tube([(pump.x + 0.2, 0.55, 3.1, 0.2), (pump.x + 0.9, 0.54, 3.2, 0.18), (spout.x - 0.35, 0.51, 3.22, 0.17), (spout.x, 0.5, 3.02, 0.18), (spout.x + 0.02, 0.5, 2.66, 0.2)], cast, sides=8, steps=3))
    metal.append(lathe([(0.2, 2.62), (0.25, 2.66), (0.25, 2.78), (0.2, 2.82)], rim, 8))
    put(metal[-1:], (spout.x + 0.02, 0.5, 0))
    # lever: fulcrum arm on the body, rod, curved wood worn light at the grip
    metal += [beam(pump + V((-0.35, s * 0.17, 3.55)), pump + V((-0.55, s * 0.17, 4.3)), 0.09, rim, depth=0.26, bevel=0) for s in (-1, 1)]
    metal += [rod(pump + V((0, 0, 3.8)), pump + V((0, 0, 4.38)), 0.07, C["steel"], 6), rod(pump + V((-0.55, -0.28, 4.2)), pump + V((-0.55, 0.28, 4.2)), 0.07, C["steel"], 6), rod(pump + V((0, -0.2, 4.35)), pump + V((0, 0.2, 4.35)), 0.06, C["steel"], 5)]
    lever = limb([(-0.95, 0.55, 4.46, 0.12), (-1.65, 0.55, 4.24, 0.17), (-2.6, 0.5, 3.95, 0.14), (-3.3, 0.42, 3.4, 0.12), (-3.68, 0.36, 2.7, 0.15), (-3.72, 0.34, 2.42, 0.13)], sides=7, steps=3, depth=0.09)
    recolor(lever, lambda p, c: mix(C["bark"], mix(PALE, C["rust"], 0.25), min(max((-2.7 - p.x) * 1.4, 0), 1)))
    wood.append(lever)
    wood.append(wrap((-1.95, 0.53, 4.16), 0.14, rng, 3, 0.05, (-1, 0, -0.32)))
    # trough with the two bars
    shape = [(-0.1, -0.45), (0.9, -0.62), (1.9, -0.6), (2.5, -0.62), (2.95, -0.5), (3.18, 0.2), (3.12, 1.1), (2.6, 1.52), (1.4, 1.6), (0.3, 1.55), (-0.12, 1.2)]
    trough = tub(shape, -0.8, 1.22, 0.34, 0.45, C["rock"], rng, notch=((2.5, -0.62), 0.55, 0.36))
    rocks.append(trough)
    surface = []
    for x, y in shape:
        d = V((x, y)) - V((1.5, 0.5))
        d *= 1 - 0.34 / d.length
        surface.append((1.5 + d.x, 0.5 + d.y, 0.86))
    metal.append(sheet(surface, WATER))
    metal += [rod((spout.x + s * 0.26, -0.5, 1.27), (spout.x + s * 0.24, 1.55, 1.27), 0.06, C["rust"], 5) for s in (-1, 1)]
    # the can of a researcher stands below the spout
    can = lathe([(0.42, 0), (0.46, 0.05), (0.46, 0.46), (0.462, 0.465), (0.462, 0.66), (0.46, 0.665), (0.44, 0.72), (0.27, 0.9), (0.27, 1.02), (0.33, 1.08), (0.25, 1.06), (0.22, 0.9), (0, 0.84)], C["metal"], 10, [C["steel"], worn(C["metal"]), C["metal"], C["paint"], C["paint"], C["metal"], C["metal"], C["metal"], C["metal"], worn(C["metal"]), C["steel"], WATER, WATER])
    can = [can] + [k.tube([(s * 0.27, 0, 0.98, 0.045), (s * 0.5, 0, 0.94, 0.045), (s * 0.46, 0, 0.62, 0.045)], C["steel"], sides=4, steps=2) for s in (-1, 1)]
    metal += put(can, (spout.x, 0.5, 1.33), yaw=35)
    # the pail of a resident waits on the step
    step = [stone((0.15, -1.75, 0.0), (1.5, 1.15, 0.7), rng, mix(C["rock"], C["rock_light"], 0.2), (2, -1, 12)), stone((-1.5, -1.75, -0.08), (1.7, 1.25, 0.66), rng, turn=(0, 1, -7)), stone((-2.98, -1.3, -0.1), (1.3, 1.2, 0.66), rng, turn=(1, 0, 20))]
    rocks += step
    wood += bucket((0.2, -1.8, 0.33), 0.5, 0.95, rng, 25)
    # carrying yoke leans on the well
    yoke = limb([(-2.72, -1.42, 0.2, 0.09), (-2.6, -1.16, 1.0, 0.13), (-2.47, -0.93, 1.75, 0.15), (-2.33, -0.72, 2.5, 0.12), (-2.28, -0.56, 3.15, 0.08)], sides=6, steps=2, depth=0.08, color=mix(OLD, C["canvas"], 0.25))
    wood += [yoke, hang((-2.3, -0.6, 3.05), (-2.16, -0.95, 1.9), 0.0, 0.035, C["rope"], 3, 2), hang((-2.71, -1.4, 0.3), (-2.45, -1.6, 0.35), 0.1, 0.035, C["rope"], 3, 3)]
    # runnel: two rows of stones, dark water between, leaves the place at the corner
    line = [V((2.45, -0.72, 0)), V((2.48, -1.2, 0)), V((2.6, -1.68, 0)), V((2.88, -2.08, 0)), V((3.24, -2.24, 0))]
    left, right = [], []
    for i, p in enumerate(line):
        way = (line[min(i + 1, 4)] - line[max(i - 1, 0)]).normalized()
        side = V((-way.y, way.x, 0))
        left.append(p + side * 0.34 + UP * 0.05)
        right.append(p - side * 0.34 + UP * 0.05)
        for s in (-1, 1):
            q = p + side * s * 0.49 - UP * 0.15 + way * (rng.uniform(-0.08, 0.08) - 0.1 * (i == 4))
            if i:
                rocks.append(stone(q, (0.74 - 0.12 * (i == 4), 0.42, 0.78 + 0.1 * (s > 0)), rng, turn=(rng.uniform(-5, 5), rng.uniform(-5, 5), math.degrees(math.atan2(way.y, way.x))), crook=0.16))
    metal.append(mat(METAL, make(left + right, [(i, i + 1, i + 6, i + 5) for i in range(4)], WATER, face_out=(0, 0, 1)))[0])
    lip = [(2.28, -0.3, 0.87), (2.66, -0.32, 0.87), (2.68, -0.74, 0.84), (2.3, -0.74, 0.84), (2.34, -0.84, 0.05), (2.66, -0.84, 0.05)]
    metal.append(mat(METAL, make(lip, [(0, 1, 2, 3), (3, 2, 5, 4)], mix(WATER, C["teal"], 0.3), face_out=(0, -1, 0.5)))[0])
    spill = lambda p: max(1.15 - (V((p.x, p.y)) - V((1.0, 0.1))).length * 0.5, 1.0 - min((V((p.x, p.y)) - V((q.x, q.y))).length for q in line) * 1.1)
    wet(rocks, lambda p: spill(p) - 0.15 * (p.z > 1.2))
    wet(wood[:5], lambda p: 0.55 - (V((p.x, p.y)) - V((pump.x + 0.6, 0.5))).length * 0.5, 0.2)
    recolor(rocks, lambda p, c: mix(c, C["moss"], 0.6 * min(max(noise.noise(p * 0.9 + V((4, 0, 0))) * 2.2 - p.z * 0.3, 0), 1)))
    ANCHORS["village_pump"] = {"anchors": {"spout": anchor(spout), "pump": anchor((-3.3, -1.3, 0), (0.5, 1, 0)), "fetch": anchor((0.9, -2.4, 0), (0, 1, 0)), "water": anchor((1.5, 0.5, 0.86)), "runnel": anchor(line[-1] + UP * 0.1, (0.8, -0.6, 0))},
                               "colliders": [collider(well + UP * 0.66, (3.0, 3.0, 1.32)), collider(pump + UP * 2.6, (0.9, 0.9, 2.6)), collider((1.5, 0.5, 0.62), (3.3, 2.2, 1.24)), collider((0.15, -1.8, 0.65), (1.1, 1.1, 1.3))]}
    return o.done(mat(WOOD, wood) + mat(METAL, metal) + rocks, reach=1.1, ground=0.03, shade=0.55)


# ---------------------------------------------------------------- 2 the cook place

def oven(rng):
    """Clay, built up by hand: shoulders wider at the back, a thick lip round the mouth, the pipe grew crooked with every repair."""
    c, pale = CLAY, mix(CLAY, C["canvas"], 0.3)
    parts = [k.blob((0, 0.15, 2.5), (4.3, 4.0, 3.0), c, lumps=0.16, scale=1.3, detail=3, seed=3), k.blob((0.25, 0.9, 3.15), (2.7, 2.3, 2.0), c, lumps=0.2, detail=3, seed=5), k.blob((0, 0.1, 1.75), (4.6, 4.3, 1.5), c, lumps=0.1, detail=3, seed=8)]
    parts += [k.blob((0, -1.15, 2.2), (2.9, 1.9, 2.5), c, lumps=0.05, detail=3, seed=2), k.tube([(0.3, 1.0, 3.6, 0.75), (0.5, 1.05, 4.6, 0.5), (0.2, 1.0, 5.4, 0.44), (0.42, 1.1, 6.3, 0.4), (0.38, 1.1, 6.9, 0.46)], c, sides=9, steps=3)]
    ob = k.fuse(parts, voxel=0.13, triangles=1040, smooth=2, blend=0.3)
    f.carve(ob, (0, -1.4, 2.1), (1.7, 3.2, 2.1))
    f.carve(ob, (0.38, 1.1, 7.1), (0.56, 0.56, 1.0))
    def paint(p, old):
        c_ = c
        c_ = mix(c_, C["earth"], 0.35 * min(max(noise.noise(p * 0.8) * 2, 0), 1))
        if abs(p.x) < 0.95 and p.y > -1.7 and p.y < 0.2 and 1.2 < p.z < 3.25 and p.y < -0.05 - 0 * p.x and (p.x / 0.9) ** 2 + ((p.z - 2.2) / 1.02) ** 2 < 1.05:
            return C["soot"]
        soot = max(1 - abs(p.x) / (0.9 + 0.3 * (p.z - 3)), 0) * max(1 - abs(p.z - 3.5) / 1.1, 0) * (p.y < 0) + min(max((p.z - 6.1) / 0.9, 0), 1)
        return mix(c_, C["soot"], min(soot * 1.2, 0.8))
    recolor(ob, paint)
    frame = []
    for i in range(8):  # mouth of wedge stones, the keystone is too big and sits askew
        a = math.pi * (-0.02 + 1.04 * (i + 0.5) / 8)
        big = 1.25 if i == 4 else 1
        frame.append(stone((math.cos(a) * 0.98, -1.92, 2.02 + math.sin(a) * 1.02), (0.5 * big, 0.62, 0.43), rng, mix(C["rock"], C["rock_light"], rng.uniform(0, 0.5)), (0, -math.degrees(a) + (6 if i == 4 else 0), 0), 0.09))
    recolor(frame, lambda p, c_: mix(c_, C["soot"], 0.65 * max(1 - V((p.x, 0, p.z - 2.05)).length / 1.25, 0) + 0.45 * max(p.z - 2.9, 0) * max(1 - abs(p.x), 0)))
    return mat(STONE, [ob] + frame)


def cook_place():
    """Evening meal of the village: bake oven with its wood, one long table, everybody brought a seat, a woven mat on two posts for the sun."""
    rng = random.Random(602)
    wood, rocks, glow = [], [], []
    spot_ = V((-4.75, 2.9, 0))
    turn = 24
    rocks += put(oven(rng), spot_, yaw=turn)
    under = []
    for row, (z, high) in enumerate(((-0.1, 1.15), (0.9, 0.85))):
        for i in range(11):
            a = 360 * (i + 0.5 * row) / 11 + rng.uniform(-4, 4)
            size, pose = (0.75, 1.15, high), (rng.uniform(-3, 3), rng.uniform(-3, 3), a)
            if abs((a - 250 + 180) % 360 - 180) < 95:
                under.append(stone(at(a, 2.06, z) + V((0, 0.1, 0)), size, rng, turn=pose, crook=0.1, amount=0.16))
            else:  # the back is plain
                under.append(mat(STONE, box(at(a, 2.06, z) + V((0, 0.1, 0)), size, tint(mix(C["rock"], C["rock_dark"], rng.uniform(0.1, 0.55)), rng, 0.16), pose, bevel=0, crook=0.1, seed=i))[0])
    under.append(stone((0, -2.05, 1.38), (2.7, 1.1, 0.32), rng, mix(C["rock"], C["rock_dark"], 0.5), (0, 1, 0), 0.06))  # hearth slab
    rocks += put(under, spot_, yaw=turn)
    embers = make([(-0.62, -1.35, 1.63), (0.6, -1.3, 1.63), (0.66, -0.3, 1.85), (-0.64, -0.3, 1.85), (0.5, -0.05, 2.5), (-0.5, -0.05, 2.45), (0.05, 0.0, 2.85)], [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6)], C["lamp"], [mix(C["paint"], C["rust"], 0.4)] * 2 + [C["lamp"]] * 2 + [mix(C["paint"], C["rust"], 0.3)] * 2 + [C["rust"]], face_out=(0, -1, 0.5))
    glow += mat(GLOW, put(embers, spot_, yaw=turn))
    logs = [limb([(x, -1.25, 1.72, 0.13), (x * 0.5 + 0.1, -0.2, 1.9, 0.12)], sides=5, steps=1, seed=i, color=C["soot"]) for i, x in enumerate((-0.4, 0.05, 0.42))]
    wood += put(logs, spot_, yaw=turn)
    # lid of the oven and the bread peel lean at it
    door = V((-6.35, 0.3, 0))
    wood += put([box((-0.5 + 0.5 * i, 0, 0.95), (0.48, 0.15, 1.75 - 0.08 * (i % 2)), tint(OLD, rng, 0.14), bevel=0, crook=0.04, seed=i) for i in range(3)] + [box((0, -0.14, 0.95), (0.9, 0.14, 0.2), C["bark_dark"], bevel=0)], door, yaw=-38, pitch=-17)
    peel = [rod((0, 0, 1.3), (0.06, 0, 5.1), 0.075, PALE, 5), box((0, 0, 0.75), (0.85, 0.09, 1.25), mix(PALE, C["soot"], 0.25), bevel=0)]
    wood += put(peel, (-2.35, 1.35, 0), yaw=50, pitch=-18)
    # wood pile between two stakes: split pieces with pale cuts
    for i, x in enumerate((-2.15, 1.35)):
        wood.append(limb([(x, 5.1, -0.7, 0.16), (x + 0.1 * (1 - 2 * i), 5.1, 2.5 - 0.3 * i, 0.12)], sides=6, steps=1, seed=i))
    for row, n in enumerate((8, 7, 7, 4)):
        for i in range(n):
            x = -1.8 + (i + 0.5 * (row % 2)) * 0.43 + rng.uniform(-0.04, 0.04)
            z = 0.2 + row * 0.39
            cut = at(rng.uniform(0, 360), 0.2)
            long = rng.uniform(0.72, 0.9)
            tri = [(math.cos(q) * 0.25, math.sin(q) * 0.25) for q in (rng.uniform(0, 2) + e for e in (0, 1.5, 2.9, 4.5))]
            verts = [(x + a, 5.05 - long, z + b) for a, b in tri] + [(x + a, 5.05 + long, z + b) for a, b in tri]
            fresh = tint(mix(PALE, C["rust"], 0.12), rng, 0.12)
            bark = tint(C["bark"], rng, 0.2)
            wood.append(make(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], bark, [fresh] * 3 + [bark] + [fresh] * 3 + [bark]))
    # table: three split planks on two trestles
    top = 2.2
    t0 = len(wood)
    for i, y in enumerate((-0.72, 0.0, 0.72)):
        wood.append(board((-3.75 + 0.15 * i, y, top - 0.13), (3.8 - 0.12 * i * (i - 1), y + 0.03, top - 0.13), 0.7, 0.26, rng, (OLD, mix(OLD, C["canvas"], 0.25), OLD)[i], sag=0.05))
    for x in (-2.6, 2.6):
        wood += [limb([(x - 0.05, s * 0.95, -0.6, 0.2), (x, s * 0.72, 1.0, 0.16), (x + 0.05, s * 0.45, top - 0.3, 0.15)], sides=6, steps=2, seed=s + x) for s in (-1, 1)]
        wood += [beam((x, -1.0, top - 0.36), (x, 1.0, top - 0.36), 0.24, C["bark"], bevel=0, crook=0.05), beam((x, -0.75, 0.75), (x, 0.75, 0.75), 0.16, C["bark"], bevel=0)]
    wood.append(limb([(-2.6, 0, 0.78, 0.1), (0, 0.04, 0.84, 0.12), (2.6, 0, 0.78, 0.1)], sides=5, steps=1))
    # what stands on it
    dish = [vessel((x, y, top), s, "bowl", rng, c, lid=False) for x, y, s, c in ((-2.9, -0.62, 0.95, None), (-1.2, -0.68, 0.85, mix(C["metal"], C["teal"], 0.3)), (1.55, -0.6, 1.0, None), (2.3, 0.62, 0.9, None), (-1.9, 0.62, 0.95, mix(CLAY, C["rock_dark"], 0.5)))]
    pot = lathe([(0.5, 0.1), (0.74, 0.3), (0.82, 0.7), (0.66, 1.06), (0.74, 1.14), (0.6, 1.1), (0.56, 0.9), (0, 0.88)], C["soot"], 11, [C["soot"], C["soot"], mix(C["soot"], CLAY, 0.45), mix(CLAY, C["soot"], 0.3), worn(CLAY), CLAY, mix(C["rust"], C["olive"], 0.35), mix(C["rust"], C["dry"], 0.3)])
    pot = [pot] + [k.tube([(s * 0.7, -0.22, 0.85, 0.07), (s * 1.02, 0, 0.92, 0.08), (s * 0.7, 0.22, 0.85, 0.07)], CLAY, sides=5, steps=2) for s in (-1, 1)]
    dish += mat(STONE, put(pot, (0.35, 0.1, top), yaw=20))
    dish += [vessel((3.1, -0.35, top), 0.75, "flask", rng, lid=False)]
    wood += [lathe([(0.95, top), (1.0, top + 0.08), (0.9, top + 0.12), (0, top + 0.12)], C["bark_dark"], 9)]
    put(wood[-1:], (0.35, 0.1, 0))
    wood += [rod((0.5, 0.0, top + 0.8), (1.05, -0.35, top + 1.75), 0.05, PALE, 5)]
    wood += put([box((0, 0, 0.06), (1.25, 0.8, 0.12), PALE, bevel=0), lathe([(0.3, 0.1), (0.4, 0.22), (0.32, 0.42), (0.1, 0.5), (0, 0.5)], mix(C["rust"], C["canvas"], 0.35), 8, [mix(C["rust"], C["bark_dark"], 0.3), mix(C["rust"], C["canvas"], 0.3), mix(C["rust"], C["canvas"], 0.45), mix(C["canvas"], C["rust"], 0.25), C["canvas"]]), box((0.45, -0.1, 0.16), (0.12, 0.6, 0.1), C["steel"], (0, 0, 20), bevel=0)], (-0.75, 0.35, top), yaw=14)
    rocks += flat(dish)
    # six seats, none like the other
    seats = {}
    seats["stump"] = [limb([(0, 0, -0.5, 0.85), (0, 0, 0.25, 0.64), (0.03, 0, 1.25, 0.6)], sides=11, steps=2, lobes=5, depth=0.14)]
    cut = [(math.cos(q / 11 * TAU) * 0.53 + 0.03, math.sin(q / 11 * TAU) * 0.5) for q in range(11)]
    for big, tone in ((1, 0.3), (0.62, 0.5), (0.55, 0.22)):  # sawn face with its rings
        seats["stump"].append(make([(x * big, y * big, 1.262 + 0.006 * (1 - big) * 5) for x, y in cut], [tuple(range(11))], mix(PALE, C["bark"], tone), face_out=(0, 0, 1)))
    seats["three"] = [o.slab([(math.cos(q / 9 * TAU) * (0.68 + 0.06 * math.sin(q * 2.1)), math.sin(q / 9 * TAU) * 0.62) for q in range(9)], 1.12, 0.2, mix(OLD, C["canvas"], 0.2), 0.05, 0.16)] + [rod(at(a, 0.68, -0.25), at(a, 0.4, 1.15), 0.1, C["bark"], 5, 0.085) for a in (20, 140, 260)]
    seats["three"].append(make([(math.cos(q / 9 * TAU) * 0.66, math.sin(q / 9 * TAU) * 0.6, 1.12) for q in range(9)], [tuple(range(9))], C["bark_dark"], face_out=(0, 0, -1)))
    fold = []
    for s in (-1, 1):
        fold += [rod((-0.62, s * 0.5, -0.1), (0.62, s * 0.5, 1.25), 0.07, C["metal"], 5), rod((0.62, s * 0.44, -0.1), (-0.62, s * 0.44, 1.25), 0.07, C["metal"], 5)]
    fold += [cloth([[(-0.66 + 1.32 * i / 4, -0.58 + 0.58 * j, 1.28 - 0.22 * math.sin(math.pi * i / 4)) for j in range(3)] for i in range(5)], 0.07, mix(C["paint"], C["canvas"], 0.25))]
    seats["folding"] = fold
    seats["woven"] = wicker((0, 0, -0.08), 0.64, 1.22, rng, 8, 4, 1.0, mix(OLD, C["canvas"], 0.3)) + [lathe([(0.66, 1.1), (0.62, 1.2), (0.3, 1.14), (0, 1.12)], C["canvas"], 9, [C["bark"], mix(OLD, C["canvas"], 0.5), mix(OLD, C["canvas"], 0.25), C["bark"]])]
    crate = [box((0, 0, z), (1.45, 1.1, 0.34), tint(C["wood"], rng, 0.14), (0, rng.uniform(-1, 1), 0), bevel=0, crook=0.04, seed=i) for i, z in enumerate((0.1, 0.52, 0.94))] + [box((sx * 0.68, sy * 0.52, 0.55), (0.16, 0.16, 1.16), C["bark_dark"], bevel=0) for sx in (-1, 1) for sy in (-1, 1)] + [box((-0.3, 0.0, 1.2), (0.72, 1.16, 0.12), C["wood"], bevel=0), box((0.4, 0.02, 1.2), (0.62, 1.2, 0.12), OLD, (0, 0, 2), bevel=0)]
    seats["crate"] = crate
    half = f.limb([(-0.98, 0, 1.12, 0.36), (0, 0.06, 1.05, 0.4), (0.98, 0, 1.14, 0.36)], sides=10, steps=2, lobes=3, depth=0.06)
    for q in half.data.vertices:
        q.co.z = min(q.co.z, 1.2)
    recolor(half, lambda p, c: mix(PALE, OLD, 0.4) if p.z > 1.17 else c)
    seats["halflog"] = [half] + [rod((x * 0.95, y, -0.25), (x * 0.68, y * 0.4, 1.0), 0.1, C["bark"], 5) for x in (-1, 1) for y in (-0.36, 0.36)]
    for name, x, y, a in (("stump", -2.85, -1.95, 0), ("three", -0.9, -2.0, 30), ("folding", 2.1, -2.75, 96), ("crate", 2.75, 1.95, 8), ("halflog", -1.75, 2.05, -4), ("woven", 0.65, 2.7, 0)):
        wood += put(seats[name], (x, y, 0), yaw=a)
    # posts with yards, the mat is laced over the ridge and hangs to both sides
    ridge = {}
    for s, x in ((-1, -4.55), (1, 4.3)):
        high = 7.5 - 0.35 * (s > 0)
        wood.append(limb([(x + 0.1 * s, 0.1, -0.9, 0.3), (x + 0.28 * s, 0.05, 2.6, 0.26), (x + 0.02 * s, 0.0, 5.2, 0.22), (x - 0.05 * s, 0.02, high + 0.45, 0.16)], sides=8, steps=3, lobes=3, depth=0.16, seed=s + 4))
        ridge[s] = V((x - 0.1 * s, 0, high))
        for q in (-1, 1):
            wood.append(limb([(*(ridge[s] + V((0, 0, -0.06))), 0.13), (*(ridge[s] + V((0.04, q * 1.4, -0.34))), 0.12), (*(ridge[s] + V((0.0, q * 2.75, -0.95))), 0.09)], sides=6, steps=2, lobes=2, seed=q + s))
            wood.append(rod(ridge[s] + V((0, q * 0.05, -1.75)), ridge[s] + V((0.02, q * 1.55, -0.45)), 0.08, C["bark"], 5))
        wood.append(wrap(ridge[s] + V((0.06 * s, 0, -0.08)), 0.2, rng, 3, 0.09))
        rocks += [stone((x + 0.1 * s + math.cos(j * 2.1 + s) * 0.52, 0.1 + math.sin(j * 2.1 + s) * 0.52, 0.02), (0.85, 0.65, 0.62), rng) for j in range(3)]
    wood.append(hang(ridge[-1], ridge[1], 0.28, 0.07, C["rope"], 4, 6))
    grid, n, m = [], 9, 8
    for i in range(n + 1):
        u = i / n
        row = []
        for j in range(m + 1):
            w = (j / m - 0.5) * 2
            base = ridge[-1].lerp(ridge[1], 0.045 + 0.91 * u)
            sag = math.sin(math.pi * u)
            row.append(base + V((0.16 * math.sin(w * 3), w * 2.62 * (1 - 0.1 * sag * abs(w) ** 3), 0.1 - 0.85 * abs(w) ** 1.25 - sag * (0.28 + 0.32 * (1 - abs(abs(w) - 0.55))) + 0.05 * math.sin(u * 11 + w * 5))))
        grid.append(row)
    reed = mix(C["canvas"], C["dry"], 0.25)
    worn_ = (reed, mix(reed, C["bark"], 0.28), mix(reed, C["rock_light"], 0.25), mix(reed, C["bark"], 0.12), mix(C["teal_deep"], C["bark"], 0.3), mix(reed, C["bark"], 0.2))
    for i in range(n):  # mats as wide as the loom, sewn side by side, every second one laps over
        part = [[p + UP * 0.035 * (i % 2) for p in row] for row in grid[i : i + 2]]
        tone = worn_[(0, 1, 3, 4, 0, 5, 2, 3, 1)[i]]
        wood.append(cloth(part, 0.07, tone, lambda t, s, tone=tone: mix(tone, C["bark_dark"], 0.32 if s in (0, 1) else 0.06 * (round(s * m) % 2))))
    for j in (0, m):  # hem
        wood.append(k.tube([(*row[j], 0.07) for row in grid], C["bark"], sides=4, steps=1))
    for s, i in ((-1, 0), (1, n)):  # lacing to the yards
        for j in range(0, m + 1, 2):
            w = (j / m - 0.5) * 2
            p = ridge[s] + V((0, w * 2.7, -0.95 * abs(w) ** 1.25))
            wood.append(rod(grid[i][j], p, 0.045, C["rope"], 3))
    shade = lambda p: p
    lamp_at = ridge[-1].lerp(ridge[1], 0.52) - UP * 0.2
    lamp = v.lantern(lamp_at, rng, 0.78, 0.7)
    for ob in lamp:
        if ob["mat"] != GLOW:
            ob["mat"] = WOOD
    table = wood[t0:] + flat(dish) + rocks[-6:]
    place = lambda items: [ob.data.transform(Matrix.Translation((2.1, -1.5, 0)) @ Matrix.Rotation(math.radians(-5), 4, "Z")) for ob in items]
    place({id(ob): ob for ob in table + lamp}.values())
    wood = mat(WOOD, [ob for ob in wood]) 
    dust(wood, 0, 1.0, amount=0.4)
    spin = Matrix.Rotation(math.radians(turn), 3, "Z")
    at_table = lambda p: Matrix.Translation((2.1, -1.5, 0)) @ Matrix.Rotation(math.radians(-5), 4, "Z") @ V(p)
    ANCHORS["cook_place"] = {"anchors": {"smoke": anchor(spot_ + spin @ V((0.38, 1.1, 7.1))), "lamp": anchor(spot_ + spin @ V((0, -1.6, 2.3)), spin @ V((0, -1, 0))), "lamp_table": anchor(at_table(lamp_at - UP * 1.6)), "cook": anchor(spot_ + spin @ V((0, -3.6, 0)), spin @ V((0, 1, 0))), "table": anchor(at_table((0, 0, top))),
                                         **{f"seat_{i + 1}": anchor(at_table((x, y, 1.25)), (0, 1 if y < 0 else -1, 0)) for i, (x, y) in enumerate(((-2.85, -1.95), (-0.9, -2.0), (2.1, -2.75), (2.75, 1.95), (-1.75, 2.05), (0.65, 2.7)))}},
                             "colliders": [collider(spot_ + UP * 2, (4.6, 4.6, 4.0), (0, turn, 0)), collider(spot_ + spin @ V((0.35, 1.05, 5.4)), (1.1, 1.1, 2.9)), collider((-0.4, 5.05, 0.9), (3.6, 1.8, 1.8)), collider(at_table((0, 0, 1.1)), (7.6, 2.2, 2.2), (0, -5, 0))]
                             + [collider(at_table((x, 0.05, 3.7)), (0.6, 0.6, 7.4)) for x in (-4.6, 4.55)] + [collider(at_table((x, y, 0.62)), (1.3, 1.2, 1.24), (0, -5, 0)) for x, y in ((-2.85, -1.95), (-0.9, -2.0), (2.1, -2.75), (2.75, 1.95), (-1.75, 2.05), (0.65, 2.7))]}
    return o.done(wood + rocks + glow + lamp, reach=1.6, ground=0.02, shade=0.52)


# ---------------------------------------------------------------- 3 the laundry line

def tube_cloth(rows, color, paints=None, sides=10, wind=None, seed=0):
    """Hanging sleeve or leg: rings (centre, half width, half depth), open and dark below. `wind(p)` moves it."""
    n, verts, tones, faces = sides, [], [], []
    for i, (c, w, d) in enumerate(rows):
        for j in range(n):
            a = j / n * TAU
            fold = 1 + 0.1 * math.cos(a * 3 + i * 0.5 + seed) * (i / len(rows))
            verts.append(V(c) + V((math.cos(a) * w * fold, math.sin(a) * d * fold, 0)))
            tones.append(paints[i] if paints else color)
    c, w, d = rows[-1]
    for j in range(n):
        a = j / n * TAU
        verts.append(V(c) + V((math.cos(a) * w * 0.84, math.sin(a) * d * 0.8, 0.12)))
        tones.append(C["soot"])
    m = len(rows) + 1
    for i in range(m - 1):
        faces += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    faces += [tuple(range(n)), tuple(range((m - 1) * n, m * n))[::-1]]
    if wind:
        verts = [wind(p) for p in verts]
    return make(verts, faces, color, tones, name="Sleeve")


def overall(line, x, rng, color, accent, blow, yaw=0.0):
    """Work suit of a researcher, hung up by the shoulders: collar, belt, knee patches, one pocket."""
    z = line(x).z
    wind = lambda p: V((p.x + 0.1 * math.sin(p.z * 1.4 + x), p.y + blow * (max(z - p.z, 0) / 4) ** 1.5 * (1 + 0.25 * math.sin(p.x * 2.3 + p.z)), p.z + 0.05 * (max(z - p.z, 0) / 4)))
    dark = mix(color, C["metal_dark"], 0.35)
    out = [tube_cloth([((x, 0, z + 0.03), 0.74, 0.07), ((x, 0, z - 0.28), 0.84, 0.17), ((x, 0, z - 0.52), 0.82, 0.2), ((x, 0, z - 0.53), 0.8, 0.19), ((x, 0, z - 1.0), 0.7, 0.24), ((x, 0, z - 1.5), 0.64, 0.24), ((x, 0, z - 1.51), 0.67, 0.27), ((x, 0, z - 1.7), 0.67, 0.27), ((x, 0, z - 1.71), 0.65, 0.24), ((x, 0, z - 2.1), 0.72, 0.25), ((x, 0, z - 2.42), 0.5, 0.18)], color, [accent, accent, accent, color, color, color, dark, dark, color, color, color], 12, wind, x)]
    for s in (-1, 1):
        out.append(tube_cloth([((x + s * 0.35, 0, z - 1.9), 0.36, 0.22), ((x + s * 0.4, 0.02, z - 2.9), 0.34, 0.2), ((x + s * 0.44, 0, z - 3.72), 0.3, 0.19), ((x + s * 0.44, 0, z - 3.73), 0.32, 0.21), ((x + s * 0.45, 0, z - 3.98), 0.31, 0.2)], color, [color, color, color, dark, dark], 8, wind, s))
        out.append(tube_cloth([((x + s * 0.72, 0, z - 0.02), 0.2, 0.1), ((x + s * 0.92, 0, z - 0.5), 0.23, 0.16), ((x + s * 0.92, 0, z - 0.51), 0.22, 0.15), ((x + s * 1.0, 0, z - 1.3), 0.2, 0.15), ((x + s * 1.02, 0, z - 1.75), 0.18, 0.14)], color, [accent, accent, color, color, dark], 7, wind, s + 2))
        out.append(mat(WOOD, box((x + s * 0.5, 0.0, z + 0.06), (0.11, 0.26, 0.42), PALE, (0, 0, rng.uniform(-9, 9)), bevel=0))[0])
    def patch(x0, x1, z0, z1, c, y=-0.27):
        p = [wind(V((a, y, b))) for a, b in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
        return make(p, [(0, 1, 2, 3)], c, face_out=(0, -1, 0))
    out += [patch(x - 0.52, x - 0.12, z - 1.3, z - 0.78, dark), patch(x + 0.16, x + 0.5, z - 1.15, z - 0.98, C["paint"]), patch(x + 0.2, x + 0.62, z - 3.3, z - 2.7, mix(C["canvas"], C["earth"], 0.2), -0.25), patch(x - 0.03, x + 0.03, z - 1.5, z - 0.3, C["steel"])]
    return out


def poncho(line, x, wide, drop, rng, bands, blow, skew=0.1):
    """Woven by the residents, folded over the line: front longer than back, bands, slit for the neck, knotted fringe."""
    base = bands[0]
    n, m = 7, 14
    grid = []
    for i in range(n + 1):
        u = i / n * 2 - 1
        row = []
        for j in range(m + 1):
            t = j / m
            front = t < 0.56
            far = (0.56 - t) / 0.56 * drop if front else (t - 0.56) / 0.44 * drop * 0.72
            p = line(x + u * wide / 2 * (1 - 0.06 * far))
            side = -1 if front else 1
            gap = min(far * 3, 1) * 0.12
            belly = 0.13 * math.sin(u * 4.4 + x + far) * min(far, 1)
            row.append(V((x + u * wide / 2 * (1 + 0.03 * far) + skew * far * 0.3, side * gap + belly * 0.8 + blow * (far / 3) ** 1.5, p.z + 0.07 - far - 0.1 * abs(u) ** 2 * min(far, 1))))
        grid.append(row)
    a, b, c, d = bands
    out = banded(grid, 0.09, ((1, a), (2, b), (3, a), (4, c), (5, a), (10, a), (11, c), (12, a), (13, b), (14, a)))
    neck = [grid[3][7], grid[4][7], (grid[3][6] + grid[4][6]) / 2]
    out.append(make([p + V((0, -0.07, 0.05 if q < 2 else -0.02)) for q, p in enumerate(neck)], [(0, 1, 2)], C["soot"], face_out=(0, -1, 0)))
    for i in range(0, n * 2 + 1):  # fringe
        a = grid[i // 2][0] if i % 2 == 0 else (grid[i // 2][0] + grid[i // 2 + 1][0]) / 2
        q = a + V((rng.uniform(-0.05, 0.05), 0, -rng.uniform(0.26, 0.38)))
        out.append(make([a + V((-0.06, 0, 0.04)), a + V((0.06, 0, 0.04)), q, a + V((0, 0.07, 0.04))], [(0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 3, 1)], bands[1]))
    return out


def laundry_line():
    """Behind a house: work suits of two researchers between the ponchos of a family, one end of the line is tied for untying."""
    rng = random.Random(603)
    wood, fabric = [], []
    a, b = V((-5.75, 0, 6.35)), V((5.8, 0, 6.55))
    def line(x):
        t = (x - a.x) / (b.x - a.x)
        return a.lerp(b, t) - UP * 0.62 * 4 * t * (1 - t)
    wood.append(limb([(-5.5, 0.12, -0.9, 0.36), (-5.85, 0.1, 1.8, 0.29), (-5.55, 0.0, 4.4, 0.24), (-5.95, 0, 6.5, 0.18), (-6.25, 0.05, 7.3, 0.1)], sides=8, steps=3, lobes=3, depth=0.17, seed=2))
    wood.append(limb([(-5.85, 0, 6.15, 0.14), (-5.6, -0.05, 6.75, 0.12), (-5.2, -0.1, 7.15, 0.07)], sides=6, steps=2, seed=3))
    wood.append(limb([(5.45, 0.05, -0.9, 0.34), (5.9, 0.1, 2.0, 0.28), (5.65, 0.05, 4.6, 0.23), (5.95, 0, 7.1, 0.14)], sides=8, steps=3, lobes=3, depth=0.17, seed=7))
    wood.append(limb([(4.35, 0.5, -0.6, 0.17), (5.1, 0.3, 2.2, 0.15), (5.72, 0.1, 4.5, 0.12)], sides=6, steps=2, seed=9))  # strut against the pull
    fabric += [k.tube([(*line(-5.9 + 11.8 * i / 16), 0.05) for i in range(17)], C["rope"], sides=4, steps=1), wrap((-5.88, 0, 6.33), 0.2, rng, 3, 0.07), wrap((5.88, 0, 6.53), 0.17, rng, 4, 0.07), wrap((5.55, 0.12, 4.1), 0.25, rng, 3, 0.08)]
    fabric.append(k.tube([(5.95, -0.15, 6.4, 0.045), (6.1, -0.28, 5.2, 0.045), (5.98, -0.32, 4.3, 0.045), (6.12, -0.28, 3.9, 0.045)], C["rope"], sides=3, steps=2))
    bone = mix(C["metal"], C["canvas"], 0.25)
    fabric += poncho(line, -4.25, 1.75, 2.9, rng, (mix(C["rust"], C["bark"], 0.25), C["canvas"], mix(C["teal_deep"], C["bark"], 0.2), mix(C["canvas"], C["rust"], 0.5)), -0.3)
    fabric += overall(line, -1.95, rng, bone, mix(C["paint"], C["canvas"], 0.12), -0.55)
    fabric += poncho(line, 0.35, 1.4, 2.1, rng, (mix(C["teal_deep"], C["teal"], 0.45), mix(C["canvas"], C["metal"], 0.3), mix(C["olive"], C["bark"], 0.35), C["rust"]), -0.45, 0.25)
    fabric += overall(line, 2.5, rng, mix(C["olive"], C["metal_dark"], 0.35), mix(C["olive"], C["metal_dark"], 0.6), -0.35)
    fabric += poncho(line, 4.55, 1.15, 1.7, rng, (mix(C["canvas"], C["bark"], 0.2), mix(C["teal_deep"], C["bark"], 0.2), C["rust"], C["teal_deep"]), -0.25)
    wood += [ob for ob in fabric if ob.get("mat") == WOOD]
    fabric = [ob for ob in fabric if ob.get("mat") != WOOD]
    # basket with the rest, pegs in a bowl
    wood += wicker((-0.35, -0.5, -0.06), 0.72, 0.95, rng, 11, 6)
    heap = k.blob((-0.35, -0.5, 0.92), (1.55, 1.5, 0.75), mix(C["metal"], C["canvas"], 0.5), lumps=0.55, scale=1.9, detail=2, seed=4)
    fabric.append(heap)
    sleeve = [[V((-0.95 + 0.17 * i, -0.62 - 0.1 * i, 0)) + V((-0.14 * max(j - 1, 0) * 0.5, -0.24 * min(j, 2) * 1.0 - 0.02 * i, 1.27 - 0.05 * j - 0.3 * max(j - 2, 0) + 0.04 * (i % 2))) for j in range(5)] for i in range(4)]
    fabric += banded(sleeve, 0.07, ((2, mix(C["rust"], C["canvas"], 0.25)), (3, C["canvas"]), (4, mix(C["rust"], C["canvas"], 0.25))))
    wood += [lathe([(0.2, 0.02), (0.36, 0.22), (0.3, 0.2), (0, 0.14)], C["bark"], 8, [C["bark_dark"], OLD, C["bark"], PALE])]
    put(wood[-1:], (1.05, -0.75, -0.04))
    wood += [box((1.05 + rng.uniform(-0.15, 0.15), -0.75 + rng.uniform(-0.15, 0.15), 0.24), (0.1, 0.38, 0.1), PALE, (rng.uniform(-20, 20), 0, rng.uniform(0, 180)), bevel=0) for _ in range(5)]
    dust(wood, 0, 1.4)
    ANCHORS["laundry_line"] = {"anchors": {"basket": anchor((-0.35, -0.55, 0)), "stand": anchor((0.4, -1.4, 0), (0, 1, 0)), "line_left": anchor(a), "line_right": anchor(b)},
                               "colliders": [collider((-5.75, 0, 3.4), (0.7, 0.7, 7)), collider((5.75, 0, 3.4), (0.7, 0.7, 7)), collider((-0.35, -0.55, 0.6), (1.9, 1.9, 1.2))]}
    return o.done(mat(WOOD, wood) + mat(FABRIC, fabric), reach=1.2, ground=0.02, shade=0.5)


# ---------------------------------------------------------------- 4 the trial beds

def tag(p, rng, h=0.75, color=None):
    a = rng.uniform(-20, 20)
    return put([rod((0, 0, -0.4), (0, 0, h), 0.04, PALE, 4), box((0, -0.04, h), (0.46, 0.06, 0.32), color or C["metal"], (0, rng.uniform(-7, 7), 0), bevel=0), box((-0.05, -0.08, h + 0.02), (0.26, 0.02, 0.06), C["teal"], (0, 0, 0), bevel=0)], p, yaw=a, pitch=rng.uniform(-6, 2))


def soil(outline, z, rng, high=0.14):
    """Bed filled with crumbled earth: rim, uneven middle."""
    n = len(outline)
    mid = V((sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n, 0))
    verts, paints = [], []
    dark = mix(C["earth"], C["bark_dark"], 0.5)
    for q, h in ((1, 0), (0.66, high), (0.3, high * 0.8)):
        for x, y in outline:
            p = mid + (V((x, y, 0)) - mid) * q
            verts.append((p.x, p.y, z + h + rng.uniform(-0.05, 0.05) * (q < 1)))
            paints.append(tint(dark, rng, 0.14))
    verts.append((mid.x, mid.y, z + high))
    paints.append(dark)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)] + [(2 * n + j, 2 * n + (j + 1) % n, 3 * n) for j in range(n)]
    return make(verts, faces, dark, paints, face_out=(0, 0, 1), name="Soil")


def trial_beds():
    """A botanist asks which bed the native vine likes best: the same plant in stone, plank and woven beds, sown one after the other."""
    rng = random.Random(604)
    wood, rocks, leaves = [], [], v.Leaves(605)
    stem, tones = mix(C["moss"], C["rust"], 0.4), (C["deep"], C["teal"], mix(C["teal"], C["olive"], 0.55))
    # bed 1, stones: sprouts
    x0, x1, y0, y1 = -6.5, -1.9, -4.5, -1.6
    edge = []
    for n, a, b in ((4, V((x0, y0, 0)), V((x1, y0, 0))), (3, V((x1, y0, 0)), V((x1, y1, 0))), (4, V((x1, y1, 0)), V((x0, y1, 0))), (3, V((x0, y1, 0)), V((x0, y0, 0)))):
        for i in range(n):
            p, way = a.lerp(b, (i + 0.5) / n), math.degrees(math.atan2((b - a).y, (b - a).x))
            edge.append(stone(p + UP * 0.12, ((b - a).length / n * 1.03, 0.6, 1.35 * rng.uniform(0.92, 1.08)), rng, turn=(rng.uniform(-5, 5), rng.uniform(-2, 2), way + rng.uniform(-4, 4)), crook=0.12, amount=0.16))
    rocks += edge
    wood.append(soil([(x0 + 0.1, y0 + 0.1), (-4.2, y0 + 0.05), (x1 - 0.1, y0 + 0.1), (x1 - 0.05, -3), (x1 - 0.1, y1 - 0.1), (-4.2, y1 - 0.05), (x0 + 0.1, y1 - 0.1), (x0 + 0.05, -3)], 0.55, rng))
    for r, y in enumerate((-3.85, -3.05, -2.25)):
        for i in range(6):
            if (r, i) in ((0, 4), (2, 1)):
                continue  # did not come up
            p = V((-5.9 + 0.68 * i + rng.uniform(-0.07, 0.07), y + rng.uniform(-0.06, 0.06), 0.64))
            h = rng.uniform(0.3, 0.5)
            a = rng.uniform(0, 3)
            leaves.stick([(p, 0.045), (p + UP * h, 0.035)], mix(C["olive"], C["rust"], 0.35))
            for s in (0, 1):
                leaves.leaf(p + UP * h, f.polar(a + s * math.pi, 0.35), UP, rng.uniform(0.34, 0.46), 0.26, C["olive"], mix(C["grass"], C["olive"], 0.3), p, broad=True, droop=0.2)
            if r < 2:
                leaves.leaf(p + UP * (h + 0.05), f.polar(a + 1.5, 1.0), f.polar(a + 1.5), 0.26, 0.14, C["teal"], C["grass"], p)
        wood += tag((-6.0, y, 0.6), rng, 0.62)
    # bed 2, planks: half grown, on short sticks
    bx, by, turn = 3.55, -2.75, 5
    frame = []
    for z in (0.28, 0.82):
        frame += [board((-2.75, s * 1.55, z), (2.75, s * 1.55, z), 0.16, 0.52, rng, PALE if (s, z) == (-1, 0.82) else None) for s in (-1, 1)]
        frame += [board((s * 2.68, -1.5, z), (s * 2.68, 1.5, z), 0.16, 0.52, rng) for s in (-1, 1)]
    frame += [rod((sx * 2.78, sy * 1.62, -0.7), (sx * 2.8, sy * 1.62, 1.28), 0.14, C["bark"], 6) for sx in (-1, 1) for sy in (-1, 1)] + [rod((0.1, s * 1.68, -0.7), (0.1, s * 1.68, 1.15), 0.12, C["bark"], 6) for s in (-1, 1)]
    frame.append(soil([(-2.62, -1.48), (0, -1.5), (2.62, -1.48), (2.62, 0), (2.62, 1.48), (0, 1.5), (-2.62, 1.48), (-2.62, 0)], 0.84, rng))
    spin = Matrix.Translation((bx, by, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for i in range(2):
        frame += tag((-2.35, -0.72 + 1.45 * i, 0.9), rng, 0.66)
    for r, y in enumerate((-0.72, 0.72)):
        for i in range(4):
            p = spin @ V((-1.55 + 1.25 * i + rng.uniform(-0.08, 0.08), y, 0.9))
            h = rng.uniform(1.15, 1.75) * (0.55 if (r, i) == (0, 2) else 1)
            frame.append(rod(spin.inverted() @ (p + V((0.1, 0.06, -0.3))), spin.inverted() @ (p + V((0.14, 0.06, h + 0.35))), 0.045, PALE, 4))
            lean_ = f.polar(rng.uniform(0, TAU)) * 0.12
            leaves.stick([(p, 0.07), (p + lean_ + UP * h * 0.5, 0.055), (p + lean_ * 0.3 + UP * h, 0.03)], stem)
            for q in range(6):
                t = (q + 0.5) / 6
                a = q * 2.4 + i
                size = 0.85 * (1.1 - 0.6 * t)
                leaves.leaf(p + lean_ * t + UP * h * (0.12 + 0.86 * t), f.polar(a, 0.25 + 0.5 * t), UP, size, size * 0.62, tones[0], f.ramp(tones[1:], t + rng.uniform(-0.2, 0.3)), p + UP * h * 0.3, broad=True, droop=0.25)
    for ob in flat(frame):
        ob.data.transform(spin)
    wood += frame
    # bed 3, woven: the grown vine on its trellis
    mid = V((-3.75, 2.75, 0))
    oval = [V((math.cos(q / 14 * TAU) * 2.55, math.sin(q / 14 * TAU) * 1.45, 0)) for q in range(14)]
    for i, p in enumerate(oval):
        wood.append(rod(mid + p * 1.0 - UP * 0.6, mid + p * 1.06 + UP * (1.3 + rng.uniform(-0.1, 0.22)), 0.1, C["bark"], 5))
    for j in range(7):  # withies pass in front of and behind the stakes
        path = []
        for i in range(29):
            a = i / 28 * TAU
            side = 1 if (i // 2 + j) % 2 else -1
            r = 1.02 + (0.055 * side if i % 2 == 0 else 0)
            path.append((mid.x + math.cos(a) * 2.55 * r, mid.y + math.sin(a) * 1.45 * r * (1 + 0.02 * side), 0.08 + j * 0.175 + 0.03 * math.sin(a * 3 + j), 0.095))
        wood.append(k.tube(path, tint(mix(OLD, C["rust"], 0.12), rng, 0.16), sides=3, steps=1))
    wood.append(soil([(mid.x + p.x * 0.95, mid.y + p.y * 0.95) for p in oval], 0.95, rng))
    posts = [V((-5.7, 3.0, 0)), V((-3.75, 3.2, 0)), V((-1.8, 3.0, 0))]
    tops = [5.5, 6.1, 5.3]
    for i, (p, h) in enumerate(zip(posts, tops)):
        wood.append(limb([(*(p - UP * 0.4), 0.13), (p.x + 0.1, p.y, h * 0.5, 0.11), (p.x + 0.12 * (i - 1), p.y + 0.05, h, 0.08)], sides=6, steps=2, seed=i))
    bars = [(-5.95, 2.1, -1.5, 2.2), (-5.9, 3.3, -1.55, 3.2), (-5.9, 4.5, -1.5, 4.55), (-5.3, 2.0, -3.6, 5.6), (-2.0, 1.9, -3.9, 5.5)]
    for x_, z_, X_, Z_ in bars:
        wood.append(rod((x_, 2.97, z_), (X_, 2.97, Z_), 0.065, C["bark"], 5))
    vines = [[(-5.2, 2.6, 0.95), (-5.5, 2.85, 2.0), (-5.0, 2.8, 3.1), (-5.55, 2.9, 4.2), (-5.1, 2.9, 5.2), (-4.3, 2.9, 5.6)],
             [(-3.9, 2.5, 0.95), (-3.5, 2.85, 2.1), (-4.1, 2.8, 3.2), (-3.5, 2.95, 4.5), (-3.9, 2.95, 5.6), (-3.3, 2.9, 6.1)],
             [(-2.5, 2.6, 0.95), (-2.1, 2.85, 2.2), (-2.7, 2.8, 3.3), (-1.95, 2.9, 4.3), (-2.5, 2.9, 5.0)]]
    for n_, line in enumerate(vines):
        path = f.even([V(p) for p in line], 14)
        leaves.stick([(p, 0.1 - 0.005 * i) for i, p in enumerate(path)], [stem, mix(C["olive"], C["rust"], 0.3)], sides=4)
        for i in range(1, 15):
            for s in ((-1, 1) if i % 3 else (-1, 0, 1)):
                t = i / 14
                a = -math.pi / 2 + s * rng.uniform(0.7, 1.35)
                size = rng.uniform(0.8, 1.15) * (1.15 - 0.45 * t)
                way = f.polar(a, rng.uniform(-0.45, 0.25))
                old = rng.random() < 0.13 - 0.1 * t
                leaves.leaf(path[i] + V((0, -0.05, 0)), way, (V((0, -0.75, 0.65))).normalized(), size, size * 0.66, C["olive"] if old else tones[0], mix(C["dry"], C["olive"], 0.45) if old else f.ramp(tones[1:], rng.uniform(0, 1)), path[i] + V((0, 0.9, -0.4)), broad=True, droop=0.25)
        for i in (4, 8, 11)[: 3 - (n_ == 2)]:  # ripe pods, that is what the trial is for
            p = path[i] + V((rng.uniform(-0.3, 0.3), -0.35, -0.2))
            pod = fruit((0, 0, 0), 0.45, "pod", rng)
            put(pod, (0, 0, 0))
            wood += put([lathe([(0, -0.95), (0.1, -0.85), (0.19, -0.5), (0.15, -0.12), (0.04, 0.05)], C["rust"], 6, [C["rust"], mix(C["rust"], C["paint"], 0.3), mix(C["paint"], C["dry"], 0.35), C["olive"], C["moss"]])], p, pitch=8, yaw=rng.uniform(0, 90))
            for ob in flat(pod):
                bpy.data.objects.remove(ob)
    wood += tag((-3.1, 1.75, 0.95), rng, 0.8)
    # compost: open crate of slats, full, a fork in it
    cx, cy = 4.75, 3.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            wood.append(rod((cx + sx * 1.35, cy + sy * 1.25, -0.7), (cx + sx * 1.35, cy + sy * 1.25, 2.5 + 0.12 * sx), 0.14, C["bark"], 6))
    for j, z in enumerate((0.3, 0.95, 1.6, 2.2)):
        wood += [board((cx - 1.5, cy + 1.38, z), (cx + 1.5, cy + 1.38, z + rng.uniform(-0.05, 0.05)), 0.12, 0.42, rng)] + [board((cx + s * 1.48, cy - 1.3, z), (cx + s * 1.48, cy + 1.3, z), 0.12, 0.42, rng) for s in (-1, 1)]
        if j < 2:
            wood.append(board((cx - 1.5, cy - 1.38, z), (cx + 1.5, cy - 1.38, z + 0.06 * j), 0.12, 0.42, rng))
    heap = []
    for i in range(7):
        for j in range(7):
            x, y = cx - 1.38 + 2.76 * i / 6, cy - 1.26 + 2.52 * j / 6
            top = 1.0 + 0.9 * (j / 6) ** 0.8 + 0.35 * math.sin(math.pi * i / 6) + 0.16 * noise.noise(V((x * 1.7, y * 1.7, 0)))
            heap.append((x, y, top))
    wood.append(make(heap, [(i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + j + 1, i * 7 + j + 1) for i in range(6) for j in range(6)], C["earth"], [tint(mix(C["earth"], rng.choice((C["bark_dark"], C["moss"], C["bark_dark"])), 0.55), rng, 0.15) for _ in heap], face_out=(0, 0, 1)))
    for i in range(16):
        q = heap[rng.randrange(8, 41)]
        leaves.leaf(V(q) + UP * 0.06, f.polar(rng.uniform(0, TAU), rng.uniform(-0.1, 0.5)), UP, 0.7, 0.36, *rng.choice(((C["moss"], C["olive"]), (C["rust"], C["dry"]), (C["bark"], C["dry"]))), broad=True)
    fork = [rod((0, 0, 1.0), (0, 0, 3.6), 0.075, PALE, 5), box((0, 0, 3.68), (0.55, 0.13, 0.13), C["bark"], bevel=0), box((0, 0, 0.95), (0.6, 0.1, 0.12), C["steel"], bevel=0)] + [rod((x, 0, 0), (x, 0, 0.95), 0.04, C["steel"], 4) for x in (-0.25, 0, 0.25)]
    wood += put(fork, (cx - 0.5, cy - 0.3, 1.0), yaw=30, pitch=14, roll=-8)
    # watering can of clay, still dripping wet
    can = [lathe([(0.45, 0), (0.56, 0.3), (0.52, 0.75), (0.36, 0.98), (0.4, 1.06), (0.3, 1.0), (0.28, 0.9), (0, 0.86)], CLAY, 10, [mix(CLAY, C["bark_dark"], 0.35), CLAY, CLAY, mix(CLAY, C["teal_deep"], 0.45), worn(CLAY), CLAY, WATER, WATER])]
    can += [k.tube([(0.45, 0, 0.3, 0.15), (0.85, 0, 0.6, 0.11), (1.15, 0, 1.08, 0.09)], CLAY, sides=6, steps=2), rod((1.1, 0, 1.0), (1.3, 0, 1.24), 0.1, worn(CLAY), 8, 0.2), k.tube([(-0.5, 0, 0.35, 0.07), (-0.9, 0, 0.75, 0.08), (-0.75, 0, 1.3, 0.08), (0.0, 0, 1.45, 0.08), (0.3, 0, 1.0, 0.07)], CLAY, sides=5, steps=2)]
    rocks += mat(STONE, put(can, (-0.55, -2.35, -0.05), yaw=-35))
    recolor(rocks[:-len(can)], lambda p, c: mix(c, C["moss"], 0.55 * min(max(noise.noise(p * 0.8) * 2.2 - p.z * 0.25, 0), 1)))
    dust(wood, 0, 0.9, amount=0.4)
    ANCHORS["trial_beds"] = {"anchors": {"work": anchor((0.0, -3.6, 0), (1, 0.3, 0)), "aisle": anchor((-0.3, -0.2, 0)), "sprouts": anchor((-4.2, -3.05, 0.7)), "half_grown": anchor((bx, by, 1.4)), "climber": anchor((-3.75, 2.9, 4.0), (0, -1, 0)), "can": anchor((-0.55, -2.35, 0))},
                             "colliders": [collider((-4.2, -3.05, 0.4), (5.2, 3.5, 0.9)), collider((bx, by, 0.55), (5.8, 3.4, 1.1), (0, turn, 0)), collider((mid.x, mid.y, 0.6), (5.0, 2.7, 1.2)), collider((-3.75, 3.0, 3.6), (4.4, 0.5, 5.0)), collider((cx, cy, 1.2), (3.1, 3.0, 2.4)), collider((-0.5, -2.35, 0.55), (1.2, 1.0, 1.1))]}
    return v.merge_leaves(o.done(mat(WOOD, [q for q in flat(wood)]) + rocks, reach=1.3, ground=0.02, shade=0.5), [leaves])


# ---------------------------------------------------------------- 5 the store behind the market

def market_store():
    """Where the stall keepers put what does not fit on the counter: two boards under bark shingles, sacks out of the rain, empty crates."""
    rng = random.Random(605)
    wood, fabric, rocks = [], [], []
    for i, (x, h) in enumerate(((-4.0, 4.35), (-1.1, 4.45), (1.75, 4.4))):
        wood.append(limb([(x, 1.75, -0.8, 0.22), (x + 0.08, 1.8, 2.0, 0.18), (x - 0.04, 1.75, h, 0.14)], sides=7, steps=2, seed=i))
    for i, (x, h) in enumerate(((-4.0, 3.78), (1.8, 3.74))):
        wood.append(limb([(x, -0.75, -0.8, 0.22), (x + 0.1 * (1 - 2 * i), -0.8, 1.7, 0.18), (x, -0.85, h, 0.14)], sides=7, steps=2, seed=i + 5))
        wood.append(limb([(x, -1.05, h - 0.03, 0.1), (x, 2.0, h + 0.62, 0.11)], sides=5, steps=1, seed=i))
    wood += [limb([(-4.35, -0.85, 3.84, 0.11), (-1.1, -0.85, 3.76, 0.12), (2.2, -0.85, 3.8, 0.1)], sides=6, steps=2, seed=8), limb([(-4.35, 1.75, 4.34, 0.11), (2.2, 1.75, 4.36, 0.11)], sides=6, steps=1, seed=9)]
    bark = (mix(C["bark"], C["bark_dark"], 0.45), C["bark"], mix(OLD, C["bark"], 0.5), mix(C["bark"], C["moss"], 0.35))
    wood += pole_roof(((((-4.25, -1.15, 3.98), (2.2, -1.15, 3.94)), ((-4.25, 0.65, 4.34), (2.2, 0.65, 4.33))), (((-4.25, 0.3, 4.37), (2.2, 0.3, 4.36)), ((-4.25, 2.0, 4.66), (2.2, 2.0, 4.65)))), rng, 10, 1.1, bark, 0.08, 0.07, skip=((0, 7),))
    wood += [limb([(-4.4, 0.5, 4.6, 0.06), (-1, 0.5, 4.64, 0.07), (2.3, 0.5, 4.58, 0.06)], sides=5, steps=1)]  # pole that holds the courses
    fabric += [wrap((x, 0.5, 4.52), 0.11, rng, 2, 0.05, (0, 1, 0.3)) for x in (-4.1, 1.8)]
    # boards on cross pieces, back closed with a woven screen
    for z in (0.95, 2.45):
        for x in (-4.0, -1.1, 1.75):
            wood.append(beam((x, 0.3, z - 0.2), (x, 1.75, z - 0.2), 0.16, C["bark"], bevel=0))
        wood += [board((-4.3, 0.55 + 0.66 * i, z), (2.05, 0.55 + 0.66 * i, z + rng.uniform(-0.03, 0.03)), 0.62, 0.17, rng, sag=0.06) for i in range(2)]
    for x in (-4.0, -1.1, 1.75):
        wood.append(rod((x, 0.38, -0.5), (x + 0.03, 0.36, 2.35), 0.1, C["bark"], 5))
    for i in range(7):
        z = 0.5 + i * 0.52
        wood.append(k.tube([(-4.2, 1.95, z, 0.09), (-2.6, 1.83, z + 0.04, 0.09), (-1.1, 2.0, z, 0.09), (0.4, 1.83, z + 0.03, 0.09), (1.95, 1.96, z, 0.09)], tint(mix(OLD, C["canvas"], 0.15), rng, 0.15), sides=4, steps=2))
    shelf = [("jar", -3.55, 0.9, 1.0), ("tall", -2.75, 1.15, 0.72), ("wide", -0.55, 0.9, 0.95), ("flask", 0.45, 1.15, 0.8), ("jar", 1.15, 0.85, 0.85)]
    for kind, x, y, s in shelf:
        rocks += vessel((x, y, 2.54), s, kind, rng, rng.choice((None, mix(C["teal_deep"], C["rock_light"], 0.3), mix(CLAY, C["rock_dark"], 0.45))), lid=kind != "flask")
    wood += put(basket(0.72, 0.75, rng, "pod"), (-1.72, 0.9, 2.5))
    wood += put(basket(0.95, 0.95, rng, "tuber"), (-3.1, 0.9, 1.02)) + put(basket(0.78, 0.7, rng), (-1.35, 0.95, 1.02)) + put(basket(0.76, 0.5, rng), (-1.33, 0.95, 1.42), yaw=20, pitch=4)
    rocks += vessel((0.2, 0.95, 1.02), 1.0, "wide", rng) + vessel((1.2, 0.95, 1.02), 0.8, "jar", rng, mix(CLAY, C["rock_dark"], 0.5))
    # sacks lean at the shelf on a pallet of two billets
    wood += [limb([(-3.9, y, 0.0, 0.16), (-0.2, y + 0.05, 0.02, 0.15)], sides=6, steps=1, seed=y) for y in (-0.55, 0.0)]
    fabric += [sack((-3.3, -0.35, 0.1), 0.72, 1.95, rng, C["canvas"], 10, -9, 3), sack((-2.0, -0.3, 0.1), 0.66, 1.7, rng, mix(C["canvas"], C["rust"], 0.25), 70, -10, -4), sack((-0.85, -0.45, 0.12), 0.6, 1.35, rng, mix(C["canvas"], C["metal"], 0.3), 150, -4, 8)]
    # empty crates
    def crate(w, d, h, tone):
        out = [box((sx * (w / 2 - 0.08), sy * (d / 2 - 0.08), h / 2), (0.15, 0.15, h), C["bark_dark"], bevel=0) for sx in (-1, 1) for sy in (-1, 1)]
        for i in range(3):
            z = h * (0.16 + 0.34 * i)
            out += [box((0, s * d / 2, z), (w + 0.08, 0.1, h * 0.25), tint(tone, rng, 0.16), (0, rng.uniform(-1.5, 1.5), 0), bevel=0, crook=0.04, seed=i) for s in (-1, 1)]
            out += [box((s * w / 2, 0, z), (0.1, d, h * 0.25), tint(tone, rng, 0.16), (rng.uniform(-1.5, 1.5), 0, 0), bevel=0, crook=0.04, seed=i + 5) for s in (-1, 1)]
        out += [box((0, (i - 1) * d * 0.31, 0.06), (w - 0.1, d * 0.28, 0.1), tint(mix(tone, C["bark_dark"], 0.3), rng, 0.1), bevel=0) for i in range(3)]
        return out
    wood += put(crate(1.75, 1.45, 1.25, C["wood"]), (3.3, 0.9, -0.06), yaw=4) + put(crate(1.65, 1.35, 1.15, OLD), (3.42, 0.95, 1.2), yaw=-20) + put(crate(1.5, 1.3, 1.05, mix(C["wood"], C["rust"], 0.2)), (3.2, 0.88, 2.4), yaw=24, roll=-4)
    wood += put(crate(1.45, 1.25, 1.05, mix(OLD, C["canvas"], 0.3)), (3.3, -0.72, 0.6), yaw=-14, pitch=86)
    dust(wood, 0, 1.1)
    ANCHORS["market_store"] = {"anchors": {"keeper": anchor((-1.0, -1.9, 0), (0, 1, 0)), "shelf": anchor((-1.1, 0.9, 2.55), (0, -1, 0)), "crates": anchor((3.3, 0.9, 3.6))},
                               "colliders": [collider((-1.1, 1.0, 2.2), (6.4, 1.8, 4.6)), collider((-2.1, -0.35, 1.0), (3.6, 1.1, 2.0)), collider((3.3, 0.9, 1.8), (1.8, 1.6, 3.6)), collider((3.35, -1.1, 0.7), (1.6, 1.3, 1.4)), collider((-4.05, -0.8, 1.8), (0.5, 0.5, 3.6)), collider((1.8, -0.8, 1.8), (0.5, 0.5, 3.6))]}
    return o.done(mat(WOOD, wood) + mat(FABRIC, fabric) + rocks, reach=1.1, ground=0.02, shade=0.52)


# ---------------------------------------------------------------- 6 the boat on trestles

HALF = 5.5  # half length of the boat
LIFT = 2.15  # height of the gunwale


def strake_at(s, a, out=0.0):
    """Point of the upturned hull (quarter_lake.boat, turned over, bow to the left). a: angle under the keel, +-1.62 is the gunwale."""
    w = 1.45 * (1 - abs(s) ** (2.3 if s < 0 else 3.0)) + 0.07 + out
    keel = -0.66 + 1.25 * abs(s) ** 3.4 * (1.5 if s < 0 else 0.85) - out
    gun = 0.92 + (1.35 if s < 0 else 0.55) * abs(s) ** 2.8
    z = keel + (gun - keel) * (1 - math.cos(a)) / (1 - math.cos(1.62))
    return V((s * HALF, w * math.sin(a), LIFT + 0.92 - z))


def strake(a0, a1, s0, s1, steps, color, rng, lift=0.0, thick=0.13, ends=(0, 0), spring=0.0, seam=None):
    verts, paints, faces = [], [], []
    low, high = (a0, a1) if abs(a0) > abs(a1) else (a1, a0)
    for i in range(steps + 1):
        t = i / steps
        s = s0 + (s1 - s0) * t
        for q, (a, lap) in enumerate(((low, 0.1), (high, 0.03))):
            e = s + (ends[0] if i == 0 else ends[1] if i == steps else 0) * (q - 0.5)
            push = lift + spring * max(t - 0.55, 0) ** 2 * 5
            verts += [strake_at(e, a, lap + push), strake_at(e, a, lap + push - thick)]
            c = tint(color, rng, 0.05)
            paints += [seam if seam and q == 0 else worn(c) if q == 0 else mix(c, C["bark_dark"], 0.16), mix(c, C["bark_dark"], 0.5)]
    for i in range(steps):
        p, n = i * 4, i * 4 + 4
        faces += [(p, p + 2, n + 2, n), (p + 1, n + 1, n + 3, p + 3), (p, n, n + 1, p + 1), (p + 2, p + 3, n + 3, n + 2)]
    faces += [(0, 1, 3, 2), (steps * 4, steps * 4 + 2, steps * 4 + 3, steps * 4 + 1)]
    return make(verts, faces, color, paints, name="Strake")


def boat_repair():
    """A resident mends the boat: upside down on two trestles, one strake is out, the new one is clamped over the gap, pitch is warm."""
    rng = random.Random(606)
    wood, metal = [], []
    angles = (-1.62, -1.2, -0.75, -0.3, 0.3, 0.75, 1.2, 1.62)
    dark = mix(C["bark"], OLD, 0.35)
    pitch_ = mix(C["soot"], C["bark_dark"], 0.3)
    gap = (-0.44, 0.34)
    for i, (a0, a1) in enumerate(zip(angles, angles[1:])):
        tone = mix(mix(OLD, C["moss"], 0.3), C["canvas"], 0.15 * (i == 2)) if i in (2, 3, 4) else mix(mix(OLD, C["canvas"], 0.42), OLD, (0.0, 0.75)[i % 2])
        if i == 1:
            wood += [strake(a0, a1, -0.985, gap[0], 7, tone, rng, ends=(0, 0.03), seam=pitch_), strake(a0, a1, gap[1], 0.985, 6, tone, rng, ends=(-0.04, 0))]
        else:
            wood.append(strake(a0, a1, -1, 1, 15, tone, rng, seam=pitch_ if i in (0, 2) else None))
    for s in (-0.66, -0.52, -0.34, -0.12, 0.12, 0.38, 0.64):  # ribs, seen through the gap
        pts = [strake_at(s, a, -0.24) for a in (-1.55, -1.1, -0.6, 0, 0.6, 1.1, 1.55)]
        wood.append(k.tube([(*p, 0.11) for p in pts], mix(C["bark"], C["canvas"], 0.25), sides=4, steps=1))
    wood.append(k.tube([(*(strake_at(s, 0, 0.1)), 0.13) for s in (-0.99, -0.92, -0.82, -0.68, -0.5, -0.25, 0, 0.25, 0.5, 0.68, 0.82, 0.92, 0.99)], C["bark_dark"], sides=5, steps=1))  # keel
    for e, w in ((-1, 0.2), (1, 0.24)):  # stem and stern post close the planks
        pts = [strake_at(e, a, 0.02) for a in (0, 0.8, 1.62)]
        mid = [V((p.x + 0.05 * e, 0, p.z)) for p in pts]
        wood.append(k.tube([(mid[0].x, 0, mid[0].z + 0.1, w * 0.8), (mid[1].x + 0.06 * e, 0, mid[1].z, w), (mid[2].x + 0.02 * e, 0, mid[2].z - 0.22, w * 0.8)], C["bark_dark"], sides=6, steps=2))
    for a in (-1.62, 1.62):
        wood.append(k.tube([(*(strake_at(s, a, 0.05)), 0.12) for s in (-0.98, -0.85, -0.6, -0.3, 0, 0.3, 0.6, 0.85, 0.98)], OLD, sides=5, steps=1))
    fresh = mix(C["canvas"], C["rock_light"], 0.35)
    wood.append(strake(-1.22, -0.73, gap[0] + 0.2, gap[1] + 0.16, 9, fresh, rng, lift=0.17, thick=0.14, spring=0.5))
    # two clamps reach round the gunwale
    for s in (-0.18, 0.2):
        face, rim = strake_at(s, -1.0, 0.36), strake_at(s, -1.62, 0)
        y0, y1, z0, z1 = face.y - 0.42, rim.y + 0.75, rim.z - 0.3, face.z + 0.05
        x = face.x
        metal += [beam((x, y0, z0), (x, y0, z1 + 0.15), 0.16, C["metal_dark"], depth=0.26, bevel=0), beam((x, y0 - 0.1, z0), (x, y1, z0), 0.16, C["metal_dark"], depth=0.26, bevel=0), beam((x, y1, z0 - 0.08), (x, y1, z1 - 0.3), 0.16, C["metal_dark"], depth=0.26, bevel=0)]
        metal += [rod((x, y0 - 0.5, z1), (x, face.y + 0.02, z1), 0.075, C["steel"], 6), rod((x, face.y - 0.05, z1), (x, face.y + 0.06, z1), 0.17, C["steel"], 7), rod((x - 0.3, y0 - 0.48, z1), (x + 0.3, y0 - 0.48, z1), 0.05, C["paint"], 5)]
    # trestles
    for s, x in ((-1, -2.95), (1, 2.75)):
        low = strake_at(x / HALF, 1.62).z
        wood.append(beam((x, -1.75, low - 0.2), (x + 0.1, 1.75, low - 0.2), 0.42, tint(OLD, rng, 0.1), depth=0.36, bevel=0.04, crook=0.05))
        for y in (-1.45, 1.45):
            wood += [limb([(x + q * 0.85, y * 1.14, -0.5, 0.17), (x + q * 0.1, y, low - 0.25, 0.14)], sides=6, steps=1, seed=q + y) for q in (-1, 1)]
            wood.append(beam((x - 0.62, y * 1.07, 0.75), (x + 0.62, y * 1.07, 0.75), 0.13, C["bark"], bevel=0))
    # the outrigger came off: float and booms lie behind
    wood += [limb([(-4.9, 2.9, 0.55, 0.12), (-3.9, 2.85, 0.38, 0.3), (-0.3, 2.9, 0.34, 0.36), (2.9, 2.85, 0.38, 0.28), (3.8, 2.9, 0.5, 0.12)], sides=8, steps=2, seed=4, color=OLD)]
    wood += [limb([(x, 2.3, 0.0, 0.13), (x + 0.1, 3.35, 0.0, 0.13)], sides=5, steps=1) for x in (-3.2, 2.2)]
    # log as a tool bench
    bench = f.limb([(-5.3, -2.7, 0.35, 0.46), (-3.9, -2.62, 0.4, 0.5), (-2.2, -2.7, 0.36, 0.45)], sides=10, steps=2, lobes=3, depth=0.07)
    for q in bench.data.vertices:
        q.co.z = min(q.co.z, 0.72)
    recolor(bench, lambda p, c: mix(OLD, C["canvas"], 0.3) if p.z > 0.68 else c)
    wood.append(bench)
    wood += put([rod((0, 0, 0), (1.25, 0, 0), 0.07, PALE, 5), box((1.2, 0, 0.0), (0.36, 0.72, 0.36), C["bark"], bevel=0.05)], (-5.0, -2.9, 0.9), yaw=18)
    for i, (x, a, l) in enumerate(((-3.3, 78, 0.85), (-2.95, 96, 0.7), (-2.6, 84, 1.0))):  # caulking irons and a chisel
        d = at(a, l / 2)
        p = V((x, -2.66, 0.79))
        metal += [rod(p - d, p + d * 0.2, 0.06, C["steel"], 5), make([p + d * 0.2 + at(a + 90, 0.05), p + d * 0.2 - at(a + 90, 0.05), p + d - at(a + 90, 0.17), p + d + at(a + 90, 0.17), p + d * 0.2 + UP * 0.07, p + d + UP * 0.03], [(0, 1, 2, 3), (0, 4, 1), (1, 4, 5, 2), (3, 5, 4, 0), (2, 5, 3)], C["metal"])]
    # adze stands in the chopping end
    wood += put([limb([(0, 0, 0, 0.07), (0.1, 0, 0.8, 0.065), (0.02, 0, 1.6, 0.085)], sides=6, steps=2, color=PALE)], (-5.05, -2.45, 0.75), roll=14)
    metal += put([box((0.12, 0, 0.05), (0.75, 0.3, 0.14), C["steel"], (0, 24, 0), bevel=0.02, taper=0.7)], (-5.05, -2.45, 0.78), roll=8)
    # shavings
    for i in range(13):
        x, y = rng.uniform(-1.6, 2.4), rng.uniform(-2.9, -1.9)
        a, r = rng.uniform(0, TAU), rng.uniform(0.09, 0.16)
        n = 5
        pts = [(x + math.cos(a) * r * math.cos(q * 1.1), y + math.sin(a) * r * math.cos(q * 1.1), 0.02 + r * (1 + math.sin(q * 1.1 - 1.5))) for q in range(n)]
        side = V((-math.sin(a), math.cos(a), 0)) * 0.09
        verts = [V(p) + side for p in pts] + [V(p) - side for p in pts]
        both = [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)]
        wood += [make(verts, both, fresh, face_out=(0, 0, 1)), make([p - UP * 0.02 for p in verts], both, mix(fresh, C["bark"], 0.3), face_out=(0, 0, -1))]
    # burner with the pitch pot
    fire = V((4.55, -2.25, -0.06))
    metal += put([lathe([(0.52, 0.0), (0.56, 0.1), (0.5, 0.72), (0.56, 0.78), (0.44, 0.78), (0.42, 0.3), (0, 0.25)], C["rust"], 10, [C["soot"], C["rust"], mix(C["rust"], C["metal_dark"], 0.5), C["rust"], C["soot"], mix(C["paint"], C["rust"], 0.3), C["paint"]])], fire)
    metal += put([box((0, -0.53, 0.3), (0.5, 0.08, 0.32), C["soot"], bevel=0), box((0, -0.56, 0.24), (0.36, 0.06, 0.13), mix(C["paint"], C["lamp"], 0.35), bevel=0)] + [rod(at(a, 0.66, -0.3), at(a, 0.5, 0.95), 0.06, C["metal_dark"], 5) for a in (30, 150, 270)], fire, yaw=-28)
    metal += put([lathe([(0.4, 0.92), (0.6, 1.1), (0.62, 1.45), (0.54, 1.66), (0.62, 1.72), (0.5, 1.68), (0.47, 1.5), (0, 1.5)], C["soot"], 11, [C["soot"], C["soot"], C["metal_dark"], C["metal_dark"], C["steel"], C["soot"], pitch_, tuple(q * 0.6 for q in C["soot"])]), k.tube([(-0.58, 0, 1.64, 0.045), (-0.5, 0.25, 2.1, 0.045), (0, 0.38, 2.28, 0.045), (0.5, 0.25, 2.1, 0.045), (0.58, 0, 1.64, 0.045)], C["steel"], sides=4, steps=2)], fire)
    metal += put([lathe([(0.63, 1.3), (0.66, 1.1), (0.6, 0.95)], C["soot"], 5)], fire)[:0]
    wood += [rod(fire + V((0.1, -0.1, 1.45)), fire + V((-0.35, -0.45, 2.75)), 0.055, PALE, 5)]
    # rope: hank on the end of a trestle, tail on the ground
    wood += [coil((5.35, -0.55, 0.0), 0.62, rng, 4, 0.1), hang((5.9, -0.5, 0.1), (5.2, 0.7, 0.06), 0.0, 0.1, C["rope"], 4, 3)]
    dust(wood, 0, 0.9, amount=0.45)
    ANCHORS["boat_repair"] = {"anchors": {"work": anchor((0.2, -2.9, 0), (0, 1, 0)), "smoke": anchor(fire + UP * 1.8), "lamp": anchor(fire + V((0, -0.6, 0.4))), "tools": anchor((-3.7, -2.65, 0.8))},
                              "colliders": [collider((-0.1, 0, 2.5), (7.6, 2.8, 2.7)), collider((-4.5, 0, 2.3), (1.9, 1.3, 1.9)), collider((4.5, 0, 2.5), (1.8, 1.7, 1.9)), collider((-2.95, 0, 0.9), (1.5, 3.6, 1.8)), collider((2.8, 0, 0.9), (1.5, 3.6, 1.8)), collider((-0.5, 2.9, 0.35), (8.0, 0.8, 0.8)), collider((-3.75, -2.65, 0.35), (3.2, 0.9, 0.75)), collider(fire + UP * 0.85, (1.3, 1.3, 1.7))]}
    return o.done(mat(WOOD, wood) + mat(METAL, metal), reach=1.2, ground=0.02, shade=0.55)


# ---------------------------------------------------------------- 7 the rope workshop

def rope_workshop():
    """The bridge keeper's place: rope from the drum, a plank on the horse half cut through, spare planks with their holes already drilled."""
    rng = random.Random(607)
    wood, metal, fabric = [], [], []
    # drum
    mid, r = V((-2.75, 0.9, 1.95)), 1.35
    for s in (-1, 1):
        disc = []
        for i in range(4):
            x0, x1 = -r + i * r / 2, -r + (i + 1) * r / 2
            g = lambda x: math.sqrt(max(r * r - x * x, 0.05)) * 1.0
            m = (x0 + x1) / 2
            shape = [(x0 + 0.02, -g(x0)), (m, -g(m)), (x1 - 0.02, -g(x1)), (x1 - 0.02, g(x1)), (m, g(m)), (x0 + 0.02, g(x0))]
            tone = tint(OLD if (i, s) != (2, -1) else PALE, rng, 0.14)
            disc += o.plate(shape, 0.2, tone, 0.04, y=0.1)
        disc += o.plate([(-1.15, -0.17), (1.15, -0.17), (1.15, 0.17), (-1.15, 0.17)], 0.12, C["bark"], 0.02, y=-0.1)
        wood += put(disc, mid + V((s * 0.95, 0, 0)), yaw=90 * s, roll=30 + 25 * s)
    rows, x = [(0.5, -0.86)], -0.85
    while x < 0.8:
        rows += [(0.9, x + 0.02), (1.06, x + 0.12)]
        x += 0.24
    rows.append((0.5, 0.86))
    fabric += put(lathe(rows, C["rope"], 13, [mix(C["rope"], C["bark_dark"], 0.55) if i % 2 else tint(C["rope"], rng, 0.1) for i in range(len(rows))]), mid, pitch=90, yaw=90)
    wood.append(limb([(mid.x - 1.55, mid.y, mid.z, 0.13), (mid.x + 1.5, mid.y, mid.z, 0.13)], sides=7, steps=1, depth=0.05))
    for s in (-1, 1):  # forked branches carry the axle
        x = mid.x + s * 1.35
        wood += [limb([(x + 0.1 * s, mid.y + 0.95, -0.7, 0.19), (x, mid.y + 0.12, 1.75, 0.15), (x, mid.y - 0.32, 2.55, 0.1)], sides=6, steps=2, seed=s), limb([(x + 0.1 * s, mid.y - 0.95, -0.7, 0.19), (x, mid.y - 0.12, 1.75, 0.15), (x, mid.y + 0.3, 2.45, 0.1)], sides=6, steps=2, seed=s + 3)]
        fabric.append(wrap((x, mid.y, 1.72), 0.2, rng, 2, 0.07, (1, 0, 0)))
    wood += [beam(mid + V((-1.58, 0, 0)), mid + V((-1.58, -0.5, 0.55)), 0.13, C["bark"], bevel=0), rod(mid + V((-1.5, -0.5, 0.55)), mid + V((-1.72, -0.5, 0.55)), 0.09, PALE, 6)]
    fabric.append(k.tube([(mid.x + 0.35, mid.y - 1.0, mid.z - 0.3, 0.11), (mid.x + 0.38, mid.y - 1.25, 0.8, 0.11), (mid.x + 0.5, mid.y - 1.7, 0.13, 0.11), (mid.x + 1.2, mid.y - 2.2, 0.1, 0.11), (mid.x + 0.5, mid.y - 2.95, 0.1, 0.11), (mid.x - 0.6, mid.y - 2.7, 0.1, 0.11), (mid.x - 0.5, mid.y - 2.0, 0.13, 0.11), (mid.x + 0.5, mid.y - 2.2, 0.3, 0.11), (mid.x + 0.9, mid.y - 2.85, 0.28, 0.11), (mid.x + 0.1, mid.y - 2.95, 0.3, 0.11), (mid.x - 0.75, mid.y - 2.6, 0.24, 0.11), (mid.x - 1.1, mid.y - 2.95, 0.1, 0.11)], C["rope"], sides=5, steps=3))
    # eye splice at the end, three strands still open
    end = V((mid.x - 1.1, mid.y - 2.95, 0.1))
    fabric += [k.tube([(*end, 0.05), (*(end + V((-0.3, 0.1 * (q - 1) + 0.02, 0.08))), 0.045), (*(end + V((-0.6, 0.26 * (q - 1), 0.02))), 0.035)], tint(C["rope"], rng, 0.1), sides=3, steps=2) for q in range(3)]
    # saw horse
    hx, hy, top = (0.75, 2.9), -1.1, 1.72
    for x in hx:
        for s in (-1, 1):
            wood.append(beam((x, hy + s * 0.85, -0.5), (x + 0.02, hy - s * 0.5, 2.45), 0.2, tint(OLD, rng, 0.12), depth=0.28, bevel=0, crook=0.05))
        wood.append(beam((x + 0.16, hy - 0.66, 0.5), (x + 0.16, hy + 0.66, 0.5), 0.12, C["bark"], bevel=0))
    wood.append(limb([(0.6, hy, 1.24, 0.12), (3.05, hy, 1.24, 0.12)], sides=6, steps=1))
    cut = 3.5
    fresh = mix(C["canvas"], (1, 0.93, 0.76), 0.22)
    def plank_(x0, x1, z0, z1, c, y=0.47):
        return make([(x, hy + q * y, z) for x in (x0, x1) for q, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], c, name="Plank")
    wood += [plank_(-0.3, cut - 0.03, top, top + 0.3, mix(fresh, OLD, 0.25)), plank_(cut + 0.03, 4.3, top, top + 0.3, mix(fresh, OLD, 0.25)), make([(x, hy + y, z) for x in (cut - 0.05, cut + 0.05) for y, z in ((0.0, top + 0.02), (0.46, top + 0.02), (0.46, top + 0.28))], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], fresh)]
    def hole(p):
        return make([(p[0] + math.cos(q / 7 * TAU) * 0.1, p[1] + math.sin(q / 7 * TAU) * 0.1, p[2]) for q in range(7)], [tuple(range(7))], C["soot"], face_out=(0, 0, 1))
    wood += [hole((0.0, hy + q * 0.27, top + 0.308)) for q in (-1, 1)]
    blade = [(-1.2, 0.1), (0.95, -0.2), (1.0, 0.16), (-1.2, 0.6)]
    blade = o.plate(blade, 0.05, C["metal"], 0.0)
    metal += put(blade, (cut, hy - 0.3, top + 0.02), yaw=90, roll=0)
    metal = put(metal, (0, 0, 0))
    grip = [box((0, 0, 0), (0.13, 0.5, 0.78), C["bark"], (18, 0, 0), bevel=0.04), box((0, 0.06, 0.1), (0.15, 0.2, 0.34), SHADOW, (18, 0, 0), bevel=0)]
    wood += put(grip, (cut, hy - 1.56, top + 0.36))
    dustheap = lathe([(0.46, 0.0), (0.3, 0.06), (0.13, 0.13), (0, 0.15)], fresh, 9, [mix(fresh, C["earth"], 0.5), fresh, worn(fresh), worn(fresh)])
    o.warp([dustheap], lambda p: V((p.x * (1.1 + 0.3 * noise.noise(p * 3)), p.y * 1.35, p.z)))
    wood += put(dustheap, (cut, hy - 0.1, 0))
    # rack with spare planks
    for i, x in enumerate((-0.35, 4.1)):
        wood.append(limb([(x, 2.45, -0.8, 0.2), (x + 0.08, 2.5, 2.3, 0.17), (x - 0.05, 2.45, 4.75 - 0.3 * i, 0.12)], sides=7, steps=2, seed=i))
        wood.append(limb([(x, 1.35, -0.6, 0.14), (x + 0.03, 2.35, 2.6, 0.11)], sides=6, steps=1, seed=i + 3))
    wood += [limb([(-0.7, 2.3, 3.72, 0.13), (1.9, 2.28, 3.62, 0.14), (4.32, 2.3, 3.7, 0.12)], sides=6, steps=2, seed=6), limb([(-0.5, 1.3, 0.1, 0.15), (4.3, 1.3, 0.1, 0.15)], sides=6, steps=1, seed=7)]
    fabric += [wrap((x, 2.38, 3.7), 0.22, rng, 2, 0.08, (1, 0.2, 0)) for x in (-0.33, 4.05)]
    for i, (x, long, lean_, tone) in enumerate(((0.25, 4.9, 0.8, None), (1.2, 5.25, 1.2, PALE), (2.2, 4.75, 0.6, None), (3.55, 5.05, -5, None))):
        a, b = V((x, 1.52, 0.12)), V((x + 0.02 * lean_, 2.14, 0.12)) + UP * 0
        up = V((math.sin(math.radians(lean_)), 0.185, 1)).normalized()
        p = V((x, 1.46, 0.2))
        plank = board(p, p + up * long, 0.82, 0.26, rng, tone)
        wood.append(plank)
        side = V((1, 0, -up.x)).normalized()
        out = up.cross(side).normalized()
        out = -out if out.y > 0 else out
        for t in (0.35, long - 0.35):
            for q in (-0.2, 0.2):
                c_ = p + up * t + side * q + out * 0.185
                wood.append(make([c_ + side * math.cos(w / 6 * TAU) * 0.085 + up * math.sin(w / 6 * TAU) * 0.085 for w in range(6)], [tuple(range(6))], C["soot"], face_out=out))
    fabric.append(coil((3.98, 2.25, 2.6), 0.36, rng, 7, 0.07, pitch=84, tall=1.75, cells=12))
    # tool bag of waxed canvas
    bag = []
    rows = [(0.95, 0.48, 0.0), (1.02, 0.55, 0.25), (0.98, 0.5, 0.7), (0.98, 0.5, 0.71), (0.9, 0.38, 0.95), (0.8, 0.3, 0.93), (0.75, 0.24, 0.55)]
    canvas = mix(mix(C["canvas"], C["teal_deep"], 0.3), C["bark"], 0.25)
    verts, paints = [], []
    for i, (w, d, z) in enumerate(rows):
        for q in range(12):
            a = q / 12 * TAU
            cx, cy = math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)), math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a))
            verts.append((cx * w * 0.8, cy * d * 0.9, z + 0.07 * math.sin(a * 2 + i) * (i in (2, 3, 4, 5))))
            paints.append([mix(canvas, C["earth"], 0.5), canvas, canvas, mix(C["rust"], C["bark"], 0.4), mix(C["rust"], C["bark"], 0.4), C["bark_dark"], C["soot"]][i])
    faces = [(i * 12 + q, i * 12 + (q + 1) % 12, (i + 1) * 12 + (q + 1) % 12, (i + 1) * 12 + q) for i in range(6) for q in range(12)] + [tuple(range(12))[::-1], tuple(range(72, 84))]
    bag.append(make(verts, faces, canvas, paints, name="Bag"))
    bag += [k.tube([(-0.45, s * 0.42, 0.75, 0.05), (-0.25, s * 0.5, 1.35 - 0.3 * (s > 0), 0.05), (0.25, s * 0.5, 1.35 - 0.3 * (s > 0), 0.05), (0.45, s * 0.42, 0.75, 0.05)], C["rust"], sides=4, steps=2) for s in (-1, 1)]
    place = (-0.75, -2.15, -0.06)
    fabric += put(bag, place, yaw=-16)
    wood += put(mallet((-0.3, 0.05, 0.35), 20, 8, long=1.0, size=0.85) + [rod((0.2, 0, 0.5), (0.34, 0.05, 1.5), 0.07, PALE, 5)], place, yaw=-16)
    metal += put([rod((0.02, 0.1, 0.5), (-0.02, 0.12, 1.45), 0.075, C["steel"], 6, 0.02)], place, yaw=-16)
    dust(wood, 0, 1.0, amount=0.4)
    ANCHORS["rope_workshop"] = {"anchors": {"saw": anchor((cut - 0.3, -2.9, 0), (0, 1, 0)), "drum": anchor(mid), "rope": anchor((-2.2, -1.5, 0.1)), "rack": anchor((1.9, 1.4, 2.5), (0, -1, 0))},
                                "colliders": [collider((mid.x, mid.y, 1.65), (3.0, 2.7, 3.3)), collider((2.0, hy, 1.0), (4.6, 1.2, 2.0)), collider((1.9, 2.0, 2.5), (5.2, 1.3, 5.0)), collider((-0.75, -2.15, 0.5), (1.6, 0.9, 1.0), (0, -16, 0))]}
    return o.done(mat(WOOD, flat(wood)) + mat(METAL, flat(metal)) + mat(FABRIC, flat(fabric)), reach=1.1, ground=0.02, shade=0.52)


# ---------------------------------------------------------------- 8 the cave kit

def cave_kit():
    """Who goes in takes a lamp and hangs it back: three places, two lamps are out. Rope for the way, a slate with the passage so far."""
    rng = random.Random(608)
    wood, metal, glow = [], [], []
    for i, (x, h) in enumerate(((-2.45, 5.05), (1.55, 5.0))):
        wood.append(limb([(x, 1.15, -0.9, 0.25), (x + 0.1 * (1 - 2 * i), 1.1, 2.2, 0.2), (x - 0.02, 1.15, h, 0.15)], sides=7, steps=2, seed=i + 2))
        wood.append(limb([(x, 1.1, 3.25, 0.1), (x, 0.1, 4.05, 0.1), (x, -0.85, 4.6, 0.08)], sides=6, steps=2, seed=i))
        wood.append(limb([(x, 1.55, 5.18, 0.1), (x, -1.45, 4.5, 0.09)], sides=6, steps=1, seed=i + 7))
        wood.append(wrap((x, 1.12, 4.85), 0.17, rng, 3, 0.07))
    sheets = ((-2.95, -1.25, mix(C["steel"], C["metal"], 0.4), 0.0), (1.99 - 1.72, 1.99, mix(C["steel"], C["metal"], 0.25), 0.0), (-1.38, 0.42, mix(C["rust"], C["steel"], 0.35), 0.06))
    for x0, x1, tone, lift in sheets:  # corrugated sheets from a landing crate, the middle one is the oldest
        n = 14
        grid = [[V((x0 + (x1 - x0) * q / n, y - (0.1 if lift else 0) * (h == 0), 5.38 - 0.2 * (1.65 - y) - 0.055 * (1.65 - y) ** 1.5 * 0.4 + lift + (0.055 if q % 2 else -0.055))) for h, y in enumerate((-1.62, 0.0, 1.65))] for q in range(n + 1)]
        metal.append(cloth(grid, 0.05, tone, lambda t, h, tone=tone: mix(tone, C["rust"], (0.55 if h == 0 else 0.3 if h == 1 else 0.08) * (0.5 + 0.5 * math.sin(t * 17) ** 2))))
    for y in (-1.15, 1.35):  # battens hold them against the wind
        z = 5.38 - 0.2 * (1.65 - y) - 0.022 * (1.65 - y) ** 1.5 + 0.17
        wood.append(limb([(-2.93, y, z, 0.07), (-0.4, y, z + 0.05, 0.075), (1.97, y, z, 0.065)], sides=5, steps=1))
    # bar with three hooks, soot-black ring where a lamp belongs
    wood.append(limb([(-2.75, 0.85, 3.62, 0.13), (-0.4, 0.8, 3.55, 0.14), (1.85, 0.85, 3.62, 0.12)], sides=7, steps=2, seed=12))
    hooks = (-1.7, -0.45, 0.8)
    for x in hooks:
        metal.append(k.tube([(x, 0.72, 3.66, 0.045), (x, 0.55, 3.72, 0.045), (x, 0.4, 3.55, 0.045), (x, 0.36, 3.3, 0.045), (x, 0.2, 3.22, 0.045), (x, 0.12, 3.36, 0.04)], C["steel"], sides=5, steps=2))
        metal.append(box((x, 0.68, 3.56), (0.3, 0.07, 0.3), C["paint"], bevel=0))
    # the lamp that is left
    p = V((hooks[2], 0.22, 2.0))
    dark = C["metal_dark"]
    metal += put([lathe([(0.34, 0), (0.37, 0.08), (0.3, 0.2), (0.24, 0.22)], dark, 9, [dark, C["steel"], C["paint"], dark]), lathe([(0.27, 0.82), (0.34, 0.86), (0.24, 1.0), (0.1, 1.08), (0.1, 1.14), (0, 1.15)], C["paint"], 9, [dark, C["steel"], C["paint"], C["paint"], dark, dark])] + [rod(at(a, 0.27, 0.18), at(a, 0.28, 0.86), 0.03, C["steel"], 4) for a in (45, 135, 225, 315)], p)
    metal.append(k.tube([(p.x - 0.3, p.y, p.z + 0.9, 0.03), (p.x - 0.2, p.y, p.z + 1.2, 0.03), (p.x, p.y, p.z + 1.27, 0.03), (p.x + 0.2, p.y, p.z + 1.2, 0.03), (p.x + 0.3, p.y, p.z + 0.9, 0.03)], C["steel"], sides=4, steps=2))
    glow += mat(GLOW, put([lathe([(0.14, 0.2), (0.21, 0.4), (0.19, 0.66), (0.1, 0.84)], C["lamp"], 8, [mix(C["lamp"], C["paint"], 0.4), C["lamp"], mix(C["lamp"], (1, 1, 0.9), 0.3), C["lamp"]])], p))
    # chest: boards, iron straps, the lid does not close over a strap
    cx, cy, w, d, h = -0.75, 0.05, 2.9, 1.5, 1.25
    chest = [box((0, 0, 0.12 + 0.42 * (i + 0.5)), (w - 0.05 * (i % 2), d, 0.41), tint(mix(C["wood"], C["teal_deep"], 0.25), rng, 0.1), (0, 0, 0), bevel=0.03, crook=0.02, seed=i) for i in range(3)]
    chest += [box((sx * (w / 2 - 0.2), sy * (d / 2 - 0.2), 0.0), (0.3, 0.3, 0.4), C["bark_dark"], bevel=0) for sx in (-1, 1) for sy in (-1, 1)]
    wood += put(chest, (cx, cy, 0), yaw=2)
    lid = [(-d / 2 - 0.08, 0.0), (-d / 2 - 0.08, 0.14), (-d * 0.34, 0.25), (d * 0.34, 0.27), (d / 2 + 0.05, 0.16), (d / 2 + 0.05, 0.0)]
    verts = [(x, y, z) for x in (-w / 2 - 0.08, w / 2 + 0.08) for y, z in lid]
    top = make(verts, [(0, 1, 2, 3, 4, 5)[::-1], (6, 7, 8, 9, 10, 11)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], mix(C["wood"], C["teal_deep"], 0.15), [worn(mix(C["wood"], C["teal_deep"], 0.15)) if i % 6 in (1, 4) else mix(C["wood"], C["teal_deep"], 0.15) for i in range(12)])
    wood += put(top, (cx, cy, 1.4), yaw=2, pitch=3)
    straps = []
    for x in (-0.95, 0.95):
        straps += [box((x, -d / 2 - 0.03, 0.75), (0.2, 0.08, 1.25), dark, bevel=0)]
        straps += [beam((x, a[0], a[1] + 1.43), (x, b[0], b[1] + 1.43), 0.2, dark, depth=0.07, bevel=0) for a, b in zip(lid[1:4], lid[2:5])]
    straps += [box((0, -d / 2 - 0.1, 1.38), (0.42, 0.12, 0.46), C["steel"], bevel=0.03), k.tube([(-0.12, -d / 2 - 0.18, 1.2, 0.035), (-0.1, -d / 2 - 0.24, 0.98, 0.035), (0.1, -d / 2 - 0.24, 0.98, 0.035), (0.12, -d / 2 - 0.18, 1.2, 0.035)], C["steel"], sides=4, steps=2)]
    metal += put(straps, (cx, cy, 0), yaw=2)
    # rope hank on the right post, its end goes to a ring on the ground: start of the guide line
    peg = V((1.55, 0.85, 3.1))
    wood += [rod((1.55, 1.1, 3.1), (1.55, 0.35, 3.25), 0.075, PALE, 5)]
    line = mix(C["paint"], C["canvas"], 0.86)
    loops = []
    for i in range(81):  # five rings over the peg, each hangs a little different
        a, ring = i / 16 * TAU, i // 16
        loops.append((peg.x + math.sin(a) * (0.4 + 0.045 * math.sin(ring * 2.3)), 0.74 - 0.0055 * i, 2.36 + 0.06 * math.sin(ring * 1.7) + math.cos(a) * 0.82, 0.055))
    wood.append(k.tube(loops, line, sides=4, steps=1))
    # slate with the scratched passage
    sw, sh = 1.35, 1.75
    rim = [(-sw / 2, 0.02), (-sw * 0.1, -0.03), (sw / 2, 0.05), (sw / 2 + 0.04, sh * 0.55), (sw / 2 - 0.1, sh), (-sw * 0.15, sh + 0.06), (-sw / 2 - 0.03, sh * 0.9), (-sw / 2 + 0.03, sh * 0.4)]
    black = mix(C["rock_dark"], C["metal_dark"], 0.6)
    black = tuple(q * 0.62 for q in black)
    slate = o.plate(rim, 0.13, black, 0.04)
    chalk = mix(C["metal"], (1, 1, 1), 0.35)
    def scratch(points, wide=0.03):
        out = []
        for (x0, z0), (x1, z1) in zip(points, points[1:]):
            q = V((x1 - x0, 0, z1 - z0))
            n = V((-q.z, 0, q.x)).normalized() * wide
            out.append(make([V((x0, -0.14, z0)) - n, V((x1, -0.14, z1)) - n, V((x1, -0.14, z1)) + n, V((x0, -0.14, z0)) + n], [(0, 1, 2, 3)], tint(chalk, rng, 0.08), face_out=(0, -1, 0)))
        return out
    walls = [[(-0.34, 0.12), (-0.28, 0.3), (-0.33, 0.46), (-0.52, 0.62), (-0.55, 0.86), (-0.44, 1.02), (-0.33, 1.2), (-0.4, 1.38), (-0.36, 1.56)],
             [(-0.06, 0.12), (-0.02, 0.32), (0.1, 0.46), (0.3, 0.5), (0.5, 0.64), (0.54, 0.84), (0.42, 0.98), (0.36, 1.12), (0.42, 1.24)],
             [(-0.14, 1.54), (-0.18, 1.34), (-0.1, 1.14), (-0.12, 0.98), (0.0, 0.84), (0.14, 0.9), (0.16, 1.06), (0.2, 1.26)]]
    for w_ in walls:
        slate += scratch(w_, 0.02)
    slate += scratch([(0.14, 1.27), (0.47, 1.24)], 0.03) + scratch([(0.2, 1.33), (0.42, 1.32)], 0.02)  # fallen in
    for q in ((-0.2, 0.2, -0.17, 0.3), (-0.15, 0.4, -0.16, 0.5), (-0.24, 0.6, -0.27, 0.7), (-0.27, 0.8, -0.25, 0.9), (-0.24, 1.0, -0.23, 1.1), (-0.27, 1.22, -0.29, 1.32)):
        slate += scratch([q[:2], q[2:]], 0.014)  # the way walked
    slate += scratch([(-0.47, 0.82), (-0.42, 0.85), (-0.38, 0.82), (-0.34, 0.85)], 0.012) + scratch([(-0.47, 0.75), (-0.42, 0.78), (-0.38, 0.75), (-0.34, 0.78)], 0.012)  # water
    metal += put(slate, (2.15, -0.25, 0.12), yaw=14, pitch=-13)
    wood += [limb([(1.5, -0.1, 0.02, 0.13), (2.75, 0.18, 0.02, 0.12)], sides=5, steps=1), rod((2.3, 1.05, -0.3), (2.22, 0.2, 1.55), 0.07, C["bark"], 5)]
    dust(wood, 0, 1.0, amount=0.45)
    ANCHORS["cave_kit"] = {"anchors": {"lamp": anchor(p + UP * 0.5), "take": anchor((-0.3, -1.6, 0), (0, 1, 0)), "hook_1": anchor((hooks[0], 0.2, 3.25)), "hook_2": anchor((hooks[1], 0.2, 3.25)), "chest": anchor((cx, cy, 1.75), (0, -1, 0)), "slate": anchor((2.15, -0.35, 1.0), (0.24, -1, 0)), "rope": anchor((1.55, 0.3, 2.4))},
                           "colliders": [collider((cx, cy, 0.85), (3.0, 1.6, 1.7)), collider((-2.4, 1.1, 2.5), (0.5, 0.5, 5)), collider((1.5, 1.1, 2.5), (0.5, 0.5, 5)), collider((2.15, 0.0, 0.95), (1.5, 0.6, 1.9)), collider((-0.45, 0.0, 4.95), (5.0, 3.3, 0.5), (-14, 0, 0))]}
    return o.done(mat(WOOD, flat(wood)) + mat(METAL, flat(metal)) + glow, reach=1.0, ground=0.02, shade=0.52)


# ---------------------------------------------------------------- table, pictures, export

BUILD = {
    "village_pump": (village_pump, [WOOD, METAL, STONE]),
    "cook_place": (cook_place, [WOOD, STONE, GLOW]),
    "laundry_line": (laundry_line, [WOOD, FABRIC]),
    "trial_beds": (trial_beds, [WOOD, STONE, "leaves"]),
    "market_store": (market_store, [WOOD, FABRIC, STONE]),
    "boat_repair": (boat_repair, [WOOD, METAL]),
    "rope_workshop": (rope_workshop, [WOOD, METAL, FABRIC]),
    "cave_kit": (cave_kit, [WOOD, METAL, GLOW]),
}
FOOT = {"village_pump": (8, 6), "cook_place": (15, 12), "laundry_line": (13, 3), "trial_beds": (14, 10), "market_store": (9, 4.5), "boat_repair": (14, 7), "rope_workshop": (9, 6), "cave_kit": (6, 3.5)}
DUMMY = {name: (w / 2 + 1.7, 0.4, 0) for name, (w, d) in FOOT.items()}


def views(name, pieces):
    points = [q.co for ob in pieces.values() for q in ob.data.vertices]
    high = max(p.z for p in points)
    w, d = FOOT[name]
    size = max(w, d, high * 1.2)
    far = size * 1.18 + 4
    eye = lambda a, r, z: (math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r, z)
    mid = (0, 0, high * 0.42)
    return {"front": (eye(14, far, 5), mid, 34), "high": (eye(-24, far * 0.95, far * 0.72), (0, 0, high * 0.25), 34), "near": (eye(-30, far * 0.62, 5), (0, 0, high * 0.4), 30), "back": (eye(155, far, 6), mid, 34)}


def shoot(name, pieces, folder, only=None):
    v.scene_for(pieces, None, [DUMMY[name]])
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 960, 720
    for key, (eye, goal, lens) in views(name, pieces).items():
        if only and key not in only:
            continue
        for mode in ("color", "clay") if key in ("front", "high") else ("color",):
            for ob in [q for q in bpy.data.objects if q.type == "MESH"]:
                own = next((m for m, p in pieces.items() if p == ob), ob.name.split(".")[0])
                ob.data.materials.clear()
                ob.data.materials.append(v.look(own, mode))
                ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
            camera = scene.camera
            camera.data.lens = lens
            camera.location = eye
            camera.rotation_euler = (V(goal) - V(eye)).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(folder / f"{name}_{key}{'_clay' if mode == 'clay' else ''}.png")
            bpy.ops.render.render(write_still=True)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).parents[2] / "world" / "anchors" / "stage6_village.json"
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        function, kinds = BUILD[name]
        pieces = function()
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}"
            k.export(ob, folder / f"{ob.name}.json", {"material": v.ROBLOX[m]})
        points = [q.co for ob in pieces.values() for q in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        triangles = {m: len(ob.data.loop_triangles) for m, ob in pieces.items()}
        w, d = FOOT[name]
        over = [round(q, 2) for q in (-low[0] - w / 2, high[0] - w / 2, -low[1] - d / 2, high[1] - d / 2)]
        print("TOTAL", name, sum(triangles.values()), triangles, "z", round(low[2], 2), round(high[2], 2), "OUTSIDE" if max(over) > 0.02 else "inside", over)
        entry = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "footprint": [w, d], "top": round(high[2], 2), "deep": round(low[2], 2), "triangles": triangles, **ANCHORS[name]}
        known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        known[name] = entry
        file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
        if "--dry" not in arguments:
            shoot(name, pieces, folder, only)


if __name__ == "__main__":
    main()
