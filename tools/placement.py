"""Does everything stand where it belongs? Measures every placed model against the real ground, ways, water and neighbours.

  python tools/placement.py stock DIR [DIR ...]   collects the shapes of all models in stock out of their Blender json into CACHE
    ... --new DIR [DIR]                           models that are not uploaded yet, to try their places with `fit`
  python tools/placement.py export                reads terrain, ways and all placed models of the meadow out of Studio into CACHE
  python tools/placement.py check [--write] [name]   lists what breaks a rule of docs/STIL.md, "Platzierung"; no Studio needed
  python tools/placement.py fit NAME X Z YAW [Y] [--near R]      BEFORE placing: does it fit there? Lists what it would cut into and, with --near, the closest
                                                 places that are free. Exit code 1 when it does not fit. Needs stock (shape of NAME) and a fresh export
  python tools/placement.py fit LIST.json         the same for a whole list of tools/places.py; the entries are tested against one another as well
  python tools/placement.py count                 how many of each model stand on the map, and at most in one view

The shapes are the real ones (every corner of the mesh), not boxes: a tree whose trunk floats on its downhill side is found.
"""

import base64
import json
import math
import os
import pickle
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("LOCALAPPDATA", ".")) / "Temp" / "starpals_placement"
SITE = "pompom_meadow"
HALF, BOTTOM, TOP, VOXEL = 360, -104, 152, 4
CHUNK = 60000

BOX = """
local function leave(name, text)
	local box = game.ServerStorage:FindFirstChild("LongAnswer") or Instance.new("Folder") box.Name = "LongAnswer" box.Parent = game.ServerStorage
	for n = 1, #text, %d do box:SetAttribute("P" .. (n - 1) // %d, string.sub(text, n, n + %d - 1)) end
	return tostring(#text)
end
""" % (CHUNK, CHUNK, CHUNK)
# Occupancy of ground and water, 0..15 each in one byte, run lengths in two bytes.
TERRAIN = BOX + """
local half, bottom, top = %d, %d, %d
local out, last, run = {}, -1, 0
local b = buffer.create(3)
local pieces = {}
local function flush() if run > 0 then pieces[#pieces + 1] = string.char(last, run %% 256, run // 256) end end
for x = -half, half - 1, 40 do
	local region = Region3.new(Vector3.new(x, bottom, -half), Vector3.new(x + 40, top, half))
	local data = workspace.Terrain:ReadVoxelChannels(region, 4, { "SolidOccupancy", "LiquidOccupancy" })
	local solid, water = data.SolidOccupancy, data.LiquidOccupancy
	for i = 1, 10 do for j = 1, (top - bottom) / 4 do for k = 1, half / 2 do
		local v = math.round(solid[i][j][k] * 15) * 16 + math.round(water[i][j][k] * 15)
		if v ~= last or run == 65535 then flush() last, run = v, 1 else run += 1 end
	end end end
	task.wait()
end
flush()
local raw = table.concat(pieces)
return leave("t", buffer.tostring(game:GetService("EncodingService"):Base64Encode(buffer.fromstring(raw))))
""" % (HALF, BOTTOM, TOP)
# The true surface from above, one ray per stud, in sixteenths; plus distance to the nearest way in quarters.
HEIGHT = BOX + """
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain } params.IgnoreWater = true
local n = %d
local b = buffer.create(n * n * 2)
for i = 0, n - 1 do for k = 0, n - 1 do
	local hit = workspace:Raycast(Vector3.new(i - %d, 200, k - %d), Vector3.new(0, -320, 0), params)
	buffer.writei16(b, (i * n + k) * 2, if hit then math.round(hit.Position.Y * 16) else -32000)
end if i %% 40 == 0 then task.wait() end end
return leave("h", buffer.tostring(game:GetService("EncodingService"):Base64Encode(b)))
""" % (2 * HALF + 1, HALF, HALF)
WAYS = BOX + """
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Site = require(copy.pompom_meadow)
local lines = {}
for _, way in Site.ways do
	local points = {}
	for _, p in way.points do points[#points + 1] = string.format("%.2f,%.2f,%.2f", p.X, p.Y, p.Z) end
	lines[#lines + 1] = way.kind .. ";" .. way.half .. ";" .. table.concat(points, " ")
end
copy:Destroy()
return leave("w", table.concat(lines, "\\n"))
"""
UNITS = BOX + """
local site = workspace.World.%s
local lines = {}
local function numbers(cf) local t = { cf:GetComponents() } for i, v in t do t[i] = string.format(if i < 4 then "%%.3f" else "%%.5f", v) end return table.concat(t, ",") end
for _, part in site:GetDescendants() do
	if not part:IsA("BasePart") or part:FindFirstAncestor("Far") or part:FindFirstAncestor("Backdrop") or part:FindFirstAncestor("Ways") then continue end
	local path = string.sub(part:GetFullName(), #site:GetFullName() + 2)
	local kind = if part:IsA("MeshPart") then "mesh" elseif part.CanCollide then "box" else "aid"
	if kind == "aid" then continue end
	if kind == "mesh" and string.find(part.Name, "_far") then continue end
	local pivot = part:GetPivot().Position
	local mesh = if kind == "mesh" then part:GetAttribute("Mesh") or part.Name else part.Name
	lines[#lines + 1] = table.concat({ kind, mesh, path, string.format("%%.3f,%%.3f,%%.3f", part.Size.X, part.Size.Y, part.Size.Z), numbers(part.CFrame), string.format("%%.2f,%%.2f,%%.2f", pivot.X, pivot.Y, pivot.Z), if kind == "mesh" then part.MeshId else "" }, ";")
	if kind == "mesh" and part.CanCollide then lines[#lines + 1] = table.concat({ "box", "Mesh", path, string.format("%%.3f,%%.3f,%%.3f", part.Size.X, part.Size.Y, part.Size.Z), numbers(part.CFrame), string.format("%%.2f,%%.2f,%%.2f", pivot.X, pivot.Y, pivot.Z), if kind == "mesh" then part.MeshId else "" }, ";") end
end
return leave("u", table.concat(lines, "\\n"))
""" % SITE
MARKS = BOX + """
local out = {}
local tags = game:GetService("CollectionService")
local site = workspace.World.%s
for _, tag in { "LandingPad", "CatchSpot", "Kiosk", "BubbleLift", "Launcher", "Slide", "Zipline", "TramStop", "Resident" } do
	for _, one in tags:GetTagged(tag) do
		if one:IsDescendantOf(site) then local p = if one:IsA("PVInstance") then one:GetPivot().Position else nil
			if p then out[#out + 1] = tag .. ";" .. one.Name .. ";" .. string.format("%%.2f,%%.2f,%%.2f", p.X, p.Y, p.Z) end end
	end
end
for _, prompt in site:GetDescendants() do if prompt:IsA("ProximityPrompt") and prompt.Parent and prompt.Parent:IsA("BasePart") then local p = prompt.Parent.Position out[#out + 1] = "prompt;" .. prompt:GetFullName() .. ";" .. string.format("%%.2f,%%.2f,%%.2f", p.X, p.Y, p.Z) end end
local spawn = site:FindFirstChild("Spawn") if spawn then local p = spawn.Position out[#out + 1] = "spawn;Spawn;" .. string.format("%%.2f,%%.2f,%%.2f", p.X, p.Y, p.Z) end
return leave("m", table.concat(out, "\\n"))
""" % SITE


def fetch(studio, code: str) -> str:
    size = int(studio.run(code))
    text = "".join(studio.run(f'return "<" .. game.ServerStorage.LongAnswer:GetAttribute("P{n}") .. ">"').strip()[1:-1] for n in range((size + CHUNK - 1) // CHUNK))
    studio.run("game.ServerStorage.LongAnswer:Destroy() return 1")
    assert len(text) == size, (len(text), size)
    return text


def export() -> None:
    from sync import Studio

    CACHE.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        raw = np.frombuffer(base64.b64decode(fetch(studio, TERRAIN)), np.uint8).reshape(-1, 3)
        cells = np.repeat(raw[:, 0], raw[:, 1].astype(int) + raw[:, 2].astype(int) * 256)
        cells = cells.reshape(2 * HALF // VOXEL, (TOP - BOTTOM) // VOXEL, 2 * HALF // VOXEL)
        height = np.frombuffer(base64.b64decode(fetch(studio, HEIGHT)), "<i2").reshape(2 * HALF + 1, 2 * HALF + 1) / 16.0
        np.savez_compressed(CACHE / "ground.npz", solid=(cells >> 4) / 15, water=(cells & 15) / 15, height=height)
        for name, code in (("ways", WAYS), ("units", UNITS), ("marks", MARKS)):
            (CACHE / f"{name}.txt").write_text(fetch(studio, code), encoding="utf-8")
    finally:
        studio.close()
    print("exported", cells.shape, height.shape, len((CACHE / "units.txt").read_text(encoding="utf-8").splitlines()), "parts")


# Shapes -----------------------------------------------------------------------------------------------------------------

ENDINGS = "wood metal fabric glow stone leaves timber rock glass flesh shell lining sinter water cap stem grass mud stalk high low head top mid outer".split()
IDS = json.loads((ROOT / "world" / "model_ids.json").read_text(encoding="utf-8"))
MESH_OF = {re.search(r"\d+", entry["uri"]).group(): name for name, entry in IDS.items()}
FULL = {"cliff_tall", "lighthouse_lens", "sign_stone"}


def base(mesh: str) -> str:
    """tree_moss_leaves -> tree_moss"""
    mesh = re.sub(r"_far(_.*)?$", "", mesh)
    while "_" in mesh and mesh not in FULL and mesh.rsplit("_", 1)[1] in ENDINGS:
        mesh = mesh.rsplit("_", 1)[0]
    return mesh


def stock(folders: list, new=()) -> None:
    """The json files of a model folder are `v` corners and `f` faces; the newest file whose middle fits the uploaded mesh counts."""
    path = CACHE / "shapes.pkl"
    shapes = pickle.loads(path.read_bytes()) if path.exists() else {}
    files = defaultdict(list)
    for folder in folders:
        for file in Path(folder).rglob("*.json"):
            files[file.stem].append(file)
    missing = []
    for name, entry in IDS.items():
        want = np.array(entry.get("pivot") or [0, 0, 0], float)

        def off(v):  # the middle of the uploaded mesh tells the version, no Studio needed
            return np.abs(-(v.min(0) + v.max(0)) / 2 - want).max()

        if name in shapes and off(shapes[name][0]) < 0.02:
            continue
        for file in sorted(files[name], key=os.path.getmtime, reverse=True):
            data = json.loads(file.read_text(encoding="utf-8"))
            if "v" in data:
                v = np.array(data["v"], float)[:, :3]
                if off(v) < 0.02:
                    shapes[name] = (v.astype(np.float32), np.array([f[:3] for f in data["f"]], np.int32))
                    break
        else:
            missing.append(name)
    for folder in new:  # not uploaded yet: to try places with `fit` and offline_view
        for file in Path(folder).glob("*.json"):
            data = json.loads(file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "v" in data:
                shapes[file.stem] = (np.array(data["v"], np.float32)[:, :3], np.array([f[:3] for f in data["f"]], np.int32))
    path.write_bytes(pickle.dumps(shapes))
    print(len(shapes), "shapes, missing:", missing)


class Ground:
    ISO = 0.21  # share of a voxel at which Roblox draws the surface, measured against rays

    def __init__(self):
        data = np.load(CACHE / "ground.npz")
        self.solid, self.water, self.height = data["solid"], data["water"], data["height"]

    def _take(self, grid, p):
        q = (p - np.array([-HALF, BOTTOM, -HALF])) / VOXEL - 0.5
        i = np.floor(q).astype(int)
        f = q - i
        total = np.zeros(len(p))
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                    total += w * grid[np.clip(i[:, 0] + a, 0, grid.shape[0] - 1), np.clip(i[:, 1] + b, 0, grid.shape[1] - 1), np.clip(i[:, 2] + c, 0, grid.shape[2] - 1)]
        return total

    def top(self, x, z):
        """Height of the open ground, -2000 where there is none."""
        gx, gz = np.clip(x + HALF, 0, 2 * HALF - 0.01), np.clip(z + HALF, 0, 2 * HALF - 0.01)
        i, k = gx.astype(int), gz.astype(int)
        f, g = gx - i, gz - k
        h = self.height
        return (h[i, k] * (1 - f) + h[i + 1, k] * f) * (1 - g) + (h[i, k + 1] * (1 - f) + h[i + 1, k + 1] * f) * g

    def inside(self, p, margin=0.3):
        """In the ground, at least `margin` studs under its surface."""
        below = p[:, 1] < self.top(p[:, 0], p[:, 2]) - margin
        out = np.zeros(len(p), bool)
        if below.any():
            out[below] = self._take(self.solid, p[below] + [0, margin, 0]) > self.ISO
        return out

    def wet(self, p):
        return self._take(self.water, p) > 0.3

    def below(self, p, reach=6.0, step=0.15):
        """Studs from every point down to the ground; 0 when it is in it, `reach` when there is none."""
        gap = np.maximum(p[:, 1] - self.top(p[:, 0], p[:, 2]), 0)
        deep = p[:, 1] < self.top(p[:, 0], p[:, 2]) - 2  # under something: caves. Less deep: simply in the ground
        if deep.any():
            q, far = p[deep].copy(), np.full(deep.sum(), reach)
            for down in np.arange(0, reach, step):
                hit = (far == reach) & (self._take(self.solid, q - [0, down, 0]) > self.ISO)
                far[hit] = down
            gap[deep] = far
        return np.minimum(gap, reach)


class Unit:
    """One placed model: all meshes of the same name at the same pivot."""

    def __init__(self, name, path, pivot):
        self.name, self.path, self.pivot, self.parts = name, path, pivot, []

    def finish(self):
        self.points = np.concatenate([p for _, p, _ in self.parts])
        self.area = np.concatenate([a for _, _, (a, _) in self.parts])
        self.up = np.concatenate([u for _, _, (_, u) in self.parts])
        self.low, self.high = self.points.min(0), self.points.max(0)
        return self


def load():
    shapes = pickle.loads((CACHE / "shapes.pkl").read_bytes())
    units, boxes, unknown = {}, [], Counter()
    for line in (CACHE / "units.txt").read_text(encoding="utf-8").splitlines():
        kind, mesh, path, size, frame, pivot, uri = line.split(";")
        size, frame = np.array(list(map(float, size.split(",")))), list(map(float, frame.split(",")))
        at, turn = np.array(frame[:3]), np.array(frame[3:]).reshape(3, 3)
        if kind == "box":
            boxes.append((mesh, path, size, at, turn))
            continue
        number = re.search(r"\d+", uri)
        mesh = MESH_OF.get(number.group() if number else "", mesh)
        if mesh not in shapes:
            unknown[mesh] += 1
            continue
        v, f = shapes[mesh]
        low, high = v.min(0), v.max(0)
        world = ((v - (low + high) / 2) * (size / np.maximum(high - low, 1e-3))) @ turn.T + at
        a, b, c = world[f[:, 0]], world[f[:, 1]], world[f[:, 2]]
        normal = np.cross(b - a, c - a)
        area = np.linalg.norm(normal, axis=1) / 2
        longest = np.sqrt(np.maximum(((a - b) ** 2).sum(1), np.maximum(((b - c) ** 2).sum(1), ((c - a) ** 2).sum(1))))
        points, areas, ups = [(a + b + c) / 3], [area.copy()], [normal[:, 1] / np.maximum(area * 2, 1e-6)]
        big = longest > 2.5  # large faces: more samples, otherwise a deck is four points
        if big.any():
            n = 24
            rng = np.random.default_rng(1)
            r, s = rng.random((n, big.sum(), 1)), rng.random((n, big.sum(), 1))
            r, s = np.where(r + s > 1, 1 - r, r), np.where(r + s > 1, 1 - s, s)
            more = a[big] + r * (b[big] - a[big]) + s * (c[big] - a[big])
            areas[0][big] /= n + 1
            points.append(more.reshape(-1, 3))
            areas.append(np.tile(areas[0][big], n))
            ups.append(np.tile(ups[0][big], n))
        corners = world  # corners weigh nothing but count for feet
        points.append(corners)
        areas.append(np.zeros(len(corners)))
        ups.append(np.zeros(len(corners)))
        name = base(mesh)
        # Where the model stands, worked out of the shape: an exchanged mesh (swap_mesh) says something else than its neighbours.
        foot = at - ((low + high) / 2 * (size / np.maximum(high - low, 1e-3))) @ turn.T
        key = (name, path.rsplit(".", 1)[0])
        one = next((u for u in units.get(key, ()) if np.abs(u.pivot - foot).max() < 0.6), None)
        if one is None:
            one = Unit(name, path, foot)
            one.turn = turn
            units.setdefault(key, []).append(one)
        one.parts.append((mesh, np.concatenate(points), (np.concatenate(areas), np.concatenate(ups))))
    if unknown:
        print("no shape for", dict(unknown))
    return [u.finish() for list_ in units.values() for u in list_], boxes


def ways():
    """kind, half width, points every stud"""
    out = []
    for line in (CACHE / "ways.txt").read_text(encoding="utf-8").splitlines():
        kind, half, points = line.split(";")
        p = np.array([list(map(float, q.split(","))) for q in points.split()])
        dense = [p[:1]]
        for a, b in zip(p[:-1], p[1:]):
            n = max(1, int(np.linalg.norm(b - a)))
            dense.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
        out.append((kind, float(half), np.concatenate(dense)))
    return out


# Rules ------------------------------------------------------------------------------------------------------------------
# What a family may do. First match counts. `sunk`: share of the upper three quarters that may lie in the ground. `gap`: studs of air
# under a foot. `slope`: steepest ground under it. `way`: may stand on a way. `near`: must have this within so many studs.

def feet_table() -> None:
    """world/Feet.luau: how far the foot of every plant and rock reaches, so that Growth can seat it on the real ground."""
    shapes = pickle.loads((CACHE / "shapes.pkl").read_bytes())
    parts = defaultdict(list)
    for mesh, (v, _) in shapes.items():
        if "_far" not in mesh and not mesh.endswith("_leaves"):
            parts[base(mesh)].append(v)
    for mesh, (v, _) in shapes.items():
        if mesh.endswith("_leaves") and "_far" not in mesh and base(mesh) not in parts:
            parts[base(mesh)].append(v)
    lines = []
    for name in sorted(parts):
        if not re.search(r"^(tree_|bush_|boulder|outcrop|slab_|log$|giant$|reeds|glow_reed|rubble|flower_|water_plant)", name):
            continue
        v = np.concatenate(parts[name])
        whole = np.concatenate([w for m, (w, _) in shapes.items() if base(m) == name and "_far" not in m])
        low = v[:, 1].min()
        foot = v[v[:, 1] < max(low, min(0.0, v[:, 1].max() - 1)) + 1.2]
        body = whole[whole[:, 1] < 7]
        lines.append(f"\t{name} = {{ foot = {np.percentile(np.hypot(foot[:, 0], foot[:, 2]), 92):.1f}, low = {low:.1f}, body = {np.percentile(np.hypot(body[:, 0], body[:, 2]), 97):.1f} }},")
    (ROOT / "world" / "Feet.luau").write_text("--!strict\n-- Written by tools/placement.py feet: reach of the foot, its lowest point, reach of everything below seven studs (scale 1).\n\n"
                                              "local Feet: { [string]: { foot: number, low: number, body: number } } = {\n" + "\n".join(lines) + "\n}\n\nreturn Feet\n", encoding="utf-8", newline="\n")


def rule(pattern, **wanted):
    return re.compile(pattern), dict({"sunk": 0.02, "gap": 0.45, "slope": None, "way": False, "wet": False, "touch": True}, **wanted)


SKIP = re.compile(r"^(water_|cloud|far_|ways|space_|isle_|flume_(straight|end)|rope_bridge|bridge_long$|footbridge|lily_pad|glow_moss|cave|grotto_|spore_ring|lighthouse_lens|gauge_station_wheel|"
                  r"signal_tower_hand|pinwheel_tower_rotor|zip_harness|lift_cage|crown_nest|rock_bridge|fallen_trunk|mycel_shelf|canopy_tree|leaning_giant|shore$|boat$|trap_line|sinter_terrace|ground_|grass_|air_lift$)")
RULES = [
    rule(r"^(cliff_|outcrop|slab_|sea_|rim_rocks|rubble|shore_|boulder|sinter|steam_vent|log$|driftwood|cairn|drystone)", sunk=0.97, gap=0.9, wet=True, rock=True),
    rule(r"^(tree_|giant$|elder_tree|hollow_stump|mycel_giant)", sunk=0.06, gap=0.3, wet=False, tree=True),
    rule(r"^mycel_wall", sunk=0.8, wall=True),
    rule(r"^(bush_|fern|flower_|ring_|mycel_)", sunk=0.35, gap=0.5, plant=True),
    rule(r"^(reeds|glow_reed|water_plant)", sunk=0.35, gap=0.6, wet=True, plant=True, near=("water", 7)),
    rule(r"^landing_field", sunk=0.0, gap=0.5, deck=True, way=True),
    rule(r"^(spore_gate|root_gate)", sunk=0.12, gap=0.9, way=True),  # one walks through them, their back is the rock
    rule(r"^(lookout|gauge_station|zip_mast|lift_mast|observer_hide)", sunk=0.06, gap=0.9, way=True, piles=True),  # built over an edge, on legs
    rule(r"^(landing_deck|lake_platform)", sunk=0.0, gap=0.9, wet=True, deck=True, way=True),
    rule(r"^(kiosk|index_board|pod_house|hill_hut|shelter|market_|signal_tower|gauge_station|stilt_house|lighthouse|pinwheel_tower|lookout|observer_hide|spore_gate|mast$|lift_mast)", sunk=0.03, gap=0.5, slope=0.45, house=True),
    rule(r"^flume_trestle", sunk=0.9, gap=0.7, wet=True, way=True),  # its legs go down into the slope
    rule(r"^(boardwalk|bridge_long_pylon|stilt|dock|net_rack|flume|zip_|lift_)", sunk=0.06, gap=0.6, wet=True, way=True, piles=True),
    rule(r"^steam_launcher", sunk=0.1, gap=0.6, slope=0.6, wet=True),
    rule(r"^(grotto_|weather_kite|pip_bot_)", sunk=1, gap=None),
    rule(r".", sunk=0.05, gap=0.4, slope=0.6, thing=True),
]


def about(name):
    for pattern, wanted in RULES:
        if pattern.search(name):
            return wanted


def check(units, boxes, ground, only=None):
    """(rule, unit, measure, words) for everything that is wrong."""
    found = []
    lines = ways()
    way_points = np.concatenate([p for _, _, p in lines])
    way_half = np.concatenate([np.full(len(p), h) for _, h, p in lines])
    water = np.argwhere(ground.water > 0.3)
    water = water * VOXEL + np.array([-HALF, BOTTOM, -HALF]) + VOXEL / 2
    # what one can stand on besides the ground: cells of half a stud with their highest top
    decks = defaultdict(list)
    for name, path, size, at, turn in boxes:
        if name in ("Walk", "Deck", "Floor", "Solid") and abs(turn[1, 1]) > 0.5 or name == "Deck":
            reach = np.abs(turn) @ size / 2
            decks[int(at[0] // 24), int(at[2] // 24)].append((path, size, at, turn, reach))

    # rocks and islands carry as well: cells of 0.75 studs that they fill
    carrier = re.compile(r"^(cliff_|outcrop|slab_|sea_|rim_rocks|boulder|isle_|rock_bridge|sinter|grotto_|cave|elder_tree|canopy_tree|hollow_stump|mycel_giant|leaning_giant|lighthouse$|shore_ledge|water_steps)")
    rock_cells = defaultdict(set)
    for index, unit in enumerate(units):
        if carrier.search(unit.name):
            for k in map(tuple, np.unique(np.floor(unit.points / 0.75).astype(np.int32), axis=0)):
                rock_cells[k].add(index)

    def on_rock(p, index):
        gap = np.full(len(p), 99.0)
        for n, q in enumerate(p):
            x, y, z = np.floor(q / 0.75).astype(int)
            for down in range(0, 5):
                if any(rock_cells.get((x + dx, y - down, z + dz), frozenset()) - {index} for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                    gap[n] = max(0, down - 1) * 0.75
                    break
        return gap

    def on_deck(p, path):
        """smallest air between the points and a box below them that is not their own"""
        gap = np.full(len(p), 99.0)
        mine = path.rsplit(".", 2)[0]
        cx, cz = int(p[:, 0].mean() // 24), int(p[:, 2].mean() // 24)
        for i in range(cx - 3, cx + 4):
            for k in range(cz - 3, cz + 4):
                for other, size, at, turn, reach in decks.get((i, k), ()):
                    if other.rsplit(".", 1)[0] == path.rsplit(".", 1)[0]:
                        continue
                    if abs(at[0] - p[:, 0].mean()) > reach[0] + 20 or abs(at[2] - p[:, 2].mean()) > reach[2] + 20:
                        continue
                    for down in (0.0, 0.3, 0.6, 1.0):
                        q = np.abs((p - [0, down, 0] - at) @ turn)
                        hit = (q <= size / 2 + 0.1).all(1)
                        gap[hit] = np.minimum(gap[hit], down)
        return gap

    for index, unit in enumerate(units):
        if SKIP.search(unit.name) or (only and only not in unit.name):
            continue
        want = about(unit.name)
        if all(re.search(r"_(head|sock|pulse)(_|$)", m) for m, _, _ in unit.parts) or abs(unit.pivot[[0, 2]]).max() > 325 or unit.pivot[1] < BOTTOM:
            continue  # a moving piece of the model beside it; cliffs of the far wall, outside of what was read
        if unit.name == "steam_launcher" and (ground.wet((unit.pivot - [0, 1, 0])[None])[0] or ground.top(unit.pivot[:1], unit.pivot[2:])[0] < unit.pivot[1] - 4):
            want = dict(want, gap=None, slope=None)  # a vent in the lake on its own rock, or on a floating rock
        p, area, tall = unit.points, unit.area, unit.high[1] - unit.low[1]
        centre = unit.pivot
        where = tuple(round(float(c), 1) for c in centre)

        def bad(what, measure, words):
            found.append((what, unit, float(measure), words, where))

        # sunk
        in_ground = ground.inside(p)
        foot = np.median(ground.top(p[:, 0], p[:, 2])) if False else unit.low[1]
        upper = (p[:, 1] > foot + tall * 0.25) & (area > 0)
        if unit.name == "boardwalk_end":  # lands on the shore
            upper[:] = False
        elif want.get("piles"):  # legs belong into the ground, the rest does not
            upper = (p[:, 1] > centre[1] + 0.4) & (area > 0)
        if want.get("deck"):
            top = (unit.up > 0.7) & (area > 0) & (p[:, 1] > unit.high[1] - 6)
            level = np.median(p[top][:, 1]) if top.any() else unit.high[1]
            top &= np.abs(p[:, 1] - level) < 1.2
            share = area[top][ground.top(p[top][:, 0], p[top][:, 2]) > p[top][:, 1] + 0.05].sum() / max(area[top].sum(), 1e-6)
            if share > 0.002:
                bad("platform under the ground", share, f"{share:.0%} of its top")
        elif upper.any():
            share = area[upper & in_ground].sum() / max(area[upper].sum(), 1e-6)
            if share > want["sunk"]:
                bad("sunk", share, f"{share:.0%} of its upper part in the ground")
        if not any(want.get(k) for k in ("rock", "tree", "plant", "wall", "piles", "deck")) and want["gap"] and not re.match("flume|spore_gate|root_gate", unit.name):
            flat = p[(p[:, 1] < centre[1] + 1) & (p[:, 1] > centre[1] - 1.5)]
            if len(flat):
                over = ground.top(flat[:, 0], flat[:, 2]) - centre[1]
                deep = np.percentile(over[over < 6], 60) if (over < 6).any() else 0
                if deep > 0.7:  # stools and tables half in the lawn
                    bad("sunk", deep, f"stands {deep:.1f} studs too deep")
        # air under the feet: the lowest point in every square stud of its foot
        if want.get("wall"):  # grows out of a wall: some of it must be in something
            some = p[:: max(1, len(p) // 300)]
            touch = (ground.inside(some, 0) | (on_rock(some, index) < 0.1)).mean()
            if touch < 0.04:
                bad("floats", 9, "touches no wall")
        elif want["gap"]:
            feet = p[p[:, 1] < unit.low[1] + (min(1.2, max(0.35, tall * 0.08)) if want.get("rock") or want.get("plant") else 0.35)]
            if want.get("tree"):
                wood = [q for m, q, _ in unit.parts if re.search("wood|stalk|flesh|stem", m)]
                wood = np.concatenate(wood) if wood else p
                feet = wood[wood[:, 1] < wood[:, 1].min() + 1.2]
            cells = {}
            for q in feet:
                key = (int(q[0] // 1), int(q[2] // 1))
                if key not in cells or cells[key][1] > q[1]:
                    cells[key] = q
            feet = np.array(list(cells.values()))
            gaps = np.minimum(np.minimum(ground.below(feet), on_deck(feet, unit.path)), on_rock(feet, index))
            # stones and trunks lie on their lowest point, everything else on all of them
            measure = np.percentile(gaps, 25 if want.get("rock") or want.get("plant") else 50 if want.get("piles") else 90)
            if measure > want["gap"]:
                bad("floats", measure, f"{measure:.1f} studs of air under its foot")
        if want["slope"]:
            r = max(2.0, min(unit.high[0] - unit.low[0], unit.high[2] - unit.low[2]) / 2)
            turns = np.arange(8) * math.pi / 4
            h = ground.top(centre[0] + np.cos(turns) * r, centre[2] + np.sin(turns) * r)
            steep = np.abs(h[:4] - h[4:]).max() / (2 * r)
            if steep > want["slope"] and ground.top(centre[:1], centre[2:])[0] < centre[1] + 3:
                bad("on a slope", steep, f"ground rises {steep:.0%} under it")
        if want.get("near"):
            far = np.sqrt(((water - centre) ** 2).sum(1)).min()
            if far > want["near"][1]:
                bad("wrong place", far, f"{far:.0f} studs from water")
        if not want["wet"]:
            q = centre + [0, 1.0, 0]
            if ground.wet(q[None])[0]:
                bad("in water", 1, "its foot stands in water")
    found += overlaps(units, only) + corridors(units, lines, only) + entrances(units, only) + hollow(units, boxes, only)
    if not only:
        found += zones(units, ground) + reasons(units, way_points, way_half, lines)
    return found


def corridors(units, lines, only=None, margin=1.0, high=8.0):
    """Nothing reaches into a way: its full width plus a strip on both sides, from the ankle up to `high` studs. Everything counts, leaves and roof edges too.
    Gates, bridges and houses at the end of a way may touch its edge but not reach into it."""
    cell, found = 0.5, []
    n = int(2 * HALF / cell)
    near, level = np.full((n, n), 99.0, np.float32), np.zeros((n, n), np.float32)
    for _, half, points in lines:
        reach = int((half + margin + 1) / cell) + 1
        for x, y, z in points:
            i, k = int((x + HALF) / cell), int((z + HALF) / cell)
            i0, i1, k0, k1 = max(0, i - reach), min(n, i + reach + 1), max(0, k - reach), min(n, k + reach + 1)
            if i0 >= i1 or k0 >= k1:
                continue
            a, b = (np.arange(i0, i1) + 0.5) * cell - HALF - x, (np.arange(k0, k1) + 0.5) * cell - HALF - z
            gap = np.sqrt(a[:, None] ** 2 + b[None] ** 2) - half
            mine = gap < near[i0:i1, k0:k1]
            near[i0:i1, k0:k1][mine] = gap[mine]
            level[i0:i1, k0:k1][mine] = y
    for unit in units:
        if re.match(r"cloud|far_|ways|ground_|grass|water|space_|glow_moss|footbridge|bridge_long$|rope_bridge$|weather_kite", unit.name) or ".Steps." in unit.path or only and only not in unit.name:
            continue
        p = unit.points[(np.abs(unit.points[:, [0, 2]]) < HALF - 1).all(1)]
        if not len(p):
            continue
        i, k = ((p[:, 0] + HALF) / cell).astype(int), ((p[:, 2] + HALF) / cell).astype(int)
        gap, up = near[i, k], p[:, 1] - level[i, k]
        if re.match(r"bridge_long_pylon|rope_bridge_end|spore_gate|root_gate|rock_bridge", unit.name):  # one walks through it: how wide is it open?
            q = (p - unit.pivot) @ unit.turn
            inner = q[(q[:, 1] > 1.6) & (q[:, 1] < 6) & (np.abs(q[:, 2]) < 5)]
            need = min((2 * h for _, h, w in lines if min(np.linalg.norm(w[e] - unit.pivot) for e in (0, -1)) < 14), default=6)  # the smallest way that ends here is the one that goes through
            left, right = inner[inner[:, 0] < 0, 0], inner[inner[:, 0] > 0, 0]
            if need and len(left) and len(right) and right.min() - left.max() < need - 0.5:
                wide = right.min() - left.max()
                found.append(("narrow", unit, need - wide, f"open {wide:.1f} studs, its way is {need:.0f} wide", tuple(round(float(c), 1) for c in unit.pivot)))
            continue
        if re.match("boardwalk|lookout", unit.name):
            up = up - 1.4  # the boards themselves, the way ends on them
        elif unit.name.startswith("market_awning"):
            up = up + 1  # hangs over the street on purpose, 7 studs are free
        ends = re.match(r"(pod_house|hill_hut|market_|kiosk|landing_|lake_platform|shelter|gauge|lookout|spore_gate|root_gate|observer|rope_bridge_end|stilt|signal_tower|canopy|rock_bridge|boardwalk|cave|index_board|lighthouse|port_freight)", unit.name)
        strip = 0.0 if ends else margin
        if ends:  # a way may end on its steps or its deck
            last = np.array([w[e] for _, _, w in lines for e in (0, -1)]).reshape(-1, 3)
            last = last[np.linalg.norm(last - unit.pivot, axis=1) < 30]
            if len(last):
                gap = np.where((np.hypot(p[:, None, 0] - last[None, :, 0], p[:, None, 2] - last[None, :, 2]) < 6.5).any(1), 9.0, gap)
        bad = (gap < strip) & (up > 0.6) & (up < (6.0 if unit.name.startswith("canopy_tree") else high))  # the ravine ramp leads under an arch of roots
        if bad.any():
            deep = strip - float(gap[bad].min())
            at = p[bad][gap[bad].argmin()]
            found.append(("on a way", unit, deep, f"{deep:.1f} studs into the free strip, at ({at[0]:.0f}, {at[1]:.0f}, {at[2]:.0f}), {up[bad][gap[bad].argmin()]:.1f} above the way", tuple(round(float(c), 1) for c in unit.pivot)))
    return found


def zones(units, ground):
    """Places that stay free: the air over a landing field, the spawn, the starts of launchers, slides, zip lines and lifts, stops, prompts."""
    path, found = CACHE / "marks.txt", []
    radius = {"LandingPad": 9.5, "spawn": 6, "Launcher": 2.5, "Slide": 1.5, "Zipline": 1.5, "BubbleLift": 2, "TramStop": 2}
    own = {
        "LandingPad": "landing_|lake_platform|rocket|port_tap|air_lift|ways|grass|boardwalk", "Launcher": "steam_launcher|boardwalk|lighthouse|isle|cliff|lookout",
        "Slide": "flume|canopy|elder|gauge|lookout|isle|cliff", "Zipline": "zip|lookout|lighthouse|gauge|canopy|elder|isle|stilt", "BubbleLift": "lift|cliff|canopy|cave|grotto|isle",
        "TramStop": "ways|bridge", "spawn": "ways|ground",
    }
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else ():
        tag, name, at = line.rsplit(";", 2)
        if tag not in radius:
            continue
        x, y, z = map(float, at.split(","))
        for unit in units:
            if re.match(own[tag], unit.name) or NATURE.search(unit.name) and tag != "LandingPad" or re.match("cloud|far_|grass|ground_|water|glow_moss", unit.name):
                continue
            if unit.low[0] > x + 14 or unit.high[0] < x - 14 or unit.low[2] > z + 14 or unit.high[2] < z - 14:
                continue
            p = unit.points
            tall = 60 if tag == "LandingPad" else 6
            inside = (np.hypot(p[:, 0] - x, p[:, 2] - z) < radius[tag]) & (p[:, 1] > y + 0.8) & (p[:, 1] < y + tall)
            if inside.any():
                found.append(("free zone", unit, float(inside.sum()), f"stands in the free zone of {tag} {name}", tuple(round(float(c), 1) for c in unit.pivot)))
    return found


def reasons(units, way_points, way_half, lines):
    """Why it stands there, as far as it can be measured: lamps at ways or buildings, signposts at crossings, crates at people, fungi at wood or rock."""
    found = []
    built = re.compile(r"^(pod_house|hill_hut|kiosk|market_|shelter|landing_|lake_platform|stilt|lighthouse|port_|signal_tower|tower_power|boat_repair|gauge|cave_kit|rope_workshop|observer|lookout|isle_|boardwalk|pond_lab|core_drill|kite_winch|rest_tarp|snorri|canopy_|index_board|cook_place)")
    shade = re.compile(r"^(tree_|giant|elder|canopy|log|fallen|hollow|leaning|cliff|outcrop|slab|boulder|cave|grotto|isle_|mycel_|spore_|rim|crown|shore|mycel_giant)")
    houses = np.array([u.pivot for u in units if built.search(u.name)])
    woods = np.concatenate([u.points[::40] for u in units if shade.search(u.name) and not u.name.startswith("mycel_cluster")])
    for unit in units:
        at = unit.pivot
        where = tuple(round(float(c), 1) for c in at)
        flat = np.hypot(way_points[:, 0] - at[0], way_points[:, 2] - at[2]) - way_half
        if re.match("lamp(_|$)|field_lamp", unit.name) and flat.min() > 7 and np.sqrt(((houses - at) ** 2).sum(1)).min() > 16:
            found.append(("no reason", unit, float(flat.min()), f"lamp {flat.min():.0f} studs from a way and from any building", where))
        if unit.name.startswith("signpost"):
            near = sum(1 for _, h, p in lines if (np.hypot(p[:, 0] - at[0], p[:, 2] - at[2]) - h).min() < 9)
            if near < 2:
                found.append(("no reason", unit, near, f"signpost, only {near} way near it", where))
        if re.match("crate|fuel_drum|cable_reel|folding_chair|solar_panel", unit.name) and ".QuestItems" not in unit.path and np.sqrt(((houses - at) ** 2).sum(1)).min() > 20:
            found.append(("no reason", unit, 20, "stands alone, no camp or house within 20 studs", where))
        if re.match("mycel_cluster|ring_", unit.name) and ".Caves." not in unit.path:
            far = np.sqrt(((woods - at) ** 2).sum(1)).min()
            if far > 14:
                found.append(("no reason", unit, far, f"fungi {far:.0f} studs from wood or rock", where))
    return found


def count(units, view=70):
    """How often a model stands on the map and how many of it stand within `view` studs of each other. Rows: name, number, most near each other, built thing?"""
    groups, rows = defaultdict(list), []
    for unit in units:
        if not re.match(r"cloud|far_|ways|ground_|grass|water|space_|cave|grotto_|glow_moss|flume|bridge_|rope_bridge|boardwalk|footbridge|zip_|lift_|isle_|sinter|shore|canopy|signal_tower_hand|lighthouse_lens", unit.name) and not (len(unit.parts) and all(re.search("_(head|sock|pulse|wheel)", m) for m, _, _ in unit.parts)):
            groups[unit.name].append(unit.pivot)
    nature = re.compile(NATURE.pattern + r"|^(tree_|giant|elder|hollow|leaning|cliff|outcrop|slab|boulder|rubble|log|rim_|sea_|driftwood|steam_vent|crown|fallen|reeds|lily|water_)")
    for name, at in groups.items():
        at = np.array(at)
        near = max(int((np.sqrt(((at - a) ** 2).sum(1)) < view).sum()) for a in at)
        rows.append((name, len(at), near, not nature.search(name)))
    return sorted(rows, key=lambda r: (-r[3], -r[1], r[0]))


CULL = BOX + """
local gone, site = 0, workspace.World.%s
local list = game:GetService("HttpService"):JSONDecode([==[LIST]==])
local all = {}
for _, part in site:GetDescendants() do
	if part:IsA("MeshPart") then
		local p = part:GetPivot().Position
		local key = math.floor(p.X) .. " " .. math.floor(p.Z)
		all[key] = all[key] or {}
		table.insert(all[key], part)
	end
end
for _, one in list do
	local found = false
	for dx = -1, 1 do for dz = -1, 1 do
		for _, part in all[math.floor(one.x) + dx .. " " .. math.floor(one.z) + dz] or {} do
			local p = part:GetPivot().Position
			if part.Parent and (p - Vector3.new(one.x, one.y, one.z)).Magnitude < 0.7 and (string.find(part:GetAttribute("Mesh") or part.Name, one.name, 1, true) == 1 or part.Parent.Name == one.name) then
				part:Destroy()
				found = true
			end
		end
	end end
	if found then gone += 1 end
end
return gone
""" % SITE


def cull() -> None:
    """Takes away what grows or lies in a wrong place by chance and breaks a rule. Nothing built, nothing of the plan."""
    from sync import Studio

    rows = []
    for line in (CACHE / "found.txt").read_text(encoding="utf-8").splitlines():
        what, name, where, _, path = line.split(" | ")
        if re.match(r"Growth\.|Stir\.Answers", path) or re.match("mycel_cluster|ring_", name):
            x, y, z = map(float, where.strip("()").split(","))
            rows.append({"name": name, "x": x, "y": y, "z": z})
    studio = Studio()
    try:
        print("culled", studio.run(CULL.replace("LIST", json.dumps(rows))), "of", len(rows))
    finally:
        studio.close()


NATURE = re.compile(r"^(bush_|fern|flower_|glow_moss|reeds|glow_reed|water_plant|grotto_|cave|mycel_|ring_|ground_|grass_)")


def overlaps(units, only=None):
    """Two models in the same place: share of the half-stud cells of the smaller one that the other one fills as well."""
    found, cells = [], defaultdict(list)
    sizes = []
    for index, unit in enumerate(units):
        if re.search(r"^(water_|cloud|far_|ways|glow_moss|space_|ground_|grass_|shore$)", unit.name):
            sizes.append(0)
            continue
        solid = np.concatenate([q for m, q, _ in unit.parts if not re.search("leaves|water|glow", m)] or [unit.points[:0]])
        key = np.unique(np.floor(solid / 0.75).astype(np.int32), axis=0)
        sizes.append(len(key))
        for k in map(tuple, key):
            cells[k].append(index)
    pairs = Counter()
    for list_ in cells.values():
        if len(list_) > 1:
            for i, a in enumerate(list_):
                for b in list_[i + 1:]:
                    pairs[a, b] += 1
    rocks = re.compile(r"^(cliff_|outcrop|slab_|sea_stack|rim_rocks|rubble|shore_|boulder|sinter|isle_|log$|driftwood|drystone|rock_bridge)")
    kits = re.compile(r"^(flume|rope_bridge|bridge_long|boardwalk|canopy_tree|zip|lift|pip_bot|signpost|stilt|fallen)")
    for (a, b), count in pairs.items():
        ua, ub = units[a], units[b]
        small, big = (ua, ub) if sizes[a] <= sizes[b] else (ub, ua)
        if only and only not in small.name and only not in big.name:
            continue
        if rocks.search(ua.name) and rocks.search(ub.name):
            continue  # rocks lie in heaps
        if kits.search(ua.name) and kits.search(ub.name):
            continue  # pieces that belong together
        share = count / max(1, min(sizes[a], sizes[b]))
        if re.search("_(sock|pulse|wheel)$", small.name):
            continue
        names = {ua.name, ub.name}
        if any(n.startswith("signal_tower_hand") for n in names) or any(re.match("isle_|cave_|elder_tree|rock_bridge|grotto_wall", n) for n in names) and share < 0.7:
            continue  # clock hands on their clock; what stands on or grows out of a rock reaches into it
        if any(re.match("lighthouse$|lake_platform", n) for n in names) and any(re.match("boardwalk|zip_end", n) for n in names):
            continue  # the walk is fixed to the rock and to the platform. No launcher here: a wider one stood in the boards and nobody was told
        if re.match("boulder|rubble", small.name) and re.match("bridge_long_pylon|lighthouse|boardwalk", big.name):
            continue  # stones around the foot
        limit = 0.3 if NATURE.search(small.name) or NATURE.search(big.name) else 0.1
        if rocks.search(ua.name) or rocks.search(ub.name):
            limit = max(limit, 0.16)
        if share > limit:
            words, guilty = f"{share:.0%} of it inside {big.name}", small
            if "Growth." in big.path and "Growth." not in small.path:  # the rock that grew there by chance has to go, not what was built
                words, guilty = f"{share:.0%} of {small.name} inside it", big
            found.append(("in one another", guilty, share, words, tuple(round(float(c), 1) for c in guilty.pivot)))
    return found


def report(found) -> str:
    groups = defaultdict(list)
    for what, unit, measure, words, where in found:
        groups[what].append((measure, unit, words, where))
    lines = []
    for what in sorted(groups, key=lambda k: -len(groups[k])):
        names = Counter(u.name for _, u, _, _ in groups[what])
        lines.append(f"{what}: {len(groups[what])}   " + ", ".join(f"{n} {c}" for n, c in names.most_common(12)))
    return "\n".join(lines)


def draw(path: str, x1: int, z1: int, x2: int, z2: int, scale: int = 3, found=()) -> None:
    """Map from above: heights with lines every 5 studs, water, ways, everything that stands there; findings in red."""
    from PIL import Image, ImageDraw

    ground = Ground()
    gx, gz = np.meshgrid(np.arange(x1, x2, 1 / scale), np.arange(z1, z2, 1 / scale), indexing="ij")
    h = ground.top(gx.ravel(), gz.ravel()).reshape(gx.shape)
    dx, dz = np.gradient(h, 1 / scale)
    light = np.clip(0.75 - 0.35 * dx - 0.35 * dz, 0.25, 1.2)
    steep = np.clip(np.hypot(dx, dz), 0, 1.2) / 1.2
    colour = np.stack([120 + 40 * steep, 165 - 40 * steep, 110 + 30 * steep], 2) * light[..., None]
    level = ground.water.copy()
    top = np.where(level.max(1) > 0.3, BOTTOM + VOXEL * (level.shape[1] - np.argmax(level[:, ::-1] > 0.3, 1)), -999)
    i, k = ((gx + HALF) // VOXEL).astype(int).clip(0, 179), ((gz + HALF) // VOXEL).astype(int).clip(0, 179)
    colour[top[i, k] > h + 0.5] = (70, 130, 170)
    line = np.floor(h / 5)
    edge = (line != np.roll(line, 1, 0)) | (line != np.roll(line, 1, 1))
    colour[edge] *= 0.72
    picture = Image.fromarray(np.clip(colour, 0, 255).astype(np.uint8).transpose(1, 0, 2))
    pen = ImageDraw.Draw(picture)

    def at(x, z):
        return (x - x1) * scale, (z - z1) * scale

    for _, half, p in ways():
        for q in p:
            a, b = at(q[0], q[2])
            pen.ellipse([a - half * scale, b - half * scale, a + half * scale, b + half * scale], fill=(196, 170, 120))
    for x in range(x1 - x1 % 20, x2, 20):
        pen.text(at(x, z1 + 1), str(x), fill=(255, 255, 255))
    for z in range(z1 - z1 % 20, z2, 20):
        pen.text(at(x1 + 1, z), str(z), fill=(255, 255, 255))
    wrong = {id(f[1]) for f in found}
    for unit in load()[0]:
        if re.search("^(water|cloud|far|ways|shore$|ground|grass)", unit.name) or unit.high[0] < x1 or unit.low[0] > x2 or unit.high[2] < z1 or unit.low[2] > z2:
            continue
        nature = NATURE.search(unit.name) or re.search("^(tree|boulder|cliff|outcrop|slab|rubble|giant)", unit.name)
        a, b = at(unit.low[0], unit.low[2]), at(unit.high[0], unit.high[2])
        pen.rectangle([*a, *b], outline=(220, 40, 40) if id(unit) in wrong else (40, 90, 50) if nature else (20, 20, 30))
        if not nature:
            pen.text((a[0] + 1, a[1] + 1), unit.name, fill=(0, 0, 0))
    picture.save(path)


def way_gap(x, z) -> float:
    """Studs from a point to the edge of the nearest way."""
    best = 99.0
    for _, half, p in ways():
        q = np.asarray(p, float)
        best = min(best, float(np.hypot(q[:, 0] - x, q[:, 2] - z).min()) - half)
    return best


def flats(x0, z0, radius, r, more=3.0) -> None:
    """Level free places near a point: flattest circles of radius r that keep `more` studs to ways, water and things."""
    ground = Ground()
    units = [u for u in load()[0] if not re.search("^(cloud|far|ways|grass|ground)", u.name)]
    boxes = np.array([[u.low[0], u.low[2], u.high[0], u.high[2], u.low[1], u.high[1]] for u in units]).reshape(-1, 6)
    plant = np.array([bool(NATURE.search(u.name)) for u in units])
    found = []
    ring = [(0, 0)] + [(math.cos(a) * f, math.sin(a) * f) for f in (r * 0.5, r) for a in np.arange(0, 6.28, 0.52)]
    for x in np.arange(x0 - radius, x0 + radius + 1, 3):
        for z in np.arange(z0 - radius, z0 + radius + 1, 3):
            if math.hypot(x - x0, z - z0) > radius:
                continue
            px, pz = np.array([x + a for a, _ in ring]), np.array([z + b for _, b in ring])
            h = ground.top(px, pz)
            gap = way_gap(x, z)
            if h.max() - h.min() > 8 or gap < r + more:
                continue
            near = (boxes[:, 0] < x + r) & (boxes[:, 2] > x - r) & (boxes[:, 1] < z + r) & (boxes[:, 3] > z - r) & (boxes[:, 5] > h.min() - 1) & (boxes[:, 4] < h.max() + 12)
            hard = sorted({units[i].name for i in np.nonzero(near & ~plant)[0]})
            found.append((h.max() - h.min() + 2 * len(hard), x, z, h.min(), h.max(), gap, hard, int((near & plant).sum())))
    for one in sorted(found, key=lambda o: o[0])[:14]:
        print("x %5.0f z %5.0f  low %5.1f high %5.1f  way %4.1f  plants %d  %s" % (*one[1:6], one[7], ",".join(one[6])))


# Ways in and out: anchors of world/anchors/*.json at which one steps up to a thing or leaves it. Nothing may stand there, no fence, no plant.
DOORS = ("approach", "exit", "land", "stand")
# Small or soft things one may walk through. Everything else of a player's size needs boxes of its own (`colliders` in world/anchors).
THIN = re.compile(r"^(bush_|fern|flower_|reeds|glow_|grass_|ground_|water|cloud|far_|ring_|shore|space_|weather_kite|zip_harness|cave|grotto_|mycel_cluster|laundry|trap_line|lily|sinter_patch|ways)|(_sock|_wheel|_rotor|_hand|_lens|_pulse|_head)$")
ANCHORS = {name: one.get("anchors", {}) for file in sorted((ROOT / "world" / "anchors").glob("*.json"))
           for name, one in json.loads(file.read_text(encoding="utf-8")).items() if isinstance(one, dict)}

SOLID = {name: len(one.get("colliders", [])) for file in sorted((ROOT / "world" / "anchors").glob("*.json"))
         for name, one in json.loads(file.read_text(encoding="utf-8")).items() if isinstance(one, dict)}


def door_space(unit, beyond=6.0, half=2.5, high=7.0, step=0.5):
    """Points of the free air a player needs: from the middle of the thing through every door and `beyond` studs further, 5 wide, 7 high."""
    out = {}
    for name in DOORS:
        one = ANCHORS.get(unit.name, {}).get(name)
        if not one:
            continue
        at = np.array(one["at"], float)
        ahead = at * [1, 0, 1]
        length = np.linalg.norm(ahead)
        if length < 0.5:
            continue
        ahead /= length
        side = np.array([-ahead[2], 0, ahead[0]])
        a, s, y = np.meshgrid(np.arange(0, length + beyond, step), np.arange(-half, half + 0.1, step), np.arange(1.0, high, step))  # from the knee up: steps and sills are no wall
        local = a.ravel()[:, None] * ahead + s.ravel()[:, None] * side + np.array([0, 1, 0]) * (at[1] + y.ravel())[:, None]
        out[name] = local @ unit.turn.T + unit.pivot
    return out


def hollow(units, boxes, only=None):
    """Large things without anything solid in them: one walks straight through. Counts the real boxes and solid meshes in the place, not the plan."""
    found, near = [], defaultdict(list)
    for _, path, size, at, turn in boxes:
        reach = np.abs(turn) @ size / 2
        near[int(at[0] // 24), int(at[2] // 24)].append((at - reach, at + reach))
    for unit in units:
        tall, wide = unit.high[1] - unit.low[1], min(unit.high[0] - unit.low[0], unit.high[2] - unit.low[2])
        if THIN.search(unit.name) or tall < 3 or wide < 2 or only and only not in unit.name:
            continue
        i, k = int(unit.pivot[0] // 24), int(unit.pivot[2] // 24)
        low, high = unit.low + [0, 0.5, 0], unit.high
        if not any((a < high).all() and (b > low).all() for x in range(i - 2, i + 3) for z in range(k - 2, k + 3) for a, b in near.get((x, z), ())):
            found.append(("no collision", unit, tall, f"{wide:.0f} wide and {tall:.0f} tall, nothing solid in it", tuple(round(float(c), 1) for c in unit.pivot)))
    return found


def entrances(units, only=None):
    found, taken = [], None
    for unit in units:
        if only and only not in unit.name:
            continue
        spaces = door_space(unit)
        if not spaces:
            continue
        taken = taken or Taken(units, soft=True)
        for door, points in spaces.items():
            inside = Counter()
            for cell in cells_of(points):
                for who in taken.cells.get(cell, ()):
                    inside[who] += 1
            for who, n in inside.most_common():
                name, at, _ = taken.names[who]
                if (name, at) != (unit.name, tuple(round(float(c), 1) for c in unit.pivot)) and n > 2:
                    found.append(("door blocked", unit, n, f"{door}: {name} at {at} stands in it ({n} cells)", tuple(round(float(c), 1) for c in unit.pivot)))
    return found


# Before placing ---------------------------------------------------------------------------------------------------------
# Studs of free air a thing needs above its foot while it is used: one is thrown or lifted out of it, or steps onto it.
AIR = [(re.compile(pattern), studs) for pattern, studs in ((r"^(steam_launcher|air_lift)", 14), (r"^(zip_mast|zip_end|flume_start|flume_end|landing_)", 9), (r"^(bench|stool|boardwalk|rope_bridge|stairs|ladder)", 6))]
CELL = 0.5
AIRY = re.compile(r"^(water_|cloud|far_|ways|glow_moss|space_|ground_|grass_|shore$)")
SOFT = re.compile("leaves|water|glow|far")


def cells_of(points, size=CELL):
    return set(map(tuple, np.unique(np.floor(points / size).astype(np.int32), axis=0)))


def stand_in(name, shapes, at, yaw, turn=None, scale=(1.0, 1.0, 1.0)):
    """The model as a Unit at a place it does not stand on yet."""
    a = math.radians(yaw)
    turn = turn if turn is not None else np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    unit = Unit(name, "fit." + name, np.asarray(at, float))
    unit.turn = turn
    for mesh, (v, f) in shapes.items():
        if base(mesh) != name or mesh.endswith("_far"):
            continue
        world = (v * np.asarray(scale)) @ turn.T + unit.pivot
        a_, b_, c_ = world[f[:, 0]], world[f[:, 1]], world[f[:, 2]]
        longest = max(float(np.linalg.norm(a_ - b_, axis=1).max()), float(np.linalg.norm(b_ - c_, axis=1).max()), float(np.linalg.norm(c_ - a_, axis=1).max()))
        n = max(2, min(40, int(longest / CELL) + 1))  # a grid on every face, no holes between the samples
        r, s = np.meshgrid(np.arange(n + 1) / n, np.arange(n + 1) / n)
        keep = (r + s) <= 1.0001
        grid = [a_ + r_ * (b_ - a_) + s_ * (c_ - a_) for r_, s_ in zip(r[keep], s[keep])]
        points = np.concatenate([world, *grid])
        unit.parts.append((mesh, points, (np.zeros(len(points)), np.zeros(len(points)))))
    if not unit.parts:
        raise SystemExit(f"no shape for {name}: python tools/placement.py stock DIR")
    return unit.finish()


class Taken:
    """All half-stud cells that are filled already, and by what."""

    def __init__(self, units, soft=False):
        self.names, self.cells, self.soft = [], defaultdict(set), soft  # soft: leaves count as well
        for unit in units:
            self.add(unit)

    def add(self, unit):
        if AIRY.search(unit.name):
            return
        solid = [q for m, q, _ in unit.parts if not SOFT.search(m) or self.soft and "leaves" in m]
        if solid:
            self.names.append((unit.name, tuple(round(float(c), 1) for c in unit.pivot), bool(NATURE.search(unit.name))))
            for cell in cells_of(np.concatenate(solid)):
                self.cells[cell].add(len(self.names) - 1)

    def hits(self, unit, gap=1):
        """(what, model, cells): cuts into it, stands closer than `gap` cells, or is in the air that is needed above."""
        own = cells_of(np.concatenate([q for m, q, _ in unit.parts if not SOFT.search(m)] or [unit.points]))
        cut, near, air = Counter(), Counter(), Counter()
        for x, y, z in own:
            for who in self.cells.get((x, y, z), ()):
                cut[who] += 1
            for dx, dz in ((gap, 0), (-gap, 0), (0, gap), (0, -gap)):
                for who in self.cells.get((x + dx, y, z + dz), ()):
                    near[who] += 1
        need = next((studs for pattern, studs in AIR if pattern.search(unit.name)), 0)
        if need:
            radius, middle = 2.5, unit.pivot  # where a player stands
            foot = int(unit.pivot[1] // CELL) + 4
            for dx in np.arange(-radius, radius + 0.1, CELL):
                for dz in np.arange(-radius, radius + 0.1, CELL):
                    if math.hypot(dx, dz) <= radius:
                        x, z = int((middle[0] + dx) // CELL), int((middle[2] + dz) // CELL)
                        for y in range(foot, foot + int(need / CELL)):
                            for who in self.cells.get((x, y, z), ()):
                                air[who] += 1
        out = [("cuts into", *self.names[w][:2], n) for w, n in cut.most_common() if not self.names[w][2] or n > 12]
        out += [("touches", *self.names[w][:2], n) for w, n in near.most_common() if w not in cut and not self.names[w][2]]
        for door, points in door_space(unit).items():
            inside = Counter(who for cell in cells_of(points) for who in self.cells.get(cell, ()))
            out += [(f"its {door} is blocked by", *self.names[w][:2], n) for w, n in inside.most_common() if n > 2]
        return out + [("blocks the air over it", *self.names[w][:2], n) for w, n in air.most_common() if w not in cut]


def fits(unit, taken, ground=None, lines=None):
    """Everything that speaks against this place, in words."""
    words = [f"{what} {name} at {at} ({n} cells)" for what, name, at, n in taken.hits(unit)]
    if lines is not None and not about(unit.name).get("way"):
        words += ["on a way: " + w for _, _, _, w, _ in corridors([unit], lines)]
    if not THIN.search(unit.name) and not NATURE.search(unit.name) and (unit.high - unit.low).min() > 2 and unit.name in ANCHORS and not SOLID.get(unit.name):
        words.append("has no colliders in world/anchors, one would walk through it")
    elif unit.name not in ANCHORS and about(unit.name).get("house"):
        words.append("is not in world/anchors, so it has neither colliders nor doors")
    if ground is not None:
        foot = unit.points[unit.points[:, 1] < unit.low[1] + 1.2]
        h = ground.top(foot[:, 0], foot[:, 2])
        if not about(unit.name).get("piles") and not about(unit.name).get("wet") and h.max() - h.min() > 2.5:
            words.append(f"ground under it rises by {h.max() - h.min():.1f}")
    return words


def fit(arguments) -> int:
    near = float(arguments[arguments.index("--near") + 1]) if "--near" in arguments else 0
    if near:
        del arguments[arguments.index("--near"):arguments.index("--near") + 2]
    shapes, ground, lines = pickle.loads((CACHE / "shapes.pkl").read_bytes()), Ground(), ways()
    if arguments[0].endswith(".json"):
        rows = json.loads(Path(arguments[0]).read_text(encoding="utf-8"))
    else:
        x, z, yaw, *y = map(float, arguments[1:])
        rows = [dict({"model": arguments[0], "x": x, "z": z, "yaw": yaw}, **({"y": y[0]} if y else {}))]
    units = load()[0]
    return judge(rows, units, shapes, ground, lines, near)


def judge(rows, units, shapes, ground, lines, near=0) -> int:
    mine = {(r["model"], round(r["x"]), round(r["z"])) for r in rows}  # what stands there already from this very list does not count
    taken, wrong = Taken([u for u in units if (u.name, round(float(u.pivot[0])), round(float(u.pivot[2]))) not in mine]), 0

    def put(row, x, z):
        y = row["y"] if "y" in row else float(ground.top(np.array([x]), np.array([z]))[0])
        scale = np.array([row.get("wide", 1), 1, row.get("stretch", 1)]) * row.get("scale", 1)
        return stand_in(row["model"], shapes, (x, y, z), row.get("yaw", 0), scale=scale)

    for row in rows:
        unit = put(row, row["x"], row["z"])
        against = fits(unit, taken, ground, lines)
        print(f"{'NO ' if against else 'ok '} {row['model']} at {row['x']:.1f}, {row['z']:.1f}" + "".join("\n      " + w for w in against[:6]))
        wrong += bool(against)
        if against and near:
            spots = sorted((math.hypot(a, b), a, b) for a in np.arange(-near, near + 1, 2) for b in np.arange(-near, near + 1, 2) if 0 < math.hypot(a, b) <= near)
            free = []
            for far, a, b in spots:
                if not fits(put(row, row["x"] + a, row["z"] + b), taken, ground, lines):
                    free.append(f"{row['x'] + a:.0f}, {row['z'] + b:.0f} ({far:.0f} away)")
                    if len(free) == 3:
                        break
            print("      free: " + ("; ".join(free) or f"nothing within {near:.0f} studs"))
        taken.add(unit)
    return wrong


def main() -> None:
    command = sys.argv[1]
    if command == "fit":
        raise SystemExit(1 if fit(sys.argv[2:]) else 0)
    if command == "at":  # at x z r: how the ground lies there
        ground, (x, z, r) = Ground(), map(float, sys.argv[2:5])
        h = [ground.top(np.array([x + math.cos(a) * r]), np.array([z + math.sin(a) * r]))[0] for a in np.arange(0, 6.28, 0.785)]
        return print("middle %.1f  E,SE,S,SW,W,NW,N,NE %s  way %.1f" % (ground.top(np.array([x]), np.array([z]))[0], " ".join("%.1f" % v for v in h), way_gap(x, z)))
    if command == "flats":  # flats x z search_radius free_radius
        return flats(*map(float, sys.argv[2:]))
    if command == "map":  # map FILE x1 z1 x2 z2 [scale]
        return draw(sys.argv[2], *map(int, sys.argv[3:]))
    if command == "export":
        return export()
    if command == "feet":
        return feet_table()
    if command == "stock":
        names = sys.argv[2:]
        cut = names.index("--new") if "--new" in names else len(names)
        return stock(names[:cut], names[cut + 1:])
    if command == "cull":
        return cull()
    units, boxes = load()
    if command == "count":
        rows = count(units)
        for name, number, near, built in rows:
            if built or "--all" in sys.argv:
                print(f"{name:28} {number:4} {near:4}{'  <- too many' if built and near > 2 else ''}")
        return None
    if command == "check":
        only = next((a for a in sys.argv[2:] if not a.startswith("--")), None)
        found = check(units, boxes, Ground(), only)
        print(len(units), "models,", len(found), "findings")
        print(report(found))
        with open(CACHE / "found.txt", "w", encoding="utf-8") as file:
            for what, unit, measure, words, where in sorted(found, key=lambda f: (f[0], f[1].name, -f[2])):
                file.write(f"{what} | {unit.name} | {where} | {words} | {unit.path}\n")


if __name__ == "__main__":
    main()
