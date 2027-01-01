"""blender -b --factory-startup --python tools/model/cover.py -- OUT_DIR [clumps] [patches] [names]

Cover: the catch grounds of docs/KONZEPT.md, section 14. Tall grass, reeds, fern thicket, scree, heath and leaf drifts are for
Star Pals what water is for a fishing game: one sees from the plant itself that something can hide there.
Every model is a whole clump (5 to 9 studs), laid by the hundred and swayed as one piece. Origin = ground, middle; roots go
0.5 below it for slopes. A clump is never one dome: it is made of a few tussocks with their own height, lean and gap.
Leaves are single skins with soft normals that point mostly up (DoubleSided = true), so that a whole field shades as one surface.
Without names everything is exported; `clumps` draws the five views of each model, `patches` the test fields, `match` compares
the colour of near and far models.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.append(str(Path(__file__).parent))
import flora2 as f
import kit as k

rgb, mix, polar, ramp, even = k.rgb, k.mix, f.polar, f.ramp, f.even
TAU, UP, C = math.tau, Vector((0, 0, 1)), f.C
ROOT = -0.5
BLACK = (0.05, 0.08, 0.09)

# dark root to light tip
GRASS = (rgb(36, 60, 56), rgb(82, 108, 66), rgb(146, 150, 78), rgb(206, 190, 112))
STRAW = (rgb(66, 72, 54), rgb(136, 128, 78), rgb(188, 170, 106), rgb(214, 196, 138))
HEAD = (rgb(168, 146, 92), rgb(224, 208, 154))
REED = (rgb(32, 42, 36), rgb(46, 82, 62), rgb(96, 122, 72), rgb(164, 156, 94))
REED_DRY = (rgb(48, 44, 34), rgb(104, 90, 58), rgb(156, 136, 88), rgb(184, 164, 112))
CATTAIL = (rgb(58, 40, 30), rgb(104, 74, 50))
FERN = (rgb(52, 74, 46), rgb(98, 124, 66), rgb(134, 154, 82), rgb(190, 196, 120))
FERN_OLD = (rgb(40, 34, 30), rgb(76, 58, 42), rgb(112, 82, 54), rgb(136, 106, 70))
HEATH = (rgb(34, 42, 36), rgb(60, 76, 54), rgb(96, 108, 70), rgb(140, 138, 88))
VIOLET = (rgb(78, 76, 104), rgb(128, 124, 158))
OCHRE = (rgb(126, 106, 66), rgb(180, 158, 104))
RUST = (rgb(98, 62, 46), rgb(150, 100, 70))


class Skin(f.Skin):
    def object(self, name):
        keep, f.SUNK = f.SUNK, ROOT
        try:
            return super().object(name)
        finally:
            f.SUNK = keep

    def dart(self, at, way, up, long, wide, low, tip):
        """Leaflet or floret: one triangle, widest at the foot."""
        way, side, n = self.frame(Vector(way), Vector(up))
        self.patch([at - side * wide / 2, at + side * wide / 2, at + way * long], [(0, 1, 2)], [low, low, tip], n)

    def line(self, points, side, width, colors, normal, shape):
        """Blade with one colour per point."""
        self.strip(points, side, width, colors, normal.normalized(), shape=shape)


def tone(rng, colors, much=0.1):
    t = rng.uniform(-much, much)
    return [mix(c, (0.93, 0.88, 0.62) if t > 0 else BLACK, abs(t)) for c in colors]


def body(t):
    """Outline of a blade: widest below the middle, then a long tip."""
    return 0.5 + 1.32 * t if t < 0.38 else 1.0 - 1.25 * (t - 0.38)


def thin(_):
    return 1.0


# Measured with `match`: brings a far model to the mean colour its near models have from 60 studs (factors on the stored sRGB values)
FAR = {"tall_grass_far": (1, 1, 1), "reed_bed_far": (1.19, 1.085, 1.065), "fern_thicket_far": (1.18, 1.13, 1.11), "heath_bloom_far": (1.04, 1.03, 1.0),
       "scree_bed_far": (0.9, 0.9, 0.93), "cave_sprout_far": (0.92, 0.955, 0.96), "leaf_drift_far": (1.075, 1.04, 0.99)}


def toned(s, name):
    s.colors = [tuple(min(x * y, 1) for x, y in zip(c, FAR[name])) for c in s.colors]
    return s


def blade(s, base, a, tall, far, width, colors, high, segs=3, droop=0.0, lean=Vector(), twist=0.55, snap=None, shape=body):
    """Curved blade from a root. `tall` = highest point, `far` = how far the tip goes out, `droop` = part of the height the tip has lost again,
    `high` = height of the clump for the colour, `snap` = part of the length where it is broken over."""
    rng = s.rng
    out = polar(a)
    base = Vector((base[0], base[1], ROOT))
    rise = tall - ROOT
    steep = 0.56 + 0.85 * droop
    top = min(steep / max(2 * steep - 1 + droop, 1e-6), 1) if 2 * steep > 1 - droop else 1
    peak = 2 * top * (1 - top) * steep + top * top * (1 - droop)
    points, tones = [], []
    bend = rng.uniform(-0.25, 0.25) * far
    knee = rng.uniform(-0.12, 0.14)  # the bends do not sit at one height
    for i in range(segs + 1):
        t = i / segs
        t += knee * 4 * t * (1 - t) * (2 / segs)
        z = rise * (2 * t * (1 - t) * steep + t * t * (1 - droop)) / peak
        p = base + out * far * (0.24 * t * (1 - t) + t * t) + polar(a + 1.57) * bend * t**2 + lean * tall * t**1.8 + UP * z
        if snap is not None and t > snap:
            p = points[-1] + (out * 0.75 + lean) * rise / segs - UP * rise * 0.42 * (t - snap) / (1 - snap)
            p.z = max(p.z, 0.12)
        points.append(p)
        tones.append(ramp(colors, 0.5 * t + 0.5 * min(max(p.z / high, 0), 1)))
    s.line(points, polar(a + 1.57 + rng.uniform(-twist, twist)), width, tones, UP + out * 0.45, shape)
    return points


def stem(s, base, a, tall, far, colors, high, width=0.085, droop=0.0, lean=Vector(), segs=3):
    return blade(s, base, a, tall, far, width, colors, high, segs, droop, lean, 1.5, shape=thin)


def feather(s, points, long, colors, count=6, wide=0.17, loose=0.3):
    """Upright seed head: narrow slips that climb around the end of a stem, ragged at the top."""
    rng = s.rng
    ahead = (points[-1] - points[-2]).normalized()
    a = rng.uniform(0, TAU)
    for i in range(count):
        b = polar(a + i * 2.4)
        at = points[-1] - ahead * long * (0.55 - 0.6 * i / count)
        low, tip = tone(rng, colors, 0.12)
        s.dart(at, ahead + b * loose * rng.uniform(0.5, 1.4) * (1.1 - i / count), b + UP * 0.3, long * rng.uniform(0.42, 0.62), wide * rng.uniform(0.8, 1.2), low, tip)


def nodding(s, points, long, colors, count=5, wide=0.17):
    """Seed head that hangs from the bow of the stem."""
    rng = s.rng
    for i in range(count):
        t = i / (count - 1)
        p = points[-2].lerp(points[-1], 0.15 + 0.85 * t)
        ahead = (points[-1] - points[-2]).normalized()
        low, tip = tone(rng, colors, 0.12)
        s.dart(p, ahead * (0.5 + 0.6 * t) + polar(rng.uniform(0, TAU)) * 0.3 - UP * 0.5, UP + ahead, long * rng.uniform(0.75, 1.1) * (1 - 0.2 * t), wide, low, tip)


def stand(s, tussocks, count, pick, apart=0.5):
    """Shares `count` roots between the tussocks (x, y, radius, height, lean x, lean y) and calls pick(root, angle, height, lean, ring, i)."""
    rng = s.rng
    weights = [t[2] ** 2 * (0.6 + 0.4 * t[3]) for t in tussocks]
    for i in range(count):
        x, y, r, high, lx, ly = rng.choices(tussocks, weights)[0]
        ring = math.sqrt(rng.random())
        a = rng.uniform(0, TAU)
        root = Vector((x, y, 0)) + polar(a) * r * ring * 0.8
        pick(root, a + rng.gauss(0, apart), high, Vector((lx, ly, 0)), ring, i)


# ---------------------------------------------------------------- tall grass


def tall_grass_a():
    """Upright: four uneven tussocks, slender stiff blades, feathery plumes standing above them."""
    s = Skin(101)
    rng = s.rng
    spots = [(-0.95, 0.55, 1.6, 1.0, 0.06, 0.02), (1.3, 0.75, 1.4, 0.84, 0.1, 0.05), (0.5, -1.25, 1.45, 0.72, 0.04, -0.08), (-1.75, -1.15, 1.0, 0.6, -0.08, -0.05)]
    stand(s, spots, 64, lambda p, a, h, lean, ring, i: blade(s, p, a, 2.5 * h * rng.uniform(0.6, 1.2), rng.uniform(0.5, 1.5) * (0.5 + ring), rng.uniform(0.24, 0.36), tone(rng, GRASS), 3.2, 2, rng.uniform(0.05, 0.4), lean))
    stand(s, spots, 20, lambda p, a, h, lean, ring, i: blade(s, p, a, 3.35 * h * rng.uniform(0.82, 1.12), rng.uniform(0.5, 1.4), rng.uniform(0.2, 0.28), tone(rng, GRASS if i % 6 else STRAW), 3.3, 3, rng.uniform(0.05, 0.35), lean, snap=0.6 if i % 9 == 4 else None))

    def plume(p, a, h, lean, ring, i):
        path = stem(s, p, a, 3.55 * h ** 0.7 * rng.uniform(0.8, 1.05), rng.uniform(0.2, 0.8), STRAW, 3.6, lean=lean, segs=2)
        feather(s, path, rng.uniform(0.95, 1.35), HEAD)

    stand(s, [spots[0], spots[0], spots[1], spots[2]], 11, plume)
    return f.pieces("tall_grass_a", leaves=s.object("Leaves"))


def tall_grass_b():
    """Drooping: long blades that bow over in all directions, nodding heads on thin arcs, a deep gap on one side."""
    s = Skin(102)
    rng = s.rng
    spots = [(-0.5, 0.85, 1.4, 1.0, 0.1, 0.02), (1.35, -0.35, 1.2, 0.84, 0.12, -0.04), (-1.2, -1.15, 1.1, 0.7, -0.02, -0.08)]
    stand(s, spots, 38, lambda p, a, h, lean, ring, i: blade(s, p, a, 2.1 * h * rng.uniform(0.65, 1.2), rng.uniform(0.7, 1.5), rng.uniform(0.25, 0.37), tone(rng, GRASS), 2.9, 2, rng.uniform(0.2, 0.5), lean))
    stand(s, spots, 29, lambda p, a, h, lean, ring, i: blade(s, p, a, 3.3 * h * rng.uniform(0.75, 1.08), rng.uniform(1.5, 2.5), rng.uniform(0.25, 0.35), tone(rng, GRASS if i % 7 else STRAW), 3.0, 4, rng.uniform(0.45, 0.8), lean))

    def head(p, a, h, lean, ring, i):
        path = stem(s, p, a, 3.95 * h ** 0.6 * rng.uniform(0.85, 1.05), rng.uniform(1.2, 1.9), STRAW, 3.4, droop=0.3, lean=lean)
        nodding(s, path, 0.62, HEAD, 5)

    stand(s, spots, 9, head)
    return f.pieces("tall_grass_b", leaves=s.object("Leaves"))


def tall_grass_c():
    """Parted: something slept here. A wall of grass around an oval hollow, the blades inside lie pressed down in a swirl, open to -Y."""
    s = Skin(103)
    rng = s.rng
    for i in range(66):  # the wall, thin at the opening
        a = -1.57 + 0.55 + (TAU - 1.1) * (i * 0.618 % 1)
        r = rng.uniform(1.45, 2.45)
        root = Vector((math.cos(a) * r * 1.08, math.sin(a) * r * 0.92 + 0.15, 0))
        h = 0.74 + 0.28 * math.sin(a * 1.0 + 0.4) + 0.14 * math.sin(a * 3 + 1)
        if i % 5 > 1:
            blade(s, root, a + rng.gauss(0, 0.6), 2.5 * h * rng.uniform(0.65, 1.2), rng.uniform(0.6, 1.5), rng.uniform(0.25, 0.36), tone(rng, GRASS), 3.0, 2, rng.uniform(0.1, 0.4))
        else:
            blade(s, root, a + rng.gauss(0, 0.6), 3.35 * h * rng.uniform(0.82, 1.12), rng.uniform(0.8, 1.7), rng.uniform(0.22, 0.3), tone(rng, GRASS if i % 12 else STRAW), 3.1, 3, rng.uniform(0.1, 0.5), snap=0.5 if i % 20 == 5 else None)
    for i in range(18):  # pressed down, turning one way
        a = i * 2.4 + rng.uniform(-0.3, 0.3)
        r = 1.5 * math.sqrt((i + 0.5) / 18) + 0.2
        p = polar(a) * r + Vector((0, 0.1, 0))
        turn = a + 1.9 + rng.uniform(-0.35, 0.35)
        long = rng.uniform(1.1, 1.9)
        lift = 0.1 + 0.02 * i
        path = [Vector((p.x, p.y, ROOT * 0.5)), p + polar(turn) * long * 0.35 + UP * (lift + 0.12), p + polar(turn + 0.5) * long + UP * lift]
        light = tone(rng, STRAW if i % 3 == 0 else GRASS)
        s.line(path, polar(turn + 1.7), rng.uniform(0.3, 0.42), [light[0], mix(light[1], light[2], 0.45), mix(light[2], light[3], 0.5)], UP, body)
    for i in range(8):
        a = -1.57 + 1.0 + i * 0.62 + rng.uniform(-0.25, 0.25)
        r = rng.uniform(1.6, 2.2)
        root = Vector((math.cos(a) * r, math.sin(a) * r * 0.9 + 0.15, 0))
        path = stem(s, root, a + rng.uniform(-0.6, 0.6), rng.uniform(2.9, 3.9) * (0.84 + 0.16 * math.sin(a + 0.4)), rng.uniform(0.3, 1.0), STRAW, 3.3, segs=2)
        feather(s, path, rng.uniform(0.85, 1.25), HEAD)
    return f.pieces("tall_grass_c", leaves=s.object("Leaves"))


def tall_grass_edge():
    """Border: low, ragged, longer than wide, leaning out to -Y, single runners in front."""
    s = Skin(104)
    rng = s.rng
    spots = [(-1.8, 0.2, 1.15, 0.9, -0.05, -0.08), (0.2, 0.45, 1.15, 1.08, 0.0, -0.04), (1.9, 0.0, 1.05, 0.75, 0.08, -0.1), (0.6, -0.95, 0.8, 0.55, 0.04, -0.14)]
    stand(s, spots, 42, lambda p, a, h, lean, ring, i: blade(s, p, a, 1.35 * h * rng.uniform(0.6, 1.2), rng.uniform(0.4, 1.1), rng.uniform(0.18, 0.28), tone(rng, GRASS), 1.9, 2, rng.uniform(0.05, 0.5), lean))
    stand(s, spots, 11, lambda p, a, h, lean, ring, i: blade(s, p, a, 1.8 * h * rng.uniform(0.85, 1.1), rng.uniform(0.6, 1.3), rng.uniform(0.16, 0.22), tone(rng, GRASS if i % 5 else STRAW), 1.9, 3, 0.4, lean))

    def head(p, a, h, lean, ring, i):
        path = stem(s, p, a, rng.uniform(1.55, 1.85), rng.uniform(0.2, 0.6), STRAW, 2.0, lean=lean, width=0.065, segs=2)
        feather(s, path, 0.6, HEAD, 4, 0.13)

    stand(s, spots[:3], 4, head)
    return f.pieces("tall_grass_edge", leaves=s.object("Leaves"))


def tall_grass_far():
    """Mix of a to c for the distance: few broad blades, thin pale spikes for the heads."""
    s = Skin(105)
    rng = s.rng
    flat = [GRASS[0], mix(GRASS[1], GRASS[0], 0.15), mix(GRASS[2], GRASS[1], 0.15), mix(GRASS[3], GRASS[2], 0.2)]
    spots = [(-1.0, 0.6, 1.7, 1.0, 0.05, 0.0), (1.2, 0.3, 1.5, 0.86, 0.08, 0.0), (-0.1, -1.3, 1.5, 0.74, 0.0, -0.05)]
    stand(s, spots, 14, lambda p, a, h, lean, ring, i: blade(s, p, a, 3.0 * h * rng.uniform(0.75, 1.12), rng.uniform(0.9, 2.0), rng.uniform(0.7, 1.0), tone(rng, flat, 0.08), 3.1, 2, rng.uniform(0.1, 0.5), lean, 1.2))
    for i in range(16):
        x, y, r, h, *_ = spots[i % 3]
        p = Vector((x, y, 0)) + polar(i * 2.4) * r * rng.uniform(0.3, 0.9)
        top = 3.9 * h ** 0.6 * rng.uniform(0.72, 1.05)
        pale = i % 2 == 0
        way = UP * (top + 0.3) + polar(i * 2.4 + rng.uniform(-0.8, 0.8)) * rng.uniform(0.3, 1.1)
        s.dart(p - UP * 0.3, way, polar(i * 1.7), way.length, 0.5 if pale else 0.62, flat[1], HEAD[1] if pale else flat[3])
    return f.pieces("tall_grass_far", leaves=toned(s, "tall_grass_far").object("Leaves"))


# ---------------------------------------------------------------- reeds


def spindle(s, a, b, r, colors):
    """Brown head of a reed: three-sided, thick below the middle, ragged end."""
    way, side, n = s.frame(b - a, polar(s.rng.uniform(0, TAU)))
    rows = [(0.0, 0.25), (0.22, 1.0), (0.8, 0.8)]
    start = len(s.points)
    for t, w in rows:
        for j in range(3):
            d = side * math.cos(j / 3 * TAU) + n * math.sin(j / 3 * TAU)
            s.points.append(a.lerp(b, t) + d * r * w)
            s.normals.append((d + UP * 0.35).normalized())
            s.colors.append(mix(colors[0], colors[1], 0.25 * j + 0.5 * t))
    for i in range(2):
        for j in range(3):
            o = (j + 1) % 3
            s.faces.append([start + i * 3 + j, start + i * 3 + o, start + i * 3 + 3 + o, start + i * 3 + 3 + j])
    s.points.append(b)
    s.normals.append(way)
    s.colors.append(mix(colors[1], STRAW[3], 0.35))
    for j in range(3):
        s.faces.append([start + 6 + j, start + 6 + (j + 1) % 3, start + 9])


def reed_bed_a():
    """Upright reeds in two groups, dark brown heads at very different heights, sword leaves with bent tips, two broken stalks."""
    s = Skin(111)
    rng = s.rng
    spots = [(-0.85, 0.5, 1.5, 1.0, 0.05, 0.0), (1.3, 0.2, 1.3, 0.82, 0.08, 0.03), (-0.1, -1.4, 1.15, 0.66, 0.02, -0.06)]
    stand(s, spots, 34, lambda p, a, h, lean, ring, i: blade(s, p, a, 3.0 * h * rng.uniform(0.55, 1.2), rng.uniform(0.5, 1.6), rng.uniform(0.24, 0.34), tone(rng, REED if i % 5 else REED_DRY), 4.6, 2, rng.uniform(0.05, 0.4), lean))
    stand(s, spots, 24, lambda p, a, h, lean, ring, i: blade(s, p, a, 4.9 * h * rng.uniform(0.8, 1.08), rng.uniform(0.6, 1.8), rng.uniform(0.24, 0.32), tone(rng, REED if i % 8 else REED_DRY), 4.8, 3, rng.uniform(0.0, 0.3), lean, snap=0.5 if i % 4 == 1 else None))
    for i, (x, y, h, a) in enumerate(((-1.2, 0.7, 5.9, 2.6), (-0.5, 0.2, 5.1, 0.4), (-1.0, -0.2, 4.3, 4.0), (1.3, 0.3, 5.3, 0.2), (1.0, -0.4, 4.2, 5.2), (-0.1, -1.3, 4.1, 4.9), (0.1, 0.9, 5.5, 1.4))):
        path = stem(s, (x, y), a, h - 0.5, 0.45, REED, 4.8, 0.12, segs=2)
        ahead = (path[-1] - path[-2]).normalized()
        spindle(s, path[-1] - ahead * 0.25, path[-1] + ahead * (0.8 if i % 2 else 1.0), 0.13, CATTAIL)
    for x, y, a, h in ((-1.9, 0.5, 3.0, 2.6), (1.7, -0.5, -0.7, 2.1)):  # broken, the upper part hangs down
        knee = Vector((x, y, h)) + polar(a) * 0.15
        s.line([Vector((x, y, ROOT)), knee, knee + polar(a) * 0.02 + UP * 0.05], polar(a + 1.2), 0.12, [REED_DRY[0], REED_DRY[2], REED_DRY[3]], polar(a) + UP, thin)
        end = knee + polar(a + 0.3) * 1.5 - UP * (h - 0.75)
        s.line([knee, knee.lerp(end, 0.5) + UP * 0.12, end], polar(a + 1.6), 0.11, [REED_DRY[3], REED_DRY[2], REED_DRY[1]], polar(a) + UP, thin)
    return f.pieces("reed_bed_a", leaves=s.object("Leaves"))


def reed_bed_b():
    """Wind-bent reeds: all lean one way, long streaming leaves, loose brown plumes, a tangle of old stalks at the foot."""
    s = Skin(112)
    rng = s.rng
    spots = [(-1.3, -0.3, 1.35, 1.0, 0.2, 0.05), (0.2, 0.95, 1.35, 0.86, 0.22, 0.02), (0.95, -1.0, 1.2, 0.72, 0.16, -0.05)]
    stand(s, spots, 40, lambda p, a, h, lean, ring, i: blade(s, p, a, 2.9 * h * rng.uniform(0.55, 1.2), rng.uniform(0.6, 1.6), rng.uniform(0.24, 0.34), tone(rng, REED if i % 4 else REED_DRY), 4.2, 2, rng.uniform(0.1, 0.5), lean * 0.6))

    def cane(p, a, h, lean, ring, i):
        tall = 5.3 * h * rng.uniform(0.86, 1.08)
        path = stem(s, p, a, tall, rng.uniform(0.2, 0.7), REED if i % 4 else REED_DRY, 4.8, 0.12, lean=lean * 0.75)
        for q in range(2):  # leaves stream off downwind
            at = path[1 + q].lerp(path[2 + q], rng.uniform(0.0, 0.5))
            b = rng.gauss(0.15, 0.8)
            long = rng.uniform(1.3, 2.1)
            c = tone(rng, REED)
            s.line([at, at + polar(b) * long * 0.45 + UP * long * 0.34, at + polar(b) * long - UP * long * rng.uniform(0.0, 0.25)], polar(b + 1.57), rng.uniform(0.24, 0.34), [c[1], c[2], c[3]], UP + polar(b) * 0.3, body)
        if i % 3:
            feather(s, path, rng.uniform(1.1, 1.6), (rgb(92, 68, 50), rgb(158, 128, 90)), 6, 0.2, 0.34)

    stand(s, spots, 14, cane)
    for i in range(6):  # old stalks lying across
        a = i * 2.4 + 0.5
        p = polar(a) * 1.5
        b = a + 2.2 + rng.uniform(-0.4, 0.4)
        s.line([p + UP * ROOT, p + polar(b) * 0.5 + UP * rng.uniform(1.0, 1.9), p + polar(b) * rng.uniform(1.8, 2.6) + UP * rng.uniform(0.2, 0.8)], polar(b + 1.57), 0.15, [REED_DRY[0], REED_DRY[2], REED_DRY[3]], UP, thin)
    return f.pieces("reed_bed_b", leaves=s.object("Leaves"))


def reed_bed_c():
    """Edge of the water: low and dense, many blades at three heights, a hollow in the middle, three small heads."""
    s = Skin(114)
    rng = s.rng
    spots = [(-1.3, 0.45, 1.35, 1.0, -0.02, 0.0), (1.0, 0.75, 1.35, 0.86, 0.06, 0.02), (0.5, -1.15, 1.25, 0.7, 0.04, -0.08), (-1.4, -1.2, 0.95, 0.58, -0.06, -0.06)]
    stand(s, spots, 62, lambda p, a, h, lean, ring, i: blade(s, p, a, 2.5 * h * rng.uniform(0.55, 1.2), rng.uniform(0.4, 1.3) * (0.6 + 0.6 * ring), rng.uniform(0.22, 0.32), tone(rng, REED if i % 6 else REED_DRY), 3.5, 2, rng.uniform(0.05, 0.45), lean))
    stand(s, spots, 26, lambda p, a, h, lean, ring, i: blade(s, p, a, 3.7 * h * rng.uniform(0.8, 1.08), rng.uniform(0.6, 1.6), rng.uniform(0.22, 0.3), tone(rng, REED if i % 9 else REED_DRY), 3.6, 3, rng.uniform(0.1, 0.45), lean, snap=0.55 if i % 11 == 5 else None))
    for x, y, h, a in ((-1.3, 0.6, 3.9, 2.4), (1.1, 0.5, 3.4, 0.3), (-0.8, 0.0, 3.1, 4.4)):
        path = stem(s, (x, y), a, h - 0.4, 0.35, REED, 3.6, 0.1, segs=2)
        ahead = (path[-1] - path[-2]).normalized()
        spindle(s, path[-1] - ahead * 0.2, path[-1] + ahead * 0.6, 0.1, CATTAIL)
    return f.pieces("reed_bed_c", leaves=s.object("Leaves"))


def reed_bed_far():
    s = Skin(113)
    rng = s.rng
    flat = [mix(REED[0], REED[1], 0.3), mix(REED[1], REED[2], 0.3), REED[2], mix(REED[3], REED[2], 0.3)]
    spots = [(-0.9, 0.4, 1.5, 1.0, 0.1, 0.0), (1.1, 0.4, 1.4, 0.84, 0.12, 0.0), (0.0, -1.3, 1.2, 0.72, 0.08, 0.0)]
    stand(s, spots, 12, lambda p, a, h, lean, ring, i: blade(s, p, a, 4.4 * h * rng.uniform(0.6, 1.1), rng.uniform(0.8, 1.9), rng.uniform(0.6, 0.85), tone(rng, flat, 0.08), 4.6, 2, rng.uniform(0.05, 0.4), lean, 1.2))
    for i in range(8):  # stalk and head in one
        x, y, r, h, lx, _ = spots[i % 3]
        p = Vector((x, y, 0)) + polar(i * 2.4) * r * rng.uniform(0.3, 0.8)
        top = 6.0 * h ** 0.7 * rng.uniform(0.78, 1.03)
        end = p + UP * top + polar(i * 2.4) * 0.3 + Vector((lx * 4, 0, 0))
        s.line([p - UP * 0.3, p.lerp(end, 0.74), end], polar(i * 1.9), 0.29, [flat[1], mix(flat[1], CATTAIL[1], 0.6), mix(*CATTAIL, 0.35)], UP + polar(i * 1.9 + 1.57) * 0.4, lambda t: 0.35 if t == 0 else 1)
    return f.pieces("reed_bed_far", leaves=toned(s, "reed_bed_far").object("Leaves"))


# ---------------------------------------------------------------- fern


def frond(s, root, a, size, rise, colors, pairs=None, wide=0.22, sag=0.35, high=3.0):
    """Arched fern frond: narrow leaflets close together on both sides of a light midrib, swept forward, longest at a third,
    each with its own small tilt. 2 triangles a leaflet, 1 in the thin outer part, 13 for the rib."""
    rng = s.rng
    pairs = pairs or round(size * 7.45)
    out = polar(a)
    root = Vector((root[0], root[1], ROOT))
    top = size * rise
    lean = polar(a + 1.57) * rng.uniform(-0.16, 0.16) * size  # no frond lies in one plane
    path = k.curve([root, root + out * size * 0.17 + UP * (top * 0.64 - ROOT), root + out * size * 0.5 + lean * 0.3 + UP * (top - ROOT), root + out * size * 0.8 + lean + UP * (top * (1 - sag * 0.55) - ROOT), root + out * size * 0.95 + lean * 1.4 + UP * (top * (1 - sag * 1.25) - ROOT)], 8)
    steps = [0.0]
    for p, q in zip(path, path[1:]):
        steps.append(steps[-1] + (q - p).length)

    def at(t):
        want = min(max(t, 0), 1) * steps[-1]
        i = next((i for i in range(len(path) - 1) if steps[i + 1] >= want), len(path) - 2)
        gap = (want - steps[i]) / max(steps[i + 1] - steps[i], 1e-6)
        return path[i].lerp(path[i + 1], gap)

    def shade(p, t):
        return ramp(colors, 0.45 * t + 0.55 * min(max(p.z / high, 0), 1))

    first = 0.2
    roll = rng.uniform(-0.15, 0.15)
    for i in range(pairs):
        u = i / (pairs - 1)
        t = first + (0.975 - first) * (1 - (1 - u) ** 1.15)
        gap = (0.975 - first) / pairs * 1.15 * max(1 - u, 0.06) ** 0.15 * steps[-1]
        p = at(t)
        ahead = (at(t + 0.03) - at(t - 0.03)).normalized()
        flat = Vector((ahead.y, -ahead.x, 0))
        side = flat.normalized() if flat.length > 1e-3 else polar(a - 1.57)
        up = side.cross(ahead).normalized()
        up = up if up.z > 0 else -up
        long = size * wide * (0.55 + 0.45 * math.sin(math.pi / 2 * u / 0.3) if u < 0.3 else 1 - 0.86 * ((u - 0.3) / 0.7) ** 1.3)
        for d in (-1, 1):
            reach = long * rng.uniform(0.9, 1.08)
            way = (side * d + ahead * (0.3 + 0.5 * u + rng.uniform(-0.07, 0.07)) + up * (0.2 + roll * d + rng.uniform(-0.08, 0.08) - 0.25 * u)).normalized()
            across = (ahead - way * ahead.dot(way)).normalized()
            n = (up + UP * 0.8 - side * d * 0.2 + ahead * rng.uniform(-0.2, 0.2)).normalized()
            c = shade(p, t)
            low, tip = mix(c, BLACK, 0.1), mix(c, colors[3], 0.34 + 0.4 * t)
            foot = p + ahead * gap * 0.5 * (d > 0)
            end = foot + way * reach - UP * reach * 0.12
            if u < 0.45:
                belly = foot + way * reach * 0.34
                s.patch([foot, belly + across * gap * 0.62, end, belly - across * gap * 0.62], [(0, 1, 2), (0, 2, 3)], [low, mix(low, tip, 0.5), tip, mix(low, tip, 0.35)], n)
            else:
                s.patch([foot + across * gap * 0.5, end, foot - across * gap * 0.5], [(0, 1, 2)], [c, tip, c], n)
    spine = [path[0], *(at(x) for x in (0.25, 0.42, 0.56, 0.7, 0.84)), at(1.0)]
    light = [colors[0]] + [mix(shade(p, x), colors[3], 0.5) for p, x in zip(spine[1:], (0.25, 0.42, 0.56, 0.7, 0.84, 1))]
    s.line([spine[0], *(p + UP * 0.015 for p in spine[1:])], polar(a + 1.57), 0.05 + 0.014 * size, light, UP + out * 0.3, lambda t: 1.1 - 0.75 * t)
    return path


def crozier(s, root, a, tall, colors):
    """Young shoot, still rolled in."""
    out = polar(a)
    base = Vector((root[0], root[1], ROOT))
    r = 0.11 * tall
    knee = base + out * 0.18 * tall + UP * (tall - ROOT - r)
    centre = knee + out * r
    points = [base, base + out * 0.07 * tall + UP * (tall * 0.55 - ROOT), knee]
    for i in range(1, 5):
        b = math.pi - i * 1.1
        points.append(centre + (out * math.cos(b) + UP * math.sin(b)) * r * (1 - 0.13 * i))
    s.line(points, polar(a + 1.57), 0.065, [ramp(colors, 0.15 + 0.85 * i / 6) for i in range(7)], out * -0.4 + UP * 0.8, lambda t: 1.15 - 0.5 * t)


def fern_thicket_a():
    """Two open funnels grown into each other, a few low fronds at the foot, rolled shoots in the middle."""
    s = Skin(121)
    rng = s.rng
    for x, y, turn, sizes in ((-0.7, 0.45, 0.3, (3.4, 2.8, 3.25, 2.7)), (0.95, -0.35, 1.0, (3.05, 2.4, 2.8))):
        for i, size in enumerate(sizes):
            a = turn + i / len(sizes) * TAU + rng.uniform(-0.25, 0.25)
            old = i == 1
            frond(s, Vector((x, y, 0)) + polar(a) * 0.14, a, size, (0.66 if old else 1.04) * rng.uniform(0.92, 1.06), tone(rng, FERN, 0.1), sag=0.5 if old else 0.34)
    for x, y, a, size in ((-0.4, -0.8, 4.3, 1.75),):  # a young one closes the foot
        frond(s, (x, y, 0), a, size, 0.66, tone(rng, FERN, 0.1), None, 0.25, 0.5)
    for x, y, a, tall in ((-0.7, 0.35, 0.5, 2.3), (-0.85, 0.65, 2.9, 1.7), (1.0, -0.4, 4.6, 1.5)):
        crozier(s, (x, y), a, tall, (FERN[1], FERN[2], rgb(128, 134, 80), rgb(136, 112, 68)))
    return f.pieces("fern_thicket_a", leaves=s.object("Leaves"))


def fern_thicket_b():
    """Undergrowth: fronds leaning out of one old stock to one side, broad shade leaves in front, dead brown fronds below."""
    s = Skin(122)
    rng = s.rng
    for i, size in enumerate((3.0, 3.4, 2.6, 3.45, 2.5, 3.15)):
        a = 0.85 + i * 0.72 + rng.uniform(-0.15, 0.15)
        frond(s, Vector((-0.5, -0.4, 0)) + polar(a) * 0.25, a, size, (1.0, 0.95, 0.74, 1.04, 1.0, 0.78)[i], tone(rng, FERN, 0.1), sag=rng.uniform(0.3, 0.5))
    for a, size in ((1.9, 2.6),):
        frond(s, Vector((-0.4, -0.3, 0)), a, size, 0.26, FERN_OLD, 13, 0.2, sag=0.7)
    for i in range(6):  # broad leaves on bent stalks, in two storeys so that none cuts through its neighbour
        a = 3.7 + i * 0.52 + rng.uniform(-0.08, 0.08)
        high = i % 2
        r = (1.75, 0.75)[high] + rng.uniform(-0.1, 0.1)
        foot = Vector((0.35, -0.55, 0)) + polar(a) * r * 0.55
        top = foot + polar(a) * 0.45 + UP * ((0.72, 1.6)[high] + rng.uniform(-0.1, 0.12))
        c = tone(rng, FERN, 0.1)
        s.line([foot + UP * ROOT, top], polar(a + 1.57), 0.16, [c[0], c[1]], UP + polar(a), thin)
        s.leaf(top - polar(a) * 0.15 - UP * 0.1, polar(a + rng.uniform(-0.12, 0.12), -0.15), UP, rng.uniform(1.0, 1.3), rng.uniform(0.6, 0.78), c[1], mix(c[2], c[3], 0.6), fold=0.25, droop=0.25, broad=True, soft=0)
    for x, y, a, tall in ((-0.6, -0.2, 2.9, 1.75), (-0.25, -0.6, 5.9, 1.35)):
        crozier(s, (x, y), a, tall, (FERN[1], FERN[2], rgb(128, 134, 80), rgb(136, 112, 68)))
    return f.pieces("fern_thicket_b", leaves=s.object("Leaves"))


def fern_thicket_far():
    s = Skin(123)
    rng = s.rng
    flat = [FERN[0], mix(FERN[1], FERN[2], 0.3), mix(FERN[2], FERN[3], 0.2), mix(FERN[2], FERN[3], 0.6)]
    for i in range(22):
        x, y, size = ((-0.75, 0.5, 3.4), (1.05, -0.35, 3.0), (-0.4, -1.2, 2.4))[i % 3]
        a = i * 1.7 + rng.uniform(-0.3, 0.3)
        size *= rng.uniform(0.85, 1.12)
        blade(s, Vector((x, y, 0)) + polar(a) * 0.25, a, size * rng.uniform(0.5, 1.0), size * rng.uniform(0.8, 1.05), size * 0.27, tone(rng, flat, 0.14), 3.0, 2, rng.uniform(0.3, 0.6), twist=0.4, shape=lambda t: 0.2 if t == 0 else 1.0)
    return f.pieces("fern_thicket_far", leaves=toned(s, "fern_thicket_far").object("Leaves"))


# ---------------------------------------------------------------- scree


class Rocks:
    """Broken stones: blocks split along planes, flat faces, colour per face with shade in the gaps."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.polys = []  # (points, normal, tone)

    def stone(self, at, size, turn, cuts=3, tint=None):
        rng = self.rng
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((v.co[i] * size[i] * (1 + rng.uniform(-0.16, 0.16)) for i in range(3)))
        for c in range(cuts):
            a = rng.uniform(0, TAU) if c else rng.choice((0.8, 2.3, 3.9, 5.5))
            n = polar(a, rng.uniform(-0.15, 0.75)).normalized()
            reach = sum(abs(n[i]) * size[i] / 2 for i in range(3)) * rng.uniform(0.58, 0.8)
            cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * reach, plane_no=n, clear_outer=True)
            edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if len(edges) > 2:
                bmesh.ops.contextual_create(bm, geom=edges)
        bm.transform(Matrix.Translation(at) @ Matrix.Rotation(turn[2], 4, "Z") @ Matrix.Rotation(turn[1], 4, "Y") @ Matrix.Rotation(turn[0], 4, "X"))
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, ROOT), plane_no=(0, 0, -1), clear_outer=True)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=0.05)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        middle = sum((v.co for v in bm.verts), Vector()) / max(len(bm.verts), 1)
        tint = tint or mix(C["rock_light"], C["rock"], rng.uniform(0, 1))
        for face in bm.faces:
            n = face.normal.copy()
            if n.dot(face.calc_center_median() - middle) < 0:
                n = -n
            points = [v.co.copy() for v in face.verts]
            if max(p.z for p in points) < 0.02 or (n.z < -0.6 and max(p.z for p in points) < 0.35):
                continue  # never seen
            if (points[1] - points[0]).cross(points[2] - points[1]).dot(n) < 0:
                points.reverse()
            self.polys.append((points, n, mix(tint, C["rock_dark"], rng.uniform(0, 0.16))))
        bm.free()

    def floor(self, reach, height=0.16, sides=11):
        """Dark rubble ground below the stones, its ragged border goes into the soil."""
        rng = self.rng
        rim = [polar(j / sides * TAU) * rng.uniform(0.8, 1.12) for j in range(sides)]
        rim = [Vector((p.x * reach[0], p.y * reach[1], ROOT * 0.7)) for p in rim]
        if sides < 8:  # far away
            for j in range(sides):
                self.polys.append(([Vector((0, 0, height * 2)), rim[j], rim[(j + 1) % sides]], UP, mix(C["rock_dark"], BLACK, 0.55)))
            return
        belt = [Vector((p.x * 0.72, p.y * 0.72, height * rng.uniform(0.3, 1.2))) for p in rim]
        top = Vector((0, 0, height))
        for j in range(sides):
            o = (j + 1) % sides
            for points in ([top, belt[j], belt[o]], [belt[j], rim[j], rim[o], belt[o]]):
                self.polys.append((points, UP, mix(C["rock_dark"], BLACK, 0.55)))

    def dark(self, *rows):
        """Inside of a burrow: faces painted black, seen from -Y and from above."""
        for points in rows:
            points = [Vector(p) for p in points]
            n = (points[1] - points[0]).cross(points[2] - points[1]).normalized()
            if n.y > 0.01 or (abs(n.y) <= 0.01 and n.z < 0):
                points.reverse()
                n = -n
            self.polys.append((points, n, (0.035, 0.032, 0.035)))

    def probe(self):
        points, faces = [], []
        for poly, _, _ in self.polys:
            faces.append(list(range(len(points), len(points) + len(poly))))
            points += poly
        return BVHTree.FromPolygons(points, faces)

    def object(self, name):
        points, faces, tones, normals = [], [], [], []
        for poly, n, c in self.polys:
            faces.append(list(range(len(points), len(points) + len(poly))))
            points += poly
            tones += [c] * len(poly)
            normals += [n] * len(poly)
        tree = BVHTree.FromPolygons(points, faces)
        rays = [polar(i * 2.39996, math.asin((i + 0.5) / 40)) for i in range(40)]
        colors = []
        for face in faces:
            middle = sum((points[i] for i in face), Vector()) / len(face)
            shades = []
            for i in face:
                p, n = points[i].lerp(middle, 0.12), normals[i]
                turn = UP.rotation_difference(n)
                shut = 0
                for d in rays:
                    hit = tree.ray_cast(p + n * 0.03, turn @ d, 1.6)[3]
                    shut += (1 - hit / 1.6) if hit is not None else 0
                shades.append(shut / len(rays) * 1.5 + max(0.35 - points[i].z, 0) * 0.55 + max(-n.z, 0) * 0.3)
            for i, dark in zip(face, shades):
                n = normals[i]
                dark = min(0.5 * dark + 0.5 * sum(shades) / len(shades), 0.86)  # a flat face stays flat
                c = mix(tones[i], (0.86, 0.8, 0.68), max(n.z, 0) ** 2 * 0.22)
                colors.append(mix(c, tuple(x * y * 0.32 for x, y in zip(c, (0.9, 0.95, 1.1))), dark))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in points], [], faces)
        mesh.update()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        ob["color"] = C["rock"]
        k._paint(ob, colors)
        return ob


def dry_tufts(s, spots):
    rng = s.rng
    for x, y, high, count in spots:
        for i in range(count):
            a = i * 2.4 + x * 3 + rng.uniform(-0.4, 0.4)
            blade(s, Vector((x, y, 0)) + polar(a) * 0.1, a, high * rng.uniform(0.65, 1.1), rng.uniform(0.35, 0.8), rng.uniform(0.16, 0.24), tone(rng, STRAW if i % 3 else GRASS), high, 2, 0.15)


CUSHION = (rgb(66, 76, 48), rgb(124, 132, 78), rgb(178, 178, 112))
EARTH = (rgb(62, 52, 42), rgb(116, 98, 74))
LICHEN = ((rgb(136, 82, 50), rgb(174, 110, 64)), (rgb(146, 152, 130), rgb(190, 192, 164)))


def height(tree, x, y):
    hit = tree.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)))[0]
    return max(hit.z, 0) if hit else 0.0


def cushion(s, tree, x, y, size, high, petals=None, flowers=4, sides=7):
    """Cushion plant: a low uneven dome pressed between the stones, its border follows them down."""
    rng = s.rng
    base = height(tree, x, y)
    turn = rng.uniform(0, TAU)
    rim = [polar(turn + j / sides * TAU) * size * rng.uniform(0.84, 1.14) for j in range(sides)]
    points = [Vector((x, y, base + high))]
    points += [Vector((x + p.x * 0.68, y + p.y * 0.68, base + high * rng.uniform(0.55, 0.9))) for p in rim]
    points += [Vector((x + p.x, y + p.y, min(height(tree, x + p.x, y + p.y), base + 0.05) - 0.12)) for p in rim]
    faces = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for j in range(sides):
        o = (j + 1) % sides
        faces += [(1 + j, 1 + sides + j, 1 + sides + o), (1 + j, 1 + sides + o, 1 + o)]
    low, middle, tip = tone(rng, CUSHION, 0.08)
    s.patch(points, faces, [tip] + [mix(middle, tip, rng.uniform(0.2, 0.7)) for _ in rim] + [low] * sides, UP, Vector((x, y, base - size * 0.5)), 0.6)
    for i in range(flowers if petals else 0):  # small flowers with three petals, close to the cushion
        p = points[1 + (i * 3) % sides].lerp(points[0], rng.uniform(-0.1, 0.6)) + UP * 0.03
        b = rng.uniform(0, TAU)
        for q in range(3):
            s.dart(p, polar(b + q / 3 * TAU, 0.12), UP, 0.14, 0.13, mix(petals, (0.86, 0.74, 0.4), 0.45), petals)


def lichens(s, r, tree, count, size=0.5, sides=6):
    """Crusts on the stone tops. They lie on one face of the stone and end before its edges."""
    rng = s.rng
    slack, lift = (0.02, 0.014) if sides > 4 else (0.15, 0.1)  # far stones are uncut, their tops are not quite flat
    tops = []
    for poly, n, _ in r.polys:
        middle = sum(poly, Vector()) / len(poly)
        room = min((p - middle).length for p in poly)
        if n.z > 0.6 and middle.z > 0.28 and room > 0.3 and abs(height(tree, middle.x, middle.y) - middle.z) < slack * 1.5:
            hit = tree.ray_cast(middle + n * 0.6, -n)
            if hit[0] is not None and abs(hit[3] - 0.6) < slack:
                tops.append((room * (0.6 + middle.z), middle, n, poly))
    tops.sort(key=lambda e: -e[0])
    done = 0
    for i, (_, middle, n, poly) in enumerate(tops):
        for again in range(2 if i < 3 else 1):  # the two largest faces carry two
            if done >= count:
                return
            at = middle.lerp(poly[(i + again * 2) % len(poly)], 0.4 if i < 3 else 0.12)
            a = n.orthogonal().normalized()
            b = n.cross(a)
            points = []
            for j in range(sides):
                d = a * math.cos(j / sides * TAU) + b * math.sin(j / sides * TAU)
                far = size * (1, 0.5, 0.8, 0.62)[done % 4] * rng.uniform(0.55, 1.25)
                while far > 0.06:
                    hit = tree.ray_cast(at + d * (far + 0.06) + n * 0.6, -n)
                    if hit[0] is not None and abs(hit[3] - 0.6) < slack:
                        break
                    far *= 0.8
                points.append(at + d * far + n * lift)
            low, tip = tone(rng, LICHEN[(1, 0, 1, 1, 0)[done % 5]], 0.08)
            if sides > 4:
                s.patch([at + n * 0.016, *points], [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)], [mix(low, tip, 0.5)] + [mix(mix(low, tip, rng.uniform(0.5, 1)), rgb(92, 88, 84), rng.choice((0.0, 0.25, 0.6))) for _ in points], n)
            else:
                s.patch(points, [(0, 1, 2), (0, 2, 3)], [mix(low, tip, 0.8)] * 4, n)
            done += 1


def trodden(s, tree, points):
    """Earth worn flat in front of a burrow: lies close on the rubble, its border goes under it."""
    middle = sum((Vector((x, y, 0)) for x, y in points), Vector()) / len(points)
    lie = lambda p, up: Vector((p.x, p.y, min(height(tree, p.x, p.y), 0.24) + up))
    outer = [lie(Vector((x, y, 0)), -0.08) for x, y in points]
    inner = [lie(Vector((x, y, 0)).lerp(middle, 0.28), 0.05) for x, y in points]
    n = len(points)
    faces = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for j in range(n):
        o = (j + 1) % n
        faces += [(1 + j, 1 + n + j, 1 + n + o), (1 + j, 1 + n + o, 1 + o)]
    s.patch([lie(middle, 0.05), *inner, *outer], faces, [EARTH[1]] + [mix(*EARTH, s.rng.uniform(0.5, 0.9)) for _ in inner] + [EARTH[0]] * n, UP)


def nest(s, x, y, size, count, high=0.24):
    """Dry stalks dragged together: bent along the border of the hollow, ends sticking out, open to -Y."""
    rng = s.rng
    for i in range(count):
        a = -0.35 + (math.pi + 0.7) * (i * 0.618 % 1)
        r = size * rng.uniform(0.75, 1.1)
        spin = rng.choice((-1, 1))
        z = high + 0.014 * i * rng.uniform(0.3, 1)
        path = [Vector((x, y, 0)) + polar(a + spin * q * rng.uniform(0.35, 0.5)) * r * (1 + 0.1 * q * q) + UP * (z + (0.0, 0.1, 0.02 + 0.14 * (i % 3 == 0))[q]) for q in range(3)]
        c = tone(rng, STRAW, 0.15)
        s.line(path, polar(a) + UP * 0.5, rng.uniform(0.07, 0.1), [c[1], c[2], c[3]], UP, thin)


def scree_bed_a():
    """Den: two slabs lean against each other over a black burrow, open to -Y. The ground in front is trodden flat, dry stalks are
    dragged to the mouth, a feather lies there. Cushions grow between the stones, lichen on their tops."""
    r = Rocks(131)
    r.floor((3.6, 2.9))
    plan = [  # at, size, turn
        ((-0.98, 0.2, 0.98), (0.5, 2.5, 2.6), (0.05, 0.56, 0.1), 2), ((0.98, 0.1, 0.9), (0.55, 2.3, 2.4), (-0.06, -0.5, -0.12), 2), ((0.1, 1.75, 0.7), (2.5, 1.3, 1.9), (-0.25, 0.08, 0.1), 3),
        ((-2.35, 0.4, 0.4), (1.5, 1.7, 1.0), (0.15, -0.25, 0.5), 3), ((2.3, 0.55, 0.42), (1.3, 1.8, 1.05), (-0.12, 0.3, -0.35), 3), ((3.3, 0.0, 0.1), (1.0, 1.1, 0.5), (0.12, 0.34, 0.9), 2),
        ((-3.2, -0.5, 0.12), (1.0, 1.2, 0.5), (0.1, -0.36, -0.4), 2), ((-1.95, -1.5, 0.16), (1.3, 1.0, 0.5), (-0.2, 0.1, 0.7), 2), ((1.95, -1.35, 0.2), (1.3, 1.1, 0.6), (0.1, -0.2, 2.3), 2),
        ((-2.0, 2.0, 0.12), (1.0, 0.8, 0.6), (0.2, 0.3, 0.6), 1), ((2.0, 2.0, 0.1), (0.9, 0.7, 0.6), (0.3, 0.4, 2.2), 1), ((-1.15, -2.35, 0.03), (0.6, 0.5, 0.35), (0.3, 0.1, 1.9), 1)]
    for at, size, turn, cuts in plan:
        r.stone(at, size, turn, cuts)
    r.dark([(-1.6, 0.25, 0.0), (1.55, 0.25, 0.0), (0.45, 0.3, 1.95), (-0.35, 0.3, 1.95)], [(-1.2, -0.75, 0.19), (1.2, -0.75, 0.19), (1.5, 0.27, 0.12), (-1.5, 0.27, 0.12)])
    tree = r.probe()
    s = Skin(131)
    trodden(s, tree, ((-1.0, -0.75), (-1.15, -1.5), (-0.55, -2.3), (0.35, -2.55), (1.05, -1.9), (1.0, -0.75)))
    nest(s, 0.05, -1.05, 0.82, 13, 0.26)
    for x, y, size, high, petals, count in ((-1.55, -0.75, 0.78, 0.24, rgb(232, 226, 214), 5), (2.75, -0.85, 0.72, 0.22, rgb(214, 166, 170), 4), (-3.0, 0.95, 0.78, 0.24, None, 0), (1.5, 1.35, 0.66, 0.2, rgb(232, 226, 214), 3)):
        cushion(s, tree, x, y, size, high, petals, count)
    lichens(s, r, tree, 7, 0.6, 7)
    dry_tufts(s, ((-2.7, -1.25, 0.95, 5), (1.3, 2.5, 1.15, 5)))
    quill = [Vector((x, y, min(height(tree, x, y), 0.24) + z)) for x, y, z in ((0.1, -2.0, 0.07), (0.35, -1.86, 0.11), (0.63, -1.75, 0.12), (0.87, -1.7, 0.08))]  # shed feather
    for d in (-1, 1):
        edge = [p + Vector((0.3 * d * -0.45, 0.3 * d, 0.05)) * w for p, w in zip(quill, (0.12, 0.42, 0.4, 0.0))]
        s.patch([*quill, *edge[:3]], [(0, 1, 4), (1, 5, 4), (1, 2, 5), (2, 6, 5), (2, 3, 6)], [rgb(226, 218, 200), rgb(214, 204, 184), rgb(150, 128, 116), rgb(86, 72, 76), rgb(222, 214, 196), rgb(196, 182, 164), rgb(104, 86, 88)], UP)
    return f.pieces("scree_bed_a", rock=r.object("Rock"), leaves=s.object("Leaves"))


def scree_bed_b():
    """Blocks: one boulder burst, its halves lean together over a narrow black cleft; shell bits and a few stalks in front of it."""
    r = Rocks(132)
    r.floor((3.9, 2.7))
    plan = [
        ((-1.45, 0.45, 0.72), (1.8, 2.0, 2.1), (0.1, 0.24, 0.2), 4), ((1.0, 0.65, 0.6), (1.7, 1.8, 2.0), (0.1, -0.26, -0.1), 4), ((1.75, -1.2, 0.3), (1.6, 1.1, 1.0), (-0.3, 0.16, -0.5), 3),
        ((2.8, 0.45, 0.3), (1.3, 1.5, 1.0), (0.2, 0.3, 0.7), 3), ((-3.1, -0.2, 0.25), (1.2, 1.5, 0.95), (0.1, -0.3, 0.2), 3), ((-1.95, -1.55, 0.18), (1.4, 1.0, 0.75), (-0.2, 0.15, 0.6), 2),
        ((-0.3, 2.0, 0.3), (1.5, 1.0, 1.1), (0.3, 0.1, 0.4), 2), ((3.6, -0.75, 0.02), (0.7, 0.6, 0.5), (0.3, 0.2, 0.2), 1), ((0.75, -2.35, 0.03), (0.7, 0.6, 0.45), (0.4, 0.1, 0.9), 1),
        ((-2.6, 1.7, 0.1), (0.9, 0.8, 0.7), (0.1, 0.4, 2.0), 2), ((1.9, 2.0, 0.1), (0.9, 0.7, 0.6), (0.3, 0.0, 1.2), 1), ((-3.0, -1.75, 0.0), (0.6, 0.5, 0.4), (0.3, 0.2, 0.3), 1)]
    for at, size, turn, cuts in plan:
        r.stone(at, size, turn, cuts)
    r.dark([(-1.2, 0.3, 0.0), (0.9, 0.3, 0.0), (0.3, 0.35, 1.45), (-0.6, 0.35, 1.45)], [(-1.0, -0.4, 0.18), (0.6, -0.4, 0.18), (0.8, 0.32, 0.12), (-1.1, 0.32, 0.12)])
    tree = r.probe()
    s = Skin(132)
    trodden(s, tree, ((-0.75, -0.45), (-0.95, -1.15), (-0.3, -1.75), (0.45, -1.35), (0.45, -0.45)))
    nest(s, -0.2, -0.7, 0.5, 7, 0.25)
    for x, y, size, high, petals, count in ((-1.15, -1.0, 0.7, 0.22, rgb(214, 166, 170), 4), (2.75, -0.95, 0.78, 0.24, rgb(232, 226, 214), 5), (-2.75, 0.95, 0.7, 0.22, None, 0), (0.85, 1.9, 0.74, 0.24, rgb(232, 226, 214), 4)):
        cushion(s, tree, x, y, size, high, petals, count)
    lichens(s, r, tree, 7, 0.6, 7)
    dry_tufts(s, ((0.95, -1.75, 0.85, 5), (-1.6, 2.2, 1.1, 5)))
    for x, y, a in ((0.0, -1.3, 0.4), (-0.35, -1.5, 2.6), (0.2, -1.05, 4.4)):  # shell bits, the hollow side up
        p = Vector((x, y, 0.22))
        s.patch([p, p + polar(a) * 0.17 + UP * 0.09, p + polar(a + 1.3) * 0.15 + UP * 0.1, p + polar(a + 2.7) * 0.15 + UP * 0.06], [(0, 1, 2), (0, 2, 3)], [rgb(150, 146, 136), rgb(224, 220, 204), rgb(212, 204, 186), rgb(224, 220, 204)], UP)
    return f.pieces("scree_bed_b", rock=r.object("Rock"), leaves=s.object("Leaves"))


def scree_bed_far():
    r = Rocks(133)
    r.floor((4.2, 3.1), sides=6)
    for at, size, turn in (((-1.45, 0.5, 0.75), (1.9, 2.3, 2.0), (0.15, 0.25, 0.2)), ((1.25, 0.6, 0.65), (1.9, 2.2, 1.8), (0.1, -0.25, -0.1)), ((2.0, -1.35, 0.2), (2.0, 1.3, 1.0), (-0.3, 0.3, 0.5)), ((-2.6, -1.0, 0.2), (1.8, 1.7, 0.9), (0.1, -0.3, -0.5))):
        r.stone(at, size, turn, int(size[2] > 1.2))
    r.dark([(-1.0, -0.45, 0.0), (0.9, -0.45, 0.0), (-0.1, -0.35, 1.4)])
    tree = r.probe()
    s = Skin(133)
    lichens(s, r, tree, 5, 0.8, 4)
    for x, y, size in ((-0.75, -1.7, 1.05), (3.0, 0.1, 1.0), (-2.9, 0.75, 1.05), (0.5, 2.0, 1.0)):
        base = height(tree, x, y)
        rim = [Vector((x, y, 0)) + polar(j / 5 * TAU + x) * size for j in range(5)]
        s.patch([Vector((x, y, base + 0.55)), *(Vector((p.x, p.y, min(height(tree, p.x, p.y), base) - 0.12)) for p in rim)], [(0, 1 + j, 1 + (j + 1) % 5) for j in range(5)], [CUSHION[2]] + [mix(CUSHION[0], CUSHION[1], 0.6)] * 5, UP)
    return f.pieces("scree_bed_far", rock=r.object("Rock"), leaves=toned(s, "scree_bed_far").object("Leaves"))


# ---------------------------------------------------------------- heath


def heath_twigs(s, spots, count, high):
    """Dense small-leaved twigs: a stem with narrow leaves standing off, dark inside."""
    rng = s.rng

    def twig(p, a, h, lean, ring, i):
        tall = high * h * rng.uniform(0.75, 1.1)
        c = tone(rng, HEATH)
        path = stem(s, p, a, tall, rng.uniform(0.3, 0.9) * (0.5 + ring), c, high, 0.1, lean=lean, segs=2)
        for q in range(4):
            at = path[0].lerp(path[1], 0.6 + 0.4 * q / 2) if q < 2 else path[1].lerp(path[2], (q - 1.4) / 2)
            b = a + q * 2.4
            shade = min(at.z / high, 1)
            s.dart(at, polar(b, rng.uniform(0.45, 1.05)), UP, rng.uniform(0.7, 1.05), 0.34, ramp(c, shade * 0.7), ramp(c, shade * 0.6 + 0.35))

    stand(s, spots, count, twig, 0.6)


def heath_bloom_a():
    """Spikes: blue-violet flower candles in two cushions, last year's rust-brown ones between them."""
    s = Skin(141)
    rng = s.rng
    spots = [(-0.9, 0.6, 1.6, 1.0, 0.03, 0.02), (1.25, 0.2, 1.5, 0.84, 0.08, 0.0), (-0.3, -1.4, 1.35, 0.72, 0.0, -0.06)]
    heath_twigs(s, spots, 25, 1.8)
    stand(s, spots, 22, lambda p, a, h, lean, ring, i: blade(s, p, a, 1.6 * h * rng.uniform(0.6, 1.15), rng.uniform(0.5, 1.3), rng.uniform(0.3, 0.42), tone(rng, HEATH), 1.9, 2, 0.15, lean))

    def candle(p, a, h, lean, ring, i):
        path = stem(s, p, a, 2.45 * h ** 0.75 * rng.uniform(0.85, 1.08), rng.uniform(0.25, 0.9), HEATH, 2.2, 0.09, lean=lean, segs=2)
        ahead = (path[-1] - path[-2]).normalized()
        colors = RUST if i % 5 == 3 else VIOLET
        for q in range(6):
            low, tip = tone(rng, colors, 0.1)
            at = path[-1] - ahead * (0.95 - 0.19 * q)
            s.dart(at, ahead * 0.75 + polar(a + q * 2.4) * (0.6 - 0.07 * q), UP, 0.4 - 0.02 * q, 0.25 - 0.015 * q, low, tip)

    stand(s, spots, 16, candle)
    return f.pieces("heath_bloom_a", leaves=s.object("Leaves"))


def heath_bloom_b():
    """Plates: loose ochre flower heads like yarrow at many heights over grey-green leaves, rust seed heads, one violet group."""
    s = Skin(142)
    rng = s.rng
    spots = [(0.85, 0.6, 1.55, 1.0, 0.06, 0.02), (-1.2, 0.5, 1.45, 0.82, -0.04, 0.02), (0.1, -1.35, 1.35, 0.7, 0.02, -0.06)]
    heath_twigs(s, spots, 21, 1.85)
    stand(s, spots, 24, lambda p, a, h, lean, ring, i: blade(s, p, a, 1.7 * h * rng.uniform(0.6, 1.15), rng.uniform(0.5, 1.3), rng.uniform(0.3, 0.42), tone(rng, HEATH), 1.9, 2, 0.2, lean))

    def head(p, a, h, lean, ring, i):
        path = stem(s, p, a, 2.4 * h ** 0.75 * rng.uniform(0.74, 1.06), rng.uniform(0.25, 0.9), HEATH, 2.2, 0.11, lean=lean, segs=2)
        colors = RUST if p.x < -0.5 and i % 3 else VIOLET if p.y < -0.9 and i % 2 else OCHRE
        size = rng.uniform(0.24, 0.4)
        ahead = (path[-1] - path[-2]).normalized()
        for q in range(8):  # small florets beside each other on one uneven plate, turned at random
            b = polar(a + q * 2.4) * size * math.sqrt((q + 0.3) / 8)
            b -= ahead * b.dot(ahead) * 0.6
            low, tip = tone(rng, colors, 0.14)
            way = polar(rng.uniform(0, TAU), rng.uniform(-0.1, 0.6))
            s.dart(path[-1] + b - way * 0.13 + UP * (0.1 * (1 - q / 7) + rng.uniform(-0.04, 0.04)), way, UP, rng.uniform(0.26, 0.36), rng.uniform(0.22, 0.3), low, tip)

    stand(s, spots, 15, head)
    return f.pieces("heath_bloom_b", leaves=s.object("Leaves"))


def heath_bloom_far():
    s = Skin(143)
    rng = s.rng
    flat = [HEATH[0], mix(HEATH[1], HEATH[2], 0.1), mix(HEATH[1], HEATH[2], 0.7), HEATH[2]]
    spots = [(-0.9, 0.6, 1.6, 1.0, 0.04, 0.0), (1.1, 0.3, 1.5, 0.84, 0.05, 0.0), (-0.1, -1.3, 1.4, 0.72, 0.0, -0.04)]
    stand(s, spots, 10, lambda p, a, h, lean, ring, i: blade(s, p, a, 1.75 * h * rng.uniform(0.7, 1.1), rng.uniform(0.6, 1.4), rng.uniform(0.8, 1.1), tone(rng, flat, 0.08), 2.0, 2, 0.2, lean, 1.2))

    def bloom(p, a, h, lean, ring, i):  # stem and head in one; the heads end at very different heights
        top = 2.7 * h ** 0.6 * (0.95, 0.66, 0.7, 1.0, 0.82, 0.9, 0.6, 0.76, 1.0, 0.68)[i] * rng.uniform(0.94, 1.06)
        low, tip = (VIOLET, OCHRE, RUST, VIOLET, OCHRE, VIOLET, RUST, VIOLET, OCHRE, VIOLET)[i]
        end = p + polar(a) * rng.uniform(0.2, 0.9) + UP * top
        s.line([p - UP * 0.3, p.lerp(end, 0.62), end], polar(a + 1), rng.uniform(0.2, 0.34), [flat[1], mix(flat[1], low, 0.7), tip], UP + polar(a + 2.57) * 0.4, lambda t: 0.3 if t == 0 else 1)

    stand(s, spots, 10, bloom)
    return f.pieces("heath_bloom_far", leaves=toned(s, "heath_bloom_far").object("Leaves"))


# ---------------------------------------------------------------- leaves on the ground


LITTER = ((rgb(84, 52, 38), rgb(150, 94, 60)), (rgb(104, 80, 50), rgb(174, 140, 88)), (rgb(70, 58, 48), rgb(128, 106, 78)), (rgb(54, 66, 52), rgb(102, 112, 74)), (rgb(96, 64, 42), rgb(166, 118, 72)))


def leaf_drift():
    """Fallen leaves blown into a long heap with a second small one, curled leaves of both kinds of trees, twigs sticking out."""
    s = Skin(151)
    rng = s.rng
    humps = ((-0.5, 0.25, 2.6, 1.9, 0.56), (1.6, -0.6, 1.7, 1.4, 0.34), (-2.0, -0.9, 1.4, 1.1, 0.22))

    def ground(x, y):
        return max(h * max(1 - ((x - a) / rx) ** 2 - ((y - b) / ry) ** 2, 0) ** 0.8 for a, b, rx, ry, h in humps)

    sides = 11
    rim = [polar(j / sides * TAU) * rng.uniform(0.86, 1.14) for j in range(sides)]
    points = [Vector((-0.4, 0.2, 0.56))]
    for t in (0.5, 0.92):
        for p in rim:
            x, y = p.x * 3.0 * t, p.y * 2.3 * t
            points.append(Vector((x, y, ground(x, y) if t < 0.9 else ROOT)))
    faces = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)] + [(1 + j, 1 + sides + j, 1 + sides + (j + 1) % sides, 1 + (j + 1) % sides) for j in range(sides)]
    s.patch(points, faces, [mix(rgb(62, 48, 38), rgb(98, 74, 52), rng.random()) for _ in points], UP)
    kinds = LITTER
    for i in range(96):
        r = math.sqrt((i + 0.5) / 96)
        a = i * 2.39996 + rng.uniform(-0.25, 0.25)
        x, y = math.cos(a) * 3.05 * r + rng.uniform(-0.2, 0.2), math.sin(a) * 2.35 * r + rng.uniform(-0.2, 0.2)
        if r > 0.85:
            x, y = x * rng.uniform(0.95, 1.18), y * rng.uniform(0.95, 1.18)
        low, tip = tone(rng, kinds[rng.choices(range(5), (5, 4, 3, 1.5, 3))[0]], 0.14)
        edge = max(r - 0.75, 0)
        low, tip = mix(low, BLACK, 0.18 + 0.3 * edge), mix(tip, BLACK, 0.25 * edge)
        z = ground(x, y) + (0.05 + 0.1 * rng.random() if r < 0.8 else 0.02)
        long = rng.uniform(0.6, 1.0)
        tilt = rng.uniform(-0.25, 0.6) if r < 0.85 else rng.uniform(-0.05, 0.2)
        way = polar(rng.uniform(0, TAU), tilt)
        nod = (UP + polar(rng.uniform(0, TAU)) * rng.uniform(0.1, 0.7)).normalized()
        s.leaf(Vector((x, y, z)) - way * long * 0.5, way, nod, long, long * rng.uniform(0.44, 0.62), low, tip, fold=rng.uniform(0.15, 0.5), droop=rng.uniform(-0.25, 0.2), broad=i % 6 == 1)
    for x, y, a, up, long in ((-1.3, 0.2, 2.5, 0.5, 2.2), (0.5, 0.4, 0.4, 0.28, 2.5), (0.3, -0.9, 5.2, 0.35, 1.9)):
        at = Vector((x, y, 0.05))
        bark = [C["bark_dark"], C["bark"]]
        knee = at + polar(a, up) * long * 0.55
        s.stick([(at, 0.07), (knee, 0.055), (knee + polar(a + 0.45, up * 0.6) * long * 0.45, 0.03)], bark)
        s.line([knee, knee + polar(a - 0.7, up + 0.3) * long * 0.3], polar(a + 1.57), 0.07, [C["bark"], C["rock_light"]], UP, thin)
    return f.pieces("leaf_drift", leaves=s.object("Leaves"))


def leaf_drift_far():
    """Low mottled heap with few large scraps, for the distance."""
    s = Skin(152)
    rng = s.rng
    sides = 8
    points = [Vector((-0.4, 0.2, 0.62))]
    for t, z in ((0.6, 0.36), (1.0, ROOT)):
        points += [Vector((math.cos(j / sides * TAU) * 3.1, math.sin(j / sides * TAU) * 2.4, 0)) * t * rng.uniform(0.84, 1.14) + UP * z for j in range(sides)]
    faces = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)] + [(1 + j, 1 + sides + j, 1 + sides + (j + 1) % sides, 1 + (j + 1) % sides) for j in range(sides)]
    s.patch(points, faces, [mix(mix(*LITTER[i % 5], 0.3), BLACK, 0.3) for i in range(len(points))], UP)
    for i in range(26):
        r = math.sqrt((i + 0.5) / 26)
        a = i * 2.4
        low, tip = (mix(c, BLACK, 0.2) for c in LITTER[i * 3 % 5])
        turn = rng.uniform(0, TAU) if r < 0.7 else a + math.pi + rng.uniform(-1.2, 1.2)  # border scraps lie on the heap
        s.dart(Vector((math.cos(a) * 3.0 * r, math.sin(a) * 2.3 * r, 0.62 - 0.64 * r * r + 0.03)), polar(turn, rng.uniform(0.0, 0.35) if r < 0.7 else 0.12), UP, rng.uniform(0.8, 1.2), 0.7, low, tip)
    return f.pieces("leaf_drift_far", leaves=toned(s, "leaf_drift_far").object("Leaves"))


def leaf_drift_b():
    """Something lives in it: leaves pushed up to a mound, a dark hole under a hood of leaves open to -Y, twigs and nut shells in front."""
    s = Skin(153)
    rng = s.rng
    humps = ((0.1, 0.35, 2.3, 1.75, 1.1), (-1.7, 0.1, 1.6, 1.5, 0.42), (1.7, -0.3, 1.5, 1.6, 0.34))

    def ground(x, y):
        return max(h * max(1 - ((x - a) / rx) ** 2 - ((y - b) / ry) ** 2, 0) ** 0.8 for a, b, rx, ry, h in humps)

    sides = 10
    rim = [polar(j / sides * TAU) * rng.uniform(0.88, 1.12) for j in range(sides)]
    points = [Vector((0.1, 0.4, 1.06))]
    for t in (0.5, 0.94):
        for p in rim:
            x, y = p.x * 3.0 * t, p.y * 2.3 * t
            mouth = t < 0.9 and abs(x - 0.1) < 1.0 and y < 0  # the heap ends behind the hole
            points.append(Vector((x, -0.45, 0.0)) if mouth else Vector((x, y, ground(x, y) if t < 0.9 else ROOT)))
    faces = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)] + [(1 + j, 1 + sides + j, 1 + sides + (j + 1) % sides, 1 + (j + 1) % sides) for j in range(sides)]
    s.patch(points, faces, [mix(mix(*LITTER[i % 5], 0.35), BLACK, 0.25) for i in range(len(points))], UP)
    # the hood: half a tube that comes out of the mound, black behind it
    arch = [(0.1 + math.cos(j / 5 * math.pi) * 0.88, math.sin(j / 5 * math.pi) * 0.98) for j in range(6)]
    front = [Vector((x, -1.5 + 0.12 * math.sin(j * 2), z - 0.05)) for j, (x, z) in enumerate(arch)]
    back = [Vector((0.1 + (x - 0.1) * 1.05, 0.2, z + 0.08)) for x, z in arch]
    earth, night = rgb(74, 54, 40), (0.05, 0.04, 0.04)
    s.patch(front + back, [q for j in range(5) for q in ((j, j + 1, 7 + j), (j, 7 + j, 6 + j))], [earth] * 6 + [mix(earth, BLACK, 0.3)] * 6, (UP - Vector((0, 0.3, 0))).normalized())
    s.patch([Vector((p.x, -0.95, max(p.z, 0))) for p in front], [(0, j, j + 1) for j in range(1, 5)], [night] * 6, Vector((0, -1, 0)))
    s.patch([Vector((-0.76, -0.93, 0.13)), Vector((0.96, -0.93, 0.13)), Vector((0.86, -1.65, 0.1)), Vector((0.1, -2.1, 0.05)), Vector((-0.62, -1.7, 0.1))], [(0, 1, 2), (0, 2, 4), (4, 2, 3)], [night, night, rgb(58, 46, 36), rgb(84, 66, 48), rgb(58, 46, 36)], UP)

    def scrap(p, way, nod, long, dull=0.18, broad=False, edge=0.0):
        low, tip = tone(rng, LITTER[rng.choices(range(5), (5, 4, 3, 1.5, 3))[0]], 0.14)
        s.leaf(p - way * long * 0.5, way, nod, long, long * rng.uniform(0.46, 0.64), mix(low, BLACK, dull + 0.3 * edge), mix(tip, BLACK, 0.25 * edge), fold=rng.uniform(0.15, 0.5), droop=rng.uniform(-0.2, 0.2), broad=broad)

    for i in range(17):  # leaves of the hood, lying along its arch, tips over the mouth
        j = (i * 0.618 % 1) * 0.86 + 0.07
        d = Vector((math.cos(j * math.pi), 0, math.sin(j * math.pi)))
        y = (-1.3, -0.95, -0.55)[i % 3]
        p = Vector((0.1 + d.x * 0.9, y, d.z * 1.0 + (0.0 if y < -1.2 else 0.05)))
        way = (Vector((rng.uniform(-0.6, 0.6), -1, 0)) + Vector((-d.z, 0, d.x)) * rng.uniform(-0.6, 0.6)).normalized()
        scrap(p, way, d + Vector((0, -0.15, 0)), rng.uniform(0.6, 0.85), 0.1)
    for i in range(90):
        r = ((i + 0.5) / 90) ** 0.62  # closer together on the mound
        a = i * 2.39996 + rng.uniform(-0.25, 0.25)
        x, y = math.cos(a) * 2.9 * r + rng.uniform(-0.15, 0.15), math.sin(a) * 2.25 * r + rng.uniform(-0.15, 0.15)
        if abs(x - 0.1) < 1.05 and y < -0.45:
            if y > -1.6:
                continue  # the mouth stays free
            y -= 0.1
        edge = max(r - 0.75, 0)
        tilt = rng.uniform(-0.25, 0.6) if r < 0.85 else rng.uniform(-0.05, 0.2)
        scrap(Vector((x, y, ground(x, y) + (0.03 + 0.07 * rng.random() if r < 0.75 else 0.02))), polar(rng.uniform(0, TAU), tilt * 0.8), (UP + polar(rng.uniform(0, TAU)) * rng.uniform(0.1, 0.7)).normalized(), rng.uniform(0.75, 1.15) - 0.25 * edge, edge=edge)
    bark = [C["bark_dark"], C["bark"]]
    for x, y, a, long in ((-1.75, -1.55, -0.35, 1.35), (1.75, -1.45, 3.75, 1.2)):  # twigs dragged to the door
        p = Vector((x, y, 0.12))
        s.stick([(p, 0.05), (p + polar(a, 0.12) * long, 0.025)], bark)
        s.line([p + polar(a, 0.12) * long * 0.5, p + polar(a, 0.12) * long * 0.5 + polar(a + 0.8, 0.5) * 0.4], polar(a + 1.57), 0.05, [C["bark"], C["rock_light"]], UP, thin)
    for x, y, a in ((-0.2, -2.05, 0.3), (0.35, -1.9, 2.0), (0.12, -2.3, 4.0), (-0.5, -2.25, 5.2)):  # halves of nut shells, hollow side up
        p = Vector((x, y, 0.02))
        lip = [p + Vector((math.cos(a + j / 5 * TAU) * 0.15, math.sin(a + j / 5 * TAU) * 0.12, 0.13 + 0.02 * (j % 2))) for j in range(5)]
        s.patch([p, *lip], [(0, 1 + j, 1 + (j + 1) % 5) for j in range(5)], [rgb(60, 42, 30)] + [rgb(196, 160, 110)] * 5, UP)
    return f.pieces("leaf_drift_b", leaves=s.object("Leaves"))


# ---------------------------------------------------------------- cave floor


SPROUT = (rgb(92, 82, 74), rgb(150, 138, 120), rgb(204, 194, 172))
CAP = (rgb(112, 92, 82), rgb(176, 160, 138), rgb(214, 204, 182))
GLOW = (rgb(60, 112, 108), rgb(110, 176, 168))  # TEAL of caves.py
WEB = (rgb(150, 150, 142), rgb(206, 206, 196))


def sprout(s, glow, x, y, a, tall, cap, far=0.3, bell=0.55, sides=6, light=False):
    """Thin pale mushroom: bent stalk, soft pointed cap with an uneven lip, seen from below as well."""
    rng = s.rng
    foot = Vector((x, y, ROOT))
    top = Vector((x, y, tall)) + polar(a) * far
    s.stick([(foot, 0.07), (Vector((x, y, tall * 0.5)) + polar(a) * far * 0.25, 0.05), (top, 0.035)], [SPROUT[0], mix(SPROUT[0], SPROUT[1], 0.7), SPROUT[2]])
    way = (UP + polar(a) * far * 0.6).normalized()
    b = way.orthogonal().normalized()
    c = way.cross(b)
    lip = [top + (b * math.cos(j / sides * TAU) + c * math.sin(j / sides * TAU)) * cap * rng.uniform(0.85, 1.12) - way * cap * bell * rng.uniform(0.8, 1.15) for j in range(sides)]
    where = glow if light else s
    low, _, tip = tone(rng, CAP, 0.1)
    where.patch([top + way * cap * 0.22, *lip], [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)], [GLOW[0]] + [GLOW[1]] * sides if light else [low] + [tip] * sides, way, top - way * cap, 0.5)


def threads(s, glow, spots, count, tall, bright=5):
    """Hair-thin fungus threads, some with a glowing tip."""
    rng = s.rng

    def thread(p, a, h, lean, ring, i):
        path = blade(s, p, a, tall * h * rng.uniform(0.5, 1.1), rng.uniform(0.1, 0.6), 0.09, SPROUT, tall, 2, rng.uniform(0, 0.3), lean, 1.5, shape=lambda t: 1 - 0.5 * t)
        if glow and i < bright:
            ahead = (path[-1] - path[-2]).normalized()
            for q in range(2):
                glow.dart(path[-1] - ahead * 0.12, ahead + polar(a + q * 3.1) * 0.25, polar(a + 1.57 * q) + UP * 0.2, 0.3, 0.12, GLOW[0], GLOW[1])

    stand(s, spots, count, thread)


def cave_sprout_a():
    """A funnel web in the floor: dark burrow with a woven rim, held by threads that are tied to the mushrooms around it."""
    s, g = Skin(161), Skin(162)
    rng = s.rng
    hole, n = Vector((0.25, -0.75, 0)), 9
    rim = [polar(j / n * TAU) * rng.uniform(0.88, 1.12) for j in range(n)]
    rows = [[hole + p * r + UP * z for p in rim] for r, z in ((1.6, -0.12), (0.8, 0.0), (0.4, 0.08))]
    for j in range(n):  # pulled up where a thread holds it
        rows[1][j].z = (0.4, 0.2, 0.28)[j % 3] + rng.uniform(-0.05, 0.05)
    faces = []
    for q in range(2):
        for j in range(n):
            o = (j + 1) % n
            faces += [(q * n + j, q * n + o, q * n + n + o), (q * n + j, q * n + n + o, q * n + n + j)]
    faces += [(2 * n, 2 * n + j, 2 * n + j + 1) for j in range(1, n - 1)]
    s.patch([p for row in rows for p in row], faces, [mix(rgb(62, 56, 52), WEB[0], 0.6 * (j % 3 == 0)) for j in range(n)] + [mix(mix(*WEB, 0.5), rgb(84, 80, 76), (0.0, 0.75, 0.45)[j % 3]) for j in range(n)] + [(0.04, 0.04, 0.045)] * n, UP)
    plan = ((-1.5, 0.3, 2.6, 2.3, 0.62), (-1.0, 0.95, 1.8, 1.7, 0.46), (1.65, 0.45, 0.4, 1.95, 0.52), (1.25, 1.15, 1.1, 1.35, 0.38), (-1.6, -1.15, 3.9, 1.15, 0.36), (2.05, -0.75, 5.8, 1.0, 0.32), (0.1, 1.2, 1.6, 2.05, 0.5))
    for i, (x, y, a, tall, cap) in enumerate(plan):
        sprout(s, g, x, y, a, tall, cap, 0.3, light=i in (1, 4, 5))
    for i, (x, y, a, tall, cap) in enumerate(plan):  # tied to the rim
        end, start = Vector((x, y, tall * 0.45)) + polar(a) * 0.07, rows[1][min(range(n), key=lambda j: (rows[1][j] - Vector((x, y, 0.4))).length)]
        s.line([start, start.lerp(end, 0.5) - UP * 0.12, end], UP, 0.05, [WEB[1], WEB[0], WEB[1]], (UP + hole - end).normalized(), thin)
    for j in range(0, n, 2):  # strands across the funnel
        s.line([rows[0][j] + UP * 0.1, rows[1][j] + UP * 0.02, rows[2][(j + 1) % n] + UP * 0.02], polar(j / n * TAU + 1.57), 0.045, [WEB[0], WEB[1], WEB[0]], UP, thin)
    threads(s, g, [(-1.3, 0.7, 1.1, 1.0, 0, 0), (1.5, 0.8, 1.0, 0.8, 0, 0), (-1.7, -1.1, 0.6, 0.6, 0, 0)], 22, 1.3)
    return f.pieces("cave_sprout_a", leaves=s.object("Leaves"), glow=g.object("Glow"))


def cave_sprout_b():
    """Dense tuft: many thin mushrooms and threads in three groups, leaning apart, small glowing caps low between them."""
    s, g = Skin(163), Skin(164)
    for i, (x, y, a, tall, cap) in enumerate(((-1.2, 0.6, 2.4, 2.35, 0.5), (-0.6, 1.0, 1.5, 1.9, 0.42), (-1.9, 0.0, 3.3, 1.65, 0.4), (-1.0, -0.2, 4.4, 1.25, 0.32), (1.5, 0.45, 0.3, 1.9, 0.48), (2.05, -0.3, 5.9, 1.4, 0.38), (1.1, 1.2, 1.2, 1.35, 0.34), (0.1, -1.7, 4.8, 1.3, 0.42), (0.8, -1.9, 5.4, 0.95, 0.3), (-0.6, -1.9, 3.9, 0.8, 0.28))):
        sprout(s, g, x, y, a, tall, cap, 0.34, sides=5 + (i % 3 == 0), light=i in (3, 6, 8))
    threads(s, g, [(-1.2, 0.3, 1.6, 1.0, 0, 0), (1.6, 0.3, 1.4, 0.84, 0, 0), (0.1, -1.8, 1.2, 0.66, 0, 0)], 36, 1.6, 6)
    return f.pieces("cave_sprout_b", leaves=s.object("Leaves"), glow=g.object("Glow"))


def cave_sprout_far():
    s = Skin(165)
    rng = s.rng
    for i, (x, y, tall, cap) in enumerate(((-1.2, 0.5, 2.3, 0.62), (-0.4, 0.9, 1.8, 0.5), (1.4, 0.4, 1.95, 0.56), (0.9, 1.1, 1.35, 0.42), (-1.5, -0.8, 1.15, 0.4), (0.3, -1.3, 1.2, 0.45), (1.7, -0.7, 1.0, 0.38))):
        top = Vector((x, y, tall)) + polar(i * 2.4) * 0.25
        s.dart(Vector((x, y, -0.3)), top - Vector((x, y, -0.3)), polar(i * 1.7), tall + 0.3, 0.26, SPROUT[0], SPROUT[2])
        color = GLOW[1] if i in (1, 4) else CAP[2]
        s.patch([top + UP * 0.12, *(top + polar(j / 4 * TAU + i) * cap - UP * cap * 0.55 for j in range(4))], [(0, 1 + j, 1 + (j + 1) % 4) for j in range(4)], [mix(color, CAP[0], 0.6)] + [color] * 4, UP)
    for i in range(20):
        p = polar(i * 2.4) * 2.6 * math.sqrt((i + 0.5) / 20)
        s.dart(p - UP * 0.3, UP * rng.uniform(0.9, 1.5) + polar(i * 1.9) * 0.3, polar(i * 1.3), rng.uniform(1.0, 1.7), 0.2, SPROUT[0], SPROUT[2])
    return f.pieces("cave_sprout_far", leaves=toned(s, "cave_sprout_far").object("Leaves"))


COVER = {m.__name__: m for m in (tall_grass_a, tall_grass_b, tall_grass_c, tall_grass_edge, tall_grass_far, reed_bed_a, reed_bed_b, reed_bed_c, reed_bed_far, fern_thicket_a, fern_thicket_b, fern_thicket_far,
                                 scree_bed_a, scree_bed_b, scree_bed_far, heath_bloom_a, heath_bloom_b, heath_bloom_far, leaf_drift, leaf_drift_b, leaf_drift_far, cave_sprout_a, cave_sprout_b, cave_sprout_far)}
MODELS = {f"{name}_{part}": (lambda name=name, part=part: COVER[name]()[part]) for name in COVER
          for part in (("rock", "leaves") if name.startswith("scree") else ("leaves", "glow") if name in ("cave_sprout_a", "cave_sprout_b") else ("leaves",))}

# Test fields: near models with their share, edge model with its scale, far model, distance between clumps, ground (sRGB)
PATCHES = {
    "tall_grass": ((("tall_grass_a", 5), ("tall_grass_b", 4), ("tall_grass_c", 1.2)), ("tall_grass_edge", 1.0), "tall_grass_far", 3.5, "meadow"),
    "reed_bed": ((("reed_bed_a", 5), ("reed_bed_b", 4)), ("reed_bed_c", 0.85), "reed_bed_far", 3.4, "water"),
    "fern_thicket": ((("fern_thicket_a", 5), ("fern_thicket_b", 4)), ("fern_thicket_b", 0.62), "fern_thicket_far", 3.5, "forest"),
    "scree_bed": ((("scree_bed_a", 4), ("scree_bed_b", 4)), ("scree_bed_b", 0.55), "scree_bed_far", 4.4, "stony"),
    "heath_bloom": ((("heath_bloom_a", 4), ("heath_bloom_b", 4)), ("heath_bloom_a", 0.65), "heath_bloom_far", 3.3, "meadow"),
    "leaf_drift": ((("leaf_drift", 3), ("leaf_drift_b", 1)), ("leaf_drift", 0.6), "leaf_drift_far", 3.9, "forest"),
    "cave_sprout": ((("cave_sprout_a", 2), ("cave_sprout_b", 3)), ("cave_sprout_b", 0.6), "cave_sprout_far", 4.2, "cave"),
}
GROUND = {"meadow": rgb(108, 130, 64), "water": rgb(84, 82, 60), "forest": rgb(88, 92, 58), "stony": rgb(104, 104, 84), "moss": rgb(99, 118, 48), "cave": rgb(74, 72, 70)}


# ---------------------------------------------------------------- pictures


def sky(power=0.7):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.7, 0.86, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = power
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.0, 0.05, (1, 0.93, 0.82)
    sun.rotation_euler = (0.8, 0.15, 0.6)
    scene.collection.objects.link(sun)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.clip_end = 2000
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def plain(color, name="Plain", rough=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(x**2.2 for x in color), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
    return m


def slate(m):
    """Rock is painted amber and tinted by Studio; the fields show it tinted."""
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = nodes["Principled BSDF"]
    source = shader.inputs["Base Color"].links[0].from_socket
    tint = nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs[0].default_value = 1
    tint.inputs[7].default_value = (0.36, 0.44, 0.6, 1)
    links.new(source, tint.inputs[6])
    links.new(tint.outputs[2], shader.inputs["Base Color"])
    return m


def figure(at, turn=0.0):
    grey = plain((0.55, 0.55, 0.56), "Figure")
    for p, s in (((0, 0, 3), (2, 1, 2)), ((-0.5, 0, 1), (0.95, 0.95, 2)), ((0.5, 0, 1), (0.95, 0.95, 2)), ((-1.5, 0, 3), (0.95, 0.95, 2)), ((1.5, 0, 3), (0.95, 0.95, 2)), ((0, 0, 4.55), (1.1, 1.1, 1.1))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=Vector(at) + Matrix.Rotation(turn, 3, "Z") @ Vector(p), rotation=(0, 0, turn))
        bpy.context.object.scale = s
        bpy.context.object.data.materials.append(grey)


def aim(camera, eye, look, angle):
    camera.location = eye
    camera.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    camera.data.angle = angle


def shots(name, parts, folder, size=420):
    """front, back, side, above, below, each fitted to the clump."""
    camera = sky()
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = size
    for part, ob in parts.items():
        ob.data.materials.clear()
        ob.data.materials.append(f.paint(False, part == "glow") if part != "rock" else slate(f.paint(False)))
    points = [v.co for ob in parts.values() for v in ob.data.vertices]
    low, high = (Vector([g(p[i] for p in points) for i in range(3)]) for g in (min, max))
    middle = (low + high) / 2
    reach = (high - low).length / 2
    bpy.ops.mesh.primitive_plane_add(size=400)
    floor = bpy.context.object
    floor.data.materials.append(plain(GROUND["meadow"]))
    for tag, way in (("front", (0.15, -1, 0.22)), ("back", (-0.15, 1, 0.22)), ("side", (1, 0.1, 0.22)), ("above", (0.02, -0.25, 1)), ("below", (0.2, -0.5, -1))):
        floor.hide_render = tag == "below"
        d = Vector(way).normalized()
        aim(camera, middle + d * reach * 3.6, middle, 2 * math.asin(1 / 3.6) * 0.92)
        scene.render.filepath = str(folder / f"{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)


def inside(x, y, grow=0.0):
    """Ragged patch of about 25 x 40 studs: > 0 inside, in studs from the border (roughly)."""
    a = math.atan2(y / 20, x / 12.5)
    edge = 1 + 0.13 * math.sin(a * 2 + 0.7) + 0.1 * math.sin(a * 3 + 2.1) + 0.05 * math.sin(a * 7)
    return (edge - math.hypot(x / 12.5, y / 20)) * 14 + grow


def lay(kind, rng):
    """(model, far, x, y, turn, scale) for one field: loose, uneven, with a low border."""
    near, (border, border_scale), _, gap, _ = PATCHES[kind]
    places, rim = [], []
    a = 0.0
    while a < TAU:  # the border first, the field fills up to it
        r = 1.0
        while inside(math.cos(a) * 12.5 * r, math.sin(a) * 20 * r) > rng.uniform(-0.9, 0.5):
            r += 0.01
        x, y = math.cos(a) * 12.5 * r, math.sin(a) * 20 * r
        if rng.random() < 0.85:
            rim.append((border, False, x, y, math.atan2(y / 400, x / 156) + 1.57 + rng.uniform(-0.5, 0.5), border_scale * rng.uniform(0.8, 1.15)))
        a += gap * rng.uniform(0.7, 1.1) / math.hypot(x, y)
    spots = []
    for _ in range(20000):
        x, y = rng.uniform(-18, 18), rng.uniform(-27, 27)
        room = inside(x, y)
        if room < 0.6:
            continue
        loose = gap * (0.88 + 0.22 * noise.noise(Vector((x, y, 3)) / 9) + 0.12 * rng.random())
        if all(math.hypot(x - a, y - b) > loose for a, b in spots) and all(math.hypot(x - p[2], y - p[3]) > loose * 0.72 for p in rim):
            spots.append((x, y))
            size = 1.0 + 0.24 * noise.noise(Vector((x, y, 7)) / 11) + rng.uniform(-0.1, 0.1) - 0.16 * max(1 - room / 4, 0)
            places.append((rng.choices([m for m, _ in near], [w for _, w in near])[0], True, x, y, rng.uniform(0, TAU), size))
    inner = len(places)
    places += rim
    return places, inner


def mean(path):
    """Mean linear colour of the covered pixels, the covered share, and the same for the pixels that are not green (flowers, heads)."""
    image = bpy.data.images.load(str(path))
    px = np.array(image.pixels[:], np.float32).reshape(-1, 4)
    bpy.data.images.remove(image)
    px = px[px[:, 3] > 0.9]
    color = px[:, :3] ** 2.2
    other = (px[:, 2] > px[:, 1] * 1.03) | (px[:, 0] > px[:, 1] * 1.12)
    return color.mean(0), len(px), color[other].mean(0) if other.any() else color[0] * 0, other.mean()


def match(kind, groups, camera, folder):
    """Compares near and far from 60 studs, plants only, sun in front and behind, and prints what FAR has to be multiplied with."""
    scene = bpy.context.scene
    held = {o for g in groups.values() for o in g.objects}
    for ob in scene.objects:
        if ob.type == "MESH" and ob not in held:
            ob.hide_render = True
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 560
    result = {}
    for key in groups:
        for other, g in groups.items():
            g.hide_render = other != key
        rows = []
        for eye in ((22, -55.5, 8), (-30, 52, 8)):
            aim(camera, eye, (0, 0, 2.5), 0.62)
            scene.render.filepath = str(folder / "match.png")
            bpy.ops.render.render(write_still=True)
            rows.append(mean(folder / "match.png"))
        result[key] = [sum(r[i] for r in rows) / len(rows) for i in range(4)]
    (folder / "match.png").unlink()
    near, far = result["near"], result["far"]
    srgb = lambda c: [round(float(x) ** (1 / 2.2) * 255) for x in c]
    print("MATCH", kind, "near", srgb(near[0]), "far", srgb(far[0]), "factor", [round(float(x), 3) for x in (near[0] / far[0]) ** (1 / 2.2)], "cover", round(far[1] / near[1], 2),
          "| not green near", srgb(near[2]), round(float(near[3]), 3), "far", srgb(far[2]), round(float(far[3]), 3))


def close(name, folder):
    """One clump from 5 studs at eye height."""
    k.reset()
    camera = sky()
    scene = bpy.context.scene
    for part, ob in COVER[name]().items():
        ob.data.materials.append(slate(f.paint(False)) if part == "rock" else f.paint(False, part == "glow"))
    bpy.ops.mesh.primitive_plane_add(size=400)
    bpy.context.object.data.materials.append(plain(GROUND["cave" if name.startswith("cave") else "stony" if name.startswith("scree") else "forest"]))
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    for tag, far in (("close", 5.0), ("10", 10.0)):
        d = Vector((0.45, -1, 0)).normalized()
        aim(camera, d * far + UP * 4.6, (0, 0, 1.7), 1.5 if far < 6 else 0.9)
        scene.render.filepath = str(folder / f"{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)


def field(kind, folder, measure=False, shade=False):
    k.reset()
    rng = random.Random(len(kind) * 7)
    near, (border, _), far, gap, soil = PATCHES[kind]
    camera = sky(0.35 if shade else 0.7)
    if shade:  # forest floor below the trees: no sun, the ground comes out at about RGB 45, 62, 28 as in the game
        bpy.data.objects["Sun"].hide_render = True
        soil = "moss"
    scene = bpy.context.scene
    meshes, count = {}, {}
    for name in {m for m, _ in near} | {border, far}:
        meshes[name] = []
        count[name] = 0
        for part, ob in COVER[name]().items():
            ob.data.materials.clear()
            ob.data.materials.append(slate(f.paint(False)) if part == "rock" else f.paint(False, part == "glow"))
            meshes[name].append(ob.data)
            count[name] += sum(len(p.vertices) - 2 for p in ob.data.polygons)
            bpy.data.objects.remove(ob)
    short = f.grass_meadow()["leaves"]
    short.data.materials.append(f.paint(False))
    meadow = short.data
    bpy.data.objects.remove(short)

    def put(data, x, y, turn, size, where, z=0.0):
        ob = bpy.data.objects.new("Clump", data)
        ob.location, ob.rotation_euler, ob.scale = (x, y, z), (0, 0, turn), (size,) * 3
        where.objects.link(ob)

    groups = {key: bpy.data.collections.new(key) for key in ("near", "far")}
    for g in groups.values():
        scene.collection.children.link(g)
    places, inner = lay(kind, rng)
    area = sum(inside(x / 2, y / 2) > 0 for x in range(-40, 41) for y in range(-60, 61)) / 4
    total = 0
    for model, core, x, y, turn, size in places:
        total += count[model]
        for data in meshes[model]:
            put(data, x, y, turn, size, groups["near"])
        if core or model != "tall_grass_edge":  # low border is left out far away
            for data in meshes[far]:
                put(data, x, y, turn, size, groups["far"])
    cheap = sum(count[far] for p in places if p[1] or p[0] != "tall_grass_edge")
    print("PATCH", kind, "clumps", inner, "border", len(places) - inner, "area", area, "per 100 sq studs: near", round(total / area * 100), "far", round(cheap / area * 100))
    bpy.ops.mesh.primitive_plane_add(size=1600)
    bpy.context.object.data.materials.append(plain(GROUND[soil]))
    if soil == "water":
        bpy.ops.mesh.primitive_plane_add(size=1600, location=(0, 0, 0.7))
        bpy.context.object.data.materials.append(plain(rgb(74, 120, 124), "Water", 0.25))
    elif soil in ("meadow", "stony"):
        for i in range(700 if soil == "meadow" else 160):  # the short growth that is there already
            x, y = rng.uniform(-60, 60), rng.uniform(-34, 90)
            if inside(x, y) < -2:
                put(meadow, x, y, rng.uniform(0, TAU), rng.uniform(0.4, 0.75), scene.collection)
    if measure:
        return match(kind, groups, camera, folder)
    figure((0.5, -11, 0))
    for tag, group, eye, look, wide, high, angle in (
        ("player", "near", (0.5, -23, 7), (0.5, -10, 3.6), 1280, 720, 1.79), ("60near", "near", (22, -55.5, 8), (0, 0, 3), 1280, 560, 0.62), ("60", "far", (22, -55.5, 8), (0, 0, 3), 1280, 560, 0.62), ("120", "far", (44, -111, 14), (0, 0, 3), 1280, 560, 0.5),
        ("above", "near", (0, -8, 62), (0, 0, 0), 720, 1000, 0.9)):
        for key, g in groups.items():
            g.hide_render = key != group
        scene.render.resolution_x, scene.render.resolution_y = wide, high
        aim(camera, eye, look, angle)
        scene.render.filepath = str(folder / f"patch_{kind}{'_shade' if shade else ''}_{tag}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    pics = folder / "pics"
    pics.mkdir(parents=True, exist_ok=True)
    names = [a for a in arguments[1:] if a not in ("clumps", "patches", "match")]
    for name in [n for n in COVER if not names or any(n.startswith(x) for x in names)]:
        k.reset()
        parts = COVER[name]()
        for part, ob in parts.items():
            k.export(ob, folder / f"{name}_{part}.json")
        points = [v.co for ob in parts.values() for v in ob.data.vertices]
        total = sum(len(p.vertices) - 2 for ob in parts.values() for p in ob.data.polygons)
        far = sorted(math.hypot(p.x, p.y) for p in points)
        print("COVER", name, "triangles", total, "radius", round(far[-1], 1), "most", round(far[int(len(far) * 0.9)], 1), "low", round(min(p.z for p in points), 2), "high", round(max(p.z for p in points), 2))
        if "clumps" in arguments:
            shots(name, parts, pics)
            if name.startswith(("fern", "scree", "leaf_drift_b", "cave")) and not name.endswith("far"):
                close(name, pics)
    if "patches" in arguments or "match" in arguments:
        for kind in [n for n in PATCHES if not names or any(n.startswith(x) or x.startswith(n) for x in names)]:
            if "match" in arguments:
                field(kind, pics, True)
            if "patches" in arguments:
                field(kind, pics)
                if kind in ("fern_thicket", "leaf_drift"):
                    field(kind, pics, shade=True)
