"""Waterfalls that follow the real rock: reads the wall behind every fall in Studio and writes one mesh per fall.

  python tools/falls.py write OUT_DIR
  python tools/falls.py lay OUT_DIR        preview on the stage (nothing uploaded), with drops and mist

A fall is a few strands of different width and length, not a curtain: they leave the lip, fall free, hit ledges, turn white there
and split. Behind them lies a thin wet film with gaps. At the foot a torn ring of foam.
"""
import json
import math
import random
import sys
from pathlib import Path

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
		for u = -fall.width * 0.6, fall.width * 0.6, 1 do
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


class Fall:
    def __init__(self, text):
        name, lip, way, width, tall, down, rows = text.split(";")
        self.name, self.lip = name, [float(n) for n in lip.split(",")]
        dx, dz = (float(n) for n in way.split(","))
        self.dir, self.side = (dx, dz), (dz, -dx)  # Y x dir
        self.width, self.tall, self.down = float(width), float(tall), float(down)
        self.rock = [[float(n) for n in row.split()] for row in rows.split("/")]
        self.v, self.c, self.f = [], [], []
        self.beams = []  # [from, to, direction there, direction here, width, speed]

    def rock_at(self, y, u):
        r = min(max((0.4 - y) / self.down, 0), len(self.rock) - 1)
        c = min(max(u + self.width * 0.6, 0), len(self.rock[0]) - 1)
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
        rows = [(0.15, start - 1.5, 0)] + rows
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
        small = self.tall < 6
        half = self.width / 2
        # strands beside each other with gaps; the widest is not in the middle
        u, spans = -half, []
        while u < half - 0.8:
            wide = rng.choice((1.3, 1.9, 2.6, 3.8, 5.0)) * (0.8 if small else 1) * max(1, self.width / 20)
            wide = min(wide, half - u + 0.6)
            spans.append((u + wide / 2, wide))
            u += wide + rng.choice((0.0, 0.3, 0.9, 1.8)) * (0.6 if small else 1)
        for at, wide in spans:
            self.strand(rng, at, wide * 1.12)
        for at, wide in spans:
            self.beam(rng, at, wide * 1.7 + 0.6, 0.9)
        for _ in range(1 if small else int(self.width / 6) + 2):
            wide = self.width * rng.uniform(0.25, 0.42)
            self.beam(rng, rng.uniform(-half + wide * 0.4, half - wide * 0.4), wide, 1.5)
        if not small:
            for sign in (-1, 1):  # side trickles over the wet rock
                self.beam(rng, sign * half * rng.uniform(1.0, 1.12), rng.uniform(1.6, 2.6), 0.35)
        self.foam(rng)

    def write(self, folder):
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
        end = self.path(0, 0.5, 0.7)[1][-1][1]
        return {"name": name, "foot": [round(k, 1) for k in self.point(end + 1, 0, -self.tall)], "lip": [round(k, 1) for k in self.lip], "dir": [round(k, 3) for k in self.dir],
                "width": self.width, "tall": round(self.tall, 1), "triangles": len(self.f), "beams": self.beams}


LAY = """
local site = workspace.World.pompom_meadow
local folder = site:FindFirstChild("Falls") or Instance.new("Folder")
folder:ClearAllChildren()
folder.Name = "Falls" folder.Parent = site
local origin, count = Vector3.new(0, 0, 0), 0
for _, name in { "water_falls", "water_steps" } do
	local part = game.ServerStorage.StarPalsModels[name]:Clone() part.CanCollide = false part.CanQuery = false part.CanTouch = false part.CastShadow = false part.Transparency = 0.4 part.Reflectance = 0
	part:PivotTo(CFrame.new(origin)) part.Parent = folder
end
local STREAKS = "%s"
local function v(a) return Vector3.new(a[1], a[2], a[3]) end
for _, fall in game:GetService("HttpService"):JSONDecode([==[%s]==]) do
	local holder = Instance.new("Part") holder.Name = "Run_" .. fall.name holder.Anchored = true holder.Transparency = 1 holder.Size = Vector3.one holder.CanCollide = false holder.CanQuery = false holder.CanTouch = false
	holder.CFrame = CFrame.new(origin + v(fall.foot)) holder.Parent = folder
	for index, one in fall.beams do
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = holder, holder
		local p, q, tp, tq = origin + v(one[1]), origin + v(one[2]), v(one[3]).Unit, v(one[4]).Unit
		a.WorldCFrame = CFrame.fromMatrix(p, tp, tp:Cross(Vector3.new(0.02, 0.03, 1)).Unit)
		b.WorldCFrame = CFrame.fromMatrix(q, tq, tq:Cross(Vector3.new(0.02, 0.03, 1)).Unit)
		local long = (q - p).Magnitude
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1, beam.CurveSize0, beam.CurveSize1 = a, b, long * 0.33, long * 0.33
		beam.FaceCamera, beam.Segments, beam.Width0, beam.Width1 = true, math.clamp(long // 3, 3, 10), one[5] * 0.85, one[5] * 1.1
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = STREAKS, Enum.TextureMode.Wrap, 13, one[6] * (if fall.tall < 6 then 0.7 else 1.5)
		beam.LightInfluence, beam.LightEmission, beam.Brightness, beam.Color = 1, 0.12, 1.15, ColorSequence.new(Color3.fromRGB(240, 248, 246))
		beam.Transparency = NumberSequence.new(0.05) beam.ZOffset = index %% 5 * 0.05
		beam.Parent = holder count += 1
	end
	local strong = fall.tall > 6
	local mist = Instance.new("ParticleEmitter")
	mist.Texture = "rbxasset://textures/particles/smoke_main.dds" mist.Rate = if strong then 5 + fall.width * 0.5 else 3 mist.Lifetime = NumberRange.new(2, 4)
	mist.Speed = if strong then NumberRange.new(2, 6) else NumberRange.new(0.4, 1.2) mist.SpreadAngle = Vector2.new(65, 65) mist.Acceleration = Vector3.new(0, if strong then -0.6 else 0, 0)
	local big = if strong then 5 + fall.width * 0.3 else 2.4
	mist.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, big * 0.35), NumberSequenceKeypoint.new(1, big) }) mist.Color = ColorSequence.new(Color3.fromRGB(232, 240, 240)) mist.LightInfluence = 1
	mist.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, 0.82), NumberSequenceKeypoint.new(1, 1) }) mist.RotSpeed = NumberRange.new(-14, 14) mist.Rotation = NumberRange.new(0, 360)
	mist.Shape = Enum.ParticleEmitterShape.Box
	holder.Size = Vector3.new(if math.abs(fall.dir[1]) > 0.7 then 3 else fall.width, 1, if math.abs(fall.dir[1]) > 0.7 then fall.width else 3)
	mist.Parent = holder
end
return #folder:GetChildren() .. " falls, " .. count .. " beams"
"""


def main():
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        if sys.argv[1] == "write":
            table = []
            for text in long_answer(studio, PROBE + BOX).splitlines():
                if text.startswith("Sill_"):
                    continue  # the steps of the river are rapids between stones
                fall = Fall(text)
                fall.build()
                table.append(fall.write(folder))
                print({k: v if k != "beams" else len(v) for k, v in table[-1].items()})
            (folder / "falls.txt").write_text(json.dumps(table, indent=1))
            merge(folder, [one["name"] for one in table if one["tall"] > 6], "water_falls")
            merge(folder, [one["name"] for one in table if one["tall"] <= 6], "water_steps")
            return
        names = ["water_falls", "water_steps"] if "stocked" not in sys.argv else []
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
