"""Second version of the open tram car (docs/stil/technik-liste.md, number 5): a riveted body of single plates between ribs, on a
frame with axles, tank and real couplings. Same origin, seats, lamp and outer measure as the first one in kit_move.py, and the
same coupling as tram_engine: hook with pin behind, fork in front. Exported by kit_move.py OUT tram_car. Front is -Y."""
import math
import random

from mathutils import Vector

import kit_move as m
from landing2 import bar, hazard, lid, line, pipe, raw
from outpost import C, FABRIC, GLOW, beam, box, lathe, make, mat, mix, put, rod, tint, worn

V, TAU, UP = Vector, math.tau, Vector((0, 0, 1))
CREAM, STEEL, DARK, PAINT, SOOT, LAMP, GUN, PAD, STRAP = m.CREAM, m.STEEL, m.DARK, m.PAINT, m.SOOT, m.LAMP, m.GUN, m.PAD, m.STRAP
WHITE = mix(CREAM, (1, 1, 1), 0.12)
BARE = mix(STEEL, CREAM, 0.3)


def rivets(points, normal, r=0.05, color=None):
    """Small pointed heads that grow out of the sheet."""
    w = V(normal).normalized()
    u = w.orthogonal().normalized()
    v = w.cross(u)
    color = color or mix(STEEL, DARK, 0.35)
    verts, faces, colors = [], [], []
    for p in points:
        p, i = V(p), len(verts)
        verts += [p + (u * math.cos(q) + v * math.sin(q)) * r - w * 0.01 for q in (0.4, 1.97, 3.54, 5.11)] + [p + w * r * 0.8]
        faces += [(i + q, i + (q + 1) % 4, i + 4) for q in range(4)]
        colors += [color] * 4 + [worn(color)]
    return raw(verts, faces, colors, "Rivets")


def plate(quad, color, out, rng, thick=0.09, gap=0.03, bevel=0.035, studs=(2, 2), chip=0.45):
    """One sheet of the body: bevelled rim, a row of rivets along its upper and lower edge, now and then a corner without paint."""
    q = [V(p) for p in quad]
    normal = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
    if normal.dot(V(out)) < 0:
        q.reverse()
        normal = -normal
    middle = sum(q, V()) / 4

    def ring(by, h):
        pts = []
        for i in range(4):
            a, b, c = q[i - 1], q[i], q[(i + 1) % 4]
            pts.append(b + (a - b).normalized() * by + (c - b).normalized() * by + normal * h)
        return pts
    foot, edge, top = ring(gap, 0), ring(gap, thick - bevel), ring(gap + bevel, thick)
    low, rim = mix(color, DARK, 0.55), worn(color)
    verts, colors = foot + edge + top, [low] * 4 + [rim] * 8
    faces = [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in (0, 1) for i in range(4)]
    bare = rng.randrange(4) if rng.random() < chip else None
    face = []
    for i in range(4):
        b = top[i]
        if i == bare:  # jagged corner down to the metal, same plane, so nothing flickers
            a, c = top[i - 1], top[(i + 1) % 4]
            p, r = b.lerp(a, rng.uniform(0.28, 0.5)), b.lerp(c, rng.uniform(0.28, 0.5))
            s = b.lerp(middle + normal * thick, rng.uniform(0.22, 0.34))
            s += normal * (thick - (s - q[0]).dot(normal))
            face += [p, s, r]
            i0 = len(verts)
            verts += [b, r, s, p]
            colors += [BARE, BARE, mix(BARE, DARK, 0.3), BARE]
            faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
        else:
            face.append(b)
    i0 = len(verts)
    verts += face
    colors += [color] * len(face)
    faces.append(tuple(range(i0, i0 + len(face))))
    out_ = [raw(verts, faces, colors, "Sheet")]
    if studs:
        t = ring(gap + bevel + 0.075, thick)
        across, spots = studs[0], []
        rows = ((t[0], t[1]), (t[3], t[2])) if studs[1] == 2 else (((t[0] + t[3]) / 2, (t[1] + t[2]) / 2),)
        for a, b in rows:
            spots += [a.lerp(b, i / (across - 1)) for i in range(across)]
        out_.append(rivets(spots, normal))
    return out_


def side(s, rng):
    """Flared wall: dark skirt with an orange rail like the engine, three bays of plates between ribs, grab rail, step."""
    at = lambda y, t, off=0.0: V((s * (2.1 + 0.26 * t + off), y, -0.18 + 1.36 * t - off * 0.19))
    way = (s, 0, -0.19)
    out = []
    y0, y1 = -1.3, 2.85
    whole = [at(y0, 0), at(y1, 0), at(y1, 1), at(y0, 1)]
    out += [make([p - V((s * 0.02, 0, 0)) for p in whole], [(0, 1, 2, 3)], GUN, face_out=(-s, 0, 0)), make(whole, [(0, 1, 2, 3)], SOOT, face_out=(s, 0, 0))]
    bays = ((-1.24, -0.09), (0.05, 1.38), (1.52, 2.78))
    for i, (a, b) in enumerate(bays):
        tone = mix(PAINT, C["rust"], 0.08) if i == 0 else tint(WHITE, rng, 0.05)
        if i == 1 and s > 0:
            tone = BARE  # a plate that was replaced and never painted
        out += plate([at(a, 0.36), at(b, 0.36), at(b, 0.98), at(a, 0.98)], tone, way, rng, studs=(3, 2), chip=0.7)
        out += plate([at(a, 0.02), at(b, 0.02), at(b, 0.3), at(a, 0.3)], mix(GUN, STEEL, 0.3) if i != 2 else tint(WHITE, rng, 0.06), way, rng, studs=(3, 1), chip=0.2)
    # marks on the orange bay: two bars lean towards the door
    for j in (0, 1):
        y = -0.98 + j * 0.34
        quad = [at(y + 0.14, 0.46, 0.145), at(y + 0.3, 0.46, 0.145), at(y + 0.12, 0.88, 0.145), at(y - 0.04, 0.88, 0.145)]
        out.append(make(quad, [(0, 1, 2, 3)], WHITE, face_out=way, name="Mark"))
    # hatch for the tools in the middle bay: lid, hinges, latch
    out.append(put_on(at, s, (0.34, 1.08), (0.46, 0.86), mix(CREAM, STEEL, 0.25) if s < 0 else WHITE))
    out += [box(at(y, 0.9, 0.16), (0.07, 0.16, 0.09), DARK, bevel=0) for y in (0.5, 0.92)] + [box(at(0.71, 0.5, 0.19), (0.07, 0.24, 0.07), PAINT, bevel=0)]
    # ribs
    for y in (-0.02, 1.45):
        out.append(beam(at(y, -0.02, 0.06), at(y, 1.0, 0.06), 0.15, DARK, 0.2, bevel=0))
    out.append(beam(at(-1.33, -0.03, 0.03), at(-1.33, 1.05, 0.03), 0.18, DARK, 0.18, bevel=0))
    out.append(beam(at(2.9, -0.03, 0.0), at(2.9, 1.0, 0.0), 0.2, DARK, 0.2, bevel=0))
    # upper rail, orange rub rail below like on the engine
    out += [beam((s * 2.38, -1.4, 1.22), (s * 2.38, 2.98, 1.22), 0.2, DARK, 0.14, bevel=0), box((s * 2.24, 0.78, -0.24), (0.14, 4.25, 0.14), PAINT, bevel=0)]
    # grab rail on three feet, upright handle at the door
    rail = [(s * 2.42, -1.33, 1.25), (s * 2.5, -1.16, 1.92), (s * 2.5, 2.68, 1.92), (s * 2.42, 2.86, 1.25)]
    out.append(line(rail, 0.07, PAINT, 5))
    out += [bar((s * 2.4, y, 1.25), (s * 2.5, y, 1.9), 0.05, DARK, 4) for y in (0.1, 1.45)] + [lid((s * 2.41, y, 1.31), (0.2, 0.26, 0.08), DARK) for y in (-1.3, 0.1, 1.45, 2.84)]
    # step: open grating in a frame on two brackets
    out += [box((s * 2.285, y, -0.25), (0.59, 0.1, 0.17), STEEL, bevel=0) for y in (-2.42, -1.48)] + [box((s * x, -1.95, -0.27), (0.1, 0.88, 0.13), PAINT if x > 2.4 else STEEL, bevel=0) for x in (2.53, 2.3, 2.1)]
    return out


def put_on(at, s, ys, ts, color):
    """Hatch lid that lies on a plate of the side wall."""
    low, high = 0.085, 0.145
    base = [at(y, t, low) for y, t in ((ys[0], ts[0]), (ys[1], ts[0]), (ys[1], ts[1]), (ys[0], ts[1]))]
    top = [at(y, t, high) for y, t in ((ys[0] + 0.04, ts[0] + 0.03), (ys[1] - 0.04, ts[0] + 0.03), (ys[1] - 0.04, ts[1] - 0.03), (ys[0] + 0.04, ts[1] - 0.03))]
    faces = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7)]
    return raw(base + top, faces if s > 0 else [f[::-1] for f in faces], [DARK] * 4 + [worn(color)] * 4, "Hatch")


def nose(rng):
    """Front wall: three facets, lower row orange, upper row white, hand bar on top."""
    low, high = -0.18, 1.5
    foot = [(-2.06, -2.5), (-1.5, -2.84), (1.5, -2.84), (2.06, -2.5)]
    head = [(-2.14, -2.56), (-1.56, -2.94), (1.56, -2.94), (2.14, -2.56)]
    at = lambda i, t: V((*foot[i], low)).lerp(V((*head[i], high)), t)
    out = []
    for i in range(3):
        a, b = (lambda t, i=i: at(i, t)), (lambda t, i=i: at(i + 1, t))
        way = (b(0) - a(0)).cross(UP)
        back = [a(0), b(0), b(1), a(1)]
        inn = way.normalized() * -0.05
        out += [make(back, [(0, 1, 2, 3)], SOOT, face_out=way), make([p + inn for p in back], [(0, 1, 2, 3)], GUN, face_out=-way)]
        cuts = ((0, 0.5), (0.5, 1)) if i == 1 else ((0, 1),)
        for u, w in cuts:
            for t0, t1, tone in ((0.02, 0.3, mix(PAINT, C["rust"], 0.08)), (0.33, 0.97, tint(WHITE, rng, 0.05))):
                out += plate([a(t0).lerp(b(t0), u), a(t0).lerp(b(t0), w), a(t1).lerp(b(t1), w), a(t1).lerp(b(t1), u)], tone, way, rng, studs=(3 if i == 1 else 2, 1 if t0 < 0.1 else 2), chip=0.6)
        out.append(beam(a(1.0) - way.normalized() * 0.02, b(1.0) - way.normalized() * 0.02, 0.15, DARK, 0.22, bevel=0))
    out += [beam(at(i, 0.0), at(i, 1.0), 0.16, DARK, bevel=0) for i in (0, 1, 2, 3)]
    # hand bar, feet, service hatch with vent between the plates
    out.append(line([(-1.5, -2.92, 1.52), (-1.42, -2.88, 2.1), (1.42, -2.88, 2.1), (1.5, -2.92, 1.52)], 0.07, PAINT, 5))
    out += [lid((s * 1.5, -2.92, 1.61), (0.26, 0.2, 0.1), DARK) for s in (-1, 1)]
    out += put(m.vent(3), (0, -3.0, 0.88))
    # fork that takes the pin of the hook in front, brake hose beside it
    out += [box((0, -2.72, 0.22), (0.66, 0.5, 0.12), DARK, bevel=0)] + [box((s * 0.25, -3.07, 0.22), (0.16, 0.36, 0.12), STEEL, bevel=0) for s in (-1, 1)]
    out += [line([(-0.72, -2.98, 0.1), (-0.7, -3.14, -0.05), (-0.52, -3.18, -0.24), (-0.34, -3.14, -0.12), (-0.25, -3.02, 0.15)], 0.055, SOOT, 4), pipe((-0.72, -2.84, 0.1), (-0.72, -4, 0.1), [(0, 0.12, STEEL), (0.16, 0.12, worn(STEEL))], 6, ends=(False, True))]
    return out


def tail(rng):
    """Back wall: white plates, tail light as on the engine, striped bumper, hook with pin."""
    low, high, out = -0.18, 1.2, []
    at = lambda x, t, off=0.0: V((x * (2.1 + 0.3 * t), 2.85 + 0.1 * t + off, low + (high - low) * t))
    way = (0, 1, 0)
    whole = [at(-1, 0), at(1, 0), at(1, 1), at(-1, 1)]
    out += [make(whole, [(0, 1, 2, 3)], SOOT, face_out=way), make([p - V((0, 0.05, 0)) for p in whole], [(0, 1, 2, 3)], GUN, face_out=(0, -1, 0))]
    xs = (-0.96, -0.34, 0.34, 0.96)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        tone = mix(PAINT, C["rust"], 0.08) if i == 1 else tint(WHITE, rng, 0.05)
        out += plate([at(a, 0.34), at(b, 0.34), at(b, 0.97), at(a, 0.97)], tone, way, rng, studs=(3, 2), chip=0.5)
    out += [beam(at(x, 0.3, 0.05), at(x, 1.0, 0.05), 0.13, DARK, 0.16, bevel=0) for x in (-0.34, 0.34)]
    out.append(beam((-2.46, 2.96, 1.22), (2.46, 2.96, 1.22), 0.16, DARK, 0.2, bevel=0))
    out += [box((0, 3.02, 0.74), (1.06, 0.12, 0.28), DARK, bevel=0)] + mat(GLOW, box((0, 3.08, 0.74), (0.86, 0.07, 0.13), PAINT, bevel=0))
    # bumper with slanting stripes
    out.append(box((0, 2.98, 0.07), (4.1, 0.3, 0.4), DARK, bevel=0))
    strip = hazard((-1.95, -0.08), (-0.42, -0.08), (-0.42, 0.22), (-1.95, 0.22), 0, 5, tones=(PAINT, WHITE), slant=0.9)
    other = hazard((0.42, -0.08), (1.95, -0.08), (1.95, 0.22), (0.42, 0.22), 0, 5, tones=(WHITE, PAINT), slant=-0.9)
    for ob in (strip, other):
        for v in ob.data.vertices:
            v.co = V((v.co.x, 3.185, v.co.y))
        ob.data.update()
        for p in ob.data.polygons:
            if p.normal.y < 0:
                p.flip()
        out.append(ob)
    out += [box((0, 3.05, 0.0), (0.42, 0.62, 0.24), DARK, bevel=0), rod((0, 3.22, -0.25), (0, 3.22, 0.3), 0.14, STEEL, 7)]
    out += [line([(0.72, 3.1, 0.02), (0.72, 3.26, -0.1), (0.52, 3.28, -0.3), (0.32, 3.18, -0.12)], 0.055, SOOT, 4)]
    return out


def chassis():
    """Two long channels, axles with springs, air tank on one side and battery on the other."""
    out = [box((0, 0, -0.07), (4.1, 5.5, 0.24), GUN, bevel=0)] + [box((s * 1.05, 0, -0.34), (0.3, 5.3, 0.34), DARK, bevel=0) for s in (-1, 1)]
    for s in (-1, 1):
        for y in (-1.95, 1.95):
            out += [m.wheel((s * 1.72, y, -0.45), 0.45, 0.5, s, 8, worn(STEEL))]
            hub = V((s * 1.96, y, -0.45))  # the top of the tyre (0.0) stays inside the floor slab (-0.19 to 0.05)
            out.append(rivets([hub + V((0, math.cos(q) * 0.16, math.sin(q) * 0.16)) for q in (0.3, 1.87, 3.44, 5.01)], (s, 0, 0), 0.05, DARK))
            out.append(box((s * 1.36, y, -0.28), (0.2, 1.1, 0.2), STEEL, bevel=0))
    out += [bar((-1.5, y, -0.45), (1.5, y, -0.45), 0.1, STEEL, 5) for y in (-1.95, 1.95)]
    tank = [(0, 0.12, STEEL), (0.1, 0.27, WHITE), (0.5, 0.27, WHITE), (0.5, 0.27, PAINT), (0.72, 0.27, PAINT), (0.72, 0.27, WHITE), (1.7, 0.27, WHITE), (1.8, 0.12, STEEL)]
    out.append(pipe((1.72, -0.9, -0.5), (1.72, 2, -0.5), tank, 8))
    out += [box((1.72, y, -0.3), (0.16, 0.12, 0.36), DARK, bevel=0) for y in (-0.55, 0.3)]
    out += [box((-1.72, 0, -0.47), (0.56, 1.7, 0.5), mix(C["olive"], GUN, 0.4), bevel=0), box((-1.72, 0, -0.47), (0.62, 0.14, 0.56), DARK, bevel=0)]
    return out


def benches():
    out = []
    for y, deep, top in ((-0.4, 1.62, 1.15), (1.52, 1.4, 1.2)):
        out += [box((0, y + 0.1, (top - 0.24) / 2), (3.9, deep - 0.3, top - 0.24), STEEL, bevel=0), box((0, y, top - 0.26), (4.08, deep, 0.1), DARK, bevel=0)]
        out += [m.pad((s * 1.02, y, top - 0.11), (1.94, deep - 0.06, 0.22)) for s in (-1, 1)]
    for s in (-1, 1):  # drawers below the front bench
        out += [box((s * 0.95, -1.08, 0.45), (1.6, 0.1, 0.6), mix(CREAM, STEEL, 0.3), bevel=0), box((s * 0.95, -1.15, 0.58), (0.5, 0.06, 0.1), PAINT, bevel=0)]
    for y, z, tall in ((0.58, 1.9, 1.15), (2.52, 1.95, 1.2)):
        out += [mat(FABRIC, box((s * 1.02, y, z), (1.86, 0.2, tall - 0.1), PAD, (-7, 0, 0), bevel=0)) for s in (-1, 1)] + [beam((s * 1.7, y + 0.06, 0.0), (s * 1.7, y + 0.24, 2.5), 0.14, DARK, 0.1, bevel=0) for s in (-1, 1)]
        out.append(box((0, y + 0.1, z + tall / 2 - 0.02), (3.96, 0.16, 0.1), DARK, (-7, 0, 0), bevel=0))
        out.append(box((0, y + 0.125, z - 0.05), (3.9, 0.05, tall - 0.3), mix(STEEL, DARK, 0.3), (-7, 0, 0), bevel=0))
    return out


def hoops(rng):
    """Two bent hoops pushed together at the corners, ties between them, rolled sail on the rear one, lamp under the front one."""
    out = []
    for y in (0.82, 2.68):
        pts = [(-2.28, y, 1.28), (-2.28, y, 4.9), (-1.55, y, 5.82), (1.55, y, 5.82), (2.28, y, 4.9), (2.28, y, 1.28)]
        out.append(line(pts, 0.12, mix(DARK, STEEL, 0.15), 6))
        for s in (-1, 1):
            out += [lid((s * 2.3, y, 1.38), (0.42, 0.46, 0.18), GUN)]
            out.append(pipe((s * 2.28, y, 4.2), (s * 2.28, y, 9), [(0, 0.12, PAINT), (0.02, 0.17, PAINT), (0.42, 0.17, worn(PAINT)), (0.44, 0.12, PAINT)], 6, ends=(False, False)))
            out.append(lid((s * 2.28, y, 3.0), (0.32, 0.32, 0.2), STEEL))
    for s in (-1, 1):
        out += [bar((s * 1.62, 0.8, 5.72), (s * 1.62, 2.7, 5.72), 0.08, DARK, 5), bar((s * 2.28, 0.84, 4.1), (s * 2.28, 2.66, 3.05), 0.065, STEEL, 4), bar((s * 2.28, 0.84, 3.0), (s * 2.28, 2.66, 4.1), 0.065, STEEL, 4)]
        out.append(box((s * 2.28, 1.75, 3.57), (0.08, 0.34, 0.34), PAINT, (45, 0, 0), bevel=0))
    c = C["canvas"]
    roll = lathe([(0, -1.35), (0.2, -1.33), (0.26, -1.2), (0.24, -0.4), (0.25, 0.4), (0.27, 1.2), (0.2, 1.33), (0, 1.35)], c, 7, [STRAP, c, c, mix(c, C["earth"], 0.25), c, c, c, STRAP])
    out += mat(FABRIC, put([roll], (0, 2.66, 6.12), roll=90)) + mat(FABRIC, [box((x, 2.66, 6.08), (0.11, 0.6, 0.6), STRAP, bevel=0) for x in (-0.85, 0.85)])
    out += [lid((x, 2.66, 5.93), (0.2, 0.34, 0.14), GUN) for x in (-0.85, 0.85)]
    out += [box((0, 0.82, 5.62), (1.24, 0.5, 0.2), GUN, bevel=0), box((0, 0.82, 5.74), (0.3, 0.3, 0.14), DARK, bevel=0)] + mat(GLOW, box((0, 0.82, 5.47), (0.9, 0.3, 0.12), LAMP, bevel=0))
    return out


def tram_car():
    rng = random.Random(22)
    out = chassis() + side(-1, rng) + side(1, rng) + nose(rng) + tail(rng) + benches() + hoops(rng)
    m.grime(out, -0.9, 0.75, 0.5)
    return m.finish(out, reach=1.1, shade=0.5, ground=0.0, smooth=25)
