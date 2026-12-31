"""Checks world/Lake3Plan.luau (Frost Lake, version 3) against the hard rules and draws a height map.

  python3 tools/lake3_check.py               all checks, writes docs/bilder/lake3-hoehen.png
  python3 tools/lake3_check.py --no-image    checks only
  python3 tools/lake3_check.py --map         also prints the ASCII overview map

Standard library only. The plan file is parsed, not copied, so there is one source of numbers. This is arithmetic on
the blueprint: it does not know voxels, props, cameras or frame rate. Exit code 1 if a rule fails.
"""

import math
import os
import re
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, "world", "Lake3Plan.luau")
IMAGE = os.path.join(ROOT, "docs", "bilder", "lake3-hoehen.png")
DISTRICTS = ("harbor", "fjord", "owl", "crown", "ridge", "slopes")

# The plan file ------------------------------------------------------------------------------------------------------

TOKEN = re.compile(r'\s+|--[^\n]*|(?P<num>-?\d+\.?\d*)|(?P<str>"[^"]*")|(?P<name>[A-Za-z_][\w.]*)|(?P<op>[{}(),=])')


def parse(text: str) -> dict:
    """Every `Plan.NAME = <literal>` at the start of a line. v2/v3 become tuples, C.name stays a string."""
    plan = {}
    for start in re.finditer(r"^Plan\.(\w+) = ", text, re.M):
        tokens, at, depth = [], start.end(), 0
        while True:
            match = TOKEN.match(text, at)
            if not match:
                raise SystemExit(f"cannot read {start[1]} near: {text[at:at + 60]!r}")
            at = match.end()
            if match.lastgroup is None:
                if depth == 0 and tokens:
                    break
                continue
            tokens.append((match.lastgroup, match[0]))
            depth += (match[0] in ("{", "(")) - (match[0] in ("}", ")"))
            if depth == 0 and (len(tokens) > 1 or match.lastgroup != "name") and tokens[-1][1] != "(":
                break
        value, used = expression(tokens, 0)
        assert used == len(tokens), start[1]
        plan[start[1]] = value
    return plan


def expression(tokens: list, i: int):
    kind, word = tokens[i]
    if kind == "num":
        return float(word), i + 1
    if kind == "str":
        return word[1:-1], i + 1
    if kind == "name":
        if i + 1 < len(tokens) and tokens[i + 1][1] == "(":
            values, i = [], i + 2
            while tokens[i][1] != ")":
                value, i = expression(tokens, i)
                values.append(value)
                i += tokens[i][1] == ","
            return tuple(values), i + 1
        return {"true": True, "false": False}.get(word, word), i + 1
    assert word == "{", word
    keyed, plain, i = {}, [], i + 1
    while tokens[i][1] != "}":
        if tokens[i][0] == "name" and tokens[i + 1][1] == "=":
            keyed[tokens[i][1]], i = expression(tokens, i + 2)
        else:
            value, i = expression(tokens, i)
            plain.append(value)
        i += tokens[i][1] == ","
    return (keyed or plain), i + 1


# Heights ------------------------------------------------------------------------------------------------------------


def ss(a: float, b: float, v: float) -> float:
    t = min(max((v - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def segment(x, z, x1, z1, x2, z2):
    dx, dz = x2 - x1, z2 - z1
    t = min(max(((x - x1) * dx + (z - z1) * dz) / ((dx * dx + dz * dz) or 1e-9), 0.0), 1.0)
    return math.hypot(x - x1 - dx * t, z - z1 - dz * t), t


def nearest(points, x, z):
    """Distance to a polyline of (x, y, z) and its height there."""
    best, y = 1e9, 0.0
    for a, b in zip(points, points[1:]):
        d, t = segment(x, z, a[0], a[2], b[0], b[2])
        if d < best:
            best, y = d, a[1] + (b[1] - a[1]) * t
    return best, y


def inside(points, x, z) -> bool:
    result, (px, pz) = False, points[-1]
    for qx, qz in points:
        if (qz > z) != (pz > z) and x < (px - qx) * (z - qz) / (pz - qz) + qx:
            result = not result
        px, pz = qx, qz
    return result


def outside_polygon(points, x, z) -> float:
    d = min(segment(x, z, *a, *b)[0] for a, b in zip(points, points[1:] + points[:1]))
    return -d if inside(points, x, z) else d


def reach(shape):
    """Bounding box in which a shape does anything."""
    k = shape["kind"]
    if k == "cliff":
        m, xs, zs = shape["grow"] + shape["edge"], [p[0] for p in shape["points"]], [p[1] for p in shape["points"]]
    elif k in ("ridge", "canyon", "trail"):
        m, xs, zs = shape["width"] / 2 + shape["edge"], [p[0] for p in shape["points"]], [p[2] for p in shape["points"]]
    elif k == "ramp":
        m, xs, zs = shape["width"] / 2 + 4, [shape["x1"], shape["x2"]], [shape["z1"], shape["z2"]]
    elif k == "spire":
        m, xs, zs = shape["r"], [shape["x"]], [shape["z"]]
    else:
        small, edge = min(shape["rx"], shape["rz"]), shape.get("edge", 0)
        mx, mz = shape["rx"] * (1 + edge / small), shape["rz"] * (1 + edge / small)
        return shape["x"] - mx, shape["x"] + mx, shape["z"] - mz, shape["z"] + mz
    return min(xs) - m, max(xs) + m, min(zs) - m, max(zs) + m


def ellipse(s, x, z):
    return (math.hypot((x - s["x"]) / s["rx"], (z - s["z"]) / s["rz"]) - 1) * min(s["rx"], s["rz"])


def apply(s: dict, h: float, x: float, z: float) -> float:
    k = s["kind"]
    if k == "mound":
        return h + s["height"] * (1 - ss(0, 1, math.hypot((x - s["x"]) / s["rx"], (z - s["z"]) / s["rz"])))
    if k == "ramp":
        side, t = segment(x, z, s["x1"], s["z1"], s["x2"], s["z2"])
        return h + (s["y1"] + (s["y2"] - s["y1"]) * t - h) * (1 - ss(s["width"] / 2, s["width"] / 2 + 4, side))
    if k == "spire":
        w = max(0.0, 1 - math.hypot(x - s["x"], z - s["z"]) / s["r"]) ** s["power"]
        return max(h, s["from"] + (s["top"] - s["from"]) * w) if w > 0 else h
    if k == "cliff":
        w = 1 - ss(0, s["edge"], outside_polygon(s["points"], x, z) - s["grow"])
        return max(h, h + (s["top"] - h) * w)
    if k in ("ridge", "canyon", "trail"):
        d, y = nearest(s["points"], x, z)
        new = h + (y - h) * (1 - ss(s["width"] / 2, s["width"] / 2 + s["edge"], d))
        return max(h, new) if k == "ridge" else min(h, new) if k == "canyon" else new
    w = 1 - ss(0, s["edge"], ellipse(s, x, z))
    if k == "plateau":
        return h + (s["top"] - h) * w
    if k == "basin":
        return min(h, h + (s["floor"] - h) * w)
    if k == "swell":
        q = 2 * math.pi / s["wave"]
        return h + w * s["amp"] * math.sin(q * x + 1.7 * math.sin(0.41 * q * z)) * math.cos(0.77 * q * z + 1.3 * math.sin(0.37 * q * x))
    if k == "terrace":
        n = math.floor(h / s["step"])
        return h + (s["step"] * (n + ss(1 - s["soft"], 1, h / s["step"] - n)) - h) * w
    raise SystemExit("unknown shape " + k)


class World:
    def __init__(self, plan: dict):
        self.plan = plan
        trails = [dict(kind="trail", points=p["points"], width=p["width"], edge=p.get("edge", 6)) for p in plan["PATHS"] if "on" not in p]
        self.shapes = [(s, reach(s)) for s in plan["SHAPES"] + trails + plan["SHAPES_LATE"]]
        self.border = [(p["x"], p["z"]) for p in plan["BORDER"]]
        self.memo = {}

    def ground(self, x, z) -> float:
        key = (x, z)
        if key not in self.memo:
            h = self.plan["BASE"]
            for s, (x1, x2, z1, z2) in self.shapes:
                if x1 <= x <= x2 and z1 <= z <= z2:
                    h = apply(s, h, x, z)
            self.memo[key] = h
        return self.memo[key]

    def in_border(self, x, z, margin=0.0) -> bool:
        return outside_polygon(self.border, x, z) <= -margin

    def is_ice(self, x, z) -> bool:
        return self.ground(x, z) < 0 and any(math.hypot((x - f["x"]) / f["rx"], (z - f["z"]) / f["rz"]) <= 1 for f in self.plan["ICE_FIELDS"])

    def berg(self, x, z):
        for b in self.plan["ICEBERGS"]:
            d = math.hypot(x - b["x"], z - b["z"])
            if d <= b["radius"]:
                return b["top"] * min(1.0, (b["radius"] - d) / (b["radius"] * 0.25))
        return None

    def surface(self, x, z) -> float:
        """What one stands on out in the open: berg, ice or ground."""
        berg = self.berg(x, z)
        if berg is not None:
            return berg
        return self.plan["ICE_TOP"] if self.is_ice(x, z) else self.ground(x, z)

    def hollow_floors(self, x, z):
        """(floor, roof, id) of every cave and tube above or below this point."""
        found = []
        for c in self.plan["CAVES"] + [dict(t, kind="tunnel") for t in self.plan["UNDER_ICE"]]:
            if c["kind"] == "dome":
                d = math.hypot((x - c["x"]) / c["rx"], (z - c["z"]) / c["rz"])
                if d < 0.94:
                    found.append((c["floor"], c["floor"] + c["ry"] * math.sqrt(1 - d * d), c["id"]))
            elif c["kind"] == "tunnel":
                for a, b in zip(c["points"], c["points"][1:]):
                    d, t = segment(x, z, a[0], a[2], b[0], b[2])
                    if d <= c["width"] / 2 - 1:
                        y = a[1] + (b[1] - a[1]) * t
                        found.append((y, y + c["height"], c["id"]))
        for r in self.plan["UNDER_ICE_ROOMS"]:
            if math.hypot(x - r["x"], z - r["z"]) < r["radius"]:
                found.append((r["floor"], r["floor"] + r["height"], r["id"]))
        return found

    def deck_floors(self, x, z):
        found = []
        for a in self.plan["ARCHES"]:
            d, y = nearest(a["points"], x, z)
            if d <= a["width"] / 2:
                found.append((y, a["id"]))
        for i in self.plan["ISLANDS"]:
            if math.hypot(x - i["x"], z - i["z"]) <= i["radius"]:
                found.append((i["top"], i["id"]))
        for m in self.plan.get("LANDMARK_SLOTS", []):
            for deck in m.get("decks", []):
                if math.hypot(x - m["x"], z - m["z"]) <= deck["radius"]:
                    found.append((deck["y"], m["id"]))
        return found

    def levels(self, x, z):
        """Every floor above this point with at least 9 studs of room between two of them."""
        floors = [f for f, _, _ in self.hollow_floors(x, z)] + [y for y, _ in self.deck_floors(x, z)] + [self.surface(x, z)]
        kept = []
        for y in sorted(floors):
            if not kept or y - kept[-1] >= 9:
                kept.append(y)
        return kept


# Checks -------------------------------------------------------------------------------------------------------------


def grid(step, box=310):
    n = int(box // step)
    return [(i * step, j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)]


def along(points, step=4.0):
    """Points every `step` studs on a polyline: (x, y, z, distance from the start)."""
    out, done = [], 0.0
    for a, b in zip(points, points[1:]):
        length = math.hypot(b[0] - a[0], b[2] - a[2])
        n = max(1, round(length / step))
        out += [(*(a[i] + (b[i] - a[i]) * k / n for i in range(3)), done + length * k / n) for k in range(n)]
        done += length
    return out + [(*points[-1], done)]


def length_of(points) -> float:
    return sum(math.dist(a[:1] + a[2:], b[:1] + b[2:]) for a, b in zip(points, points[1:]))


class Report:
    def __init__(self):
        self.failed = 0

    def line(self, good, name, text):
        self.failed += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: {text}")


def on_plaza(plan, x, z) -> bool:
    p = plan["PLAZA"]
    return abs(x - p["x"]) <= p["rx"] and abs(z - p["z"]) <= p["rz"]


def check(world: World, report: Report):
    plan = world.plan
    cells = [(x, z) for x, z in grid(5) if world.in_border(x, z)]
    heights = {p: world.ground(*p) for p in cells}
    ice = {p for p in cells if world.is_ice(*p)}

    # 1 relief
    low, high = min(heights.values()), max(heights.values())
    report.line(high - low >= 160, "relief", f"ground from y {low:.0f} to y {high:.0f} = {high - low:.0f} studs (rule 160)")
    floors = [p[1] for t in plan["UNDER_ICE"] for p in t["points"]]
    tops = [y for a in plan["ARCHES"] for _, y, _ in a["points"]]
    report.line(max(tops) - min(floors) >= 160, "reachable relief", f"from y {min(floors):.0f} (tube) to y {max(tops):.0f} (deck) = {max(tops) - min(floors):.0f} studs")
    print(f"     size: {len(cells) * 25:,} square studs inside the border, {len(ice) * 25:,} of them ice ({100 * len(ice) / len(cells):.0f} %)")

    # 2 flat areas
    flat, tested = [], 0
    for x, z in grid(10):
        window = [(x + i, z + j) for i in range(0, 55, 5) for j in range(0, 55, 5)]
        if any(p not in heights for p in window):
            continue
        land = [heights[p] for p in window if p not in ice and not on_plaza(plan, *p)]
        if len(land) < 0.75 * len(window):
            continue
        tested += 1
        if max(land) - min(land) < 4:
            flat.append((x + 25, z + 25, round(max(land) - min(land), 1)))
    report.line(not flat, "no flat 50x50 field", f"{tested} fields on land tested, {len(flat)} with less than 4 studs of relief {flat[:6]}")

    low_land = [p for p in cells if heights[p] < 0.5 and p not in ice and not any(world.is_ice(p[0] + i, p[1] + j) for i in (-10, 0, 10) for j in (-10, 0, 10))]
    report.line(not low_land, "no hole in the land", f"{len(low_land)} land cells away from the lake lie below the ice {low_land[:6]}")

    # 3 the ice is never empty
    things = [(b["x"], b["z"]) for b in plan["ICEBERGS"] + plan["ICE_HOLES"] + plan["ICE_WINDOWS"]]
    things += [q for r in plan["PRESSURE_RIDGES"] for q in r["points"]]
    things += [(s["x"], s["z"]) for s in plan["LANDMARK_SLOTS"] + plan["CATCH_SPOTS"] + plan["SET_PIECES"] + plan["REACTIVES"] if (round(s["x"] / 5) * 5, round(s["z"] / 5) * 5) in ice]
    empty, tested = [], 0
    for x, z in grid(10):
        if all((x + i, z + j) in ice for i in range(0, 85, 10) for j in range(0, 85, 10)):
            tested += 1
            if not any(x <= a <= x + 80 and z <= b <= z + 80 for a, b in things):
                empty.append((x + 40, z + 40))
    report.line(not empty, "no empty 80x80 ice", f"{tested} fields of pure ice tested, {len(empty)} without a feature {empty[:5]}")

    # 4 three levels
    bad = []
    for s in plan["STACKS"]:
        found = world.levels(s["x"], s["z"])
        good = len(found) >= 3 and all(any(abs(y - f) <= 2.5 for f in found) for y in s["levels"])
        if not good:
            bad.append((s["id"], [round(f) for f in found]))
    report.line(len(plan["STACKS"]) - len(bad) >= 5 and not bad, "three stacked levels", f"{len(plan['STACKS']) - len(bad)} of {len(plan['STACKS'])} places found by calculation (rule 5) {bad}")

    # caves need rock above them, tubes need to stay under the ice
    thin = []
    for c in plan["CAVES"]:
        if c["kind"] == "dome":
            for k in range(8):
                x, z = c["x"] + 0.7 * c["rx"] * math.cos(k * math.pi / 4), c["z"] + 0.7 * c["rz"] * math.sin(k * math.pi / 4)
                roof = c["floor"] + c["ry"] * 0.714
                if world.ground(x, z) < roof + 3:
                    thin.append((c["id"], round(x), round(z), round(world.ground(x, z) - roof)))
            if world.ground(c["x"], c["z"]) < c["floor"] + c["ry"] + 3:
                thin.append((c["id"], "top"))
    report.line(not thin, "roof over the caves", f"domes keep 3 studs of ground above them {thin[:6]}")
    poke = []
    for t in plan["UNDER_ICE"]:
        for x, y, z, _ in along(t["points"]):
            if world.is_ice(x, z) and y + t["height"] > -plan["ICE_THICK"]:
                poke.append((t["id"], round(x), round(z), round(y + t["height"])))
    report.line(not poke, "tubes under the ice", f"every roof at y -2 or lower where there is ice above {poke[:4]}")

    # 5 slopes
    worst = []
    for p in plan["PATHS"]:
        samples = along(p["points"])
        ys = [y if p.get("on") in ("cave", "deck") else (world.surface(x, z)) for x, y, z, _ in samples]
        top = (0, 0, 0)
        for i in range(len(samples) - 2):
            run = samples[i + 2][3] - samples[i][3]
            top = max(top, (math.degrees(math.atan2(abs(ys[i + 2] - ys[i]), run)), round(samples[i][0]), round(samples[i][2])))
        worst.append((round(top[0], 1), p["name"], *top[1:]))
    worst.sort(reverse=True)
    report.line(worst[0][0] <= 35, "path slope", f"steepest {worst[0][0]} degrees on {worst[0][1]}, next {[(w[1], w[0]) for w in worst[1:4]]} (rule 35)")
    if worst[0][0] > 35:
        print("    ", [w for w in worst if w[0] > 35])
    other = []
    for t in plan["UNDER_ICE"] + [c for c in plan["CAVES"] if c["kind"] == "tunnel"] + plan["ARCHES"]:
        other += [(round(math.degrees(math.atan2(abs(b[1] - a[1]), math.hypot(b[0] - a[0], b[2] - a[2]))), 1), t["id"]) for a, b in zip(t["points"], t["points"][1:])]
    other.sort(reverse=True)
    report.line(other[0][0] <= 35, "slope of tunnels and bridges", f"steepest {other[0][0]} degrees in {other[0][1]}")
    ends = []
    for a in plan["ARCHES"]:
        if a["kind"] == "deck":
            continue
        for x, y, z in (a["points"][0],) + (() if a.get("free") else (a["points"][-1],)):
            near = [world.surface(x + i, z + j) for i in (-4, 0, 4) for j in (-4, 0, 4)] + [f for f, i in world.deck_floors(x, z) if i != a["id"]]
            if min(abs(y - n) for n in near) > 3:
                ends.append((a["id"], round(x), round(z), y, round(world.surface(x, z))))
    report.line(not ends, "bridges meet the ground", f"both ends of {sum(a['kind'] != 'deck' for a in plan['ARCHES'])} bridges {ends}")

    # 6 the main loop
    loop = sorted((p for p in plan["PATHS"] if "loop" in p), key=lambda p: p["loop"])
    closed = all(math.dist(a["points"][-1], b["points"][0]) < 1 for a, b in zip(loop, loop[1:] + loop[:1]))
    total = sum(length_of(p["points"]) for p in loop)
    icy = sum(length_of(p["points"]) for p in loop if p.get("on") == "ice")
    walk, skate = total / plan["WALK_SPEED"], (total - icy) / plan["WALK_SPEED"] + icy / plan["SKATE_SPEED"]
    report.line(closed and 60 <= walk <= 90, "main loop", f"{total:.0f} studs, {walk:.0f} s walking, {skate:.0f} s with skates on the {icy:.0f} studs of ice (rule 60 to 90)")

    # 7 selling
    texts, late = [], []
    kinds = {b["id"] for b in plan["SELL_POINTS"]}
    for s in plan["CATCH_SPOTS"]:
        route = next(r for r in plan["SELL_ROUTES"] if r["spot"] == s["id"])
        seconds = length_of(route["points"]) / plan["WALK_SPEED"]
        bot = next(b for b in plan["SELL_POINTS"] if b["id"] == route["to"])
        starts = math.dist(route["points"][0], (s["x"], s["y"], s["z"])) <= s["radius"] + 1
        arrives = math.dist(route["points"][-1], (bot["x"], bot["y"], bot["z"])) <= 8
        steep = max(math.degrees(math.atan2(abs(b[1] - a[1]), math.hypot(b[0] - a[0], b[2] - a[2]))) for a, b in zip(route["points"], route["points"][1:]))
        texts.append(f"{s['id']} {seconds:.1f} s")
        if seconds > 15 or not starts or not arrives or steep > 35 or route["to"] not in kinds:
            late.append((s["id"], starts, arrives, round(steep)))
    report.line(not late, "selling", f"{', '.join(texts)} (rule 15) {late}")

    # 8 landmarks
    bad, seen = [], []
    for m in plan["LANDMARK_SLOTS"]:
        ring = [world.surface(m["x"] + m["foot"] * 0.7 * math.cos(a), m["z"] + m["foot"] * 0.7 * math.sin(a)) for a in (k * math.pi / 4 for k in range(8))]
        uneven = max(ring) - min(ring)
        if m.get("natural"):
            uneven = 0
        seen.append(f"{m['id']} {m['height']:.0f}")
        if m["height"] < 70 or uneven > 6 or (not m.get("natural") and abs(world.surface(m["x"], m["z"]) - m["y"]) > 2):
            bad.append((m["id"], round(uneven, 1), round(world.surface(m["x"], m["z"]), 1), m["y"]))
    per = {d: sum(m["d"] == d for m in plan["LANDMARK_SLOTS"]) for d in DISTRICTS}
    report.line(not bad and min(per.values()) >= 1, "landmarks", f"{', '.join(seen)} (rule 70, at least one per district) {bad}")

    # 9 spots
    bad = []
    for s in plan["CATCH_SPOTS"]:
        floors = [f for f, _, _ in world.hollow_floors(s["x"], s["z"])] + [y for y, _ in world.deck_floors(s["x"], s["z"])] + [world.surface(s["x"], s["z"])]
        if not world.in_border(s["x"], s["z"], s["radius"] + 4) or min(abs(f - s["y"]) for f in floors) > 1:
            bad.append((s["id"], [round(f, 1) for f in floors]))
    hidden = sum(s["hidden"] for s in plan["CATCH_SPOTS"])
    report.line(not bad and len(plan["CATCH_SPOTS"]) == 6 and hidden == 2, "catch spots", f"{len(plan['CATCH_SPOTS'])} spots, {hidden} hidden, all inside the border on their floor {bad}")

    # 10 landing pads
    bad = []
    for p in plan["LANDING_PADS"]:
        ring = [world.surface(p["x"] + r * math.cos(a), p["z"] + r * math.sin(a)) for a in (k * math.pi / 6 for k in range(12)) for r in (6, 14)]
        if max(ring) - min(ring) > 1.5 or not world.in_border(p["x"], p["z"], 20) or abs(world.surface(p["x"], p["z"]) - p["y"]) > 1:
            bad.append((p["id"], round(max(ring) - min(ring), 1)))
    report.line(not bad and 3 <= len(plan["LANDING_PADS"]) <= 4, "landing pads", f"{len(plan['LANDING_PADS'])} pads, level on a radius of 14 studs {bad}")

    # 11 everything stands on something and inside the border
    bad, ids = [], set()
    groups = ("SET_PIECES", "HIDEOUTS", "SCENE_ANCHORS", "REACTIVES", "SHARDS", "CAPSULES", "SELL_POINTS", "SIGHTINGS", "WILD_ZONES", "RESIDENTS", "LIGHTS")
    for g in groups:
        for i in plan[g]:
            if (g, i["id"]) in ids:
                bad.append((i["id"], "twice"))
            ids.add((g, i["id"]))
            floors = [f for f, _, _ in world.hollow_floors(i["x"], i["z"])] + [y for y, _ in world.deck_floors(i["x"], i["z"])] + [world.surface(i["x"], i["z"]), world.ground(i["x"], i["z"])]
            if not world.in_border(i["x"], i["z"], 3):
                bad.append((g, i["id"], "border"))
            elif g != "LIGHTS" and min(abs(f - i["y"]) for f in floors) > 2.5:
                bad.append((g, i["id"], i["y"], [round(f) for f in floors]))
    report.line(not bad, "everything on its floor", f"{len(ids)} placed things {bad[:12]}")

    # 12 per district
    need = {"SET_PIECES": 3, "HIDEOUTS": 3, "SCENE_ANCHORS": 4, "SIGHTINGS": 3}
    counts = {g: {d: sum(i["d"] == d for i in plan[g]) for d in DISTRICTS} for g in need}
    good = all(min(counts[g].values()) >= n for g, n in need.items()) and 12 <= len(plan["RESIDENTS"]) <= 14
    report.line(good, "per district", "; ".join(f"{g} {'/'.join(str(v) for v in counts[g].values())}" for g in need) + f"; residents {len(plan['RESIDENTS'])}")

    # 13 toys
    bad = []
    for t in plan["TOYS"]:
        pts = t["points"]
        for x, y, z in (pts[0], pts[-1]):
            floors = [f for f, _, _ in world.hollow_floors(x, z)] + [w for w, _ in world.deck_floors(x, z)] + [world.surface(x + i, z + j) for i in (-4, 0, 4) for j in (-4, 0, 4)]
            if min(abs(f - y) for f in floors) > 3.5:
                bad.append((t["id"], x, y, z, round(world.surface(x, z))))
        if t["kind"] == "slide":
            for a, b in zip(pts, pts[1:]):
                angle = math.degrees(math.atan2(a[1] - b[1], math.hypot(b[0] - a[0], b[2] - a[2])))
                if not 3 <= angle <= 50:
                    bad.append((t["id"], "angle", round(angle), a))
            if not t.get("tube"):
                for x, y, z, _ in along(pts, 6):
                    if y < world.surface(x, z) - 1.5:
                        bad.append((t["id"], "buried", round(x), round(y), round(z), round(world.surface(x, z))))
                        break
    report.line(not bad, "toys", f"{len(plan['TOYS'])} toys start and end on a floor, slides fall and stay above the ground {bad[:8]}")
    bad = []
    for v in plan["TRAFFIC"]:
        if v["on"] == "ice":
            for x, _, z, _ in along([(p[0], 0, p[1]) for p in v["points"]], 5):
                if not world.is_ice(x, z) or any(math.hypot(x - b["x"], z - b["z"]) < b["radius"] + 3 for b in plan["ICEBERGS"]):
                    bad.append((v["id"], round(x), round(z)))
                    break
    report.line(not bad, "ice traffic", f"every route on the ice stays on it and clear of the bergs {bad}")

    # 14 something to do and somebody to see, on the 60 stud raster of tools/liveliness.py and along the paths
    react = [(i["x"], i["z"]) for g in ("HIDEOUTS", "SCENE_ANCHORS", "REACTIVES", "SHARDS", "RESIDENTS", "CATCH_SPOTS", "SELL_POINTS", "SET_PIECES") for i in plan[g]]
    react += [(p[0], p[2]) for t in plan["TOYS"] for p in (t["points"][0], t["points"][-1])]
    beings = [(i["x"], i["z"], i["count"], i.get("radius", 5)) for g in ("SCENE_ANCHORS", "WILD_ZONES") for i in plan[g]]
    beings += [(i["x"], i["z"], 1, 0) for i in plan["RESIDENTS"]]
    raster = [(x, z) for x, z in grid(60) if world.in_border(x, z, 9)]
    raster = [p for p in raster if max(abs(world.surface(p[0] + i, p[1] + j) - world.surface(*p)) for i, j in ((2, 0), (-2, 0), (0, 2), (0, -2))) / 2 < 0.7]
    land = [p for p in cells if p not in ice and p[0] % 10 == 0 and p[1] % 10 == 0]
    easy = sum(max(abs(world.ground(x + 2, z) - world.ground(x - 2, z)), abs(world.ground(x, z + 2) - world.ground(x, z - 2))) / 4 < 0.7 for x, z in land)
    print(f"     {100 * easy / len(land):.0f} % of the land is flatter than 35 degrees, the rest is hillside, ledge or wall")
    far = [(x, z, round(d)) for x, z in raster if (d := min(math.hypot(x - a, z - b) for a, b in react)) > 30]
    report.line(not far, "something to do", f"{len(raster)} walkable raster points, {len(far)} farther than 30 studs from the next thing {far[:12]}")
    near = sum(min(math.hypot(x - a, z - b) for a, b in react) <= 30 for x, z in cells) / len(cells)
    every = [(x, z, round(d)) for x, z in grid(60) if world.in_border(x, z, 9) and (d := min(math.hypot(x - a, z - b) for a, b in react)) > 30]
    print(f"     {100 * near:.0f} % of the whole area has a thing within 30 studs; raster points on steep ground without one: {every[:12]}")
    few = [(x, z, n) for x, z in raster if (n := sum(c for a, b, c, r in beings if math.hypot(x - a, z - b) <= 70 + r / 2)) < 5]
    report.line(not few, "somebody to see", f"planned beings within 70 studs: least {min(sum(c for a, b, c, r in beings if math.hypot(x - a, z - b) <= 70 + r / 2) for x, z in raster)}, below 5 at {few[:8]} (walls not considered)")
    gap, where = 0, ""
    for p in plan["PATHS"]:
        last = 0
        for x, _, z, s in along(p["points"], 5):
            if min(math.hypot(x - a, z - b) for a, b in react) <= 25:
                last = s
            elif s - last > gap:
                gap, where = s - last, f"{p['name']} at ({x:.0f}, {z:.0f})"
    report.line(gap <= 80, "no dead path", f"longest stretch without a thing within 25 studs: {gap:.0f} studs = {gap / 16:.1f} s, {where} (rule 5 s)")

    # 15 lights
    most = max((sum(math.hypot(x - l["x"], z - l["z"]) <= 200 for l in plan["LIGHTS"]), x, z) for x, z in raster)
    report.line(most[0] <= 12, "lights", f"{len(plan['LIGHTS'])} in total, at most {most[0]} within 200 studs, at ({most[1]}, {most[2]}) (rule 12)")

    # 16 sight lines against the ground
    blocked, m = [], next(m for m in plan["LANDMARK_SLOTS"] if m.get("main"))
    tx, ty, tz = m["sight"]
    for name, x, y, z in [(v["id"], v["x"], v["y"] + 5, v["z"]) for v in plan["VIEW_POINTS"]]:
        n = int(math.hypot(tx - x, tz - z) / 4)
        if any(world.ground(x + (tx - x) * k / n, z + (tz - z) * k / n) > y + (ty - y) * k / n for k in range(1, n)):
            blocked.append(name)
    expected = {v["id"] for v in plan["VIEW_POINTS"] if v.get("blocked")}
    report.line(set(blocked) == expected, "sight lines", f"tail of {m['id']} (y {ty:.0f}) seen from {len(plan['VIEW_POINTS']) - len(blocked)} of {len(plan['VIEW_POINTS'])} points, hidden from {blocked}")
    return {"react": react, "raster": raster}


# Pictures -----------------------------------------------------------------------------------------------------------

RAMP = [(-24, (40, 58, 112)), (0, (70, 110, 160)), (1, (196, 214, 232)), (20, (214, 226, 240)), (45, (176, 200, 232)), (80, (150, 186, 226)), (105, (206, 224, 244)), (175, (255, 255, 255))]


def ramp(h):
    for (a, ca), (b, cb) in zip(RAMP, RAMP[1:]):
        if h <= b:
            t = min(max((h - a) / (b - a), 0), 1)
            return [ca[i] + (cb[i] - ca[i]) * t for i in range(3)]
    return list(RAMP[-1][1])


def draw(world: World):
    plan, size, step = world.plan, 640, 2
    pixels = [[(24, 26, 44)] * size for _ in range(size)]
    for row in range(0, size, step):
        for column in range(0, size, step):
            x, z = column - size / 2, row - size / 2
            if not world.in_border(x, z):
                continue
            h, berg = world.surface(x, z), world.berg(x, z)
            slope = (world.surface(x - 2, z) - world.surface(x + 2, z)) * 0.6 + (world.surface(x, z - 2) - world.surface(x, z + 2)) * 0.6
            light = 1 - min(max(-slope / 14, -0.18), 0.42)
            base = (126, 220, 192) if world.is_ice(x, z) and berg is None else ramp(h)
            colour = tuple(int(min(255, max(0, c * light))) for c in base)
            for i in range(step):
                for j in range(step):
                    pixels[row + i][column + j] = colour

    def dot(x, z, r, colour):
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                a, b = int(z + size / 2) + i, int(x + size / 2) + j
                if i * i + j * j <= r * r and 0 <= a < size and 0 <= b < size:
                    pixels[a][b] = colour

    for t in plan["UNDER_ICE"] + [c for c in plan["CAVES"] if c["kind"] == "tunnel"]:
        for k, (x, _, z, _) in enumerate(along(t["points"], 3)):
            if k % 2:
                dot(x, z, 1, (60, 60, 140))
    for p in plan["PATHS"]:
        for x, _, z, _ in along(p["points"], 1):
            dot(x, z, 2 if "loop" in p else 1, (255, 150, 176) if "loop" in p else (240, 130, 120))
    for a in plan["ARCHES"]:
        for x, _, z, _ in along(a["points"], 1):
            dot(x, z, 2, (120, 70, 190))
    for i in plan["ISLANDS"]:
        dot(i["x"], i["z"], 5, (176, 140, 255))
    for p in plan["LANDING_PADS"]:
        dot(p["x"], p["z"], 9, (90, 90, 130))
    for m in plan["LANDMARK_SLOTS"]:
        dot(m["x"], m["z"], 7, (220, 40, 70))
    for s in plan["CATCH_SPOTS"]:
        dot(s["x"], s["z"], 6, (74, 62, 112))
        dot(s["x"], s["z"], 4, (190, 120, 255) if s["hidden"] else (255, 205, 60))
    raw = b"".join(b"\0" + bytes(v for p in row for v in p) for row in pixels)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    os.makedirs(os.path.dirname(IMAGE), exist_ok=True)
    with open(IMAGE, "wb") as file:
        file.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    print(f"     picture: {os.path.relpath(IMAGE, ROOT)} ({size}x{size}, 1 pixel = 1 stud, north up)")


def ascii_map(world: World):
    plan, wide, deep = world.plan, 8, 15
    marks = {}

    def put(x, z, sign):
        marks[round(x / wide), round(z / deep)] = sign

    for p in plan["PATHS"]:
        for x, _, z, _ in along(p["points"], 4):
            put(x, z, "o" if "loop" in p else "+")
    for a in plan["ARCHES"]:
        if a["kind"] != "deck":
            for x, _, z, _ in along(a["points"], 4):
                put(x, z, "n")
    for r in plan["PRESSURE_RIDGES"]:
        for x, z in r["points"]:
            put(x, z, "v")
    for b in plan["ICEBERGS"]:
        put(b["x"], b["z"], "A")
    for i in plan["ISLANDS"]:
        put(i["x"], i["z"], "i")
    for b in plan["SELL_POINTS"]:
        put(b["x"], b["z"], "K" if b["id"] == "Kiosk" else "B")
    for p in plan["LANDING_PADS"]:
        put(p["x"], p["z"], "P")
    for m in plan["LANDMARK_SLOTS"]:
        put(m["x"], m["z"], "L")
    for k, s in enumerate(plan["CATCH_SPOTS"]):
        put(s["x"], s["z"], str(k + 1))
    put(plan["SPAWN"]["x"], plan["SPAWN"]["z"], "S")
    print("        north (-Z). 1 sign = 8 studs wide, 15 studs deep")
    for row in range(-20, 21):
        line = ""
        for column in range(-38, 39):
            x, z = column * wide, row * deep
            if not world.in_border(x, z):
                line += "#"
            elif (column, row) in marks:
                line += marks[column, row]
            elif world.is_ice(x, z):
                line += "~"
            else:
                h = world.ground(x, z)
                line += "." if h < 12 else "-" if h < 32 else "=" if h < 60 else "^" if h < 100 else "M"
        print(f"z {row * deep:+5d} |{line}|")
    print("        x-304" + " " * 31 + "x0" + " " * 33 + "x+304")


def main():
    with open(PLAN, encoding="utf-8") as file:
        world = World(parse(file.read()))
    report = Report()
    check(world, report)
    print(f"\n{'ALL CHECKS PASSED' if report.failed == 0 else str(report.failed) + ' CHECKS FAILED'}")
    if "--map" in sys.argv:
        ascii_map(world)
    if "--no-image" not in sys.argv:
        draw(world)
    sys.exit(1 if report.failed else 0)


if __name__ == "__main__":
    main()
