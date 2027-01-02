"""blender -b --factory-startup --python tools/model/toys.py -- OUT_DIR [names] [--dry] [--view=a,b] [--anchors=FILE]
OUT_DIR scene  renders the slide SL-01 put together from the pieces.

Kit for the ways people travel in Bubble Meadow: flumes, rope ways, steam launchers, air lifts (docs/STIL.md version 2).
The residents split fallen giants and hang ropes; the researchers add bands of steel, pulleys, valves.

Same table as quarter_hill.py. Front is -Y here = -Z in Roblox: downhill for a flume, along the rope for a zip, towards the goal for launchers and lifts.
Blender (x, y, z) arrives in Roblox as (-x, z, y). Anchors and boxes go to world/anchors/toys.json, or to FILE.
The steam launcher and the air lift are built by toys2.py (second version).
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
import geology as geo
import kit as k
import outpost as o
import quarter_hill as qh
import quarter_terraces as qt
import quarter_village as qv
import toys2
import zips2
from outpost import C, FABRIC, GLOW, METAL, bolts, box, cloth, dust, lathe, make, mat, put, recolor, rod, tint
from quarter_hill import TIMBER, UP, V, clamp, jar_lamp, mix, pole, rgb, shaded, shell
from quarter_village import OLD, anchor, at, collider, slope

TAU, ROCK = math.tau, "rock"
ROBLOX = {"timber": "Wood", "metal": "Metal", "fabric": "Fabric", "rock": "Slate", "glow": "Neon", "leaves": "SmoothPlastic"}
ANCHORS = {}
HEART = rgb(164, 140, 110)  # split wood, polished by everybody who slid over it
GROOVE = rgb(104, 84, 66)
ORANGE, BONE, GOLD = C["paint"], qt.BONE, qv.GOLD
MOSS, MOSS_TIP = mix(C["teal_deep"], C["olive"], 0.55), mix(C["olive"], rgb(178, 176, 96), 0.45)


def stone(at_, size, seed, **more):
    """geology.piece, but always with its skin outwards: about half of those stones come out inside-out and look black."""
    ob = geo.piece(at_, size, seed, **more)
    middle = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices)
    if sum(p.normal.dot(p.center - middle) * p.area for p in ob.data.polygons) < 0:
        ob.data.flip_normals()
    return ob


# ---------------------------------------------------------------- flume

# What it is: the trunk of a fallen giant, split, hollowed and worn smooth; a steel sheet from the outpost laps every joint like a roof tile.
INNER = ((-3.5, 2.0), (-3.34, 0.95), (-2.65, 0.16), (-1.1, 0.0), (1.1, 0.0), (2.65, 0.16), (3.34, 0.95), (3.5, 2.0))
OUTER = ((4.14, 1.88), (4.5, 0.62), (3.75, -0.78), (1.65, -1.5), (-1.55, -1.56), (-3.7, -0.82), (-4.46, 0.58), (-4.16, 1.9))
LOW = 1.56  # from the floor down to the underside


def station(y, z=0.0, slope_=0.0, wide=1.0, rim=1.0, thin=0.0, seed=0, rough=0.0):
    """One ring of the trough, upright to its floor. `slope_` = fall per stud, `rim` = share of the full height of the sides."""
    lean = math.atan(slope_)
    ring = []
    for i, (x, h) in enumerate(INNER + OUTER):
        outside = i >= len(INNER)
        high = h * rim if h > 0.2 else h
        x = x * wide
        if thin:  # the lower end lies inside the next piece
            x -= math.copysign(thin, x) * (abs(x) > 2)
            high += thin * (0.3 if not outside else 0.9 * (h < 0))
        if rough:
            q = V((x * 0.5, y * 0.33, seed * 3.7 + i))
            if outside:
                x += math.copysign(rough * 0.55 * noise.noise(q), x)
                high += rough * 0.5 * noise.noise(q + V((9, 0, 0)))
            elif h > 1.5:
                high += rough * 0.42 * noise.noise(q + V((0, 5, 0)))
        ring.append(V((x, y - high * math.sin(lean), z + high * math.cos(lean))))
    return ring


def trough(rings, seed, caps=(False, False), moss=0.5, lip=False):
    """`caps`: closed end faces (uphill, downhill); `lip`: the uphill one, across the whole section."""
    n = len(rings[0])
    half = len(INNER)
    verts = [p for ring in rings for p in ring]
    colors = []
    for p, j in ((p, j) for ring in rings for j, p in enumerate(ring)):
        long = noise.noise(V((p.x * 1.7, p.y * 0.16, seed * 2.3)))
        if j < half:
            streak = math.sin(j * 2.7 + seed * 1.3) * 0.16 + 0.12 * math.sin(p.y * 1.3 + j * 2.0 + seed)  # grain: every line along the trunk has its own tone
            c = mix(GROOVE, HEART, clamp(0.66 + 0.5 * long + streak - 0.45 * (j in (1, 6)) + 0.16 * (j in (3, 4))))
            c = mix(c, OLD, 0.45) if j in (0, half - 1) else c
        else:
            c = mix(C["bark_dark"], C["bark"], clamp(0.5 + 0.9 * long + 0.35 * (j % 2)))
            wet = noise.noise(V((p.x * 0.5, p.y * 0.3, seed + 4))) + (0.25 if j in (half + 1, n - 2) else -0.25) + moss - 0.5
            c = mix(c, MOSS, clamp(wet * 2.6, 0, 0.8))
            c = mix(c, OLD, 0.35) if j in (half, n - 1) else c
        colors.append(c)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)]
    for end, want in ((0, caps[0]), (len(rings) - 1, caps[1])):
        if want:
            quads = [(end * n + j, end * n + j + 1, end * n + n - 2 - j, end * n + n - 1 - j) for j in range(half - 1)]
            faces += [q if end else q[::-1] for q in quads]
    if lip:
        faces += [(j + 1, j, n - 1 - j, n - 2 - j) for j in range(half - 1)]
    ob = shell("Trough", verts, faces, colors)
    return mat(TIMBER, outward(ob, (0, rings[0][3].y * 0.5 + rings[-1][3].y * 0.5, 0), rings))


def outward(ob, _, rings):
    """Turns the skin so that the floor looks up."""
    ob.data.update()
    best = min(ob.data.polygons, key=lambda p: (abs(p.center.x) + abs(p.center.z - rings[len(rings) // 2][3].z) + 0.2 * abs(p.center.y - rings[len(rings) // 2][3].y)))
    if best.normal.z < 0:
        ob.data.flip_normals()
    return ob


def lap(a, b, seed=0):
    """Steel sheet round wood and all from ring a to ring b (downhill), on the inside polished by the riders, its lower edge thick enough to see.
    The wood inside ends with it: between inner and outer sheet lies a cap of end grain, in a run it disappears in the next piece."""
    n, half, thick = len(a), len(INNER), 0.07
    steel, dark = mix(C["steel"], C["metal"], 0.35), C["metal_dark"]

    def grown(ring):
        out = []
        for j, p in enumerate(ring):
            u, w = ring[j - 1], ring[(j + 1) % n]
            d = V((w.x - u.x, 0, w.z - u.z)).normalized()
            out.append(p + V((-d.z, 0, d.x)) * thick)
        return out

    verts = grown(a) + grown(b) + [p.copy() for p in b] + [p.copy() for p in b]
    colors = []
    for part in range(3):
        for j in range(n):
            worn = (0.9 if j in (3, 4) else 0.55 if j in (2, 5) else 0.2) if j < half else 0.0
            c = mix(mix(dark, C["rust"], 0.3 + 0.25 * math.sin(j * 2.1 + seed)), steel, worn) if j < half else mix(dark, C["rust"], clamp(0.25 + 0.3 * math.sin(j * 1.7 + seed + part)))
            colors.append(c if part < 2 else mix(c, C["soot"], 0.5))
    colors += [mix(mix(OLD, GROOVE, 0.55 if j % 3 else 0.2), C["soot"], 0.0 if j < half else 0.35) for j in range(n)]
    faces = [(s * n + j, s * n + (j + 1) % n, (s + 1) * n + (j + 1) % n, (s + 1) * n + j) for s in range(2) for j in range(n)]
    faces += [(3 * n + j, 3 * n + j + 1, 3 * n + n - 2 - j, 3 * n + n - 1 - j) for j in range(half - 1)]
    return mat(METAL, outward(shell("Lap", verts, faces, colors), None, (a, a, b)))


def strap(ring_a, ring_b, seed=0):
    """Narrow band round the bark only, hooked over both rims."""
    half = len(INNER)
    pick = [0] + list(range(half, 2 * half))
    n, verts = half, []
    side = lambda ring: [ring[(half + j) % (2 * half)] for j in range(half)]
    for ring, grow in ((ring_a, 0.0), (ring_a, 0.13), (ring_b, 0.13), (ring_b, 0.0)):
        pts = side(ring)
        for j, p in enumerate(pts):
            d = (pts[min(j + 1, n - 1)] - pts[max(j - 1, 0)]).normalized()
            verts.append(p + V((-d.z, 0, d.x)) * grow)
    faces = [(s * n + j, s * n + j + 1, (s + 1) * n + j + 1, (s + 1) * n + j) for s in range(3) for j in range(n - 1)]
    c = mix(C["metal_dark"], C["rust"], 0.45)
    ob = shell("Strap", verts, faces, [mix(c, C["steel"], 0.25 + 0.2 * math.sin(i * 1.9 + seed)) for i in range(len(verts))])
    ob.data.update()
    low = min(ob.data.polygons, key=lambda p: p.center.z + 9 * (abs(p.normal.y) > 0.5))
    if low.normal.z > 0:
        ob.data.flip_normals()
    return mat(METAL, ob)


def chain(rough_seed, side):
    """Floor 0 in the middle, joints at y = +4 (uphill) and -4."""
    s = rough_seed
    rings = [station(4.5, -0.07, seed=s), station(2.0, -0.02, seed=s, rough=1.0), station(-0.2, 0.0, seed=s, rough=1.0), station(-2.3, 0.0, seed=s, rough=1.0), station(-4.5, 0.0, thin=0.07, seed=s)]
    parts = trough(rings, s, lip=True)
    parts += lap([a.lerp(b, 0.32) + V((0, 0, 0.012)) for a, b in zip(rings[3], rings[4])], station(-5.45, 0.03), s) + strap(station(1.45, 0.0, seed=s, rough=0.9), station(0.95, 0.0, seed=s, rough=0.9), s)
    y = 2.9 if side < 0 else -1.2
    parts += mat(TIMBER, pole([(side * 4.1, y, 0.1, 0.62), (side * 5.15, y - 0.35, 0.55, 0.42)], C["bark"], 5, s))  # a sawn-off branch
    return parts


def flume_boxes(y0, y1):
    """Floor and two sides, straight."""
    long, mid = y0 - y1, (y0 + y1) / 2
    out = [collider((0, mid, -0.5), (6.4, long, 1.0), walk=True)]
    for s in (-1, 1):
        out.append(collider((s * 3.72, mid, 0.95), (0.8, long, 2.3), (0, 0, s * 9)))
    return out


def flume_straight(seed=3, side=-1, name="flume_straight"):
    parts = chain(seed, side)
    ANCHORS[name] = {"anchors": {"top": anchor((0, 4, 0), (0, 1, 0)), "end": anchor((0, -4, 0), (0, -1, 0)), "under": anchor((0, 0, -LOW))}, "colliders": flume_boxes(4.1, -4.1),
                     "note": "Downhill is -Z: CFrame.lookAt(middle of a and b, b) with the floor on the points, stretch = distance / 8. Steel laps 1.4 over the next piece; joints stay closed up to about 20 degrees of turn."}
    return shaded(parts, reach=2.0, shade=0.5, smooth=32)


def flume_straight_b():
    return flume_straight(11, 1, "flume_straight_b")


def arrow_board(p, rng, wide=3.0, high=2.1, lean=-4):
    """Bark board with an arrow down, painted on the side to the podium (+Y) only: the back stays plain."""
    parts, t = [], 0.1
    plank = [(-wide / 2, 0.42 * high), (-wide / 2 + 0.1, 0.0), (wide / 2 - 0.05, 0.06), (wide / 2, 0.45 * high)]
    upper = [(-wide / 2 + 0.06, 0.47 * high), (wide / 2 + 0.05, 0.5 * high), (wide / 2 - 0.12, high), (-wide / 2 - 0.04, 0.95 * high)]
    for outline, tone in ((plank, 0.1), (upper, -0.05)):
        n = len(outline)
        verts = [(x, y, z) for y in (-t, t) for x, z in outline]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        parts.append(mat(TIMBER, make(verts, faces, mix(OLD, C["bark_dark"], 0.35 + tone)))[0])
    a = high * 0.5
    shape = [((-0.27, a + 0.72), (0.25, a + 0.76), (0.27, a - 0.02), (-0.26, a)), ((-0.78, a + 0.02), (0.8, a - 0.04), (0.02, a - 0.86))]
    for piece in shape:
        parts.append(mat(TIMBER, make([(x, t + 0.035, z) for x, z in piece], [tuple(range(len(piece)))], ORANGE, [mix(ORANGE, C["canvas"], rng.uniform(0.05, 0.25)) for _ in piece], face_out=(0, 1, 0)))[0])
    for _ in range(7):
        rng.random()  # what comes after the board keeps its dice
    return put(parts, p, pitch=0, roll=lean)


def planks(x0, x1, y0, y1, top, count, rng, thick=0.3, odd=None, rag=0.16):
    """Boards side by side along Y, laid across X."""
    step, out = (y1 - y0) / count, []
    for i in range(count):
        y = y0 + step * (i + 0.5)
        a, b = x0 - rng.uniform(0, rag), x1 + rng.uniform(0, rag)
        c = C["canvas"] if i == odd else tint(mix(OLD, C["bark"], 0.25), rng, 0.13)
        out.append(box(((a + b) / 2, y, top - thick / 2), (b - a, step - 0.07, thick), c, (0, 0, rng.uniform(-0.6, 0.6)), bevel=0, crook=0.04, seed=i))
    return mat(TIMBER, out)


def rolled_mat(p, yaw, color, rng, long=1.7, r=0.34):
    """Slide mat of woven fibre, rolled and tied."""
    ob = lathe([(0, -long / 2), (r * 0.5, -long / 2), (r, -long / 2), (r, long / 2), (r * 0.5, long / 2), (0, long / 2)], color, 6, [C["bark_dark"], mix(color, C["bark_dark"], 0.6), color, mix(color, C["canvas"], 0.2), mix(color, C["bark_dark"], 0.6), C["bark_dark"]])
    ob.data.transform(Matrix.Translation(p) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "Y"))
    return mat(FABRIC, ob)


def flume_start():
    """Podium one steps up to, two posts with a grab bar, the arrow on top. The trough bends down to the first joint at the origin."""
    rng = random.Random(5)
    rings = [station(4.55, 0.3, 0.0, 1.03, 0.5, seed=5, rough=0.5), station(3.2, 0.3, 0.02, 1.02, 0.85, seed=5, rough=0.8), station(1.6, 0.2, 0.12, 1.0, 1.05, seed=5, rough=0.8), station(0.1, -0.02, 0.3, 1.0, 1.02, seed=5), station(-0.5, -0.24, 0.42, 1.0, 1.0, thin=0.07)]
    parts = trough(rings, 5, caps=(True, False), moss=0.55)
    parts += lap(station(0.55, 0.08, 0.27), station(-1.3, -0.56, 0.5), 2)
    top = 0.5
    parts += planks(-4.3, 4.3, 4.5, 9.5, top, 5, rng, odd=3)
    for x in (-3.3, 3.2):
        parts += mat(TIMBER, pole([(x, 9.3, 0.0, 0.34), (x + 0.1, 4.2, -0.02, 0.36)], C["bark"], 5, x))
        for y in (5.1, 8.9):
            parts += mat(TIMBER, pole([(x, y, 0.05, 0.3), (x * 1.06, y, -2.6, 0.24)], C["bark_dark"], 4, y))
    parts += mat(TIMBER, box((0.2, 9.95, 0.12), (4.6, 0.9, 0.3), tint(OLD, rng, 0.1), (3, 0, 1.5), bevel=0, crook=0.05))  # worn step at the back
    # posts beside the trough, grab bar with rope where the hands hold
    z_bar = 7.0
    heads = []
    for s in (-1, 1):
        foot, knee, head = V((s * 4.75, 3.9, -2.2)), V((s * 4.85, 3.7, 3.4)), V((s * 4.35, 3.5, 7.9 if s < 0 else 7.5))
        parts += mat(TIMBER, pole([(*foot, 0.46), (*knee, 0.38), (*head, 0.3)], C["bark"], 5, s * 2))
        parts += [qt.hoop((s * 4.42, 3.52, z_bar), (0, 0, 1), 0.4, high=0.3, sides=5)]
        parts += mat(METAL, put(lathe([(0.4, -0.16), (0.5, 0), (0.4, 0.16)], GOLD, 6), (s * 4.83, 3.7, 3.5)))  # narrow golden rings: usable
        heads.append(head)
    parts += mat(METAL, rod((-4.9, 3.3, z_bar - 0.03), (4.8, 3.3, z_bar + 0.03), 0.17, C["steel"], 6))
    for x in (-1.35, 1.3):
        ob = lathe([(0.2, -0.62), (0.28, -0.5), (0.27, 0.5), (0.2, 0.62)], C["rope"], 4, [C["bark_dark"], C["rope"], mix(C["rope"], C["bark_dark"], 0.3), C["bark_dark"]])
        ob.data.transform(Matrix.Translation((x, 3.3, z_bar)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
        parts += mat(FABRIC, ob)
    parts += mat(TIMBER, [o.beam((x, 3.22, z_bar + 0.1), (x + 0.1 * s, 3.22, z_bar + 2.0 + 0.12 * s), 0.22, C["bark"], bevel=0) for s, x in ((-1, -0.85), (1, 0.85))])  # battens behind the board
    parts += arrow_board((0, 3.42, z_bar + 0.5), rng)
    parts += jar_lamp((4.3, 3.1, 7.3), rng, 1.0, 0.5)
    # a low rail left, on the right a rest with rolled mats
    parts += qh.rope_rail([(-4.35, 9.2, top), (-4.5, 6.6, top), (-4.75, 4.2, top)], rng, 3.3, 0.15)
    parts += rolled_mat((3.75, 7.9, top + 0.36), 84, mix(C["canvas"], C["teal"], 0.45), rng) + rolled_mat((3.1, 7.7, top + 0.34), 96, mix(C["rust"], C["canvas"], 0.5), rng) + rolled_mat((3.45, 7.8, top + 0.92), 88, C["canvas"], rng)
    ANCHORS["flume_start"] = {
        "anchors": {"trough": anchor((0, 0, 0), (0, -1, 0)), "stand": anchor((0, 7, top), (0, -1, 0)), "lamp": anchor((4.3, 3.1, 6.1)), "sign": anchor((0, 3.3, z_bar + 1.5), (0, 1, 0)), "approach": anchor((0, 10.5, 0), (0, 1, 0))},
        # the entry step is level: every slope of a slide starts the ride, and this one threw people out backwards
        "colliders": [collider((0, 7.15, top - 0.5), (8.7, 5.3, 1.0), walk=True), collider((0, 10.24, 0.1), (5, 1.52, 0.3), walk=True), slope((0, 4.5, 0.3), (0, 1.6, 0.2), 6.6, 0.8), slope((0, 1.6, 0.2), (0, -0.2, -0.08), 6.4, 0.8)]
        + [collider((s * 3.8, 1.7, 0.9), (0.9, 4.6, 2.2)) for s in (-1, 1)] + [collider((s * 4.75, 3.7, 3.6), (0.8, 0.8, 7.8)) for s in (-1, 1)] + [collider((-4.5, 6.7, top + 1.7), (0.4, 5.0, 3.4))],
        "note": "Origin = first point of the slide (floor). The podium lies behind it (+Z) 0.5 above the origin and needs ground at 0 to -2."}
    return shaded(parts, reach=2.0, shade=0.52, smooth=36)


def moss_bed(rng):
    """Cushions of moss at the end of the run, pressed flat in the lane where everybody lands."""
    leaves = f.Skin(21)
    humps = [(V((-3.6, -9.3, 0)), 2.3, 1.15), (V((3.5, -9.0, 0)), 2.1, 1.0), (V((0.4, -10.9, 0)), 2.7, 0.95), (V((-2.2, -11.2, 0)), 2.0, 1.2), (V((2.9, -11.2, 0)), 2.0, 1.25), (V((4.7, -7.0, 0)), 1.5, 0.7), (V((-4.8, -7.0, 0)), 1.4, 0.6)]
    ground = lambda p: max(h * max(1 - ((V((p.x, p.y, 0)) - c).length / r) ** 2, 0) ** 0.7 for c, r, h in humps)
    nx, ny = 11, 7
    points, colors, keep_ = [], [], {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -6.0 + 12 * i / nx, -6.3 - 7.0 * j / ny
            x, y = x + 0.28 * math.sin(j * 2.1 + i), y + 0.25 * math.sin(i * 1.7 + j * 0.6)
            edge = math.hypot(x / 6.2, (y + 9.6) / 3.9)
            z = ground(V((x, y, 0))) * clamp((1.12 - edge) * 3.2) + 0.1 - 0.55 * clamp((edge - 0.82) * 4)
            keep_[(i, j)] = edge < 1.22
            points.append(V((x, y, z)))
            lane = clamp(1.2 - abs(x) / 1.7) * clamp((y + 11.5) / 1.5)
            deep = mix(MOSS, C["soot"], 0.35)
            c = mix(deep, mix(MOSS, MOSS_TIP, 0.75), clamp(z * 1.1 - 0.12 + 0.3 * noise.noise(V((x, y, 3)))) ** 1.3)
            colors.append(mix(c, mix(C["earth"], C["olive"], 0.5), 0.55 * lane))
    q = lambda i, j: j * (nx + 1) + i
    faces = []
    for i in range(nx):
        for j in range(ny):
            if all(keep_[(i + a, j + b)] for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))):
                tri = [(q(i, j), q(i + 1, j), q(i + 1, j + 1)), (q(i, j), q(i + 1, j + 1), q(i, j + 1))]
                faces += tri if (i + j) % 2 else [(q(i, j), q(i + 1, j), q(i, j + 1)), (q(i + 1, j), q(i + 1, j + 1), q(i, j + 1))]
    leaves.patch(points, faces, colors, UP, V((0, -9.5, -5)), 0.45)
    for i in range(42):
        a = i * 2.39996
        p = V((math.cos(a) * 5.0 * rng.uniform(0.72, 1.0), -9.6 + math.sin(a) * 3.1 * rng.uniform(0.75, 1.0), 0))
        if abs(p.x) < 2 and p.y > -10:
            continue
        p.z = ground(p) * 0.8 - 0.1
        leaves.leaf(p, f.polar(a + rng.uniform(-0.5, 0.5), rng.uniform(0.6, 1.1)), UP, rng.uniform(0.8, 1.5), 0.3, MOSS, mix(MOSS_TIP, C["dry"] if "dry" in C else C["canvas"], rng.uniform(0, 0.5)), V((0, -9.5, -4)), droop=0.25)
    return mat("leaves", leaves.object("Moss"))


def flume_end():
    """Comes in with a slope, levels out 1.2 below the joint, the sides run out as broken bark; then moss."""
    rng = random.Random(8)
    drop = 1.2
    rings = [station(0.5, 0.16, 0.45, seed=8), station(-1.4, -0.6, 0.36, 1.0, 1.0, seed=8, rough=0.8), station(-3.4, -1.05, 0.14, 1.04, 0.95, seed=8, rough=1.0), station(-5.4, -drop, 0.03, 1.12, 0.68, seed=8, rough=1.0), station(-7.1, -drop - 0.06, 0, 1.2, 0.34, seed=8, rough=0.6)]
    for j, d in ((0, -0.7), (7, 0.35), (8, 0.3), (15, -0.6), (3, -0.2), (4, 0.25)):  # splintered, not cut
        rings[-1][j].y += d
    parts = trough(rings, 8, caps=(False, True), moss=0.75)
    parts += strap(station(-4.3, -1.1, 0.09, 1.08, 0.83, seed=8, rough=0.9), station(-4.85, -1.14, 0.07, 1.1, 0.77, seed=8, rough=0.9), 4)
    parts += put(moss_bed(rng), (0, 0, -drop - 0.1))
    for s, y, size in ((-1, -2.2, (1.9, 2.3, 1.7)), (1, -3.0, (2.2, 1.8, 1.5)), (1, -12.9, (1.5, 1.2, 0.9))):  # wedged with stones
        parts += mat(ROCK, stone((s * 4.75, y, -drop - 0.15), size, int(40 + y * 3 + s), corners=4))
    ANCHORS["flume_end"] = {
        "anchors": {"trough": anchor((0, 0, 0), (0, 1, 0)), "ground": anchor((0, -6, -drop - 0.1)), "moss": anchor((0, -9.5, -drop + 0.5)), "leave": anchor((0, -14, -drop - 0.1), (0, -1, 0))},
        "colliders": [slope((0, 0.3, 0.12), (0, -1.6, -0.68), 6.4, 0.8), slope((0, -1.6, -0.68), (0, -3.6, -1.08), 6.6, 0.8), slope((0, -3.6, -1.08), (0, -7.0, -1.24), 7.2, 0.8)]
        + [slope((s * 3.9, 0.3, 2.0), (s * 4.1, -3.6, 0.8), 0.8, 2.2, walk=False) for s in (-1, 1)] + [collider((s * 4.25, -5.1, -0.9), (0.8, 3.0, 1.6)) for s in (-1, 1)],
        "note": "Origin = last point of the slide (floor). The level part lies 1.2 below it, so the ground belongs 1.3 below the last point. The moss has no box."}
    return shaded(parts, reach=1.8, shade=0.5, smooth=38)


def flume_trestle():
    """Three crooked poles under the trough. Its top (16) touches the underside, stretched in height only: thin cross pieces, nothing round."""
    rng = random.Random(13)
    bark = C["bark"]
    parts = mat(TIMBER, [
        pole([(-4.3, 0.5, -2.0, 0.5), (-3.75, 0.1, 7.0, 0.42), (-2.5, 0.0, 15.7, 0.34)], bark, 5, 1),
        pole([(4.1, 0.7, -2.0, 0.46), (3.0, 0.35, 7.6, 0.42), (2.7, 0.05, 15.8, 0.33)], tint(bark, rng, 0.14), 5, 2),
        pole([(0.5, 4.6, -2.0, 0.4), (0.25, 2.3, 7.5, 0.34), (-0.1, 0.45, 15.2, 0.26)], tint(bark, rng, 0.2), 4, 3),
        pole([(-4.3, 0.1, 15.62, 0.42), (0.2, 0.05, 15.52, 0.45), (4.2, 0.0, 15.68, 0.4)], mix(bark, OLD, 0.3), 5, 4),
        pole([(-4.6, -0.3, 6.2, 0.22), (4.1, 0.0, 7.0, 0.19)], OLD, 4, 5),
        pole([(-3.9, 0.4, 2.0, 0.2), (3.1, -0.2, 11.4, 0.16)], OLD, 4, 6)])
    for p, r in (((-3.72, 0.0, 6.35), 0.5), ((3.1, 0.15, 6.95), 0.5), ((-2.55, 0.0, 15.2), 0.44), ((2.72, 0.05, 15.3), 0.44)):
        parts += [qt.hoop(p, (0.1, 0, 1), r, high=0.3)]
    for i, (x, y) in enumerate(((-4.3, 0.5), (4.1, 0.7))):
        parts += mat(ROCK, stone((x + 0.5 * (1 if x < 0 else -1), y - 0.7, 0.05), (1.7, 1.3, 1.1), 60 + i, corners=2))
    ANCHORS["flume_trestle"] = {"anchors": {"top": anchor((0, 0, 16)), "foot": anchor((0, 0, 0))}, "colliders": [slope((s * 4.2, 0.5, 0), (s * 2.55, 0, 15.6), 0.9, 0.9, walk=False, drop=-0.45) for s in (-1, 1)],
                                "note": f"Top at 16 = underside of the trough = floor - {LOW} / cos(pitch). Height scale = (that height - ground) / 16, good from 0.25 to 2.5. X across the trough."}
    return shaded(parts, reach=2.5, shade=0.5, ground=0.05, smooth=36)


# ---------------------------------------------------------------- rope way

ROPE_AT = V((0, 1.6, 8.0))


def sheave(p, r, rng, cheeks=True, thick=0.3):
    """Grooved wheel, the rope lies on top at p. Axis along X."""
    p = V(p)
    c = p - UP * r
    steel = mix(C["steel"], C["metal"], 0.4)
    wheel = lathe([(0, -thick * 0.5), (r + 0.16, -thick), (r - 0.02, 0), (r + 0.16, thick), (0, thick * 0.5)], steel, 12, [C["metal_dark"], steel, C["metal"], steel, C["metal_dark"]])
    wheel.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    out = [wheel, rod(c - V((thick * 2.2, 0, 0)), c + V((thick * 2.2, 0, 0)), 0.17, C["metal_dark"], 6)]
    return out, c


def sling(p, rng, size=1.0, color=None):
    """Spare harness on its peg: two loops of webbing."""
    p, out = V(p), []
    for i, (w, h, c) in enumerate(((0.45, 1.9, color or C["canvas"]),)):
        rows = []
        for j in range(8):
            a = -math.pi / 2 + (j / 7) * TAU * 0.999 + math.pi
            q = V((math.cos(a) * w * (1 - 0.5 * math.sin(a)), 0.1 * i, math.sin(a) * h / 2 - h / 2)) * size
            rows.append([p + q + V((0, 0.16 * size, 0)), p + q - V((0, 0.16 * size, 0))])
        out.append(mat(FABRIC, cloth(rows, 0.05, c))[0])
    return out


def zip_mast():
    """Sheer legs over the landing, the rope runs over a wheel to a net of stones that keeps it tight; a winch of the researchers sits on one leg."""
    rng = random.Random(17)
    bark, dark, steel = C["bark"], C["metal_dark"], C["steel"]
    top = 0.45
    parts = planks(-3, 3, -3, 3, top, 7, rng, odd=1, rag=0.12)
    for x in (-2.3, 2.3):
        parts += mat(TIMBER, pole([(x, 2.9, 0.0, 0.3), (x, -2.9, -0.05, 0.32)], C["bark_dark"], 4, x))
    for x, y in ((-2.8, -2.7), (2.8, -2.7), (-2.8, 2.7), (2.8, 2.7)):
        parts += mat(TIMBER, pole([(x, y, top + 0.06, 0.27), (x, y, -2.2, 0.24)], C["bark_dark"], 4, x + y))
    parts += mat(TIMBER, [make([(x * w, y, top + 0.05) for x, y in ((-1, -2.6), (1, -2.6), (1, -2.35), (-1, -2.35))], [(0, 1, 2, 3)], mix(ORANGE, C["earth"], 0.2), face_out=UP) for w in (2.5,)])  # worn stripe at the edge where one lets go
    # legs cross above the wheel
    cross = V((0, 1.9, 11.2))
    for s in (-1, 1):
        foot = V((s * 4.3, 3.9, -2.0))
        d = cross + V((0, 0.34 * s, 0)) - foot
        tip = foot + d * (1.13 if s < 0 else 1.2)
        parts += mat(TIMBER, pole([(*foot, 0.62), (*(foot + d * 0.5 + V((s * 0.3, 0.12, 0))), 0.5), (*(foot + d), 0.38), (*tip, 0.24)], tint(bark, rng, 0.1), 6, s))
        parts += mat(ROCK, stone((s * 4.7, 3.1, 0.0), (1.9, 1.5, 1.2), 70 + s, corners=3) )
    parts += [qt.lashing(cross, (1, 0, 0.0), 0.64, 2, 0.24, 5), qt.lashing(cross + V((0, 0, -0.1)), (0, 0.2, 1), 0.68, 2, 0.2, 6)]
    parts += mat(TIMBER, pole([(-3.1, 2.95, 4.3, 0.22), (3.2, 3.0, 4.1, 0.24)], OLD, 5, 3))  # cross pole, the peg for the harness
    # wheel under the crossing
    wheel, c = sheave(ROPE_AT, 0.95, rng)
    parts += mat(METAL, wheel)
    for s in (-1, 1):
        x = s * 0.52
        side = [V((x, c.y + y, c.z + z)) for y, z in ((-0.42, -0.45), (0.42, -0.45), (0.5, 0.25), (0.3, 3.3), (-0.3, 3.3), (-0.5, 0.25))]
        thick = V((s * 0.1, 0, 0))
        parts += mat(METAL, make([p for p in side] + [p + thick for p in side], [tuple(range(6)), tuple(range(11, 5, -1))] + [(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)], ORANGE, [mix(ORANGE, C["rust"], 0.25 + 0.3 * (i % 3 == 0)) for i in range(12)]))
        parts += mat(METAL, bolts([(x + s * 0.1, c.y, c.z)], (s, 0, 0), 0.24, steel))
    # the rope goes on behind the wheel to the net of stones
    back, net = V((0, 2.55, 7.2)), V((0.1, 4.6, 4.3))
    parts += mat(FABRIC, [k.tube([(*(ROPE_AT + V((0, -0.5, 0.0))), 0.2), (*(ROPE_AT + V((0, 0.55, -0.15))), 0.2), (*(back + V((0, 0.25, 0))), 0.2), (*net, 0.2)], C["rope"], sides=5, steps=2)])
    parts += mat(ROCK, [stone(net + V(q), size, 80 + i, corners=3) for i, (q, size) in enumerate((((0.1, 0.1, -1.1), (1.7, 1.5, 1.3)), ((-0.35, 0.0, -2.0), (1.5, 1.6, 1.2)), ((0.55, 0.1, -2.1), (1.3, 1.3, 1.2))))])
    low = net + V((0.05, 0.05, -2.95))
    for i in range(6):
        d = at(60 * i + 15, 1)
        parts += mat(FABRIC, qh.twig([(*(net + d * 0.12 + UP * 0.1), 0.09), (*(net + d * 1.02 - UP * 1.15), 0.09), (*(net + d * 1.1 - UP * 2.15), 0.09), (*low, 0)], C["rope"]))
    parts += [qt.hoop(net - UP * 1.15, UP, 1.02, high=0.1, sides=6), qt.hoop(net - UP * 0.1, UP, 0.2, high=0.2)]
    # winch on the right leg with its crank, stays to the ground
    w = V((-3.55, 3.0, 2.7))
    drum = lathe([(0, -0.5), (0.5, -0.5), (0.28, -0.36), (0.28, 0.36), (0.5, 0.5), (0, 0.5)], dark, 7, [dark, steel, C["rope"], mix(C["rope"], C["bark"], 0.3), steel, dark])
    drum.data.transform(Matrix.Translation(w) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    parts += mat(METAL, [drum, box(w + V((0, 0.5, 0)), (1.3, 0.14, 1.0), dark, bevel=0), rod(w - V((0.75, 0, 0)), w + V((0.75, 0, 0)), 0.1, steel, 5), box(w + V((-0.78, -0.3, 0.3)), (0.1, 0.16, 1.1), steel, (45, 0, 0), bevel=0), rod(w + V((-0.8, -0.68, 0.68)), w + V((-1.35, -0.68, 0.68)), 0.11, ORANGE, 5)])
    parts += mat(FABRIC, [o.hang(w + V((0, 0.1, 0.25)), cross + V((-0.3, 0.3, -0.4)), 0.15, 0.06, C["rope"], 3, 2)])
    # no guy ropes: the net of stones holds the frame, and behind the mast the ground often falls away
    parts += sling((1.9, 2.75, 4.15), rng) + jar_lamp((3.0, 2.7, 4.2), rng, 0.95, 0.35)
    # a long strip of cloth shows the wind before one jumps
    tip = V((-0.82, 2.5, 12.6))
    rows = [[tip + V((0.55 * t * 3.4, 0.5 * t * 3.4, -0.35 * t * 3.4 + 0.2 * math.sin(t * 7))) + V((0, 0.1 * math.sin(t * 5), (0.38 - 0.22 * t) * q)) for q in (-1, 1)] for t in (0, 0.25, 0.5, 0.75, 1)]
    parts += mat(FABRIC, cloth(rows, 0.05, ORANGE, lambda t, q: mix(ORANGE, C["canvas"], 0.15 + 0.5 * t)))
    parts += mat(METAL, rod(cross + V((0, 0.1, -0.3)), tip + V((0, 0, 0.5)), 0.08, steel, 4))  # lashed in at the crossing
    ANCHORS["zip_mast"] = {
        "anchors": {"rope": anchor(ROPE_AT, (0, -1, 0)), "pad": anchor((0, 0, top), (0, -1, 0)), "lamp": anchor((3.0, 2.7, 3.2)), "winch": anchor(w, (0, -1, 0)), "approach": anchor((0, -4, 0), (0, -1, 0))},
        "colliders": [collider((0, 0, top - 0.5), (6.2, 6.2, 1.0), walk=True)] + [slope((s * 4.2, 3.8, 0), (0, 1.9, 11.2), 1.1, 1.1, walk=False, drop=-0.55) for s in (-1, 1)] + [collider((0.1, 4.7, 2.6), (2.2, 2.2, 3.0)), collider((0, 3.0, 4.2), (6.2, 0.5, 0.6))],
        "note": "Origin = middle of the standing place, the rope leaves to -Z. Anchor rope lies on top of the wheel, 8 above the ground and 1.6 behind the middle of the pad. Put a rope of up to 0.5 thickness there."}
    return shaded(parts, reach=2.2, shade=0.5, ground=0.04, smooth=36)


def zip_end():
    """Frame with a mattress of fibre rolls, the rope goes on through it to a rock hook behind."""
    rng = random.Random(23)
    parts = []
    y0 = 1.5
    for s in (-1, 1):
        parts += mat(TIMBER, [pole([(s * 3.3, y0 + 0.2, -2.0, 0.5), (s * 3.15, y0, 4.5, 0.44), (s * 2.7, y0 - 0.1, 9.0 + 0.5 * s, 0.34)], tint(C["bark"], rng, 0.1), 5, s), pole([(s * 2.9, y0 + 5.0, -1.5, 0.36), (s * 2.95, y0 + 0.3, 6.6, 0.27)], tint(C["bark"], rng, 0.15), 4, s + 3)])
        parts += [qt.hoop((s * 2.8, y0, 8.05), (0, 0.1, 1), 0.5, high=0.42, sides=5)]
        parts += mat(ROCK, stone((s * 3.6, y0 - 0.5, 0.0), (1.7, 1.4, 1.1), 90 + s, corners=3))
    parts += mat(TIMBER, pole([(-3.7, y0 - 0.05, 8.0, 0.36), (0, y0 - 0.1, 8.55, 0.42), (3.8, y0 - 0.05, 8.2, 0.33)], mix(C["bark"], OLD, 0.3), 5, 7))
    # eye of steel on the beam, three rubber discs in front take the last push
    eye = lathe([(0.24, -0.45), (0.52, -0.45), (0.52, 0.35), (0.24, 0.35)], C["steel"], 7, [C["metal_dark"], C["steel"], ORANGE, C["metal_dark"]])
    discs = lathe([(0.24, 0), (0.62, 0.05), (0.66, 0.3), (0.34, 0.4), (0.76, 0.52), (0.76, 0.76), (0.24, 0.84)], C["rubber"], 6, [C["rubber"], tint(C["rubber"], rng, 0.1), C["rubber"], C["soot"], C["rubber"], C["rubber"], C["soot"]])
    for ob, y in ((eye, y0 - 0.1), (discs, 0.05)):
        ob.data.transform(Matrix.Translation((0, y, 8.0)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    parts += mat(METAL, [eye, discs])
    hook = V((0, y0 + 9.0, 0.3))
    parts += mat(FABRIC, k.tube([(0, 0.0, 8.0, 0.2), (0, y0 + 0.6, 7.95, 0.2), (*hook, 0.2)], C["rope"], sides=4, steps=1)) + mat(ROCK, stone(hook - UP * 0.35, (2.3, 2.0, 1.5), 97, corners=4)) + mat(METAL, rod(hook - UP * 0.5, hook + V((0, 0.25, 0.7)), 0.17, C["rust"], 5))
    # mattress: four rolls of fibre in old canvas, dented in the middle
    for i in range(4):
        z, r = 1.75 + 1.42 * i, 0.78
        c = (C["canvas"], mix(C["canvas"], C["olive"], 0.35), mix(ORANGE, C["canvas"], 0.25), tint(C["canvas"], rng, 0.14))[i]
        dent = 0.28 if i in (1, 2) else 0.1
        verts, colors, faces = [], [], []
        xs = (-2.75, -2.5, -0.9, 0.9, 2.45, 2.72)
        for a, x in enumerate(xs):
            rr = r * (0.55 if a in (0, 5) else 1)
            for j in range(7):
                q = j / 7 * TAU
                verts.append(V((x, y0 - 1.05 + math.cos(q) * rr * 0.86 + dent * (a in (2, 3)) * (1 if math.cos(q) < 0 else 0.3), z - 0.12 * (a in (2, 3)) + math.sin(q) * rr)))
                colors.append(mix(c, C["bark_dark"], 0.45 if a in (0, 5) else 0.12 * (j % 2) + (0.15 if a in (2, 3) else 0)))
        for a in range(5):
            faces += [(a * 7 + j, a * 7 + (j + 1) % 7, a * 7 + 7 + (j + 1) % 7, a * 7 + 7 + j) for j in range(7)]
        faces += [tuple(range(7)), tuple(range(41, 34, -1))]
        parts += mat(FABRIC, make(verts, faces, c, colors))
    for x in (-1.75, 1.7):  # straps hold the rolls to the posts' back pole
        parts += mat(FABRIC, [box((x, y0 - 1.05 - 0.72, 3.9), (0.34, 0.07, 5.9), C["bark_dark"], bevel=0)])
    parts += mat(TIMBER, pole([(-3.5, y0 - 0.15, 1.5, 0.2), (3.5, y0 - 0.15, 1.3, 0.22)], OLD, 4, 9))
    ANCHORS["zip_end"] = {
        "anchors": {"rope": anchor((0, 0, 8.0), (0, -1, 0)), "land": anchor((0, -4, 0), (0, -1, 0)), "pad": anchor((0, y0 - 1.9, 3.9), (0, -1, 0))},
        "colliders": [collider((0, y0 - 0.95, 3.9), (5.6, 1.7, 5.9))] + [collider((s * 3.1, y0, 4.3), (0.9, 0.9, 9.0)) for s in (-1, 1)] + [slope((s * 2.9, y0 + 4.2, 0), (s * 2.95, y0 + 0.3, 6.6), 0.7, 0.7, walk=False, drop=-0.35) for s in (-1, 1)],
        "note": "Front (-Z) looks against the arriving rope. Anchor rope = end of the rope, 8 above the ground. The mattress begins 0.4 in front of the origin, so let the last stop lie at least 4 in front of it."}
    return shaded(parts, reach=2.0, shade=0.48, ground=0.04, smooth=42)


def zip_harness():
    """Two rollers on the rope, a bar for the hands, a belt and a seat of webbing. The origin lies on the rope, the body hangs 4 below."""
    rng = random.Random(27)
    steel, dark = C["steel"], C["metal_dark"]
    metal, soft = [], []
    for y in (-0.55, 0.55):
        w = lathe([(0, -0.15), (0.4, -0.15), (0.28, 0), (0.4, 0.15), (0, 0.15)], mix(steel, C["metal"], 0.4), 6)
        w.data.transform(Matrix.Translation((0, y, 0.5)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
        metal.append(w)
    for s in (-1, 1):  # cheek plates
        side = [(s * 0.22, y, z) for y, z in ((-0.95, 0.5), (-0.6, 0.86), (0.6, 0.86), (0.95, 0.5), (0.3, -0.72), (-0.3, -0.72))]
        both = [V(p) for p in side] + [V(p) + V((s * 0.07, 0, 0)) for p in side]
        metal.append(make(both, [tuple(range(6)), tuple(range(11, 5, -1))] + [(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)], ORANGE, [mix(ORANGE, C["rust"], 0.3 * (i % 2)) for i in range(12)]))
    metal += [rod((0, 0, -0.55), (0, 0, -1.4), 0.1, steel, 4), rod((-1.55, 0, -1.45), (1.55, 0, -1.45), 0.12, steel, 4)]
    for s in (-1, 1):
        grip = lathe([(0.12, -0.42), (0.21, -0.38), (0.2, 0.42), (0.12, 0.42)], C["rubber"], 5)
        grip.data.transform(Matrix.Translation((s * 1.15, 0, -1.45)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
        metal.append(grip)
    web, belt = mix(C["canvas"], C["bark"], 0.15), mix(ORANGE, C["canvas"], 0.25)

    def band(points, wide, color, across, thick=0.05):
        across = V(across) * wide / 2
        return cloth([[V(p) - across, V(p) + across] for p in points], thick, color)

    # padded belt that follows the waist, a little lower in front
    ring = [(0.82, -0.73), (1.21, -0.38), (1.21, 0.38), (0.82, 0.73), (-0.82, 0.73), (-1.21, 0.38), (-1.21, -0.38), (-0.82, -0.73), (0.82, -0.73)]
    soft.append(band([(x, y * (1 - 0.03 * (i % 2)), -4.3 + 0.08 * y) for i, (x, y) in enumerate(ring)], 0.5, belt, UP, 0.09))
    for s in (-1, 1):
        # one sling round the bar, a steel link, from there two straps to front and back of the belt, sewn on inside
        soft.append(make([(s * 0.78 + q * 0.13, y, z) for y, z in ((0.15, -1.45), (0.03, -2.42), (-0.15, -1.45)) for q in (-1, 1)], [(0, 1, 3, 2), (2, 3, 5, 4)], web, [mix(web, C["bark"], 0.25 * (i % 2)) for i in range(6)]))
        metal.append(box((s * 0.79, 0, -2.5), (0.42, 0.16, 0.2), steel, bevel=0))
        for y in (-0.68, 0.68):
            soft.append(make([(s * x + q * 0.12, v, z) for x, v, z in ((0.8, y * 0.08, -2.55), (0.72, y * 0.95, -4.0), (0.66, y * 0.99, -4.5)) for q in (-1, 1)], [(0, 1, 3, 2), (2, 3, 5, 4)], web, [mix(web, C["bark"], 0.25 * (i % 2)) for i in range(6)]))
        metal.append(box((s * 0.74, -0.54, -3.62), (0.34, 0.09, 0.2), ORANGE, (-20, 0, 0), bevel=0))  # slider to shorten it
        soft.append(make([(s * x + q * 0.26, y, z) for x, y, z in ((0.56, -0.68, -4.46), (0.6, -0.6, -4.97), (0.62, 0.0, -5.18), (0.6, 0.6, -4.97), (0.56, 0.68, -4.4)) for q in (-1, 1)], [(i, i + 1, i + 3, i + 2) for i in (0, 2, 4, 6)], web, [mix(web, C["bark"], 0.1 + 0.25 * (i % 2)) for i in range(10)]))
    metal.append(box((0, -0.8, -4.36), (0.56, 0.08, 0.4), steel, bevel=0))
    metal.append(box((0, -0.86, -4.36), (0.3, 0.06, 0.2), dark, bevel=0))
    parts = mat(METAL, metal) + mat(FABRIC, soft)
    ANCHORS["zip_harness"] = {"anchors": {"rope": anchor((0, 0, 0), (0, -1, 0)), "body": anchor((0, 0, -4), (0, -1, 0)), "hands": anchor((0, 0, -1.45))}, "colliders": [],
                              "note": "Hangs from the rope at the origin, travels to -Z. body = place of the HumanoidRootPart, 4 below the rope as ToyController moves it."}
    return shaded(parts, reach=0.7, shade=0.4, smooth=38)


# ---------------------------------------------------------------- steam launcher

def tread(points, color, z, rng, lift=0.035):
    return make([(x, y, z + lift) for x, y in points], [tuple(range(len(points)))], color, [mix(color, C["steel"], rng.uniform(0, 0.35)) for _ in points], face_out=UP)


def steam_launcher():
    """A round plate over a steam vent of the mountain: two footprints, arrows to the front, orange rim; behind it the vessel with gauge and valve."""
    rng = random.Random(31)
    dark, steel, bone = C["metal_dark"], C["steel"], BONE
    plate = mix(steel, C["metal"], 0.3)
    n = 16
    worn_orange = [mix(ORANGE, C["rust"], 0.2), ORANGE, mix(ORANGE, C["canvas"], 0.15), mix(ORANGE, C["soot"], 0.55)]
    metal = [lathe([(3.5, -0.9), (3.5, 0.3), (3.38, 0.46), (3.0, 0.46), (2.86, 0.02)], ORANGE, n, [dark, worn_orange[0], worn_orange[2], worn_orange[1], C["soot"]]),
             lathe([(2.84, 0.02), (2.76, 0.42), (2.68, 0.5), (0, 0.5)], plate, n, [C["soot"], dark, o.worn(plate), mix(plate, dark, 0.3)])]
    # black rubber mat with two worn soles, one foot ahead, and one long arrow out of it to the front
    metal.append(tread([(-1.15, 1.95), (-1.25, 0.1), (-1.0, -0.15), (1.0, -0.15), (1.25, 0.1), (1.15, 1.95)], C["rubber"], 0.5, rng, 0.03))
    recolor(metal[-1], lambda p, c: C["rubber"])
    sole = [(-0.26, 0.05), (-0.38, -0.3), (-0.3, -0.72), (0.02, -0.88), (0.3, -0.66), (0.3, 0.05)]
    heel = [(-0.24, 0.26), (0.26, 0.26), (0.22, 0.72), (-0.2, 0.72)]
    for s, y0 in ((-1, 1.05), (1, 0.78)):
        metal += [tread([(s * 0.55 + x * s + 0.1 * y * s, y + y0) for x, y in part], mix(BONE, C["earth"], 0.35), 0.5, rng, 0.06) for part in (sole, heel)]
    way = mix(ORANGE, C["canvas"], 0.1)
    metal += [tread([(-0.3, -0.3), (0.3, -0.3), (0.27, -1.35), (-0.27, -1.35)], way, 0.5, rng), tread([(-0.95, -1.3), (0.95, -1.3), (0.0, -2.3)], way, 0.5, rng)]
    for i in range(6):  # bolts hold the plate, slots let steam out
        a = 30 + 60 * i
        metal += put(lathe([(0.19, 0), (0.15, 0.13), (0, 0.13)], dark, 5), at(a, 2.4, 0.49))
        metal.append(tread([at(a + q, r)[:2] for q, r in ((20, 2.34), (40, 2.34), (39, 2.54), (21, 2.54))], C["soot"], 0.5, rng))
    for i in range(4):  # clamps on the rim, one was replaced
        a = 45 + 90 * i
        metal += put(box((0, 0, 0), (1.0, 0.55, 0.5), dark if i != 2 else mix(bone, dark, 0.3), bevel=0), at(a, 3.4, 0.35), yaw=a)
    # vessel behind, lying across
    c = V((0.35, 4.35, 1.35))
    vessel = lathe([(0, -1.85), (0.45, -1.72), (0.78, -1.3), (0.78, 1.3), (0.45, 1.72), (0, 1.85)], bone, 8, [mix(bone, C["earth"], 0.3), mix(bone, C["earth"], 0.15), bone, mix(bone, C["earth"], 0.1), mix(bone, C["earth"], 0.3), C["rust"]])
    vessel.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    metal.append(vessel)
    metal += [box(c + V((x, 0.05, -0.85)), (0.35, 1.25, 1.1), dark, bevel=0) for x in (-1.05, 1.05)]
    metal += [o.tube([c + V((1.1, -0.3, -0.55)), c + V((1.35, -1.0, -0.95)), (1.6, 2.85, 0.12)], 0.2, C["rubber"], 5, 2), o.tube([c + V((-1.35, -0.25, -0.4)), c + V((-1.7, -0.95, -0.9)), (-1.5, 2.95, 0.12)], 0.2, steel, 5, 2)]
    # gauge: big face to the player, needle in the orange part
    g = c + V((-0.55, -0.2, 1.75))
    metal += [rod(c + V((-0.55, 0, 0.6)), g, 0.13, steel, 5)]
    dial = [lathe([(0.64, -0.2), (0.74, 0.14), (0.6, 0.05), (0, 0.06)], dark, 8, [C["soot"], steel, mix(bone, dark, 0.3), (0.9, 0.88, 0.8)]),
            make([(math.cos(a) * r, math.sin(a) * r, 0.085) for a, r in ((0.05, 0.56), (0.5, 0.58), (1.0, 0.56), (1.0, 0.36), (0.05, 0.36))], [(0, 1, 2, 3, 4)], ORANGE, face_out=UP),
            make([(-0.14, -0.1, 0.11), (-0.02, -0.17, 0.11), (0.42, 0.3, 0.11)], [(0, 1, 2)], C["soot"], face_out=UP)]
    metal += put(dial, g, pitch=68)
    # valve wheel and the lever one pulls for the next jump
    v = c + V((0.75, -0.15, 1.35))
    metal.append(rod(c + V((0.75, 0, 0.6)), v, 0.14, dark, 5))
    ring = lathe([(0.68, -0.08), (0.6, 0.09), (0.47, -0.04), (0.68, -0.08)], ORANGE, 7, [mix(ORANGE, C["rust"], 0.5), ORANGE, C["rust"], mix(ORANGE, C["rust"], 0.5)])
    metal += put([ring] + [box((0, 0, 0), (1.15, 0.13, 0.08), C["rust"], (0, 0, 90 * i), bevel=0) for i in range(2)], v, pitch=28)
    metal += [o.tube([c + V((1.5, 0.1, 0.3)), c + V((1.95, 0.15, 0.7)), c + V((1.95, 0.1, 2.0))], 0.13, steel, 5, 2), lathe([(0.2, 0), (0.28, 0.1), (0.24, 0.35), (0, 0.42)], dark, 6)]
    put(metal[-1], c + V((1.95, 0.1, 1.95)))
    dust(metal, -0.2, 0.9, amount=0.35)
    lamp = mat(GLOW, put(lathe([(0.16, 0), (0.17, 0.16), (0, 0.24)], C["lamp"], 6), c + V((0.15, 0, 0.76))))
    # bed of hewn rock round the rim, level with the ground
    rocks = []
    m = 11
    verts, faces, colors = [], [], []
    for i in range(m):
        a = i / m * 360 + rng.uniform(-6, 6)
        far = rng.uniform(4.0, 4.7)
        for r, z, t in ((3.42, 0.24, 0.3), (far * 0.96, 0.16 + rng.uniform(-0.05, 0.12), 0.9), (far + 0.35, -0.9, 0.0)):
            verts.append(at(a, r, z))
            colors.append(mix(C["rock_dark"], C["rock_light"], t * rng.uniform(0.7, 1)))
    for i in range(m):
        j = (i + 1) % m
        faces += [(3 * i + q, 3 * i + q + 1, 3 * j + q + 1, 3 * j + q) for q in (0, 1)]
    rocks.append(make(verts, faces, C["rock"], colors, face_out=UP))
    rocks += [stone(at(a, r, z), size, 110 + i, corners=3) for i, (a, r, z, size) in enumerate(((150, 4.3, 0.2, (1.5, 1.2, 1.0)), (212, 4.2, 0.1, (1.1, 0.9, 0.7)), (18, 4.4, 0.15, (1.3, 1.1, 0.9))))]
    parts = mat(METAL, metal) + lamp + mat(ROCK, rocks)
    ANCHORS["steam_launcher"] = {
        "anchors": {"steam": anchor((0, 0, 0.5)), "stand": anchor((0, 0, 0.5), (0, -1, 0)), "vent": anchor(c + V((1.95, 0.1, 2.35))), "lamp": anchor(c + V((0.15, 0, 0.95)))},
        "colliders": [collider((0, 0, 0.0), (6.3, 3.3, 1.0), (0, a, 0), walk=True) for a in (0, 60, 120)] + [collider(c + V((0, 0, -0.1)), (3.7, 1.6, 2.6))],
        "note": "Arrows point to -Z: turn it to the goal. Round standing place of radius 2.9 at 0.5; rim to radius 3.5, rock to 4.7, vessel up to 5.2 behind. steam = middle of the plate, vent = small exhaust that may hiss."}
    return shaded(parts, reach=1.4, shade=0.48, smooth=36)


# ---------------------------------------------------------------- air lift

def streamer(p, long, wide, color, rng, blow):
    """Strip of light cloth that the draught holds up."""
    p, blow = V(p), V(blow)
    turn = rng.uniform(0, 180)
    rows = []
    for i in range(4):
        t = i / 3
        mid = p + UP * long * t + blow * t * t + at(turn, 0.22 * math.sin(t * 6 + turn))
        side = at(turn + 70 * t, wide / 2 * (1 - 0.6 * t))
        rows.append([mid - side, mid + side])
    return mat(FABRIC, cloth(rows, 0.04, color, lambda t, q: mix(color, C["canvas"], 0.1 + 0.45 * t)))


def air_lift():
    """Shaft of the old ventilation: the residents laid a ring of stones, the researchers put in a grating and a fan. Strips of cloth stand upright in the draught."""
    rng = random.Random(37)
    dark, steel = C["metal_dark"], C["steel"]
    top, n = 0.6, 16
    metal = [lathe([(3.76, -0.4), (3.66, top), (3.2, top), (3.18, -1.6)], dark, n, [dark, o.worn(dark), mix(dark, steel, 0.5), C["soot"]]),
             lathe([(3.2, -1.55), (0, -1.55)], C["soot"], n, [(0.05, 0.06, 0.07), (0.1, 0.13, 0.14)])]
    # grating: bars with broad tops, a cross below them
    count, r = 11, 3.24
    for i in range(count):
        x = (i + 0.5) / count * 2 * r - r
        h = math.sqrt(max(r * r - (abs(x)) ** 2, 0.1))
        w, c = 0.155, tint(mix(steel, C["metal"], 0.25), rng, 0.09)
        verts = [(x + a, y, z) for y in (-h, h) for a, z in ((-w, top - 0.02), (w, top - 0.02), (0, top - 0.5))]
        metal.append(make(verts, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], c, [c, c, C["soot"]] * 2))
    metal += [box((0, y, top - 0.12), (2 * math.sqrt(r * r - y * y), 0.16, 0.18), mix(ORANGE, C["rust"], 0.35), bevel=0) for y in (-1.5, 1.5)]
    # fan below
    for i in range(5):
        a = i * 72 + 10
        p0, p1, p2, p3 = at(a - 9, 0.5, -0.75), at(a + 12, 0.5, -1.05), at(a + 24, 2.95, -1.15), at(a - 4, 2.95, -0.7)
        metal.append(make([p0, p1, p2, p3], [(0, 1, 2, 3)], BONE, [dark, dark, mix(BONE, dark, 0.35), BONE], face_out=UP))
    metal.append(lathe([(0.55, -1.2), (0.55, -0.7), (0.3, -0.5), (0, -0.45)], ORANGE, 5, [dark, ORANGE, mix(ORANGE, C["canvas"], 0.2), ORANGE]))
    # wreath of stones with two ways in
    rocks = []
    spots = [20, 46, 70, 128, 152, 176, 201, 226, 312, 338, 0]
    for i, a in enumerate(spots):
        big = (1.0, 1.25, 0.85)[i % 3]
        rocks.append(stone(at(a + rng.uniform(-3, 3), 4.35 + 0.12 * (i % 2), 0.22), (1.15 * big, 1.75, 1.2 * big), 130 + i, turn=(rng.uniform(-6, 6), rng.uniform(-12, 4), a), corners=2))
    rocks += [stone((x, y, 0.02), (2.6, 1.3, 0.75), 150 + i, turn=(0, 0, 4 - 9 * i), corners=3) for i, (x, y) in enumerate(((0.1, 4.45), (-0.1, -4.4)))]
    # two poles lean out, strips stand up from a hoop
    parts, timber = [], []
    for s in (-1, 1):
        foot, knee, tip = V((s * 4.35, 0.9, -1.2)), V((s * 4.6, 1.0, 4.6)), V((s * 4.25, 0.9, 9.0 - 0.35 * (s > 0)))
        timber.append(pole([(*foot, 0.36), (*knee, 0.28), (*tip, 0.17)], tint(C["bark"], rng, 0.12), 5, s))
        parts.append(qt.hoop((s * 4.56, 0.98, 3.9), (0, 0, 1), 0.34, high=0.24))
        arm = V((s * 3.25, 0.45, 4.3))
        timber.append(pole([(s * 4.6, 1.0, 4.0, 0.15), (*arm, 0.11)], OLD, 4, s))
        parts += mat(METAL, put(lathe([(0.58, -0.07), (0.55, 0.09), (0.46, 0.0), (0.58, -0.07)], steel, 5), arm + V((-s * 0.45, -0.1, 0))))
        for i, long in enumerate((3.9, 3.0, 4.5)):
            q = arm + V((-s * 0.45, -0.1, 0.05)) + at(120 * i + 30, 0.5)
            parts += streamer(q, long, 0.42, (ORANGE, mix(C["canvas"], C["teal"], 0.5), C["canvas"])[(i + (s > 0)) % 3], rng, (-s * 0.25, 0.25, 0))
        if s > 0:
            parts += jar_lamp((s * 4.42, 0.75, 8.2), rng, 0.95, 0.4)
    metal += [box((-4.55, 0.55, 2.3), (0.75, 0.35, 1.05), C["olive"], (0, 0, 8), bevel=0), o.tube([(-4.55, 0.6, 1.8), (-4.5, 0.4, 0.8), (-3.9, 0.3, 0.35), (-3.6, 0.2, 0.1)], 0.09, C["rubber"], 4, 1)]  # switch box of the fan
    dust(rocks, -0.2, 0.7, amount=0.3)
    parts += mat(METAL, metal) + mat(ROCK, rocks) + mat(TIMBER, timber)
    ANCHORS["air_lift"] = {
        "anchors": {"air": anchor((0, 0, top), (0, -1, 0)), "shaft": anchor((0, 0, -1.3)), "lamp": anchor((4.42, 0.75, 7.0)), "exit": anchor((0, -8, 0), (0, -1, 0))},
        "colliders": [collider((0, 0, top - 0.5), (6.9, 3.7, 1.0), (0, a, 0), walk=True) for a in (0, 60, 120)] + [collider((s * 4.5, 0.95, 4.0), (0.7, 0.7, 9.0)) for s in (-1, 1)],
        "note": "Round grating of radius 3.6 at 0.6, free above it up to radius 3.2 (the hoops at 4.3 high reach to 2.3). Flat stones at front and back are the ways in; the stones have no boxes."}
    return shaded(parts, reach=1.5, shade=0.5, smooth=36)


# ---------------------------------------------------------------- table

def second(name):
    """Machine of toys2.py; its anchors and boxes come with it."""
    def build():
        pieces, ANCHORS[name] = getattr(toys2, name)()
        return pieces
    return build


BUILD = {
    "flume_straight": (flume_straight, ["timber", "metal"]), "flume_straight_b": (flume_straight_b, ["timber", "metal"]),
    "flume_start": (flume_start, ["timber", "metal", "fabric", "glow"]), "flume_end": (flume_end, ["timber", "metal", "rock", "leaves"]), "flume_trestle": (flume_trestle, ["timber", "fabric", "rock"]),
    "zip_mast": (zip_mast, ["timber", "metal", "fabric", "rock", "glow"]), "zip_end": (zip_end, ["timber", "metal", "fabric", "rock"]), "zip_harness": (zip_harness, ["metal", "fabric"]),
    "steam_launcher": (second("steam_launcher"), ["metal", "rock", "glow"]), "air_lift": (second("air_lift"), ["timber", "metal", "fabric", "rock", "glow"])}


def rope_way(name):
    """Part of zips2.py, the same way."""
    def build():
        pieces = zips2.ALL[name][0]()
        ANCHORS[name] = zips2.ANCHORS[name]
        return pieces
    return build


BUILD.update({name: (rope_way(name), kinds) for name, (_, kinds) in zips2.ALL.items()})
MOST = {"flume_straight": 260, "flume_straight_b": 260, "flume_start": 900, "flume_end": 500, "flume_trestle": 250, "zip_mast": 1200, "zip_end": 700, "zip_harness": 350, "steam_launcher": 3000, "air_lift": 3000, "zip_start": 16000, "zip_deck": 7000, "zip_tank": 1800, "zip_rail": 900, "zip_rail_open": 900, "zip_step": 500, "zip_bar": 400, "zip_portal": 6000}
VIEWS = {
    "flume_straight": {"front": ((9, -13, 7), (0, 0, 0), 32), "under": ((-11, 7, -3.5), (0, 0, 0), 32), "in": ((1.0, 11, 5), (0, -3, 0), 26)},
    "flume_start": {"back": ((8, 21, 7.5), (0, 3.5, 3.4), 30), "front": ((-11, -12, 7), (0, 3, 3.2), 30), "in": ((1.5, 14, 5), (0, 0, 2.5), 24)},
    "flume_end": {"front": ((11, -21, 7), (0, -6, -0.5), 30), "side": ((-16, -4, 7), (0, -6, -0.5), 28)},
    "flume_trestle": {"front": ((9, -25, 7), (0, 0, 8), 30), "side": ((-22, 12, 4), (0, 0, 8), 30)},
    "zip_mast": {"front": ((9, -19, 6), (0, 2, 5.8), 28), "back": ((-13, 19, 6.5), (0, 2, 5.5), 28), "side": ((-20, 2, 5), (0, 2.5, 5.8), 28)},
    "zip_end": {"front": ((8, -17, 6), (0, 1, 4.4), 28), "back": ((-12, 17, 6), (0, 2, 4.2), 28)},
    "zip_harness": {"front": ((5, -9, -1), (0, 0, -2.3), 36), "side": ((-9, 1, -1), (0, 0, -2.3), 36)},
    "steam_launcher": {"front": ((6, -12.5, 7.5), (0, 0.8, 0.8), 30), "above": ((1.5, -7, 13), (0, 0.9, 0), 28), "back": ((-9, 12, 6), (0, 1, 0.8), 30)},
    "air_lift": {"front": ((7, -18, 7), (0, 0, 4), 28), "above": ((3, -9, 13), (0, 0, 0.5), 26), "back": ((-9, 15, 5), (0, 0, 4), 28)}}
VIEWS["zip_start"] = {"front": ((13, -20, 7), (0, 0, 5), 28), "left": ((-20, -11, 9), (0, 0, 5), 28), "back": ((12, 20, 7), (0, 0, 5), 28)}
VIEWS["zip_portal"] = {"rider": ((1, -30, 9), (0, 0, 5), 30), "side": ((-22, -11, 6), (0, 0, 5), 28), "back": ((8, 24, 6), (0, 0, 5), 28)}
VIEWS["flume_straight_b"] = VIEWS["flume_straight"]
FIGURES = {"flume_straight": [(6.5, -1, -1.6)], "flume_straight_b": [(6.5, -1, -1.6)], "flume_start": [(-0.3, 7.2, 0.5)], "flume_end": [(7.5, -5, -1.3)], "flume_trestle": [(7, -1, 0)], "zip_mast": [(0, 0, 0.45)],
           "zip_end": [(5.5, -2, 0)], "zip_harness": [(0, 0, -7)], "steam_launcher": [(5.6, -0.5, 0)], "air_lift": [(0, 0, 0.6)], "zip_start": [(0, -0.4, 0.9)], "zip_portal": [(0, -5, 0)]}
LEVEL = {"flume_straight": -1.7, "flume_straight_b": -1.7, "flume_end": -1.3, "zip_harness": -8}


def frame(a, b):
    """CFrame.lookAt(middle, b) in Blender axes, stretched to the length."""
    way = (b - a)
    y = -way.normalized()
    x = y.cross(UP).normalized()
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed().to_4x4()
    return Matrix.Translation((a + b) / 2) @ m @ Matrix.Scale(way.length / 8, 4, (0, 1, 0))


def big_curve(points, step):
    """Big.curve of world/Big.luau."""
    out = [points[0]]
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        p = points[i - 1] if i else a * 2 - b
        n = points[i + 2] if i + 2 < len(points) else b * 2 - a
        count = max(round((b - a).length / step), 1)
        for s in range(1, count + 1):
            t = s / count
            out.append((a * 2 + (b - p) * t + (p * 2 - a * 5 + b * 4 - n) * t * t + (a * 3 - p - b * 3 + n) * t ** 3) / 2)
    return out


SL01 = [(-168, 135, -18), (-140, 116, -20), (-116, 98, -36), (-112, 80, -62), (-128, 62, -84), (-118, 44, -106), (-94, 28, -104), (-76, 11, -88)]


def scene(folder, only=None):
    """SL-01 as the game would put it together: same curve, same frames, trestles down to a made-up hillside (not the real ground)."""
    k.reset()
    stock = {}
    for name in ("flume_straight", "flume_straight_b", "flume_start", "flume_end", "flume_trestle"):
        stock[name] = BUILD[name][0]()
    path = big_curve([V((-x, z, y)) for x, y, z in SL01], 8)
    under = lambda p: 2 + (p.z - 13) * 0.0

    def ground(x, y):
        """Falls with the slide: 11 below it where trestles stand, 1.3 below at the end."""
        weight = total = 0.0
        for i, p in enumerate(path):
            d2 = (x - p.x) ** 2 + (y - p.y) ** 2
            w = 1 / (d2 + 14) ** 2.5
            deep = 1.5 + 14 * clamp((len(path) - 1.5 - i) / 5) * clamp(i / 4)
            total += w * (p.z - deep)
            weight += w
        return total / weight

    def stand(name, m):
        for kind, ob in stock[name].items():
            new = bpy.data.objects.new(f"At_{name}", ob.data.copy())
            bpy.context.collection.objects.link(new)
            new["look"], new.matrix_world = kind, m

    level = lambda way: Matrix((V((-V(way).y, V(way).x, 0)).normalized() * 1.0, -V((way[0], way[1], 0)).normalized(), UP)).transposed().to_4x4()
    for i, (a, b) in enumerate(zip(path, path[1:])):
        stand("flume_straight_b" if i % 3 == 1 else "flume_straight", frame(a, b))
        if i % 3 == 1 and 2 < i < len(path) - 4:
            mid = (a + b) / 2
            pitch = math.asin(abs((b - a).normalized().z))
            high, g = mid.z - LOW / math.cos(pitch), ground(mid.x, mid.y)
            stand("flume_trestle", Matrix.Translation((mid.x, mid.y, g)) @ level(b - a) @ Matrix.Scale((high - g) / 16, 4, UP))
    stand("flume_start", Matrix.Translation(path[0]) @ level(path[1] - path[0]))
    stand("flume_end", Matrix.Translation(path[-1]) @ level(path[-1] - path[-2]))
    for pieces in stock.values():
        for ob in pieces.values():
            bpy.data.objects.remove(ob)
    from kit_move import figure
    rider = k.keep(figure(0, 0, 0), name="Rider")
    i = 7
    m = frame(path[i], path[i + 1])
    rider.matrix_world = Matrix.Translation((path[i] + path[i + 1]) / 2) @ m.to_3x3().normalized().to_4x4()
    p0, p1, pe = path[0], path[1], path[-1]
    back = V((p0.x - p1.x, p0.y - p1.y, 0)).normalized()
    FIGURES["scene_slide"] = [tuple(p0 + back * 7 + UP * 0.5), tuple(pe + V((5, 5, -1.3)))]
    GROUND["scene_slide"] = ground
    SIZE["scene_slide"] = (1500, 1000)
    centre = sum(path, V()) / len(path)
    a, b = path[i - 3], path[i + 4]
    end_way = V(((path[-1] - path[-3]).x, (path[-1] - path[-3]).y, 0)).normalized()
    VIEWS["scene_slide"] = {"whole": (centre + V((-95, -95, 40)), centre + V((0, 0, -4)), 28), "ride": (path[i - 2] + V((0, 0, 9)) + (path[i - 2] - path[i - 1]) * 1.1, path[i + 3], 22), "side": (path[i] + V((-10, -34, 3)), path[i], 26),
                            "start": (p0 + back * 20 + V((7, 10, 8)), p0 + UP * 2, 26), "end": (pe + end_way * 26 + V((8, 4, 8)), pe - end_way * 4 + UP * 1, 26), "bend": (path[16] + V((12, 22, 16)), path[16], 24)}
    marker = k._object("None", bmesh.new(), (0, 0, 0))
    marker.data.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0)], [], [])
    shoot("scene_slide", {"none": marker}, folder, only, clay=False)


GROUND, SIZE = {}, {}


def shoot(name, pieces, folder, only, clay=True):
    qh.VIEWS, qh.FIGURES, qh.GROUND, qh.SIZE = {name: VIEWS[name]} if name in VIEWS else {}, FIGURES, {name: GROUND.get(name) or (lambda x, y: LEVEL.get(name, 0.0))}, SIZE
    qh.shoot(name, pieces, folder, only, clay=clay)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).resolve().parents[2] / "world" / "anchors" / "toys.json"
    file = next((Path(a[10:]) for a in arguments if a.startswith("--anchors=")), file)
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        if name == "scene":
            scene(folder, only)
            continue
        k.reset()
        function, kinds = BUILD[name]
        pieces = function()
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        counts = {}
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}"
            k.export(ob, folder / f"{ob.name}.json", {"material": ROBLOX[m]})
            counts[m] = len(ob.data.loop_triangles)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        print("TOTAL", name, sum(counts.values()), "of", MOST[name], "ERROR too many" if sum(counts.values()) > MOST[name] else "", counts, "low", [round(v, 1) for v in low], "high", [round(v, 1) for v in high])
        entry = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": counts, **ANCHORS[name]}
        known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        known[name] = entry
        file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
        if "--boxes" in arguments:  # the stand boxes as red shells over the model
            turn_ = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # Roblox <-> Blender, its own inverse
            for one in ANCHORS[name]["colliders"]:
                rx, ry, rz = (math.radians(t) for t in one["turn"])
                m = Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z")
                sx, sy, sz = one["size"]
                shape = box((0, 0, 0), (sx, sy, sz), (0.1, 0.85, 0.2) if one["walk"] else (0.9, 0.1, 0.1), bevel=0)
                shape.data.transform((turn_ @ (Matrix.Translation(V(one["at"])) @ m.to_4x4()).to_3x3()).to_4x4())
                shape.data.transform(Matrix.Translation(turn_ @ V(one["at"])))
                shape.data.flip_normals()
                wire = shape.modifiers.new("Wire", "WIREFRAME")
                wire.thickness = 0.09
                k._paint(shape, [tuple(shape["color"])] * len(shape.data.vertices))
                shape["look"] = "glow"
        if "--dry" not in arguments:
            shoot(name, pieces, folder, only)


if __name__ == "__main__":
    main()
