-- Storm, shelter and suit on Pink Dunes. While the place is only its landing plate, put a floor there first. Run with: python tools/server_plan.py hazard_b
local Hazards = require(Shared.Config.Hazards)
local A = Hazards.attributes
local storm = Hazards.storms.bySite.pompom_dunes
local function human() return me.Character and me.Character:FindFirstChildOfClass("Humanoid") end
local function alive() local h = human() return h ~= nil and h.Health > 0 end
local function fx() local f = workspace:FindFirstChild("StarPalsClientFx") return f and f:FindFirstChild("Storm") end
local function exposure() return me:GetAttribute(A.exposure) or 0 end

debug("reset") debug("set", "tutorial", 6) debug("gear", "rocket", 1)
debug("set", "site", "pompom_dunes")
debug("place", Vector3.new(3000, 6, 78)) -- far away: the place has to stream in first
local spawnPart = workspace.World:WaitForChild("pompom_dunes", 10):WaitForChild("Spawn", 10)
debug("place", spawnPart.Position + Vector3.new(0, 4, 0))
task.wait(Hazards.graceAfterSpawn + 1)

-- An open place, away from the landing
local open = nil
for radius = 70, 200, 10 do
	for turn = 0, 15 do
		local a = turn / 16 * 2 * math.pi
		local from = spawnPart.Position + Vector3.new(math.cos(a) * radius, 150, math.sin(a) * radius)
		local hit = workspace:Raycast(from, Vector3.new(0, -300, 0))
		if open == nil and hit and hit.Material ~= Enum.Material.Water and hit.Normal.Y > 0.9 then open = hit.Position + Vector3.new(0, 4, 0) end
	end
end
check("H8 open place found", open ~= nil, { at = tostring(open) })

local before = game.Lighting:FindFirstChildOfClass("Atmosphere").Density
debug("storm", 12)
task.wait(1)
check("H9 warning shows", me.PlayerGui.StarPals_Top.TopStack.Danger.Visible, { title = me.PlayerGui.StarPals_Top.TopStack.Danger.Title.Text })
debug("place", open)
task.wait(20)
local grains = fx()
check("H10 the storm is there", grains ~= nil and grains.Grains.Rate > 0 and game.Lighting:FindFirstChildOfClass("Atmosphere").Density > before, { density = game.Lighting:FindFirstChildOfClass("Atmosphere").Density, before = before })
local first = exposure()
check("H11 the meter rises in the open", first > 0.05 and me:GetAttribute(A.danger) == storm.id, { exposure = first })

-- Under a roof
debug("hazardPart", nil, Vector3.new(0, 14, 0), Vector3.new(30, 1, 30))
task.wait(5)
check("H12 a roof helps", exposure() < first and me:GetAttribute(A.danger) == "shelter" and fx().Grains.Rate == 0, { exposure = exposure() })
debug("clearHazards")

-- Without a suit the whole storm kills
debug("storm", 1)
local cause, t0 = nil, os.clock()
local heard = me:GetAttributeChangedSignal(A.diedOf):Connect(function() cause = me:GetAttribute(A.diedOf) or cause end)
while os.clock() - t0 < storm.duration and cause == nil do task.wait(0.2) end
check("H13 the storm kills without a suit", cause == storm.id, { cause = cause, seconds = os.clock() - t0 })
local stop = os.clock() + 15
repeat task.wait(0.2) until (alive() and me:GetAttribute(A.diedOf) == nil) or os.clock() > stop
task.wait(2)
check("H14 back at the landing of the same site", alive() and (me.Character:GetPivot().Position - spawnPart.Position).Magnitude < 40)
heard:Disconnect()

-- The suit
debug("set", "stardust", require(Shared.Config.Gear).byId.suit.tiers[2].price)
debug("kiosk")
task.wait(0.6)
local bought = call("Gear.Buy", "suit")
check("H15 suit bought", bought.ok and bought.level == 1 and me:GetAttribute("SuitLevel") == 1 and debug("get").stardust == 0, bought)
task.wait(1.5)
check("H17 and it is worn", me:GetAttribute("SuitLevel") == 1 and me.Character:FindFirstChild("WornSuit") ~= nil, { level = me:GetAttribute("SuitLevel") })
task.wait(Hazards.graceAfterSpawn)
debug("place", open)
debug("storm", 1)
task.wait(storm.duration + 2)
check("H16 with the suit one storm is survived", alive() and exposure() > 0.5, { exposure = exposure(), health = human().Health })
