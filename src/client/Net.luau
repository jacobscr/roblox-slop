--!strict
-- Client side of every remote in Shared/Net.
-- call: "function" remotes yield and return { ok, error?, ... }, "event" remotes return nil at once.
-- error is always a code with a text at Strings "error.<code>".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("StarPals"):WaitForChild("Shared")
local Defs = require(Shared:WaitForChild("Net"))
local Wire = require(ReplicatedStorage:WaitForChild("LihFolk"):WaitForChild("Net"))

local ERRORS: { [string]: string } = { TooFast = "rate", Busy = "rate" } -- everything else is "invalid"

local Net = {}

function Net.call(name: string, ...: any): any
	local def = Defs.byName[name]
	assert(def and def.direction == "C2S", `Net.call: no client remote '{name}'`)
	if def.kind == "event" then
		Wire.Send(name, ...)
		return nil
	end
	local result = Wire.Request(name, ...)
	if result.ok then
		return result.data
	end
	return { ok = false, error = ERRORS[result.code] or "invalid" }
end

function Net.on(name: string, handler: (...any) -> ()): RBXScriptConnection
	local def = Defs.byName[name]
	assert(def and def.direction ~= "C2S", `Net.on: no server remote '{name}'`)
	return Wire.On(name, handler)
end

return Net
