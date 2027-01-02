-- Water and lava on Bubble Meadow. Run with: python tools/server_plan.py hazard_a
local Hazards = require(Shared.Config.Hazards)
local A = Hazards.attributes
local function human() return me.Character and me.Character:FindFirstChildOfClass("Humanoid") end
local function at() return me.Character:GetPivot().Position end
local function alive() local h = human() return h ~= nil and h.Health > 0 end
local function respawned()
	local stop = os.clock() + 15
	repeat task.wait(0.2) until (alive() and me:GetAttribute(A.diedOf) == nil) or os.clock() > stop
	task.wait(1)
	return alive()
end

debug("reset") debug("set", "tutorial", 6) debug("set", "stardust", 777) debug("fill", 3)

-- The deepest water of the site
local wet = RaycastParams.new() wet.FilterType = Enum.RaycastFilterType.Include wet.FilterDescendantsInstances = { workspace.Terrain } wet.IgnoreWater = false
local bed = RaycastParams.new() bed.FilterType = Enum.RaycastFilterType.Include bed.FilterDescendantsInstances = { workspace.Terrain } bed.IgnoreWater = true
local best, depth = nil, 0
for x = -300, 300, 12 do
	for z = -300, 300, 12 do
		local top = workspace:Raycast(Vector3.new(x, 250, z), Vector3.new(0, -400, 0), wet)
		if top and top.Material == Enum.Material.Water then
			local ground = workspace:Raycast(top.Position, Vector3.new(0, -60, 0), bed)
			local deep = if ground then top.Position.Y - ground.Position.Y else 0
			if deep > depth then best, depth = top.Position, deep end
		end
	end
end
check("H1 deep water found", best ~= nil and depth > 7, { depth = depth, at = tostring(best) })

-- Only swimming: nobody may lose air at the surface, neither resting nor moving
task.wait(Hazards.graceAfterSpawn)
debug("place", best + Vector3.new(0, 2, 0))
local lowest, swam, highest = 1, false, -math.huge
local stop = os.clock() + 30
while os.clock() < stop do
	lowest = math.min(lowest, me:GetAttribute(A.air) or 1)
	swam = swam or human():GetState() == Enum.HumanoidStateType.Swimming
	highest = math.max(highest, best.Y - me.Character.Head.Position.Y)
	local left = stop - os.clock()
	human():Move(if left < 15 then Vector3.new(math.sin(left * 2), 0, math.cos(left * 2)) else Vector3.zero)
	task.wait()
end
check("H2 30 s at the surface cost no air", swam and lowest == 1 and alive(), { swam = swam, lowest = lowest, headBelowSurface = highest })

-- Held under water
local cause, below, t0 = nil, 1, os.clock()
local heard = me:GetAttributeChangedSignal(A.diedOf):Connect(function() cause = me:GetAttribute(A.diedOf) or cause end)
while os.clock() - t0 < 45 and cause == nil and alive() do
	debug("place", best - Vector3.new(0, math.min(depth - 3, 6), 0))
	below = math.min(below, me:GetAttribute(A.air) or 1)
	task.wait(0.1)
end
check("H3 drowned", cause == "water" and below <= 0.05, { cause = cause, seconds = os.clock() - t0, air = below })
local back = respawned()
local profile = debug("get")
check("H4 back at the spawn, nothing lost", back and profile.stardust == 777 and #profile.backpack == 3 and me:GetAttribute(A.air) == nil, { dust = profile.stardust, pals = #profile.backpack })

-- Lava
task.wait(Hazards.graceAfterSpawn)
cause = nil
t0 = os.clock()
debug("hazardPart", "HazardLava", Vector3.new(0, -3, 0), Vector3.new(20, 4, 20))
while os.clock() - t0 < 6 and cause == nil do task.wait(0.1) end
check("H5 lava kills", cause == "lava", { cause = cause, seconds = os.clock() - t0 })
debug("clearHazards")
check("H6 back again", respawned())

-- No weather kills here, whatever somebody places
task.wait(Hazards.graceAfterSpawn)
debug("hazardPart", "HazardClimate", Vector3.zero, Vector3.new(60, 60, 60), "gas")
task.wait(5)
check("H7 no deadly weather on Bubble Meadow", me:GetAttribute(A.exposure) == nil and debug("storm") == false)
debug("clearHazards")
heard:Disconnect()
