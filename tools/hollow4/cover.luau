-- Crystal Hollow: models of the tall cover for GroundCoverController (names of Logic/Cover.KINDS) and the marks on the site folder.
-- Again after every rebuild of Bubble Meadow, which empties the folder. Run: python tools/sync.py --run tools/hollow4/cover.luau
local stock = game:GetService("ServerStorage"):FindFirstChild("StarPalsModels", true)
local covers = game.ReplicatedStorage.StarPals.Assets.GroundCover
local site = workspace.World.glimmer_hollow
local rgb = Color3.fromRGB
local PLAIN, SLATE = rgb(255, 255, 255), rgb(122, 124, 132)
local from = {
	bed_shard_a = { "gh_bed_shard_a_body", PLAIN }, bed_shard_a_second = { "gh_bed_shard_a_core", nil }, bed_shard_b = { "gh_bed_shard_b_body", PLAIN }, bed_shard_far = { "gh_bed_shard_far_body", PLAIN },
	blue_fern_a = { "gh_fern_a_leaves", PLAIN }, blue_fern_b = { "gh_fern_b_leaves", PLAIN }, blue_fern_far = { "gh_fern_far_leaves", PLAIN },
	bed_cap = { "gh_bed_cap", PLAIN }, bed_cap_second = { "gh_bed_cap_gills", nil }, bed_cap_far = { "gh_bed_cap_far", PLAIN },
	slate_bed_a = { "scree_bed_a_rock", SLATE }, slate_bed_b = { "scree_bed_b_rock", SLATE }, slate_bed_far = { "scree_bed_far_rock", SLATE },
	glow_reed = { "gh_reed_leaves", PLAIN }, glow_reed_second = { "gh_reed_core", nil }, glow_reed_far = { "gh_reed_far_leaves", PLAIN },
}
local missing, made = {}, 0
for name, one in from do
	local old = covers:FindFirstChild(name)
	if old then old:Destroy() end
	local source = stock and stock:FindFirstChild(one[1])
	if not (source and source:IsA("MeshPart")) then
		table.insert(missing, one[1])
		continue
	end
	local part = source:Clone()
	part:ClearAllChildren()
	for _, tag in part:GetTags() do part:RemoveTag(tag) end
	part.Name, part.Color, part.CFrame = name, one[2] or source.Color, CFrame.identity

	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Parent = covers
	made += 1
end
site:SetAttribute("GroundCover", true)
site:SetAttribute("SmallPlants", false) -- the small plants of the meadow do not grow here
site:SetAttribute("Origin", Vector3.new(0, 0, 3000))
return made .. " covers, missing: " .. table.concat(missing, ", ") .. " stock " .. tostring(stock)
