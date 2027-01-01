-- docs/integration/living-world.md, section 10: no wild aliens, shards, capsules, residents and the abuse cases.
debug("set", "tutorial", 6)
local Shards = require(Shared.Config.Shards)
local Residents = require(Shared.Config.Residents)
local controllers = "Controllers/"
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...) return dev:Invoke("call", path, name, ...) end
local function dust() return debug("get").stardust end
local function go(position, wait_)
	debug("place", position)
	task.wait(wait_ or 0.7)
end
local synced
Net.on("Shard.Sync", function(site, list, open) synced = { site = site, list = list, open = open } end)
local function resync()
	synced = nil
	debug("resync")
	local start = os.clock()
	while synced == nil and os.clock() - start < 3 do task.wait() end
	return synced
end
for _, group in ROUNDS do
	if group == "wild" then
		-- Aliens that can be caught do not run around (Config/Life): no zones, no bodies, nothing every frame.
		local Life = require(Shared.Config.Life)
		check("L2 switches", not Life.wildAliens and not Life.alienScenes)
		check("L2 no zones", #debug("tagged", "WildZone", "Species") == 0)
		task.wait(1)
		local scenes, members = client(controllers .. "SceneController", "getCounts")
		check("L2 nothing wild", client(controllers .. "WildlifeController", "getCount") == 0 and scenes == 0 and (members or 0) == 0, { scenes = scenes })
		local cost = client("Util/Cost", "read")
		check("L2 costs nothing", cost.Wildlife == nil and cost.Scene == nil)
		-- The robots: who is near is there, and nobody else.
		local living, strange = 0, {}
		for _, model in game:GetService("CollectionService"):GetTagged("SP_Living") do
			living += 1
			if not (string.find(model.Name, "^Townsfolk_") or string.find(model.Name, "^Resident_") or model.Name == "RocketGuest") then
				table.insert(strange, model.Name)
			end
		end
		check("L2 only robots", living > 0 and #strange == 0, { living = living, strange = strange })
	elseif group == "shards" then
		client(controllers .. "ShardController", "setPopupEnabled", true)
		local home = me.Character:GetPivot().Position
		local all = {}
		local state = resync()
		check("L1 sync", state ~= nil and #state.list > 60 and #state.open == 5, { shards = state and #state.list, capsules = state and #state.open })
		local sunk, high = 0, 0
		local far, near
		for _, shard in state.list do
			local ground = workspace:Raycast(shard.position, Vector3.new(0, -4, 0))
			if (shard.position - home).Magnitude > 60 then far = shard end
		end
		debug("set", "stardust", 0)
		local reply = Net.call("Shard.Collect", { far.id })
		check("A1 far", not reply.ok and reply.error == "far" and dust() == 0, { error = reply.error })
		task.wait(0.6)
		for index, bad in { {}, table.create(13, 1), { "x" }, { 0 / 0 }, "x" } do
			local answer = call("Shard.Collect", bad)
			check("A3 bad " .. index, not answer.ok and (answer.error == "invalid" or (index == 4 and answer.error == "none")), { error = answer.error })
		end
		-- a trail, walked by the real client: the shards come by themselves
		local trail
		for _, point in debug("tagged", "ShardPoint", "Kind") do
			if point.value == "trail" and point.position.Y < 1000 then trail = point break end
		end
		go(trail.position + Vector3.new(0, 3, 0), 1.5)
		local first = dust()
		check("L5 pick up", first > 0, { stardust = first })
		-- the same id twice
		local other = resync().list
		local mine = me.Character:GetPivot().Position
		for _, shard in other do
			if shard.left == nil and (near == nil or (shard.position - mine).Magnitude < (near.position - mine).Magnitude) then near = shard end
		end
		debug("cluster", 8)
		go(me.Character:GetPivot() * Vector3.new(0, 2, -14), 3)
		local after = dust()
		check("L7 cluster", after - first >= 10, { gain = after - first })
		local again = resync()
		local gone = 0
		for _, shard in again.list do
			if shard.left and shard.left > 400 then gone += 1 end
		end
		check("L6 stay away", gone >= 1, { waiting = gone })
	elseif group == "bucket" then
		-- the client stays still at a far place, the test asks by hand
		debug("set", "stardust", 0)
		local spot = me.Character:GetPivot().Position
		me.Character.HumanoidRootPart.Anchored = true
		local spawned = {}
		Net.on("Shard.Spawn", function(_, list) for _, s in list do table.insert(spawned, s.id) end end)
		for _ = 1, 3 do debug("cluster", 24) end
		task.wait(0.5)
		for first = 1, 72, 12 do
			Net.call("Shard.Collect", table.move(spawned, first, math.min(first + 11, #spawned), 1, {}))
			task.wait(0.3)
		end
		check("A4 bucket", dust() <= (30 + 5 * 4) * 4 and dust() >= 60, { stardust = dust(), spawned = #spawned })
		local id = spawned[1]
		local twice = call("Shard.Collect", { id, id })
		check("A2 twice", not twice.ok or #twice.got <= 1, { error = twice.error })
		me.Character.HumanoidRootPart.Anchored = false
	elseif group == "capsules" then
		local state = resync()
		debug("set", "stardust", 0)
		local list = state.open
		table.sort(list, function(a, b) return a.slot < b.slot end)
		go(Vector3.new(-4, 7, 66))
		local far = call("Capsule.Collect", list[1].slot)
		local none = call("Capsule.Collect", 9)
		local bad = call("Capsule.Collect", "1")
		check("A5a A6 capsule", far.error == "far" and none.error == "none" and bad.error == "invalid", { far = far.error, none = none.error, bad = bad.error })
		for index, capsule in list do
			go(capsule.position + Vector3.new(0, 3, 0), 1.6)
			local profile = debug("get")
			local day = profile.capsules.sites.pompom_meadow or 0
			check("L8 capsule " .. index, Shards.hasSlot(day, capsule.slot), { slot = capsule.slot, x = math.floor(capsule.position.X), y = math.floor(capsule.position.Y), z = math.floor(capsule.position.Z) })
		end
		local claimed = call("Capsule.Collect", list[#list].slot)
		check("A5b claimed", claimed.error == "claimed", { error = claimed.error, stardust = dust() })
	elseif group == "residents" then
		experienced()
		debug("set", "residents", {})
		local places = {}
		for _, item in debug("tagged", "Resident", "ResidentId") do places[item.value] = item.position end
		go(Vector3.new(-4, 7, 66))
		check("A7a no quest", call("Resident.Claim", "sprinkles").error == "none")
		check("A9a far", call("Resident.Accept", "sprinkles").error == "far")
		check("A10a none", call("Resident.PickUp", "snorri_pillow").error == "none")
		check("bad ids", call("Resident.Accept", "nobody").error == "invalid" and call("Resident.Claim", 5).error == "invalid" and call("Resident.PickUp", "sprinkles_blumsy").error == "invalid")
		local function beside(id) go(places[id] + Vector3.new(5, 2, 0)) end
		beside("sprinkles")
		local taken = call("Resident.Accept", "sprinkles")
		check("L9 accept", taken.ok and taken.goal == 3, { error = taken.error })
		check("A7b locked", call("Resident.Claim", "sprinkles").error == "locked")
		check("A9b busy", call("Resident.Accept", "sprinkles").error == "busy")
		for index = 1, 3 do
			debug("standAt", "meadow_flowers")
			task.wait(0.5)
			debug("next", "blumsy")
			local result = play("meadow_flowers")
			local state = debug("get").residents.sprinkles
			check("L10 progress " .. index, result.ok and state.progress == index, { error = result.error, progress = state.progress })
		end
		check("A8a claim far", call("Resident.Claim", "sprinkles").error == "far")
		beside("sprinkles")
		debug("set", "stardust", 0)
		local paid = call("Resident.Claim", "sprinkles")
		check("L10 claim", paid.ok and paid.amount == 80 and dust() == 80 and debug("get").treats.star_candy >= 1, { error = paid.error, amount = paid.amount })
		check("A8b A9c again", call("Resident.Claim", "sprinkles").error == "claimed" and call("Resident.Accept", "sprinkles").error == "claimed")
		-- the pillow
		beside("snorri")
		check("L11 accept", call("Resident.Accept", "snorri").ok)
		check("A10b far", call("Resident.PickUp", "snorri_pillow").error == "far")
		local shown, right = 0, nil
		local ResidentQuests = require(Shared.Logic.ResidentQuests)
		local quest = Residents.byId.snorri.quest
		local place = ResidentQuests.placeOf(quest, debug("get").residents.snorri)
		local wrong
		for _, item in debug("tagged", "QuestItem", "Place") do
			if item.value == place then right = item.position else wrong = item.position end
		end
		go(wrong + Vector3.new(0, 4, 0), 1.2)
		check("A10c wrong pillow", call("Resident.PickUp", "snorri_pillow").error == "far")
		go(right + Vector3.new(12, 4, 0), 1.5)
		for _, item in game:GetService("CollectionService"):GetTagged("QuestItem") do
			local body = item:FindFirstChildWhichIsA("BasePart", true)
			if body and body.LocalTransparencyModifier < 0.5 and body.Transparency < 0.5 then shown += 1 end
		end
		check("L11 one pillow visible", shown == 1, { shown = shown })
		go(right + Vector3.new(0, 4, 0), 1.6)
		check("L11 found", debug("get").residents.snorri.progress == 1)
		beside("snorri")
		check("L11 claim", call("Resident.Claim", "snorri").ok)
		-- everybody else can be reached and talks
		for _, id in { "dot", "captain_gill", "professor_cap", "echo" } do
			beside(id)
			local answer = call("Resident.Accept", id)
			check("L9 accept " .. id, answer.ok, { error = answer.error })
		end
	elseif group == "dot" then
		debug("set", "residents", {})
	end
end
