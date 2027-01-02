--!nonstrict
-- Studio test helper, installed by tools/server_plan.py --hold or a test run and removed afterwards.
-- Lives in the client's own VM, so it sees the running controllers. Use through ReplicatedStorage.DevClient:
-- Invoke("pilot", "perfect" | "flee" | "off"), Invoke("lure"), Invoke("log"), Invoke("phase"), Invoke("call", module, fn, ...)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

assert(RunService:IsStudio(), "test helper outside Studio")

local StarPals = script.Parent:WaitForChild("StarPals")
local Controllers = StarPals:WaitForChild("Controllers")
local Catch = require(Controllers:WaitForChild("CatchController"))
local Input = require(Controllers:WaitForChild("InputController"))
local State = require(StarPals:WaitForChild("State"))
local Menus = require(StarPals:WaitForChild("UI"):WaitForChild("Menus"))

local pilot = "off"
local log = {}
local t0 = os.clock()

local function note(text)
	table.insert(log, string.format("%6.2f %s", os.clock() - t0, text))
end

Catch.phaseChanged:Connect(function(phase, info)
	note(`phase {phase} rarity={info.rarity} seconds={info.seconds and string.format("%.2f", info.seconds)} quick={info.quick} reason={info.reason}`)
	if pilot ~= "off" and phase == "Greeting" and not info.quick then
		task.delay(0.6, Input.pressPrimary, true)
	elseif phase == "Result" or phase == "Fled" or phase == "Idle" then
		Input.pressPrimary(false)
	end
end)
Catch.moodChanged:Connect(function(mood)
	note(`mood {mood}`)
	if pilot == "perfect" then
		-- a human needs a moment
		task.delay(if mood == "warning" then 0.25 else 0.12, function()
			if Catch.getPhase() == "Beaming" then
				Input.pressPrimary(mood == "curious")
			end
		end)
	end
end)
Catch.holdingChanged:Connect(function(on)
	note(`beam {on}`)
end)
Catch.result:Connect(function(info)
	note(`result {info.caught.a} {info.caught.z} shiny={info.caught.sh} value={info.value} new={info.isNew} perfect={info.perfect} bonus={info.bonus}`)
end)
State.toast:Connect(function(toast)
	note(`toast {toast.kind} {toast.key}`)
end)

local actions = {
	pilot = function(mode)
		pilot = mode
		return pilot
	end,
	lure = function()
		-- An open reveal card takes the press first; a player taps it away, here it closes by itself.
		local limit = os.clock() + 8
		while Menus.isAnyOpen() and os.clock() < limit do
			task.wait(0.1)
		end
		Input.pressPrimary(true)
		task.wait(0.5) -- held until the aim is gold: a short click throws nothing
		Input.pressPrimary(false)
		return Catch.getPhase()
	end,
	phase = function()
		return Catch.getPhase()
	end,
	log = function()
		local text = table.concat(log, "\n")
		table.clear(log)
		return text
	end,
	call = function(path, name, ...)
		local module = StarPals
		for part in string.gmatch(path, "[^/]+") do
			module = module:WaitForChild(part, 3)
		end
		return require(module)[name](...)
	end,
}

local bridge = Instance.new("BindableFunction")
bridge.Name = "DevClient"
bridge.OnInvoke = function(action, ...)
	return actions[action](...)
end
bridge.Parent = ReplicatedStorage
