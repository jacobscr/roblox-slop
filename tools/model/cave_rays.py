"""Blender half of tools/check_caves.py: the rays."""
import json
import math
import re
import sys
from collections import Counter

import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

LOOKS = 900  # directions per camera
SKIN = re.compile("^cave_.*_stone$|^grotto_|^lighthouse_rock")  # what closes a cave; rubble on the floor is not part of it
UP = V((0, 1, 0))


class Sight:
    """Terrain and placed meshes in one tree; faces seen from behind are passed like in Roblox."""

    def __init__(self, data):
        self.names = ["terrain", *map(str, data["names"])]
        v, f, owner, count = [data["tv"]], [data["tf"]], [np.zeros(len(data["tf"]), int)], len(data["tv"])
        for n in range(len(self.names) - 1):
            a, b = data[f"v{n}"], data[f"f{n}"]
            v.append(a)
            f.append(b + count)
            owner.append(np.full(len(b), n + 1))
            count += len(a)
        self.owner = np.concatenate(owner)
        self.tree = BVHTree.FromPolygons(np.concatenate(v).tolist(), np.concatenate(f).tolist())
        self.land = BVHTree.FromPolygons(data["tv"].tolist(), data["tf"].tolist())

    def look(self, eye, d, far=160.0):
        """(what is seen, where, normal, the first back face passed on the way there)"""
        passed = None
        at, left = eye, far
        for _ in range(12):
            hit, n, face, s = self.tree.ray_cast(at, d, left)
            if hit is None:
                return None, None, None, passed
            who = self.owner[face]
            if n.dot(d) < 0:
                return who, hit, n, passed
            if passed is None and who:
                passed = (who, hit)
            at, left = hit + d * 0.02, left - s - 0.02
        return None, None, None, passed

    def rims(self, data):
        """Points every half stud on the open edges of what closes the cave."""
        out = []
        for n, name in enumerate(self.names[1:]):
            if SKIN.search(name):
                u, number = np.unique(np.round(data[f"v{n}"], 2), axis=0, return_inverse=True)
                f, count = number.ravel()[data[f"f{n}"]], Counter()
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    count.update(tuple(sorted(e)) for e in zip(f[:, a].tolist(), f[:, b].tolist()))
                for (a, b), many in count.items():
                    if many == 1 and a != b:
                        steps = max(int(np.linalg.norm(u[a] - u[b]) / 0.5), 1)
                        out += [u[a] + (u[b] - u[a]) * i / steps for i in range(steps)]
        tree = KDTree(max(len(out), 1))
        for i, q in enumerate(out):
            tree.insert(q.tolist(), i)
        tree.balance()
        return tree

    def first(self, eye, d, far):
        hit, n, face, s = self.tree.ray_cast(eye, d, far)
        return s


def cameras(sight, way, shaft):
    """(where along the way, kind, eye)"""
    out = []
    dense, walked = [], 0.0
    for a, b in zip(way, way[1:]):
        a, b = V(a), V(b)
        steps = max(int((b - a).length / 4), 1)
        side = (b - a).cross(UP).normalized()
        dense += [(a.lerp(b, t / steps), side) for t in range(steps)]
    dense.append((V(way[-1]), side))
    for q, side in dense:
        floor = sight.land.ray_cast(q + UP * 4, -UP, 12)[0]
        if floor is None or sight.land.ray_cast(q + UP * 4, UP, 60)[0] is None:
            continue  # out in the open
        roof = sight.first(floor + UP * 2, UP, 60) or 20
        for kind, high in (("low", 1.2), ("middle", 5.0), ("high", min(2 + roof - 1.0, 13))):
            out.append((floor, kind, floor + UP * high))
        for kind, s in (("left", side), ("right", -side)):
            for high in (2.5, 6.0):
                reach = sight.first(floor + UP * high, s, 40) or 12
                out.append((floor, kind, floor + UP * high + s * max(reach - 1.0, 0)))
    if len(shaft):
        x, z, r, low, high = shaft
        for h in np.arange(low + 2, high - 2, 4):
            for dx, dz in ((0, 0), (r * 0.55, 0), (-r * 0.55, 0), (0, r * 0.55), (0, -r * 0.55)):
                out.append((V((x, h, z)), "shaft", V((x + dx, h, z + dz))))
    def stands(q):  # not inside the ground and not inside a stone
        at, n, _, far = sight.land.find_nearest(q)
        if (q - at).dot(n) < 0.2:
            return False
        at, n, _, far = sight.tree.find_nearest(q)
        return far > 1.5 or (q - at).dot(n) > -0.05
    good = [one for one in out if stands(one[2])]
    print("  ", len(out) - len(good), "cameras left out, they would stand in rock:", dict(Counter((kind, *(round(x) for x in floor)) for floor, kind, eye in out if not stands(eye)).most_common(5)))
    return good


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    data, name = np.load(arguments[0]), arguments[1]
    sight = Sight(data)
    looks = []
    many, turn = (2300, 1.7) if "--fine" in arguments else (LOOKS, 0.0)
    for i in range(many):
        y = 1 - 2 * (i + 0.5) / many
        a, r = i * 2.399963 + turn, math.sqrt(1 - y * y)
        looks.append(V((math.cos(a) * r, y, math.sin(a) * r)))
    rays, found, beside, where, whose, spots = 0, Counter(), Counter(), Counter(), Counter(), []
    leaks, rims = [], sight.rims(data) if "--leaks" in arguments else None
    eyes = cameras(sight, data["way"], data["shaft"])
    for floor, kind, eye in eyes:
        for d in looks:
            rays += 1
            who, hit, n, passed = sight.look(eye, d)
            mistake = None
            if passed:
                mistake, at, owner = "BACK", passed[1], passed[0]
            elif who == 0:
                back, m, face, s = sight.tree.ray_cast(hit - d * 0.06, n, 9.0)  # from the side of the eye, or a seam counts as a crack
                if back is not None and sight.owner[face] and m.dot(n) > 0.05:
                    mistake, at, owner = "GAP", hit, sight.owner[face]
            if mistake and not SKIN.search(sight.names[owner]):
                beside[sight.names[owner]] += 1
            elif mistake:
                found[mistake] += 1
                whose[(mistake, sight.names[owner])] += 1
                key = (*(round(x) for x in floor), kind)
                where[key] += 1
                if rims is not None:  # the ray slipped past the edge that is closest to it
                    if mistake == "BACK":  # a fold of the skin that shows its back: the stone goes in front of it
                        leaks.append([*(at - d * 0.3), *d])
                    long = (at - eye).length + 2
                    if mistake == "GAP":
                        leaks.append([*min((eye + d * t for t in np.arange(0.5, long, 0.25)), key=lambda q: rims.find(q)[2]), *d])
                spots.append((mistake, key, [round(x, 1) for x in at], sight.names[owner]))
    print("CAVE", name, "cameras", len(eyes), "rays", rays, "BACK", found["BACK"], "GAP", found["GAP"], "ok" if not spots else "BAD")
    if leaks:
        open(arguments[0] + ".leaks", "w").write(json.dumps(leaks))
    if beside:
        print("   not counted, loose stones and things outside:", dict(beside.most_common(8)))
    for (mistake, owner), count in whose.most_common(12):
        at = np.array([s[2] for s in spots if s[0] == mistake and s[3] == owner])
        print("  ", mistake, owner, count, "x", *(f"{a:.0f}..{b:.0f}" for a, b in zip(np.percentile(at, 2, 0), np.percentile(at, 98, 0))))
    for key, count in where.most_common(None if "--list" in arguments else 6):
        print("   camera", key[3], "over", key[:3], count, next(s[1:] for s in spots if s[1] == key)[1:])


main()
