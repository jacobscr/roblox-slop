"""Pictures of the places for the star map and the flight curtain: one landscape per landing site, 16:9.

  python tools/model/postcards.py FOLDER pompom_dunes [width] [samples]

Needs the `bpy` wheel (pip install bpy, same Python version) and no Studio. 512 px with 24 samples is enough to judge the
composition (some seconds), 1536 px with 200 samples is the final picture. Rules and lessons: docs/stil/vorschaubilder.md.
Pompom Meadow is a real picture from the game and has no scene here. As soon as a place is built, a real picture replaces its scene.
"""

import math
import random
import sys
from pathlib import Path

import bpy  # has to come before mathutils
import numpy as np
from mathutils import Vector

sys.path.append(str(Path(__file__).parent))
import postcard_kit as k
from postcard_kit import A, Heap, Paint, lin, noise, smooth


# Pink Dunes: the crest of the Great Dune leads to the Rose Spires, black basalt in front, one green spot ------------------------


def crest_line(points, steps=16):
    out = []
    p = [Vector(q) for q in points]
    for i in range(len(p) - 1):
        a, b, before, after = p[i], p[i + 1], p[max(i - 1, 0)], p[min(i + 2, len(p) - 1)]
        for s in range(steps):
            t = s / steps
            out.append(0.5 * (2 * a + (b - before) * t + (2 * before - 5 * a + 4 * b - after) * t * t + (3 * a - before - 3 * b + after) * t**3))
    out.append(p[-1])
    return A([tuple(q) for q in out])


def crested(x, y, h, line, left, right, bend=1.5):
    """A dune with a sharp crest along `line`; reach in studs to both sides, seen in the direction of the line."""
    best, side, tall, total = np.full(x.shape, 1e9), np.zeros(x.shape), 0.0, 0.0
    for a, b in zip(line[:-1], line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(x - a[0] - dx * t, y - a[1] - dy * t)
        off = (dx * (y - a[1]) - dy * (x - a[0])) / math.hypot(dx, dy)
        # at a corner both segments are equally near: the one seen more squarely knows the right side, else the slope gets flutes
        near = (d < best - 1e-6) | ((d < best + 1e-6) & (abs(off) > abs(side)))
        best = np.where(near, d, best)
        side = np.where(near, off, side)
        weight = (d + 0.5) ** -8.0  # inside a bend the nearest point jumps, its height must not
        tall, total = tall + weight * (a[2] + (b[2] - a[2]) * t), total + weight
    tall = tall / total
    reach = np.where(side > 0, left, right)
    share = np.clip(1 - best / reach, 0, 1)
    return np.maximum(h, h + np.maximum(tall - h, 0) * share**bend)


def palm(heap_wood, heap_leaf, at, tall, seed):
    rng = random.Random(seed)
    a, bend = rng.random() * math.tau, rng.uniform(0.12, 0.3) * tall
    stem = [(at[0] + math.cos(a) * bend * t * t, at[1] + math.sin(a) * bend * t * t, at[2] - 1 + (tall + 1) * t, 0.75 - 0.35 * t) for t in np.linspace(0, 1, 9)]
    heap_wood.add(*k.tube(stem, 7), tone=rng.random())
    top = Vector(stem[-1][:3])
    for i in range(15):  # fans: a stalk and a folded half disc of blades
        turn = i * 2.4 + rng.uniform(-0.3, 0.3)
        rise = rng.uniform(-0.5, 0.9) if i < 11 else rng.uniform(-1.2, -0.7)
        out = Vector((math.cos(turn), math.sin(turn), rise)).normalized()
        hub = top + out * tall * 0.13
        heap_wood.add(*k.tube([(*top, 0.12), (*hub, 0.08)], 4), tone=0.4)
        side = out.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(out)
        for b in range(11):
            way = (out * math.cos((b - 5) * 0.27) + side * math.sin((b - 5) * 0.27)).normalized()
            long = tall * rng.uniform(0.2, 0.27) * (1 - abs(b - 5) * 0.045)
            across = way.cross(up).normalized() * long * 0.06
            mid = hub + way * long * 0.55 + up * long * 0.05
            tip = hub + way * long - Vector((0, 0, long * 0.3))
            heap_leaf.add([tuple(hub), tuple(mid - across), tuple(tip), tuple(mid + across)], [(0, 1, 2), (0, 2, 3)], rng.random() if i < 11 else -0.3)


def pompom_dunes():
    Paint.haze = (lin("#E2B59A"), 120, 620, 0.86)
    light = Vector((-0.86, 0.34, 0.36))
    k.sky([(0.0, lin("#EFC6A2")), (0.07, lin("#E9BFA0")), (0.2, lin("#C3B6AC")), (0.45, lin("#7FA3B4")), (1.0, lin("#456F8C"))],
          clouds=(lin("#FBE3CB"), 0.75, 4), light=lin("#A98E90", 1.05), glow=(light, lin("#FFB070", 0.35), 9))
    k.sun(light, lin("#FFD9A8"), 4.6, 1.2)
    k.planet((0.0, 1, 0.33), 9000, 420, lin("#E9CDB8"), lin("#C79F92"), lin("#F3DCC6"), light, 0.62, (30, 22))

    crest = crest_line([(40, -40, -4), (8, 8, 1), (-14, 40, 8), (-19, 74, 19), (-44, 112, 37), (-58, 160, 60), (-96, 222, 84), (-170, 280, 82), (-300, 330, 50)])
    low = crest_line([(150, 60, 3), (96, 96, 9), (84, 128, 13), (120, 165, 12)])
    far = crest_line([(-20, 330, 8), (70, 360, 30), (190, 350, 34), (330, 400, 16)])

    def land(x, y):
        h = noise(x, y, 130, 3, 2) * 3.5 + noise(x + y * 0.5, y, 38, 8, 2) * 1.1
        pool = np.hypot((x - 29) / 24, (y - 88) / 17)
        h = crested(x, y, h, far, 110, 130, 1.3)
        h = crested(x, y, h, low, 50, 46, 1.3)
        h = crested(x, y, h, crest, 170, 70, 1.25)
        return h * smooth(0.9, 2.1, pool) - 1.6 * (1 - smooth(0.7, 1.15, pool))

    sand = Paint("Sand")
    x, y, z = sand.xyz()
    wind = sand.node("CombineXYZ", {0: sand.math("ADD", sand.math("MULTIPLY", x, 0.42), sand.math("MULTIPLY", y, 1.0)), 1: sand.math("MULTIPLY", x, 0.12), 2: 0.0})
    ripple = sand.node("TexWave", {"Vector": wind, "Scale": 0.42, "Distortion": 3.2, "Detail": 2.0, "Detail Scale": 0.35}, out=1)
    near = sand.step(150, 20, sand.node("CameraData", out=2))
    patch = sand.noise(0.022, 4.0)
    color = sand.mix(sand.step(0.35, 0.68, patch), lin("#DFA584"), lin("#D2A05C"))
    color = sand.mix(sand.math("MULTIPLY", sand.step(6, -1.5, z), 0.55), color, lin("#A8654C"))
    color = sand.mix(sand.math("MULTIPLY", sand.math("MULTIPLY", sand.step(0.45, 0.1, ripple), near), 0.35), color, lin("#B06E52"))
    color = sand.mix(sand.step(0.1, -0.7, z), color, lin("#6F5B3E"))
    grain = sand.bump(sand.noise(1.7, 5.0), 0.12, 0.5)
    sandy = sand.done(color, 0.95, sand.bump(ripple, sand.math("MULTIPLY", near, 0.55), 0.6, grain))
    k.ground("Land", land, sandy, near=5, far=1500, rows=560, cols=640)

    water = Paint("Water")
    ring = water.xyz()
    deep = water.step(0.95, 0.35, water.node("VectorMath", {0: water.node("CombineXYZ", {0: water.math("DIVIDE", water.math("SUBTRACT", ring[0], 29), 22), 1: water.math("DIVIDE", water.math("SUBTRACT", ring[1], 88), 16)})}, out=1, operation="LENGTH"))
    pool = water.done(water.mix(deep, lin("#6FB5AC"), lin("#2F7C80")), 0.08, water.bump(water.noise(0.9, 2.0), 0.08, 0.2), shine=0.6)
    k.mesh("Pool", [(-6, 62, -0.4), (66, 62, -0.4), (66, 116, -0.4), (-6, 116, -0.4)], [(0, 1, 2, 3)], pool)

    # banded sandstone: cream, rust, mauve; sand lies on everything that looks up
    band = Paint("Bands")
    x, y, z = band.xyz()
    level = band.math("ADD", z, band.math("MULTIPLY", band.noise(0.03, 3.0), 9.0))
    pile = band.math("FRACT", band.math("DIVIDE", level, 46.0))
    C, R, M, O = lin("#E8CFAE"), lin("#9A4A35"), lin("#8A5A63"), lin("#C98563")
    layers = band.ramp(pile, [(0.0, O), (0.13, C), (0.19, R), (0.34, O), (0.43, M), (0.5, C), (0.55, O), (0.7, R), (0.76, C), (0.8, M), (0.92, O)], hard=True)
    stain = band.noise(0.35, 5.0, band.stretch((1, 1, 0.12)))
    layers = band.mix(band.math("MULTIPLY", band.step(0.45, 0.75, stain), 0.45), layers, lin("#7A4038"))
    layers = band.mix(band.step(0.6, 0.85, band.up()), layers, lin("#DDA684"))
    stone = band.done(layers, 0.95, band.bump(band.noise(0.28, 8.0, band.stretch((1, 1, 2.4))), 0.55, 2.2))
    for i, (at, rx, ry, tall) in enumerate([((150, 400, -4), 62, 46, 98), ((262, 470, -4), 84, 60, 122), ((48, 560, -4), 58, 50, 80), ((-62, 640, -4), 50, 40, 112), ((420, 560, -4), 90, 60, 84)]):
        k.mesa(f"Mesa{i}", at, rx, ry, tall, stone, seed=11 + i * 7)
    for i, (at, r, tall) in enumerate([((98, 262, 4), 9, 47), ((118, 280, 4), 7, 34), ((84, 292, 4), 6, 29)]):
        k.mesa(f"Tower{i}", at, r, r * 0.9, tall, stone, seed=40 + i, rows=60, cols=90, flare=0.25, steps=4, rough=1.5)

    # basalt: six-sided columns, broken at different heights, pieces in the sand at the foot
    black = Paint("Basalt")
    shade = black.mix(black.tone(), lin("#2B2427"), lin("#514548"))
    shade = black.mix(black.math("MULTIPLY", black.step(0.75, 0.95, black.up()), 0.75), shade, lin("#B98468"))
    shade = black.mix(black.math("MULTIPLY", black.step(0.55, 0.75, black.noise(0.25, 5.0)), 0.5), shade, lin("#6E5650"))
    basalt = black.done(shade, 0.8, black.bump(black.noise(0.9, 6.0), 0.35, 0.5), shine=0.4)
    rose = Paint("Quartz")
    x, y, z = rose.xyz()
    seen = rose.node("LayerWeight", {0: 0.35}, out=1)
    milk = rose.mix(rose.step(0.3, 0.75, rose.noise(0.16, 3.0)), lin("#A9756C"), lin("#D9A79C"))
    milk = rose.mix(rose.math("MULTIPLY", rose.step(34, 8, z), 0.75), milk, lin("#5B4444"))
    milk = rose.mix(rose.math("MULTIPLY", rose.step(0.62, 0.8, rose.noise(0.5, 4.0, rose.stretch((1, 1, 0.2)))), 0.6), milk, lin("#F3DDD0"))
    milk = rose.mix(rose.step(0.35, 0.9, seen), milk, lin("#FBE6DA"))
    quartz = rose.done(milk, 0.22, glow=lin("#E89A80"), power=0.12, shine=0.7)

    def organ(at, wide, tall, size, seed, lean=(0.0, 0.0)):
        rng = random.Random(seed)
        heap, tops = Heap(), []
        n = int(wide / size) + 1
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                px, py = (i + (j % 2) * 0.5) * size * 1.74, j * size * 1.5
                d = math.hypot(px, py * 1.2) / wide
                if d > 1:
                    continue
                crown = (1 - d**2.2) * (0.8 + 0.3 * float(noise(px + seed * 9, py, wide * 0.7, seed, 2)))
                h = tall * max(crown, 0.06) + rng.uniform(-0.07, 0.07) * tall
                if rng.random() < 0.1:
                    h *= 0.55
                base = at[2] - 2
                heap.add(*k.prism((at[0] + px, at[1] + py, base), h, size * 0.985, 6, lean, seed=rng.random(), squash=0.05, cut=rng.uniform(-0.3, 0.3), sink=8), tone=rng.random())
                tops.append((h, px, py))
        for _ in range(14):
            a, r = rng.uniform(0, math.tau), wide * rng.uniform(1.0, 1.55)
            px, py = at[0] + math.cos(a) * r, at[1] + math.sin(a) * r
            s = size * rng.uniform(0.7, 1.5)
            heap.add(*k.block((px, py, float(land(A([px]), A([py]))[0]) + s * 0.25), (s * 2.2, s * 1.1, s), (rng.uniform(-20, 20), rng.uniform(-25, 25), rng.uniform(0, 180)), rng.random()), tone=rng.random())
        heap.build("Organ", basalt, bevel=size * 0.07)
        return tops

    organ((70, 176, 0), 40, 50, 3.0, 5)
    organ((120, 196, 0), 20, 30, 2.8, 15)
    organ((26, 196, 0), 12, 22, 2.4, 25)  # the foot of the Rose Spires
    spires = Heap()
    for i, (px, py, tall, r, lx, ly) in enumerate([(70, 176, 82, 5.0, 0.04, 0), (59, 175, 62, 3.9, -0.1, 0), (80, 178, 68, 4.0, 0.12, 0), (65, 170, 44, 2.6, -0.04, 0), (89, 176, 50, 3.0, 0.2, 0), (50, 177, 44, 2.7, -0.2, 0), (76, 169, 46, 2.5, 0.1, 0)]):
        broken = i in (4, 6)
        spires.add(*k.prism((px, py, 6), tall * (0.8 if broken else 1), r, 6, (lx, ly), tip=0 if broken else 0.16, cut=0.9 if broken else 0, seed=i + 3, taper=0.35, sink=6), tone=i / 6)
    spires.build("Spires", quartz, bevel=0.25)
    organ((35, 36, 0), 9.5, 15, 1.5, 9, (0.05, 0))
    organ((-40, 40, 0), 8, 12, 1.5, 21, (0.1, 0.02))

    wood, leaf = Heap(), Heap()
    for i, (px, py, tall) in enumerate([(8, 104, 21), (13, 110, 27), (20, 112, 18), (53, 104, 24), (46, 109, 16), (60, 97, 13), (2, 97, 12)]):
        palm(wood, leaf, (px, py, float(land(A([px]), A([py]))[0])), tall, i + 2)
    bark = Paint("Bark")
    wood.build("Trunks", bark.done(bark.mix(bark.tone(), lin("#6B4A38"), lin("#8F6A4C")), 0.95), flat=False)
    green = Paint("Fans")
    leaf.build("Fans", green.done(green.ramp(green.tone(), [(0.0, lin("#A8894F")), (0.05, lin("#4C5E42")), (1.0, lin("#8A9C5C"))]), 0.8))

    # dry grass: only at the foot of the dunes and at the basalt, out of the wind
    straw, rng = Heap(), random.Random(4)
    for cx, cy, n, tall in [(28, 30, 60, 3.4), (33, 25, 45, 2.8), (-5, 57, 40, 2.6), (12, 73, 60, 3.2), (4, 88, 60, 3.0), (54, 76, 50, 3.4), (14, 24, 30, 2.2)]:
        for _ in range(n):
            px, py = cx + rng.gauss(0, 1.5), cy + rng.gauss(0, 1.1)
            z0, a, h, b = float(land(A([px]), A([py]))[0]) - 0.1, rng.uniform(0, math.tau), tall * rng.uniform(0.5, 1), rng.uniform(0.1, 0.5)
            w = 0.07 + 0.04 * tall / 3
            top = (px + math.cos(a) * h * b + 0.3 * h, py + math.sin(a) * h * b, z0 + h)
            straw.add([(px - w, py, z0), (px + w, py, z0), top], [(0, 1, 2)], rng.random())
    dry = Paint("Straw")
    straw.build("Straw", dry.done(dry.mix(dry.tone(), lin("#A9844A"), lin("#DDBF7E")), 0.9))
    k.camera((6, -14, 19), (13, 100, 27), 30)


# Crystal Hollow: inside a broken geode, leaning slate, one giant matt crystal with a living vein --------------------------------


def crystal_paint(name, body, core, power, vein=False):
    """Matt outside; only the core, a vein or the tip glows. `tone` of a point: 0 foot .. 1 tip."""
    p = Paint(name)
    up = p.tone()
    face = p.node("LayerWeight", {0: 0.4}, out=1)
    cloud = p.noise(0.22, 5.0, p.stretch((1, 1, 0.35)))
    color = p.mix(p.step(0.3, 0.7, cloud), lin(body[0]), lin(body[1]))
    color = p.mix(p.math("MULTIPLY", p.step(0.45, 0.95, face), 0.6), color, lin(body[2]))
    inner = p.math("MULTIPLY", p.step(0.75, 0.1, face), p.step(0.3, 0.65, cloud))
    glow = p.math("MULTIPLY", inner, p.math("ADD", 0.12, p.math("POWER", up, 2.2)))
    if vein:
        crack = p.noise(0.16, 3.0, p.stretch((1, 1, 0.07)), 0.5, 0.25)  # long upright veins that wander and break off
        line = p.step(0.02, 0.0, p.math("ABSOLUTE", p.math("SUBTRACT", crack, 0.5)))
        line = p.math("MULTIPLY", line, p.step(0.38, 0.6, p.noise(0.07, 3.0)))
        glow = p.math("ADD", p.math("MULTIPLY", glow, 0.3), p.math("MULTIPLY", line, 1.3))
    return p.done(color, 0.3, p.bump(cloud, 0.15, 0.6), glow=lin(core), power=p.math("MULTIPLY", glow, power), shine=0.6)


def spike(heap, foot, tall, radius, lean, seed, sides=6):
    points, faces = k.prism(foot, tall, radius, sides, lean, tip=0.24, seed=seed, taper=0.16, sink=radius)
    at = len(heap.v)
    heap.v.extend(points)
    heap.f.extend([tuple(i + at for i in f) for f in faces])
    heap.t.extend([float(np.clip((q[2] - foot[2]) / tall, 0, 1)) for q in points])


def druse(heap, at, tall, count, seed, spread=0.55, out=(0, 0)):
    """Crystals from one common point: one leader, the others lean away from it and get shorter."""
    rng = random.Random(seed)
    spike(heap, at, tall, tall * 0.1, (out[0] * 0.5, out[1] * 0.5), seed)
    for i in range(count):
        a, far = rng.uniform(0, math.tau), rng.uniform(0.25, 1)
        h = tall * (0.78 - 0.5 * far) * rng.uniform(0.7, 1.15)
        foot = (at[0] + math.cos(a) * far * tall * 0.2, at[1] + math.sin(a) * far * tall * 0.2, at[2] - tall * 0.02)
        spike(heap, foot, h, h * rng.uniform(0.09, 0.15), (math.cos(a) * far * spread + out[0], math.sin(a) * far * spread + out[1]), rng.random())


def slabs(heap, field, count, seed, size=(6, 16), dip=20, sink=0.3):
    """Slate: broken plates, all tipped the same way. field(rng) -> (x, y, z, scale) or None."""
    rng = random.Random(seed)
    for _ in range(count):
        spot = field(rng)
        if spot is None:
            continue
        x, y, z, s = spot
        w = rng.uniform(*size) * s
        box = (w * rng.uniform(0.8, 1.5), w * rng.uniform(0.6, 1.1), w * rng.uniform(0.16, 0.34))
        heap.add(*k.block((x, y, z - box[2] * sink), box, (rng.uniform(-5, 5), dip + rng.uniform(-5, 5), rng.uniform(-28, 28)), rng.random(), 0.11), tone=rng.random())


def glimmer_hollow():
    Paint.haze = (lin("#1E2A4E"), 70, 380, 0.8)
    k.sky([(0.0, lin("#2A3566")), (0.15, lin("#1D2450")), (0.45, lin("#111533")), (1.0, lin("#080A1C"))], stars=1.5, light=lin("#4A5A86", 0.5),
          glow=((-0.06, 1, 0.3), lin("#3A6FA8", 0.22), 16))
    k.sun((-0.35, 0.75, 0.75), lin("#A9C4F2"), 1.5, 4)

    def land(x, y):
        wall = smooth(40, 150, np.abs(x + 6) * 1.1 - np.minimum(y, 220) * 0.12 + noise(x, y, 60, 5, 3) * 14)
        back = smooth(240, 330, y + noise(x, 0 * y, 60, 9, 2) * 26) * 46
        h = wall * 92 + back + noise(x, y, 26, 2, 3) * 1.6
        # leaning beds: a long back to the left, a broken edge to the right
        u = (x * 0.94 + z_wave(x, y)) / 15.0
        h = h + (u - np.floor(u)) * 4.4 * (0.25 + wall)
        pool = np.hypot((x - 4) / 34, (y - 78) / 30) + noise(x, y, 17, 12, 2) * 0.16
        return np.where(pool < 1.25, h * smooth(0.86, 1.25, pool) - 2.2 * (1 - smooth(0.7, 1.0, pool)), h)

    def z_wave(x, y):
        return noise(x, y, 44, 21, 2) * 12 + y * 0.25

    slate = Paint("Slate")
    x, y, z = slate.xyz()
    line = slate.noise(0.5, 6.0, slate.stretch((0.35, 0.35, 3.0), (0, math.radians(20), 0)))
    color = slate.mix(slate.step(0.3, 0.7, line), lin("#23283A"), lin("#3E4660"))
    color = slate.mix(slate.math("MULTIPLY", slate.step(0.55, 0.9, slate.up()), 0.55), color, lin("#505A73"))
    moss = slate.math("MULTIPLY", slate.step(0.5, 0.62, slate.noise(0.07, 5.0)), slate.step(0.5, 0.85, slate.up()))
    color = slate.mix(slate.math("MULTIPLY", moss, 0.8), color, lin("#2C5A56"))
    color = slate.mix(slate.math("MULTIPLY", slate.node("Attribute", out=2, attribute_name="tone"), 0.25), color, lin("#6B7288"))
    dark = slate.done(color, 0.62, slate.bump(line, 0.6, 1.2), shine=0.45)
    k.ground("Land", land, dark, near=5, far=700, wide=60, rows=460, cols=560)

    water = Paint("Water")
    pool = water.done(lin("#0E3A4C"), 0.04, water.bump(water.noise(0.5, 2.0, water.stretch((1, 0.5, 1))), 0.06, 0.3), glow=lin("#1F7F94"), power=0.12, shine=0.9)
    k.mesh("Pool", [(-50, 36, -0.5), (56, 36, -0.5), (56, 124, -0.5), (-50, 124, -0.5)], [(0, 1, 2, 3)], pool)

    def ground_at(px, py):
        return float(land(A([px]), A([py]))[0])

    plates = Heap()

    def on_walls(rng):
        side = rng.choice((-1, 1))
        px, py = side * rng.uniform(48, 150), rng.uniform(40, 250)
        return px, py, ground_at(px, py) + 1, rng.uniform(0.7, 1.9)

    def at_feet(rng):
        a = rng.uniform(0, math.tau)
        px, py = 4 + math.cos(a) * rng.uniform(40, 54), 78 + math.sin(a) * rng.uniform(36, 48)
        return None if py < 42 and abs(px) < 30 else (px, py, ground_at(px, py) + 0.3, rng.uniform(0.25, 0.75))

    def on_back(rng):
        px, py = rng.uniform(-130, 130), rng.uniform(215, 330)
        return px, py, ground_at(px, py) + 1, rng.uniform(0.8, 1.9)

    slabs(plates, on_walls, 420, 3)
    slabs(plates, on_back, 260, 4)
    slabs(plates, at_feet, 90, 8)
    # the broken shell close to the eye: frames the picture left, right and above
    for i, (px, py, pz, s, tip) in enumerate([(-40, 30, 2, 20, 24), (-46, 36, 15, 22, 28), (-50, 44, 30, 24, 35), (-44, 40, 45, 22, 48), (-31, 42, 56, 20, 62), (47, 33, 1, 19, 14), (52, 40, 13, 22, 10), (56, 46, 27, 22, 4), (52, 46, 41, 20, -12), (41, 46, 52, 17, -30)]):
        plates.add(*k.block((px, py, pz), (s * 1.3, s, s * 0.62), (4, tip, i * 17 % 40 - 20), i + 2, 0.13), tone=(i * 0.37) % 1)
    plates.build("Plates", dark, bevel=0.35)

    violet = crystal_paint("Violet", ("#2E2850", "#4E3886", "#7F6BBB"), "#A978FF", 1.3)
    cyan = crystal_paint("Cyan", ("#2C5B78", "#3E7FA0", "#8FCBDD"), "#62E6F5", 1.7)
    giant = crystal_paint("Giant", ("#39386A", "#4A4C8A", "#8C93C9"), "#62E6F5", 2.2, vein=True)

    heart = Heap()
    spike(heart, (-8, 168, 4), 97, 13, (0.07, 0), 4)
    spike(heart, (-27, 172, 2), 60, 7.5, (-0.2, 0), 7)
    spike(heart, (12, 174, 2), 70, 8, (0.22, 0.02), 9)
    spike(heart, (-20, 158, 2), 40, 5.5, (-0.34, -0.1), 12)
    spike(heart, (8, 156, 2), 46, 5.5, (0.36, -0.1), 15)
    spike(heart, (-5, 152, 2), 26, 4, (0.05, -0.25), 18)
    heart.build("Pulse Spire", giant)

    old, young = Heap(), Heap()
    for at, tall, n, seed, out in [((-62, 104, 20), 46, 9, 2, (0.5, -0.1)), ((60, 128, 22), 54, 10, 5, (-0.45, -0.05)), ((-38, 44, 4), 20, 7, 8, (0.35, 0)), ((70, 78, 24), 30, 8, 14, (-0.6, 0)), ((-84, 170, 50), 50, 7, 17, (0.6, -0.1)), ((94, 196, 56), 56, 8, 19, (-0.5, -0.1))]:
        druse(old, (at[0], at[1], ground_at(at[0], at[1])), tall, n, seed, out=out)
    for at, tall, n, seed, out in [((40, 62, 0), 17, 9, 3, (-0.15, 0)), ((-43, 76, 0), 15, 8, 6, (0.25, 0)), ((30, 34, 0), 7, 7, 11, (0, 0)), ((38, 112, 0), 24, 8, 13, (0, 0)), ((-46, 128, 0), 26, 8, 16, (0.1, 0)), ((-25, 29, 0), 4, 5, 22, (0, 0))]:
        druse(young, (at[0], at[1], ground_at(at[0], at[1])), tall, n, seed, out=out)
    old.build("Old", violet, bevel=0.16)
    young.build("Young", cyan, bevel=0.1)
    for at, color, power in [((-8, 138, 34), "#62E6F5", 60000), ((38, 58, 14), "#62E6F5", 9000), ((-40, 72, 13), "#62E6F5", 8000), ((52, 118, 48), "#A978FF", 16000), ((-52, 98, 46), "#A978FF", 14000), ((-30, 40, 14), "#A978FF", 4500), ((36, 108, 24), "#62E6F5", 12000), ((29, 31, 7), "#62E6F5", 1200)]:
        k.lamp(at, lin(color), power, 2.5)

    # mushrooms in the wet corner on the left: dark caps, only the gills glow
    caps, stems, gills = Heap(), Heap(), Heap()
    rng = random.Random(5)
    for px, py, tall in [(-25, 40, 21), (-32, 47, 29), (-20, 45, 13), (-33, 40, 15), (-16.5, 42, 6), (-22, 36, 7.5), (46, 88, 19), (52, 84, 26), (41, 90, 11)]:
        z0 = ground_at(px, py)
        lx = rng.uniform(-0.15, 0.15)
        stems.add(*k.tube([(px + lx * t * tall, py, z0 - 0.5 + t * tall, tall * (0.075 - 0.035 * t)) for t in np.linspace(0, 1, 6)], 8), tone=0.5)
        wide, top = tall * rng.uniform(0.34, 0.46), (px + lx * tall, py, z0 - 0.5 + tall)
        n, rings = 20, [(0.04, 0.42), (0.45, 0.36), (0.8, 0.2), (1.0, 0.0), (0.93, -0.06)]
        edge = [1 + 0.16 * math.sin(3 * a + px) + rng.uniform(-0.06, 0.06) for a in range(n)]
        pts = [(top[0] + math.cos(math.tau * i / n) * wide * r * edge[i], top[1] + math.sin(math.tau * i / n) * wide * r * edge[i], top[2] + h * wide + lx * r * wide * math.cos(math.tau * i / n)) for r, h in rings for i in range(n)]
        caps.add(pts, [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(4) for i in range(n)], rng.random())
        under = [(q[0], q[1], q[2]) for q in pts[4 * n :]] + [(top[0], top[1], top[2] + 0.1 * wide)]
        m = n * 4  # thin blades: every second one is dark
        rim = [under[i // 4 % n] if i % 4 == 0 else tuple(A(under[i // 4 % n]) * (1 - i % 4 / 4) + A(under[(i // 4 + 1) % n]) * (i % 4 / 4)) for i in range(m)]
        for i in range(m):
            a, b, c = Vector(rim[i]), Vector(rim[(i + 1) % m]), Vector(under[-1])
            a2, b2 = a.lerp(c, 0.55), b.lerp(c, 0.55)
            gills.add([tuple(a), tuple(b), tuple(b2), tuple(a2)], [(0, 1, 2, 3)], 1.0 if i % 2 else 0.25)
            gills.add([tuple(a2), tuple(b2), tuple(c)], [(0, 1, 2)], 0.45 if i % 2 else 0.1)
    caps.build("Caps", Paint("Cap").done(lin("#2F4B5C"), 0.6), flat=False)
    stems.build("Stems", Paint("Stem").done(lin("#5A6A7C"), 0.8), flat=False)
    gills.build("Gills", (lamella := Paint("Gill")).done(lin("#1F5F70"), 0.6, glow=lin("#4FE0CF"), power=lamella.math("MULTIPLY", lamella.tone(), 0.75)), flat=False)

    # a small camp on the right shore: the only warm light, and a measure for the size of it all
    camp(ground_at, 27, 117)
    k.camera((2, -8, 14), (-9, 100, 33), 26)


def camp(ground_at, px, py):
    z = max(ground_at(px, py), 0) + 1.6
    wood, cloth = Heap(), Heap()
    wood.add(*k.block((px, py, z), (13, 9, 0.5), (0, 0, 8), 1, 0.01), tone=0.4)
    for dx, dy in ((-5.5, -3.5), (5.5, -3.5), (-5.5, 3.5), (5.5, 3.5)):
        wood.add(*k.tube([(px + dx, py + dy, z - 7, 0.3), (px + dx, py + dy, z + 1.6, 0.3)], 6), tone=0.2)
    for i, dx in enumerate((-2.8, 2.9)):
        w, d, h = 2.3, 3.2, 4.0 - i * 0.6
        a = [(px + dx - w, py - d, z), (px + dx + w, py - d, z), (px + dx, py - d, z + h), (px + dx - w, py + d, z), (px + dx + w, py + d, z), (px + dx, py + d, z + h)]
        cloth.add(a, [(0, 3, 5, 2), (1, 2, 5, 4), (3, 4, 5)], 0.5)
    wood.add(*k.tube([(px + 5.6, py, z, 0.16), (px + 5.6, py, z + 9, 0.1)], 6), tone=0.9)
    wood.build("Deck", Paint("Deck").done(lin("#8A7F72"), 0.8))
    cloth.build("Tents", Paint("Cloth").done(lin("#D6CFC0"), 0.9, glow=lin("#FFB765"), power=0.45))
    lights = Heap()
    for q in ((px - 2.8, py - 2.6, z + 1.2), (px + 2.9, py - 2.6, z + 1.1), (px + 5.6, py, z + 9.2)):
        lights.add(*k.block(q, (0.9, 0.9, 1.1), seed=1, rough=0.02))
    lights.build("Lights", Paint("Warm").light(lin("#FFB765"), 7.0))
    k.lamp((px, py - 5, z + 3), lin("#FFB765"), 2600, 0.6)


# Frost Lake: a still, frozen fjord at dusk, the Fallen Comet with its tail of frozen gas, the warm lights of Ember Harbor ----------


def fir(wood, green, at, tall, seed):
    """Snow fir: whorls of hanging branches, each a bent, drooping wedge, so that the outline stays ragged."""
    rng = random.Random(seed)
    lean = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))
    wood.add(*k.tube([(at[0] + lean[0] * t * tall, at[1] + lean[1] * t * tall, at[2] - 1 + t * (tall + 1), tall * 0.03 * (1 - t * 0.9)) for t in (0, 0.5, 1)], 6), tone=0.5)
    levels = int(7 + tall * 0.16)
    for i in range(levels):
        t = 0.13 + 0.85 * i / levels
        reach = tall * 0.25 * (1 - t) ** 0.8 * rng.uniform(0.85, 1.12) + 0.02 * tall
        z, n = at[2] + t * tall, 9 if t < 0.7 else 6
        cx, cy = at[0] + lean[0] * t * tall, at[1] + lean[1] * t * tall
        for j in range(n):
            a = (j + (i % 2) * 0.5 + rng.uniform(-0.2, 0.2)) / n * math.tau
            far, wide = reach * rng.uniform(0.75, 1.15), 0.46 * math.tau / n
            drop = reach * rng.uniform(0.45, 0.65)
            p0 = (cx, cy, z + tall * 0.055)
            l = (cx + math.cos(a - wide) * far * 0.66, cy + math.sin(a - wide) * far * 0.66, z - drop * 0.72)
            r = (cx + math.cos(a + wide) * far * 0.66, cy + math.sin(a + wide) * far * 0.66, z - drop * 0.72)
            m = (cx + math.cos(a) * far * 0.6, cy + math.sin(a) * far * 0.6, z - drop * 0.22)
            e = (cx + math.cos(a) * far, cy + math.sin(a) * far, z - drop)
            green.add([p0, l, e, r, m], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], rng.random())


def house(parts, at, size, turn, seed, lit=(1, 1)):
    """Dark timber on a stone base, steep roof with snow, small warm windows."""
    wood, roof, stone, glow = parts
    w, d, h = size
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def put(x, y, z):
        return (at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z)

    def box(heap, x0, x1, y0, y1, z0, z1, tone=0.5):
        heap.add([put(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], tone)

    box(stone, -w / 2 - 0.4, w / 2 + 0.4, -d / 2 - 0.4, d / 2 + 0.4, -6, 1.4)
    box(wood, -w / 2, w / 2, -d / 2, d / 2, 1.4, h, 0.3)
    top = h + w * 0.75
    wood.add([put(-w / 2, -d / 2, h), put(w / 2, -d / 2, h), put(0, -d / 2, top), put(-w / 2, d / 2, h), put(w / 2, d / 2, h), put(0, d / 2, top)], [(0, 1, 2), (5, 4, 3)], 0.45)
    for side in (-1, 1):  # two thick roof halves, overhanging
        ex, ez = side * (w / 2 + 1.2), h - 1.2 * 1.5
        q = [put(x, y, z + t) for y in (-d / 2 - 1.2, d / 2 + 1.2) for x, z in ((0, top + 0.2), (ex, ez)) for t in (0, 0.7)]
        roof.add(q, [(0, 2, 3, 1), (4, 5, 7, 6), (1, 3, 7, 5), (0, 4, 6, 2), (2, 6, 7, 3), (0, 1, 5, 4)], 0.5)
    box(stone, w * 0.2, w * 0.2 + 1.5, d * 0.1, d * 0.1 + 1.5, h, top + 2.2)
    for i in range(lit[0]):
        x = (i + 0.5) / lit[0] * w - w / 2
        box(glow, x - 0.8, x + 0.8, -d / 2 - 0.12, -d / 2, h * 0.45, h * 0.45 + 2.0)
    for i in range(lit[1]):
        y = (i + 0.5) / lit[1] * d - d / 2
        box(glow, -w / 2 - 0.12, -w / 2, y - 0.8, y + 0.8, h * 0.45, h * 0.45 + 2.0)
    box(glow, -0.6, 0.6, -d / 2 - 0.12, -d / 2, h + w * 0.2, h + w * 0.2 + 1.3)


def glimmer_lake():
    Paint.haze = (lin("#8FA3C4"), 120, 760, 0.85)
    low = Vector((-0.55, 0.8, 0.2))
    k.sky([(0.0, lin("#E9B79B")), (0.06, lin("#D9AFA6")), (0.17, lin("#8E9CC0")), (0.38, lin("#40618F")), (1.0, lin("#16294F"))], stars=0.9, light=lin("#6F86B4", 0.85),
          glow=(low, lin("#FF9A5C", 0.4), 14))
    k.sun(low, lin("#FFC49A"), 2.6, 2)

    def land(x, y):
        bend = 34 * np.sin(y / 190.0) - 10
        open_ = 66 + y * 0.13 + noise(x * 0, y, 60, 4, 2) * 16
        d = np.abs(x - bend) - open_
        left = x < bend
        wall = smooth(0, 190, d)
        rough = noise(x, y, 105, 31, 5, ridged=True)
        h = wall * np.where(left, 190, 165) * (0.45 + 0.85 * rough)
        h = h + smooth(-3, 9, d) * 5 + smooth(0, 30, d) * noise(x, y, 17, 6, 3) * 3.5
        end = smooth(520, 800, y) * (90 + 190 * noise(x, y, 190, 77, 5, ridged=True))
        h = np.maximum(h, end)
        quay = (1 - smooth(20, 46, np.hypot((x - 60) / 1.2, y - 92)))  # level ground for the harbor
        h = h * (1 - quay) + quay * 4.2
        return np.where(d < -3, np.minimum(h, -0.6 + end + quay * 6), h) - 0.4

    def ground_at(px, py):
        return float(land(A([float(px)]), A([float(py)]))[0])

    rock = Paint("Gneiss")
    x, y, z = rock.xyz()
    fold = rock.node("TexWave", {"Vector": rock.stretch((1, 1, 1), (0.5, 0.35, 0)), "Scale": 0.035, "Distortion": 7.0, "Detail": 4.0, "Detail Scale": 0.6}, out=1)
    color = rock.mix(rock.step(0.35, 0.8, fold), lin("#414C58"), lin("#5F6B78"))
    color = rock.mix(rock.math("MULTIPLY", rock.step(0.6, 0.72, rock.noise(0.09, 6.0)), 0.5), color, lin("#6A5A50"))
    lying = rock.math("ADD", rock.up(), rock.math("MULTIPLY", rock.math("SUBTRACT", rock.noise(0.06, 6.0), 0.5), 0.55))
    snow = rock.step(0.66, 0.78, lying)
    color = rock.mix(snow, color, rock.mix(rock.noise(0.03, 3.0), lin("#C9D8E4"), lin("#EEF4F7")))
    k.ground("Land", land, rock.done(color, 0.85, rock.bump(rock.noise(0.18, 8.0, rock.stretch((1, 1, 0.5))), rock.math("SUBTRACT", 0.75, rock.math("MULTIPLY", snow, 0.62)), 2.5)), near=6, far=1300, wide=60, rows=900, cols=700)

    ice = Paint("Ice")
    warp = ice.node("VectorMath", {0: ice.place(), 1: ice.node("VectorMath", {0: ice.noise(0.05, 3.0, None), "Scale": 14.0}, operation="SCALE")}, operation="ADD")
    big = ice.cells(0.022, "DISTANCE_TO_EDGE", warp)
    small = ice.cells(0.085, "DISTANCE_TO_EDGE", warp)
    crack = ice.math("MAXIMUM", ice.step(0.035, 0.006, big), ice.math("MULTIPLY", ice.step(0.028, 0.0, small), 0.5))
    drift = ice.step(0.5, 0.66, ice.noise(0.028, 5.0, ice.stretch((1.7, 0.6, 1), (0, 0, 0.3))))
    color = ice.mix(ice.noise(0.02, 3.0), lin("#1F5470"), lin("#4F8CA6"))
    color = ice.mix(crack, color, lin("#CFE3EA"))
    color = ice.mix(ice.math("MULTIPLY", drift, 0.88), color, lin("#DDE8EF"))
    rough = ice.math("ADD", 0.07, ice.math("MULTIPLY", ice.math("MAXIMUM", drift, ice.math("MULTIPLY", crack, 0.6)), 0.7))
    k.mesh("Ice", [(-700, -50, 0), (700, -50, 0), (700, 1000, 0), (-700, 1000, 0)], [(0, 1, 2, 3)], ice.done(color, rough, ice.bump(ice.noise(0.25, 3.0), 0.05, 0.4), shine=0.8))

    # The Fallen Comet: a black, porous core, broken floes round it, the tail a frozen arc of gas
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=(0, 0, 0))
    ball = bpy.context.object
    at = A((-20, 178, 5.0))
    for v in ball.data.vertices:
        p = A(v.co)
        n = float(noise(A([p[0] * 2 + p[2]]), A([p[1] * 2 - p[2] * 1.3]), 0.8, 3, 4)[0])
        pit = float(noise(A([p[0] * 5 + p[2] * 3]), A([p[1] * 5 - p[2] * 3]), 1.0, 8, 2, ridged=True)[0])
        v.co = Vector(at + p * A((15, 14, 12.5)) * (1 + 0.2 * n - 0.16 * pit))
    soot = Paint("Core")
    ember = soot.step(0.62, 0.72, soot.noise(0.2, 4.0))
    ball.data.materials.append(soot.done(soot.mix(ember, lin("#1D1F26"), lin("#3B424D")), 0.85, soot.bump(soot.cells(0.35), 0.7, 1.5), glow=lin("#62E6F5"), power=soot.math("MULTIPLY", soot.step(0.035, 0.0, soot.cells(0.12, "DISTANCE_TO_EDGE")), 1.2)))
    floes, rng = Heap(), random.Random(6)
    for i in range(46):
        a, far = rng.uniform(0, math.tau), rng.uniform(0.95, 2.0)
        px, py, s = at[0] + math.cos(a) * 17 * far, at[1] + math.sin(a) * 15 * far, rng.uniform(5, 13) * (1.5 - far * 0.45)
        tip = (2.1 - far) * 42 * rng.uniform(0.6, 1.1)
        floes.add(*k.block((px, py, s * 0.16), (s * 1.3, s, s * 0.22), (tip * math.sin(a) * 1.0, -tip * math.cos(a), rng.uniform(0, 180)), rng.random(), 0.12), tone=rng.random())
    blue = Paint("Floes")
    color = blue.mix(blue.tone(), lin("#3F86A6"), lin("#A9D0DE"))
    color = blue.mix(blue.step(0.6, 0.9, blue.up()), color, lin("#E6EEF2"))
    floes.build("Floes", blue.done(color, 0.25, shine=0.7), bevel=0.3)

    tail, rng = Heap(), random.Random(9)
    arc = [Vector(q) for q in crest_line([(-20, 178, 8), (-6, 182, 44), (26, 190, 78), (74, 204, 99), (134, 226, 102), (190, 250, 92)], 24)]
    for i, q in enumerate(arc):
        t = i / (len(arc) - 1)
        ahead = (arc[min(i + 1, len(arc) - 1)] - arc[max(i - 1, 0)]).normalized()
        across = ahead.cross(Vector((0, 1, 0))).normalized()
        thick = 9.5 * (1 - t) ** 0.7 + 0.8
        for j in range(4):
            off = across * rng.gauss(0, 0.33) * thick + Vector((0, rng.gauss(0, 0.5) * thick, 0))
            long, wide = rng.uniform(9, 17) * (1.05 - 0.5 * t), thick * rng.uniform(0.16, 0.36)
            way = (ahead + across * rng.uniform(-0.16, 0.16)).normalized()
            s1, s2 = way.cross(Vector((0.1, 1, 0))).normalized(), None
            s2 = way.cross(s1)
            mid = q + off
            ring = [mid + (s1 * math.cos(b) + s2 * math.sin(b)) * wide for b in (math.tau * m / 5 for m in range(5))]
            pts = [tuple(mid - way * long * 0.45)] + [tuple(v) for v in ring] + [tuple(mid + way * long)]
            tail.add(pts, [(0, 1 + (m + 1) % 5, 1 + m) for m in range(5)] + [(6, 1 + m, 1 + (m + 1) % 5) for m in range(5)], t)
    gas = Paint("Frozen gas")
    edge = gas.node("LayerWeight", {0: 0.45}, out=1)
    color = gas.mix(gas.tone(), lin("#6FC3DC"), lin("#CBE9F2"))
    tail.build("Tail", gas.done(gas.mix(gas.step(0.3, 0.9, edge), color, lin("#F1FBFF")), 0.2, glow=lin("#7FE0F2"), power=gas.math("ADD", 0.22, gas.math("MULTIPLY", gas.step(0.5, 0.0, gas.tone()), 0.35)), alpha=gas.math("SUBTRACT", 1.0, gas.math("MULTIPLY", gas.step(0.55, 1.0, gas.tone()), 0.75)), shine=0.8))
    k.lamp((at[0], at[1] - 26, 9), lin("#7FE0F2"), 9000, 3)

    # Ember Harbor on the right shore: the only warm colour
    wood, roof, stone, glow = parts = Heap(), Heap(), Heap(), Heap()
    for px, py, size, turn, lit in [(40, 84, (10, 12, 8), 14, (2, 2)), (57, 92, (12, 14, 11), -6, (3, 2)), (39, 110, (9.5, 11, 8), 18, (2, 2)), (71, 84, (10, 12, 8), 8, (2, 2)), (61, 122, (11, 13, 10), 4, (2, 2)), (80, 108, (11, 13, 9.5), -4, (2, 2))]:
        house(parts, (px, py, ground_at(px, py)), size, turn, 1, lit)
    for i in range(9):  # the pier on its posts
        px = 31 - i * 3.1
        wood.add(*k.block((px, 88 + i * 0.5, 2.3), (2.9, 5.4, 0.45), (0, 0, 8), i, 0.02), tone=(i * 0.3) % 1)
        if i % 3 == 0:
            for dy in (-2.4, 2.4):
                wood.add(*k.tube([(px, 88 + i * 0.5 + dy, -1, 0.28), (px, 88 + i * 0.5 + dy, 3.6 if dy < 0 else 2.2, 0.26)], 6), tone=0.2)
    for q in ((30, 85.4), (6.6, 89.4), (34, 72), (50, 74)):
        z0 = max(ground_at(*q), 2.2)
        wood.add(*k.tube([(q[0], q[1], z0 - 1, 0.2), (q[0], q[1], z0 + 6, 0.15)], 6), tone=0.2)
        glow.add(*k.block((q[0], q[1], z0 + 6.4), (0.9, 0.9, 1.2), seed=2, rough=0.02))
        k.lamp((q[0], q[1] - 1, z0 + 6), lin("#FFB35C"), 1500, 0.4)
    for q in ((37, 75, 9), (54, 82, 10), (32, 102, 9), (67, 74, 10)):
        k.lamp(q, lin("#FFB35C"), 2600, 0.8)
    plank = Paint("Planks")
    wood.build("Timber", plank.done(plank.mix(plank.tone(), lin("#4A3427"), lin("#7A5840")), 0.85, plank.bump(plank.noise(1.2, 3.0, plank.stretch((1, 1, 6))), 0.3, 0.2)))
    cover = Paint("Roofs")
    roof.build("Roofs", cover.done(cover.mix(cover.step(0.1, 0.4, cover.up()), lin("#39302C"), lin("#E3ECF2")), 0.85), bevel=0.15)
    stone.build("Bases", k.plain("Base", "#565F69", 0.9), bevel=0.1)
    glow.build("Windows", Paint("Window").light(lin("#FFB35C"), 4.5))
    smoke = Paint("Steam")
    puff = smoke.math("MULTIPLY", smoke.step(0.42, 0.75, smoke.noise(0.16, 4.0)), smoke.step(0.95, 0.2, smoke.node("LayerWeight", {0: 0.5}, out=1)))
    steam = smoke.light(lin("#E9D8D2"), 0.8, smoke.math("MULTIPLY", puff, 0.5))
    for px, py, z0 in ((60, 94, 26), (73.5, 86, 20), (41, 111, 20)):
        ob = k.mesh("Steam", *k.tube([(px + (t * 5) ** 1.6, py, z0 + t * 26, 0.7 + t * 4.5) for t in np.linspace(0, 1, 9)], 14), steam)
        ob.visible_shadow = False

    trunks, needles, rng = Heap(), Heap(), random.Random(12)
    spots = [(-34, 34, 30), (-42, 40, 36), (-50, 50, 30), (-39, 50, 22), (-60, 62, 34), (-31, 42, 13), (-36, 27, 11), (52, 40, 27), (60, 46, 33), (47, 46, 14), (70, 54, 28)]
    for _ in range(330):
        side = rng.choice((-1, 1))
        px, py = side * rng.uniform(58, 190), rng.uniform(70, 470)
        if float(noise(A([px]), A([py]), 45, 4, 2)[0]) > -0.05 and not (22 < px < 100 and 62 < py < 138):
            spots.append((px, py, rng.uniform(13, 31)))
    for i, (px, py, tall) in enumerate(spots):
        z0 = ground_at(px, py)
        slope = abs(ground_at(px + 4, py) - ground_at(px - 4, py)) / 8
        if 1.5 < z0 < 95 and (slope < 1.1 or i < 11):
            fir(trunks, needles, (px, py, z0 - 0.5), tall, i)
    trunks.build("Trunks", k.plain("Fir bark", "#3E3129", 0.9), flat=False)
    tree = Paint("Needles")
    color = tree.mix(tree.tone(), lin("#1F3633"), lin("#3F5C53"))
    load = tree.step(0.48, 0.66, tree.math("ADD", tree.up(), tree.math("MULTIPLY", tree.math("SUBTRACT", tree.noise(0.5, 3.0), 0.5), 0.7)))
    needles.build("Needles", tree.done(tree.mix(tree.math("MULTIPLY", load, 0.9), color, lin("#DDE8EF")), 0.9))

    # the northern light, faint behind the last daylight; its mirror lies in the ice
    veil = Paint("Aurora")
    part = veil.xyz(veil.node("TexCoord", out=2))
    fold = veil.noise(9.0, 4.0, veil.node("CombineXYZ", {0: part[0], 1: 0.0}))
    fade = veil.math("MULTIPLY", veil.step(0.0, 0.16, part[1]), veil.math("POWER", veil.math("SUBTRACT", 1.0, part[1]), 1.7))
    ends = veil.math("MULTIPLY", veil.step(0.0, 0.2, part[0]), veil.step(1.0, 0.75, part[0]))
    alpha = veil.math("MULTIPLY", veil.math("MULTIPLY", fade, ends), veil.step(0.28, 0.72, fold))
    sheet = veil.light(veil.mix(veil.step(0.1, 0.65, part[1]), lin("#5ADB9E"), lin("#7E5AC8")), 1.15, veil.math("MULTIPLY", alpha, 0.85))
    for path, z0, tall in (([(-1500, 2600), (-700, 2300), (-100, 2700), (500, 2350), (1500, 2900)], 760, 900), ([(-900, 3300), (0, 3000), (700, 3500), (2000, 3100)], 820, 800)):
        line = crest_line([(a, b, 0) for a, b in path], 40)
        n = len(line)
        ob = k.mesh("Aurora", [(q[0], q[1], z0) for q in line] + [(q[0] + 90, q[1], z0 + tall) for q in line], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], sheet)
        uv = ob.data.uv_layers.new(name="UV")
        for loop in ob.data.loops:
            i = loop.vertex_index
            uv.data[loop.index].uv = ((i % n) / (n - 1), 0.0 if i < n else 1.0)
        ob.visible_shadow = ob.visible_diffuse = False
    k.camera((0, -10, 18), (3, 100, 27), 25)


SCENES = {"pompom_dunes": (pompom_dunes, 0.0), "glimmer_hollow": (glimmer_hollow, 0.0), "glimmer_lake": (glimmer_lake, 0.0)}


def main():
    folder, name = Path(sys.argv[1]), sys.argv[2]
    width, samples = (int(x) for x in (sys.argv[3:5] or (512, 24)))
    folder.mkdir(parents=True, exist_ok=True)
    k.start()
    scene, exposure = SCENES[name]
    scene()
    k.render((folder / f"{name}.png").resolve(), width, samples, exposure)


if __name__ == "__main__":
    main()
