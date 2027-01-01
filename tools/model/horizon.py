"""What surrounds the floating land, second version: soft slate mountains, a sea of cloud with backs and hollows, loose banks of cloud.

  blender -b --factory-startup --python tools/model/horizon.py -- OUT_DIR [name ...]

cloud_sea      a quarter, radius 320 to 1000, closes four times around the site (turned by 90 degrees)
far_range_a/b  mountain masses of slate beds, about 460 long, foot at 0 (stands in the cloud sea)
cloud_bank_a/b loose flat banks, about 180 x 90 x 35, foot at 0, open below
Colours are meant for a white part (no tint). Normals are soft: averaged over the corner, hard only where a ledge meets a wall.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
from backdrop import nets, noise

SLATE = np.array([[46, 55, 67], [58, 68, 81], [70, 80, 94]], float)  # shadow beds, rock, pale beds
CAP = np.array([64, 80, 70], float)  # thin growth on flat ledges
HOLLOW, FLANK, BACK, HAZE = (np.array(c, float) for c in ([62, 82, 108], [110, 130, 152], [152, 166, 179], [124, 150, 164]))
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def write(folder, name, points, colors, corners, normals, faces, material="SmoothPlastic"):
    """corners: three normal numbers per face"""
    data = {"name": name, "v": points.round(2).tolist(), "c": np.clip(colors, 0, 255).round().astype(int).tolist(), "n": normals.round(3).tolist(),
            "f": [[*map(int, f), *map(int, n)] for f, n in zip(faces, corners)], "info": {"material": material}}
    (folder / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    print("MADE", name, len(faces), "triangles, size", np.ptp(points, 0).round())


# Mountains ----------------------------------------------------------------------

def beds(x, y, z, seed):
    """Number of the bed and the place in it (0 floor, 1 top). Beds are of uneven thickness, dip a little and bend slowly."""
    s = (y + noise(x / 210, z / 210, seed + 3) * 9 + x * 0.05) / 24 + 4
    s = s + 0.28 * np.sin(s * 2.1 + seed)
    return np.floor(s), s - np.floor(s)


def opened(inside, steps):
    def grow(a, n):
        for i in range(n):
            b = a.copy()
            for axis in range(3):
                for by in (1, -1):
                    b |= np.roll(a, by, axis)
            a = b
        return a

    deep = np.concatenate([inside[:, :1]] * steps + [inside], 1)  # goes on below the foot
    return grow(~grow(~deep, steps), steps + 1)[:, steps:]


def mountain(seed, peaks, cell=3.2):
    low, high = np.array([-244.0, -14.0, -104.0]), np.array([244.0, 210.0, 104.0])
    shape = ((high - low) / cell).astype(int) + 2
    x, y, z = np.meshgrid(*(low[n] + np.arange(shape[n]) * cell for n in range(3)), indexing="ij")
    bed, part = beds(x, y, z, seed)
    climb = smooth(0.8, 1.0, part)  # a bed is a wall, only its top steps back
    terrace = (y - part * 24) + climb * 24
    wx, wz = x + noise(x / 90, z / 90, seed) * 26, z + noise(x / 80, z / 80, seed + 5) * 20
    solid, rise = np.full(x.shape, -99.0), np.zeros(x.shape)
    for px, pz, tall, wide, deep, flat in peaks:
        up = np.clip((terrace * 0.8 + y * 0.2 + 14) / (tall + 14), 0, 1.3)
        grow = 1.16 - 0.6 * up ** flat + 0.35 * np.clip(0.2 - up, 0, 1)
        d = np.sqrt(((wx - px) / wide) ** 2 + ((wz - pz) / deep) ** 2)
        rise = np.where((grow - d) * min(wide, deep) > solid, y / tall, rise)
        body = np.minimum((grow - d) * min(wide, deep), tall - y + noise(x / 46, z / 46, seed + 1) * 9)
        both = np.clip(1 - np.abs(solid - body) / 16, 0, 1)  # masses grow together, no slits and fins between them
        solid = np.maximum(solid, body) + both * both * 4
    # flutes run straight down through all beds: their place depends on the height only a little
    lean = y * 0.05
    broad, fine = np.abs(noise((x + lean) / 44, z / 44, seed + 9)), np.abs(noise((x - lean) / 25, z / 25, seed + 21))
    wall = np.clip(y / 40, 0.35, 1)
    wall = wall * (1 - 0.6 * smooth(0.62, 1.0, rise))  # the crown stays whole, no battlements
    solid -= np.clip(1 - broad / 0.24, 0, 1) ** 1.3 * 13 * wall + np.clip(1 - fine / 0.4, 0, 1) * 9 * wall
    solid -= smooth(0.22, 0.0, part) * 2.6  # soft foot of a bed, under the ledge above
    solid += noise(bed * 7.3, x / 90, z / 90 + seed) * 5 - climb * 4  # some beds stand out farther
    solid = np.where(opened(solid > 0, 2), solid, np.minimum(solid, -1.5))  # no fins, needles or crumbs
    for axis in range(3):
        for end in (0, -1):
            if axis != 1 or end == -1:
                solid[tuple(end if n == axis else slice(None) for n in range(3))] = -9
    v, faces = nets(solid, low, cell)
    group = np.arange(len(v))
    while True:  # only the largest body
        least, after = group[faces].min(1), group.copy()
        for i in range(3):
            np.minimum.at(after, faces[:, i], least)
        if (after == group).all():
            break
        group = after
    return v, faces[group[faces[:, 0]] == np.bincount(group).argmax()]


def thinner(v, faces, goal):
    import bpy

    mesh = bpy.data.meshes.new("m")
    used = np.unique(faces)
    at = np.full(len(v), -1)
    at[used] = np.arange(len(used))
    mesh.from_pydata(v[used].tolist(), [], at[faces].tolist())
    ob = bpy.data.objects.new("m", mesh)
    bpy.context.scene.collection.objects.link(ob)
    relax = ob.modifiers.new("relax", "SMOOTH")
    relax.factor, relax.iterations = 0.35, 1
    less = ob.modifiers.new("less", "DECIMATE")
    less.ratio, less.use_collapse_triangulate = goal / len(faces), True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = np.array([p.co for p in done.vertices]), np.array([p.vertices for p in done.polygons])
    bpy.data.objects.remove(ob)
    return out


def far_range(folder, name, seed, peaks, goal=4400):
    v, faces = mountain(seed, peaks)
    v, faces = thinner(v, faces, goal)
    cross = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    size = np.linalg.norm(cross, axis=1)
    faces, cross, size = faces[size > 1e-2], cross[size > 1e-2], size[size > 1e-2]
    flat = cross / size[:, None]
    level = (flat[:, 1] > 0.56).astype(int)  # tops and walls are shaded apart: the only hard edges
    # ledges of a few triangles belong to the wall: they would sparkle
    up = np.arange(len(v))
    for _ in range(60):
        for i in range(3):
            np.minimum.at(up, faces[level > 0, i], up[faces[level > 0]].min(1))
    group = up[faces[:, 0]]
    area = np.bincount(group[level > 0], size[level > 0] / 2, len(v))
    level &= (area[group] > 160).astype(int)
    key = faces * 2 + level[:, None]
    total = np.zeros((len(v) * 2, 3))
    for i in range(3):
        np.add.at(total, key[:, i], cross / np.sqrt(size)[:, None])
    unit = lambda n: n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    total = unit(total)
    for _ in range(1):  # and once more with the neighbours: no single triangle may catch the light alone
        wider = total * 1.0
        for i in range(3):
            for j in (1, 2):
                np.add.at(wider, key[:, i], total[key[:, (i + j) % 3]] * 0.25)
        total = unit(wider)
    used = np.unique(key)
    at = np.full(len(total), -1)
    at[used] = np.arange(len(used))
    corner = at[key]  # a point belongs to a top or to a wall, so colours part there too
    points, normals = v[used // 2], total[used]
    x, y, z = points.T
    bed, part = beds(x, y, z, seed)
    tone = 1 + 0.8 * np.sin(bed * 2.4 + seed) * smooth(0, 0.3, part) - 0.5 * smooth(0.3, 0.0, part)
    tone -= 0.7 * np.clip(1 - np.abs(noise((x + y * 0.05) / 44, z / 44, seed + 9)) / 0.24, 0, 1)
    tone = np.clip(tone, 0, 2)[:, None]
    rock = np.where(tone < 1, SLATE[0] * (1 - tone) + SLATE[1] * tone, SLATE[1] * (2 - tone) + SLATE[2] * (tone - 1))
    green = ((used % 2) * smooth(0.72, 0.9, normals[:, 1]) * smooth(18, 34, y))[:, None] * 0.85
    colors = rock * (1 - green) + CAP * green
    mist = (0.5 * smooth(34, -4, y))[:, None]  # the foot fades into the clouds
    # a soft normal must not look away from its own triangle: dark specks
    bent, own = corner.copy(), flat[:, None]
    dot = (normals[corner] * own).sum(-1)
    away = dot < 0.15
    better = unit((normals[corner] + own * (0.25 - dot)[..., None])[away])
    bent[away] = len(normals) + np.arange(away.sum())
    write(folder, name, points, colors * (1 - mist) + HOLLOW * mist, bent, np.concatenate([normals, better]), corner)


# Clouds -------------------------------------------------------------------------

def heaps(px, pz, spots, soft):
    """Round heaps (x, z, radius, height), melted together where they meet."""
    total = np.zeros(np.shape(px))
    for x, z, r, tall in spots:
        d = ((px - x) ** 2 + (pz - z) ** 2) / (r * r)
        total += np.exp(np.where(d < 1, tall * np.clip(1 - d, 0, 1) ** 0.75, 0) / soft) - 1
    return np.log1p(total) * soft


def turned(spots):
    """The same heaps in the quarters beside this one: what crosses the border meets its own other half."""
    return [(*((x, z), (-z, x), (z, -x))[k], r, tall) for x, z, r, tall in spots for k in range(3)]


def sea_spots():
    rng = np.random.default_rng(12)
    big, small = [], []
    quarter = math.pi / 2
    for ring, (radius, wide, tall) in enumerate([(330, 40, 26), (376, 42, 42), (430, 50, 42), (505, 60, 36), (600, 74, 30), (715, 90, 23), (850, 110, 16), (985, 120, 9)]):
        count = round(radius * quarter / (wide * 1.05))
        for i in range(count):
            a = (i + rng.uniform(-0.3, 0.3) + 0.5 * (ring % 2)) / count * quarter
            r = radius + 0.3 * wide * math.sin(a * 4 * 2 + ring * 1.9) + rng.uniform(-0.16, 0.16) * wide
            strong = rng.choice([0.45, 0.75, 1.0, 1.15], p=[0.16, 0.24, 0.35, 0.25])
            s = wide * rng.uniform(0.75, 1.2)
            big.append((math.cos(a) * r, math.sin(a) * r, s, tall * strong))
            for _ in range(3 if ring < 5 else 2):  # smaller ones on its shoulders
                t, far = rng.uniform(0, math.tau), rng.uniform(0.35, 0.8) * s
                small.append((math.cos(a) * r + math.cos(t) * far, math.sin(a) * r + math.sin(t) * far, s * rng.uniform(0.3, 0.5), tall * strong * rng.uniform(0.18, 0.3)))
    return turned(big), turned(small)


def cloud_sea(folder):
    turns, rings = 71, 35
    big, small = sea_spots()
    a = np.linspace(0, math.pi / 2, turns + 1)
    r = 320 + 680 * (np.linspace(0, 1, rings + 1) ** 1.45)
    rr, aa = np.meshgrid(r, a, indexing="ij")

    def floor(x, z):  # dives under the land, rises outside so that no mountain shows its foot
        far = np.hypot(x, z)
        return -26 + 40 * smooth(430, 760, far) - 12 * smooth(350, 320, far)

    def height(x, z):
        return floor(x, z) + heaps(x, z, big, 4.0) + heaps(x, z, small, 2.0)

    x, z = np.cos(aa) * rr, np.sin(aa) * rr
    x[:, -1], z[:, 0] = 0, 0
    h = height(x, z)
    step = 5.0 + (rr - 320) / 60
    normals = np.stack([-(height(x + step, z) - height(x - step, z)) / (2 * step), np.ones_like(h), -(height(x, z + step) - height(x, z - step)) / (2 * step)], -1)
    normals /= np.linalg.norm(normals, axis=-1)[..., None]
    reach = np.interp(rr, [320, 372, 430, 505, 600, 715, 850, 1000], [50, 50, 48, 42, 35, 28, 20, 14])
    t = np.clip((h - floor(x, z)) / reach, 0, 1)[..., None]
    colors = np.where(t < 0.5, HOLLOW + (FLANK - HOLLOW) * smooth(0.02, 0.5, t), FLANK + (BACK - FLANK) * smooth(0.5, 0.95, t))
    away = (0.95 * smooth(560, 980, rr))[..., None]
    colors = colors * (1 - away) + HAZE * away
    sheet(folder, "cloud_sea", np.stack([x, h, z], -1), colors, normals)


def cloud_far(folder):
    """A quarter of the sea beyond cloud_sea, coarse: long swells in the haze that bend down at the end, so no rim shows."""
    turns, rings = 30, 15
    rng = np.random.default_rng(5)
    near, far = np.array([226, 233, 239.0]), np.array([176, 202, 214.0])  # as cloud_sea ends, then into the air
    spots = [(math.cos(k) * r, math.sin(k) * r, rng.uniform(95, 190), rng.uniform(16, 34)) for r in (1080, 1260, 1480, 1740) for k in rng.uniform(0.12, math.pi / 2 - 0.12, 5)]
    a = np.linspace(0, math.pi / 2, turns + 1)
    r = 850 + 1180 * np.linspace(0, 1, rings + 1) ** 1.15
    rr, aa = np.meshgrid(r, a, indexing="ij")

    def height(x, z):
        far, turn = np.hypot(x, z), np.arctan2(z, x)
        return -12 + 20 * smooth(850, 1060, far) + 5 * np.sin(turn * 8 + far / 90) + heaps(x, z, spots, 6.0) - 150 * smooth(1350, 2030, far) ** 2

    x, z = np.cos(aa) * rr, np.sin(aa) * rr
    x[:, -1], z[:, 0] = 0, 0
    h = height(x, z)
    normals = np.stack([-(height(x + 12, z) - height(x - 12, z)) / 24, np.ones_like(h), -(height(x, z + 12) - height(x, z - 12)) / 24], -1)
    normals /= np.linalg.norm(normals, axis=-1)[..., None]
    sheet(folder, "cloud_far", np.stack([x, h, z], -1), near + (far - near) * smooth(950, 1800, rr)[..., None], normals)


def sheet(folder, name, points, colors, normals, closed=False):
    rows, wide = points.shape[:2]
    at = lambda i, k: i * wide + (k % wide if closed else k)
    faces = []
    for i in range(rows - 1):
        for k in range(wide if closed else wide - 1):
            p, q, s, t = at(i, k), at(i, k + 1), at(i + 1, k + 1), at(i + 1, k)
            one = abs(points[i, k][1] - points[(i + 1), (k + 1) % wide][1]) < abs(points[i, (k + 1) % wide][1] - points[i + 1, k][1])
            faces += [(p, q, s), (p, s, t)] if one else [(p, q, t), (q, s, t)]  # along the back, not across
    v, faces = points.reshape(-1, 3), np.array(faces)
    cross = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    faces = faces[np.linalg.norm(cross, axis=1) > 1e-3]
    if cross[:, 1].sum() < 0:
        faces = faces[:, ::-1]
    _, first, same = np.unique(v.round(3), axis=0, return_index=True, return_inverse=True)
    faces = same.reshape(-1)[faces]
    write(folder, name, v[first], colors.reshape(-1, 3)[first], faces, normals.reshape(-1, 3)[first], faces)


def cloud_bank(folder, name, seed):
    rng = np.random.default_rng(seed)
    spots = []
    for i in range(7):  # a row of heaps, high in the middle
        x = (i - 3) / 3 * 62 + rng.uniform(-6, 6)
        s = (1 - 0.42 * abs(i - 3) / 3) * rng.uniform(0.85, 1.1)
        spots.append((x, rng.uniform(-9, 9), 40 * s, 29 * s))
    spots += [(x + rng.uniform(-24, 24), z + rng.uniform(-20, 20), rng.uniform(12, 20), rng.uniform(5, 9)) for x, z, _, _ in spots for _ in range(2)]
    body, lumps = spots[:7], spots[7:]
    turns, rings = 40, 11
    a = np.arange(turns) / turns * math.tau
    edge = 1 + 0.16 * np.sin(a * 3 + seed) + 0.1 * np.sin(a * 7 + seed * 2)
    t = np.linspace(0, 1, rings + 1)[:, None] ** 0.8
    x, z = np.cos(a) * 88 * edge * t, np.sin(a) * 42 * edge * t

    def height(x, z):
        out = np.hypot(x / (88 * np.interp(np.arctan2(z / 42, x / 88) % math.tau, np.append(a, math.tau), np.append(edge, edge[0]))), z / (42 * np.interp(np.arctan2(z / 42, x / 88) % math.tau, np.append(a, math.tau), np.append(edge, edge[0]))))
        rise = 1 - np.clip(out, 0, 1) ** 3  # runs out thin: the rim sinks into what lies below
        return (heaps(x, z, body, 4.0) + heaps(x, z, lumps, 2.0) + 5) * rise * 0.84 - 2

    h = height(x, z)
    normals = np.stack([-(height(x + 4, z) - height(x - 4, z)) / 8, np.ones_like(h), -(height(x, z + 4) - height(x, z - 4)) / 8], -1)
    normals /= np.linalg.norm(normals, axis=-1)[..., None]
    k = np.clip(h / 29, 0, 1)[..., None]
    low = HOLLOW * 0.4 + FLANK * 0.6
    colors = np.where(k < 0.5, low + (FLANK - low) * smooth(0, 0.5, k), FLANK + (BACK - FLANK) * smooth(0.5, 0.95, k))
    sheet(folder, name, np.stack([x, h, z], -1), colors, normals, closed=True)


MAKE = {
    "cloud_sea": cloud_sea,
    "cloud_far": cloud_far,
    "far_range_a": lambda f: far_range(f, "far_range_a", 2.3, [(-70, 0, 190, 78, 56, 1.3), (40, -10, 126, 100, 52, 2.0), (150, 12, 84, 62, 46, 2.6), (-172, 14, 78, 50, 42, 2.2)]),
    "far_range_b": lambda f: far_range(f, "far_range_b", 17.9, [(20, 0, 112, 120, 58, 3.4), (-122, -8, 168, 44, 40, 1.8), (132, 10, 66, 76, 48, 3.0)]),
    "cloud_bank_a": lambda f: cloud_bank(f, "cloud_bank_a", 3),
    "cloud_bank_b": lambda f: cloud_bank(f, "cloud_bank_b", 8),
}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    for name in args[1:] or MAKE:
        MAKE[name](Path(args[0]))
