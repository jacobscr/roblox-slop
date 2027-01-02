"""Does every robot with a fixed place stand well? Level, away from edges, free in front, reached on foot. No Studio needed.

  python tools/check_robots.py [names ...] [--near 14]     reads the last `placement.py export` and the numbers in world/; exit code 1 when one fails.
For everybody who fails the nearest places that pass are listed (x, z, yaw), up to --near studs away.

Looked at: RESIDENTS of world/MeadowLife.luau, Plan.BOTS of world/Meadow3Plan.luau and the stops of 9 seconds or more on the rounds of world/MeadowTown.luau
(those walk or drive and tilt with the ground: up to 1 stud). Rules, docs/STIL.md "Roboter und Bewohner stehen richtig": at most 0.3 studs between the highest
and the lowest ground under the whole foot, 3 studs to any edge that drops more than 1, nothing solid in it, 6 studs free in front, and from there a way on foot
to the next way and back."""
import math
import re
import sys

import numpy as np

from check_holes import HALF, BOTTOM, LAYERS, N, UP, Walk, fill_box, models, terrain
from placement import ROOT, Ground, load, ways

LEVEL, EDGE, DROP, AHEAD = 0.3, 3.0, 1.0, 6.0
WORK = {"dot": "market_stall", "sprinkles": "trial_beds"}  # they serve over it or look after it: no obstacle for them, and one comes from the side
FOOT = {"resident": 1.8, "bot": 2.1, "stop": 1.6}  # half of the ground it stands on

OWN = re.compile("PipBot_|trial_beds")  # boxes that are no ground


def places():
    """kind, name, file:line, x, z, yaw (degrees, front is -Z), y or None"""
    out = []
    number = r"(-?[\d.]+)"
    for n, line in enumerate((ROOT / "world/MeadowLife.luau").read_text(encoding="utf-8").splitlines(), 1):
        m = re.search(rf'\{{ id = "(\w+)", x = {number}, y = {number}, z = {number}, yaw = {number}(, under = true)?', line)
        if m:
            out.append(("resident", m[1], f"world/MeadowLife.luau:{n}", float(m[2]), float(m[4]), float(m[5]), float(m[3])))
    for n, line in enumerate((ROOT / "world/Meadow3Plan.luau").read_text(encoding="utf-8").splitlines(), 1):
        m = re.search(rf'id = "(PipBot_\w+)", x = {number}, y = {number}, z = {number}, yaw = {number}', line)
        if m:
            out.append(("bot", m[1], f"world/Meadow3Plan.luau:{n}", float(m[2]), float(m[4]), float(m[5]), float(m[3])))
    for n, line in enumerate((ROOT / "world/MeadowTown.luau").read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r'\t(\w+) = "(\(.*)"', line)
        last = None
        for x, z, y, act, seconds, yaw in re.findall(rf"\({number},{number}(?:,{number})?\)(?:\[(\w+):(\d+)(?::(-?\d+))?\])?", m[2]) if m else ():
            at = float(x), float(z)
            if act and int(seconds) >= 9:
                turn = float(yaw) if yaw else math.degrees(math.atan2(last[0] - at[0], last[1] - at[1])) if last else 0.0
                out.append(("stop", f"{m[1]} {act}", f"world/MeadowTown.luau:{n}", *at, turn, float(y) if y else None))
            last = at
    return out


class Floor:
    """Height of what one stands on, to a few hundredths: terrain, in caves too, and the tops of the invisible boxes."""

    def __init__(self, ground, boxes):
        self.ground = ground
        self.boxes = [(size, at, turn, np.abs(turn) @ size / 2) for name, path, size, at, turn in boxes if not OWN.search(path) and name not in ("Mesh", "Hitbox", "Spawn") and "Border" not in name]
        self.at, self.reach = np.array([b[1] for b in self.boxes]), np.array([b[3] for b in self.boxes])

    def under(self, x, z, y, boxes=True):
        """x, z: arrays; y: the highest the feet may be"""
        x, z = np.asarray(x, float), np.asarray(z, float)
        out = self.ground.top(x, z)
        deep = np.flatnonzero(out > y)
        if len(deep):
            p = np.stack([x[deep], np.full(len(deep), y), z[deep]], 1)
            got = np.full(len(deep), np.nan)
            last = self.ground._take(self.ground.solid, p)
            for down in np.arange(0.1, 12, 0.1):
                now = self.ground._take(self.ground.solid, p - [0, down, 0])
                hit = np.isnan(got) & (now > self.ground.ISO)
                got[hit] = (y - down + 0.1 * np.clip((now - self.ground.ISO) / np.maximum(now - last, 1e-6), 0, 1))[hit]
                last = now
            out[deep] = np.where(np.isnan(got), y - 12, got)
        if not boxes:
            return out
        low, high = np.array([x.min(), z.min()]), np.array([x.max(), z.max()])
        for n in np.flatnonzero((self.at[:, [0, 2]] - self.reach[:, [0, 2]] < high + 0.1).all(1) & (self.at[:, [0, 2]] + self.reach[:, [0, 2]] > low - 0.1).all(1)):
            size, at, turn, reach = self.boxes[n]
            near = np.flatnonzero((np.abs(x - at[0]) < reach[0]) & (np.abs(z - at[2]) < reach[2]))
            if not len(near) or at[1] - reach[1] > y or at[1] + reach[1] < y - 14:
                continue
            start, step = (np.stack([x[near], np.full(len(near), y), z[near]], 1) - at) @ turn, np.array([0, -1, 0]) @ turn
            with np.errstate(divide="ignore", invalid="ignore"):
                a, b = (-size / 2 - start) / step, (size / 2 - start) / step
            into, leave = np.nanmax(np.minimum(a, b), 1), np.nanmin(np.maximum(a, b), 1)
            hit = (into <= leave) & (into > 0)
            out[near[hit]] = np.maximum(out[near[hit]], y - into[hit])
        return out


def square(x, z, yaw, half, ahead=0.0, more=0.0, step=0.5):
    """Points of the foot of somebody, `ahead` studs further to the front, `more` studs larger all around."""
    a = math.radians(yaw)
    look, right = np.array([-math.sin(a), -math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    u, v = np.meshgrid(np.arange(-half - more, half + more + 0.01, step), np.arange(-half - more, half + more + 0.01, step))
    p = np.array([x, z]) + u.ravel()[:, None] * right + (v.ravel() + ahead)[:, None] * look
    return p[:, 0], p[:, 1], np.maximum(np.maximum(np.abs(u), np.abs(v)).ravel() - half, 0)


class Judge:
    def __init__(self):
        ground = Ground()
        solid, water = terrain(ground)
        units, boxes = load()
        self.floor = Floor(ground, boxes)
        self.own = np.zeros(solid.shape, bool)
        for unit in units:  # a sales robot is no obstacle to itself
            if unit.name == "pip_bot":
                i = np.floor((unit.points - [-HALF, BOTTOM, -HALF]) / [1, UP, 1]).astype(int)
                self.own[i[:, 0], i[:, 1], i[:, 2]] = True
        self.seen, self.names = models(solid)
        for name, path, size, at, turn in boxes:
            if name not in ("Mesh", "Hitbox", "Spawn") and "PipBot_" not in path:
                fill_box(solid, size, at, turn)
        self.solid, self.water = solid, water
        self.walk = Walk(solid | water)
        lines = ways()
        start = self.walk.near(np.concatenate([p for _, _, p in lines]))
        ok = self.walk.spread(start) & self.walk.spread(start, back=True)
        self.good = np.zeros(self.walk.clear.shape, bool)
        self.good[tuple(self.walk.at[ok].T)] = True
        self.lines = lines

    def height(self, x, z, y, kind):
        return float(self.floor.under([x], [z], (y if y is not None else 200) + 2.5)[0])

    def busy(self, x, z, y, low, high, work=None):
        """First model or rock in the air over some points."""
        i, j = np.floor(x + HALF).astype(int), np.floor(z + HALF).astype(int)
        for k in range(int((y + low - BOTTOM) / UP), min(int((y + high - BOTTOM) / UP), LAYERS)):
            what = self.seen[i, k, j] * ~self.own[i, k, j]
            if (what > 0).sum() > 1:
                name = self.names[np.bincount(what[what > 0]).argmax()]
                if work is None or not name.startswith(work):
                    return name
            if work is None and (self.solid[i, k, j] & ~self.own[i, k, j]).sum() > 1:
                return "rock or a wall"
        return None

    def judge(self, kind, x, z, yaw, y=None, quick=False, work=None):
        """Everything that is wrong, as words; an empty list is a good place."""
        half, wrong = FOOT[kind], []
        feet = self.height(x, z, y, kind)
        px, pz, out = square(x, z, yaw, half, more=EDGE)
        h = self.floor.under(px, pz, feet + 2.0)
        foot = h[out == 0]
        allowed = 1.0 if kind == "stop" else LEVEL
        if np.ptp(foot) > allowed:
            wrong.append(f"ground under it differs by {np.ptp(foot):.1f}")
        if kind != "stop":  # the builder seats them on the terrain, whatever lies on it
            bare = self.floor.under(px, pz, feet + 2.0, boxes=False)
            if (foot - bare[out == 0]).max() > 0.3:
                wrong.append(f"ground under it is a slab {(foot - bare[out == 0]).max():.1f} over the terrain, it would sink in")
        over = (h < feet - DROP) & (out <= (1.0 if kind == "stop" else EDGE))
        if over.any():
            wrong.append(f"edge {out[over].min():.1f} studs away, drops {feet - h[over].min():.1f}")
        if wrong and quick:
            return wrong
        px, pz, _ = square(x, z, yaw, half - 0.3)
        what = self.busy(px, pz, feet, 1.0, 6.0, work) if kind != "bot" else None
        if what:
            wrong.append(f"stands in {what}")
        if kind == "stop":
            return wrong
        if work:
            px, pz, _ = square(x, z, yaw, half, more=3.0)
        else:
            px, pz, _ = square(x, z, yaw, AHEAD / 2, ahead=half + 0.5 + AHEAD / 2)
            px, pz = self.front(px, pz, x, z, yaw)
            what = self.busy(px, pz, feet, 1.5, 6.0)
            if what:
                wrong.append(f"in front stands {what}")
            h = self.floor.under(px, pz, feet + 2.0)
            if np.abs(h - feet).max() > 1.5:
                wrong.append(f"ground in front is {np.abs(h - feet).max():.1f} higher or lower")
        i, j = np.round(px[::3] + HALF - 1).astype(int), np.round(pz[::3] + HALF - 1).astype(int)
        k = int((feet - BOTTOM) / UP)
        if not any(self.good[a, max(k - 3, 0):k + 5, b].any() for a, b in zip(i, j)):
            wrong.append("nobody gets there on foot")
        return wrong

    def front(self, px, pz, x, z, yaw):
        inner = np.abs((px - x) * math.cos(math.radians(yaw)) - (pz - z) * math.sin(math.radians(yaw))) <= 1.6
        return px[inner], pz[inner]

    def way(self, x, z, y):
        return min((float(np.linalg.norm(p - [x, y, z], axis=1).min()) - half, kind) for kind, half, p in self.lines)

    def better(self, kind, x, z, yaw, y, near, work=None):
        """The closest places that pass; the same direction first, then turned."""
        out = []
        r = np.arange(-near, near + 0.1, 1.0)
        for d, a, b in sorted((math.hypot(a, b), a, b) for a in r for b in r if math.hypot(a, b) <= near):
            if any(math.hypot(o[0] - x - a, o[1] - z - b) < 3 for o in out):
                continue
            feet = self.height(x + a, z + b, y, kind)
            if y is not None and abs(feet - y) > 5 or any("edge" in w or "under" in w for w in self.judge(kind, x + a, z + b, 0, y, quick=True)) and any(
                    "edge" in w or "under" in w for w in self.judge(kind, x + a, z + b, 45, y, quick=True)) or kind != "stop" and self.way(x + a, z + b, feet)[0] < FOOT[kind]:
                continue
            for turn in (0, 20, -20, 45, -45, 70, -70, 90, -90, 135, -135, 180):
                wrong = self.judge(kind, x + a, z + b, yaw + turn, y, quick=True, work=work)
                if not wrong:
                    out.append((x + a, z + b, (yaw + turn + 180) % 360 - 180, feet, d))
                    break
                if wrong and "ground" in wrong[0] and turn > 45:
                    break
            if len(out) >= 4:
                break
        return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = sys.argv[1:]
    near = float(arguments.pop(arguments.index("--near") + 1)) if "--near" in arguments else 14.0
    only = [a for a in arguments if not a.startswith("--")]
    judge, bad = Judge(), 0
    for kind, name, source, x, z, yaw, y in places():
        if only and not any(o in name for o in only):
            continue
        wrong = judge.judge(kind, x, z, yaw, y, work=WORK.get(name))
        feet = judge.height(x, z, y, kind)
        print(f"{'WRONG' if wrong else 'ok   '} {name:18} {x:.1f}, {feet:.1f}, {z:.1f} yaw {yaw:.0f}  {source}  {'; '.join(wrong)}")
        bad += bool(wrong)
        for one in judge.better(kind, x, z, yaw, feet, near, WORK.get(name)) if wrong else ():
            print(f"        free: x {one[0]:.1f} z {one[1]:.1f} yaw {one[2]:.0f} (ground {one[3]:.1f}, {one[4]:.0f} studs away)")
    print(bad, "stand badly")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
