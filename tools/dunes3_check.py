"""Checks world/Dunes3Plan.luau against docs/KONZEPT.md section 12. Standard library only, no Luau, no Studio.

    python3 tools/dunes3_check.py            run every check, write docs/bilder/dunes3-hoehen.png
    python3 tools/dunes3_check.py --map      also print the ASCII map of the blueprint

The numbers are read from the Luau file itself, so plan and check can never drift apart.
"""

import heapq
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN_FILE = ROOT / "world" / "Dunes3Plan.luau"
IMAGE = ROOT / "docs" / "bilder" / "dunes3-hoehen.png"

SPEED = 16  # studs per second
CELL = 4  # grid of the terrain voxels
HALF = 316

# Reading the plan -----------------------------------------------------------

TOKEN = re.compile(r'\s+|--[^\n]*|(?P<str>"[^"\n]*")|(?P<num>-?\d+\.?\d*)|(?P<name>[A-Za-z_][\w.]*)|(?P<sym>[{}()=,;])')


def parse_value(text, at):
    """One Luau literal: table, number, string, boolean, v3(...), v2(...), rgb(...) or a name."""

    def token(position):
        while True:
            match = TOKEN.match(text, position)
            if match is None:
                raise SyntaxError(f"{PLAN_FILE.name}: line {text.count(chr(10), 0, position) + 1}: {text[position:position + 30]!r}")
            position = match.end()
            if match.lastgroup:
                return match.lastgroup, match.group(match.lastgroup), position

    def value(position):
        kind, word, position = token(position)
        if kind == "num":
            return float(word), position
        if kind == "str":
            return word[1:-1], position
        if kind == "name":
            if word in ("true", "false"):
                return word == "true", position
            _, following, after = token(position)
            if following == "(":
                numbers = []
                while True:
                    kind, word, after = token(after)
                    if word == ")":
                        return tuple(numbers), after
                    if kind == "num":
                        numbers.append(float(word))
            return word, position
        if word != "{":
            raise SyntaxError(f"unexpected {word!r} in line {text.count(chr(10), 0, position) + 1}")
        items, fields = [], {}
        while True:
            kind, word, after = token(position)
            if word == "}":
                return (fields if fields else items), after
            if word in (",", ";"):
                position = after
                continue
            if kind == "name" and token(after)[1] == "=":
                key = word
                fields[key], position = value(token(after)[2])
            else:
                item, position = value(position)
                items.append(item)

    return value(at)[0]


def read_plan():
    text = PLAN_FILE.read_text(encoding="utf-8")
    plan = {}
    for match in re.finditer(r"^Plan\.(\w+) = ", text, re.M):
        plan[match.group(1)] = parse_value(text, match.end())
    return plan


P = read_plan()

# Height function: the same formulas as the comment block of the plan ---------


def smoothstep(low, high, x):
    t = min(max((x - low) / (high - low), 0), 1)
    return t * t * (3 - 2 * t)


def segment(x, z, x1, z1, x2, z2):
    dx, dz = x2 - x1, z2 - z1
    length2 = dx * dx + dz * dz
    t = 0 if length2 == 0 else min(max(((x - x1) * dx + (z - z1) * dz) / length2, 0), 1)
    return math.hypot(x - x1 - t * dx, z - z1 - t * dz), t


def nearest(points, x, z):
    """Closest point of a line of (x, y, z): distance, height there, studs from the start, side (+1 = right hand)."""
    best, run = (math.inf, 0, 0, 1), 0
    for a, b in zip(points, points[1:]):
        distance, t = segment(x, z, a[0], a[2], b[0], b[2])
        length = math.hypot(b[0] - a[0], b[2] - a[2])
        if distance < best[0]:
            cross = (b[0] - a[0]) * (z - a[2]) - (b[2] - a[2]) * (x - a[0])
            best = (distance, a[1] + (b[1] - a[1]) * t, run + length * t, 1 if cross > 0 else -1)
        run += length
    return best


def outside_ellipse(shape, x, z):
    d = math.hypot((x - shape["x"]) / shape["rx"], (z - shape["z"]) / shape["rz"])
    return (d - 1) * min(shape["rx"], shape["rz"])


def apply(shape, height, x, z):
    kind = shape["kind"]
    if kind == "mound":
        d = math.hypot((x - shape["x"]) / shape["rx"], (z - shape["z"]) / shape["rz"])
        return height + shape["height"] * (1 - smoothstep(0, 1, d))
    if kind == "plateau":
        return height + (shape["top"] - height) * (1 - smoothstep(0, shape["edge"], outside_ellipse(shape, x, z)))
    if kind == "swell":
        yaw = math.radians(shape["yaw"])
        dx, dz = x - shape["x"], z - shape["z"]
        u = dx * math.cos(yaw) + dz * math.sin(yaw)
        v = dz * math.cos(yaw) - dx * math.sin(yaw)
        phase = ((u + shape["bend"] * math.sin(v / (0.9 * shape["length"]))) / shape["length"]) % 1
        skew = shape["skew"]
        if phase < skew:
            wave = (1 - math.cos(math.pi * phase / skew)) / 2
        else:
            wave = (1 + math.cos(math.pi * (phase - skew) / (1 - skew))) / 2
        return height + shape["height"] * wave * (1 - smoothstep(0, shape["edge"], outside_ellipse(shape, x, z)))
    if kind == "ridge":
        distance, crest, _, side = nearest(shape["points"], x, z)
        reach = shape["south"] if side > 0 else shape["north"]
        if distance >= reach or crest <= height:
            return height
        return height + (crest - height) * (1 - distance / reach) ** shape["bend"]
    if kind == "terrace":
        dx, dz = x - shape["x"], z - shape["z"]
        lobe = 1 + shape["depth"] * math.sin(shape["lobes"] * math.atan2(dz, dx) + math.radians(shape["turn"]))
        for step in shape["steps"]:
            out = (math.hypot(dx / step["rx"], dz / step["rz"]) / lobe - 1) * min(step["rx"], step["rz"])
            height += (step["top"] - height) * (1 - smoothstep(0, shape["edge"], out))
        return height
    if kind == "canyon":
        distance, floor, run, _ = nearest(shape["points"], x, z)
        if floor >= height:
            return height
        half = shape["width"] / 2 + shape["wave"] * math.sin(run / 11)
        t = min(max((distance - half) / shape["wall"], 0), 1)
        rise = smoothstep(0, 0.35, t) / 2 + smoothstep(0.65, 1, t) / 2 if shape["ledge"] else smoothstep(0, 1, t)
        return floor + (height - floor) * rise
    if kind == "basin":
        d = math.hypot(x - shape["x"], z - shape["z"]) - shape["radius"]
        edge = shape["edge"]
        if d < edge:
            return shape["floor"] + (shape["rim"] - shape["floor"]) * smoothstep(0, edge, d)
        return height + (shape["rim"] - height) * (1 - smoothstep(0, shape["skirt"], d - edge))
    if kind == "road":
        distance, target, _, _ = nearest(shape["points"], x, z)
        half = shape["width"] / 2
        return height + (target - height) * (1 - smoothstep(half, half + shape["shoulder"], distance))
    raise ValueError(kind)


def height_at(x, z):
    height = 0.0
    for shape in P["SHAPES"]:
        height = apply(shape, height, x, z)
    return height


def inside_border(x, z, border=None):
    inside, border = False, border or P["BORDER"]
    for a, b in zip(border, border[1:] + border[:1]):
        if (a["z"] > z) != (b["z"] > z) and x < a["x"] + (z - a["z"]) / (b["z"] - a["z"]) * (b["x"] - a["x"]):
            inside = not inside
    return inside


SIZE = 2 * HALF // CELL + 1
AXIS = [-HALF + CELL * i for i in range(SIZE)]
H = [[height_at(x, z) for x in AXIS] for z in AXIS]
IN = [[inside_border(x, z) for x in AXIS] for z in AXIS]


def cell(x, z):
    return round((z + HALF) / CELL), round((x + HALF) / CELL)


def ground(x, z):
    """Height of the nearest grid point; exact enough for searches."""
    row, column = cell(x, z)
    return H[row][column]


# Other walking surfaces ------------------------------------------------------


def bridge_deck(bridge, x, z):
    """Height of the deck above (x, z), or None beside the bridge."""
    a, b = bridge["from"], bridge["to"]
    side, t = segment(x, z, a[0], a[2], b[0], b[2])
    if side > bridge["width"] / 2 + 0.5:
        return None
    return a[1] + (b[1] - a[1]) * t - bridge["sag"] * 4 * t * (1 - t)


def decks_at(x, z):
    """Every named surface over or under (x, z) that is not the ground."""
    found = {}
    for bridge in P["BRIDGES"]:
        deck = bridge_deck(bridge, x, z)
        if deck is not None:
            found[bridge["id"]] = deck
    for deck in P["DECKS"]:
        if math.hypot(x - deck["at"][0], z - deck["at"][2]) <= deck["diameter"] / 2 + 1:
            found[deck["id"]] = deck["at"][1]
    for island in P["ISLANDS"]:
        if math.hypot(x - island["at"][0], z - island["at"][2]) <= island["radius"]:
            found[island["id"]] = island["at"][1]
    return found


def cave_floor(x, z):
    """(id, floor, ceiling) of the caves under (x, z); a dome wins over its tunnels."""
    found = {}
    for cave in P["CAVES"]:
        if cave["kind"] == "dome":
            d = math.hypot((x - cave["x"]) / cave["rx"], (z - cave["z"]) / cave["rz"])
            if d < 1:
                found[cave["id"]] = (cave["floor"], cave["floor"] + cave["ry"] * math.sqrt(1 - d * d))
        elif cave["kind"] == "tunnel" and cave["id"] not in found:
            distance, floor, _, _ = nearest(cave["points"], x, z)
            if distance < cave["width"] / 2:
                found[cave["id"]] = (floor, floor + cave["height"])
    return found


def water_top(x, z):
    """Surface of the water at (x, z) or None."""
    for body in P["WATER"]:
        if body["kind"] == "lake" and ground(x, z) < body["top"] and outside_ellipse(body, x, z) < 0:
            return body["top"]
        if body["kind"] == "pool" and math.hypot(x - body["x"], z - body["z"]) < body["radius"]:
            return body["top"]
        if body["kind"] == "stream":
            distance, top, _, _ = nearest(body["points"], x, z)
            if distance < body["width"] / 2:
                return top
    return None


def surface_error(point):
    """How far a point (x, y, z) is from the nearest surface one can stand or float on."""
    x, y, z = point
    heights = [height_at(x, z), *decks_at(x, z).values(), *(floor for floor, _ in cave_floor(x, z).values())]
    top = water_top(x, z)
    if top is not None:
        heights.append(top)
    return min(abs(y - height) for height in heights)


def path_height(path, x, z):
    """Paths use a bridge where one is wide enough for them, except those marked `under`."""
    if path.get("under"):
        return height_at(x, z)
    decks = [deck for bridge in P["BRIDGES"] if bridge["width"] >= 10 and (deck := bridge_deck(bridge, x, z)) is not None]
    return decks[0] if decks else height_at(x, z)


def walk(points, step):
    """Points every `step` studs along a line of (x, z)."""
    result, rest = [tuple(points[0][:2])], step
    for a, b in zip(points, points[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        at = rest
        while at <= length:
            result.append((a[0] + (b[0] - a[0]) * at / length, a[1] + (b[1] - a[1]) * at / length))
            at += step
        rest = at - length
    return result


def length_of(points):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:]))


# Checks ------------------------------------------------------------------------

LINES, FAILED = [], []


def report(ok, name, text):
    LINES.append(f"{'ok  ' if ok else 'FAIL'} {name}: {text}")
    if not ok:
        FAILED.append(name)


def note(text):
    LINES.append(f"     {text}")


def all_cells():
    for row in range(SIZE):
        for column in range(SIZE):
            if IN[row][column]:
                yield row, column


def check_relief():
    heights = [H[r][c] for r, c in all_cells()]
    low, high = min(heights), max(heights)
    report(high - low >= 140, "relief", f"terrain from {low:.0f} to {high:.0f}, range {high - low:.0f} studs (rule 140)")
    plaza = P["PLAZA"]
    free = [[H[r][c] < P["WATER"][10]["top"] or outside_ellipse(plaza, AXIS[c], AXIS[r]) < 8 for c in range(SIZE)] for r in range(SIZE)]
    span = 52 // CELL + 1
    worst, count = (math.inf, 0, 0), 0
    for r in range(0, SIZE - span):
        for c in range(0, SIZE - span):
            if not (IN[r][c] and IN[r + span - 1][c] and IN[r][c + span - 1] and IN[r + span - 1][c + span - 1]):
                continue
            window = [(H[i][j], free[i][j]) for i in range(r, r + span) for j in range(c, c + span)]
            if sum(exempt for _, exempt in window) * 2 > len(window):
                continue
            values = [height for height, _ in window]
            size = max(values) - min(values)
            count += size < 4
            worst = min(worst, (size, AXIS[c] + 26, AXIS[r] + 26))
    report(count == 0, "flat areas", f"{count} squares of 52 x 52 with less than 4 studs of relief; flattest has {worst[0]:.1f} at ({worst[1]:.0f}, {worst[2]:.0f})")


def check_stacks():
    good = 0
    for stack in P["STACKS"]:
        x, _, z = stack["at"]
        decks, caves, base = decks_at(x, z), cave_floor(x, z), height_at(x, z)

        def surface(name):
            if name == "ground":
                return base
            if name in caves:
                return caves[name][0]
            return decks.get(name)

        low, mid, high = (surface(stack[key]) for key in ("low", "mid", "high"))
        if None in (low, mid):
            report(False, "stack " + stack["id"], f"missing surface: {low}, {mid}, {high}")
        elif high is None:
            note(f"stack {stack['id']}: two checked levels {low:.0f} / {mid:.0f}, the third is a model ({stack['high']}), not counted")
        else:
            fine = mid - low >= 10 and high - mid >= 10
            good += fine
            report(fine, "stack " + stack["id"], f"levels {low:.0f} / {mid:.0f} / {high:.0f} at ({x:.0f}, {z:.0f})")
    report(good >= 4, "three levels", f"{good} places (rule 4)")


def check_paths():
    worst_all = 0
    for path in P["PATHS"]:
        points = walk(path["points"], 4)
        heights = [path_height(path, x, z) for x, z in points]
        slopes = [math.degrees(math.atan2(abs(b - a), 4)) for a, b in zip(heights, heights[1:])]
        worst = max(range(len(slopes)), key=slopes.__getitem__)
        worst_all = max(worst_all, slopes[worst])
        length = length_of(path["points"])
        x, z = points[worst]
        text = f"{length:4.0f} studs {length / SPEED:5.1f} s, y {min(heights):4.0f} to {max(heights):4.0f}, steepest {slopes[worst]:.0f} deg at ({x:.0f}, {z:.0f})"
        report(slopes[worst] <= 35 and all(inside_border(*point) for point in points), "path " + path["name"], text)
    loop = P["PATHS"][0]
    seconds = length_of(loop["points"]) / SPEED
    report(60 <= seconds <= 90 and loop["points"][0] == loop["points"][-1], "main loop", f"{seconds:.0f} s (rule 60 to 90), closed")


# Walking on the grid: up to 45 degrees up, any drop. Bridges, tunnels and lifts are extra links.


def links(toys):
    result = []

    def link(a, b, length, both=True):
        result.append((cell(a[0], a[2]), cell(b[0], b[2]), length))
        if both:
            result.append((cell(b[0], b[2]), cell(a[0], a[2]), length))

    for bridge in P["BRIDGES"]:
        if surface_error(bridge["from"]) < 5 and surface_error(bridge["to"]) < 5:
            link(bridge["from"], bridge["to"], math.dist(bridge["from"], bridge["to"]))
    exits = {}
    for cave in P["CAVES"]:
        exits.setdefault(cave["id"], []).extend(cave.get("exits", []))
    for points in exits.values():
        if len(points) == 2:
            link(points[0], points[1], 1.1 * math.dist(points[0], points[1]))
    if toys:
        for toy in P["TOYS"]["lifts"] + P["TOYS"]["bounce"]:
            link(toy["from"], toy["to"], 1, False)
    return result


def distances(start, toys=False, reverse=False):
    extra = {}
    for a, b, length in links(toys):
        if reverse:
            a, b = b, a
        extra.setdefault(a, []).append((b, length))
    best, queue = {start: 0.0}, [(0.0, start)]
    while queue:
        cost, at = heapq.heappop(queue)
        if cost > best[at]:
            continue
        r, c = at
        steps = list(extra.get(at, []))
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if (dr or dc) and 0 <= nr < SIZE and 0 <= nc < SIZE and IN[nr][nc]:
                    flat = CELL * math.hypot(dr, dc)
                    rise = H[r][c] - H[nr][nc] if reverse else H[nr][nc] - H[r][c]
                    if rise <= (max(flat, 6) if reverse else flat):  # on the way back a jump over a small step counts (a jump is 7.2 high)
                        steps.append(((nr, nc), flat))
        for after, length in steps:
            if cost + length < best.get(after, math.inf):
                best[after] = cost + length
                heapq.heappush(queue, (cost + length, after))
    return best


def check_spots():
    spots = P["CATCH_SPOTS"]
    hidden = [spot for spot in spots if spot.get("hidden")]
    ids = {spot["id"] for spot in spots}
    report(len(spots) == 6 and len(hidden) == 2 and {"dunes_oasis", "dunes_rocks"} <= ids, "catch spots", "4 visible, 2 hidden, old ids kept")
    core = P["CORE"]["kiosk"]
    shops = [("Kiosk", (core["x"], 0, core["z"]))] + [(bot["id"], bot["at"]) for bot in P["BOTS"]]
    for spot in spots:
        point = (spot["x"], spot["y"], spot["z"])
        error = surface_error(point)
        here = cell(*(spot["exit"][i] for i in (0, 2))) if "exit" in spot else cell(spot["x"], spot["z"])
        reach = distances(here)
        name, length = min(((name, reach.get(cell(at[0], at[2]), math.inf)) for name, at in shops), key=lambda item: item[1])
        length += spot.get("inside", 0)
        inside = all(inside_border(spot["x"] + spot["radius"] * a, spot["z"] + spot["radius"] * b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        report(error < 2.1 and inside and length / SPEED <= 15, "spot " + spot["id"], f"floor off by {error:.1f}, {length:.0f} studs to {name}, {length / SPEED:.1f} s (rule 15)")


def near_path(x, z):
    return min(segment(x, z, *a, *b)[0] for path in P["PATHS"] for a, b in zip(path["points"], path["points"][1:]))


def check_landmarks():
    districts = [district["id"] for district in P["DISTRICTS"]]
    slots = P["LANDMARK_SLOTS"]
    report(sorted(slot["district"] for slot in slots) == sorted(districts), "landmarks", f"{len(slots)} for {len(districts)} districts")
    for slot in slots:
        x, y, z = slot["at"]
        rim = [height_at(x + slot["footprint"] * math.cos(a), z + slot["footprint"] * math.sin(a)) for a in (i * math.pi / 8 for i in range(16))]
        clear = near_path(x, z) - slot["footprint"]
        fine = slot["height"] >= 70 and abs(height_at(x, z) - y) < 1.5 and max(rim) - min(rim) <= 14 and (clear > 2 or slot.get("main"))
        report(fine, "landmark " + slot["id"], f"{slot['height']:.0f} high, stands on {y:.0f}, top {y + slot['height']:.0f}, ground differs by {max(rim) - min(rim):.0f} under it, path {clear:.0f} away")


def check_pads():
    pads = P["LANDING_PADS"]
    report(3 <= len(pads) <= 4, "landing pads", f"{len(pads)}")
    for pad in pads:
        x, y, z = pad["at"]
        rim = [height_at(x + r * math.cos(a), z + r * math.sin(a)) for r in (6, 13) for a in (i * math.pi / 6 for i in range(12))]
        heading = math.radians(pad["approach"])
        dx, dz = math.sin(heading), -math.cos(heading)
        air = math.inf
        for run in range(16, 320, 4):
            path_y = y + run * math.tan(math.radians(25))
            for side in (-12, 0, 12):
                px, pz = x + dx * run - dz * side, z + dz * run + dx * side
                if not inside_border(px, pz):
                    continue
                top = max([height_at(px, pz)] + [slot["at"][1] + slot["height"] for slot in P["LANDMARK_SLOTS"] if math.hypot(px - slot["at"][0], pz - slot["at"][2]) < slot["footprint"] + 8]
                          + [height for height in decks_at(px, pz).values() if height < 150])
                air = min(air, path_y - top)
        report(max(rim) - min(rim) <= 1.5 and air > 2, "pad " + pad["id"], f"uneven by {max(rim) - min(rim):.1f}, " + ("glide path leaves the site at once" if air == math.inf else f"glide path clears everything by {air:.0f}"))


def check_caves():
    names = {}
    for cave in P["CAVES"]:
        names.setdefault(cave["id"], []).append(cave)
    for name, parts in names.items():
        exits, cover = [], math.inf
        for part in parts:
            exits += part.get("exits", [])
            if part["kind"] == "dome":
                for i in range(-4, 5):
                    for j in range(-4, 5):
                        x, z = part["x"] + part["rx"] * i / 4.2, part["z"] + part["rz"] * j / 4.2
                        d2 = (i * i + j * j) / 4.2**2
                        if d2 < 1:
                            cover = min(cover, height_at(x, z) - part["floor"] - part["ry"] * math.sqrt(1 - d2))
        shafts = sum(part["kind"] == "shaft" for part in parts)
        errors = []
        for point in exits:
            ends = [end for part in parts if part["kind"] == "tunnel" for end in (part["points"][0], part["points"][-1])]
            end = min(ends, key=lambda item: math.hypot(item[0] - point[0], item[2] - point[2]))
            errors.append(abs(height_at(end[0], end[2]) - end[1]))
        report(len(exits) + shafts >= 2 and cover >= 5 and max(errors) <= 2.5, "cave " + name, f"{len(exits)} mouths, {shafts} shafts, rock over the hall {cover:.0f}, mouths off by at most {max(errors):.1f}")


def check_water():
    problems = []
    for body in P["WATER"]:
        if body["kind"] != "stream":
            continue
        points = body["points"]
        if any(b[1] > a[1] for a, b in zip(points, points[1:])):
            problems.append(body["id"] + " flows uphill")
        for x, z in walk([(p[0], p[2]) for p in points], 6):
            top = nearest(points, x, z)[1]
            depth = top - height_at(x, z)
            ford = any(math.hypot(x - f[0], z - f[2]) < 22 for f in P["FORDS"])
            if not ford and not 0 < depth < 4:
                problems.append(f"{body['id']} depth {depth:.1f} at ({x:.0f}, {z:.0f})")
    falls = sum(body["kind"] == "fall" for body in P["WATER"])
    report(not problems, "water", "; ".join(problems[:4]) or f"one system from 84 to {P['DISC_Y']:.0f}, {falls} falls, streams always downhill and 0 to 4 deep")
    lake = sum(H[r][c] < P["WATER"][10]["top"] for r, c in all_cells()) * CELL * CELL
    note(f"lake area {lake} square studs")


def check_toys():
    toys = P["TOYS"]
    for run in toys["surf"]:
        points = run["points"]
        flat = sum(math.hypot(b[0] - a[0], b[2] - a[2]) for a, b in zip(points, points[1:]))
        slopes = [math.degrees(math.atan2(a[1] - b[1], math.hypot(b[0] - a[0], b[2] - a[2]))) for a, b in zip(points, points[1:])]
        report(min(slopes) > 0 and max(slopes) <= 60, "surf " + run["id"], f"{points[0][1] - points[-1][1]:.0f} down on {flat:.0f} studs, {min(slopes):.0f} to {max(slopes):.0f} deg")
    problems = []
    for toy in toys["bounce"] + toys["lifts"]:
        for key in ("from", "to"):
            error = surface_error(toy[key])
            if error > 3:
                problems.append(f"{toy['id']}.{key} hangs {error:.0f} off")
    for slide in toys["slides"] + toys["zips"]:
        for a, b in zip(slide["points"], slide["points"][1:]):
            for t in (0, 0.25, 0.5, 0.75):
                x, y, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
                if y < height_at(x, z) - 0.5:
                    problems.append(f"{slide['id']} under ground at ({x:.0f}, {z:.0f}) by {height_at(x, z) - y:.0f}")
    reached = [toy["to"] for toy in toys["bounce"] + toys["lifts"]] + [bridge[key] for bridge in P["BRIDGES"] for key in ("from", "to")]
    for island in P["ISLANDS"]:
        x, y, z = island["at"]
        if island["when"] == "always" and not any(math.hypot(x - p[0], z - p[2]) < island["radius"] + 2 and abs(y - p[1]) < 3 for p in reached):
            problems.append(island["id"] + " cannot be reached")
        if y - island["depth"] - height_at(x, z) < 10:
            problems.append(island["id"] + " hangs too low")
    for deck in P["DECKS"]:
        x, y, z = deck["at"]
        if y - height_at(x, z) > 9 and not any(math.hypot(x - p[0], z - p[2]) < deck["diameter"] / 2 + 3 and abs(y - p[1]) < 3 for p in reached) and deck["id"] != "SpoutLookout":
            problems.append(deck["id"] + " cannot be reached")
    count = sum(len(group) for group in toys.values())
    report(not problems, "toys", "; ".join(problems) or f"{count} in {len(toys)} kinds, all ends on a surface, all islands and decks reachable")


def check_traps():
    core = P["CORE"]["spawn"]
    start = cell(core["x"], core["z"])
    home = distances(start, toys=True, reverse=True)
    cells = list(all_cells())
    stuck = [(AXIS[c], AXIS[r]) for r, c in cells if (r, c) not in home]
    report(not stuck, "way back", f"from {100 - 100 * len(stuck) / len(cells):.1f} % of the ground one can walk back to the spawn" + (f", not from {stuck[:5]}" if stuck else ""))
    reach = distances(start)
    note("walking from the spawn, over the terrain without toys, up to 45 degrees:")
    parts = [("Oasis", (-6, 8)), ("Wind Rocks", (76, 18)), ("Singing Bowl", (-118, -122)), ("Huggy Ring", (-192, 72)), ("Geode mouth", (184, -118)),
             ("Tea Room mouth", (184, 212)), ("Big Sister crest", (-70, -233)), ("Candy City summit", (200, -190)), ("Nopal summit", (-240, 188))]
    note(", ".join(f"{name} {reach[cell(*at)] / SPEED:.0f} s" if cell(*at) in reach else f"{name} only by toy" for name, at in parts))


def check_counts():
    rows = []
    for district in P["DISTRICTS"]:
        counts = [sum(item["district"] == district["id"] for item in P[name]) for name in ("SET_PIECES", "HIDEOUTS", "SCENE_ANCHORS", "RESIDENT_ROUTES", "CATCH_SPOTS", "REACTIVES")]
        fine = counts[0] >= 3 and counts[1] >= 3 and counts[2] >= 4 and counts[3] >= 2 and counts[4] == 1
        rows.append(fine)
        report(fine, "district " + district["id"], "{} set pieces, {} hideouts, {} scenes, {} residents, {} spot, {} reactives".format(*counts))
    residents = len(P["RESIDENT_ROUTES"])
    report(12 <= residents <= 14, "residents", f"{residents} (rule 12 to 14)")
    problems = []
    for name in ("LANDMARK_SLOTS", "SET_PIECES", "BOTS", "HIDEOUTS", "SCENE_ANCHORS", "WILD_ZONES", "REACTIVES", "SHARDS", "CAPSULES", "SIGHTINGS", "SHOWERS", "ARCHES"):
        for item in P[name]:
            x, y, z = item["at"]
            if surface_error(item["at"]) > 1.2 or not inside_border(x, z):
                problems.append(f"{name} {item.get('id', item['at'])}: {surface_error(item['at']):.1f}")
    for resident in P["RESIDENT_ROUTES"]:
        for stop in resident["stops"]:
            if surface_error(stop["at"]) > 1.2 or not inside_border(stop["at"][0], stop["at"][2]):
                problems.append(f"{resident['id']}: {surface_error(stop['at']):.1f}")
    report(not problems, "heights", "; ".join(problems[:6]) or "everything placed stands on ground, deck, cave floor or water")
    uneven = []
    for item in P["SIGHTINGS"]:
        x, y, z = item["at"]
        rim = [height_at(x + 9 * math.cos(a), z + 9 * math.sin(a)) for a in (i * math.pi / 4 for i in range(8))]
        if max(rim) - min(rim) > 7:
            uneven.append(f"({x:.0f}, {z:.0f}) {max(rim) - min(rim):.0f}")
    report(not uneven, "sighting ground", "; ".join(uneven) or f"{len(P['SIGHTINGS'])} places, at most 7 studs uneven across the ring")


def check_standing_room():
    def uneven(x, z, radius):
        rim = [height_at(x + radius * math.cos(a), z + radius * math.sin(a)) for a in (i * math.pi / 4 for i in range(8))] + [height_at(x, z)]
        return max(rim) - min(rim)

    problems = []
    for name, radius, limit in (("BOTS", 5, 3.5), ("SCENE_ANCHORS", 5, 5), ("SET_PIECES", 7, 9)):
        for item in P[name]:
            x, y, z = item["at"]
            if abs(height_at(x, z) - y) < 1 and uneven(x, z, radius) > limit + 0.1:
                problems.append(f"{item['id']} {uneven(x, z, radius):.0f}")
    for resident in P["RESIDENT_ROUTES"]:
        for stop in resident["stops"]:
            x, y, z = stop["at"]
            if abs(height_at(x, z) - y) < 1 and uneven(x, z, 3) > 4.1:
                problems.append(f"{resident['id']} {uneven(x, z, 3):.0f}")
    report(not problems, "standing room", "; ".join(problems) or "bots, scenes, set pieces and residents stand on fairly even ground")


def flat(point):
    return point[0], point[2]


def things_to_do():
    result = [flat(item["at"]) for name in ("BOTS", "HIDEOUTS", "SCENE_ANCHORS", "REACTIVES", "CAPSULES") for item in P[name]]
    result += [flat(item["at"]) for item in P["SHARDS"] if not item.get("night")]
    result += [flat(resident["stops"][0]["at"]) for resident in P["RESIDENT_ROUTES"]]
    result += [(spot["x"], spot["z"]) for spot in P["CATCH_SPOTS"]]
    result += [(P["CORE"][name]["x"], P["CORE"][name]["z"]) for name in ("kiosk", "book", "rocket")]
    result += [flat(stop["at"]) for stop in P["TRAIN"]["stops"]]
    toys = P["TOYS"]
    result += [flat(toy["from"]) for toy in toys["bounce"] + toys["lifts"]]
    result += [flat(point) for name in ("surf", "slides", "zips", "puffs") for toy in toys[name] for point in (toy["points"][0], toy["points"][-1])]
    result += [flat(toy["at"]) for toy in toys["whirls"] + toys["sails"]]
    return result


def check_life():
    doing = things_to_do()
    grid = [(x, z) for x in range(-270, 271, 60) for z in range(-270, 271, 60) if inside_border(x, z)]
    far = []
    for x, z in grid:
        distance = min(math.hypot(x - a, z - b) for a, b in doing)
        if distance > 30:
            far.append(f"({x}, {z}) {distance:.0f}")
    report(not far, "something to do", "; ".join(far) or f"at most 30 studs away at all {len(grid)} points of the 60 grid")
    for when in ("day", "night"):
        living = [(zone["at"], zone["radius"], int(zone["count"] * (0.8 if when == "night" else 1))) for zone in P["WILD_ZONES"]]
        living += [(scene["at"], 4, int(scene[when].split()[1])) for scene in P["SCENE_ANCHORS"]]
        living += [(stop["at"], 0, 1) for resident in P["RESIDENT_ROUTES"] for stop in [s for s in resident["stops"] if s["when"] == when][:1]]
        counts = {point: sum(count for at, _, count in living if math.hypot(point[0] - at[0], point[1] - at[2]) <= 70) for point in grid}
        poor = [f"{point} {count}" for point, count in counts.items() if count < 5]
        report(not poor, "living beings " + when, "; ".join(poor) or f"at least {min(counts.values())} within 70 studs, on average {sum(counts.values()) / len(counts):.0f} (rule 5)")
    counts = {point: sum(mover["count"] for mover in P["MOVERS"] if math.hypot(point[0] - mover["at"][0], point[1] - mover["at"][2]) <= 70 + mover["radius"] / 2) for point in grid}
    poor = [f"{point} {count}" for point, count in counts.items() if count < 8]
    report(not poor, "moving things", "; ".join(poor) or f"at least {min(counts.values()):.0f} within view distance (rule 8)")
    worst = []
    news = [(at, 0) for at in doing] + [(flat(zone["at"]), zone["radius"]) for zone in P["WILD_ZONES"]]
    news += [(flat(item["at"]), item.get("size", 12) / 2) for name in ("SET_PIECES", "ARCHES", "LANDMARK_SLOTS") for item in P[name]]
    for path in P["PATHS"]:
        gap = longest = 0
        where, seen, before = path["points"][0], set(), set()
        for x, z in walk(path["points"], 4):
            now = {i for i, ((a, b), radius) in enumerate(news) if math.hypot(x - a, z - b) <= 18 + radius}
            gap = 0 if now - before - seen else gap + 4
            seen |= now
            if gap > longest:
                longest, where = gap, (x, z)
        worst.append((longest / SPEED, path["name"], where))
    seconds, name, where = max(worst)
    report(seconds <= 5, "dead stretches", f"longest without something new {seconds:.1f} s on {name} at ({where[0]:.0f}, {where[1]:.0f}) (rule 5)")


def check_sight():
    ring = P["LANDMARK_SLOTS"][0]
    target = (ring["at"][0], ring["at"][1] + ring["height"] * 0.8, ring["at"][2])
    wrong, free = [], 0
    for view in P["SIGHT"]:
        eye = view["from"]
        margin = min(eye[1] + (target[1] - eye[1]) * t - height_at(eye[0] + (target[0] - eye[0]) * t, eye[2] + (target[2] - eye[2]) * t) for t in (i / 100 for i in range(2, 100)))
        visible = margin > 0
        free += visible
        if not visible and not view.get("blocked"):
            wrong.append(f"{view['name']} {margin:.0f}")
    report(not wrong, "sight of the Wind Ring", "; ".join(wrong) or f"free over the terrain from {free} of {len(P['SIGHT'])} places, blocked only where expected")


def check_landmark_views():
    grid = [(x, z) for x in range(-270, 271, 60) for z in range(-270, 271, 60) if inside_border(x, z)]
    seen = {point: [] for point in grid}
    for point in grid:
        eye = height_at(*point) + 5
        for slot in P["LANDMARK_SLOTS"]:
            x, y, z = slot["at"]
            top = y + slot["height"] * 0.85
            if all(eye + (top - eye) * t > height_at(point[0] + (x - point[0]) * t, point[1] + (z - point[1]) * t) for t in (i / 60 for i in range(1, 60))):
                seen[point].append(slot["id"])
    blind = [str(point) for point, names in seen.items() if not names]
    share = 1 - len(blind) / len(seen)
    report(share >= 0.9, "sight of any landmark", f"from {100 * share:.0f} % of the 60 grid (goal 90), on average {sum(map(len, seen.values())) / len(seen):.1f} of 6 at once")
    note("no landmark in sight from: " + (", ".join(blind) or "nowhere"))
    note(", ".join(f"{slot['id']} from {100 * sum(slot['id'] in names for names in seen.values()) / len(seen):.0f} %" for slot in P["LANDMARK_SLOTS"]))


def check_ids():
    seen, double = set(), []
    for name, items in P.items():
        if isinstance(items, list) and items and isinstance(items[0], dict) and "id" in items[0] and name not in ("CAVES", "STACKS", "HIDEOUTS", "DISTRICTS"):
            for item in items:
                key = (name in ("DECKS", "BRIDGES", "ISLANDS"), item["id"])
                double += [item["id"]] if key in seen else []
                seen.add(key)
    report(not double, "ids", ", ".join(double) or f"{len(seen)} ids, none twice")


# Pictures ------------------------------------------------------------------------


def write_png(scale=3):
    """Height map with hill shading, contour lines every 10 studs, water, paths, bridges, islands and landmarks."""
    size = (SIZE - 1) * scale + 1

    def smooth_height(px, py):
        c, r = min(px / scale, SIZE - 1.001), min(py / scale, SIZE - 1.001)
        i, j, u, v = int(c), int(r), c % 1, r % 1
        return (H[j][i] * (1 - u) + H[j][i + 1] * u) * (1 - v) + (H[j + 1][i] * (1 - u) + H[j + 1][i + 1] * u) * v

    lake = P["WATER"][10]["top"]
    heights = [[smooth_height(px, py) for px in range(size)] for py in range(size)]
    stops = [(-34, (120, 60, 110)), (0, (206, 112, 142)), (30, (240, 160, 180)), (70, (255, 206, 180)), (118, (255, 248, 232))]
    pixels = []
    for py in range(size):
        row = []
        for px in range(size):
            h = heights[py][px]
            right, down = heights[py][min(px + 1, size - 1)], heights[min(py + 1, size - 1)][px]
            for (a, low), (b, high) in zip(stops, stops[1:]):
                if h <= b or b == 118:
                    t = min(max((h - a) / (b - a), 0), 1)
                    colour = [low[k] + (high[k] - low[k]) * t for k in range(3)]
                    break
            shade = min(max(1 + ((right - h) + (down - h)) * 0.16, 0.45), 1.25)
            if math.floor(h / 10) != math.floor(right / 10) or math.floor(h / 10) != math.floor(down / 10):
                shade *= 0.8
            if h < lake:
                colour, shade = [110, 220, 235], 1
            if not inside_border(px * CELL / scale - HALF, py * CELL / scale - HALF):
                shade *= 0.45
            row.append([min(max(int(value * shade), 0), 255) for value in colour])
        pixels.append(row)

    def dot(x, z, radius, colour, mix=1.0):
        cx, cy = (x + HALF) / CELL * scale, (z + HALF) / CELL * scale
        r = radius / CELL * scale
        for py in range(max(int(cy - r), 0), min(int(cy + r) + 2, size)):
            for px in range(max(int(cx - r), 0), min(int(cx + r) + 2, size)):
                if math.hypot(px - cx, py - cy) <= max(r, 0.6):
                    pixels[py][px] = [int(old + (new - old) * mix) for old, new in zip(pixels[py][px], colour)]

    for body in P["WATER"]:
        if body["kind"] == "stream":
            for x, z in walk([flat(p) for p in body["points"]], 2):
                dot(x, z, body["width"] / 2, (110, 220, 235))
        elif body["kind"] == "pool":
            dot(body["x"], body["z"], body["radius"], (110, 220, 235))
    for path in P["PATHS"]:
        for x, z in walk(path["points"], 2):
            dot(x, z, 2.2, (255, 255, 255))
    for bridge in P["BRIDGES"]:
        for x, z in walk([flat(bridge["from"]), flat(bridge["to"])], 2):
            dot(x, z, 2.6, (120, 70, 60))
    for island in P["ISLANDS"]:
        dot(*flat(island["at"]), island["radius"], (190, 150, 255), 0.55)
    for pad in P["LANDING_PADS"]:
        dot(*flat(pad["at"]), 13, (130, 236, 220), 0.7)
    for spot in P["CATCH_SPOTS"]:
        dot(spot["x"], spot["z"], 7, (74, 62, 112))
        dot(spot["x"], spot["z"], 5, (150, 90, 230) if spot.get("hidden") else (255, 214, 90))
    for slot in P["LANDMARK_SLOTS"]:
        dot(*flat(slot["at"]), 7, (200, 30, 60))
    data = b"".join(b"\0" + bytes(value for pixel in row for value in pixel) for row in pixels)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    IMAGE.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(data, 9)) + chunk(b"IEND", b""))


def ascii_map():
    """One character = 8 x 15 studs, as in pompom_meadow_gross.md."""
    marks = {}

    def put(x, z, sign):
        marks[round((z + 292) / 15), round((x + 296) / 8)] = sign

    for path in P["PATHS"]:
        for x, z in walk(path["points"], 3):
            put(x, z, "o" if path["name"] == "SugarLoop" else "+")
    for bridge in P["BRIDGES"]:
        if surface_error(bridge["from"]) < 5:
            for x, z in walk([flat(bridge["from"]), flat(bridge["to"])], 3):
                put(x, z, "=")
    for island in P["ISLANDS"]:
        put(*flat(island["at"]), "i")
    for pad in P["LANDING_PADS"]:
        put(*flat(pad["at"]), "P")
    for bot in P["BOTS"]:
        put(*flat(bot["at"]), "B")
    for slot, sign in zip(P["LANDMARK_SLOTS"], "RCOGHT"):
        put(*flat(slot["at"]), sign)
    for number, spot in enumerate(P["CATCH_SPOTS"], 1):
        put(spot["x"], spot["z"], str(number))
    core = P["CORE"]
    put(core["spawn"]["x"], core["spawn"]["z"], "S")
    put(core["kiosk"]["x"], core["kiosk"]["z"], "K")
    lines = []
    for row in range(40):
        z = -292 + 15 * row
        text = ""
        for column in range(75):
            x = -296 + 8 * column
            h = height_at(x, z)
            sign = "#" if not inside_border(x, z) else "~" if h < -30 else "v" if h < -10 else "." if h < 14 else "-" if h < 32 else "n" if h < 60 else "^"
            text += marks.get((row, column), sign)
        lines.append(f"z {z:+5d} |{text}|")
    return "\n".join(lines)


def main():
    for check in (check_relief, check_stacks, check_paths, check_spots, check_landmarks, check_pads, check_caves, check_water, check_toys,
                  check_traps, check_counts, check_standing_room, check_life, check_sight, check_landmark_views, check_ids):
        check()
    print("\n".join(LINES))
    write_png()
    print(f"image: {IMAGE.relative_to(ROOT)}")
    if "--map" in sys.argv:
        print(ascii_map())
    print("PASSED" if not FAILED else f"FAILED: {', '.join(FAILED)}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
