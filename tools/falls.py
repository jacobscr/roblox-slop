"""Waterfalls that follow the real rock: reads the wall behind every fall in Studio and lays the water from ledge to ledge.

  python tools/falls.py write OUT_DIR             reads the rock (changes nothing in Studio), writes rocks.txt, falls.txt and the three pieces
  python tools/falls.py plan OUT_DIR ROCKS.txt    the same from rock that was read before, without Studio
  python tools/falls.py lay OUT_DIR               preview of the three pieces (nothing uploaded), then lays everything
  python tools/falls.py lay OUT_DIR stocked       lays everything with the uploaded pieces

High falls: three small meshes for all of them (tools/model/water.py), scaled: dense strands that split on ledges and join again,
thin veils beside them, foam where they land. Stones at the lip hold the water back, so it is never wider than its channel.
Along every strand runs one narrow Beam for the movement. Low steps of the brook keep their own mesh (water_steps).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent / "model"))
import water
from highland import long_answer, merge
from model_preview import STOCK, mesh_code
from sync import Studio

DEEP, MID, WHITE = (58, 96, 98), (120, 158, 156), (226, 236, 233)
PROBE = """
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Site = require(copy.pompom_meadow)
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain } params.IgnoreWater = true
local out = {}
for _, fall in Site.falls() do
	local lip, side = Site.ORIGIN + fall.lip, Vector3.yAxis:Cross(fall.dir)
	local tall = fall.lip.Y - fall.foot
	local down, reach = math.max(tall / 26, 0.5), tall * 0.45 + 7
	local rows = {}
	for y = 0.4, -tall - 0.01, -down do
		local row = {}
		for u = -fall.width * 0.5 - 9, fall.width * 0.5 + 9, 1 do
			local from = lip + side * u + fall.dir * reach + Vector3.yAxis * y
			local hit = workspace:Raycast(from, -fall.dir * (reach + 14), params)
			table.insert(row, string.format("%.1f", if hit then reach - hit.Distance else -14))
		end
		table.insert(rows, table.concat(row, " "))
	end
	table.insert(out, string.format("%s;%f,%f,%f;%f,%f;%f;%f;%f;", fall.id, fall.lip.X, fall.lip.Y, fall.lip.Z, fall.dir.X, fall.dir.Z, fall.width, tall, down) .. table.concat(rows, "/"))
end
copy:Destroy()
local text = table.concat(out, "\\n")
"""
BOX = """local box = game.ServerStorage:FindFirstChild("LongAnswer") or Instance.new("Folder") box.Name = "LongAnswer" box.Parent = game.ServerStorage
for n = 1, #text, 40000 do box:SetAttribute("P" .. (n - 1) // 40000, string.sub(text, n, n + 39999)) end
return tostring(#text)"""


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


def wave(x, seed):
    return (math.sin(x * 1.3 + seed) + 0.6 * math.sin(x * 2.9 + seed * 2.3) + 0.35 * math.sin(x * 5.7 + seed * 4.1)) / 1.95


SIDE = 9  # studs of rock that are read on both sides of a fall, as in PROBE
BUDGET = 12500  # triangles of all water together; the stones come on top
LOW = 6  # falls up to this height are steps of the brook
MOST = {"Fall_1": 8, "Fall_2": 11, "Fall_3": 13, "LittleFall_1": 4, "LittleFall_2": 5, "RiverFall": 5, "Outflow": 5}  # dense pieces; keeps all falls together below 15,000 triangles


class Fall:
    def __init__(self, text):
        name, lip, way, width, tall, down, rows = text.split(";")
        self.name, self.lip = name, [float(n) for n in lip.split(",")]
        dx, dz = (float(n) for n in way.split(","))
        self.dir, self.side = (dx, dz), (dz, -dx)  # Y x dir
        self.width, self.tall, self.down = float(width), float(tall), float(down)
        self.rock = [[float(n) for n in row.split()] for row in rows.split("/")]
        self.v, self.c, self.f = [], [], []
        self.beams = []  # [from, to, direction there, direction here, width, speed, (handles)]
        self.pieces = []  # [name, x, y, z, yaw, roll, across, down, out] as scales of the piece
        self.stones = []  # [name, x, y, z, yaw, tilt, scale]
        self.sprays = []  # [kind, x, y, z, width, rate, size]
        self.knobs = []  # [u, y, half width, how far out, its stone]: stones in the wall on which strands part

    def rock_at(self, y, u):
        r = min(max((0.4 - y) / self.down, 0), len(self.rock) - 1)
        c = min(max(u + self.width * 0.5 + SIDE, 0), len(self.rock[0]) - 1)
        r0, c0 = int(r), int(c)
        r1, c1 = min(r0 + 1, len(self.rock) - 1), min(c0 + 1, len(self.rock[0]) - 1)
        a = self.rock[r0][c0] * (1 - c + c0) + self.rock[r0][c1] * (c - c0)
        b = self.rock[r1][c0] * (1 - c + c0) + self.rock[r1][c1] * (c - c0)
        return a * (1 - r + r0) + b * (r - r0)

    def point(self, out, u, y):
        return [self.lip[0] + self.dir[0] * out + self.side[0] * u, self.lip[1] + y, self.lip[2] + self.dir[1] * out + self.side[1] * u]

    def grid(self, rows):
        first, wide = len(self.v), len(rows[0])
        for row in rows:
            for p, col in row:
                self.v.append(p)
                self.c.append([round(max(0, min(255, k))) for k in col])
        for r in range(len(rows) - 1):
            for k in range(wide - 1):
                a, b, c, d = first + r * wide + k, first + r * wide + k + 1, first + (r + 1) * wide + k + 1, first + (r + 1) * wide + k
                self.f += [(a, b, c), (a, c, d)]

    def path(self, u, lift, speed):
        """How far out the water is at every height: thrown over the lip, never back into the rock, never inwards again."""
        out, rows, white, fell = max(self.rock_at(-0.4, u), -4.0), [], 0.0, 0.0
        start, base = out, out
        steps = max(int(self.tall / 1.3), 4)
        for n in range(steps + 1):
            y = -self.tall * n / steps
            free = base + speed * math.sqrt(max(fell, 0))
            wall = self.rock_at(y, u) + lift
            if wall > max(free, out) - 0.05 and n > 1:
                white, base, fell = min(1.0, white + 0.75), wall, 0.0  # lands on a ledge and is thrown off again
                out = max(out, wall)
            else:
                out = max(out, free)
                white *= 0.86
            fell += self.tall / steps
            rows.append((y, out, white))
        return start, rows

    def strand(self, rng, u, wide, first=0.0, last=1.0, front=0.5):
        start, rows = self.path(u, front, rng.uniform(0.55, 0.9))
        seed = rng.uniform(0, 20)
        grid = []
        if first == 0:  # the stream that runs to the lip
            for back, y in ((1.8, -0.9), (0.7, 0.06)):  # comes up out of the river: a flat piece on the water shows as a plate
                grid.append([(self.point(start - back, u + k * wide * 0.56, y - abs(k) * 0.2), mix(DEEP, MID, 0.25)) for k in (-1, -0.5, 0, 0.5, 1)])
        for n, (y, out, white) in enumerate(rows):
            t = n / (len(rows) - 1)
            if t < first - 0.001 or t > last + 0.001:
                continue
            here = wide * (0.5 + 0.13 * wave(t * self.tall / 7, seed) + 0.32 * white - 0.12 * t)
            if first > 0:
                here *= min(1, 0.25 + (t - first) * 5)
            if last < 1:
                here *= max(0.02, min(1, (last - t) * 6))
            drift = 0.3 * wave(t * self.tall / 11, seed + 4)
            row = []
            for k in (-1, -0.5, 0, 0.5, 1):
                streak = wave(k * 2.4 + t * self.tall / 9, seed + 7) * 0.24
                tone = 0.25 + 0.4 * t + 0.6 * white + streak
                col = mix(DEEP, MID, tone * 2) if tone < 0.5 else mix(MID, WHITE, tone * 2 - 1)
                row.append((self.point(out + (1 - k * k) * 0.45 * wide / 3, u + drift + k * here, y), col))
            grid.append(row)
        if len(grid) > 1:
            self.grid(grid)

    def beam(self, rng, u, wide, lift):
        """The same way as a strand, as running bands: a new one wherever the water lands on a ledge."""
        start, rows = self.path(u, lift, rng.uniform(0.6, 0.9))
        rows = [(0.06, start - 0.5, 0)] + rows
        cuts = [0] + [n for n in range(3, len(rows) - 3) if rows[n][2] > 0.74 and rows[n][2] > rows[n - 1][2]] + [len(rows) - 1]
        while len(cuts) > 4:  # drop the shortest piece
            n = min(range(1, len(cuts) - 1), key=lambda i: cuts[i + 1] - cuts[i - 1])
            cuts.pop(n)
        speed = rng.uniform(0.85, 1.2)
        for a, b in zip(cuts, cuts[1:]):
            (y0, o0, _), (y1, o1, _) = rows[a], rows[b]
            first, last = rows[min(a + 1, b)], rows[max(b - 1, a)]
            way = [(first[1] - o0, first[0] - y0), (o1 - last[1], y1 - last[0])]
            turn = [[round(k, 3) for k in (self.dir[0] * o, y, self.dir[1] * o)] for o, y in way]
            self.beams.append([[round(k, 2) for k in self.point(o0, u, y0)], [round(k, 2) for k in self.point(o1, u, y1)], *turn, round(wide, 2), round(speed, 2)])

    def foam(self, rng):
        _, rows = self.path(0, 0.5, 0.7)
        out = rows[-1][1]
        ring = max(int(self.width * 1.4), 12)
        wide = self.width * 0.5
        inner, outer, rim = [], [], []
        for n in range(ring + 1):
            a = 2 * math.pi * n / ring
            jag = 1 + 0.22 * wave(a * 1.0 if n < ring else 0, 3.3) + 0.1 * math.sin(a * 5 + 1)
            for row, far, tone in ((inner, 0.35, 1.0), (outer, 0.8, 0.9), (rim, 1.1, 0.35)):
                row.append((self.point(out + 0.6 + math.sin(a) * far * (1.6 + wide * 0.22) * jag, math.cos(a) * far * wide * jag, -self.tall + (0.22 if row is not rim else 0.03)), mix(MID, WHITE, tone)))
        middle = [(self.point(out + 0.6, 0, -self.tall + 0.3), WHITE)] * (ring + 1)
        self.grid([middle, inner, outer, rim])

    def build(self):
        rng = random.Random(self.name)
        if self.tall > LOW:
            return self.build_high(rng)
        half = self.width / 2
        # strands beside each other with gaps; the widest is not in the middle
        u, spans = -half, []
        while u < half - 0.8:
            wide = min(rng.choice((1.3, 1.9, 2.6, 3.8, 5.0)) * 0.8, half - u + 0.6)
            spans.append((u + wide / 2, wide))
            u += wide + rng.choice((0.0, 0.3, 0.9, 1.8)) * 0.6
        for at, wide in spans:
            self.strand(rng, at, wide * 1.12)
        for at, wide in spans:
            self.beam(rng, at, wide * 1.3, 0.9)
        self.foam(rng)

    # High falls ---------------------------------------------------------------------------

    def wall(self, y, u, wide):
        return max(self.rock_at(y, u + k * wide) for k in (-0.35, 0, 0.35))

    def edge(self, u):
        """Where the river ends: just before the rock drops off below its bed."""
        return min(max(self.rock_at(-1.9, u) - 0.6, -3.0), 5.0)

    def fly(self, u, wide, out, y, lift, slow, through=False):
        """From a lip to the next ledge or to the foot: (height, out, landed there). The way is out = speed * sqrt(fallen)."""
        speed, here, slope, bulge = slow, y, None, 0
        while here > -self.tall:
            here = max(here - 0.5, -self.tall)
            fallen = y - here
            for knob in self.knobs if not through else []:
                at, top, half, front, _ = knob
                if here <= top < here + 0.5 and abs(u - at) < half and fallen > 1:
                    return top, front, True
            wall = self.wall(here, u, wide) + lift
            need = (wall - out) / math.sqrt(fallen)
            if through or here < -self.tall + 3.5:  # no more steps
                speed = max(speed, min(need, 2.2))
            elif fallen <= 5:  # sloping rock right behind the lip is one slide, not many small steps
                if need > 1.35:
                    bulge = max(bulge, need)  # the slide must pass over the highest rock on its way, but not hang far in front of its end
                    slope = (here, min(out + bulge * math.sqrt(fallen), wall + 1.2))
                elif not slope:
                    speed = max(speed, need)
            elif slope:
                return *slope, True
            elif need > speed:
                if need > 1.35 or need > speed * 1.3:
                    return here, wall, True
                speed = need
        return -self.tall, out + speed * math.sqrt(y + self.tall), False

    def piece(self, name, u, to, wide, y, end, out, far):
        """A mesh from (out, y) to (far, end); it leans a little when it ends at another place than below its lip."""
        size = water.SIZE[name]
        down, throw = y - end, max(far - out, 0.5)
        self.pieces.append([name, *(round(k, 2) for k in self.point(out, u, y)), round(math.degrees(math.atan2(-self.dir[0], -self.dir[1])), 1),
                            round(-math.degrees(math.asin(max(-0.3, min(0.3, (to - u) / down)))), 2), round(wide / size[0], 3), round(down / size[1], 3), round(throw / size[2], 3)])

    def flow(self, rng, u, to, wide, y, end, out, far):
        """Running threads exactly on the same parabola: a Beam with these handles is one."""
        down, throw, front = y - end, max(far - out, 0.5), 0.3
        here, there = self.point(out + front, u, y + 0.05), self.point(far + front, to, end)
        way = [self.dir[0] * throw / 2 + self.side[0] * (to - u) / 2, -down, self.dir[1] * throw / 2 + self.side[1] * (to - u) / 2]
        self.beams.append([[round(k, 2) for k in here], [round(k, 2) for k in there], [round(self.dir[0], 3), 0, round(self.dir[1], 3)], [round(k, 3) for k in way], round(wide, 2),
                           round(rng.uniform(0.85, 1.2), 2), round(throw / 3, 2), round(math.hypot(*way) * 2 / 3, 2)])

    def spans(self, rng):
        """Strands along the lip with stones between them: (middle, width). One is the largest by far, one gap is wide."""
        n = 2 if self.width < 12 else 3 if self.width < 24 else 4
        pattern = {2: ((1.0, 0.42), (0.5, 1.0)), 3: ((0.36, 1.0, 0.58), (1.0, 0.3, 0.62)), 4: ((0.5, 1.0, 0.24, 0.68), (0.7, 0.26, 1.0, 0.42))}[n]
        pattern = rng.choice(pattern)
        gaps = [(0.19, 0.09, 0.13)[k] * self.width * rng.uniform(0.85, 1.15) for k in range(n - 1)]
        grow = (self.width * 0.96 - sum(gaps)) / sum(pattern)
        u, out, between = -self.width * 0.48, [], []
        for k in range(n):
            out.append((u + pattern[k] * grow / 2, pattern[k] * grow))
            u += pattern[k] * grow
            if k < n - 1:
                between.append(u + gaps[k] / 2)
                u += gaps[k]
        return out, between, gaps

    def stones_in_wall(self, rng, spans):
        """A stone below the two widest strands, each at its own height: there the water turns white and parts."""
        shares = (0.36, 0.6) if rng.random() < 0.5 else (0.57, 0.33)
        widest = sorted(spans, key=lambda one: -one[1])
        for (u, wide), share in zip(widest[1:3] if self.name == "Fall_3" else widest[:1 if self.width < 12 else 2], shares):  # the widest of Fall_3 stays whole, it hides the grotto
            top, out, y = -self.tall * share, self.edge(u), 0.0
            while True:
                end, far, ledge = self.fly(u, wide, out, y, 0.45, 0.6)
                if end <= top or not ledge:
                    out += (far - out) * math.sqrt(max(y - top, 0) / (y - end))
                    break
                out, y = far, end
            scale = min(max(wide * 0.9, 3.5) / 6.3, 1.5)
            at = u + rng.choice((-0.12, 0.12)) * wide
            self.stone(rng, "boulder_small", at, out + 0.5 - 2.2 * scale, top - 3.3 * scale, scale, turn=rng.uniform(-14, 14))
            self.knobs.append([at, top, wide * 0.5, out + 0.9, self.stones.pop()])

    def build_high(self, rng):
        spans, between, gaps = self.spans(rng)
        open_end = self.lip[1] - self.tall < -60  # ends in the clouds: nothing to land on
        foot = -self.tall - 0.35
        if self.tall > 25 and not open_end:
            self.stones_in_wall(rng, spans)
        most, landed, hits, ledges = MOST.get(self.name, 8), [], [], []
        todo = [(u, wide, self.edge(u), 0.0, rng.uniform(-0.02, 0.02), 0, n) for n, (u, wide) in enumerate(spans)]
        while todo:
            todo.sort(key=lambda one: (-one[3], -one[1]))  # from the top down, the wide ones first
            u, wide, out, y, drift, hops, own_line = todo.pop(0)
            full = len([p for p in self.pieces if p[0] == "water_core"]) + len(todo) + 1 >= most  # enough: from here everything runs down in one go
            end, far, ledge = self.fly(u, wide, out, y, 0.45, rng.uniform(0.5, 0.72), full or hops > 3)
            to = u + (rng.uniform(-0.03, 0.03) + drift) * (y - end)
            to = min(max(to, -self.width * 0.54), self.width * 0.54)
            more = 1.15 if ledge and y - end < 7 else 1  # a short step shows only the closed upper part of the piece, the rest runs on inside the rock
            self.piece("water_core", u, u + (to - u) * more, wide * 1.12, y, y - (y - end) * more if ledge else foot, out, out + (far - out) * math.sqrt(more))
            if y - end > 4.5:
                for k in ((-0.24, 0.26) if wide > 4.4 else (0.0,)):
                    self.flow(rng, u + k * wide, to + k * wide * 0.9, min(wide * (0.55 if wide > 4.4 else 0.9), 3.6), y, end, out, far)
            self.stones += [knob[4] for knob in self.knobs if ledge and knob[1] == end and knob[4] not in self.stones]  # only stones that water falls on
            if not ledge:
                hits.append((to, wide, far))
                continue
            if y - end > 4:
                ledges.append((to, wide, far, end))
            # on a ledge a wide strand parts round the stone; where another one has landed close by, the two run on as one
            parts = [(to, wide * rng.uniform(0.9, 1.15), drift)]
            if wide > 2.6 and y - end > 4.5:
                lean = rng.choice((-1, 1))
                parts = [(to - lean * wide * 0.3, wide * 0.55, -lean * 0.03), (to + lean * wide * 0.46, wide * 0.36, lean * rng.uniform(0.04, 0.12))]
            for at, own, drift in parts:
                if any(abs(at - a) < (own + b) * 0.3 and abs(end - c) < 4 and line != own_line for a, b, c, line in landed):
                    continue
                landed.append((at, own, end, own_line))
                todo.append((at, own, far - 0.2, end + 0.1, drift, hops + 1, own_line))
        # veils: in the gaps, beside the strands and over the wet rock at both ends
        half = self.width / 2
        for u in between[:2] + [-half * 0.94, half * 0.9]:
            wide, out, y = rng.uniform(2.2, 3.4) * max(1, self.width / 20), self.edge(u) - 0.2, -0.15
            for _ in range(3):
                end, far, ledge = self.fly(u, wide, out, y, 0.25, 0.42)
                if y - end > 2 or not ledge:
                    more = 1.1 if ledge and y - end < 7 else 1
                    self.piece("water_veil", u, u + rng.uniform(-0.5, 0.5), wide, y, y - (y - end) * more if ledge else foot, out, out + (far - out) * math.sqrt(more))
                if not ledge:
                    break
                out, y, wide = far, end + 0.1, wide * rng.uniform(0.8, 1.2)
        for u, wide, far, end in sorted(ledges, key=lambda one: -one[1])[:2 if self.width >= 20 else 1]:
            self.splash(rng, u, far + 0.1, end - 0.1, wide * 0.52, 1.1)
        self.stones_of(rng, between, gaps, hits, open_end)
        if not open_end:
            hits.sort(key=lambda one: -one[1])
            for u, wide, far in hits[:3 if self.width >= 20 else 2]:
                self.splash(rng, u, far + 0.4, -self.tall + 0.12, max(wide * 0.95, 2.4), max(wide * 0.7, 2.2))
        self.spray_of(hits, ledges, open_end)

    def splash(self, rng, u, out, y, across, deep):
        size = water.SIZE["water_foam"]
        yaw = math.degrees(math.atan2(-self.dir[0], -self.dir[1])) + rng.uniform(-14, 14)
        self.pieces.append(["water_foam", *(round(k, 2) for k in self.point(out, u, y)), round(yaw, 1), 0, round(across / size[0], 3), round(min(0.5 + across * 0.2, 1.4), 3), round(deep / size[2], 3)])

    def stone(self, rng, name, u, out, y, scale, turn=None):
        yaw = rng.uniform(0, 360) if turn is None else turn + math.degrees(math.atan2(-self.dir[0], -self.dir[1]))
        self.stones.append([name, *(round(k, 2) for k in self.point(out, u, y)), round(yaw), round(rng.uniform(-9, 9), 1), round(scale, 3)])

    def stones_of(self, rng, between, gaps, hits, open_end):
        for u, gap in zip(between, gaps):  # stones in the lip, the water goes round them
            scale = max(gap * 1.25, 1.3) / 6.3
            self.stone(rng, "boulder_small", u, self.edge(u) + 0.5, -2.2 * scale - 0.5, scale)
        for side in (-1, 1):  # the river reaches further than the fall: there the bank closes it
            u = side * self.width * 0.49
            first, limit = u, self.width * 0.5 + SIDE
            while abs(u) < limit and self.rock_at(0.3, u) < self.edge(u) - 0.8:
                u += side * 0.5
            short = abs(u - first)
            if short > 5:
                scale = min((short + 2.5) / 6.3, 1.8)
                at = first + side * (3.1 * scale - 0.3)
                self.stone(rng, "boulder_small", at, min(self.edge(at) + 0.3, self.rock_at(-3, at)), 1.4 - 3.5 * scale, scale)
            elif short > 0.5:
                scale = (short + 1.8) / 6.3
                self.stone(rng, "boulder_small", first + side * (short / 2 + 0.3), self.edge(first) + 0.5, -2.0 * scale, scale)
        if open_end or not hits:
            return
        far = sum(one[2] for one in hits) / len(hits)
        half, big = self.width / 2, min(max(self.width / 20, 0.6), 1.15)
        for u, out, scale in ((-0.98, 1.0, 0.95), (0.8, 2.4, 0.8), (-0.72, 3.6, 0.55), (1.12, -0.4, 1.1), (0.6, 5.2, 0.4))[:5 if self.width >= 14 else 2]:  # the middle stays free: one walks behind the falls
            self.stone(rng, "boulder_small", u * half + rng.uniform(-0.5, 0.5), far + out * big, -self.tall - 1.0 * scale * big, scale * big)

    def spray_of(self, hits, ledges, open_end):
        if not hits:
            return
        u = sum(a * b for a, b, _ in hits) / sum(b for _, b, _ in hits)
        far, strong = sum(one[2] for one in hits) / len(hits), min(max(self.width / 20, 0.5), 1.3)
        spot = lambda u, out, y: [round(k, 2) for k in self.point(out, u, y)]
        self.sprays.append(["mist", *spot(u, far + 1, -self.tall + 0.8), round(self.width * 0.8, 1), round(9 * strong + 3, 1), round(5 + 5 * strong, 1)])
        if self.name in ("Fall_1", "Fall_2", "Fall_3", "LittleFall_2"):
            self.sprays.append(["drops", *spot(u, far + 0.6, -self.tall + 0.3), round(self.width * 0.7, 1), round(min(18 + 16 * strong, 40), 1), round(0.9 + 0.5 * strong, 2)])
        if self.name == "Fall_2" and ledges:
            at, wide, out, y = max(ledges, key=lambda one: one[1])
            self.sprays.append(["mist", *spot(at, out + 0.4, y + 0.3), round(wide, 1), 7, 4])

    def write(self, folder):
        row = {"name": "water_" + self.name.lower(), "foot": [round(k, 1) for k in self.point(self.path(0, 0.5, 0.7)[1][-1][1] + 1, 0, -self.tall)], "lip": [round(k, 1) for k in self.lip],
               "dir": [round(k, 3) for k in self.dir], "width": self.width, "tall": round(self.tall, 1), "beams": self.beams, "pieces": self.pieces, "stones": self.stones, "sprays": self.sprays}
        if self.tall > LOW:
            return row
        normal = [[0.0, 0.0, 0.0] for _ in self.v]
        for a, b, c in self.f:
            u, w = [self.v[b][k] - self.v[a][k] for k in range(3)], [self.v[c][k] - self.v[a][k] for k in range(3)]
            cross = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            for i in (a, b, c):
                normal[i] = [m + k for m, k in zip(normal[i], cross)]
        out = []
        for m in normal:
            if m[0] * self.dir[0] + m[2] * self.dir[1] + m[1] < 0:
                m = [-k for k in m]
            m = [m[0], abs(m[1]) + 0.35 * math.sqrt(sum(k * k for k in m)), m[2]]  # a little sky light, so the shadow side is not black
            size = math.sqrt(sum(k * k for k in m)) or 1
            out.append([round(k / size, 3) if size > 1e-6 else (0, 1, 0)[i] for i, k in enumerate(m)])
        name = "water_" + self.name.lower()
        data = {"name": name, "v": [[round(k, 3) for k in p] for p in self.v], "c": self.c, "n": out, "f": [[*t, *t] for t in self.f],
                "info": {"material": "SmoothPlastic", "double": True}}
        (folder / f"{name}.json").write_text(json.dumps(data))
        return {**row, "triangles": len(self.f)}


LAY = """
local site = workspace.World.pompom_meadow
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Models, Growth = require(copy.Models), require(copy.Growth)
local folder = site:FindFirstChild("Falls") or Instance.new("Folder")
folder:ClearAllChildren()
folder.Name = "Falls" folder.Parent = site
local count = { pieces = 0, stones = 0, beams = 0, sprays = 0 }
local CLEAR = { water_core = 0.18, water_veil = 0.62, water_foam = 0.22, water_steps = 0.4 }
local function water(name, at, scale)
	local part = Models.put(folder, name, at, scale, { shadow = false })
	part.Transparency, part.Reflectance, part.DoubleSided = CLEAR[name], 0, true
	count.pieces += 1
end
water("water_steps", CFrame.identity, 1)
local STREAKS = "%s"
local function v(a) return Vector3.new(a[1], a[2], a[3]) end
local function steps(list)
	local points = {}
	for i, one in list do points[i] = NumberSequenceKeypoint.new(one[1], one[2]) end
	return NumberSequence.new(points)
end
for _, fall in game:GetService("HttpService"):JSONDecode([==[%s]==]) do
	for _, one in fall.pieces do
		local at = CFrame.new(one[2], one[3], one[4]) * CFrame.Angles(0, math.rad(one[5]), 0) * CFrame.Angles(0, 0, math.rad(one[6]))
		water(one[1], at, Vector3.new(one[7], one[8], one[9]))
	end
	for _, one in fall.stones do
		local at = CFrame.new(one[2], one[3], one[4]) * CFrame.Angles(math.rad(one[6]), math.rad(one[5]), 0)
		if Growth.put(folder, one[1], at, one[7], true) then count.stones += 1 end
	end
	local holder = Instance.new("Part") holder.Name = "Run_" .. fall.name holder.Anchored = true holder.Transparency = 1 holder.Size = Vector3.one holder.CanCollide = false holder.CanQuery = false holder.CanTouch = false holder.CastShadow = false
	holder.CFrame = CFrame.new(v(fall.foot)) holder.Parent = folder
	for index, one in fall.beams do
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = holder, holder
		local p, q, tp, tq = v(one[1]), v(one[2]), v(one[3]).Unit, v(one[4]).Unit
		a.WorldCFrame = CFrame.fromMatrix(p, tp, tp:Cross(Vector3.new(0.02, 0.03, 1)).Unit)
		b.WorldCFrame = CFrame.fromMatrix(q, tq, tq:Cross(Vector3.new(0.02, 0.03, 1)).Unit)
		local long = (q - p).Magnitude
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1, beam.CurveSize0, beam.CurveSize1 = a, b, one[7] or long * 0.33, one[8] or long * 0.33
		beam.FaceCamera, beam.Segments, beam.Width0, beam.Width1 = true, math.clamp(long // 2.5, 4, 14), one[5] * 0.8, one[5] * 1.1
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = STREAKS, Enum.TextureMode.Wrap, 11 + index %% 4 * 2, one[6] * (if fall.tall < 6 then 0.7 else 1.5)
		beam.LightInfluence, beam.LightEmission, beam.Brightness, beam.Color = 1, 0.12, 1.15, ColorSequence.new(Color3.fromRGB(240, 248, 246))
		beam.Transparency = steps({ { 0, 1 }, { 0.14, 0.05 }, { 0.9, 0.05 }, { 1, 0.9 } }) beam.ZOffset = index %% 5 * 0.05
		beam.Parent = holder count.beams += 1
	end
	for _, one in fall.sprays do
		local drops, size = one[1] == "drops", one[7]
		local base = Instance.new("Part") base.Name = "Spray_" .. one[1] base.Anchored = true base.Transparency = 1 base.CanCollide = false base.CanQuery = false base.CanTouch = false base.CastShadow = false
		base.Size = Vector3.new(one[5], 0.5, 2.5)
		base.CFrame = CFrame.lookAlong(v({ one[2], one[3], one[4] }), v({ fall.dir[1], 0, fall.dir[2] })) base.Parent = folder
		local puff = Instance.new("ParticleEmitter")
		puff.Texture, puff.Rate, puff.EmissionDirection = "rbxasset://textures/particles/smoke_main.dds", one[6], Enum.NormalId.Top
		puff.Shape, puff.LightInfluence, puff.Color = Enum.ParticleEmitterShape.Box, 1, ColorSequence.new(Color3.fromRGB(236, 243, 243))
		puff.Rotation, puff.RotSpeed = NumberRange.new(0, 360), NumberRange.new(-16, 16)
		if drops then -- short white bursts that fall back into the pool
			puff.Lifetime, puff.Speed, puff.SpreadAngle, puff.Acceleration = NumberRange.new(0.45, 0.95), NumberRange.new(6, 15), Vector2.new(34, 34), Vector3.new(0, -32, 0)
			puff.Size = steps({ { 0, size * 0.5 }, { 0.5, size }, { 1, size * 1.5 } })
			puff.Transparency = steps({ { 0, 0.35 }, { 0.5, 0.5 }, { 1, 1 } })
		else
			puff.Lifetime, puff.Speed, puff.SpreadAngle, puff.Acceleration = NumberRange.new(2, 4), NumberRange.new(1.5, 5), Vector2.new(55, 55), Vector3.new(0, -0.5, 0)
			puff.Size = steps({ { 0, size * 0.35 }, { 1, size } })
			puff.Transparency = steps({ { 0, 1 }, { 0.2, 0.78 }, { 1, 1 } })
		end
		puff.Parent = base count.sprays += 1
	end
end
copy:Destroy()
return game:GetService("HttpService"):JSONEncode(count)
"""
KINDS = ["water_core", "water_veil", "water_foam"]


def plan(folder, text):
    """falls.txt and the meshes from the rock that was read."""
    (folder / "rocks.txt").write_text(text)
    water.main(folder)
    each = {name: len(json.loads((folder / f"{name}.json").read_text())["f"]) for name in KINDS}
    table, sum_ = [], {"triangles": 0, "beams": 0, "sprays": 0, "stones": 0}
    count = {name: 0 for name in KINDS}
    dropped = 0
    for line in text.splitlines():
        if line.startswith("Sill_"):
            continue  # the steps of the river are rapids between stones
        fall = Fall(line)
        fall.build()
        table.append(fall.write(folder))
    weight = lambda: sum(row.get("triangles", 0) + sum(each[p[0]] for p in row["pieces"]) for row in table)
    while weight() > BUDGET:  # the smallest veil of all goes first
        veils = [(p[6 + 1] * p[8], row, p) for row in table for p in row["pieces"] if p[0] == "water_veil"]
        if not veils:
            break
        _, row, piece = min(veils, key=lambda one: one[0])
        row["pieces"].remove(piece)
        dropped += 1
    for row in table:
        row["triangles"] = row.get("triangles", 0) + sum(each[p[0]] for p in row["pieces"])
        for piece in row["pieces"]:
            count[piece[0]] += 1
        for key in sum_:
            sum_[key] += row[key] if key == "triangles" else len(row[key])
        print({k: len(v) if k in ("beams", "pieces", "stones", "sprays") else v for k, v in row.items()})
    print("TOTAL", sum_, count, "veils left out", dropped, "ERROR too many" if sum_["triangles"] > BUDGET or sum_["sprays"] > 12 else "")
    (folder / "falls.txt").write_text(json.dumps(table, separators=(",", ":")))
    steps = [one["name"] for one in table if one["tall"] <= LOW]
    if steps:
        merge(folder, steps, "water_steps")


def main():
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "plan":
        return plan(folder, Path(sys.argv[3]).read_text())
    studio = Studio()
    try:
        if sys.argv[1] == "write":
            plan(folder, long_answer(studio, PROBE + BOX))
            return
        names = KINDS if "stocked" not in sys.argv else []  # water_steps is always the uploaded one
        studio.run(STOCK % json.dumps(names))
        for name in names:
            print(studio.run(mesh_code(folder / f"{name}.json")))
        paint = (Path(__file__).parent.parent / "src/shared/Config/PaintIds.luau").read_text(encoding="utf-8")
        streaks = paint.split('SP_WaterStreaks = "')[1].split('"')[0]
        print(studio.run(LAY % (streaks, (folder / "falls.txt").read_text())))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
