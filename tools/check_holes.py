"""Holes in the rock: places a player falls into and cannot leave, and gaps between rock models and the ground. No Studio needed.

  python tools/check_holes.py [--near X,Z,R] [--all]      reads the last `placement.py export`; exit code 1 when something is found
  python tools/check_holes.py --repair OUT.json           also writes boxes of terrain that close them; those that would stand on a way, in a lift or in
                                                         a doorway are left out and named
  python tools/check_holes.py --boxes LIST.json           the same with a planned repair: [{"at": [x, y, z], "size": [x, y, z], "yaw": degrees}] is taken as rock

Everything solid becomes one grid (1 stud wide, half a stud high): terrain with its caves, and the invisible boxes of the models. A figure of 2 x 2 x 5 studs
is set on every floor at every level. It may step up 2 studs, jump up 7 and fall as far as it likes. From the ways it goes wherever it can; where it finds
no way back is a POCKET. The second grid also holds what one sees of the models: a slit of 1 to 6 studs that goes down 3 or more next to a floor, with a model on
one side and something else on the other, is a GAP. docs/STIL.md, "Keine Löcher im Fels"."""
import json
import math
import pickle
import re
import sys
from collections import Counter

import numpy as np

from placement import BOTTOM, CACHE, HALF, MESH_OF, ROOT, TOP, Ground, door_space, load, ways

UP = 0.5  # height of a cell
N, LAYERS = 2 * HALF, int((TOP - BOTTOM) / UP)
TALL, STEP, JUMP = 10, 4, 14  # cells: figure, step, jump
EDGE = 292  # the invisible border of the map
ROCK = re.compile(r"^(cliff|boulder|outcrop|slab|rubble|grotto|cave|sinter|rim_rocks|rock_|shore_ledge|far_stone|cairn|drystone|mycel_wall|spore_gate|root_gate)")
NOT_ROCK = re.compile(r"^(water|cloud|far_|ways|fern|grass|ground_|glow|flower|reeds|lily|bush|Ring|shore$|pinwheel|weather|mycel_cluster|water_plant|trap|laundry)")


def terrain(ground):
    """solid and water, [x, height, z]"""
    def along(size, cell, count):
        q = (np.arange(count) + 0.5) * cell / 4 - 0.5
        i = np.clip(np.floor(q).astype(int), 0, size - 2)
        return i, np.clip(q - i, 0, 1).astype(np.float32)

    def finer(grid):
        g = grid.astype(np.float32)
        i, f = along(g.shape[1], UP, LAYERS)
        g = g[:, i] * (1 - f)[None, :, None] + g[:, i + 1] * f[None, :, None]
        i, f = along(g.shape[2], 1, N)
        g = g[:, :, i] * (1 - f) + g[:, :, i + 1] * f
        i, f = along(g.shape[0], 1, N)
        return i, f, g

    i, f, g = finer(ground.solid)
    solid = np.empty((N, LAYERS, N), bool)
    for x in range(N):
        solid[x] = g[i[x]] * (1 - f[x]) + g[i[x] + 1] * f[x] > ground.ISO
    i, f, g = finer(ground.water)
    water = np.empty((N, LAYERS, N), bool)
    for x in range(N):
        water[x] = g[i[x]] * (1 - f[x]) + g[i[x] + 1] * f[x] > 0.3
    # the measured surface is finer than the voxels
    x = np.arange(N) - HALF + 0.5
    top = ground.top(*(a.ravel() for a in np.meshgrid(x, x, indexing="ij"))).reshape(N, N)
    middle = BOTTOM + (np.arange(LAYERS) + 0.5) * UP
    for n in range(N):
        above = middle[:, None] > top[n][None]
        solid[n] &= ~above
        solid[n] |= ~above & (middle[:, None] > top[n][None] - 1.5)
    return solid, water & ~solid


def fill_box(solid, size, at, turn, least=0.5):
    half = np.maximum(np.asarray(size, float) / 2, [least, UP / 2, least])
    reach = np.abs(turn) @ half
    low = np.array([at[0] - reach[0] + HALF, (at[1] - reach[1] - BOTTOM) / UP, at[2] - reach[2] + HALF])
    high = np.array([at[0] + reach[0] + HALF, (at[1] + reach[1] - BOTTOM) / UP, at[2] + reach[2] + HALF])
    low, high = np.maximum(np.floor(low), 0).astype(int), np.minimum(np.ceil(high), solid.shape).astype(int)
    if (high <= low).any():
        return
    grid = np.stack(np.meshgrid(*(np.arange(a, b) for a, b in zip(low, high)), indexing="ij"), -1)
    p = np.stack([grid[..., 0] - HALF + 0.5, BOTTOM + (grid[..., 1] + 0.5) * UP, grid[..., 2] - HALF + 0.5], -1) - at
    inside = (np.abs(p @ turn) <= half).all(-1)
    solid[low[0]:high[0], low[1]:high[1], low[2]:high[2]] |= inside


def fits(solid):
    """Where the figure is free with its feet in that layer; node n stands between the cells n and n + 1."""
    free = ~solid
    free = free[:-1] & free[1:]
    free = free[:, :, :-1] & free[:, :, 1:]
    out = free.copy()
    for k in range(1, TALL):
        out[:, :-k] &= free[:, k:]
    out[:, -TALL:] = False
    return out


class Walk:
    def __init__(self, solid):
        self.clear = clear = fits(solid)
        stand = clear.copy()
        stand[:, 1:] &= ~clear[:, :-1]
        stand[:, 0] = False
        # where one lands that falls from there
        land = np.full(clear.shape, -1, np.int16)
        for k in range(1, LAYERS):
            land[:, k] = np.where(stand[:, k], k, np.where(clear[:, k], land[:, k - 1], -1))
        self.land = land
        self.at = np.argwhere(stand).astype(np.int32)  # x, layer, z
        self.index = np.full(clear.shape, -1, np.int32)
        self.index[tuple(self.at.T)] = np.arange(len(self.at))
        self.edges()

    def rest(self):
        """Level enough to come to a stand after a jump."""
        x, k, z = self.at.T
        ok = np.zeros(len(x), bool)
        for dx in (-1, 1):
            for dz in (-1, 1):
                good = np.ones(len(x), bool)
                for a, b in ((dx, 0), (0, dz), (dx, dz)):
                    i, j = np.clip(x + a, 0, N - 2), np.clip(z + b, 0, N - 2)
                    g = self.land[i, np.minimum(k + 4, LAYERS - 1), j]
                    good &= (g >= 0) & (np.abs(g - k) <= 4)
                ok |= good
        return ok

    def level(self):
        """A floor one walks about on, not a hold in a steep wall."""
        x, k, z = self.at.T
        count = np.zeros(len(x), int)
        for a in range(-2, 3):
            for b in range(-2, 3):
                i, j = np.clip(x + a, 0, N - 2), np.clip(z + b, 0, N - 2)
                g = self.land[i, np.minimum(k + 3, LAYERS - 1), j]
                count += (g >= 0) & (np.abs(g - k) <= 3)
        return count >= 13

    def edges(self):
        x, k, z = self.at.T
        rest = self.rest()
        high = np.zeros(len(x), np.int16)  # how far up one can jump here
        going = np.ones(len(x), bool)
        for up in range(1, JUMP + 1):
            going &= self.clear[x, np.minimum(k + up, LAYERS - 1), z]
            high[going] = up
        pairs = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (3, 0), (-3, 0), (0, 3), (0, -3)):
            far = max(abs(dx), abs(dz))
            i, j = x + dx, z + dz
            inside = (i >= 0) & (i < N - 1) & (j >= 0) & (j < N - 1)
            last = np.full(len(x), -9, np.int32)
            for up in (0, 2, 4, 6, 8, 10, 12, 14):
                ok = np.flatnonzero(inside & (high >= up) & (k + up < LAYERS))
                level = k[ok] + up
                good = self.clear[i[ok], level, j[ok]]
                for part in range(1, far):
                    good &= self.clear[x[ok] + dx // far * part, level, z[ok] + dz // far * part]
                ok, level = ok[good], level[good]
                ground = self.land[i[ok], level, j[ok]].astype(np.int32)
                good = (ground >= 0) & (ground != last[ok])
                ok, ground = ok[good], ground[good]
                last[ok] = ground
                to = self.index[i[ok], ground, j[ok]]
                good = (ground - k[ok] <= STEP) | rest[to]
                pairs.append(np.stack([ok[good], to[good]], 1))
        self.pairs = np.concatenate(pairs).astype(np.int32)

    def spread(self, seeds, back=False):
        a, b = (1, 0) if back else (0, 1)
        order = np.argsort(self.pairs[:, a], kind="stable")
        source, target = self.pairs[order, a], self.pairs[order, b]
        start = np.searchsorted(source, np.arange(len(self.at) + 1))
        seen = np.zeros(len(self.at), bool)
        seen[seeds] = True
        front = np.unique(seeds)
        while len(front):
            count = start[front + 1] - start[front]
            at = np.repeat(start[front] - np.concatenate([[0], np.cumsum(count)[:-1]]), count) + np.arange(count.sum())
            new = target[at]
            new = np.unique(new[~seen[new]])
            seen[new] = True
            front = new
        return seen

    def near(self, points, reach=2, height=6):
        """The floors next to some points."""
        out = []
        p = np.asarray(points, float)
        for dx in range(-reach, reach + 1):
            for dz in range(-reach, reach + 1):
                i, j = np.floor(p[:, 0]).astype(int) + HALF + dx, np.floor(p[:, 2]).astype(int) + HALF + dz
                k = ((p[:, 1] - BOTTOM) / UP).astype(int) + 3
                ok = (i >= 0) & (i < N - 1) & (j >= 0) & (j < N - 1) & (k > 0) & (k < LAYERS)
                g = self.land[i[ok], k[ok], j[ok]]
                good = (g >= 0) & (np.abs(g - k[ok]) < height)
                out.append(self.index[i[ok][good], g[good], j[ok][good]])
        return np.unique(np.concatenate(out))

    def place(self, n):
        return self.at[n] * [1, UP, 1] + [1 - HALF, BOTTOM, 1 - HALF]


def groups(cells, reach=(2, 3, 2)):
    """Connected heaps of integer cells."""
    where = {tuple(c): n for n, c in enumerate(cells.tolist())}
    left, out = set(range(len(cells))), []
    around = [(a, b, c) for a in range(-reach[0], reach[0] + 1) for b in range(-reach[1], reach[1] + 1) for c in range(-reach[2], reach[2] + 1)]
    while left:
        heap, todo = [], [left.pop()]
        while todo:
            n = todo.pop()
            heap.append(n)
            x, y, z = cells[n].tolist()
            for a, b, c in around:
                m = where.get((x + a, y + b, z + c))
                if m is not None and m in left:
                    left.discard(m)
                    todo.append(m)
        out.append(np.array(heap))
    return sorted(out, key=len, reverse=True)


def surface(v, faces, kind, grid, spacing=0.4):
    """Marks the cells that the faces of a mesh go through."""
    a, b, c = v[faces[:, 0]], v[faces[:, 1]], v[faces[:, 2]]
    long = np.sqrt(np.maximum(((b - a) ** 2).sum(1), np.maximum(((c - a) ** 2).sum(1), ((c - b) ** 2).sum(1))))
    parts = np.maximum(np.ceil(long / spacing), 1).astype(int)
    for n in np.unique(parts):
        pick = parts == n
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        ok = i + j <= n
        r, s = (i[ok] / n)[:, None, None], (j[ok] / n)[:, None, None]
        p = (a[pick] + r * (b[pick] - a[pick]) + s * (c[pick] - a[pick])).reshape(-1, 3)
        q = np.floor((p - [-HALF, BOTTOM, -HALF]) / [1, UP, 1]).astype(int)
        q = q[((q >= 0) & (q < grid.shape)).all(1)]
        grid[q[:, 0], q[:, 1], q[:, 2]] = kind


def narrow(air, layers, wide=6):
    """Air in which no disc of `wide` studs fits, seen from above, layer by layer."""
    r = wide / 2
    middle = (wide - 1) / 2
    disc = [(a, b) for a in range(wide) for b in range(wide) if math.hypot(a - middle, b - middle) <= r]
    out = np.zeros_like(air)
    big = np.pad(np.zeros((N, N), bool), wide)
    for k in np.flatnonzero(layers):
        layer = air[:, k]
        if not layer.any():
            continue
        big[:] = True
        big[wide:-wide, wide:-wide] = layer
        fit = np.ones_like(big)
        for a, b in disc:
            fit &= np.roll(big, (-a, -b), (0, 1))
        cover = np.zeros_like(big)
        for a, b in disc:
            cover |= np.roll(fit, (a, b), (0, 1))
        out[:, k] = layer & ~cover[wide:-wide, wide:-wide]
    return out



def models(solid, skip=()):
    """Draws every placed mesh into a grid of numbers, and those that are solid themselves into `solid`. -> grid, names"""
    shapes = pickle.loads((CACHE / "shapes.pkl").read_bytes())
    seen, names = np.zeros(solid.shape, np.int16), ["ground"]
    lines = [line.split(";") for line in (CACHE / "units.txt").read_text(encoding="utf-8").splitlines()]
    hard = {(path, frame) for kind, mesh, path, _, frame, _, _ in lines if kind == "box" and mesh == "Mesh"}
    for kind, mesh, path, size, frame, _, uri in lines:
        number = re.search(r"\d+", uri)
        mesh = MESH_OF.get(number.group() if number else "", mesh)
        if kind != "mesh" or mesh not in shapes or NOT_ROCK.search(mesh) or mesh.endswith(("_leaves", "_water", "_glow")):
            continue
        size, f = np.array(list(map(float, size.split(",")))), np.array(list(map(float, frame.split(","))))
        v, faces = shapes[mesh]
        low, high = v.min(0), v.max(0)
        world = ((v - (low + high) / 2) * (size / np.maximum(high - low, 1e-3))) @ f[3:].reshape(3, 3).T + f[:3]
        names.append(f"{mesh} ({f[0]:.0f}, {f[1]:.0f}, {f[2]:.0f})")
        surface(world, faces, len(names) - 1, seen)
        if (path, frame) in hard:
            surface(world, faces, True, solid)
    return seen, names


def outside(air):
    """Air that hangs together with the sky. The rest is the inside of closed models."""
    out = np.logical_and.accumulate(air[:, ::-1], axis=1)[:, ::-1]
    flat, seen, rest = air.ravel(), out.ravel(), air & ~out
    steps = (1, -1, N, -N, N * LAYERS, -N * LAYERS)
    edge = np.zeros_like(air)
    edge[:, :-1] |= out[:, 1:]
    edge[1:] |= out[:-1]
    edge[:-1] |= out[1:]
    edge[:, :, 1:] |= out[:, :, :-1]
    edge[:, :, :-1] |= out[:, :, 1:]
    front = np.flatnonzero(edge & rest)
    del edge, rest
    while len(front):
        seen[front] = True
        new = np.concatenate([front + step for step in steps])
        new = new[(new >= 0) & (new < len(flat))]
        front = np.unique(new[flat[new] & ~seen[new]])
    return seen.reshape(air.shape)


def pits(walk, air, layers, reached, deep=6):
    """Columns (x, bottom, z, rim) of narrow air that begin under a level floor somebody stands on and go down at least `deep` cells."""
    tight = narrow(air, layers)
    run = np.zeros(air.shape, np.int16)
    for k in range(LAYERS - 2, -1, -1):
        run[:, k] = np.where(tight[:, k], run[:, k + 1] + 1, 0)
    bottom = (run >= deep)
    bottom[:, 1:] &= ~air[:, :-1]
    x, k, z = np.nonzero(bottom)
    rim = np.full(len(x), -1)
    stands = np.zeros(walk.clear.shape, bool)
    stands[tuple(walk.at[reached & walk.level()].T)] = True
    for dx in range(-3, 3):
        for dz in range(-3, 3):
            i, j = x + dx, z + dz  # node between the cells i and i + 1
            ok = (i >= 0) & (i < N - 1) & (j >= 0) & (j < N - 1)
            for up in range(deep, 80):
                level = k + up
                n = np.flatnonzero(ok & (up <= run[x, k, z] + 1) & (level + 4 < LAYERS))
                n = n[stands[i[n], level[n], j[n]]]
                for t in np.linspace(0, 1, 9):  # nothing between the one who stands there and the slit
                    n = n[air[np.round(x[n] + t * dx).astype(int), level[n] + 2, np.round(z[n] + t * dz).astype(int)]]
                rim[n] = np.maximum(rim[n], level[n])
    found = rim > 0
    return np.stack([x, k, z, rim], 1)[found], tight


def leads_out(air, tight, heap):
    """One walks out of the slit without a jump: a path, no hole."""
    seen, todo = set(), [(x, k, z) for x, k, z, _ in heap.tolist()]
    inside = {(x, z) for x, _, z, _ in heap.tolist()}
    lowest = min(todo, key=lambda c: c[1])
    todo = [lowest]
    while todo and len(seen) < 4000:
        x, k, z = todo.pop()
        if (x, k, z) in seen:
            continue
        seen.add((x, k, z))
        if (x, z) not in inside and not tight[x, k + 2, z]:
            return True
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            i, j = x + dx, z + dz
            if not (0 <= i < N and 0 <= j < N):
                continue
            level = next((k + up for up in range(0, STEP + 1) if k + up + 4 < LAYERS and air[i, k + up : k + up + 4, j].all()), None)
            if level is None:
                continue
            while level > 0 and air[i, level - 1, j]:
                level -= 1
            todo.append((i, level, j))
    return False


def border(heap, air, seen, names):
    """What stands around the slit, half way up: share of the looks in eight directions."""
    out = Counter()
    for x, k, z, rim in heap.tolist():
        for part in (0.3, 0.6, 0.9):
            level = int(k + (rim - k) * part)
            for a in range(8):
                dx, dz = round(math.cos(a * math.pi / 4)), round(math.sin(a * math.pi / 4))
                for far in range(1, 8):
                    i, j = x + dx * far, z + dz * far
                    if not (0 <= i < N and 0 <= j < N):
                        break
                    if not air[i, level, j]:
                        out[names[seen[i, level, j]]] += 1
                        break
                else:
                    out["open"] += 1
    total = sum(out.values())
    return [(name, n / total) for name, n in out.most_common(5) if n / total > 0.04]


def boxes_for(cells):
    """Upright boxes of rock that fill a slit: along its length, split where its edge climbs or where it bends."""
    flat = np.unique(cells[:, [0, 2]], axis=0) + 0.5 - HALF
    middle = flat.mean(0)
    values, axes = np.linalg.eigh((flat - middle).T @ (flat - middle) + np.eye(2) * 1e-6)
    along = axes[:, 1]
    q = (flat - middle) @ np.stack([along, [-along[1], along[0]]], 1)
    low, high = q.min(0) - 0.5, q.max(0) + 0.5
    rims = np.array([cells[(cells[:, 0] + 0.5 - HALF == x) & (cells[:, 2] + 0.5 - HALF == z), 3].max() for x, z in flat])
    share = len(flat) / max(np.prod(high - low), 1)
    if high[0] - low[0] > 4 and (np.ptp(rims) * UP > 2.5 or share < 0.55):
        t = (cells[:, [0, 2]] + 0.5 - HALF - middle) @ along
        cut = (t.min() + t.max()) / 2
        if (t <= cut).any() and (t > cut).any():
            return boxes_for(cells[t <= cut]) + boxes_for(cells[t > cut])
    wide = np.maximum(high - low + [0.5, 1.5], 2.5)
    at = middle + np.stack([along, [-along[1], along[0]]], 1) @ ((low + high) / 2)
    top, foot = np.percentile(rims, 30) * UP + BOTTOM - 0.25, cells[:, 1].min() * UP + BOTTOM - 1.5
    yaw = math.degrees(math.atan2(-along[1], along[0]))
    return [{"at": [round(float(at[0]), 1), round(float(top + foot) / 2, 2), round(float(at[1]), 1)], "size": [round(float(wide[0]), 1), round(float(top - foot), 1), round(float(wide[1]), 1)], "yaw": round((yaw + 90) % 180 - 90, 1)}]


def in_the_way(box, lines, lifts, doors):
    """What has to stay free and would not: ways, lifts, doorways."""
    a = math.radians(box["yaw"])
    half, at = np.array(box["size"]) / 2, np.array(box["at"])
    reach = np.hypot(half[0], half[2])

    def inside(p, margin, below=0.0, above=7.0):
        d = p - at
        d = d[(np.abs(d[:, 0]) < reach + margin) & (np.abs(d[:, 2]) < reach + margin)]
        u, w = d[:, 0] * math.cos(a) - d[:, 2] * math.sin(a), d[:, 0] * math.sin(a) + d[:, 2] * math.cos(a)
        return bool(((np.abs(u) < half[0] + margin) & (np.abs(w) < half[2] + margin) & (d[:, 1] - below < half[1]) & (d[:, 1] + above > -half[1]) & (half[1] > d[:, 1] + 0.5)).any())

    for kind, wide, p in lines:
        if inside(p, wide):
            return kind + " way"
    for name, p in lifts:
        if inside(p, 4.0):
            return name
    for name, p in doors:
        if inside(p, 0.0, above=0.0):
            return name
    return None


def world_box(cells, top):
    low = cells[:, [0, 1, 2]].min(0) * [1, UP, 1] + [-HALF, BOTTOM, -HALF]
    high = cells[:, [0, 1, 2]].max(0) * [1, UP, 1] + [1 - HALF, BOTTOM, 1 - HALF]
    high[1] = top * UP + BOTTOM
    return low, high


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    flags = dict(zip(sys.argv[1:], sys.argv[2:] + [""]))
    ground = Ground()
    solid, water = terrain(ground)
    for extra in json.loads(open(flags["--boxes"], encoding="utf-8").read()) if "--boxes" in flags else ():
        a = math.radians(extra.get("yaw", 0))
        turn = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        fill_box(solid, extra["size"], np.array(extra["at"], float), turn)
        water &= ~solid
    units, boxes = load()
    seen, names = models(solid)
    for name, _, size, at, turn in boxes:
        if name not in ("Mesh", "Hitbox", "Spawn"):
            fill_box(solid, size, at, turn)
    full = solid | water  # one swims: the surface carries
    walk = Walk(full)
    points = np.concatenate([p for _, _, p in ways()])
    start = walk.near(points)
    reached, back = walk.spread(start), walk.spread(start, back=True)
    print(f"{len(walk.at)} places to stand on, {reached.sum()} of them reached from the ways")
    near = list(map(float, flags["--near"].split(","))) if "--near" in flags else None
    marks = [(m[0] + " " + m[1], np.array(list(map(float, m[2].split(","))))) for m in (line.split(";") for line in (CACHE / "marks.txt").read_text(encoding="utf-8").splitlines())]
    plan = (ROOT / "world" / "Meadow3Plan.luau").read_text(encoding="utf-8")
    lifts = []
    for name, *numbers in re.findall(r'id = "(BL-\d+)", from = v3\(([^,]+),([^,]+),([^)]+)\), to = v3\(([^,]+),([^,]+),([^)]+)\)', plan):
        a, b = np.array(list(map(float, numbers[:3]))), np.array(list(map(float, numbers[3:])))
        up = np.linspace(a, [a[0], max(a[1], b[1]) + 5, a[2]], 30)
        lifts.append(("lift " + name, np.concatenate([up, np.linspace(up[-1], b + [0, 1, 0], 15)])))
        marks.append(("top of " + name, b))
    doors = [(f"{way} of {u.name}", p) for u in units for way, p in door_space(u).items()]
    lines, rows, planned = ways(), [], []

    def repair(cells):
        if "--repair" not in flags:
            return ""
        out = []
        for box in boxes_for(cells):
            what = in_the_way(box, lines, lifts, [d for d in doors if np.linalg.norm(d[1][0] - box["at"]) < 40])
            if what:
                out.append("NOT FILLED, " + what)
            else:
                planned.append(box)
                out.append(" ".join(f"{k} {box[k]}" for k in ("at", "size", "yaw")))
        return "  | fill " + "; ".join(out)

    def add(kind, cells, top, words):
        low, high = world_box(cells, top)
        middle = (low + high) / 2
        if max(abs(low[0]), abs(high[0]), abs(low[2]), abs(high[2])) > EDGE or near and math.hypot(middle[0] - near[0], middle[2] - near[1]) > near[2]:
            return
        way = np.linalg.norm(points - [middle[0], high[1], middle[2]], axis=1).min()
        mark = min(marks, key=lambda m: np.linalg.norm(m[1] - middle))
        far = np.linalg.norm(mark[1] - middle)
        words += repair(cells if cells.shape[1] == 4 else np.column_stack([cells, np.full(len(cells), top)]))
        rows.append((way, f"{kind:7} x {low[0]:.0f}..{high[0]:.0f}  z {low[2]:.0f}..{high[2]:.0f}  y {low[1]:.1f}..{high[1]:.1f}  {len(np.unique(cells[:, [0, 2]], axis=0)):3} studs2  way {way:.0f}" + (f", {mark[0]} {far:.0f}" if far < 25 else "") + "  " + words))

    lost = np.flatnonzero(reached & ~back)
    for heap in groups(walk.at[lost], (1, 4, 1)) if len(lost) else ():
        cells = walk.at[lost][heap]
        add("POCKET", cells, cells[:, 1].max() + JUMP, "no way out")
    air = outside(~(full | (seen > 0)))
    some, ponds = air.any((0, 2)), water.any((0, 2))
    ponds |= np.roll(ponds, -20) | np.roll(ponds, 20)
    for wet in (False, True):  # the second time without the water, for pits under what one wades through
        if wet:
            walk = Walk(solid)
            reached = walk.spread(walk.near(points))
            air |= water & (seen == 0)
        found, tight = pits(walk, air, ponds if wet else some, reached)
        if wet:
            depth = np.zeros(len(found), int)
            for up in range(1, 30):
                depth += water[found[:, 0], np.minimum(found[:, 3] + up, LAYERS - 1), found[:, 2]]
            inside = np.array([water[x, k:rim + 4, z].any() for x, k, z, rim in found.tolist()], bool)
            found = found[(depth <= 10) & inside]
        for heap in groups(found[:, :3], (1, 4, 1)):
            cells = found[heap]
            around = border(cells, air, seen, names)
            model = sum(share for name, share in around if ROCK.search(name))
            free = sum(share for name, share in around if name == "open")
            closed = len(cells) > 2 and not leads_out(air, tight, cells)
            rock = model + sum(share for name, share in around if name == "ground")
            if len(cells) < 3 or free > 0.12 or rock < 0.6 and not closed or rock < 0.4 or not closed and model < 0.15:
                continue
            add(("WET " if wet else "") + ("PIT" if closed else "GAP"), cells, int(np.percentile(cells[:, 3], 80)), ", ".join(f"{name} {share:.0%}" for name, share in around))
    for _, row in sorted(rows):
        print(row)
    if "--repair" in flags:
        open(flags["--repair"], "w", encoding="utf-8", newline="\n").write("[\n" + ",\n".join(json.dumps(b) for b in planned) + "\n]\n")
    print(len(rows), "holes")
    sys.exit(bool(rows))


if __name__ == "__main__":
    main()
