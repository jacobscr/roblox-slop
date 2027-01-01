"""Second version of the two landing places outside the village (docs/stil/technik-liste.md, number 4).

landing_field   steel plates in a striped frame, clamped onto a ring of natural stone; six edge lamps, one hose reel
lake_platform   steel deck on raking pipe piles in the lake, braced, with fenders, ladder, walk to the shore and sampling balcony

Exported by the old commands (outpost.py landing_field, stage6_port.py lake_platform, far_build.py landing_field); anchors and
colliders stay in stage6_port.facts_platform. Blender front is -Y; Roblox = (-x, z, y).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit as k
import outpost as o
import stage6_port as s6
from outpost import C, GLOW, METAL, STONE, WOOD, beam, box, flat, lathe, make, mat, mix, put, recolor, rod, tint, worn
from quarter_lake import LOG, MOSSY, ROPE, SILVER
from stage6_port import arc, clip, inset, oct_at, soot

V, TAU, UP = Vector, math.tau, Vector((0, 0, 1))
CREAM, STEEL, DARK, PAINT, SOOT, LAMP, RUBBER = C["metal"], C["steel"], C["metal_dark"], C["paint"], C["soot"], C["lamp"], C["rubber"]
WHITE = mix(k.rgb(214, 207, 192), CREAM, 0.3)
PLATE = mix(STEEL, CREAM, 0.42)
ORANGE = mix(PAINT, C["rust"], 0.1)
BLACK = mix(DARK, SOOT, 0.45)
LIFT = 0.055  # paint and bolt heads over the sheet they lie on


# ---------------------------------------------------------------- helpers

def raw(verts, faces, colors, name="Piece"):
    """Mesh whose faces already look the right way."""
    bm = bmesh.new()
    points = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([points[i] for i in f])
    ob = k._object(name, bm, colors[0])
    k._paint(ob, colors)
    return ob


def pipe(a, b, rows, sides=8, start=0.5, name="Pipe", ends=(True, True)):
    """Turned body on the line a to b. rows = (distance from a, radius, colour); two rows at one place make a hard edge.
    `ends`: closed below and above, not needed where something else hides them."""
    a, b = V(a), V(b)
    w = (b - a).normalized()
    u = w.orthogonal().normalized() if abs(w.z) < 0.9 else V((1, 0, 0)).cross(w).cross(w).normalized() * -1
    v = w.cross(u)
    verts, colors = [], []
    for d, r, c in rows:
        for i in range(sides):
            q = (i + start) / sides * TAU
            verts.append(a + w * d + (u * math.cos(q) + v * math.sin(q)) * r)
            colors.append(c)
    faces = []
    for j in range(len(rows) - 1):
        if abs(rows[j][0] - rows[j + 1][0]) + abs(rows[j][1] - rows[j + 1][1]) < 0.002:
            continue  # only the colour changes here
        faces += [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for i in range(sides)]
    if ends[0] and rows[0][1] > 0.001:
        faces.append(tuple(range(sides))[::-1])
    if ends[1] and rows[-1][1] > 0.001:
        n = (len(rows) - 1) * sides
        faces.append(tuple(range(n, n + sides)))
    ob = raw(verts, faces, colors, name)
    if min(rows[0][1], rows[-1][1]) <= 0.001:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(ob.data)
        bm.free()
    return ob


def bar(a, b, r, color, sides=4, start=0.5):
    """Round bar whose ends are hidden in something else."""
    a, b = V(a), V(b)
    return pipe(a, b, [(0, r, color), ((b - a).length, r, color)], sides, start, "Bar", (False, False))


def line(points, r, color, sides=4):
    """Hose or bent tube through the points, open ends."""
    return k.tube([(*p, r) for p in points], color, sides=sides, steps=1)


def deck_plate(corners, color, z=0.0, nu=1, nv=1, gap=0.06, rim=0.2, edge=None):
    """Steel plate seen from above: bevelled, worn rim; inner points carry soot. Quads may be divided, other outlines not."""
    edge = edge or mix(color, worn(color), 0.65)
    p = [V(c[:2]) for c in corners]
    if len(p) == 4 and nu > 1:
        wide, deep = ((p[1] - p[0]).length + (p[2] - p[3]).length) / 2, ((p[3] - p[0]).length + (p[2] - p[1]).length) / 2
        lines = lambda n, long: [gap / long] + [(gap + rim) / long + (1 - 2 * (gap + rim) / long) * i / n for i in range(n + 1)] + [1 - gap / long]
        us, vs = lines(nu, wide), lines(nv, deep)
        n, m = len(us), len(vs)
        verts, colors = [], []
        for j, v in enumerate(vs):
            for i, u in enumerate(us):
                q, out = p[0].lerp(p[1], u).lerp(p[3].lerp(p[2], u), v), i in (0, n - 1) or j in (0, m - 1)
                verts.append((q.x, q.y, z - 0.045 * out))
                colors.append(edge if out else color)
        return raw(verts, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)], colors, "Plate")
    n = len(p)
    a, b = inset(corners, gap), inset(corners, gap + rim)
    verts = [(q.x, q.y, z - 0.045) for q in a] + [(q.x, q.y, z) for q in b]
    return raw(verts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], [edge] * n + [color] * n, "Plate")


def paint(shapes, plates, color, z, wear=0.45, seed=0, under=PLATE):
    """Flat paint, cut at the joints of the plates; rubbed off unevenly, but never gone."""
    verts, faces, colors = [], [], []
    for plate in plates:
        for shape in shapes:
            poly = clip(shape, plate)
            size = sum(a.x * b.y - b.x * a.y for a, b in zip(poly, poly[1:] + poly[:1])) if len(poly) > 2 else 0
            if abs(size) < 0.03:
                continue
            f = list(range(len(verts), len(verts) + len(poly)))
            faces.append(f if size > 0 else f[::-1])
            for p in poly:
                verts.append((p.x, p.y, z))
                colors.append(mix(color, under, wear * min(max(0.35 + 1.3 * noise.noise(V((p.x * 0.9, p.y * 0.9, seed * 3.1))), 0), 1)))
    return raw(verts, faces, colors, "Paint")


def lid(at, size, color, yaw=0.0):
    """Box that lies on something: five faces."""
    x, y, z = (s / 2 for s in size)
    v = [(i * x, j * y, h * z) for h in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return put(raw(v, [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], [mix(color, SOOT, 0.3)] * 4 + [worn(color)] * 4, "Lid"), at, yaw=yaw)[0]


def marks(quads, color, z):
    """Small flat rectangles: (x, y, half width, half depth)."""
    verts = [(x + i * a, y + j * b, z) for x, y, a, b in quads for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return raw(verts, [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))], [color] * len(verts), "Marks")


def dots(points, r, color, z, sides=5):
    return s6.dots(points, r, color, z, sides)


def hazard(a, b, c, d, z, count, tones=(ORANGE, BLACK), slant=0.75, cut=(0.0, 1.0), ends=WHITE):
    """Slanting stripes in the field a b c d (x, y anticlockwise, a-b is the inner edge); beyond `cut` plain end pieces."""
    a, b, c, d = (V(p[:2]) for p in (a, b, c, d))
    low = lambda u: a.lerp(b, u)
    high = lambda u: d.lerp(c, u)
    long, deep = (b - a).length, ((d - a).length + (c - b).length) / 2
    lean = slant * deep / long
    u0, u1 = cut
    verts, faces, colors = [], [], []

    def add(poly, tone):
        if len(poly) > 2:
            faces.append(tuple(range(len(verts), len(verts) + len(poly))))
            verts.extend((p.x, p.y, z) for p in poly)
            colors.extend([tone] * len(poly))
    if u0 > 0:
        add([low(0), low(u0), high(u0), high(0)], ends)
        add([low(u1), low(1), high(1), high(u1)], ends)
    field = [low(u0), low(u1), high(u1), high(u0)]
    if (b - a).cross(d - a) < 0:
        field.reverse()
    step = (u1 - u0) / count
    for i in range(-2, count + 1):
        p, q = u0 + step * i, u0 + step * (i + 1)
        poly = clip([low(p), low(q), high(q + lean), high(p + lean)], field)
        if len(poly) > 2 and abs(sum(e.x * f.y - f.x * e.y for e, f in zip(poly, poly[1:] + poly[:1]))) > 0.02:
            add(poly, tones[i % 2])
    # anticlockwise seen from above
    for i, f in enumerate(faces):
        q = [verts[j] for j in f]
        if sum(e[0] * g[1] - g[0] * e[1] for e, g in zip(q, q[1:] + q[:1])) < 0:
            faces[i] = f[::-1]
    return raw(verts, faces, colors, "Hazard")


def sleeve(profile, colors, start=0, sides=range(8)):
    """Edge that runs round an octagon: profile = (half width, height) from the top inside, round the outside, to below."""
    out = []
    for q in sides:
        verts = [oct_at(ap, q + e, z) for e in (0, 1) for ap, z in profile]
        n = len(profile)
        faces = [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)]
        out.append(raw([tuple(v) for v in verts], faces, list(colors) * 2, "Edge"))
    return out


def chips(parts, amount=0.5, scale=1.7, seed=0, color=None):
    """Paint rubbed off in patches."""
    under = color or mix(STEEL, DARK, 0.35)
    return recolor(parts, lambda p, c: mix(c, under, amount * min(max(noise.noise(p * scale + V((seed, seed * 2.0, 0))) * 2.2 - 0.25, 0), 1)))


def light(points):
    return mat(GLOW, points)


# ---------------------------------------------------------------- landing field at the waterfall

AF, EDGE = 10.55, 11.45  # half widths of the plates and of the striped frame
TOP = 0.42  # steel; the pad of the game lies at 0.57, nothing within 12 studs is higher
REEL = (9.75, 9.15, -42)


def rough(a):
    """Outline of the stone bed, as it always was."""
    return max(14.15 + 0.8 * math.sin(a * 2 + 0.6) + 0.5 * math.sin(a * 5 + 2), 13.8)


def oct_reach(a, ap):
    """How far an octagon reaches in direction a."""
    return ap / math.cos((a + math.pi / 8) % (math.pi / 4) - math.pi / 8)


def flag(pts, top, color, seed, low=-0.45, lean=0.0):
    """Natural flagstone: broken edge, a little higher in the middle of the bed."""
    rng = random.Random(seed)
    n = len(pts)
    ring = inset(pts, 0.17)
    z = lambda p: top - lean * max(p.length - 12.2, 0) + rng.uniform(-0.03, 0.03)
    verts = [(p[0] * 1.004, p[1] * 1.004, low) for p in pts] + [(p[0], p[1], z(V(p)) - rng.uniform(0.1, 0.2)) for p in pts] + [(p.x, p.y, z(p)) for p in ring]
    lightr = mix(color, C["rock_light"], 0.55)
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    return raw(verts, faces, [mix(color, C["rock_dark"], 0.6)] * n + [lightr] * n + [color] * n, "Flag")


def edge_lamp(i):
    """Low lamp on a cast foot: orange collar, pane between three bars, flat hat."""
    post = [lid((0, 0, 0.27), (0.9, 0.9, 0.5), mix(DARK, STEEL, 0.25))]
    post.append(pipe((0, 0, 0.5), (0, 0, 2), [(0, 0.3, worn(DARK)), (0.12, 0.18, STEEL), (0.48, 0.18, STEEL), (0.48, 0.25, ORANGE), (0.8, 0.25, ORANGE), (1.03, 0.43, worn(DARK))], 6, ends=(False, True)))
    post.append(pipe((0, 0, 2.3), (0, 0, 3), [(0, 0.47, worn(DARK)), (0.24, 0.2, DARK)], 6))
    post += [bar((math.cos(b) * 0.36, math.sin(b) * 0.36, 1.54), (math.cos(b) * 0.36, math.sin(b) * 0.36, 2.34), 0.045, DARK, 3) for b in (0.5, 2.6, 4.7)]
    return post + light(bar((0, 0, 1.56), (0, 0, 2.32), 0.27, LAMP, 6))


def hose_reel():
    """Fuel point: drum with the wound hose in a welded stand, valve chest with the pipe out of the ground, nozzle in its holster. Front is -Y."""
    frame, drum = mix(CREAM, STEEL, 0.25), 1.78
    out = [box((0.15, 0.17, 0.15), (3.3, 2.2, 0.8), DARK, bevel=0)]
    # stand: two A-frames, axle, tie bar that is the grip as well
    for x in (-1.35, 0.55):
        out += [beam((x, y, 0.5), (x, y * 0.16, drum + 0.1), 0.17, frame, 0.14, bevel=0) for y in (-0.8, 0.8)]
        out += ([beam((x, -0.58, 0.95), (x, 0.58, 0.95), 0.1, frame, bevel=0)] if x < 0 else []) + [box((x, 0, drum), (0.2, 0.44, 0.44), DARK, bevel=0)]
    # drum along x: orange flanges with a folded rim, four turns of hose
    for side, x in ((-1, -1.18), (1, 0.38)):
        rows = [(0, 0.3, DARK), (0, 0.95, mix(ORANGE, C["rust"], 0.25)), (0.07, 1.18, worn(ORANGE)), (-0.1, 1.18, ORANGE), (-0.1, 0.6, SOOT)]
        a = V((x, 0, drum))
        ob = pipe(a, a + V((side, 0, 0)), rows, 11)
        out.append(ob)
        holes = put(dots([(math.cos(q) * 0.63, math.sin(q) * 0.63) for q in (0.5, 1.76, 3.01, 4.27, 5.53)], 0.17, BLACK, 0.05, 6), roll=90)
        out += put(holes, a) if side > 0 else put(put(holes, yaw=180), a)
    turns = []
    for i in range(4):
        d = 0.08 + i * 0.33
        turns += [(d, 0.74, SOOT), (d + 0.17, 0.93, worn(RUBBER))]
    out.append(pipe((-1.1, 0, drum), (1, 0, drum), turns + [(1.4, 0.74, SOOT)], 8, ends=(False, False)))
    # crank
    out += [beam((-1.52, 0, drum), (-1.52, -0.42, drum + 0.42), 0.12, STEEL, bevel=0), rod((-1.5, -0.42, drum + 0.42), (-1.95, -0.42, drum + 0.42), 0.085, ORANGE, 5)]
    # valve chest with gauge, pipe out of the ground, hand wheel
    out += [box((1.2, 0.1, 1.25), (0.95, 1.25, 1.45), ORANGE, bevel=0.07), box((1.2, 0.1, 2.03), (1.1, 1.4, 0.12), DARK, bevel=0)]
    out += [pipe((1.2, -0.5, 1.55), (1.2, -2, 1.55), [(0, 0.28, DARK), (0.12, 0.28, worn(DARK)), (0.1, 0.22, WHITE)], 8, ends=(False, True)), box((1.24, -0.64, 1.6), (0.05, 0.03, 0.17), BLACK, (0, 30, 0), bevel=0)]
    out += [pipe((1.2, 0.25, 2.05), (1.2, 0.25, 3), [(0, 0.13, STEEL), (0.55, 0.13, STEEL), (0.55, 0.4, ORANGE), (0.66, 0.4, worn(ORANGE)), (0.66, 0.1, ORANGE), (0.78, 0.1, DARK)], 7, ends=(False, True))]
    out += [line([(1.2, 0.6, 1.1), (1.2, 0.85, 1.1), (1.2, 0.98, 0.95), (1.2, 0.98, 0.25)], 0.14, STEEL, 6), pipe((1.2, 0.98, 0.45), (1.2, 0.98, 1), [(0, 0.27, DARK), (0.22, 0.27, worn(DARK)), (0.22, 0.1, DARK)], 6, ends=(False, False))]
    # joint from the chest to the axle, free end of the hose down to the nozzle that hangs in front of the chest
    out.append(bar((0.55, 0, drum), (0.8, 0, drum), 0.13, STEEL, 6))
    out.append(line([(0.16, -0.78, drum + 0.2), (0.2, -0.95, 1.35), (0.42, -1.1, 0.82), (0.85, -1.12, 0.72), (1.18, -1.0, 0.86)], 0.14, RUBBER, 5))
    out += [pipe((1.18, -1.01, 0.82), (1.2, -0.94, 1.4), [(0, 0.15, DARK), (0.12, 0.2, ORANGE), (0.3, 0.2, ORANGE), (0.32, 0.12, STEEL), (0.58, 0.09, worn(STEEL))], 6), box((1.2, -0.78, 1.02), (0.5, 0.5, 0.12), DARK, bevel=0)]
    return out


def field_scorch(p, c):
    r, a = math.hypot(p.x, p.y), math.atan2(p.y, p.x)
    way = 6.4 + 3.0 * noise.noise(V((math.cos(a) * 2.6, math.sin(a) * 2.6, 3.0)))
    c = mix(c, SOOT, 0.86 * min(max(1.22 - r / way, 0), 1) ** 0.8)
    return mix(c, C["earth"], 0.3 * min(max((r - 7.5) / 5 + noise.noise(p * 0.5) * 0.7, 0), 1))


def field_plates():
    """(outline, colour, quads each way) of the sixteen plates."""
    rng = random.Random(7)
    line_ = [oct_at(AF, q) for q in range(8)]
    xs, out = (-AF, -5.3, 0, 5.3, AF), []
    for i in range(4):
        for j in range(4):
            sheet = [(xs[i], xs[j]), (xs[i + 1], xs[j]), (xs[i + 1], xs[j + 1]), (xs[i], xs[j + 1])]
            poly = clip(sheet, line_)
            poly = [q for e, q in enumerate(poly) if (q - poly[e - 1]).length > 0.01]
            new = (i, j) == (2, 3)
            tone = mix(CREAM, WHITE, 0.3) if new else tint(mix(PLATE, DARK, rng.choice((0, 0.06, 0.16, 0.26))), rng, 0.07)
            out.append((poly, tone, 3 if i in (1, 2) and j in (1, 2) else 2))
    return out


def landing_field():
    """Roundish bed of natural stone, 30 wide, with an octagon of bolted steel plates. Everything within 12 studs lies flat."""
    rng = random.Random(11)
    top, parts, stones = [], [], []
    plates = field_plates()
    for poly, tone, n in plates:
        top.append(deck_plate(poly, tone, TOP, n if len(poly) == 4 else 1, n if len(poly) == 4 else 1))
    outlines = [inset(p, 0.08) for p, _, _ in plates]
    top.append(raw([oct_at(EDGE - 0.05, q, TOP - 0.17) for q in range(8)], [tuple(range(8))], [BLACK] * 8, "Tray"))
    nuts = [tuple(q) for p, _, _ in plates for q in inset(p, 0.5)]
    top.append(dots(nuts, 0.14, BLACK, TOP + LIFT, 4))
    # marks: broken white ring, orange wedges in its gaps point to the middle
    ring = [q for i in range(4) for q in arc((0, 0), 7.5, 8.6, 90 * i + 14, 90 * i + 76, rng, 7.8, 0.04, 0.1)]
    top.append(paint(ring, outlines[:11] + outlines[12:], WHITE, TOP + LIFT, 0.5, 1))
    wedges = []
    for q in range(4):
        w = V((math.cos(q * TAU / 4), math.sin(q * TAU / 4)))
        n = V((-w.y, w.x))
        wedges.append([w * 6.9, w * 8.9 + n * 0.85, w * 8.9 - n * 0.85][::-1])
    top.append(paint(wedges, outlines, ORANGE, TOP + LIFT, 0.3, 2))
    # slots to lift a plate with a bar, four cups to tie a ship down
    mids = [(x, y) for x in (-7.9, -2.65, 2.65, 7.9) for y in (-7.9, -2.65, 2.65, 7.9) if abs(x) + abs(y) > 8 and abs(x) + abs(y) < 14]
    top.append(marks([(x + (abs(x) > 5) * e, y + (abs(y) > 5) * e, 0.11 if abs(x) > 5 else 0.34, 0.34 if abs(x) > 5 else 0.11) for x, y in mids for e in (-1.95, 1.95)], BLACK, TOP + LIFT))
    for x, y in ((-4.3, -4.3), (4.3, -4.3), (4.3, 4.3), (-4.3, 4.3)):
        top += put([pipe((0, 0, 0), (0, 0, 1), [(0, 0.48, BLACK), (0.08, 0.42, CREAM), (0.08, 0.26, CREAM), (0.03, 0.22, BLACK)], 7, ends=(False, True))], (x, y, TOP - 0.02))
    # blast plate over the crossing of the four middle plates
    hub = [(2.1, TOP - 0.02, DARK), (2.04, TOP + 0.08, worn(DARK)), (1.5, TOP + 0.08, DARK), (1.42, TOP + 0.02, SOOT), (0, TOP + 0.03, SOOT)]
    top.append(lathe([h[:2] for h in hub], DARK, 11, [h[2] for h in hub]))
    top.append(dots([(math.cos(i * TAU / 8) * 1.77, math.sin(i * TAU / 8) * 1.77) for i in range(1, 8, 2)], 0.13, SOOT, TOP + 0.135, 4))
    # striped frame, clamps that hold it on the stone
    for q in range(8):
        a, b, c, d = oct_at(AF + 0.04, q), oct_at(AF + 0.04, q + 1), oct_at(EDGE, q + 1), oct_at(EDGE, q)
        top.append(hazard(a, b, c, d, TOP + 0.02, 8, cut=(0.17, 0.83), ends=mix(CREAM, STEEL, 0.3)))
        a, b = oct_at(EDGE, q), oct_at(EDGE, q + 1)
        way = (a + b).normalized()
        yaw = math.degrees(math.atan2(way.y, way.x))
        for t in (0.085, 0.915):
            p = a.lerp(b, t) + way * 0.14
            top += put([lid((0, 0, 0), (0.75, 0.5, 0.17), mix(DARK, STEEL, 0.3)), dots([(0.17, 0)], 0.13, CREAM, 0.14, 5)], (p.x, p.y, TOP + 0.04), yaw=yaw)
    top += sleeve([(EDGE, TOP + 0.02), (EDGE, 0.0)], [worn(DARK), BLACK])
    # stone bed: large flags against the frame, smaller ones outside in front of the joints
    count, at = 16, lambda r, a: V((max(math.cos(a) * r, -14.4), min(max(math.sin(a) * r, -13.86), 14.5)))
    cuts = [(i + rng.uniform(-0.24, 0.24)) / count * TAU for i in range(count)]
    for i in range(count):
        a0, a1 = cuts[i], cuts[(i + 1) % count] + (TAU if i == count - 1 else 0)
        m, gap = a0 + (a1 - a0) * rng.uniform(0.35, 0.65), 0.008
        corner = next((e for e in [math.pi / 8 + j * TAU / 8 for j in range(17)] if a0 + 0.03 < e < a1 - 0.03), None)  # the frame has corners
        inner = [at(oct_reach(a, EDGE + 0.06), a) for a in ([a0 + gap] + ([corner] if corner else []) + [a1 - gap])]
        shade = tint(mix(C["rock"], C["rock_light"], rng.choice((0.0, 0.3, 0.6))), rng, 0.16)
        e0, e1, em = (rough(a) + rng.uniform(-0.3, 0.3) for a in (a0, a1, m))
        if i % 2:  # broken across: the outer half has sunk a little
            b0, b1 = max(oct_reach(a0, EDGE) + 0.95, 12.9) + rng.uniform(-0.1, 0.3), max(oct_reach(a1, EDGE) + 0.95, 12.9) + rng.uniform(-0.1, 0.3)
            stones.append(flag(inner[::-1] + [at(b0, a0 + gap), at(b1, a1 - gap)], rng.uniform(0.4, 0.44), shade, i))
            stones.append(flag([at(b0 + 0.08, a0 + gap), at(max(e0, b0 + 0.7), a0 + 0.05), at(max(em, 14.1) + 0.2, m), at(max(e1, b1 + 0.7), a1 - 0.05), at(b1 + 0.08, a1 - gap)], rng.uniform(0.3, 0.38), tint(shade, rng, 0.16), 40 + i, lean=0.07))
        else:
            stones.append(flag(inner[::-1] + [at(e0, a0 + 0.03), at(em + 0.3, m), at(e1, a1 - 0.03)], rng.uniform(0.38, 0.44), shade, i, lean=0.06))
    n = 24  # earth in the joints
    gravel = [(math.cos(i / n * TAU) * r, math.sin(i / n * TAU) * r, z) for r, z in ((11.2, 0.3), (13.45, 0.16)) for i in range(n)]
    stones.append(raw(gravel, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [mix(C["earth"], SOOT, 0.25)] * n + [mix(C["earth"], C["olive"], 0.3)] * n, "Gravel"))
    for i in range(6):
        a = math.radians(30 + 60 * i)
        parts += put(edge_lamp(i), (math.cos(a) * 12.8, math.sin(a) * 12.8, 0), yaw=math.degrees(a), roll=-5 if i == 4 else 0)
    parts += put(hose_reel(), (REEL[0], REEL[1], 0), yaw=REEL[2])
    recolor(top, field_scorch)
    recolor(stones, lambda p, c: mix(c, SOOT, 0.3 * min(max(1 - (math.hypot(p.x, p.y) - 11.2) / 1.6 + noise.noise(p) * 0.6, 0), 1) * (p.z > 0)))
    o.dust(parts, 0.3, 1.3, amount=0.4)
    return o.done(top + parts + mat(STONE, stones), reach=1.1, ground=0, shade=0.5, smooth=28)


def landing_field_far():
    """One mesh for a distance of 90 studs and more: bed, frame, plates with scorch, ring, lamps, reel."""
    rng = random.Random(11)
    out, at = [], lambda r, a: V((math.cos(a) * r, math.sin(a) * r))
    dull = lambda c, t=0.12: mix(c, DARK, t)
    sides = lambda c: mix(c, SOOT, 0.45)
    for i in range(14):
        a0, a1 = i / 14 * TAU, (i + 1) / 14 * TAU
        c = tint(mix(C["rock"], C["rock_light"], rng.choice((0.0, 0.3, 0.6))), rng, 0.1)
        p = [*at(oct_reach(a0, EDGE), a0), 0.38], [*at(rough(a0), a0), 0.26], [*at(rough(a1), a1), 0.26], [*at(oct_reach(a1, EDGE), a1), 0.38]
        out.append(raw([*p, (p[1][0], p[1][1], -0.45), (p[2][0], p[2][1], -0.45)], [(0, 1, 2, 3), (1, 4, 5, 2)], [c] * 4 + [sides(c)] * 2))
    band = mix(ORANGE, BLACK, 0.45)
    for q in range(8):
        low, high = [oct_at(AF, e, TOP) for e in (q, q + 1)], [oct_at(EDGE, e, TOP) for e in (q, q + 1)]
        for u0, u1, c in ((0, 0.17, dull(CREAM, 0.25)), (0.17, 0.83, band), (0.83, 1, dull(CREAM, 0.25))):
            out.append(raw([low[0].lerp(low[1], u0), high[0].lerp(high[1], u0), high[0].lerp(high[1], u1), low[0].lerp(low[1], u1)], [(0, 1, 2, 3)], [c] * 4))
    steel = mix(PLATE, DARK, 0.14)
    rings = ((2.1, mix(DARK, SOOT, 0.6)), (5.2, mix(steel, SOOT, 0.4)), (AF, steel))
    verts = [oct_at(r, q, TOP) for r, _ in rings for q in range(8)]
    out.append(raw(verts, [tuple(range(8))] + [(j * 8 + q, j * 8 + 8 + q, j * 8 + 8 + (q + 1) % 8, j * 8 + (q + 1) % 8) for j in range(2) for q in range(8)], [c for _, c in rings for _ in range(8)]))
    for i in range(4):
        for j in range(2):
            a0, a1 = (math.radians(90 * i + 14 + 31 * e) for e in (j, j + 1))
            out.append(raw([(*at(r, a), TOP + 0.14) for r, a in ((7.5, a0), (8.6, a0), (8.6, a1), (7.5, a1))], [(0, 1, 2, 3)], [dull(WHITE)] * 4))
    for i in range(6):
        a = math.radians(30 + 60 * i)
        p = V((math.cos(a) * 12.8, math.sin(a) * 12.8, 0))
        pane = mix(LAMP, (1, 1, 1), 0.15)
        out.append(pipe(p, p + UP, [(0.2, 0.4, DARK), (1.5, 0.34, ORANGE)], 3, ends=(False, False)))
        out.append(pipe(p, p + UP, [(1.5, 0.4, pane), (2.3, 0.4, pane)], 3, ends=(False, False)))
        out.append(pipe(p + UP * 2.28, p + UP * 3, [(0, 0.62, DARK), (0.3, 0.0, DARK)], 3, ends=(False, False)))
    turn = o.matrix((REEL[0], REEL[1], 0), REEL[2])
    drum = [pipe((x, 0, 1.78), (x + 1, 0, 1.78), [(0, 1.18, ORANGE), (1.75, 0.95, RUBBER)], 4, ends=(True, False)) for x in (-1.3,)]
    drum += [pipe((0.45, 0, 1.78), (-1, 0, 1.78), [(0, 1.18, ORANGE), (0.25, 1.18, ORANGE)], 4), lid((1.2, 0.1, 1.2), (1.1, 1.3, 1.9), ORANGE)]
    for ob in drum:
        ob.data.transform(turn)
    ob = k.keep(out + drum, name="landing_field_far")
    return ob


# ---------------------------------------------------------------- landing platform in the lake

AP, WATER, DEEP = s6.AP, s6.WATER_AT, s6.DEEP
IN, MID, OUT, RIM = 1.7, 5.3, 9.15, 12.5  # rings of plates; the striped edge runs from RIM to NOSE
NOSE = 13.13
GIRDER = mix(STEEL, DARK, 0.45)
TUBE = mix(STEEL, CREAM, 0.25)
PILES = {0: 1.75, 7: 1.25, 3: 0.9, 4: 0.9, 5: None, 6: None, 1: None, 2: None}  # corner: height of the head over the deck, None = ends under the deck
SHED = mix(MOSSY, SOOT, 0.25)
SALT = mix(CREAM, C["canvas"], 0.5)


def way_of(q):
    a = math.radians(22.5 + 45 * q)
    return V((math.cos(a), math.sin(a), 0))


def wood(points):
    return mat(WOOD, points)


def pile_line(q):
    """Top and foot of a corner pile: those with a head go through a sleeve at the corner of the deck, the others carry it from below."""
    d = way_of(q)
    if q in (1, 2):  # the cliff is close behind these two
        return d * 12.85 + UP * -0.95, d * 12.85 + UP * DEEP
    if PILES[q] is None:
        return d * 13.45 + UP * -0.95, d * 15.2 + UP * DEEP
    return d * 14.42, d * 15.9 + UP * DEEP


def on_pile(q, z):
    a, b = pile_line(q)
    return a.lerp(b, (a.z - z) / (a.z - b.z))


def pile(q, rng):
    """Pipe pile: bare above, pale tide line, weed below it, clamp rings where the braces are bolted on."""
    a, b = pile_line(q)
    head, r, gauge = PILES[q], 0.72, q in (0, 7)
    way, sides = (a - b).normalized(), 6
    at = lambda z: (z - b.z) / way.z
    weed = WATER + 0.42
    rows = [(0, r, mix(SHED, SOOT, 0.35)), (at(weed), r, mix(SHED, MOSSY, 0.3)), (at(weed), r, SALT), (at(weed + 0.34), r, TUBE)]
    if gauge:  # broad marks show the height of the water, orange and white
        rows = rows[:-1] + [(at(z), r, c) for z, c in ((-2.45, TUBE), (-2.45, ORANGE), (-2.1, ORANGE), (-2.1, WHITE), (-1.7, WHITE), (-1.7, ORANGE))]
    top = -0.95 if head is None else -1.15
    rows += [(at(top), r, ORANGE if gauge else TUBE)]
    out = [pipe(b, a, rows, sides, ends=(False, head is None))]
    # weed line is uneven
    for v in out[0].data.vertices:
        if abs(v.co.z - weed) < 0.3 and v.co.z < WATER + 0.9:
            v.co += way * 0.3 * noise.noise(v.co * 1.9 + V((q * 3.0, 0, 0)))
    if head is None:
        p = a + UP * 0.02
        out.append(put(box((0, 0, -0.06), (1.9, 1.5, 0.16), DARK, bevel=0), p, yaw=22.5 + 45 * q)[0])
    else:
        # sleeve that guides the pile, its head with a cap above the deck
        out.append(pipe(a + way * -1.25, a + way * 3, [(0, 0.7, SOOT), (0, 0.88, ORANGE), (1.24, 0.84, ORANGE), (1.34, 0.5, worn(ORANGE))], 6, ends=(False, False)))
        out.append(pipe(a, a + way, [(0.06, 0.5, GIRDER), (head - 0.22, 0.5, TUBE), (head - 0.18, 0.62, worn(DARK)), (head + 0.1, 0.42, DARK)], 6, ends=(False, True)))
    return out


def clamp(q, z):
    a, b = pile_line(q)
    way = (a - b).normalized()
    p = on_pile(q, z)
    return pipe(p - way * 0.17, p + way, [(-0.06, 0.68, SOOT), (0.17, 0.92, worn(DARK)), (0.4, 0.68, SOOT)], 6, ends=(False, False))


def deck_floor(rng):
    top, plates = [], []
    for q in range(8):
        i0, i1, m0, m1, e0, e1, r0, r1 = (oct_at(ap, q + e) for ap in (IN, MID, OUT, RIM) for e in (0, 1))
        mm, ee, rr = (m0 + m1) / 2, (e0 + e1) / 2, (r0 + r1) / 2
        for ring, corners, nu, nv in ((0, (i0, m0, m1, i1), 1, 1), (1, (m0, e0, ee, mm), 1, 1), (1, (mm, ee, e1, m1), 1, 1), (2, (e0, r0, rr, ee), 1, 1), (2, (ee, rr, r1, e1), 1, 1)):
            new = ring == 2 and q == 0 and corners[0] is e0
            tone = mix(CREAM, WHITE, 0.3) if new else tint(mix(PLATE, DARK, rng.choice((0, 0.06, 0.14, 0.24)) + 0.1 * (ring == 0)), rng, 0.07)
            top.append(deck_plate(corners, tone, 0, nu, nv))
            if not new:
                plates.append(inset(corners, 0.08))
            if ring:
                top.append(dots([tuple(p) for p in inset(corners, 0.42)][q % 2 :: 2], 0.14, BLACK, LIFT, 4))
    top.append(raw([oct_at(NOSE - 0.1, q, -0.17) for q in range(8)], [tuple(range(8))], [BLACK] * 8, "Tray"))
    hub = [(1.95, -0.02, DARK), (1.9, 0.09, worn(DARK)), (1.35, 0.09, DARK), (1.28, 0.03, SOOT), (0, 0.04, SOOT)]
    top.append(lathe([h[:2] for h in hub], DARK, 9, [h[2] for h in hub]))
    ring = arc((0, 0), 7.3, 8.5, -90 + 13, 270 - 13, rng, 8.0, 0.05, 0.12)
    top.append(paint(ring, plates, WHITE, LIFT, 0.5, 7))
    # an arrow through the gap of the ring: this way to the shore
    arrow = [[(-0.28, -7.4), (-0.28, -10.4), (0.28, -10.4), (0.28, -7.4)], [(-1.0, -10.4), (0, -11.8), (1.0, -10.4)]]
    top.append(paint(arrow, plates, ORANGE, LIFT, 0.3, 8))
    # edge: stripes on top, white web with stiffeners below, orange flange
    for q in range(8):
        a, b, c, d = oct_at(RIM + 0.04, q), oct_at(RIM + 0.04, q + 1), oct_at(NOSE, q + 1), oct_at(NOSE, q)
        top.append(hazard(a, b, c, d, 0.02, 7, cut=(0.14, 0.86), ends=mix(CREAM, STEEL, 0.25)))
    web = mix(CREAM, STEEL, 0.2)
    rim = [((NOSE, 0.02), worn(DARK)), ((NOSE, -0.2), DARK), ((NOSE - 0.2, -0.22), SOOT), ((NOSE - 0.2, -0.24), web), ((NOSE - 0.2, -0.78), web), ((NOSE - 0.2, -0.8), SOOT), ((NOSE, -0.82), worn(ORANGE)), ((NOSE, -0.98), ORANGE), ((NOSE - 0.5, -0.98), DARK), ((NOSE - 0.5, -0.2), DARK)][:-1]
    rim = [e for i, e in enumerate(rim) if i not in (2, 5)]
    edge = sleeve([e[0] for e in rim], [e[1] for e in rim])
    for q in range(8):
        a, b = oct_at(NOSE - 0.12, q, -0.51), oct_at(NOSE - 0.12, q + 1, -0.51)
        way = (a + b).normalized()
        way.z = 0
        for t in (0.33, 0.67):
            edge.append(s6.fin(a.lerp(b, t) - way * 0.1, way, 0.18, 0.58, GIRDER))
    return top, edge


def flush_lamp(x, y, yaw):
    """Edge lamp let into the deck: steel collar, pane under a cross bar."""
    frame = raw([(i * (0.52 - 0.1 * h), j * (0.34 - 0.1 * h), 0.1 * h) for h in (0, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7)], [DARK] * 4 + [worn(DARK)] * 4, "Frame")
    return put([frame], (x, y, 0), yaw=yaw + 90) + light(put(marks([(0, 0, 0.34, 0.17)], LAMP, 0.16), (x, y, 0), yaw=yaw + 90))


def fender(y, x=NOSE, long=2.5, yaw=0.0):
    """Rubbing timber with a rubber block bolted on, hangs from the edge beam."""
    section = [(0.28, -0.34), (0.5, -0.34), (0.66, -0.16), (0.66, 0.16), (0.5, 0.34), (0.28, 0.34)]
    n = len(section)
    verts = [(x + a, y + b, z) for z in (-long + 0.25, -0.3) for a, b in section]
    rubber = raw(verts, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], [RUBBER, RUBBER, worn(RUBBER), worn(RUBBER), RUBBER, RUBBER] * 2, "Rubber")
    return [rubber], wood([box((x + 0.14, y, -long / 2 - 0.06), (0.28, 0.84, long), tint(mix(LOG, C["bark_dark"], 0.15), random.Random(int(y * 9)), 0.1), bevel=0)])


def rail_post(x, y, z, high=3.35, color=None):
    return [lid((x, y, z + 0.07), (0.5, 0.5, 0.16), DARK), pipe((x, y, z + 0.1), (x, y, 9), [(0, 0.12, color or TUBE), (high - 0.1, 0.12, color or TUBE)], 5, ends=(False, True))]


def board(x0, x1, y0, y1, z, rng, slope=None):
    """Plank with dark edges; slope(y) lifts it."""
    c = tint(mix(LOG, SILVER, rng.uniform(0.15, 0.8)), rng, 0.1)
    z += rng.uniform(-0.03, 0.01)
    pts = [(x, y, z - h + (slope(y) if slope else 0)) for h in (0, 0.28) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return raw(pts, [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3), (7, 6, 5, 4)], [c] * 4 + [mix(c, C["bark_dark"], 0.5)] * 4, "Board")


def shore_walk(rng):
    """Gangway to the boardwalk: planks over two channels, treads, tube rails, lamp post at its end."""
    half, end, fall = s6.WALK
    slope = s6.walk_z
    metal, planks = [], []
    n = 6
    edges = [-AP - 0.16 - (end - AP - 0.16) * i / n for i in range(n + 1)]
    for i, (y1, y0) in enumerate(zip(edges, edges[1:])):
        planks.append(board(-half + rng.uniform(0, 0.12), half - rng.uniform(0, 0.12), y0 + 0.03, y1 - 0.03, 0, rng, slope))
        if i in (1, 3, 5):
            y = (y0 + y1) / 2
            metal.append(put(lid((0, 0, 0.06), (4.9, 0.18, 0.12), STEEL), (0, y, slope(y)), pitch=19)[0])
    a, b = V((0, -AP + 0.2, 0.1)), V((0, -end, fall))
    for s in (-1, 1):
        x = s * (half + 0.1)
        metal.append(beam((x, -AP + 0.08, -0.16), (x, -end, fall - 0.1), 0.2, mix(ORANGE, C["rust"], 0.25), 0.5, bevel=0))
        metal.append(beam((s * 1.5, -AP + 0.25, -0.62), (s * 1.5, -end + 0.1, fall - 0.42), 0.24, GIRDER, 0.3, bevel=0))
        tops = []
        for y in (-13.5, -end + 0.35):
            z = slope(y)
            x = s * (half + 0.33)
            low = DEEP if y < -14 else z - 0.75
            metal.append(pipe((x, y, low), (x, y, 9), [(0, 0.17, SHED), (WATER + 0.4 - low, 0.17, SHED), (WATER + 0.4 - low, 0.17, GIRDER)] * (y < -14) + [(0, 0.17, GIRDER)] * (y > -14) + [(z + 2.9 - low, 0.17, TUBE), (z + 2.9 - low, 0.17, ORANGE), (z + 3.35 - low, 0.17, worn(ORANGE))], 5, ends=(y > -14, True)))
            tops.append(V((x, y, z)))
        p, q = tops
        metal += [bar(p + UP * 2.8, q + UP * 2.8, 0.1, TUBE, 5), bar(p + UP * 1.5, q + UP * 1.5, 0.07, STEEL, 4)]
    metal.append(box((0, -end + 0.35, fall - 0.72), (6.9, 0.34, 0.34), GIRDER, bevel=0))
    # lamp post: pipe clamped to the end post, arm, shade; cable down and under the deck
    px, py = half + 0.33, -end + 0.35
    x = px + 0.33
    metal.append(pipe((x, py, fall + 0.5), (x, py, 9), [(0, 0.13, STEEL), (3.2, 0.13, STEEL), (3.2, 0.13, ORANGE), (3.9, 0.13, ORANGE), (3.9, 0.13, STEEL), (6.9, 0.12, TUBE)], 5, ends=(True, False)))
    metal.append(line([(x, py, 6.15), (x - 0.25, py, 6.58), (px - 0.75, py, 6.68), (px - 1.2, py, 6.45)], 0.11, TUBE, 5))
    metal += [box((px + 0.18, py, z), (0.72, 0.42, 0.16), DARK, bevel=0) for z in (fall + 0.9, fall + 2.3)]
    shade = [lathe([(0.78, -0.42), (0.72, -0.34), (0.2, 0.08), (0, 0.14)], PAINT, 7, [worn(PAINT), PAINT, PAINT, DARK]), lathe([(0.3, -0.02), (0.76, -0.41)][::-1], CREAM, 7, [STEEL, DARK])]
    metal += put(shade, (px - 1.2, py, 6.42))
    glow = light(put(lathe([(0, -0.6), (0.28, -0.48), (0.28, -0.2), (0.14, 0.0)], LAMP, 6), (px - 1.2, py, 6.4)))
    metal.append(line([(x + 0.16, py, 5.9), (x + 0.16, py, -0.9), (x - 0.1, py + 0.3, -1.95), (px - 0.55, -13.5, -1.15), (px - 0.6, -12.6, -0.9)], 0.06, RUBBER, 3))
    return metal, planks, glow


def balcony(rng):
    """Where the water is sampled every day: planks on two channels, rails, boom with winch and bucket, rack with bottles, stool."""
    x0, x1, half = s6.BALCONY
    metal, planks = [], []
    cuts = [-NOSE - 0.03] + [-NOSE - (x1 - NOSE) * i / 6 + rng.uniform(-0.08, 0.08) for i in range(1, 6)] + [-x1]
    for a, b in zip(cuts, cuts[1:]):
        planks.append(board(b + 0.04, a - 0.04, -half, half, 0, rng))
    for s in (-1, 1):
        metal.append(beam((-NOSE + 0.12, s * (half + 0.1), -0.2), (-x1, s * (half + 0.1), -0.2), 0.2, mix(ORANGE, C["rust"], 0.25), 0.46, bevel=0))
        metal.append(beam((-NOSE + 0.3, s * 2.6, -0.5), (-x1 + 0.1, s * 2.6, -0.5), 0.26, GIRDER, 0.42, bevel=0))
        # pile under the outer corner, post of the rail on the same line
        foot, head = V((-21.7, s * 5.1, DEEP)), V((-20.72, s * (half - 0.2), -0.95))
        long = (head - foot).length
        at = lambda z: long * (z - DEEP) / (head.z - DEEP)
        metal.append(pipe(foot, head, [(0, 0.42, SHED), (at(WATER + 0.4), 0.42, SHED), (at(WATER + 0.4), 0.42, SALT), (at(WATER + 0.75), 0.42, TUBE), (long, 0.42, TUBE)], 5, ends=(False, True)))
        metal.append(bar(foot.lerp(head, at(-2.35) / long), (-15.4, s * 3.1, -0.75), 0.15, STEEL, 5))
        for x in (-14.15, -20.72):
            metal.append(pipe((x, s * (half + 0.3), -0.55), (x, s * (half + 0.3), 9), [(0, 0.15, GIRDER), (3.45, 0.15, TUBE), (3.45, 0.15, ORANGE), (3.9, 0.15, worn(ORANGE))], 5, ends=(False, True)))
        metal += [bar((-14.15, s * (half + 0.3), h), (-20.72, s * (half + 0.3), h), r, TUBE if h > 2 else STEEL, 5 if h > 2 else 4) for h, r in ((2.95, 0.1), (1.6, 0.07))]
    metal.append(box((-20.72, 0, -0.84), (0.34, 2 * half + 0.5, 0.3), GIRDER, bevel=0))
    metal.append(box((-x1 - 0.02, 0, -0.14), (0.16, 2 * half + 0.1, 0.34), mix(ORANGE, C["rust"], 0.25), bevel=0))
    metal += [bar((-20.72, half + 0.3, h), (-20.72, -0.9, h), r, TUBE if h > 2 else STEEL, 4) for h, r in ((2.95, 0.1), (1.6, 0.07))] + [bar((-20.72, -half - 0.3, h), (-20.72, -0.9, h), r, TUBE if h > 2 else STEEL, 4) for h, r in ((2.95, 0.1), (1.6, 0.07))]
    # boom: mast, arm with stay, winch, line over the wheel, bucket
    mx, my = -20.55, -0.9
    metal += [lid((mx, my, 0.1), (0.9, 0.9, 0.22), DARK), pipe((mx, my, 0.15), (mx, my, 9), [(0, 0.2, CREAM), (4.4, 0.2, CREAM), (4.4, 0.2, ORANGE), (4.95, 0.2, ORANGE), (4.95, 0.2, CREAM), (5.5, 0.17, CREAM)], 5, ends=(False, True))]
    metal += [bar((mx, my, 4.85), (mx - 4.55, my, 5.85), 0.13, CREAM, 5), bar((mx, my, 3.3), (mx - 2.4, my, 5.35), 0.09, STEEL, 4), bar((mx, my, 5.55), (mx - 4.4, my, 5.9), 0.035, DARK, 3)]
    metal.append(pipe((mx - 4.55, my - 0.1, 5.68), (mx - 4.55, my + 1, 5.68), [(0, 0.3, DARK), (0.1, 0.18, STEEL), (0.2, 0.3, DARK)], 6))
    metal += [pipe((mx + 0.42, my - 0.34, 2.6), (mx + 0.42, my + 1, 2.6), [(0, 0.38, DARK), (0.1, 0.22, ROPE), (0.58, 0.22, ROPE), (0.68, 0.38, DARK)], 6), box((mx + 0.2, my, 2.6), (0.3, 0.5, 0.5), DARK, bevel=0)]
    metal += [box((mx + 0.66, my + 0.4, 2.6), (0.56, 0.08, 0.1), STEEL, bevel=0), bar((mx + 0.9, my + 0.4, 2.6), (mx + 0.9, my + 0.75, 2.6), 0.08, ORANGE, 5)]
    metal += [bar((mx + 0.4, my, 2.8), (mx - 0.1, my + 0.25, 4.9), 0.04, ROPE, 3), bar((mx - 0.1, my + 0.25, 4.9), (mx - 4.5, my + 0.02, 5.93), 0.04, ROPE, 3), bar((mx - 4.78, my, 5.7), (mx - 4.78, my, 0.35), 0.04, ROPE, 3)]
    bucket = [lathe([(0, -0.5), (0.34, -0.5), (0.5, 0.45), (0.4, 0.15), (0, 0.15)], STEEL, 7, [DARK, DARK, CREAM, C["teal_deep"], C["teal_deep"]]), line([(-0.48, 0, 0.42), (-0.3, 0, 0.9), (0, 0, 1.08), (0.3, 0, 0.9), (0.48, 0, 0.42)], 0.04, DARK, 3)]
    metal += put(bucket, (mx - 4.76, my, -0.7), roll=3)
    # rack with six bottles, one is still empty
    rack, rx, ry = [], -17.6, 3.75
    for s in (-1, 1):
        rack += [bar((s * 1.35, y, 0), (s * 1.35, y, 3.8), 0.08, DARK, 4) for y in (-0.34, 0.34)]
    for z in (0.55, 2.0, 3.72):
        rack.append(box((0, 0, z), (2.8, 0.78, 0.1), STEEL if z < 3 else mix(ORANGE, C["rust"], 0.2), bevel=0))
        if z < 3:
            rack.append(bar((-1.35, -0.37, z + 0.55), (1.35, -0.37, z + 0.55), 0.045, CREAM, 3))
    tones = [k.rgb(64, 122, 110), k.rgb(96, 128, 78), k.rgb(58, 104, 126), k.rgb(128, 128, 70)]
    for i in range(6):
        x, z = (-0.95, -0.25, 0.9, -0.95, 0.3, 0.95)[i], 0.6 if i < 3 else 2.05
        fill = mix(CREAM, STEEL, 0.4) if i == 4 else tones[i % 4]
        rack.append(pipe((x, 0, z), (x, 0, 9), [(0, 0.24, mix(fill, SOOT, 0.5)), (0.68, 0.25, fill)] + ([(0.68, 0.25, ORANGE if i % 3 else DARK), (1.05, 0.12, ORANGE if i % 3 else DARK)] if i != 4 else []), 6, ends=(False, True)))
    metal += put(rack, (rx, ry, 0), yaw=2)
    stool = []
    for s in (-1, 1):
        stool += [bar((s * 0.6, -0.6, 0.02), (s * 0.6, 0.6, 1.62), 0.07, STEEL, 4), bar((s * 0.5, 0.6, 0.02), (s * 0.5, -0.6, 1.62), 0.07, STEEL, 4)]
    stool += [bar((-0.64, y, 1.6), (0.64, y, 1.6), 0.07, STEEL, 4) for y in (-0.6, 0.6)]
    stool.append(o.cloth([[(-0.56 + 1.12 * i, -0.62 + 1.24 * j / 3, 1.68 - 0.2 * math.sin(j / 3 * math.pi)) for j in range(4)] for i in range(2)], 0.06, C["olive"]))
    metal += put(stool, (-16.9, 1.3, 0), yaw=24)
    return metal, planks


def mooring():
    """Side where boats lie (+X): ladder, two bollards with a line, three fenders."""
    metal, planks = [], []
    lx = s6.LADDER_X
    for s in (-1, 1):
        x = lx + s * 1.05
        metal.append(line([(x, 13.35, -6.4), (x, 13.35, 2.2), (x, 12.85, 2.65), (x, 12.35, 2.2), (x, 12.35, 0.0)], 0.12, ORANGE, 4))
        metal.append(lid((x, 12.35, 0.08), (0.42, 0.42, 0.14), DARK))
        metal.append(box((x, 13.16, -0.5), (0.3, 0.5, 0.24), DARK, bevel=0))
    metal += [bar((lx - 1.05, 13.35, -5.9 + 0.95 * i), (lx + 1.05, 13.35, -5.9 + 0.95 * i), 0.1, CREAM, 3) for i in range(7)]
    for x, y in s6.BOLLARDS:
        metal.append(pipe((x, y, 0), (x, y, 9), [(0, 0.44, worn(DARK)), (0.14, 0.27, DARK), (0.14, 0.27, ORANGE), (0.74, 0.27, ORANGE), (0.88, 0.44, worn(DARK)), (1.08, 0.36, DARK)], 6, ends=(False, True)))
        planks += wood([pipe((x, y, 0.24), (x, y, 9), [(0, 0.27, C["bark_dark"]), (0.18, 0.44, ROPE), (0.37, 0.27, C["bark_dark"])], 6, ends=(False, False))])
    (b0, by), (b1, _) = s6.BOLLARDS
    planks += wood([line([(b0 + 0.35, by, 0.42), (b0 + 1.1, by - 0.1, 0.1), (b1 - 1.1, by + 0.1, 0.1), (b1 - 0.35, by, 0.42)], 0.09, ROPE, 3)])
    planks += wood([line([(b0 - 0.3, by + 0.2, 0.42), (b0 - 0.5, by + 1.0, 0.12), (b0 - 0.5, by + 1.25, -0.4), (b0 - 0.45, by + 1.5, -2.6), (b0 - 0.2, by + 2.0, -3.5)], 0.09, ROPE, 3)])
    o.warp(metal + planks, s6.to_side)
    for y in (3.45, 1.25, -0.95):
        rubber, timber_ = fender(y)
        metal += rubber
        planks += timber_
    return metal, planks


def lake_platform():
    rng = random.Random(83)
    top, edge = deck_floor(rng)
    recolor(top, soot([(0, 0)], 5.0, (120, 2.6), 0.86, 9))
    metal, planks, glow = top + edge, [], []
    for q in range(8):
        d = way_of(q)
        p = d * 12.0
        parts = flush_lamp(p.x, p.y, 22.5 + 45 * q)
        metal += parts[:1]
        glow += parts[1:]
    # below: tray, eight spokes on a ring of girders, four inner piles
    metal.append(raw([oct_at(NOSE - 0.4, q, -0.3) for q in range(8)], [tuple(range(8))[::-1]], [mix(SOOT, DARK, 0.5)] * 8, "Tray"))
    for q in range(8):
        metal.append(bar(oct_at(0.5, q, -0.62), oct_at(12.4, q, -0.62), 0.36, GIRDER, 4))
        metal.append(bar(oct_at(7.4, q, -1.2), oct_at(7.4, q + 1, -1.2), 0.38, mix(GIRDER, DARK, 0.4), 4))
        if q % 2 == 0:
            a = oct_at(7.4, q, -1.4).lerp(oct_at(7.4, q + 1, -1.4), 0.5)
            b = V((a.x * 1.22, a.y * 1.22, DEEP))
            metal.append(pipe(b, a, [(0, 0.5, SHED), ((a - b).length * 0.88, 0.5, SHED), ((a - b).length * 0.9, 0.5, TUBE), ((a - b).length, 0.5, TUBE)], 5, ends=(False, False)))
    for q in PILES:
        metal += pile(q, rng)
        if q not in (1, 2):
            metal.append(clamp(q, -2.3 if q not in (0, 7) else -2.55))
    # braces: short knees up to the edge beam, long crosses between neighbours down into the water
    for q in range(8):
        e = (q + 1) % 8
        pair = []
        for i, j in ((q, e), (e, q)):
            if i in (1, 2):
                continue
            z = -2.3 if i not in (0, 7) else -2.55
            a, b = on_pile(i, z), on_pile(j, z)
            goal = oct_at(NOSE - 0.25, i, -0.95).lerp(oct_at(NOSE - 0.25, j, -0.95), 0.3)
            metal.append(bar(a + UP * 0.1, goal, 0.16, TUBE, 4))
        if q == 7 or 1 in (q, e) and 2 in (q, e):
            continue  # boats and the ladder; the cliff
        for i, j, off in ((q, e, 0.22), (e, q, -0.22)):
            a, b = on_pile(i, -2.3 if i not in (0, 7) else -2.55), on_pile(j, -7.4)
            way = V(((a + b) / 2)[:2]).normalized().to_3d() * off
            pair.append((a, b))
            metal.append(bar(a + way, b + way, 0.15, mix(TUBE, SHED, 0.3), 4))
    for more, boards, *lamp in (shore_walk(rng), balcony(rng), mooring()):
        metal += more
        planks += boards
        glow += lamp[0] if lamp else []
    # weed and rust on everything that stands in the water
    low = lambda ob: min(v.co.z for v in ob.data.vertices) < WATER + 0.2 and not ob.name.startswith("Pipe")
    recolor([ob for ob in flat([metal, planks]) if low(ob)], lambda p, c: mix(c, SHED, 0.9 * min(max((WATER + 0.9 - p.z) / 0.9 + noise.noise(p * 1.3) * 0.5, 0), 1)))
    recolor(edge, lambda p, c: mix(c, C["rust"], 0.5 * min(max(noise.noise(p * 0.9) * 1.8 - 0.15, 0), 1)))
    return o.done(mat(METAL, metal) + mat(WOOD, planks) + glow, reach=1.7, shade=0.5, ground=0.0, smooth=32)
