-- Pink Dunes: the special places as on Bubble Meadow: zone, anchor, ring of dashes on the ground, sign, light of the visible ones.
-- Copies of the built places of the meadow, moved and renamed. Run: python tools/sync.py --run tools/dunes4/spots.luau
local CollectionService = game:GetService("CollectionService")
local world = workspace.World
local site = world.pompom_dunes
local origin = Vector3.new(3000, 0, 0)
local rgb = Color3.fromRGB
-- x, z, y to look down from, radius; sign = direction from the middle to the sign, clockwise from north; the alien looks there too
local LIST = {
	{ id = "dunes_oasis", name = "Oasis", x = -18, z = 24, from = 20, r = 9, sign = 270, seen = true },
	{ id = "dunes_bowl", name = "Singing Bowl", x = 2, z = -128, from = 40, r = 13, sign = 200, seen = true },
	{ id = "dunes_thorn", name = "Thorn Ring", x = -176, z = 104, from = 40, r = 9, sign = 60, seen = true },
	{ id = "dunes_geode", name = "Hidden Geode", x = 93, z = -106, from = 6, r = 6.5, sign = 75 },
	{ id = "dunes_engine", name = "Engine Room", x = 140, z = 162, from = -14, r = 8, sign = 235 },
	{ id = "dunes_ember", name = "Ember Cleft", x = 186, z = 46, from = 60, r = 9, sign = 210 },
}
for _, c in site:GetChildren() do
	if c.Name == "Zone" then c.Parent = nil end
end
local old = site:FindFirstChild("Spots") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Spots"
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { workspace.Terrain, site:FindFirstChild("Quarters") or site }
params.RespectCanCollide = true
local function ground(x: number, z: number, from: number): (Vector3, Vector3)
	local hit = workspace:Raycast(origin + Vector3.new(x, from, z), Vector3.yAxis * -60, params)
	assert(hit, `no ground at {x}, {z}`)
	return hit.Position, hit.Normal
end
local out = {}
for _, one in LIST do
	local source = world.pompom_meadow.Spots[if one.seen then "meadow_pinwheel" else "meadow_crown"]
	local model = source:Clone()
	model.Name = one.id
	model.Habitat:ClearAllChildren()
	model.RingMoss:Destroy()
	for _, thing in model:GetDescendants() do
		if thing:GetAttribute("SpotId") then thing:SetAttribute("SpotId", one.id) end
		if thing:IsA("TextLabel") and thing.Name == "Title" then thing.Text = one.name end
		if thing:IsA("ProximityPrompt") then thing.ObjectText = one.name end
	end
	local at = ground(one.x, one.z, one.from)
	local was = source.Zone.Position - Vector3.new(0, 6, 0)
	local zone = model.Zone
	zone.Size = Vector3.new(16, one.r * 2, one.r * 2)
	zone.Position = at + Vector3.new(0, 6, 0)
	zone:SetAttribute("Radius", one.r)
	zone:SetAttribute("Hidden", if one.seen then nil else true)
	model.AlienAnchor.CFrame = CFrame.new(at) * CFrame.Angles(0, -math.rad(one.sign), 0)
	local beacon = model:FindFirstChild("Beacon")
	if beacon then beacon.Position += at - was end
	local dashes = model.Ring:GetChildren()
	local count = math.round(2 * math.pi * one.r / 4)
	for index, dash in dashes do
		if index > count then dash:Destroy() continue end
		local a = (index - 1) / count * 2 * math.pi
		local spot, normal = ground(one.x + math.sin(a) * one.r, one.z - math.cos(a) * one.r, one.from)
		local across = Vector3.new(math.cos(a), 0, math.sin(a))
		local back = across:Cross(normal).Unit
		dash.CFrame = CFrame.fromMatrix(spot, across, normal, back) -- lies along the circle
	end
	local a = math.rad(one.sign)
	local foot = ground(one.x + math.sin(a) * (one.r + 1.5), one.z - math.cos(a) * (one.r + 1.5), one.from)
	local away = (foot - at) * Vector3.new(1, 0, 1)
	local post = model:FindFirstChild("SignPost")
	table.insert(out, one.id .. " at " .. tostring(at) .. " sign pivot " .. tostring(post:GetPivot().Position - source.SignPost.Pole.Position) .. " size " .. tostring(post:GetExtentsSize()))
	post:PivotTo(CFrame.lookAt(foot, foot - away)) -- the text looks away from the pivot: read from outside
	model.Parent = folder
end
folder.Parent = site
return table.concat(out, "\n")
