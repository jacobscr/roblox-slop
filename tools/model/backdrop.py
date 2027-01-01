"""Far scenery around a site, written straight as mesh JSON (no Blender needed).

  python tools/model/backdrop.py OUT_DIR

cloud_sea      a quarter of a sea of cloud, radius 320 to 1000, tiles four times around the site (turned by 90 degrees)
far_range_a/b  mountain masses of layered slate, about 460 long, foot at 0 (stands in the cloud sea)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

rng = np.random.default_rng(5)
TABLE = rng.permutation(256)
GRADS = rng.normal(size=(256, 3))
GRADS /= np.linalg.norm(GRADS, axis=1)[:, None]


def noise(x, y, z=0.0, wrap=None):
    """Gradient noise, about -1..1. `wrap` repeats x after that many cells."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    i, j, k = np.floor(x).astype(int), np.floor(y).astype(int), np.floor(z).astype(int)
    a, b, c = x - i, y - j, z - k
    s, t, u = (v * v * v * (v * (v * 6 - 15) + 10) for v in (a, b, c))
    total = 0
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1):
                ii = (i + di) % wrap if wrap else i + di
                g = GRADS[TABLE[(TABLE[(TABLE[ii % 256] + j + dj) % 256] + k + dk) % 256]]
                dot = g[..., 0] * (a - di) + g[..., 1] * (b - dj) + g[..., 2] * (c - dk)
                total = total + dot * (s if di else 1 - s) * (t if dj else 1 - t) * (u if dk else 1 - u)
    return total * 1.6


def write(folder, name, points, colors, material, tile=40, rim=0):
    """points, colors: rows x columns x 3"""
    rows, wide = points.shape[:2]
    v, c = points.reshape(-1, 3), colors.reshape(-1, 3)
    faces = []
    for r in range(rows - 1):
        for k in range(wide - 1):
            p, q, s, t = r * wide + k, r * wide + k + 1, (r + 1) * wide + k + 1, (r + 1) * wide + k
            faces += [(p, q, s), (p, s, t)] if (r + k) % 2 else [(p, q, t), (q, s, t)]
    faces = np.array(faces)
    cross = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    keep = np.linalg.norm(cross, axis=1) > 1e-3
    faces, cross = faces[keep], cross[keep]
    if cross[:, 1].sum() < 0:
        faces, cross = faces[:, [0, 2, 1]], -cross
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, faces[:, i], cross)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
    if rim:  # extra columns were only there for the shading
        column = np.arange(len(v)) % wide
        inner = (column >= rim) & (column < wide - rim)
        faces = faces[inner[faces].all(1)]
        v, c, n, faces = v[inner], c[inner], n[inner], (np.cumsum(inner) - 1)[faces]
    data = {"name": name, "v": v.round(2).tolist(), "c": np.clip(c, 0, 255).round().astype(int).tolist(), "n": n.round(3).tolist(),
            "f": [[*map(int, f), *map(int, f)] for f in faces], "info": {"material": material, "tile": tile}}
    (folder / f"{name}.json").write_text(json.dumps(data))
    print(name, len(faces), "triangles", "size", (v.max(0) - v.min(0)).round())


def cloud_sea(folder):
    turns, rings = 84, 42
    a = np.arange(-1, turns + 2) * (math.pi / 2 / turns)
    r = 320 * (1000 / 320) ** np.linspace(0, 1, rings + 1)
    rr, aa = np.meshgrid(r, a, indexing="ij")
    along = aa / (math.pi / 2)  # 0..1, all noise repeats there
    deep = np.log(rr / 320) * 3.2
    # round heaps: folded noise, big ones carry small ones
    big = 1 - np.abs(noise(along * 5, deep * 1.0, 1.3, 5)) * 1.7
    middle = 1 - np.abs(noise(along * 12, deep * 2.4, 4.1, 12)) * 1.9
    small = 1 - np.abs(noise(along * 27, deep * 5.2, 8.7, 27)) * 1.9
    broad = noise(along * 2, deep * 0.5, 11.0, 2)
    grow = rr / 320
    high = (big * 15 + middle * 7 * np.clip(big + 0.3, 0, 1.2) + small * 2.6) * (0.75 + 0.35 * grow) + broad * 16 * grow
    high -= 26 * np.clip((360 - rr) / 40, 0, 1)  # dives under the land
    points = np.stack([np.cos(aa) * rr, high, np.sin(aa) * rr], -1)
    t = np.clip((high - np.percentile(high, 8)) / (np.percentile(high, 92) - np.percentile(high, 8)), 0, 1)[..., None]
    colors = np.array([150, 164, 178]) * (1 - t) + np.array([232, 231, 226]) * t
    write(folder, "cloud_sea", points, colors, "SmoothPlastic", rim=1)


def nets(solid, low, cell):
    """Surface of a density grid (solid > 0) as one vertex per border cell (surface nets)."""
    inside = solid > 0
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    nx, ny, nz = (n - 1 for n in solid.shape)
    part = lambda grid, c: grid[c[0]:c[0] + nx, c[1]:c[1] + ny, c[2]:c[2] + nz]
    total = sum(part(inside, c).astype(int) for c in corners)
    border = (total > 0) & (total < 8)
    place, weight = np.zeros((nx, ny, nz, 3)), np.zeros((nx, ny, nz))
    for a in corners:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(1 if n == axis else a[n] for n in range(3))
            p, q = part(solid, a), part(solid, b)
            cross = (p > 0) != (q > 0)
            t = np.where(cross, p / np.where(cross, p - q, 1), 0)
            at = np.stack([np.full_like(t, a[n]) + (t if n == axis else 0) for n in range(3)], -1)
            place += at * cross[..., None]
            weight += cross
    index = np.full((nx, ny, nz), -1)
    index[border] = np.arange(border.sum())
    where = np.argwhere(border)
    v = (where + place[border] / weight[border][:, None]) * cell + low
    faces = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        step = np.eye(3, dtype=int)
        one, two = inside[:nx, :ny, :nz], np.roll(inside, -1, axis)[:nx, :ny, :nz]
        for at in np.argwhere(one != two):
            if at[u] == 0 or at[w] == 0:
                continue
            quad = [index[tuple(at - du * step[u] - dw * step[w])] for du, dw in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if min(quad) < 0:
                continue
            if not one[tuple(at)]:
                quad.reverse()
            faces += [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
    return v, np.array(faces)


def far_range(folder, name, seed, peaks, cell=10):
    """Mountain mass of hard and soft layers: hard ones stand out as ledges, gullies cut through, scree at the foot."""
    low, high = np.array([-240.0, -14.0, -100.0]), np.array([240.0, 205.0, 100.0])
    shape = ((high - low) / cell).astype(int) + 2
    x, y, z = np.meshgrid(*(low[n] + np.arange(shape[n]) * cell for n in range(3)), indexing="ij")
    bend = noise(x / 170, z / 170, seed + 3) * 16 + x * 0.06
    layer = (y + bend) / 27
    frac = layer - np.floor(layer)
    hard = np.where(frac < 0.62, 1.0, -1.0) * np.minimum(1, np.minimum(np.abs(frac - 0.62), np.minimum(frac, 1 - frac)) * 9)
    solid = np.full(x.shape, -99.0)
    wx, wz = x + noise(x / 75, z / 75, seed) * 24, z + noise(x / 64, z / 64, seed + 5) * 20
    for px, pz, tall, wide, deep, flat in peaks:
        up = np.clip((y + 14) / (tall + 14), 0, 1.3)
        grow = 1.16 - 0.6 * up ** flat + 0.35 * np.clip(0.2 - up, 0, 1)  # wide at the foot, steep above
        d = np.sqrt(((wx - px) / wide) ** 2 + ((wz - pz) / deep) ** 2)
        body = (grow - d) * min(wide, deep)
        solid = np.maximum(solid, np.minimum(body, (tall - y) + noise(x / 40, z / 40, seed + 1) * 14))
    gully = np.abs(noise(x / 34, z / 34 + y / 400, seed + 9))
    solid -= np.clip(0.2 - gully, 0, 1) * 62 * np.clip(y / 50, 0.2, 1)
    solid += hard * 5.5 + noise(x / 22, y / 15, z / 22 + seed) * 8
    for axis in range(3):  # closed on all sides except below
        for end in (0, -1):
            if axis != 1 or end == -1:
                solid[tuple(end if n == axis else slice(None) for n in range(3))] = -9
    v, faces = nets(solid, low, cell)
    group = np.arange(len(v))  # only the largest body, no crumbs in the air
    while True:
        least = group[faces].min(1)
        after = group.copy()
        for i in range(3):
            np.minimum.at(after, faces[:, i], least)
        if (after == group).all():
            break
        group = after
    faces = faces[group[faces[:, 0]] == np.bincount(group).argmax()]
    cross = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    size = np.linalg.norm(cross, axis=1)
    faces, flat = faces[size > 1e-3], (cross / np.maximum(size, 1e-6)[:, None])[size > 1e-3]
    # Flat faces with a corner of their own each: edges stay hard from far away.
    points = v[faces].reshape(-1, 3)
    soft = np.zeros_like(v)
    for i in range(3):
        np.add.at(soft, faces[:, i], flat)
    soft /= np.maximum(np.linalg.norm(soft, axis=1), 1e-6)[:, None]
    normals = soft[faces].reshape(-1, 3) * 0.35 + np.repeat(flat, 3, 0) * 0.65
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    up = np.clip((np.repeat(flat[:, 1], 3) - 0.62) / 0.2, 0, 1)[:, None]
    px, py, pz = points.T
    band = (0.5 + 0.5 * np.sin((py + noise(px / 170, pz / 170, seed + 3) * 16 + px * 0.06) / 27 * 2 * math.pi * 2))[:, None]
    shade = (0.86 + 0.14 * np.clip(py / 90, 0, 1))[:, None]
    rock = (np.array([124, 117, 108]) * band + np.array([88, 85, 84]) * (1 - band)) * shade
    green = np.array([92, 104, 62]) + noise(px / 40, pz / 40, seed + 8)[:, None] * np.array([34, 16, 8])
    colors = rock * (1 - up) + green * up
    count = len(faces)
    data = {"name": name, "v": points.round(2).tolist(), "c": np.clip(colors, 0, 255).round().astype(int).tolist(), "n": normals.round(3).tolist(),
            "f": [[3 * n, 3 * n + 1, 3 * n + 2] * 2 for n in range(count)], "info": {"material": "Basalt", "tile": 46}}
    (folder / f"{name}.json").write_text(json.dumps(data))
    print(name, count, "triangles", "size", (points.max(0) - points.min(0)).round())


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    cloud_sea(folder)
    far_range(folder, "far_range_a", 2.3, [(-70, 0, 190, 78, 56, 1.3), (40, -10, 126, 100, 52, 2.0), (150, 12, 84, 62, 46, 2.6), (-172, 14, 78, 50, 42, 2.2)])
    far_range(folder, "far_range_b", 17.9, [(20, 0, 112, 120, 58, 3.4), (-122, -8, 168, 44, 40, 1.8), (132, 10, 66, 76, 48, 3.0)])


if __name__ == "__main__":
    main()
