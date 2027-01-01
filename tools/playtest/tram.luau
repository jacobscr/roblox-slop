-- One whole round in the bubble tram: gets on at the first stop, stays on past all stops, gets off where it began.
debug("set", "tutorial", 6)
local Traffic = require(Shared.Config.Traffic)
local dev = RS:WaitForChild("DevClient", 10)
local function traffic(name, ...) return dev:Invoke("call", "Controllers/TrafficController", name, ...) end
local def = nil
for _, site in Traffic.sites or Traffic do
	if type(site) == "table" and site.tram then def = site.tram break end
end
local stops = def.stops
local function root() return me.Character.HumanoidRootPart end
local function onGround(at)
	local hit = workspace:Raycast(at + Vector3.new(0, 12, 0), Vector3.new(0, -40, 0))
	return (hit and hit.Position or at) + Vector3.new(0, 3.2, 0)
end
me:RequestStreamAroundAsync(stops[1].at, 3)
debug("place", onGround(stops[1].at + Vector3.new(3, 0, 3)))
task.wait(1)
local prompt
local limit = os.clock() + 70
repeat
	task.wait(0.1)
	for _, item in workspace:GetDescendants() do
		if item:IsA("ProximityPrompt") and item.Name == "Tram" and item.Enabled and (item.Parent.WorldPosition - root().Position).Magnitude < item.MaxActivationDistance then prompt = item end
	end
until prompt or os.clock() > limit
check("T1 a tram stops and offers a seat", prompt ~= nil)
if prompt then
	prompt:InputHoldBegin() task.wait((prompt.HoldDuration or 0) + 0.1) prompt:InputHoldEnd()
	task.wait(1)
	check("T2 rides", traffic("isRiding"))
	local touched = {}
	local seen, order, hit, lowest, still, last, worstJump = {}, {}, 0, math.huge, 0, root().Position, 0
	local began = os.clock()
	local params = OverlapParams.new() params.FilterDescendantsInstances = { me.Character } params.RespectCanCollide = true
	while traffic("isRiding") and os.clock() - began < 240 do
		local dt = task.wait()
		local stop = traffic("getNextStop")
		if stop and stop.standing and not seen[stop.name] then seen[stop.name] = true table.insert(order, stop.name) end
		local at = root().Position
		worstJump = math.max(worstJump, (at - last).Magnitude / dt)
		last = at
		lowest = math.min(lowest, at.Y)
		for _, part in workspace:GetPartBoundsInRadius(at, 1, params) do
			if part == workspace.Terrain then continue end
			hit += 1
			local name = part:GetFullName()
			if not touched[name] then
				touched[name] = true
				table.insert(lines, string.format("touches %s at %d, %d, %d", name, at.X, at.Y, at.Z))
			end
		end
		if #order >= #stops and stop and stop.standing and os.clock() - began > 30 and stop.name == order[1] then break end
	end
	table.insert(lines, "stops: " .. table.concat(order, ", "))
	check("T3 a whole round with every stop", #order == #stops and traffic("isRiding"), { stops = #order, of = #stops, seconds = math.floor(os.clock() - began), riding = traffic("isRiding") })
	check("T4 no jump on the way", worstJump < 60, { fastest = math.floor(worstJump) })
	check("T5 nothing in the way of the seat", hit == 0, { touches = hit })
	traffic("leave")
	task.wait(2.5)
	local ground = workspace:Raycast(root().Position, Vector3.new(0, -6, 0))
	check("T6 off and on the ground", not traffic("isRiding") and ground ~= nil and me.Character:FindFirstChildOfClass("Humanoid").Health > 0)
end
