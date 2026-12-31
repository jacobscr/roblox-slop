"""Checks the third relief of Bubble Meadow without Studio: reads world/Meadow3Plan.luau, computes the ground with the
formulas of world/Relief3.luau and tests the rules of docs/KONZEPT.md, "Gelaende Fassung 3".

  python3 tools/relief3_check.py            all checks, writes docs/bilder/relief3-hoehen.png, exit code 1 on a failure
  python3 tools/relief3_check.py --map      also prints the height map as text
  python3 tools/relief3_check.py --at X Z   ground height at a point

Standard library only. The numbers come from the Luau file itself, so they cannot drift apart. The formulas are a
transcription: whoever changes `evaluate` in Relief3.luau changes `ground_step` here too. Not checked: how the voxels
look, what the noise outside the border does, and whether a Roblox character really gets around every corner.
"""

import heapq
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "world" / "Meadow3Plan.luau"
PICTURE = ROOT / "docs" / "bilder" / "relief3-hoehen.png"

CELL = 4  # one voxel
SPEED = 16  # studs per second
MAX_SLOPE = 35  # degrees, ways
CLIMB = 50  # degrees, what a character may climb off the ways (StarterPlayer.CharacterMaxSlopeAngle)
MIN_RELIEF = 140
FLAT_RANGE, FLAT_SIDE = 2, 50
SELL_SECONDS = 15


# Luau data -> Python ---------------------------------------------------------------

class Opaque:
    """Anything that comes from Roblox or another module: colours, enums, old plan."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Opaque()

    def __call__(self, *args):
        return Opaque()


class Table(dict):
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name) from None


TOKEN = re.compile(r"""\s+|--\[\[.*?\]\]|--[^\n]*|(?P<number>\d+\.?\d*(?:e-?\d+)?)|(?P<string>"[^"\n]*")
    |(?P<name>[A-Za-z_]\w*)|(?P<sign>::|->|\.\.|~=|==|<=|>=|[-+*/%^#(){}\[\]=,;.:<>?|&])""", re.X | re.S)


class Reader:
    """Just enough Luau for a data file: locals, assignments, tables, calls, arithmetic, casts."""

    def __init__(self, text, scope):
        self.tokens, self.at, self.scope = [], 0, scope
        place = 0
        while place < len(text):
            match = TOKEN.match(text, place)
            if not match:
                raise SyntaxError(f"line {text.count(chr(10), 0, place) + 1}: {text[place:place + 20]!r}")
            if match.lastgroup:
                self.tokens.append((match.lastgroup, match.group(match.lastgroup), text.count("\n", 0, place) + 1))
            place = match.end()
        self.tokens.append(("end", "", 0))

    def peek(self, ahead=0):
        return self.tokens[min(self.at + ahead, len(self.tokens) - 1)][1]

    def take(self, expected=None):
        kind, value, line = self.tokens[self.at]
        if expected is not None and value != expected:
            raise SyntaxError(f"line {line}: expected {expected!r}, found {value!r}")
        self.at += 1
        return value

    def skip_type(self):
        depth = 0
        while True:
            value = self.peek()
            if value in ("{", "(", "["):
                depth += 1
            elif value in ("}", ")", "]"):
                if depth == 0:
                    return
                depth -= 1
            elif depth == 0 and value in (",", "=", ";", ""):
                return
            self.take()
            # At depth 0 a type goes on only after one of these signs.
            if depth == 0 and self.peek() not in (".", "?", "|", "&", "->") and self.peek(-1) not in (".", "|", "&", "->"):
                return

    def run(self):
        while self.tokens[self.at][0] != "end":
            word = self.peek()
            if word == "export" or (word == "type" and self.tokens[self.at + 1][0] == "name"):
                while self.peek() != "=":
                    self.take()
                self.take()
                self.skip_type()
            elif word == "return":
                return
            else:
                local = word == "local"
                if local:
                    self.take()
                targets = [self.target()]
                while self.peek() == ",":
                    self.take()
                    targets.append(self.target())
                self.take("=")
                values = [self.expression()]
                while self.peek() == ",":
                    self.take()
                    values.append(self.expression())
                for (owner, name), value in zip(targets, values, strict=True):
                    owner[name] = value

    def target(self):
        owner, name = self.scope, self.take()
        while self.peek() == ".":
            self.take()
            owner, name = owner[name], self.take()
        return owner, name

    def expression(self):
        value = self.product()
        while self.peek() in ("+", "-"):
            value = value + self.product() if self.take() == "+" else value - self.product()
        return value

    def product(self):
        value = self.unary()
        while self.peek() in ("*", "/"):
            value = value * self.unary() if self.take() == "*" else value / self.unary()
        return value

    def unary(self):
        if self.peek() == "-":
            self.take()
            return -self.unary()
        value = self.primary()
        while True:
            sign = self.peek()
            if sign == ".":
                self.take()
                value = getattr(value, self.take())
            elif sign == "[":
                self.take()
                value = value[int(self.expression()) - 1]
                self.take("]")
            elif sign == "(":
                value = value(*self.arguments())
            elif sign == "::":
                self.take()
                self.skip_type()
            else:
                return value

    def arguments(self):
        self.take("(")
        result = []
        while self.peek() != ")":
            result.append(self.expression())
            if self.peek() == ",":
                self.take()
        self.take(")")
        return result

    def primary(self):
        kind, value, line = self.tokens[self.at]
        if kind == "number":
            self.take()
            return float(value)
        if kind == "string":
            self.take()
            return value[1:-1]
        if value == "{":
            return self.table()
        if value == "(":
            self.take()
            inner = self.expression()
            self.take(")")
            return inner
        if value == "function":  # only the height hook; its body is one return statement
            while self.take() != "end":
                pass
            return Opaque()
        self.take()
        if value in ("true", "false"):
            return value == "true"
        if value == "nil":
            return None
        if value not in self.scope:
            raise NameError(f"line {line}: {value}")
        return self.scope[value]

    def table(self):
        self.take("{")
        items, fields = [], Table()
        while self.peek() != "}":
            if self.tokens[self.at][0] == "name" and self.peek(1) == "=":
                name = self.take()
                self.take()
                fields[name] = self.expression()
            else:
                items.append(self.expression())
            if self.peek() in (",", ";"):
                self.take()
        self.take("}")
        return items if items else fields


def spiral_points(shape, degrees):
    count = math.ceil(shape.turns * 360 / degrees)
    points = []
    for index in range(count + 1):
        t = index / count
        angle = math.radians(shape.start + shape.turns * 360 * t)
        reach = shape.r1 + (shape.r2 - shape.r1) * t
        points.append((shape.x + math.cos(angle) * reach, shape.y1 + (shape.y2 - shape.y1) * t, shape.z + math.sin(angle) * reach))
    return points


def with_roads(shapes, roads, shoulder):
    return shapes + [
        Table(kind="road", points=road.points, width=road.width + 2, shoulder=shoulder) for road in roads if road.get("bed") is not False
    ]


def load():
    relief = Table(spiralPoints=spiral_points, withRoads=with_roads, paths=lambda village, roads: village + roads)
    scope = {
        "require": lambda _: Opaque(), "script": Opaque(), "table": Opaque(), "Color3": Opaque(), "Enum": Opaque(),
        "Vector3": Table(new=lambda x, y, z: (x, y, z)), "Vector2": Table(new=lambda x, z: (x, z)),
    }
    reader = Reader(PLAN.read_text(encoding="utf-8"), scope)

    class Scope(dict):
        def __setitem__(self, name, value):
            dict.__setitem__(self, name, relief if name == "Relief3" else value)

    reader.scope = Scope(scope)
    reader.run()
    return reader.scope["Plan"]


# The height field, transcribed from Relief3.luau --------------------------------------

def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def segment(x, z, x1, z1, x2, z2):
    dx, dz = x2 - x1, z2 - z1
    square = dx * dx + dz * dz
    t = min(max(((x - x1) * dx + (z - z1) * dz) / square, 0), 1) if square > 0 else 0
    return math.hypot(x - (x1 + dx * t), z - (z1 + dz * t)), t


def line_distance(points, x, z):
    if len(points) == 1:
        return math.hypot(x - points[0][0], z - points[0][2]), points[0][1]
    nearest, height = math.inf, points[0][1]
    for a, b in zip(points, points[1:]):
        side, t = segment(x, z, a[0], a[2], b[0], b[2])
        if side < nearest:
            nearest, height = side, a[1] + (b[1] - a[1]) * t
    return nearest, height


def ellipse(x, z, s):
    return math.sqrt(((x - s.x) / s.rx) ** 2 + ((z - s.z) / s.rz) ** 2)


def swing(x, z):
    return math.sin(x / 19 + z / 43) * math.cos(z / 23 - x / 51)


def up(height, target, amount):
    return height + max(target - height, 0) * amount


def down(height, target, amount):
    return height + min(target - height, 0) * amount


def ground_step(s, height, x, z):
    kind = s.kind
    if kind == "mound":
        return height + s.height * (1 - smoothstep(0, 1, ellipse(x, z, s)))
    if kind == "plateau":
        return height + (s.top - height) * (1 - smoothstep(0, s.edge, (ellipse(x, z, s) - 1) * min(s.rx, s.rz)))
    if kind == "ramp":
        side, t = segment(x, z, s.x1, s.z1, s.x2, s.z2)
        return height + (s.y1 + (s.y2 - s.y1) * t - height) * (1 - smoothstep(s.width / 2, s.width / 2 + 4, side))
    if kind == "ridge":
        side, crest = line_distance(s.points, x, z)
        return up(height, crest, 1 - smoothstep(s.width / 2, s.width / 2 + s.flank, side))
    if kind == "steps":
        side, top = line_distance(s.points, x, z)
        out = side - s.radius + s.get("wobble", 0) * swing(x, z)
        rise, target = (top - s.foot) / s.count, top
        for step in range(1, int(s.count) + 1):
            target -= rise * smoothstep(step * s.tread - s.cliff, step * s.tread, out)
        reach = s.count * s.tread
        return up(height, target, 1 - smoothstep(reach, reach + s.cliff, out))
    if kind == "river":
        side, floor = line_distance(s.points, x, z)
        half, shelf = s.width / 2, s.get("shelf")
        if shelf:
            foot = half + s.wall / 2
            target = floor + shelf.up * smoothstep(half, foot, side)
            return down(height, target, 1 - smoothstep(foot + shelf.width, foot + shelf.width + s.wall / 2, side))
        return down(height, floor, 1 - smoothstep(half, half + s.wall, side))
    if kind == "basin":
        return down(height, s.floor, 1 - smoothstep(0, s.wall, (ellipse(x, z, s) - 1) * min(s.rx, s.rz)))
    if kind == "spire":
        return up(height, s.top, 1 - smoothstep(s.radius, s.radius + s.flank, math.hypot(x - s.x, z - s.z)))
    if kind == "spiral":
        dx, dz = x - s.x, z - s.z
        reach = math.hypot(dx, dz)
        part = (math.degrees(math.atan2(dz, dx)) - s.start) % 360 / 360
        for turn in range(math.ceil(s.turns) + 1):
            t = (turn + part) / s.turns
            if t > 1:
                break
            edge = s.r1 + (s.r2 - s.r1) * t + s.width / 2
            height = up(height, s.y1 + (s.y2 - s.y1) * t, 1 - smoothstep(edge, edge + s.cliff, reach))
        summit = s.r2 - s.width / 2 - s.cliff
        return up(height, s.y2, 1 - smoothstep(summit, summit + s.cliff, reach))
    if kind == "road":
        side, target = line_distance(s.points, x, z)
        return height + (target - height) * (1 - smoothstep(s.width / 2, s.width / 2 + s.shoulder, side))
    raise ValueError(kind)


def box_of(s):
    if s.kind in ("mound", "plateau", "basin", "spiral", "spire"):
        if s.kind == "mound":
            rx, rz = s.rx, s.rz
        elif s.kind == "spiral":
            rx = rz = s.r1 + s.width / 2 + s.cliff
        elif s.kind == "spire":
            rx = rz = s.radius + s.flank
        else:
            grow = 1 + (s.edge if s.kind == "plateau" else s.wall) / min(s.rx, s.rz)
            rx, rz = s.rx * grow, s.rz * grow
        return s.x - rx, s.x + rx, s.z - rz, s.z + rz
    if s.kind == "ramp":
        points, reach = [(s.x1, 0, s.z1), (s.x2, 0, s.z2)], s.width / 2 + 4
    else:
        points = s.points
        reach = {
            "ridge": lambda: s.width / 2 + s.flank,
            "steps": lambda: s.radius + s.count * s.tread + s.cliff + s.get("wobble", 0),
            "river": lambda: s.width / 2 + s.wall + (s.shelf.width if "shelf" in s else 0),
            "road": lambda: s.width / 2 + s.shoulder,
        }[s.kind]()
    xs, zs = [p[0] for p in points], [p[2] for p in points]
    return min(xs) - reach, max(xs) + reach, min(zs) - reach, max(zs) + reach


class Ground:
    def __init__(self, spec):
        self.spec = spec
        self.shapes = [(box_of(shape), shape) for shape in spec.shapes]

    def inside(self, x, z):
        hit, border = False, self.spec.border
        before = border[-1]
        for point in border:
            if (point.z > z) != (before.z > z) and x < (before.x - point.x) * (z - point.z) / (before.z - point.z) + point.x:
                hit = not hit
            before = point
        return hit

    def border_distance(self, x, z):
        border = self.spec.border
        near = min(segment(x, z, a.x, a.z, b.x, b.z)[0] for a, b in zip(border, border[1:] + border[:1]))
        return -near if self.inside(x, z) else near

    def at(self, x, z):
        height = self.spec.base
        for (x1, x2, z1, z2), shape in self.shapes:
            if x1 <= x <= x2 and z1 <= z <= z2:
                height = ground_step(shape, height, x, z)
        if self.inside(x, z):
            return height
        border, outside, total, weights = self.spec.border, math.inf, 0, 0
        for a, b in zip(border, border[1:] + border[:1]):
            distance = segment(x, z, a.x, a.z, b.x, b.z)[0]
            weight = 1 / (distance + 2) ** 4
            total, weights, outside = total + a.top * weight, weights + weight, min(outside, distance)
        height += total / weights * smoothstep(0, 20, outside)  # the noise of Roblox is left out
        return height + (self.spec.discY - 4 - height) * smoothstep(26, 46, outside)


# Small tools ------------------------------------------------------------------------------

def walk_line(points, step=2.0):
    """Points every `step` studs along a line, heights in between."""
    yield points[0]
    for a, b in zip(points, points[1:]):
        count = max(round(math.hypot(b[0] - a[0], b[2] - a[2]) / step), 1)
        for index in range(1, count + 1):
            t = index / count
            yield tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def flat_length(points):
    return sum(math.hypot(b[0] - a[0], b[2] - a[2]) for a, b in zip(points, points[1:]))


def steepest(points):
    worst = (0.0, points[0])
    for a, b in zip(points, points[1:]):
        flat = math.hypot(b[0] - a[0], b[2] - a[2])
        if flat > 0:
            worst = max(worst, (math.degrees(math.atan2(abs(b[1] - a[1]), flat)), a))
    return worst


def cave_floor(cave, x, z):
    """Floor and ceiling of a cave at a column, or None."""
    if cave.kind == "dome":
        flat = ((x - cave.x) / cave.rx) ** 2 + ((z - cave.z) / cave.rz) ** 2
        return (cave.floor, cave.floor + cave.ry * math.sqrt(1 - flat)) if flat < 1 else None
    if cave.kind == "shaft":
        return (cave["from"], cave.to) if math.hypot(x - cave.x, z - cave.z) < cave.radius else None
    side, floor = line_distance(cave.points, x, z)
    return (floor, floor + cave.height) if side < cave.width / 2 else None


def solid_top(solid, x, z):
    if solid.kind == "island":
        flat = ((x - solid.x) / solid.rx) ** 2 + ((z - solid.z) / solid.rz) ** 2
        return solid.top + solid.dome * (1 - flat) if flat < 1 else None
    a, b = solid["from"], solid.to
    side, t = segment(x, z, a[0], a[2], b[0], b[2])
    return a[1] + (b[1] - a[1]) * t + 4 * solid.rise * t * (1 - t) if side < solid.radius else None


# The checks ----------------------------------------------------------------------------------

class Checker:
    def __init__(self, plan):
        self.plan, self.ground = plan, Ground(plan.RELIEF)
        self.failures, self.notes = [], []
        self.size = 153  # columns from -304 to 304
        self.axis = [-304 + CELL * index for index in range(self.size)]
        self.grid = [[self.ground.at(x, z) for x in self.axis] for z in self.axis]
        self.valid = [[self.ground.border_distance(x, z) < -2 for x in self.axis] for z in self.axis]

    def say(self, good, text):
        print(("  ok    " if good else "  FAIL  ") + text)
        if not good:
            self.failures.append(text)

    def water_at(self, x, z, height):
        lake = self.plan.WATER.lake
        if lake.x1 <= x <= lake.x2 and lake.z1 <= z <= lake.z2 and height < lake.top:
            return True
        for pool in self.plan.WATER.pools:
            if abs(x - pool.x) < pool.sx / 2 and abs(z - pool.z) < pool.sz / 2 and height < pool.y:
                return True
        for stream in self.plan.WATER.streams:
            if line_distance(stream.bed, x, z)[0] < stream.width / 2:
                return True
        return False

    def relief(self):
        print("\nRelief")
        cells = [(self.grid[k][i], self.axis[i], self.axis[k]) for k in range(self.size) for i in range(self.size) if self.valid[k][i]]
        low, high = min(cells), max(cells)
        self.say(high[0] - low[0] >= MIN_RELIEF, f"height range {high[0] - low[0]:.0f} studs (from {low[0]:.0f} at {low[1:]} to {high[0]:.0f} at {high[1:]}), rule {MIN_RELIEF}")
        dry = [c for c in cells if not self.water_at(c[1], c[2], c[0])]
        dry_low = min(dry)
        print(f"        dry ground alone: {high[0] - dry_low[0]:.0f} studs")
        shares = [0, 0, 0, 0]
        for k in range(1, self.size - 1):
            for i in range(1, self.size - 1):
                if self.valid[k][i]:
                    slope = math.degrees(math.atan(math.hypot(self.grid[k][i + 1] - self.grid[k][i - 1], self.grid[k + 1][i] - self.grid[k - 1][i]) / (2 * CELL)))
                    shares[0 if slope < 5 else 1 if slope < 20 else 2 if slope < 45 else 3] += 1
        total = sum(shares)
        print("        slopes: " + ", ".join(f"{name} {share / total:.0%}" for name, share in zip(("level under 5", "gentle to 20", "steep to 45", "cliff over 45"), shares)))

    def flat(self):
        square = self.plan.VILLAGE_SQUARE
        open_cell = [[self.valid[k][i] and ((x - square.x) / square.rx) ** 2 + ((z - square.z) / square.rz) ** 2 > 1 and not self.water_at(x, z, self.grid[k][i])
                      for i, x in enumerate(self.axis)] for k, z in enumerate(self.axis)]
        side = FLAT_SIDE // CELL + 1  # 13 columns, 48 studs between the outer ones
        found, least = [], (math.inf, 0, 0)
        for k in range(self.size - side + 1):
            for i in range(self.size - side + 1):
                heights = [self.grid[k + a][i + b] for a in range(side) for b in range(side) if open_cell[k + a][i + b]]
                if len(heights) < 0.75 * side * side:
                    continue
                spread = max(heights) - min(heights)
                place = (self.axis[i] + 24, self.axis[k] + 24)
                least = min(least, (spread, *place))
                if spread < FLAT_RANGE:
                    found.append(place)
        self.say(not found, f"flat windows of {FLAT_SIDE} x {FLAT_SIDE} outside water and square: {len(found)} {found[:6]}; flattest one varies by {least[0]:.1f} at {least[1:]}")

    def ways(self):
        print("\nWays")
        rows = []
        for road in self.plan.VILLAGE_PATHS + self.plan.ROADS:
            points = road.points if len(road.points[0]) == 3 else [(p[0], self.ground.at(*p), p[1]) for p in road.points]
            line = [(x, self.ground.at(x, z), z) for x, _, z in walk_line(points)]
            real, where = steepest(line)
            off = max(abs(a[1] - b[1]) for a, b in zip(walk_line(points), line)) if len(road.points[0]) == 3 else 0
            near = max(self.ground.border_distance(p[0], p[2]) for p in points)
            rows.append((road.name, flat_length(points), real, off, line))
            good = real <= MAX_SLOPE and off < 2.5 and near < -4
            detail = f"{road.name}: {flat_length(points):.0f} studs, {flat_length(points) / SPEED:.1f} s, y {min(p[1] for p in line):.0f} to {max(p[1] for p in line):.0f}, steepest {real:.0f} deg"
            self.say(good, detail + ("" if good else f" at ({where[0]:.0f}, {where[2]:.0f}), {off:.1f} off its plan, {near:.0f} to the border"))
        for bridge in self.plan.BRIDGES:
            slope, where = steepest(bridge.points)
            ends = []
            for x, y, z in (bridge.points[0], bridge.points[-1]):
                levels = [self.ground.at(x, z)] + [t for s in self.plan.SOLIDS if (t := solid_top(s, x, z)) is not None]
                levels += [self.nearest_way(x, y, z)] + [d.at[1] for d in self.plan.DECKS if math.hypot(x - d.at[0], z - d.at[2]) < d.diameter / 2 + 1]
                ends.append(min(abs(level - y) for level in levels))
            if bridge.get("to") == "part":
                ends[-1] = 0
            clear = [p[1] - self.ground.at(p[0], p[2]) for p in walk_line(bridge.points)]
            good = slope <= MAX_SLOPE and max(ends) < 2 and min(clear[3:-3]) > -1.5
            self.say(good, f"{bridge.name} ({bridge.kind}): {flat_length(bridge.points):.0f} studs, steepest {slope:.0f} deg, ends off by {ends[0]:.1f} and {ends[1]:.1f}, up to {max(clear):.0f} over ground, least {min(clear[3:-3]):.1f}")
        for way in self.plan.UNDER_PATHS:
            slope, _ = steepest(way.points)
            off = []
            for x, y, z in walk_line(way.points):
                floors = [f[0] for c in self.plan.CAVES if c.kind != "shaft" and (f := cave_floor(c, x, z))]
                off.append((min(abs(y - level) for level in floors + [self.ground.at(x, z)]), round(x), round(z)))
            self.say(slope <= MAX_SLOPE and max(off)[0] < 4, f"{way.name} (below): {flat_length(way.points):.0f} studs, steepest {slope:.0f} deg, floor off by at most {max(off)[0]:.1f} at {max(off)[1:]}")

    def nearest_way(self, x, y, z):
        best = math.inf
        for bridge in self.plan.BRIDGES:
            side, height = line_distance(bridge.points, x, z)
            if side < bridge.width / 2 and bridge.points[0] != (x, y, z) and bridge.points[-1] != (x, y, z):
                best = min(best, height, key=lambda h: abs(h - y))
        return best

    def loop(self):
        ways = {way.name: way for way in self.plan.ROADS + self.plan.BRIDGES}
        order = [ways[name] for name in self.plan.TRAM.order]
        points = []
        for way in order:
            if points:
                gap = math.dist(points[-1], way.points[0])
                if gap > 0.5:
                    self.say(False, f"the round has a gap of {gap:.1f} before {way.name}")
            points += way.points if not points else way.points[1:]
        self.say(math.dist(points[0], points[-1]) < 0.5, "the round is closed")
        length = flat_length(points)
        climb = sum(max(b[1] - a[1], 0) for a, b in zip(points, points[1:]))
        print(f"        round: {length:.0f} studs, {length / SPEED:.0f} s at {SPEED} studs/s, {climb:.0f} studs up and down, y {min(p[1] for p in points):.0f} to {max(p[1] for p in points):.0f}")
        self.say(points[:-1] == self.plan.TRAM.points, "tram points are the points of the round")
        off = [(round(line_distance(points, s.at[0], s.at[2])[0], 1), round(abs(line_distance(points, s.at[0], s.at[2])[1] - s.at[1]), 1), s.name) for s in self.plan.TRAM.stops]
        self.say(all(a < 2 and b < 1 for a, b, _ in off), f"tram stops lie on the round (sideways, height): {off}")

    def below(self):
        print("\nCaves")
        for cave in self.plan.CAVES:
            if cave.kind == "shaft":
                top = self.ground.at(cave.x, cave.z)
                self.say(cave.to >= top, f"shaft ({cave.x:.0f}, {cave.z:.0f}) from {cave['from']:.0f} opens at ground {top:.0f}")
                continue
            if cave.kind == "dome":
                samples = [(cave.x + a * cave.rx / 8, cave.z + b * cave.rz / 8) for a in range(-7, 8) for b in range(-7, 8) if a * a + b * b < 60]
            else:
                samples = [(p[0], p[2]) for p in walk_line(cave.points)]
            roofs = []
            for x, z in samples:
                floor, ceiling = cave_floor(cave, x, z)
                ground = self.ground.at(x, z)
                roofs.append((ground - ceiling, ground - floor, round(x), round(z)))
            if cave.kind == "dome":
                self.say(min(roofs)[0] >= 7, f"dome ({cave.x:.0f}, {cave.z:.0f}): floor {cave.floor:.0f}, thinnest roof {min(roofs)[0]:.0f} at {min(roofs)[2:]}")
            else:
                covered = [roof for roof in roofs if roof[0] >= 7]
                thin = [roof for roof in roofs if 0 <= roof[0] < 7]
                mouth = [roof for roof in roofs if roof[0] < 0]
                ends = [math.hypot(r[2] - p[0], r[3] - p[2]) for r in mouth + thin for p in [min((cave.points[0], cave.points[-1]), key=lambda q: math.hypot(r[2] - q[0], r[3] - q[2]))]]
                blind = []  # an end has to lie in a chamber or in the open
                for x, y, z in (cave.points[0], cave.points[-1]):
                    joined = any(c.kind == "dome" and cave_floor(c, x, z) for c in self.plan.CAVES)
                    if not joined and self.ground.at(x, z) - y > 3:
                        blind.append((round(x), round(z), round(self.ground.at(x, z) - y)))
                self.say(len(covered) > 2 and not blind and (not ends or max(ends) < 26), f"{'NO WAY OUT at ' + str(blind) + ' ' if blind else ''}tunnel to ({cave.points[0][0]:.0f}, {cave.points[0][2]:.0f}) from ({cave.points[-1][0]:.0f}, {cave.points[-1][2]:.0f}): {len(covered) * 2} studs covered, {len(thin) * 2} thin, {len(mouth) * 2} open at the ends")

    def on(self, kind, x, y, z):
        """Difference between y and what the thing is said to stand on."""
        if kind == "ground":
            return abs(self.ground.at(x, z) - y)
        if kind == "solid":
            return min([abs(t - y) for s in self.plan.SOLIDS if (t := solid_top(s, x, z)) is not None], default=99)
        if kind == "cave":
            return min([abs(f[0] - y) for c in self.plan.CAVES if (f := cave_floor(c, x, z)) and c.kind != "shaft"], default=99)
        if kind == "water":
            return abs(y - self.plan.WATER.lake.top) if self.ground.at(x, z) < self.plan.WATER.lake.top else 99
        if kind == "part":  # a rock or a deck that only a landmark brings
            return 0
        if kind == "tree":
            nest = self.plan.NEST
            return abs(nest.at[1] - y) if math.hypot(x - nest.at[0], z - nest.at[2]) <= nest.diameter / 2 else 99
        decks = [abs(d.at[1] - y) for d in self.plan.DECKS if math.hypot(x - d.at[0], z - d.at[2]) <= d.diameter / 2]
        return min(decks, default=0 if y - self.ground.at(x, z) > 0 else 99)

    def water(self):
        print("\nWater")
        water = self.plan.WATER
        for fall in water.falls:
            lip, foot = fall.lip, fall.foot
            bed, below = self.ground.at(lip[0], lip[2]), self.ground.at(foot[0], foot[2])
            self.say(abs(lip[1] - bed - 1.5) < 2.5 and below < foot[1] and lip[1] > foot[1], f"{fall.id}: {lip[1] - foot[1]:.0f} high, lip {lip[1] - bed:.1f} over its bed, foot {foot[1] - below:.1f} over the pool floor")
        for stream in water.streams:
            surface, worst = math.inf, (-math.inf, 0, 0)
            line = list(walk_line(stream.bed, 3))
            for x, _, z in line:
                bed = self.ground.at(x, z)
                worst = max(worst, (bed - surface, round(x), round(z)))
                surface = min(surface, bed + 1.5)
            self.say(worst[0] < 1.4, f"{stream.id}: {flat_length(stream.bed):.0f} studs, from {line[0][1]:.0f} down to {line[-1][1]:.0f}, nothing dams it (highest bump {worst[0]:.1f} against the water at {worst[1:]})")
        for pool in water.pools:
            edge = [(pool.x + side * pool.sx / 2, pool.z + t * pool.sz / 2) for side in (-1, 1) for t in (-0.9, -0.5, 0, 0.5, 0.9)] + [(pool.x + t * pool.sx / 2, pool.z - pool.sz / 2) for t in (-0.9, -0.5)]
            leaks = [(round(x), round(z), round(self.ground.at(x, z))) for x, z in edge if self.ground.at(x, z) < pool.y - 0.5
                     and all(line_distance(stream.bed, x, z)[0] > stream.width / 2 + 4 for stream in water.streams)]
            self.say(not leaks or pool.id == "LowerPool", f"{pool.id}: water {pool.y}, {len(leaks)} open places at its sides {leaks[:3]}{' (joins the lake)' if pool.id == 'LowerPool' else ''}")

    def places(self):
        print("\nPlaces")
        plan = self.plan
        for slot in plan.LANDMARK_SLOTS:
            ring = [self.ground.at(slot.x + math.cos(a / 8 * math.tau) * slot.radius * 0.8, slot.z + math.sin(a / 8 * math.tau) * slot.radius * 0.8) for a in range(8)]
            middle = self.ground.at(slot.x, slot.z)
            spread = max(ring + [middle]) - min(ring + [middle])
            top = slot.y + slot.height
            good = (self.on(slot.get("on", "ground"), slot.x, slot.y, slot.z) < 1.5) and self.ground.border_distance(slot.x, slot.z) < -slot.radius and (not slot.hero or slot.height >= 70 or top >= 70)
            self.say(good, f"{slot.id} ({slot.x:.0f}, {slot.z:.0f}): ground {middle:.1f}, plan {slot.y:.1f}, varies by {spread:.1f} within {slot.radius * 0.8:.0f}, top at y {top:.0f}")
        lists = [(p.id, "ground", (p.x, p.y, p.z)) for p in plan.LANDING_PADS + plan.BOTS]
        lists += [(s.id, s.on, (s.x, s.y, s.z)) for s in plan.CATCH_SPOTS + plan.HIDEOUTS]
        lists += [(v.id, v.get("on", "ground"), (v.x, v.y, v.z)) for v in plan.VIEWPOINTS]
        lists += [(f"sign {s.id}", {"meadow_crown": "tree", "meadow_grotto": "cave"}.get(s.id, "ground"), (s.sign.x, s.sign.y, s.sign.z)) for s in plan.SPOTS]
        for toy in plan.LAUNCHES + plan.LIFTS:
            stands = toy.get("on", {})
            lists.append((toy.id + " start", stands.get("from", "ground"), toy["from"]))
            lists.append((toy.id + " end", stands.get("to", "ground"), toy.to))
        lists += [(line.id + " start", line.on, line.start) for line in plan.ZIPS]
        wrong = [f"{name} ({p[0]:.0f}, {p[2]:.0f}): y {p[1]:.1f} is off by {d:.1f} ({kind}, ground {self.ground.at(p[0], p[2]):.1f})" for name, kind, p in lists if (d := self.on(kind, *p)) > 1.6]
        for text in wrong:
            self.say(False, text)
        self.say(not wrong, f"{len(lists)} pads, bots, spots, hideouts, viewpoints and toy ends stand where the plan says")
        for spot in plan.CATCH_SPOTS:
            if spot.on == "ground" and spot.id != "meadow_pond":
                reach = next((s.radius for s in plan.SPOTS if s.id == spot.id), 14) * 0.8
                around = [self.ground.at(spot.x + math.cos(a / 12 * math.tau) * reach, spot.z + math.sin(a / 12 * math.tau) * reach) for a in range(12)]
                self.say(max(around) - min(around) < 3, f"{spot.id}: ring varies by {max(around) - min(around):.1f}")
        for pad in plan.LANDING_PADS:
            around = [self.ground.at(pad.x + math.cos(a / 12 * math.tau) * pad.radius, pad.z + math.sin(a / 12 * math.tau) * pad.radius) for a in range(12)]
            self.say(max(around) - min(around) < 1.5, f"{pad.id}: varies by {max(around) - min(around):.1f}")
        for small in plan.SMALL:
            height = self.ground.at(small.x, small.z)
            close = min(line_distance([(p[0], 0, p[-1]) for p in way.points], small.x, small.z)[0] - way.width / 2 for way in plan.PATHS)
            slope = max(abs(self.ground.at(small.x + a, small.z + b) - height) / 4 for a, b in ((4, 0), (-4, 0), (0, 4), (0, -4)))
            if self.ground.border_distance(small.x, small.z) > -4 or slope > 1 or (close < 1 and small.id != "PetalGate"):  # the gate stands across its way
                self.say(False, f"small {small.id} ({small.x:.0f}, {small.z:.0f}): ground {height:.0f}, slope {slope:.1f}, {close:.0f} studs beside a way")
        districts = {slot.district for slot in plan.LANDMARK_SLOTS}
        counts = {d: (sum(h.district == d for h in plan.HIDEOUTS), sum(s.district == d and not s.hero for s in plan.LANDMARK_SLOTS)) for d in sorted(districts)}
        self.say(all(h >= 3 and m >= 3 for h, m in counts.values()), f"hideouts and medium set pieces per district: {counts}")

    def toys(self):
        print("\nSlides and ropes")
        for slide in self.plan.SLIDES:
            line = list(walk_line(slide.points))
            clear = [(p[1] - self.ground.at(p[0], p[2]), round(p[0]), round(p[2])) for p in line]
            slope = steepest(slide.points)[0]
            uphill = any(b[1] > a[1] for a, b in zip(slide.points, slide.points[1:]))
            length = sum(math.dist(a, b) for a, b in zip(slide.points, slide.points[1:]))
            crossing = [(round(y - self.ground.at(x, z)), way.name) for way in self.plan.PATHS for x, y, z in line if line_distance([(p[0], 0, p[-1]) for p in way.points], x, z)[0] < way.width / 2 and 3 < y - self.ground.at(x, z) < 7]
            self.say(min(clear[1:-1])[0] > 0.2 and slope < 55 and not uphill and not crossing, f"{slide.id}: {length:.0f} studs long, {slide.points[0][1] - slide.points[-1][1]:.0f} down, steepest {slope:.0f} deg, least clearance {min(clear)}, end {clear[-1][0]:.1f} over ground{', too low over ' + str(crossing[:2]) if crossing else ''}")
        for line in self.plan.ZIPS:
            clear = min((p[1] - 7 - self.ground.at(p[0], p[2]), round(p[0]), round(p[2])) for p in walk_line(line.points))
            self.say(clear[0] > 0, f"{line.id}: {flat_length(line.points):.0f} studs, bubble at least {clear[0]:.1f} over ground at {clear[1:]}")

        for rock in self.plan.SOLIDS:
            if "Isle" not in rock.id:
                continue
            under = rock.top - rock.depth
            ring = [(rock.x, rock.z)] + [(rock.x + math.cos(a / 8 * math.tau) * rock.rx * 0.8, rock.z + math.sin(a / 8 * math.tau) * rock.rz * 0.8) for a in range(8)]
            air = under - max(self.ground.at(*p) for p in ring)
            lines = [(way.name, way.points, 6) for way in self.plan.BRIDGES] + [(way.id, way.points, 5) for way in self.plan.SLIDES] + [(way.id, way.points, 8) for way in self.plan.ZIPS]
            hits = {name for name, points, room in lines for x, y, z in walk_line(points)
                    if ((x - rock.x) / (rock.rx + room)) ** 2 + ((z - rock.z) / (rock.rz + room)) ** 2 < 1 and under - room < y < rock.top + room}
            self.say(air >= 10 and not hits, f"{rock.id}: top y {rock.top:.0f}, {air:.0f} studs of air below{', IN THE WAY OF ' + str(hits) if hits else ''}")

    def stacks(self):
        print("\nThree levels")
        good_ones = 0
        for stack in self.plan.STACKS:
            x, z = stack.x, stack.z
            floors = [self.ground.at(x, z)] + [f[0] for c in self.plan.CAVES if c.kind != "shaft" and (f := cave_floor(c, x, z))]
            low = min(abs(level - stack.low) for level in floors)
            others = [self.ground.at(x, z)] + [t for s in self.plan.SOLIDS if (t := solid_top(s, x, z)) is not None]
            others += [h for b in self.plan.BRIDGES for d, h in [line_distance(b.points, x, z)] if d < 25]
            others += [n.at[1] for n in [self.plan.NEST] if math.hypot(x - n.at[0], z - n.at[2]) < 15]
            middle = min(abs(level - stack.middle) for level in others)
            high = min(abs(level - stack.high) for level in others)
            fine = low < 2 and middle < 3 and stack.middle - stack.low >= 10 and stack.high - stack.middle >= 10
            good_ones += fine and high < 3
            self.say(fine, f"{stack.id} ({x:.0f}, {z:.0f}): {stack.low:.0f} / {stack.middle:.0f} / {stack.high:.0f}, ground {self.ground.at(x, z):.0f}, {stack.what}{'' if high < 3 else ' (top level comes with a landmark)'}")
        self.say(good_ones >= 4, f"{good_ones} places have all three levels from terrain, bridges and floating rock alone, rule 4")

    def graph(self):
        """Edges a character can use: up to CLIMB degrees uphill, any way down; bridges and caves as lines."""
        limit = math.tan(math.radians(CLIMB)) * CELL
        size, edges = self.size, {}
        for k in range(size):
            for i in range(size):
                if not self.valid[k][i]:
                    continue
                here = self.grid[k][i]
                out = edges.setdefault((i, k), [])
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    ni, nk = i + a, k + b
                    if 0 <= ni < size and 0 <= nk < size and self.valid[nk][ni]:
                        flat = math.hypot(a, b)
                        if self.grid[nk][ni] - here <= limit * flat:
                            out.append(((ni, nk), flat * CELL))
        for way in self.plan.BRIDGES + self.plan.UNDER_PATHS + [r for r in self.plan.ROADS if r.get("bed") is not False]:
            before = None
            for index, (x, y, z) in enumerate(walk_line(way.points, CELL)):
                node = (way.name, index)
                edges.setdefault(node, [])
                if before:
                    edges[before].append((node, CELL))
                    edges[node].append((before, CELL))
                before = node
                cell = (round((x + 304) / CELL), round((z + 304) / CELL))
                if cell in edges and abs(self.grid[cell[1]][cell[0]] - y) < 3:
                    edges[node].append((cell, 1))
                    edges[cell].append((node, 1))
        return edges

    def cell(self, x, z):
        return round((x + 304) / CELL), round((z + 304) / CELL)

    @staticmethod
    def distances(edges, starts):
        far, queue = {start: 0.0 for start in starts}, [(0.0, 0, start) for start in starts]
        number = 0
        while queue:
            distance, _, node = heapq.heappop(queue)
            if distance > far[node]:
                continue
            for after, length in edges.get(node, ()):
                if distance + length < far.get(after, math.inf):
                    far[after] = distance + length
                    number += 1
                    heapq.heappush(queue, (far[after], number, after))
        return far

    def reach(self):
        print("\nGetting around (grid of 4 studs, climbs up to %d deg, falls anywhere)" % CLIMB)
        edges = self.graph()
        back = {node: [] for node in edges}
        for node, out in edges.items():
            for after, length in out:
                back[after].append((node, length))
        spawn = self.cell(0, 78)
        out, home = self.distances(edges, [spawn]), self.distances(back, [spawn])
        cells = [node for node in edges if isinstance(node[0], int)]
        trapped = [node for node in cells if node in out and node not in home]
        print(f"        {sum(n in out for n in cells) / len(cells):.0%} of the ground can be reached without toys, {sum(n in out and n in home for n in cells) / len(cells):.0%} there and back")
        groups = []
        rest = set(trapped)
        while rest:
            group, todo = [], [rest.pop()]
            while todo:
                i, k = todo.pop()
                group.append((i, k))
                for near in ((i + a, k + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    if near in rest:
                        rest.remove(near)
                        todo.append(near)
            groups.append((len(group), self.axis[group[0][0]], self.axis[group[0][1]], round(self.grid[group[0][1]][group[0][0]])))
        self.say(not trapped, f"cells one can fall into but not leave on foot: {len(trapped)} in {len(groups)} places (cells, x, z, y): {sorted(groups, reverse=True)[:8]}")
        sells = self.distances(back, [self.cell(p[0], p[2]) for p in self.plan.SELL_POINTS])
        kiosk = self.distances(back, [self.cell(*self.plan.SELL_POINTS[0][::2])])
        for spot in self.plan.CATCH_SPOTS:
            start = self.cell(spot.x, spot.z)
            extra = ""
            if spot.on == "cave":
                start = next(node for node in edges if node[0] == "BehindTheFalls" and node[1] == round(60 / CELL))
            elif spot.on == "tree":
                extra = " after the jump from the nest"
            seconds = sells[start] / SPEED
            self.say(seconds <= SELL_SECONDS, f"{spot.id}: {seconds:.1f} s to the nearest sell point{extra}, {kiosk[start] / SPEED:.1f} s to the kiosk, rule {SELL_SECONDS} s")
        for name, x, z in (("Pinwheel Field", -120, 212), ("windmill", -60, 246), ("lighthouse", 238, -8), ("lake beach", 172, -98), ("ravine ramp", -32, -178), ("stump", -60, -250), ("fairy ring", -174, -76), ("summit", -208, -18), ("spring", 222, -284)):
            node = self.cell(x, z)
            print(f"        spawn to {name}: {out[node] / SPEED:.0f} s" if node in out else f"        spawn to {name}: only with a toy")

    def sight(self):
        print("\nSight lines (ground only, no trees and no islands)")
        slots = {slot.id: slot for slot in self.plan.LANDMARK_SLOTS}
        for view in self.plan.VIEWPOINTS:
            hidden = []
            for name in view.sees:
                slot = slots[name]
                eye, aim = (view.x, view.y + 4.5, view.z), (slot.x, slot.y + slot.height * 0.8, slot.z)
                for step in range(1, 100):
                    t = step / 100
                    p = [eye[i] + (aim[i] - eye[i]) * t for i in range(3)]
                    if math.hypot(p[0] - slot.x, p[2] - slot.z) > slot.radius and math.hypot(p[0] - view.x, p[2] - view.z) > 6 and self.ground.at(p[0], p[2]) > p[1]:
                        hidden.append(f"{name} behind ({p[0]:.0f}, {p[2]:.0f})")
                        break
            self.say(not hidden, f"{view.id} sees {', '.join(view.sees)}{' BUT NOT ' + str(hidden) if hidden else ''}")
        heroes = [slot for slot in self.plan.LANDMARK_SLOTS if slot.hero]
        points = [(x, z) for x in range(-270, 271, 60) for z in range(-270, 271, 60) if self.ground.border_distance(x, z) < -8]
        for slot in heroes:
            seen = 0
            for x, z in points:
                eye = self.ground.at(x, z) + 4.5
                aim = slot.y + slot.height * 0.9
                seen += all(self.ground.at(x + (slot.x - x) * t, z + (slot.z - z) * t) <= eye + (aim - eye) * t for t in [i / 40 for i in range(1, 38)])
            print(f"        {slot.name}: top visible over the ground from {seen / len(points):.0%} of {len(points)} grid points")

    # Pictures ------------------------------------------------------------------------------

    def text_map(self):
        print("\nHeight map, 1 sign = 8 x 16 studs: ~ water, digits = height / 10, letters a.. = below zero in steps of 10")
        for z in range(-296, 297, 16):
            row = ""
            for x in range(-296, 297, 8):
                height = self.ground.at(x, z)
                if self.ground.border_distance(x, z) > 0:
                    row += "#"
                elif self.water_at(x, z, height):
                    row += "~"
                elif height < -2:
                    row += "abcde"[min(int(-height // 10), 4)]
                else:
                    row += "0123456789ABCDE"[int(max(height, 0) // 10)]
            print(f"{z:5d} |{row}|")

    def picture(self):
        scale, half = 2, 330
        size = 2 * half // 1
        colors = [(-80, (120, 116, 160)), (-50, (40, 110, 160)), (-28, (120, 200, 215)), (-15, (210, 200, 180)), (0, (110, 214, 170)), (25, (150, 220, 140)),
                  (45, (240, 214, 130)), (70, (244, 170, 150)), (126, (250, 240, 250))]
        ways = [([(p[0], 0, p[-1]) for p in way.points], way.width / 2) for way in self.plan.PATHS]
        bridges = [(b.points, b.width / 2) for b in self.plan.BRIDGES]
        step = size // (size // scale)
        count = size // step
        heights = [[self.ground.at(-half + i * step, -half + k * step) for i in range(count + 1)] for k in range(count + 1)]
        rows = []
        for k in range(count):
            row = bytearray()
            for i in range(count):
                x, z, height = -half + i * step, -half + k * step, heights[k][i]
                for (low, a), (high, b) in zip(colors, colors[1:]):
                    if height <= high or high == 126:
                        t = min(max((height - low) / (high - low), 0), 1)
                        color = [a[c] + (b[c] - a[c]) * t for c in range(3)]
                        break
                if self.water_at(x, z, height):
                    color = (70, 170, 225) if height > -32 else (40, 110, 190)
                light = 1 + max(min(((heights[k][i + 1] - height) * 0.5 + (heights[k + 1][i] - height)) / step * 0.35, 0.45), -0.55)
                if any(line_distance(points, x, z)[0] < width for points, width in bridges):
                    color, light = (200, 60, 120), 1
                elif any(line_distance(points, x, z)[0] < width for points, width in ways):
                    color = (255, 236, 190)
                pixel = bytes(int(min(max(c * light, 0), 255)) for c in color)
                row += pixel * 2
            rows += [b"\0" + bytes(row)] * 2

        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

        head = struct.pack(">IIBBBBB", count * 2, count * 2, 8, 2, 0, 0, 0)
        PICTURE.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))
        print(f"\nPicture: {PICTURE.relative_to(ROOT)}, {count * 2} x {count * 2}, 1 pixel = 1 stud")


def main():
    plan = load()
    if "--at" in sys.argv:
        place = sys.argv.index("--at")
        print(round(Ground(plan.RELIEF).at(float(sys.argv[place + 1]), float(sys.argv[place + 2])), 1))
        return
    check = Checker(plan)
    print(f"{len(plan.SHAPES)} landforms, {len(plan.ROADS)} roads, {len(plan.CAVES)} hollows, {len(plan.SOLIDS)} pieces of rock in the air")
    for step in (check.relief, check.flat, check.ways, check.loop, check.below, check.water, check.places, check.toys, check.stacks, check.reach, check.sight):
        step()
    if "--map" in sys.argv:
        check.text_map()
    check.picture()
    bottom = math.floor((plan.DISC_Y - 8) / 4) * 4
    columns, layers = (720 // 4) ** 2, (int(plan.TERRAIN.top) - bottom) // 4
    print(f"Terrain box: {columns} columns x {layers} layers = {columns * layers:,} voxels (before: {columns * 36:,})")
    print(f"\n{len(check.failures)} failures")
    for text in check.failures:
        print("  - " + text)
    sys.exit(1 if check.failures else 0)


if __name__ == "__main__":
    main()
