"""Finds places for a rope way out of the last export: start deck on level ground near a way, free rope, landing with 12 free studs that leads onto a way.

  python tools/zip_search.py X1 Z1 X2 Z2 [--far 120 280] [--y Y]   --ends X Z RADIUS
    start area (or one point with --y = given height)
Prints the best: start, yaw, end, yaw, length, slope."""
import math
import pickle
import sys

import numpy as np

import placement as pl

HALF, LOW = 360, -110
DROP = 9.0


def grid():
    path = pl.CACHE / "zip_grid.npy"
    source = max((pl.CACHE / n).stat().st_mtime for n in ("units.txt", "ground.npz"))
    if path.exists() and path.stat().st_mtime > source:
        return np.load(path)
    full = np.zeros((2 * HALF, 270, 2 * HALF), bool)
    for u in pl.load()[0]:
        if pl.AIRY.search(u.name) or u.name.startswith(("zip_", "flower", "grass")):
            continue
        q = np.concatenate([p for m, p, _ in u.parts if not pl.re.search("glow|water|_far", m)] or [u.points[:0]])
        i = np.floor(q - [-HALF, LOW, -HALF]).astype(int)
        i = i[((i >= 0) & (i < full.shape)).all(1)]
        full[i[:, 0], i[:, 1], i[:, 2]] = True
    np.save(path, full)
    return full


def main():
    words = sys.argv[1:]
    def flag(name, n, default):
        if name not in words:
            return default
        i = words.index(name)
        value = list(map(float, words[i + 1:i + 1 + n]))
        del words[i:i + 1 + n]
        return value
    far, high = flag("--far", 2, [110, 290]), flag("--y", 1, None)
    near = flag("--ends", 3, None)
    bend = flag("--bend", 1, [0.97])[0]
    step = flag("--step", 1, [2])[0]
    allow = flag("--allow", 1, [0.03])[0]
    steep = flag("--fall", 2, [0.2, 0.62])
    x1, z1, x2, z2 = map(float, words[:4] or [0] * 4)
    full, g, lines = grid(), pl.Ground(), pl.ways()

    def taken(p):
        i = np.floor(p - [-HALF, LOW, -HALF]).astype(int)
        ok = ((i >= 0) & (i < full.shape)).all(1)
        out = np.ones(len(p), bool)
        out[ok] = full[i[ok, 0], i[ok, 1], i[ok, 2]]
        return out

    top = lambda p: g.top(p[:, 0], p[:, 2])
    shapes = pickle.loads((pl.CACHE / "shapes.pkl").read_bytes())
    body = lambda name: np.unique(np.round(np.concatenate([v for m, (v, f) in shapes.items() if pl.base(m) == name and not m.endswith("_far")]), 0), axis=0)
    turn = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])

    # Ends: 12 studs behind the portal one stands on a way
    ends, places, portal = [], [], body("zip_portal")
    if near:  # anywhere in the circle, with a way close to where the ride ends
        on = np.concatenate([p for _, _, p in lines])
        for x in np.arange(near[0] - near[2], near[0] + near[2], 3):
            for z in np.arange(near[1] - near[2], near[1] + near[2], 3):
                p = np.array([x, float(g.top(np.array([x]), np.array([z]))[0]), z])
                if np.hypot(x - near[0], z - near[1]) < near[2] and (np.abs(on - p) < [26, 14, 26]).all(1).any():
                    places.append(p)
    else:
        places = [p for _, _, points in lines for p in points[::4]]
    for p in places:
        if True:
            for a in np.arange(0, 2 * math.pi, math.pi / 12):
                h = np.array([math.sin(a), 0, math.cos(a)])
                at = p - 12 * h
                side = np.array([h[2], 0, -h[0]])
                strip = np.array([at + h * f + side * s for f in range(-7, 15) for s in (-3, 0, 3)])
                t = top(strip)
                if abs(t - t.mean()).max() > 1.6 or abs(t.mean() - p[1]) > 2:
                    continue
                at = np.array([at[0], float(top(at[None])[0]), at[2]])
                feet = np.array([at + side * s + h * f for s in (-8.4, -6.3, 6.3, 8.4) for f in (0, -5)])
                lift = top(feet) - at[1]
                if lift.min() < -1.4 or lift.max() > 3:  # the feet reach 1.6 down; higher ground only swallows them
                    continue
                air = np.array([at + h * f + side * s + [0, y, 0] for f in range(-10, 13) for s in (-2, 0, 2) for y in (2, 5, 8)])
                if taken(air).any():
                    continue
                yaw = a  # front (-Z) looks back along the rope
                q = portal[portal[:, 1] > 1.5] @ turn(yaw).T + at
                if taken(q).mean() > 0.0:
                    continue
                ends.append((at, a, h))
    print(len(ends), "ends")
    if "--list" in words:
        for at, a, h in ends:
            print("end", at.round(1).tolist(), "rider looks to", h.round(2).tolist(), "yaw", round(math.degrees(a)))
    starts = []
    for x in np.arange(x1, x2 + 1, step):
        for z in np.arange(z1, z2 + 1, step):
            starts.append(np.array([x, high[0] if high else float(g.top(np.array([x]), np.array([z]))[0]), z]))
    close = []
    deck, out, why = body("zip_deck"), [], pl.Counter()
    for s in starts:
        for at, a, h in ends:
            way = (at - s) * [1, 0, 1]
            long = np.linalg.norm(way)
            if not far[0] < long < far[1] or way @ h / long < bend:
                continue
            fall = (s[1] - at[1]) / long
            if not steep[0] < fall < steep[1]:
                continue
            d = way / long
            side = np.array([d[2], 0, -d[0]])
            if high is None:
                foot = top(np.array([s + d * i + side * k for i in (-4.5, 0, 4.5) for k in (-4.5, 0, 4.5)]))
                if foot.max() - foot.min() > 2.6:
                    continue
                s = np.array([s[0], float(np.sort(foot)[-2]) + 0.8, s[2]])
            t = np.linspace(0, 1, int(long / 1.5))[:, None]
            rope = s + [0, DROP, 0] + (at - s) * t - np.array([0, 1, 0]) * 0.025 * long * 4 * t * (1 - t)
            low = rope - [0, 7, 0]
            inner = (t[:, 0] * long > 5) & (t[:, 0] * long < long - 9)
            if (low[inner][:, 1] < top(low[inner]) + np.where(t[inner][:, 0] * long < 16, -2.2, 0.3)).any():  # the edge in front of the deck gets cut
                why["ground"] += 1
                less = low[inner][:, 1] - top(low[inner])
                close.append((round(float(-less.min()), 1), s.round(0).tolist(), at.round(0).tolist(), low[inner][less.argmin()].round(0).tolist()))
                continue
            box = np.concatenate([rope + side * k - [0, y, 0] for k in (-1.5, 0, 1.5) for y in (-0.5, 2, 4.5, 7)])
            if taken(box[np.tile(t[:, 0] * long > 5, 12)]).any():
                why["rope"] += 1
                continue
            yaw = math.atan2(-d[0], -d[2])
            q = deck[deck[:, 1] > 1.5] @ turn(yaw).T + s
            hit = taken(q).mean()
            if hit > allow:
                why["deck"] += 1
                continue
            out.append((round(hit, 3), -long, s.round(1).tolist(), round(math.degrees(yaw)), at.round(1).tolist(), round(math.degrees(a)), round(long), round(fall, 2)))
    out.sort()
    if not out:
        print("nearly:", *sorted(close)[:6], sep="\n  ")
    seen = []
    for one in out:
        if all(np.linalg.norm(np.array(one[4]) - e) > 12 for e in seen):
            seen.append(np.array(one[4]))
            print("start %s yaw %d  end %s yaw %d  %d studs, falls %.2f, in something %.3f" % (one[2], one[3], one[4], one[5], one[6], one[7], one[0]))
    print(len(out), "ways, others fail at", dict(why), len(starts), "starts")


if __name__ == "__main__":
    main()
