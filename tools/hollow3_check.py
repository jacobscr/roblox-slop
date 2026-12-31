#!/usr/bin/env python3
"""Checks world/Hollow3Plan.luau against the hard rules of docs/KONZEPT.md, section 12, and paints a height map.

Standard library only. The numbers are read from the Luau file, there is no second copy of them.
    python3 tools/hollow3_check.py            all checks, writes docs/bilder/hollow3-hoehen.png, exit code 1 on failure
    python3 tools/hollow3_check.py --list     ground height of every place that has no y in the plan
    python3 tools/hollow3_check.py --profile  height profile per district
It takes about a minute, --no-image skips the slow part. It judges the plan, not the game: nothing here has seen Roblox.
"""
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "world" / "Hollow3Plan.luau"
IMAGE = ROOT / "docs" / "bilder" / "hollow3-hoehen.png"
SPEED = 16.0
DISTRICTS = ("camp", "lantern", "prism", "springs", "gorge", "starfall")

# Reading the plan ---------------------------------------------------------------------------------------------------

TOKEN = re.compile(r'\s+|--[^\n]*|(?P<num>\d+\.?\d*)|(?P<str>"[^"]*")|(?P<name>[A-Za-z_][\w.]*)|(?P<op>[{}(),=;-])')


def parse(text):
    """Returns {name: value} for every `Plan.X = value` and understands `local A, B = 1, "x"`."""
    tokens, at = [], 0
    while at < len(text):
        match = TOKEN.match(text, at)
        if not match:
            tokens.append(("op", text[at]))
            at += 1
            continue
        if match.lastgroup:
            tokens.append((match.lastgroup, match.group()))
        at = match.end()
    known, plan, pos = {}, {}, 0

    def value():
        nonlocal pos
        kind, word = tokens[pos]
        pos += 1
        if kind == "num":
            return float(word)
        if kind == "str":
            return word[1:-1]
        if word == "-":
            return -value()
        if word == "{":
            return table()
        if kind == "name":
            if tokens[pos][1] == "(":
                pos += 1
                args = []
                while tokens[pos][1] != ")":
                    args.append(value())
                    if tokens[pos][1] == ",":
                        pos += 1
                pos += 1
                return tuple(args)
            if word in ("true", "false"):
                return word == "true"
            if word in known:
                return known[word]
            if word.startswith("Plan."):
                return plan[word[5:]]
            return word
        raise SyntaxError(f"unexpected {word!r}")

    def table():
        nonlocal pos
        items, fields = [], {}
        while tokens[pos][1] != "}":
            if tokens[pos][0] == "name" and tokens[pos + 1][1] == "=":
                key = tokens[pos][1]
                pos += 2
                fields[key] = value()
            else:
                items.append(value())
            if tokens[pos][1] in ",;":
                pos += 1
        pos += 1
        return fields if fields else items

    while pos < len(tokens):
        kind, word = tokens[pos]
        if kind == "name" and word.startswith("Plan.") and tokens[pos + 1][1] == "=":
            pos += 2
            plan[word[5:]] = value()
        elif word == "local":
            pos += 1
            names = []
            while tokens[pos][0] == "name":
                names.append(tokens[pos][1])
                pos += 1
                if tokens[pos][1] != ",":
                    break
                pos += 1
            if tokens[pos][1] == "=":
                pos += 1
                if tokens[pos][1] == "require":
                    continue
                for name in names:
                    known[name] = value()
                    if tokens[pos][1] == ",":
                        pos += 1
        else:
            pos += 1
    return plan


P = parse(PLAN.read_text(encoding="utf-8"))
BORDER = [(b["x"], b["z"], b["top"]) for b in P["BORDER"]]

# The height function ------------------------------------------------------------------------------------------------


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def segment(x, z, a, b):
    """Distance to the segment a-b on the map and the share of the way."""
    dx, dz = b[0] - a[0], b[-1] - a[-1]
    length = dx * dx + dz * dz
    t = min(max(((x - a[0]) * dx + (z - a[-1]) * dz) / length, 0.0), 1.0) if length else 0.0
    return math.hypot(x - a[0] - dx * t, z - a[-1] - dz * t), t


def polyline(x, z, points):
    """Distance to a line of (x, y, z) points and its height at the nearest place."""
    best, height = math.inf, 0.0
    for a, b in zip(points, points[1:]):
        d, t = segment(x, z, a, b)
        if d < best:
            best, height = d, a[1] + (b[1] - a[1]) * t
    return best, height


def inside(x, z):
    hit = False
    px, pz, _ = BORDER[-1]
    for bx, bz, _ in BORDER:
        if (bz > z) != (pz > z) and x < (px - bx) * (z - bz) / (pz - bz) + bx:
            hit = not hit
        px, pz = bx, bz
    return hit


def border_distance(x, z):
    return min(segment(x, z, a[:2], b[:2])[0] for a, b in zip(BORDER, BORDER[1:] + BORDER[:1]))


def elliptic(s, x, z):
    return math.hypot((x - s["x"]) / s["rx"], (z - s["z"]) / s["rz"])


def apply(s, x, z, h, rim):
    kind = s["kind"]
    if kind == "rim":
        profile = s["profile"]
        rim = max(rim + s["warp"] * smooth(rim / 40) * (math.sin(x / 29 + 1) * math.cos(z / 25) + 0.5 * math.sin(z / 13 + x / 60)), 0)
        for (d1, y1), (d2, y2) in zip(profile, profile[1:]):
            if rim <= d2:
                return h + y1 + (y2 - y1) * (rim - d1) / (d2 - d1)
        return h + profile[-1][1]
    if kind in ("ridge", "canyon", "road"):
        half, edge = s["width"] / 2, s["edge"]
        d, y = polyline(x, z, s["points"])
        if d >= half + edge:
            return h
        new = h + (y - h) * (1 - smooth((d - half) / edge))
        return max(h, new) if kind == "ridge" else min(h, new) if kind == "canyon" else new
    d = elliptic(s, x, z)
    if kind == "waves":
        if d >= 1:
            return h
        fade = 1 - smooth((d - 0.8) / 0.2)
        turn = 2 * math.pi / s["length"]
        return h + s["amp"] * fade * math.sin(turn * (x + 0.6 * z)) * math.sin(turn * (z - 0.5 * x) / 1.3)
    if kind == "mound":
        return h + s["height"] * (1 - smooth(d))
    if kind == "terrace":
        if d >= 1:
            return h
        u = (1 - d) * s["steps"]
        i = math.floor(u)
        top = s["low"] + (s["high"] - s["low"]) * (i + smooth((u - i - 1 + s["riser"]) / s["riser"])) / s["steps"]
        return max(h, top)
    if kind in ("plateau", "spire", "basin"):
        share = 1 - smooth((d - 1) * min(s["rx"], s["rz"]) / s["edge"])
        new = h + (s["top"] - h) * share
        return max(h, new) if kind == "spire" else min(h, new) if kind == "basin" else new
    raise ValueError(f"unknown shape {kind}")


CACHE = {}


def height(x, z):
    key = (round(x, 3), round(z, 3))
    if key in CACHE:
        return CACHE[key]
    within, distance = inside(x, z), border_distance(x, z)
    h = 0.0
    for s in P["SHAPES"]:
        h = apply(s, x, z, h, distance if within else 0.0)
    if not within:  # as in Kit.heightAt, without its noise
        total = weights = 0.0
        for a, b in zip(BORDER, BORDER[1:] + BORDER[:1]):
            w = 1 / (segment(x, z, a[:2], b[:2])[0] + 2) ** 4
            total, weights = total + a[2] * w, weights + w
        h += total / weights * smooth(distance / 20)
        h += (P["DISC_Y"] - 4 - h) * smooth((distance - 26) / 20)
    CACHE[key] = h
    return h


# Things above and below the ground ----------------------------------------------------------------------------------


def cave_at(cave, x, z):
    """(floor, roof) of a cave above the map point, or None. Same shapes as caveDistance in Kit."""
    if cave["kind"] == "dome":
        d = math.hypot((x - cave["x"]) / cave["rx"], (z - cave["z"]) / cave["rz"])
        return (cave["floor"], cave["floor"] + cave["ry"] * math.sqrt(1 - d * d)) if d < 1 else None
    if cave["kind"] == "shaft":
        return (cave["from"], cave["to"]) if math.hypot(x - cave["x"], z - cave["z"]) < cave["radius"] else None
    d, floor = polyline(x, z, cave["points"])
    r = cave["width"] / 2
    return (floor, floor + cave["height"] - r + math.sqrt(r * r - d * d)) if d < r else None


BRIDGES = {b["id"]: b for b in P["BRIDGES"]}
CAVES = {c["id"]: c for c in P["CAVES"]}
ISLANDS = {i["id"]: i for i in P["ISLANDS"]}
LANDMARKS = {m["id"]: m for m in P["LANDMARK_SLOTS"]}
ARCHES = {a["id"]: a for a in P["ARCHES"]}


def floors(x, z):
    """Every height at which somebody can stand or swim here."""
    result = [height(x, z)]
    result += [c[0] for c in (cave_at(cave, x, z) for cave in P["CAVES"] if cave["kind"] != "shaft") if c]
    for bridge in P["BRIDGES"]:
        d, y = polyline(x, z, bridge["points"])
        if d <= bridge["width"] / 2 + 1.5:
            result.append(y)
    for island in P["ISLANDS"]:
        if not island.get("moves") and math.hypot(x - island["at"][0], z - island["at"][2]) <= island["radius"] + 1:
            result.append(island["at"][1])
    for pool in P["WATER"]:
        if pool["kind"] == "pool" and math.hypot((x - pool["at"][0]) / pool["rx"], (z - pool["at"][2]) / pool["rz"]) <= 1:
            result.append(pool["at"][1])
        if pool["kind"] == "stream":
            d, y = polyline(x, z, pool["points"])
            if d <= pool["width"] / 2:
                result.append(y)
    for mark in P["LANDMARK_SLOTS"]:  # galleries, hats and roofs are parts of the landmark itself
        reach = max(mark["radius"], mark.get("cap", 0) / 2) + 3
        if math.hypot(x - mark["at"][0], z - mark["at"][2]) <= reach:
            result.append(("inside", mark["at"][1] + 30, mark["at"][1] + mark["height"]))
    return result


def stands(x, y, z, slack=3.0):
    for level in floors(x, z):
        if isinstance(level, tuple):
            if level[1] <= y <= level[2]:
                return True
        elif abs(level - y) <= slack:
            return True
    return False


def samples(points, step=2.0):
    """Places along a line of 2D or 3D points."""
    out = []
    for a, b in zip(points, points[1:]):
        n = max(int(math.hypot(b[0] - a[0], b[-1] - a[-1]) // step), 1)
        out += [tuple(p + (q - p) * i / n for p, q in zip(a, b)) for i in range(n)]
    return out + [tuple(points[-1])]


def way_height(x, z, loop):
    if loop:
        for bridge in P["BRIDGES"]:
            if bridge.get("loop"):
                d, y = polyline(x, z, bridge["points"])
                if d <= 1.0:
                    return y
    return height(x, z)


def walked(path):
    """The path as (x, y, z) samples: on the ground, on its bridge or at its own heights."""
    if len(path["points"][0]) == 3:
        return samples(path["points"])
    return [(x, way_height(x, z, path.get("loop")), z) for x, z in samples(path["points"])]


def length3(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def steepest(points):
    """Largest angle over about 4 studs, and where."""
    best, place = 0.0, points[0]
    for a, b in zip(points, points[2:]):
        run = math.hypot(b[0] - a[0], b[2] - a[2])
        if run > 1:
            angle = math.degrees(math.atan2(abs(b[1] - a[1]), run))
            if angle > best:
                best, place = angle, a
    return best, place


# Checks -------------------------------------------------------------------------------------------------------------

FAILED = []


def report(ok, name, text, details=()):
    print(f"[{'ok' if ok else 'FAIL'}] {name}: {text}")
    if not ok:
        FAILED.append(name)
        for line in list(details)[:25]:
            print("       -", line)


STEP = 5
GRID = range(-300, 301, STEP)
FIELD = {(x, z): height(x, z) for x in GRID for z in GRID if inside(x, z)}


def is_free(x, z):
    """Water and the main plaza may be flat."""
    if math.hypot((x + 2) / 40, (z - 22) / 30) < 1:
        return True
    return any(w["kind"] == "pool" and math.hypot((x - w["at"][0]) / w["rx"], (z - w["at"][2]) / w["rz"]) < 1 for w in P["WATER"])


def check_relief():
    low, high = min(FIELD, key=FIELD.get), max(FIELD, key=FIELD.get)
    span = FIELD[high] - FIELD[low]
    report(span >= 160, "Relief", f"terrain from y {FIELD[low]:.0f} at {low} to y {FIELD[high]:.0f} at {high}, {span:.0f} studs (rule 160)")
    flat, tested, tightest = [], 0, 1e9
    for x in range(-300, 251, STEP):
        for z in range(-300, 251, STEP):
            cells = [(i, k) for i in range(x, x + 51, STEP) for k in range(z, z + 51, STEP)]
            if any(c not in FIELD for c in cells):
                continue
            if sum(is_free(*c) for c in cells) > len(cells) * 0.4:
                continue
            tested += 1
            values = [FIELD[c] for c in cells]
            spread = max(values) - min(values)
            tightest = min(tightest, spread)
            if spread < 6:
                flat.append(f"({x + 25}, {z + 25}): {spread:.1f}")
    report(not flat, "Flat ground", f"{tested} windows of 50x50 tested, least height difference {tightest:.1f} (rule 6)", flat)
    steep = [max(abs(FIELD[c] - FIELD.get((c[0] + STEP, c[1]), FIELD[c])), abs(FIELD[c] - FIELD.get((c[0], c[1] + STEP), FIELD[c]))) / STEP for c in FIELD]
    print(f"       area {len(FIELD) * STEP * STEP} square studs, {sum(s > 0.84 for s in steep) / len(steep):.0%} steeper than 40 degrees, "
          f"{sum(s < 0.36 for s in steep) / len(steep):.0%} flatter than 20 degrees")


def level_at(text, x, z):
    """(bottom, top) of one level of a stack, or None if it is not there."""
    if text == "ground":
        return height(x, z), height(x, z)
    kind, name = text.split(":")
    if kind == "cave":
        return cave_at(CAVES[name], x, z)
    if kind == "bridge":
        d, y = polyline(x, z, BRIDGES[name]["points"])
        return (y, y) if d <= BRIDGES[name]["width"] / 2 + 1 else None
    if kind == "island":
        at = ISLANDS[name]["at"]
        return (at[1], at[1]) if math.hypot(x - at[0], z - at[2]) <= ISLANDS[name]["radius"] else None
    if kind == "arch":
        arch = ARCHES[name]
        d, _ = segment(x, z, arch["from"], arch["to"])
        return (arch["top"], arch["top"]) if d <= arch["width"] / 2 + 6 else None
    mark = LANDMARKS[name]
    reach = max(mark["radius"], mark.get("cap", 0) / 2)
    top = mark["at"][1] + mark["height"]
    return (mark["deck"], top) if math.hypot(x - mark["at"][0], z - mark["at"][2]) <= reach else None


def check_stacks():
    good, bad = [], []
    for stack in P["STACKS"]:
        x, z = stack["x"], stack["z"]
        levels = [level_at(stack[k], x, z) for k in ("low", "middle", "high")]
        if None in levels:
            bad.append(f"{stack['id']}: {[stack[k] for k in ('low', 'middle', 'high')][levels.index(None)]} is not at ({x:.0f}, {z:.0f})")
            continue
        low, middle, high = levels
        if middle[0] - low[1] < 6 or high[0] - middle[1] < 10 or middle[0] - low[0] < 10:
            bad.append(f"{stack['id']}: too close, {low}, {middle}, {high}")
            continue
        good.append(f"{stack['id']} {low[0]:.0f}/{middle[0]:.0f}/{high[0]:.0f}")
    report(len(good) >= 6 and not bad, "Three levels", f"{len(good)} places (rule 6): " + ", ".join(good), bad)


def check_paths():
    bad, worst, total = [], (0, "", None), 0
    for path in P["PATHS"]:
        points = walked(path)
        angle, place = steepest(points)
        total += length3(points)
        worst = max(worst, (angle, path["name"], tuple(round(c) for c in place)))
        if angle > 35:
            bad.append(f"{path['name']}: {angle:.0f} degrees at {tuple(round(c) for c in place)}")
        for p in points:
            if not inside(p[0], p[2]) and not path.get("cave"):
                bad.append(f"{path['name']}: leaves the border at {p}")
                break
    for bridge in P["BRIDGES"]:
        angle, place = steepest(samples(bridge["points"]))
        if angle > 35:
            bad.append(f"{bridge['id']}: {angle:.0f} degrees at {place}")
    report(not bad, "Slopes", f"{len(P['PATHS'])} paths, {total:.0f} studs, steepest {worst[0]:.0f} degrees ({worst[1]} at {worst[2]}, rule 35)", bad)
    loop = walked(next(p for p in P["PATHS"] if p.get("loop")))
    seconds = length3(loop) / SPEED
    heights = [p[1] for p in loop]
    report(60 <= seconds <= 90, "Main round", f"{length3(loop):.0f} studs, {seconds:.0f} s (rule 60 to 90), y {min(heights):.0f} to {max(heights):.0f}")
    if "--paths" in sys.argv:
        for path in P["PATHS"]:
            points = walked(path)
            print(f"       {path['name']}: {length3(points):.0f} studs, {length3(points) / SPEED:.1f} s, steepest {steepest(points)[0]:.0f}, y {min(p[1] for p in points):.0f} to {max(p[1] for p in points):.0f}")


def check_spots():
    bad = []
    spots = {s["id"]: s for s in P["CATCH_SPOTS"]}
    for s in spots.values():
        if not inside(s["x"], s["z"]) or border_distance(s["x"], s["z"]) < s["radius"]:
            bad.append(f"{s['id']}: too close to the border")
        if not stands(s["x"], s["y"], s["z"], 1.5):
            bad.append(f"{s['id']}: y {s['y']} but floors are {floors(s['x'], s['z'])}")
        if "cave" not in s and "island" not in s and s["id"] != "hollow_springs":
            around = [height(s["x"] + math.sin(a) * s["radius"], s["z"] + math.cos(a) * s["radius"]) for a in range(12)]
            if max(around) - min(around) > 3:
                bad.append(f"{s['id']}: ring is uneven, {min(around):.1f} to {max(around):.1f}")
    hidden = sum(1 for s in spots.values() if s.get("hidden"))
    report(len(spots) == 6 and hidden == 2 and not bad, "Catch spots", f"{len(spots) - hidden} visible, {hidden} hidden, all inside", bad)
    bad, times = [], []
    served = set()
    for route in P["SELL_ROUTES"]:
        seconds = length3(route["points"]) / SPEED + route["extra"]
        served.add(route["spot"])
        s = spots[route["spot"]]
        if math.dist(route["points"][0], (s["x"], s["y"], s["z"])) > 2:
            bad.append(f"{route['spot']}: route starts elsewhere")
        times.append(f"{route['spot'][7:]} {seconds:.1f}")
        if seconds > 15:
            bad.append(f"{route['spot']}: {seconds:.1f} s")
    report(served == set(spots) and not bad, "Way to sell", ", ".join(times) + " s (rule 15)", bad)


def check_landmarks():
    bad, text = [], []
    for mark in P["LANDMARK_SLOTS"]:
        x, y, z = mark["at"]
        text.append(f"{mark['id']} {mark['height']:.0f} (top {y + mark['height']:.0f})")
        if mark["height"] < 70:
            bad.append(f"{mark['id']}: only {mark['height']}")
        ground = [height(x, z)] + [height(x + math.sin(a) * mark["radius"], z + math.cos(a) * mark["radius"]) for a in range(12)]
        if "cave" in mark:
            hollow = cave_at(CAVES[mark["cave"]], x, z)
            if not hollow or abs(hollow[0] - y) > 1:
                bad.append(f"{mark['id']}: no cave floor at y {y}")
        elif "arch" in mark:
            arch = ARCHES[mark["arch"]]
            for foot in (arch["from"], arch["to"]):
                if abs(height(foot[0], foot[2]) - foot[1]) > 4:
                    bad.append(f"{mark['id']}: foot {foot} but ground is {height(foot[0], foot[2]):.0f}")
        elif abs(ground[0] - y) > 2 or max(ground) - min(ground) > 8:
            bad.append(f"{mark['id']}: ground {min(ground):.0f} to {max(ground):.0f}, plan {y}")
    tops = sorted((m["at"][1] + m["height"], m["id"]) for m in P["LANDMARK_SLOTS"])
    if tops[-1][1] != "star_heart":
        bad.append("the main landmark is not the highest")
    if {m["district"] for m in P["LANDMARK_SLOTS"]} != set(DISTRICTS):
        bad.append("a district has no landmark")
    for arch in P["ARCHES"]:
        for foot in (arch["from"], arch["to"]):
            if abs(height(foot[0], foot[2]) - foot[1]) > 5:
                bad.append(f"{arch['id']}: foot {foot} but ground is {height(foot[0], foot[2]):.0f}")
    report(not bad, "Landmarks", ", ".join(text), bad)


def check_caves():
    bad, thinnest = [], (1e9, "")
    for cave in P["CAVES"]:
        if cave["kind"] == "shaft":
            if height(cave["x"], cave["z"]) > cave["to"]:
                if cave["id"] != "wishing_well":
                    bad.append(f"{cave['id']}: does not reach the ground, {height(cave['x'], cave['z']):.0f}")
            continue
        mouths = [cave["points"][int(i) - 1] for i in cave.get("mouth", [])]
        if cave["kind"] == "dome":
            spots = [(cave["x"] + cave["rx"] * r * math.sin(a), cave["z"] + cave["rz"] * r * math.cos(a)) for r in (0, .4, .75) for a in range(12)]
        else:
            spots = [(p[0], p[2]) for p in samples(cave["points"], 4)]
        for x, z in spots:
            if any(math.hypot(x - m[0], z - m[2]) < (34 if cave["id"].startswith(("river", "lantern_out", "drip_out")) else 24) for m in mouths):
                continue
            hollow = cave_at(cave, x, z)
            roof = height(x, z) - hollow[1]
            thinnest = min(thinnest, (roof, cave["id"]))
            if roof < 7:
                bad.append(f"{cave['id']}: roof {roof:.1f} at ({x:.0f}, {z:.0f}), ground {height(x, z):.0f}")
            if border_distance(x, z) < 14:
                bad.append(f"{cave['id']}: too close to the border at ({x:.0f}, {z:.0f})")
    # two caves above each other need rock between them, unless they meet on purpose
    for i, a in enumerate(P["CAVES"]):
        for b in P["CAVES"][i + 1:]:
            if "shaft" in (a["kind"], b["kind"]):
                continue
            for x, z in [(p[0], p[2]) for p in samples(a["points"], 4)] if a["kind"] == "tunnel" else [(a["x"], a["z"])]:
                one, two = cave_at(a, x, z), cave_at(b, x, z)
                if one and two:
                    lower, upper = sorted((one, two))
                    if 0 < upper[0] - lower[1] < 6:
                        bad.append(f"{a['id']} and {b['id']}: {upper[0] - lower[1]:.1f} studs of rock at ({x:.0f}, {z:.0f})")
    report(not bad, "Caves", f"{len(P['CAVES'])} hollows, thinnest roof {thinnest[0]:.0f} studs ({thinnest[1]}, rule 7)", bad)


def check_pads():
    bad, spreads = [], []
    for pad in P["LANDING_PADS"]:
        values = [height(pad["x"] + math.sin(a) * r, pad["z"] + math.cos(a) * r) for r in (0, pad["radius"] / 2, pad["radius"]) for a in range(12)]
        spreads.append(max(values) - min(values))
        if max(values) - min(values) > 1 or abs(values[0] - pad["y"]) > 1:
            bad.append(f"{pad['id']}: {min(values):.1f} to {max(values):.1f}, plan {pad['y']}")
        for island in P["ISLANDS"]:
            if math.hypot(island["at"][0] - pad["x"], island["at"][2] - pad["z"]) < island["radius"] + pad["radius"] + 8 and not island.get("moves"):
                bad.append(f"{pad['id']}: {island['id']} is in the way")
        for bridge in P["BRIDGES"]:
            if polyline(pad["x"], pad["z"], bridge["points"])[0] < pad["radius"] + 12:
                bad.append(f"{pad['id']}: {bridge['id']} is in the way")
        for mark in P["LANDMARK_SLOTS"]:
            if math.hypot(mark["at"][0] - pad["x"], mark["at"][2] - pad["z"]) < pad["radius"] + mark["radius"] + 10:
                bad.append(f"{pad['id']}: {mark['id']} is in the way")
    report(3 <= len(spreads) <= 4 and not bad, "Landing pads", f"{len(spreads)} pads, uneven by at most {max(spreads):.1f}", bad)


def check_high_things():
    bad, clearance = [], 1e9
    for bridge in P["BRIDGES"]:
        line = samples(bridge["points"])
        for x, y, z in line[3:-3]:
            room = y - height(x, z)
            if room < -0.5:
                bad.append(f"{bridge['id']}: {-room:.1f} below the ground at ({x:.0f}, {z:.0f})")
                break
    loop = next(p for p in P["PATHS"] if p.get("loop"))
    for x, y, z in walked(loop):
        for bridge in P["BRIDGES"]:
            d, deck = polyline(x, z, bridge["points"])
            if not bridge.get("loop") and d < bridge["width"] / 2 + 3:
                clearance = min(clearance, deck - y)
                if deck - y < 10:
                    bad.append(f"{bridge['id']}: only {deck - y:.0f} above the round at ({x:.0f}, {z:.0f})")
    for toy in P["TOYS"]:
        if toy["kind"] == "tube":
            line = samples(toy["points"])
            for x, y, z in line[2:-2]:
                if y < height(x, z) - 0.5:
                    bad.append(f"{toy['id']}: {height(x, z) - y:.1f} below the ground at ({x:.0f}, {y:.0f}, {z:.0f})")
                    break
            for x, y, z in walked(loop):
                d, tube = polyline(x, z, toy["points"])
                if d < 6 and tube - y < 8:
                    bad.append(f"{toy['id']}: {tube - y:.0f} above the round at ({x:.0f}, {z:.0f})")
                    break
        if "from" in toy:
            for key in ("from", "to"):
                if not stands(*toy[key], 4):
                    bad.append(f"{toy['id']}: {key} {toy[key]} floats, floors {[f if isinstance(f, tuple) else round(f) for f in floors(toy[key][0], toy[key][2])]}")
    for island in P["ISLANDS"]:
        if island["at"][1] - height(island["at"][0], island["at"][2]) < 12:
            bad.append(f"{island['id']}: too close to the ground, {height(island['at'][0], island['at'][2]):.0f}")
    report(not bad, "Bridges, tubes, toys, islands", f"{len(P['BRIDGES'])} bridges, {len(P['TOYS'])} toys, {len(P['ISLANDS'])} floating pieces, least room above the round {clearance:.0f}", bad)


def check_rail():
    rail = P["GEM_RAIL"]
    line = samples(rail["points"])
    bad, room = [], 1e9
    for x, y, z in line:
        gap = y - height(x, z)
        room = min(room, gap)
        if gap < 1.5:
            bad.append(f"{gap:.1f} above the ground at ({x:.0f}, {z:.0f})")
        for bridge in P["BRIDGES"]:
            d, deck = polyline(x, z, bridge["points"])
            if d < bridge["width"] / 2 + 3 and -3 < y - deck < 1 or d < bridge["width"] / 2 + 3 and 0 <= deck - y < 9:
                bad.append(f"hits {bridge['id']} at ({x:.0f}, {y:.0f}, {z:.0f}), deck {deck:.0f}")
        for mark in P["LANDMARK_SLOTS"]:
            if math.hypot(x - mark["at"][0], z - mark["at"][2]) < mark["radius"] + 4:
                bad.append(f"hits {mark['id']}")
    angle = steepest(line)[0]
    if angle > 25:
        bad.append(f"{angle:.0f} degrees at {steepest(line)[1]}")
    seconds = length3(line) / rail["speed"] + len(rail["stops"]) * rail["wait"]
    if {s["district"] for s in rail["stops"]} != set(DISTRICTS):
        bad.append("not every district has a stop")
    for stop in rail["stops"]:
        if polyline(stop["at"][0], stop["at"][2], rail["points"])[0] > 1.5:
            bad.append(f"stop {stop['name']} is not on the rail")
        if abs(stop["at"][1] - height(stop["at"][0], stop["at"][2])) > 16:
            bad.append(f"stop {stop['name']}: rail {stop['at'][1]:.0f}, ground {height(stop['at'][0], stop['at'][2]):.0f}")
    report(not bad, "Gem pod rail", f"{length3(line):.0f} studs, {seconds:.0f} s a round, steepest {angle:.0f} degrees, least room {room:.1f}", bad)


def sees(eye, target):
    for i in range(1, 60):
        t = i / 60
        x, y, z = (a + (b - a) * t for a, b in zip(eye, target))
        if math.hypot(x - target[0], z - target[2]) < 26:
            return True
        if inside(x, z) and height(x, z) > y:
            return False
    return True


def check_sight():
    heart = (-8, 120, -64)
    loop = [p for i, p in enumerate(walked(next(p for p in P["PATHS"] if p.get("loop")))) if i % 8 == 0]
    share = sum(sees((x, y + 5, z), heart) for x, y, z in loop) / len(loop)
    every = [c for c in FIELD if c[0] % 20 == 0 and c[1] % 20 == 0]
    away = [c for c in every if not sees((c[0], FIELD[c] + 5, c[1]), heart)]
    overall = 1 - len(away) / len(every)
    tops = [(m["at"][0], m["at"][1] + m["height"] - 8, m["at"][2]) for m in P["LANDMARK_SLOTS"]]
    hidden = [c for c in away if not any(sees((c[0], FIELD[c] + 5, c[1]), top) for top in tops)]
    guided = 1 - len(hidden) / len(every)
    pads = all(sees((p["x"], p["y"] + 5, p["z"]), heart) for p in P["LANDING_PADS"])
    report(share >= 0.95 and overall >= 0.8 and guided >= 0.97 and pads, "Sight of the Star Heart (y 120, terrain only)",
           f"{share:.0%} of the main round, {overall:.0%} of the open ground, {guided:.0%} see it or another landmark, all pads {'yes' if pads else 'NO'}", hidden)


def things():
    """Everything that reacts, as (x, y, z). y may be None = on the ground."""
    out = []
    for name in ("REACTIVE", "SHARDS", "SCENE_ANCHORS", "HIDEOUTS", "CATCH_SPOTS", "SELL_POINTS"):
        for item in P[name]:
            out.append((item["x"], item["z"], item.get("y")))
    for toy in P["TOYS"]:
        out += [(p[0], p[-1], p[1] if len(p) == 3 else None) for p in ([toy["from"], toy["to"]] if "from" in toy else [toy["points"][0], toy["points"][-1]])]
    for who in P["RESIDENT_ROUTES"]:
        first = who["stops"][0]
        out.append((first[0], first[-1], first[1] if len(first) == 3 else None))
    out += [(s["at"][0], s["at"][2], None) for s in P["GEM_RAIL"]["stops"]]
    return out


def check_life():
    bad = []
    near = [(x, z) for x, z, y in things() if y is None or abs(y - height(x, z)) < 8]
    points = [(x, z) for x in range(-300, 301, 20) for z in range(-300, 301, 20) if inside(x, z) and border_distance(x, z) > 10]
    far = []
    for x, z in points:
        d = min(math.hypot(x - a, z - b) for a, b in near)
        if d > 30:
            far.append((x, z, round(d)))
    report(not far, "Something to do", f"{len(points)} points in a 20 stud grid, {len(points) - len(far)} have something that reacts within 30 studs", far)
    if "--fill" in sys.argv:
        fill(near, points)
    line = walked(next(p for p in P["PATHS"] if p.get("loop")))
    gap = longest = 0.0
    seen = set()
    all_places = near + [(m["at"][0], m["at"][2]) for m in P["LANDMARK_SLOTS"]]
    for a, b in zip(line, line[1:]):
        gap += math.dist(a, b)
        new = {p for p in all_places if math.hypot(p[0] - b[0], p[1] - b[2]) < 25} - seen
        if new:
            seen |= new
            longest, gap = max(longest, gap), 0.0
    if longest / SPEED > 5:
        bad.append(f"{longest:.0f} studs without anything new")
    for name, least in (("HIDEOUTS", 3), ("SCENE_ANCHORS", 4), ("SET_PIECES", 3)):
        for district in DISTRICTS:
            count = sum(1 for item in P[name] if item["district"] == district)
            if count < least:
                bad.append(f"{name}: {district} has {count}, needs {least}")
    if not 12 <= len(P["RESIDENT_ROUTES"]) <= 14:
        bad.append("residents: 12 to 14")
    report(not bad, "Life", f"longest stretch of the round without anything new {longest / SPEED:.1f} s (rule 5), {len(P['SCENE_ANCHORS'])} scenes, "
           f"{len(P['HIDEOUTS'])} hideouts, {len(P['SET_PIECES'])} set pieces, {len(P['RESIDENT_ROUTES'])} residents, {len(P['WILD_ZONES'])} wild zones", bad)


def fill(near, points):
    """Suggests places for REACTIVE until nothing is farther than 28 studs."""
    near, found = list(near), []
    while True:
        open_points = [p for p in points if min(math.hypot(p[0] - a, p[1] - b) for a, b in near) > 28]
        if not open_points:
            break
        best = max(points, key=lambda c: sum(math.hypot(c[0] - p[0], c[1] - p[1]) <= 28 for p in open_points))
        near.append(best)
        found.append(best)
    print("       fill:", found)


def check_places():
    bad = []
    for name in ("SCENE_ANCHORS", "WILD_ZONES", "SHARDS", "CAPSULES", "HIDEOUTS", "SET_PIECES", "SELL_POINTS", "SIGHTINGS", "REACTIVE", "METEORS"):
        for item in P[name]:
            label = f"{name} {item.get('id', '')} ({item['x']:.0f}, {item['z']:.0f})"
            if not inside(item["x"], item["z"]) or border_distance(item["x"], item["z"]) < 5:
                bad.append(label + ": at or outside the border")
            if "y" in item and item.get("act") != "float" and not stands(item["x"], item["y"], item["z"], 3):
                bad.append(label + f": y {item['y']}, floors {[f if isinstance(f, tuple) else round(f) for f in floors(item['x'], item['z'])]}")
    for who in P["RESIDENT_ROUTES"]:
        for stop in who["stops"]:
            if len(stop) == 3 and not stands(*stop, 2):
                bad.append(f"resident {who['id']}: {stop}, floors {[f if isinstance(f, tuple) else round(f) for f in floors(stop[0], stop[2])]}")
    for item in P["SIGHTINGS"]:
        water = [w for w in P["WATER"] if w["kind"] == "pool" and math.hypot((item["x"] - w["at"][0]) / w["rx"], (item["z"] - w["at"][2]) / w["rz"]) < 0.5]
        if water:
            continue
        center = height(item["x"], item["z"])
        uneven = max(abs(height(item["x"] + math.sin(a) * 9, item["z"] + math.cos(a) * 9) - center) for a in range(12))
        if uneven > 4:
            bad.append(f"sighting ({item['x']:.0f}, {item['z']:.0f}): uneven by {uneven:.1f}")
    for name, reach, most in (("SCENE_ANCHORS", 8, 5), ("WILD_ZONES", 9, 9), ("METEORS", 0, 0)):
        for item in P[name]:
            if "y" not in item and reach:
                center = height(item["x"], item["z"])
                uneven = max(abs(height(item["x"] + math.sin(a) * reach, item["z"] + math.cos(a) * reach) - center) for a in range(12))
                if uneven > most:
                    bad.append(f"{item['id']}: ground differs by {uneven:.0f} within {reach} studs")
    report(not bad, "Places", "scenes, wild zones, shards, capsules, sightings and residents stand on something", bad)


def check_escape():
    """Falling is harmless, so nobody may get stuck: from every open cell there is a way back to the spawn.
    Walking up works to 50 degrees here (stricter than Roblox), down always; bridges, lifts and pads count as links."""
    limit = math.tan(math.radians(50)) * STEP
    links = {}

    def link(a, b):
        links.setdefault(b, set()).add(a)  # backwards

    def cell(x, z):
        return round(x / STEP) * STEP, round(z / STEP) * STEP

    for c in FIELD:
        for dx, dz in ((STEP, 0), (-STEP, 0), (0, STEP), (0, -STEP)):
            other = (c[0] + dx, c[1] + dz)
            if other in FIELD and FIELD[other] - FIELD[c] <= limit:
                link(c, other)
    ways = [(b["id"], samples(b["points"])) for b in P["BRIDGES"]]
    ways += [(p["name"], walked(p)) for p in P["PATHS"]]
    for name, line in ways:  # a walkway is a chain of its own cells, joined to the ground where it lies on it
        nodes = [(name, i) for i in range(len(line))]
        for a, b in zip(nodes, nodes[1:]):
            link(a, b)
            link(b, a)
        for node, (x, y, z) in zip(nodes, line):
            c = cell(x, z)
            if c in FIELD:
                if abs(height(x, z) - y) < 4:
                    link(c, node)
                    link(node, c)
                elif y > height(x, z):
                    link(node, c)
    for toy in P["TOYS"]:
        if "from" in toy and toy["kind"] != "glide":
            a, b = toy["from"], toy["to"]
            ends = []
            for x, y, z in (a, b):
                c = cell(x, z)
                if abs(height(x, z) - y) < 4 and c in FIELD:
                    ends.append(c)
                else:
                    near = [(math.dist((x, y, z), p), (n, i)) for n, line in ways for i, p in enumerate(line)]
                    ends.append(min(near)[1] if min(near)[0] < 14 else (toy["id"], y))
            link(ends[0], ends[1])
            if isinstance(ends[1][0], str) and ends[1] == (toy["id"], b[1]) and cell(b[0], b[2]) in FIELD:
                link(ends[1], cell(b[0], b[2]))  # jump down from an island
    home = cell(P["SPAWN"]["x"], P["SPAWN"]["z"])
    seen, todo = {home}, [home]
    while todo:
        for before in links.get(todo.pop(), ()):
            if before not in seen:
                seen.add(before)
                todo.append(before)
    stuck = [c for c in FIELD if c not in seen]
    report(not stuck, "No traps", f"from {len(FIELD) - len(stuck)} of {len(FIELD)} cells there is a way back to the spawn without climbing over 50 degrees", stuck)


def check_lights():
    lights = [light["at"] for light in P["LIGHTS"]]
    worst = max((sum(math.dist((x, FIELD[x, z] + 5, z), at) <= 200 for at in lights), (x, z)) for x, z in FIELD if x % 20 == 0 and z % 20 == 0)
    report(worst[0] <= 12, "Light budget", f"{len(lights)} lights, at most {worst[0]} within 200 studs at {worst[1]} (rule 12)")


def check_water():
    bad = []
    for w in P["WATER"]:
        if w["kind"] == "pool":
            x, y, z = w["at"]
            ground = min(floors(x + 0.0, z), key=lambda f: abs((f if not isinstance(f, tuple) else 1e9) - y + 1)) if w["id"] in ("glow_puddle", "drip_lake") else height(x, z)
            if w["id"] not in ("moonwell",) and not -1 <= y - ground <= 4:
                bad.append(f"{w['id']}: water {y}, ground {ground:.1f}")
        if w["kind"] == "stream" and w["id"] != "under_river":
            for x, y, z in samples(w["points"], 6)[1:-1]:
                if not -1.5 <= y - height(x, z) <= 6:
                    bad.append(f"{w['id']}: water {y:.0f}, ground {height(x, z):.0f} at ({x:.0f}, {z:.0f})")
                    break
    for lane in P["TRAFFIC"]:
        for x, y, z in lane.get("points", ()) if lane["kind"] in ("jelly", "boat") else ():
            room = y - height(x, z) if lane["kind"] == "jelly" else 9 if stands(x, y, z, 2.5) else 0
            if room < 8:
                bad.append(f"{lane['id']}: too low at ({x:.0f}, {y:.0f}, {z:.0f}), ground {height(x, z):.0f}")
    river = next(w for w in P["WATER"] if w["id"] == "under_river")
    for x, y, z in samples(river["points"], 6):
        hollow = cave_at(CAVES["river"], x, z) or cave_at(CAVES["root_hall"], x, z)
        if not hollow and height(x, z) > y - 0.5 and inside(x, z):
            bad.append(f"under_river: rock at ({x:.0f}, {z:.0f}), ground {height(x, z):.0f}")
    drop = P["WATER"][0]["at"][1] - next(w for w in P["WATER"] if w["id"] == "geode_gate")["to"][1]
    report(not bad, "Water and traffic", f"{len(P['WATER'])} pieces, one system from y {P['WATER'][0]['at'][1]:.0f} down {drop:.0f} studs into the mist", bad)


# Output -------------------------------------------------------------------------------------------------------------


def picture():
    size, scale = 340, 2  # pixels per half axis, half studs
    stops = [(-50, (24, 60, 110)), (-34, (50, 170, 210)), (0, (70, 58, 130)), (28, (104, 82, 178)), (48, (150, 116, 220)), (70, (200, 160, 246)), (98, (255, 210, 236)), (128, (255, 255, 255))]
    pixels = []
    paths = [(path["points"], path["width"] / 2 / 1, (255, 226, 150) if path.get("loop") else (206, 196, 240)) for path in P["PATHS"] if not path.get("cave")]
    caves = [cave for cave in P["CAVES"] if cave["kind"] != "shaft"]
    count = size * 2 // 2 * 2
    for row in range(count):
        z = (row - count / 2 + 0.5) * (2 * size / count)
        line = bytearray([0])
        for col in range(count):
            x = (col - count / 2 + 0.5) * (2 * size / count)
            h = height(x, z)
            tone = stops[0][1] if h <= stops[0][0] else stops[-1][1]
            for (a, one), (b, two) in zip(stops, stops[1:]):
                if a <= h <= b:
                    t = (h - a) / (b - a)
                    tone = tuple(p + (q - p) * t for p, q in zip(one, two))
                    break
            light = 1 + max(min(((h - height(x - 3, z - 3)) / 6) * 0.45, 0.5), -0.55)
            color = [c * light for c in tone] if inside(x, z) else [c * 0.25 for c in tone]
            for points, half, paint in paths:
                if min(segment(x, z, a, b)[0] for a, b in zip(points, points[1:])) < half * 0.7:
                    color = [c * 0.35 + p * 0.65 for c, p in zip(color, paint)]
            for pool in P["WATER"]:
                if pool["kind"] == "pool" and pool["at"][1] > h and math.hypot((x - pool["at"][0]) / pool["rx"], (z - pool["at"][2]) / pool["rz"]) < 1:
                    color = [90, 214, 240]
            for cave in caves:  # outline of what lies below, dotted
                if (row + col) % 4 == 0 and inside(x, z) and cave_at(cave, x, z):
                    color = [c * 0.6 + p * 0.4 for c, p in zip(color, (96, 240, 226))]
            for bridge in P["BRIDGES"]:
                if polyline(x, z, bridge["points"])[0] < 2:
                    color = [255, 255, 255]
            if len(P["GEM_RAIL"]["points"]) > 1 and polyline(x, z, P["GEM_RAIL"]["points"])[0] < 1:
                color = [255, 120, 200]
            for island in P["ISLANDS"]:
                if not island.get("moves") and abs(math.hypot(x - island["at"][0], z - island["at"][2]) - island["radius"]) < 1.2:
                    color = [255, 200, 120]
            for pad in P["LANDING_PADS"]:
                if abs(math.hypot(x - pad["x"], z - pad["z"]) - pad["radius"]) < 1.5:
                    color = [120, 255, 170]
            for mark in P["LANDMARK_SLOTS"]:
                if math.hypot(x - mark["at"][0], z - mark["at"][2]) < 5:
                    color = [255, 80, 150]
            for spot in P["CATCH_SPOTS"]:
                if abs(math.hypot(x - spot["x"], z - spot["z"]) - spot["radius"]) < 1.3:
                    color = [255, 214, 90]
            line += bytes(int(min(max(c, 0), 255)) for c in color)
        pixels.append(bytes(line))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", count, count, 8, 2, 0, 0, 0)
    IMAGE.parent.mkdir(parents=True, exist_ok=True)
    IMAGE.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(b"".join(pixels), 9)) + chunk(b"IEND", b""))
    print(f"       {IMAGE.relative_to(ROOT)}: {count}x{count}, north is up, 1 pixel = 1 stud")


CENTERS = {"camp": (0, 0, 80), "lantern": (-205, -10, 85), "prism": (180, -170, 100), "springs": (215, 60, 90), "gorge": (-180, -210, 90), "starfall": (10, 230, 110)}


def profile():
    for name, (x, z, radius) in CENTERS.items():
        values = sorted(h for (a, b), h in FIELD.items() if math.hypot(a - x, b - z) <= radius)
        cut = [values[int(q * (len(values) - 1))] for q in (0, 0.1, 0.5, 0.9, 1)]
        print(f"{name}: lowest {cut[0]:.0f}, 10% {cut[1]:.0f}, middle {cut[2]:.0f}, 90% {cut[3]:.0f}, highest {cut[4]:.0f}")
        for axis in ("west-east", "north-south"):
            row = [height(x + d, z) if axis == "west-east" else height(x, z + d) for d in range(-int(radius), int(radius) + 1, 20) if inside(*((x + d, z) if axis == "west-east" else (x, z + d)))]
            print(f"  {axis}: " + " ".join(f"{v:.0f}" for v in row))


def listing():
    for name in ("SCENE_ANCHORS", "WILD_ZONES", "HIDEOUTS", "SET_PIECES", "SELL_POINTS", "SHARDS", "CAPSULES", "SIGHTINGS", "METEORS", "REACTIVE"):
        print(name)
        for item in P[name]:
            if "y" not in item:
                print(f"  {item.get('id', item.get('district', item.get('what', '')))} ({item['x']:.0f}, {height(item['x'], item['z']):.1f}, {item['z']:.0f})")


def main():
    if "--profile" in sys.argv:
        return profile()
    if "--list" in sys.argv:
        return listing()
    for check in (check_relief, check_stacks, check_paths, check_spots, check_landmarks, check_caves, check_pads, check_high_things, check_rail, check_water, check_sight, check_life, check_places, check_escape, check_lights):
        check()
    if "--no-image" not in sys.argv:
        picture()
    print("RESULT: " + ("all checks passed" if not FAILED else f"{len(FAILED)} failed: " + ", ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
