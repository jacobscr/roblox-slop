--!strict
-- Server side of every remote. Names, argument rules and rate limits come from Shared/Net,
-- the transport (rate limit, validation, one call at a time) is LihFolk Net.
-- All remotes are created when this module loads, so a client never waits for a missing one.
-- A "function" handler returns { ok: boolean, error: string?, ... }.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("StarPals"):WaitForChild("Shared")
local Defs = require(Shared:WaitForChild("Net"))
local Types = require(Shared:WaitForChild("Types"))
local Wire = require(ReplicatedStorage:WaitForChild("LihFolk"):WaitForChild("Net"))

type Handler = (Player, ...any) -> ...any

local NUMBER_LIMIT = 1e12 -- also rejects NaN and infinity
local DEFAULT_STRING = 100
local DEFAULT_ITEMS = 200

local NetPort = {}

local handlers: { [string]: Handler } = {}
local pushes: { [string]: Wire.Push } = {}

local T = Wire.T

local function scalar(kind: string, arg: Types.RemoteArg): Wire.Validator
	if kind == "string" then
		return T.string(arg.maxLength or DEFAULT_STRING)
	elseif kind == "integer" then
		return T.integer(arg.min or -NUMBER_LIMIT, arg.max or NUMBER_LIMIT)
	elseif kind == "number" then
		return T.number(arg.min or -NUMBER_LIMIT, arg.max or NUMBER_LIMIT)
	elseif kind == "boolean" then
		return T.boolean
	end
	error(`NetPort: '{arg.name}' has type '{kind}', which a client may not send`)
end

-- Exported for tests.
function NetPort.validator(arg: Types.RemoteArg): Wire.Validator
	local check: Wire.Validator
	if arg.type == "table" then
		local items = arg.items
		assert(items, `NetPort: table '{arg.name}' needs an item type`)
		-- maxLength counts the items here, so the items get the default limits.
		check = T.array(scalar(items, { name = arg.name, type = items }), arg.maxLength or DEFAULT_ITEMS)
	else
		check = scalar(arg.type, arg)
	end
	return if arg.optional then T.optional(check) else check
end

local function answer(def: Types.RemoteDef, player: Player, ...: any): Wire.Result
	local handler = handlers[def.name]
	if not handler then
		return Wire.ok({ ok = false, error = "loading" })
	end
	local reply = handler(player, ...)
	if type(reply) ~= "table" or type(reply.ok) ~= "boolean" then
		warn(`[NetPort] handler of {def.name} must return \{ ok, ... }`)
		return Wire.ok({ ok = false, error = "invalid" })
	end
	return Wire.ok(reply)
end

for _, def in Defs.list do
	if def.direction ~= "C2S" then
		pushes[def.name] = Wire.Push(def.name)
		continue
	end
	local limit = def.rate
	assert(limit, `NetPort: {def.name} needs a rate limit`)
	local rate = { burst = limit.calls, perSecond = limit.calls / limit.per }
	local args: { Wire.Validator } = {}
	for index, arg in def.args do
		args[index] = NetPort.validator(arg)
	end
	if def.kind == "function" then
		Wire.Handle(def.name, {
			rate = rate,
			args = args,
			handler = function(player: Player, ...: any): Wire.Result
				return answer(def, player, ...)
			end,
		})
	else
		Wire.Listen(def.name, {
			rate = rate,
			args = args,
			handler = function(player: Player, ...: any)
				local handler = handlers[def.name]
				if handler then
					handler(player, ...)
				end
			end,
		})
	end
end

function NetPort.on(name: string, handler: Handler)
	local def = Defs.byName[name]
	assert(def and def.direction == "C2S", `NetPort.on: no client remote '{name}'`)
	assert(not handlers[name], `NetPort.on: '{name}' already has a handler`)
	handlers[name] = handler
end

function NetPort.fire(player: Player, name: string, ...: any)
	local push = pushes[name]
	assert(push, `NetPort.fire: no server remote '{name}'`)
	push:Fire(player, ...)
end

function NetPort.fireAll(name: string, ...: any)
	local push = pushes[name]
	assert(push, `NetPort.fireAll: no server remote '{name}'`)
	push:FireAll(...)
end

return NetPort
