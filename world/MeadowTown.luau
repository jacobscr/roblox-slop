--!strict
-- Bubble Meadow: the daily rounds of the townsfolk (Config/Townsfolk, TownsfolkController). Closed loops along the ways of
-- Ground.ways. (x, z) or (x, z, y) where the ground is a bridge; in brackets what is done there: act:seconds:yaw.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context

-- The Ribbon River has no bridge yet (Plan.BRIDGES is not built): dusty, taffy, dash, wick and finnegan stay on the side of the
-- village, zephy, crumbs, mimsy and bongo on the other one. With WestBridge taffy and mimsy can visit the other side, with the
-- bridges of the loops dash can walk the whole round, with PearlBridge finnegan can reach the lighthouse.
-- The Ribbon River has no bridge yet (Plan.BRIDGES is not built): dusty, taffy, dash, wick and finnegan stay on the side of the
-- village, zephy, crumbs, mimsy and bongo on the other one. With WestBridge taffy and mimsy can visit the other side, with the
-- bridges of the loops dash can walk the whole round, with PearlBridge finnegan can reach the lighthouse.
-- The Ribbon River has no bridge yet (Plan.BRIDGES is not built): dusty, taffy, dash, wick and finnegan stay on the side of the
-- village, zephy, crumbs, mimsy and bongo on the other one. With WestBridge taffy and mimsy can visit the other side, with the
-- bridges of the loops dash can walk the whole round, with PearlBridge finnegan can reach the lighthouse.
local ROUTES: { [string]: string } = {
	-- the village, both banks of the brook
	dusty = "(2,67)[sweep:8] (3.5,56) (4.5,49) (10,38) (10,33.5)[wave:4] (10.5,24.5) (11,20,1.5) (13,-4,1.5) (13.5,-8.5) (14,-17.5) (20,-17.5) (37.5,-23) (42,-24)[look:6:-120] (37.5,-23) (20,-17.5) (14,-17.5) (14.5,-36) (15,-41)[sweep:9] (14,-22) (14,-17.5) (10,-20) (-3,-31) (-18,-32.5) (-33,-33) (-37.5,-35.5)[sweep:8] (-23,-31.5) (-8,-32.5) (6,-24) (10,-20)[chat:5] (14,-13) (13.5,-8.5) (13,-4,1.5) (11,20,1.5) (10.5,24.5) (9,43) (12,48.5) (21,47.5)[sweep:7] (11,55)",
	-- kiosk, tree, North Gate, landing terrace
	taffy = "(27,52)[dance:8] (18,48) (12,48.5) (9,42) (10.5,29) (10.5,24.5) (11,20,1.5) (13,-4,1.5) (13.5,-8.5) (13.5,-26.5) (15,-41)[look:7] (19.5,-38) (34,-31.5) (43,-38) (51.5,-53.5) (57,-71.5)[play:7] (59.5,-87) (50.5,-102) (34,-114) (16.5,-127) (14,-132)[dance:8] (6.5,-152) (2,-170.5) (1,-175)[look:5:0] (4.5,-156.5) (12,-137.5) (20,-123.5) (34,-114) (50.5,-102) (59.5,-87) (55.5,-66.5) (47.5,-46) (37.5,-32.5) (29,-32) (19.5,-38) (15,-41) (14,-22) (13.5,-8.5) (13,-4,1.5) (11,20,1.5) (10.5,24.5) (9,43) (4.5,49) (3.5,63) (1,74) (-15.5,64) (-21,63,5) (-45,57,6) (-49,52.5) (-52,48) (-50,42) (-57,36) (-65,36)[wave:5] (-57,36) (-50,42) (-52,48) (-49,52.5) (-45,57,6) (-21,63,5) (-15.5,64) (1,74) (3.5,63) (11,55) (18,48)",
	-- market, landing pads, the rim of the lake
	dash = "(24,93.5)[chat:6] (15,89) (4.5,80) (1,74) (-15.5,64) (-21,63,5) (-45,57,6) (-49,52.5) (-52,48) (-50,42) (-57,36) (-65,36) (-71,28.5) (-73.5,23)[look:6:110] (-71,28.5) (-65,36) (-57,36) (-50,42) (-52,48) (-49,52.5) (-45,57,6) (-21,63,5) (-15.5,64) (1,74) (3.5,63) (4.5,49) (9,43) (10,33.5) (15.5,33) (33.5,22.5) (51,18.5) (70.5,16) (90,6) (99,2)[look:6:-90] (98.5,18) (100.5,32) (106.5,47) (107,64) (96.5,77.5)[wave:5] (94,80.5) (79.5,76.5) (65,61) (57,61)[chat:5] (50,67.5) (40,67.5) (31,65) (24,55) (18,48) (11,55) (4,60) (1,73) (4.5,80) (15,89)",
	-- LoopEast to the north and FallsClimb up to the lookout
	wick = "(94,16) (100.5,5) (103.5,-8.5) (99,-29) (101,-38)[wave:5] (104.5,-56.5) (101,-65.5) (92.5,-85.5) (92.5,-96) (102.5,-107)[look:6:-90] (104.5,-118) (95.5,-136) (90.5,-144.5) (98.5,-146.5) (113,-145) (128,-139) (145,-149.5) (149,-152)[look:10:-90] (132,-141.5) (128,-139) (108,-147) (98.5,-146.5) (88.5,-148.5) (81.5,-169) (69,-185) (58.5,-195)[chat:5] (72.5,-181.5) (83.5,-164) (90.5,-144.5) (101.5,-127) (104.5,-113.5) (102.5,-107) (92.5,-96) (94.5,-80) (101,-65.5) (104.5,-51.5) (99.5,-34) (100.5,-18.5) (104,-4) (100.5,5)",
	-- pond, East Gate, beach
	finnegan = "(42,-20.5)[fish:16:-115] (38,-23) (20,-17.5) (14,-16.5) (13.5,-8.5) (13,-4,1.5) (11,20,1.5) (10.5,24.5) (10.5,29)[wave:4] (15.5,33) (33.5,22.5) (51,18.5) (70.5,16) (90,6) (99,2) (103,1) (102,-13.5) (99,-29) (103.5,-46.5) (103,-61.5) (99,-70) (92.5,-85.5) (92.5,-96) (102.5,-107) (103,-112) (120.5,-116.5) (141,-122.5) (146,-124) (162,-112)[fish:18:-90] (146,-124) (126,-118) (109,-113.5) (103,-112) (102.5,-107) (92.5,-96) (94.5,-80) (101,-65.5) (104.5,-51.5) (101,-38)[nap:12:-90] (99,-23.5) (104,-4) (103,1) (99,2) (81,11.5) (66.5,17.5) (46.5,18.5) (29.5,26) (15.5,33) (10.5,29) (10.5,24.5) (11,20,1.5) (13,-4,1.5) (13.5,-8.5) (14,-16.5) (20,-17.5) (38,-23)",
	-- CrestEast, TerraceWay, back on LoopWest
	zephy = "(-3,177.5) (18,176.5) (38,177) (59,172.5) (70.5,172.5)[play:10] (86.5,171) (101,157.5) (107.5,149.5) (115.5,148.5) (134.5,156) (153.5,162) (170,163.5) (191,158.5) (207.5,158.5)[play:12] (226,164) (242.5,176.5) (255.5,189.5) (254,205)[look:7:-90] (250.5,222.5) (245,231.5) (226.5,241) (211,248) (191.5,253.5) (171.5,258.5) (151,263)[dance:6] (131.5,268.5) (111,268) (90,269) (73,266) (56,265) (40.5,262.5) (25.5,248.5) (22.5,239) (14.5,222) (3.5,203.5) (-12.5,198) (-25.5,195) (-28.5,192)[wave:5] (-29.5,175.5) (-8,177)",
	-- PinwheelArm, CrestWest, TerraceWay
	crumbs = "(-34.5,176.5) (-50,176.5) (-70,177) (-84,175.5) (-94.5,175.5) (-98.5,174) (-105,194.5) (-112,202)[look:6:0] (-102,190) (-98.5,174) (-118.5,165) (-125.5,156.5)[wave:5] (-132,143) (-151,148) (-165,152.5) (-184,161.5) (-200.5,174.5) (-217.5,189) (-221,193)[chat:7] (-226,210.5) (-226,226) (-217,239) (-200.5,247.5) (-180,254) (-161.5,257.5) (-151,257)[dance:8] (-130,255) (-110,256.5) (-90,256) (-78,269)[nap:14:180] (-60,274) (-43,265) (-40,255) (-38,247.5) (-25.5,244.5) (-4.5,241.5) (12.5,233.5) (16.5,226) (8.5,209) (-1,201.5)[play:6] (-18,197) (-28.5,192) (-30,187)",
	-- LoopWest and WestTrail
	mimsy = "(-65,178)[nap:12:180] (-84,175.5) (-104,172) (-118.5,165) (-122.5,161)[water:8] (-136.5,145) (-156,148.5) (-165,152.5) (-169.5,155) (-185.5,142.5) (-197.5,126) (-210,117.5) (-215,116.5)[water:9] (-236,116) (-251,114.5) (-259.5,109)[dance:7] (-271,93) (-278,87)[look:6:90] (-265.5,101.5) (-255.5,112) (-241,116.5) (-220.5,115.5) (-205,119.5) (-191.5,134) (-178,149.5) (-169.5,155) (-165,152.5) (-146,147.5) (-136.5,145) (-133.5,139) (-138.5,121.5) (-145.5,102.5) (-151,83.5) (-152,78.5)[water:10:90] (-147,98) (-140.5,116.5) (-135,134.5) (-128.5,152) (-114,168) (-94.5,175.5) (-84,175.5)",
	-- foot and first turns of the mushroom mountain
	bongo = "(-146,49.5)[play:8] (-143,30) (-143.5,17) (-143.5,7) (-142,0) (-144,-11) (-149,-3) (-154,8) (-157,18.5) (-168.5,33)[play:12:-45] (-183.5,43.5) (-201,49.5) (-219,51) (-236.5,48) (-252,40.5) (-261,33)[look:6:90] (-247,43) (-230.5,49) (-219,51)[nap:12:180] (-201,49.5) (-183.5,43.5) (-168.5,33) (-157,18.5) (-154,8) (-149,-3) (-144,-12) (-139.5,-19.5) (-137,-30) (-142,-40) (-139.5,-61) (-144,-81.5) (-147,-91)[dance:8] (-142,-76.5) (-139.5,-61) (-142,-40) (-137,-30) (-139.5,-19.5) (-142,0) (-143.5,7) (-143.5,17) (-143.5,40)",
}

local Town = {}

-- Every place the residents walk to: no cliff may be put there.
function Town.places(): { Vector3 }
	local list = {}
	for _, route in ROUTES do
		for x, z in string.gmatch(route, "%((%-?[%d%.]+),(%-?[%d%.]+)") do
			table.insert(list, Vector3.new(tonumber(x) :: number, 0, tonumber(z) :: number))
		end
	end
	return list
end

local function groundAt(context: Context, x: number, z: number, y: number?): Vector3
	if y then
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		params.IgnoreWater = true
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

-- No cliffs and boulders on the rounds (Growth asks for this before anything is planted).
function Town.reserve(circles: { { x: number, z: number, radius: number } })
	for _, text in ROUTES do
		local last: Vector3? = nil
		for x, z in string.gmatch(text, "%((%-?[%d%.]+),(%-?[%d%.]+)") do
			local now = Vector3.new(tonumber(x) :: number, 0, tonumber(z) :: number)
			local from = last or now
			local count = math.max(math.ceil((now - from).Magnitude / 5), 1)
			for part = 1, count do
				local at = from:Lerp(now, part / count)
				table.insert(circles, { x = at.X, z = at.Z, radius = 2.5 })
			end
			last = now
		end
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
