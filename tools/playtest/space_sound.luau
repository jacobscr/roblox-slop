-- Does the engine ever fall silent? Four and a half minutes in the air and in space, the loudness of every layer read four times a second.
local silent, longest, samples, loudest, low = 0, 0, 0, 0, math.huge
local used = {}
local function listen(seconds, where)
	local till, since = os.clock() + seconds, nil
	while os.clock() < till do
		local sum = 0
		for name, volume in dev:Invoke("call", "Controllers/FlightSoundController", "getLevels") do
			sum += volume
			used[name] = math.max(used[name] or 0, volume)
		end
		samples += 1
		loudest, low = math.max(loudest, sum), math.min(low, sum)
		if sum <= 0.001 then
			since = since or os.clock()
			silent += 1
			longest = math.max(longest, os.clock() - since)
		else
			since = nil
		end
		if where == "site" then -- round and round over the meadow
			flight("setTouchSteer", Vector2.new(0.35, math.sin(os.clock() * 0.3) * 0.15))
		end
		task.wait(0.25)
	end
end
for _, item in CollectionService:GetTagged("LandingPad") do
	if item:GetAttribute("PadId") == "LandingPad" then
		debug("place", item:GetPivot().Position + Vector3.new(8, 5, 0))
	end
end
task.wait(1)
flight("board", "LandingPad")
check("F1 in the air", waitState("SiteFlight", 12))
task.wait(1.5)
listen(130, "site")
check("F2 over the meadow never silent", silent == 0, { silent = silent, longest = longest, low = low, loudest = loudest, state = flight("getState") })
flight("setTouchSteer", nil)
flight("press", "space")
check("F3 in space", waitState("SpaceFlight", 30))
task.wait(2)
silent, longest, low = 0, 0, math.huge
listen(100, "space")
check("F4 standing still in space never silent", silent == 0, { silent = silent, longest = longest, low = low, loudest = loudest })
check("F5 layers that played", true, used)
