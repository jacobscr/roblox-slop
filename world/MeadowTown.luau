--!strict
-- Bubble Meadow: the daily rounds of the townsfolk (Config/Townsfolk, TownsfolkController). Closed loops along the
-- paths. (x, z) or (x, z, y) where the ground is a bridge; in brackets what is done there: act:seconds:yaw.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context

local ROUTES: { [string]: string } = {
	dusty = "(2,66)[sweep:8] (4,54) (10,30) (12,4) (27,-9) (41,-16)[look:6:-74] (27,-9) (12,-2) (13.4,-24) (15,-46)[sweep:9] (13.4,-24) (12,-4) (-20,-22) (-50,-38)[sweep:8] (-20,-22)[chat:5] (12,-4) (10,30)[wave:4] (5,52) (24,59)[sweep:7] (5,52)",
	dash = "(0,150)[chat:6] (-55,150) (-95,165)[wave:5] (-128,140) (-125,95) (-108,55) (-92,10)[look:6] (-99,-10) (-102,-45) (-112,-95) (-118,-128) (-104,-180) (-100,-190) (-52,-222)[chat:7] (-10,-222) (30,-214) (84,-162) (104,-118)[wave:5] (108,-60) (104,0)[look:6:-90] (106,55) (108,100)[chat:6] (80,140) (40,152)",
	taffy = "(24,59)[dance:8] (5,52) (10,30)[wave:4] (12,4) (13.4,-24) (15,-46)[look:7] (44,-62) (46,-92) (12,-132) (-10,-212)[play:7] (-10,-222) (-52,-222) (-100,-190) (-130,-248)[look:5] (-195,-232) (-190,-180)[dance:8] (-104,-180) (-118,-128) (-112,-95) (-102,-45)[play:6] (-99,-10) (-92,10) (-66,44) (-48,37) (-42,37) (-24,62)[wave:5] (0,72) (5,52)",
	wick = "(171,-160)[look:9:-80] (130,-150) (124,-124) (114,-112) (104,-118)[wave:5] (84,-162) (30,-214)[look:6] (12,-218) (12,-231) (30,-238) (130,-246)[chat:5] (170,-232) (188,-204)[look:10:-65] (170,-232) (130,-246) (30,-238)[wave:5] (12,-231) (12,-218) (30,-214) (84,-162)[look:5] (104,-118) (114,-112) (124,-124) (130,-150)",
	zephy = "(0,150)[wave:5] (20,190) (70,170)[play:10] (150,165) (215,160)[play:12] (255,120)[look:7:-60] (150,112) (108,100)[dance:6] (80,140) (40,152)",
	crumbs = "(-95,165) (-106,196)[look:6] (-90,216) (-92,244) (-60,262)[dance:8] (24,237)[nap:14:180] (62,215)[chat:7] (70,170) (20,190)[play:6] (0,150)[wave:5] (-55,150)",
	mimsy = "(-58,146)[nap:12:180] (-95,165) (-128,140)[water:8] (-200,125)[water:9] (-262,100)[dance:7] (-272,62)[look:6:90] (-262,100) (-200,125) (-128,140) (-125,95)[water:8] (-108,55) (-92,10) (-66,44)[wave:4] (-48,37) (-42,37) (-24,62)[water:10:-23] (0,72) (3,112) (0,150)",
	bongo = "(-92,10) (-134,10) (-147,27)[play:12:-45] (-160,50) (-223,18) (-258,-4)[look:6:90] (-258,-34) (-246,-50) (-222,-10) (-206,-9)[nap:12:-90] (-222,-10)[play:10] (-246,-50) (-258,-34) (-258,-4) (-223,18)[dance:8] (-160,50) (-150,30) (-134,10) (-92,10) (-66,44)[play:8]",
	finnegan = "(43,-16.5)[fish:16:-74] (27,-9) (12,4)[wave:4] (44,8) (72,4) (104,0) (129.5,-5.25,3.5) (153,-10.5,5.2) (176.5,-15.75,4.9) (200,-21,3.2) (199,-9,3)[fish:18:60] (200,-21,3.2)[chat:5] (176.5,-15.75,4.9) (153,-10.5,5.2) (129.5,-5.25,3.5) (104,0) (108,-42) (118,-42)[fish:16:-90] (108,-42) (111,-60)[nap:12:-90] (108,-42) (104,0) (72,4) (44,8) (12,4) (27,-9)",
}

local Town = {}

local function groundAt(context: Context, x: number, z: number, y: number?): Vector3
	if y then
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local hit = Workspace:Raycast(context.origin + Vector3.new(x, y + 4, z), Vector3.new(0, -8, 0), params)
		if hit then
			return hit.Position
		end
		Kit.warn(context, `town route: nothing to walk on at {x}, {z}`)
	end
	local position: Vector3 = Kit.ground(context, x, z)
	return position
end

-- Something solid at the height of a walker between two points?
local function checkWay(context: Context, walker: string, from: Vector3, to: Vector3)
	local params = RaycastParams.new()
	params.RespectCanCollide = true
	local up = Vector3.new(0, 3.5, 0)
	local hit = Workspace:Raycast(from + up, to - from, params)
	if hit and hit.Instance ~= Workspace.Terrain and hit.Normal.Y < 0.5 then
		Kit.warn(context, `town route of {walker}: {hit.Instance.Name} in the way at {math.round(hit.Position.X)}, {math.round(hit.Position.Z)}`)
	end
end

function Town.build(context: Context, parent: Instance)
	local folder = Kit.folder(parent, "Town")
	for walker, text in ROUTES do
		local points: { string }, acts: { string } = {}, {}
		local first: Vector3?, last: Vector3? = nil, nil
		for place, act in string.gmatch(text, "%((.-)%)%[?([%a%d:%-]*)") do
			local numbers = string.split(place, ",")
			local ground = groundAt(context, tonumber(numbers[1]) :: number, tonumber(numbers[2]) :: number, tonumber(numbers[3] or ""))
			if last then
				checkWay(context, walker, last, ground)
			end
			first, last = first or ground, ground
			table.insert(points, string.format("%.1f,%.1f,%.1f", ground.X, ground.Y, ground.Z))
			table.insert(acts, act)
		end
		if first and last then
			checkWay(context, walker, last, first)
		end
		local route = Kit.folder(folder, walker)
		route:SetAttribute("Walker", walker)
		route:SetAttribute("Points", table.concat(points, ";"))
		route:SetAttribute("Acts", table.concat(acts, ";"))
		CollectionService:AddTag(route, "TownRoute")
	end
end

return table.freeze(Town)
