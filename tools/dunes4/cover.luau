-- Pink Dunes: models of the tall cover for GroundCoverController (names of Logic/Cover.KINDS) and the marks on the site folder.
-- Again after every rebuild of Bubble Meadow, which empties the folder. Run: python tools/sync.py --run tools/dunes4/cover.luau
local stock = game:GetService("ServerStorage"):FindFirstChild("StarPalsModels", true)
local covers = game.ReplicatedStorage.StarPals.Assets.GroundCover
local site = workspace.World.pompom_dunes
local rgb = Color3.fromRGB
local STRAW, FOG, ROCK = rgb(255, 255, 255), rgb(176, 206, 182), rgb(112, 104, 110)
local from = {
	dune_grass_a = { "dry_grass_a_leaves", STRAW }, dune_grass_b = { "dry_grass_b_leaves", STRAW }, dune_grass_edge = { "dry_grass_low_leaves", STRAW }, dune_grass_far = { "spear_grass_leaves", STRAW },
	fog_grass = { "dry_grass_b_leaves", FOG }, fog_spear = { "spear_grass_leaves", FOG }, fog_disc = { "dn_disc_plant", STRAW }, fog_disc_second = { "dn_disc_plant_leaves", STRAW },
	canyon_fern = { "dn_canyon_fern_leaves", STRAW }, canyon_fern_far = { "dn_canyon_fern_leaves", STRAW },
	basalt_bed_a = { "scree_bed_a_rock", ROCK }, basalt_bed_b = { "scree_bed_b_rock", ROCK }, basalt_bed_far = { "scree_bed_far_rock", ROCK },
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
	part.Name, part.Color, part.CFrame = name, one[2], CFrame.identity

	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Parent = covers
	made += 1
end
site:SetAttribute("GroundCover", true)
site:SetAttribute("Origin", Vector3.new(3000, 0, 0))
return made .. " covers, missing: " .. table.concat(missing, ", ") .. " stock " .. tostring(stock)
