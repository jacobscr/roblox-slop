"""Far rocks with a clear outline: broken columns of slate like the near cliffs, seen from 500 to 900 studs away.

  blender -b --factory-startup --python tools/model/far_stone.py -- OUT_DIR [--look PICTURE.png]

far_mesa     table mountain: a whole crown, steps of fallen columns at one side, foot at 0 (stands in the cloud sea)
far_arch     two unlike legs and a thick lintel
far_needles  five needles of very different height, close together and apart
Every column is a prism of a cracked plan (Voronoi), with beds of uneven thickness. One mesh each, colours for a white part.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
from backdrop import noise
from horizon import CAP, HOLLOW, SLATE, smooth, write


def clip(poly, point, normal):
    """The part of a polygon behind a line."""
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        da, db = np.dot(a - point, normal), np.dot(b - point, normal)
        if da <= 0:
            out.append(a)
        if (da < 0 < db) or (db < 0 < da):
            out.append(a + (b - a) * da / (da - db))
    return out


def cracks(rng, wide, deep, size, loose=0.36):
    """Cells of a cracked plan. loose: how unequal they are."""
    spots = []
    nx, nz = int(wide * 2 / size) + 2, int(deep * 2 / size) + 2
    for i in range(-2, nx + 2):  # two rows more: a cell at the border would be a giant
        for j in range(-2, nz + 2):
            spots.append(((i + 0.5 * (j % 2) + rng.uniform(-loose, loose)) * size - wide - size / 2, (j + rng.uniform(-loose, loose)) * size - deep - size / 2))
    spots = np.array(spots)
    cells = []
    for n, s in enumerate(spots):
        poly = [s + np.array(c) * size * 1.5 for c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for m in np.argsort(((spots - s) ** 2).sum(1))[1:16]:
            way = spots[m] - s
            poly = clip(poly, (spots[m] + s) / 2, way)
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            cells.append((s, np.array(poly)))
    return cells


class Stone:
    def __init__(self, seed):
        self.rng, self.v, self.c, self.f = np.random.default_rng(seed), [], [], []
        self.beds = np.cumsum(self.rng.uniform(9, 34, 30)) - 24  # the same beds run through the whole rock

    def face(self, points, colors):
        at = len(self.v)
        self.v += [np.asarray(p, float) for p in points]
        self.c += list(colors)
        self.f += [(at, at + i + 1, at + i) for i in range(1, len(points) - 1)]

    def column(self, poly, low, top, lean=(0, 0), taper=0.1, whole=True, gap=0.045, grow=0.0, rough=0.055, sharp=0.0):
        """One prism from low to top. Between two beds it steps in or out a little, the crown is broken at a slant."""
        rng, middle, count = self.rng, poly.mean(0), len(poly)
        tone = rng.uniform(0.78, 1.16)
        cut = [y for y in self.beds if low + 7 < y < top - 8]
        if len(cut) > 4:
            cut = sorted(rng.choice(cut, 4, replace=False))
        levels = [low, *cut, top]
        slant = rng.uniform(0.15 + sharp * 0.4, 0.4 + sharp, 2) * rng.choice([-1, 1], 2)
        wander = np.zeros(2)
        reach = np.linalg.norm(poly - middle, axis=1).mean()
        bumps = rng.uniform(-rough, rough, (count, 2)) * reach
        rings = []
        for k, y in enumerate(levels):
            up = (y - low) / max(1, top - low)
            size = (1 - gap) * (1 - taper * up) * (1 + grow * (1 - up) ** 2)
            wander = wander + rng.uniform(-0.035, 0.035, 2) * reach  # a column is never quite straight
            if k == len(levels) - 1:
                size *= 1 - 0.45 * sharp
            for side in ((-1, 1) if 0 < k < len(levels) - 1 else (0,)):
                here = size * (1 + (rng.uniform(-0.075, 0.03) if side else 0))
                flat = middle + (poly - middle) * here + np.array(lean) * (y - low) + wander + bumps * (0.5 + rng.uniform(0, 1, (count, 1)))
                lift = (flat - flat.mean(0)) @ slant if k == len(levels) - 1 else np.zeros(count)
                tilt = (flat - flat.mean(0)) @ (slant * 0.45) + rng.uniform(-1.6, 1.6, count) if 0 < k < len(levels) - 1 else 0
                rings.append((np.column_stack([flat[:, 0], y + lift + tilt + side * 1.3, flat[:, 1]]), up))
        for (a, ua), (b, ub) in zip(rings, rings[1:]):
            for i in range(count):
                j = (i + 1) % count
                out = np.array([a[j][2] - a[i][2], 0, a[i][0] - a[j][0]])
                out /= max(1e-6, np.linalg.norm(out))
                light = tone * (1 + 0.1 * out[0] + rng.uniform(-0.05, 0.05))
                ledge = abs(a[:, 1].mean() - b[:, 1].mean()) < 4
                shade = [light * (0.7 if ledge else 0.8), light * (0.7 if ledge else 0.8), light * 1.04, light * 1.04]  # darker at the foot of a bed
                self.face([a[i], a[j], b[j], b[i]], [self.rock(s, p[1]) for s, p in zip(shade, (a[i], a[j], b[j], b[i]))])
        crown = rings[-1][0]
        green = min(1, max(0, (crown[:, 1].mean() - 24) / 30)) * (0.9 if whole else 0.35)
        self.face(crown, [self.rock(tone * 1.18, p[1]) * (1 - green) + CAP * 1.08 * green for p in crown])
        if low > 1:  # the underside of an arch
            under = rings[0][0][::-1]
            self.face(under, [self.rock(0.55, p[1]) for p in under])

    @staticmethod
    def rock(tone, y):
        color = SLATE[1] * tone if tone < 1 else SLATE[1] + (SLATE[2] - SLATE[1]) * min(1.3, (tone - 1) * 5)
        mist = 0.55 * float(smooth(40, -4, y))
        return color * (1 - mist) + HOLLOW * mist

    def save(self, folder, name):
        v, c, f = np.array(self.v), np.array(self.c), np.array(self.f)
        cross = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        size = np.linalg.norm(cross, axis=1)
        f, normals = f[size > 0.2], (cross / np.maximum(size, 1e-9)[:, None])[size > 0.2]
        # a corner belongs to one flat face: its normal is the one of its triangle
        own = np.repeat(np.arange(len(f)), 3).reshape(-1, 3)
        write(folder, name, v, c, own, normals, f)
        return v, c, f


def mesa(folder):
    s = Stone(41)
    wide, deep, tall = 122, 66, 148
    for spot, poly in cracks(s.rng, wide, deep, 22, 0.55):
        x, z = spot
        turn = math.atan2(z / deep, x / wide)
        edge = 1 + 0.1 * math.sin(turn * 3 + 1) + 0.07 * math.sin(turn * 7)
        out = math.hypot(x / wide, z / deep) / edge
        if out > 1.02:
            continue
        broken = smooth(20, 118, x + 0.4 * z)  # one end has come down in steps
        top = tall * (1 - 0.68 * broken) * (1 - 0.14 * out ** 2) + 9 * math.sin(x / 23) + s.rng.uniform(-5, 5)
        if out > 0.8:
            top *= s.rng.choice([1, 0.84, 0.6, 0.34, 0.2], p=[0.3, 0.2, 0.2, 0.17, 0.13])
        top = max(18, top)
        s.column(poly, 0 if out > 0.55 else max(0, top - 50), top, lean=(-0.13 * x / wide, -0.1 * z / deep), taper=0.06, grow=0.32 if out > 0.8 else 0, rough=0.1, gap=0.0, sharp=0.25)
    for spot, poly in cracks(s.rng, 34, 22, 21):  # a smaller crown on top, off the middle
        if math.hypot(spot[0] / 34, spot[1] / 22) < 1:
            s.column(poly + np.array([-52, -6]), tall - 12, tall + s.rng.uniform(14, 34), taper=0.1)
    return s.save(folder, "far_mesa")


def arch(folder):
    s = Stone(7)
    span = lambda x: 78 * math.sqrt(max(0, 1 - ((x - 12) / 47) ** 2)) + 12  # the opening, not in the middle
    for spot, poly in cracks(s.rng, 128, 30, 20, 0.5):
        x, z = spot
        deep = 27 - 7 * math.exp(-((x - 12) / 40) ** 2)
        if abs(z) > deep or x < -112 or x > 104:
            continue
        over = abs(x - 12) < 47
        top = 128 + 16 * math.sin(x / 31 + 1) - 62 * smooth(-62, -112, x) - 74 * smooth(66, 104, x) + s.rng.uniform(-7, 7)
        if abs(z) > deep * 0.62 and not over:
            top *= s.rng.choice([1, 0.8, 0.5], p=[0.55, 0.25, 0.2])
        low = span(x) + s.rng.uniform(-3, 5) if over else 0
        s.column(poly, low, max(low + 22, top), taper=0.05, grow=0 if over else 0.24, rough=0.1, gap=0.0, sharp=0.2)
    return s.save(folder, "far_arch")


def needles(folder):
    s = Stone(23)
    for x, z, radius, tall, lean in ((-20, 0, 25, 205, 0.035), (17, 9, 17, 128, 0.07), (-58, 12, 14, 84, -0.06), (84, -6, 20, 156, -0.03), (112, 9, 11, 58, 0.05)):
        for spot, poly in cracks(s.rng, radius, radius, radius * 0.74):
            out = math.hypot(*spot) / radius
            if out > 1.12:
                continue
            top = tall * (1 - 0.6 * min(1, out) ** 1.1) * s.rng.uniform(0.74, 1.06)
            s.column(poly + np.array([x, z]), 0, max(14, top), lean=(lean, lean * 0.3), taper=0.5, whole=False, grow=0.4, rough=0.1, sharp=0.9)
    return s.save(folder, "far_needles")


def picture(path, made):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for n, (v, c, f) in enumerate(made):
        mesh = bpy.data.meshes.new("m")
        mesh.from_pydata([(x + n * 330 - 330, -z, y) for x, y, z in v], [], f.tolist())
        layer = mesh.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        for i, color in enumerate(c):
            layer.data[i].color_srgb = (*np.clip(color / 255 * 1.5, 0, 1), 1)
        scene.collection.objects.link(bpy.data.objects.new("m", mesh))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.location, cam.rotation_euler, cam.data.lens, cam.data.clip_end = (0, -900, 130), (math.radians(87), 0, 0), 31, 5000
    scene.collection.objects.link(cam)
    scene.camera, scene.render.engine = cam, "BLENDER_WORKBENCH"
    scene.display.shading.color_type, scene.display.shading.light = "VERTEX", "STUDIO"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.filepath = 1800, 620, path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    made = [build(Path(args[0])) for build in (mesa, arch, needles)]
    if "--look" in args:
        picture(args[args.index("--look") + 1], made)
