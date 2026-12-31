--!strict
local Shared = script.Parent.Parent
local Defaults = require(Shared.Logic.Defaults)
local Signal = require(Shared.Signal)
local Sites = require(Shared.Config.Sites)

return function(t: any)
	-- Signal.
	local signal: Signal.Signal<number> = Signal.new()
	local sum, onceCount = 0, 0
	local connection = signal:Connect(function(value: number)
		sum += value
	end)
	signal:Once(function(_value: number)
		onceCount += 1
	end)
	signal:Fire(2)
	signal:Fire(3)
	t.eq(sum, 5, "handler gets every value")
	t.eq(onceCount, 1, "Once runs once")
	connection:Disconnect()
	connection:Disconnect()
	signal:Fire(10)
	t.eq(sum, 5, "no calls after Disconnect")

	local waited = 0
	task.spawn(function()
		waited = signal:Wait()
	end)
	signal:Fire(7)
	t.eq(waited, 7, "Wait returns the fired value")

	signal:Connect(function(value: number)
		sum += value
	end)
	signal:Destroy()
	signal:Fire(1)
	t.eq(sum, 5, "no calls after Destroy")

	-- Defaults.
	local one, two = Defaults.profile(), Defaults.profile()
	t.ok(one ~= two and one.gear ~= two.gear and one.backpack ~= two.backpack, "profiles share no tables")
	t.ok(Sites.byId[one.site] ~= nil, "start site exists")
	t.eq(one.tutorial, 1, "tutorial starts at 1")

	local old: any = { stardust = 42, gear = { beamer = 3 }, settings = { tapToggle = true }, treats = { moon_cake = 2 } }
	Defaults.fill(old)
	t.ok(old.stardust == 42 and old.gear.beamer == 3 and old.settings.tapToggle == true, "fill keeps old values")
	t.ok(old.treats.moon_cake == 2, "fill keeps maps")
	t.ok(old.gear.rocket == 0 and old.fleeStreak == 0 and old.gift.count == 0 and #old.quests.list == 0, "fill adds missing keys")
end
