--!strict
-- Bubble Meadow: the daily rounds of the robots (Config/Townsfolk, TownsfolkController). Closed loops along the ways of
-- Ground.ways. (x, z) or (x, z, y) where the ground is a bridge; in brackets what is done there: act:seconds:yaw.
-- They walk on the right half of a way. Five of them, so that hardly ever more than four robots are in one view (docs/integration/robots.md).

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context

local ROUTES: { [string]: string } = {
	-- courier: the whole round through all quarters on its own right side, against the tram, past all seven stops
	dash = "(91.6,101.6) (94.7,89.2) (102.8,79.6)[look:6] (110.2,66) (111,50.7) (105,37.3) (101.3,25.1) (102,13.2)[chat:5] (107.3,-0.2) (105.1,-15.3) (102.6,-27.6) (105.6,-40.1) (108.1,-54.9) (103.3,-69.2) (97.9,-81.5) (95.7,-93.1) (102.7,-101.9) (108.1,-117.3) (102.8,-131.7) (95.4,-143.2) (89.6,-155) (85.4,-168.4)[look:6] (77.4,-180.9) (68,-191.5) (57.3,-200.7) (58.3,-199.3,20) (48.4,-224.3,25.8) (39.4,-248.3,26)[look:5] (35.7,-250.6) (22.4,-251.2) (6.9,-249.9) (-5.9,-246.1) (-18.8,-247.3) (-33.4,-249.1) (-48.6,-244.6) (-60,-237.5) (-73,-233.2) (-85.9,-231.7)[look:7] (-100,-232.4) (-115.1,-230.3) (-128,-221.9) (-137.7,-209.9) (-142.1,-195.9) (-146.7,-183.3) (-153.7,-171.8) (-160,-157.6) (-159.5,-142.2) (-154.7,-128.8) (-153.6,-115.7) (-153.4,-101.5) (-149.8,-86.5) (-144.2,-74) (-141.4,-61.6)[chat:5] (-143.7,-48.3) (-145.1,-34) (-145.6,-19.3) (-144.5,-5.5) (-146,7.3) (-150.4,21.1)[look:6] (-150.6,36.1) (-151.2,49) (-154.4,63.1) (-154.9,77.9) (-151.8,92.3) (-148.4,106.1) (-143.2,119.5) (-139.4,132.6) (-134.6,146.4) (-127.5,159.6) (-116,169.9) (-101.9,174.7) (-88.5,179.1) (-72.8,178.7) (-60,176.6) (-45.7,178.3) (-31.5,176) (-18.8,177.2) (-4.8,180.3)[chat:6] (9.9,180.7) (23.8,180.9) (38.5,180.7) (52.5,177.5) (65.6,175.9) (80.1,176.3) (94.7,169.9) (104.5,158.8) (113.5,148.5) (114.2,144.4,3) (103.2,122.4,5) (91.2,99.3,2)",
	-- carrier: freight of the landing field (port_freight) over PadBridge to the entry of the market, and back
	taffy = "(-78.5,21)[load:14:90] (-75.5,26) (-75.3,30.3) (-71.8,37.5) (-67.5,44) (-67,44.5) (-59.9,49) (-52.9,53.6) (-46,58.5) (-45.4,58.5,6) (-33.4,61.5,6.3) (-21.4,64.5,5) (-21.4,64.8) (-13.5,66.8) (-6.7,70.4) (-0.3,75.6) (-1.3,79.2) (5.5,86.9) (11.5,95) (17.5,97.6) (22,99)[load:14:-90] (20,95) (14.5,93) (8.3,84.5) (1.3,76.8) (1.9,72.8) (-4.6,67.5) (-12.4,63.3) (-20.6,61.2) (-20.6,61.5,5) (-32.6,58.5,6.3) (-44.6,55.5,6) (-44,55.5) (-50.9,50.7) (-57.9,46) (-65,41.5) (-64.5,42) (-70.1,33.5) (-72.2,24.3)",
	-- marshal: foot of the ramp, edge of the deck, arrival board
	wick = "(-75,8)[look:10:-90] (-70.5,11.2) (-62.5,11.2,10.7) (-60.5,5.5,10.7)[scan:14:-60] (-62.5,8.8,10.7) (-70.5,8.8) (-75.8,15) (-75.5,24) (-73.5,34) (-68,42) (-62.5,51)[look:9:180] (-64,46) (-70,36) (-72.5,28) (-73,18)",
	-- mechanic: port workshop, where it also charges at night, WestBridge, West Bank Stop, the kite winch on Windward Field, and back
	dusty = "(-80.3,34)[repair:16:90] (-78,31) (-79.8,27.9)[charge:10:90] (-76.5,26) (-76,17.5) (-80.5,14) (-86,13) (-91,10,8) (-101.5,10,6.5) (-112,10,5.4) (-123,9.5,5.6) (-134,9,7) (-146.6,9) (-150.8,23.4)[repair:12] (-150.4,38.1) (-151.7,50.9) (-154.6,65.3) (-154.7,80.3) (-151.3,94.4) (-147.7,108.4) (-142.4,121.5) (-138.8,134.9) (-133.7,148.6) (-125.8,161.6) (-113.6,171) (-99.6,175.4) (-100,171.7) (-101.4,180.1) (-103.4,187.9) (-107.7,194.5) (-113.5,200.6) (-111,208) (-112.2,213.9)[repair:16:130] (-110,207) (-110.5,203.4) (-104.7,197.1) (-99.7,189.5) (-97.5,180.8) (-96,172.5) (-97.6,168.4) (-110.6,164.5) (-120.4,156.8) (-127.1,145.7) (-131.9,132.9) (-135.6,119.1) (-140.9,106) (-144.3,92.6) (-147.5,79.3) (-147.5,66) (-144.8,52.8) (-143.2,37.7) (-143.7,24.2) (-139.8,11.6) (-134,11,7) (-123,11.5,5.6) (-112,12,5.4) (-101.5,12,6.5) (-91,12,8) (-86,10.5) (-79,11.5) (-74,17) (-74.5,27)",
	-- surveyor: TerraceWay up, along CrestEast with its lookouts, back on LoopWest
	zephy = "(-32.8,172.4) (-31.4,186.6) (-22,198.3) (-8.4,202) (3.1,207.1) (9.7,218.3) (16.8,229.8) (21.5,242.5) (28.1,255.6) (39.6,264.6)[scan:12:160] (54,267.2) (67.8,267.8) (81.3,269.7) (95.4,271.2) (109.3,270.3) (123,270.6) (137.2,269.6) (150.8,265.5)[look:8:20] (163.8,262.1) (177.6,259.8) (191,255.7) (204.2,252) (217.7,247.6) (230.2,241.4) (242.8,235.4) (252.4,224) (255.2,210.1)[scan:12:-90] (258,196.3) (252.9,182.1) (242.2,173.1) (231.1,164.3) (218,158.3) (203.9,156)[look:6:40] (189.5,156.6) (176.2,160.5) (162.9,161.6) (150.4,158.4) (136.8,154) (124,150.8) (114,152.6) (105.6,155) (98,157.6) (90.7,164.4) (80.1,169.5) (66.8,169.2) (52.4,170.6) (39,173.7) (25.8,174.2)[scan:10:20] (11.9,177.4) (-1.6,177.6) (-14.7,171.2) (-28.9,168.9)",
}

local Town = {}

-- Every place they walk to: no cliff may be put there.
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
