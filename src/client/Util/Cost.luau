--!strict
-- How much script time a frame loop takes. Only measured in Studio, for tools/liveliness.py;
-- in the published game `wrap` returns the function as it is.

local RunService = game:GetService("RunService")

local Cost = {}

local measured: { [string]: { total: number, worst: number, calls: number } } = {}
local isStudio = RunService:IsStudio()

function Cost.wrap(name: string, step: (number) -> ()): (number) -> ()
	if not isStudio then
		return step
	end
	local entry = { total = 0, worst = 0, calls = 0 }
	measured[name] = entry
	return function(deltaTime: number)
		local from = os.clock()
		step(deltaTime)
		local took = os.clock() - from
		entry.total += took
		entry.worst = math.max(entry.worst, took)
		entry.calls += 1
	end
end

-- Average and worst milliseconds per frame since the last call.
function Cost.read(): { [string]: { average: number, worst: number } }
	local result = {}
	for name, entry in measured do
		result[name] = { average = entry.total / math.max(entry.calls, 1) * 1000, worst = entry.worst * 1000 }
		entry.total, entry.worst, entry.calls = 0, 0, 0
	end
	return result
end

return Cost
