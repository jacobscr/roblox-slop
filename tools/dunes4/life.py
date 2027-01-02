"""Pink Dunes: rounds of the eight robots. Every leg is searched on the real ground in Studio (steps, walls, things in the way),
preferring the ways, and written as a folder tagged TownRoute (Config/Townsfolk).

  python tools/dunes4/life.py            # lay all routes
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parent.parent))
import relief  # noqa: E402
from sync import Studio  # noqa: E402

# id: height to look for the first ground, stops (x, z, act:seconds, x and z of what it looks at); there and back again
ROUTES = {
    "margin": (20, [(14, 52, "load:9", 12, 44), (-2, 58, "chat:5", -4, 46), (-14, 80, "look:9", -30, 74), (20, 66, "wave:5", 12, 44)]),
    "siphon": (9, [(-4, 52, "water:9", -4, 46), (-34, 46, "look:5", -44, 8), (-32, 22, "scan:8", -18, 24), (-12, 12, "water:10", 0, 12)]),
    "grommet": (30, [(-54, 38, "repair:10", -61, 42), (-44, 16, "repair:10", -44, 8), (-36, 30, "look:5", -18, 24), (-40, 50, "scan:7", -61, 42)]),
    "gimbal": (110, [(-112, -146, "scan:12", -112, -153), (-116, -134, "look:8", -60, -40), (-124, -130, "scan:7", -150, -60), (-142, -108, "scan:9", -200, -40)]),
    "payload": (75, [(-150, -88, "load:9", -156, -79), (-146, -72, "repair:7", -147, -66), (-128, -56, "look:7", -60, 40), (-104, -36, "load:6", -58, -23)]),
    "caliper": (2, [(114, -34, "scan:12", 121, -34), (111, -14, "look:5", 138, 20), (128, 14, "scan:8", 139, 30), (128, 62, "scan:9", 120, 100)]),
    "hopper": (-10, [(22, 156, "load:10", 8, 166), (40, 150, "look:6", 40, 120), (40, 128, "load:8", 52, 122), (20, 150, "scan:6", 32, 162)]),
    "flange": (-10, [(112, 166, "repair:10", 108, 174), (112, 156, "look:6", 146, 162), (98, 140, "scan:9", 124, 102), (72, 144, "repair:7", 66, 138)]),
}
CODE = r"""
local ROUTES = game.HttpService:JSONDecode([==[%s]==])
local WAY = game.HttpService:JSONDecode([==[%s]==])
local HALF = %d
local world = workspace.World.pompom_dunes
local O = Vector3.new(3000, 0, 0)
local params = RaycastParams.new()
params.FilterType, params.IgnoreWater, params.RespectCanCollide = Enum.RaycastFilterType.Include, false, true
params.FilterDescendantsInstances = { workspace.Terrain, world }
local inside = OverlapParams.new()
inside.FilterType, inside.RespectCanCollide = Enum.RaycastFilterType.Include, true
inside.FilterDescendantsInstances = { world }
local function ground(x, z, from, reach)
	local hit = workspace:Raycast(O + Vector3.new(x, from, z), Vector3.new(0, -reach, 0), params)
	if hit == nil or hit.Material == Enum.Material.Water or hit.Material == Enum.Material.CrackedLava then return nil end
	if hit.Instance.Name == "Run" then return nil end
	return hit.Position.Y
end
local function free(x, y, z)
	return #workspace:GetPartBoundsInBox(CFrame.new(O + Vector3.new(x, y + 3.9, z)), Vector3.new(3.4, 4.6, 3.4), inside) == 0
end
local function cost(x, z)
	local row = WAY[math.floor((x + HALF) / 4) + 1]
	return if row and string.sub(row, math.floor((z + HALF) / 4) + 1, math.floor((z + HALF) / 4) + 1) == "w" then 1 else 1.9
end
local STEP = 2
local function search(ax, ay, az, bx, bz)
	local open = { { ax, ay, az, 0, nil, 0 } }
	local best = { [ax * 1000 + az] = 0 }
	local looked = 0
	while #open > 0 do
		local at = 1
		for i = 2, #open do if open[i][6] < open[at][6] then at = i end end
		local node = open[at] open[at] = open[#open] open[#open] = nil
		looked += 1
		if looked %% 300 == 0 then task.wait() end
		if looked > 9000 then return nil end
		if math.abs(node[1] - bx) + math.abs(node[3] - bz) < STEP then
			local list = {}
			while node do table.insert(list, 1, Vector3.new(node[1], node[2], node[3])) node = node[5] end
			return list
		end
		for dx = -1, 1 do for dz = -1, 1 do
			if dx == 0 and dz == 0 then continue end
			local x, z = node[1] + dx * STEP, node[3] + dz * STEP
			local long = STEP * math.sqrt(dx * dx + dz * dz)
			local key = x * 1000 + z
			local way = node[4] + long * cost(x, z)
			if best[key] and best[key] <= way + 0.01 then continue end
			local y = ground(x, z, node[2] + 3.4, 7)
			if y == nil or math.abs(y - node[2]) > long * 0.75 or not free(x, y, z) then continue end
			best[key] = way
			table.insert(open, { x, y, z, way, node, way + math.sqrt((x - bx) ^ 2 + (z - bz) ^ 2) })
		end end
	end
	return nil
end
local function near(x, z, from) -- the free place next to a wish
	for r = 0, 5 do
		for dx = -r, r do for dz = -r, r do
			if math.max(math.abs(dx), math.abs(dz)) ~= r then continue end
			local a, b = math.round(x / 2 + dx) * 2, math.round(z / 2 + dz) * 2
			local y = ground(a, b, from, 60)
			if y and free(a, y, b) then return a, y, b end
		end end
	end
	return nil
end
local old = world:FindFirstChild("Walkers") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Walkers"
local out = {}
for id, route in ROUTES do
	local from, stops = route[1], route[2]
	local places = {}
	for index, stop in stops do
		local x, y, z = near(stop[1], stop[2], if index == 1 then from else places[index - 1].Y + 9)
		if not x then table.insert(out, id .. ": no place at stop " .. index) break end
		if from < 3 and index > 1 then x, y, z = near(stop[1], stop[2], 2) end -- under the bridge
		table.insert(places, Vector3.new(x, y, z))
	end
	if #places < #stops then continue end
	local legs, lost = {}, nil
	for index = 2, #places do
		local a, b = places[index - 1], places[index]
		legs[index - 1] = search(a.X, a.Y, a.Z, b.X, b.Z)
		if not legs[index - 1] then lost = index break end
	end
	if lost then table.insert(out, id .. ": no way to stop " .. lost) continue end
	local points, acts, long = {}, {}, 0
	local function add(place, act)
		if #points > 0 then long += (place - points[#points]).Magnitude end
		table.insert(points, place) table.insert(acts, act or "")
	end
	local function doing(index)
		local stop, place = stops[index], places[index]
		return string.format("%%s:%%d", stop[3], math.round(math.deg(math.atan2(-(stop[4] - place.X), -(stop[5] - place.Z)))))
	end
	local function walk(list) -- corners only where the way bends or the ground does
		local last = list[1]
		for k = 2, #list - 1 do
			local straight = true
			local here, next = list[k], list[k + 1]
			local a, b = (here - last), (next - last)
			local t = a:Dot(b) / math.max(b:Dot(b), 0.01)
			if (last + b * t - here).Magnitude > 0.35 or a.Magnitude > 9 then straight = false end
			if not straight then add(here) last = here end
		end
	end
	add(places[1], doing(1))
	for index = 2, #places do walk(legs[index - 1]) add(places[index], doing(index)) end
	for index = #places, 2, -1 do
		local back = table.clone(legs[index - 1])
		for k = 1, #back // 2 do back[k], back[#back + 1 - k] = back[#back + 1 - k], back[k] end
		walk(back)
		if index > 2 then add(places[index - 1], string.gsub(doing(index - 1), "^(%%a+):%%d+", "%%1:3")) end
	end
	local texts = {}
	for _, p in points do table.insert(texts, string.format("%%.1f,%%.2f,%%.1f", p.X + O.X, p.Y, p.Z)) end
	local one = Instance.new("Folder")
	one.Name = id
	one:SetAttribute("Walker", id)
	one:SetAttribute("Points", table.concat(texts, ";"))
	one:SetAttribute("Acts", table.concat(acts, ";"))
	game:GetService("CollectionService"):AddTag(one, "TownRoute")
	one.Parent = folder
	local said = {}
	for _, p in places do table.insert(said, string.format("%%d,%%.1f,%%d", p.X, p.Y, p.Z)) end
	table.insert(out, string.format("%%s: %%d points, %%d studs; stops %%s", id, #points, long, table.concat(said, "  ")))
end
folder.Parent = world
return table.concat(out, "\n")
"""


def main() -> None:
    way = relief.build()["way"]
    rows = ["".join("w" if v < 1 else "." for v in line) for line in way]
    studio = Studio()
    try:
        print(studio.run(CODE % (json.dumps(ROUTES), json.dumps(rows), relief.HALF), timeout=280))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
