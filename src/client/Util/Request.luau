--!strict
-- Safe wrapper around Net.call: never errors, never hangs, always returns { ok: boolean, error: string?, ... }.
-- Net.luau is written on the owner's PC. Contract: Net.call(name, ...) yields and returns the server reply.

local Net = require(script.Parent.Parent.Net) :: any

export type Reply = { [string]: any }

local DEFAULT_TIMEOUT = 10

local Request = {}

local function failure(code: string): Reply
	return { ok = false, error = code }
end

-- Like call, with an explicit time limit in seconds. A late reply is dropped.
function Request.callWithTimeout(timeout: number, name: string, ...: any): Reply
	local arguments = table.pack(...)
	local thread = coroutine.running()
	local finished = false
	local waiting = false
	local reply: Reply = failure("invalid")

	local function finish(value: Reply)
		if finished then
			return
		end
		finished = true
		reply = value
		if waiting then
			task.spawn(thread)
		end
	end

	task.spawn(function()
		local good, value = pcall(Net.call, name, table.unpack(arguments, 1, arguments.n))
		if not good then
			warn(`[StarPals] {name} failed: {tostring(value)}`)
			finish(failure("invalid"))
		elseif type(value) ~= "table" then
			warn(`[StarPals] {name} returned {typeof(value)} instead of a table`)
			finish(failure("invalid"))
		else
			finish(value)
		end
	end)

	if not finished then
		waiting = true
		-- If the reply comes first this timer still fires once and does nothing.
		task.delay(timeout, function()
			if not finished then
				warn(`[StarPals] {name} timed out after {timeout} s`)
				local late = failure("invalid")
				late.timedOut = true
				finish(late)
			end
		end)
		coroutine.yield()
	end
	return reply
end

function Request.call(name: string, ...: any): Reply
	return Request.callWithTimeout(DEFAULT_TIMEOUT, name, ...)
end

return table.freeze(Request)
