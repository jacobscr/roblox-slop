-- Shared head of every test part (runs in the client during a playtest).
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage")
local me = Players.LocalPlayer
local Net = require(me.PlayerScripts:WaitForChild("StarPals"):WaitForChild("Net"))
local Shared = RS.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Value = require(Shared.Logic.Value)
local bridge = RS:WaitForChild("DevBridge", 10)
local lines = {}

local function debug(action, ...)
	return bridge:InvokeServer(action, ...)
end
local function show(value)
	if type(value) ~= "table" then
		return tostring(value)
	end
	local parts = {}
	for key, item in value do
		if type(item) ~= "table" then
			table.insert(parts, `{key}={tostring(item)}`)
		end
	end
	table.sort(parts)
	return "{" .. table.concat(parts, " ") .. "}"
end
local function check(id, good, detail)
	table.insert(lines, `{if good then "PASS" else "FAIL"} {id} {if detail == nil then "" else show(detail)}`)
end
local function call(name, ...)
	task.wait(0.65)
	return Net.call(name, ...)
end
local function fire(name, ...)
	task.wait(0.55)
	Net.fire(name, ...)
	task.wait(0.35)
end
-- A catch left over from the last block, or from the real client's Auto Catch, would answer "busy".
local function closeOpen()
	local open = call("Catch.Begin", "meadow_flowers")
	if open.token then
		call("Catch.Finish", open.token, {})
	end
end
local function fresh(spotId)
	closeOpen()
	debug("reset")
	if spotId then
		debug("standAt", spotId)
	end
	task.wait(0.6)
end
local function perfectInputs(plan)
	local inputs = {}
	for _, s in plan.segments do
		if s.mood == "curious" then
			table.insert(inputs, s.start)
			table.insert(inputs, s.stop)
		end
	end
	return inputs
end
local function finish(b, inputs, remote)
	task.wait(b.lureTime)
	for _ = 1, 40 do
		local f = if remote then Net.call(remote, b.token) else Net.call("Catch.Finish", b.token, inputs)
		if f.error ~= "early" and f.error ~= "rate" then
			return f
		end
		task.wait(math.max(0.6, f.wait or 0))
	end
	return { ok = false, error = "test gave up" }
end
local function play(spotId)
	local b = call("Catch.Begin", spotId)
	if not b.ok then
		return b, b, {}
	end
	local inputs = perfectInputs(b.plan)
	if b.quick then
		return finish(b, nil, "Catch.Quick"), b, inputs
	end
	return finish(b, inputs), b, inputs
end
local function experienced()
	debug("set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 })
end
