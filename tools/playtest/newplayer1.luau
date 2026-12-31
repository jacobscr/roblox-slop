-- A brand-new player plays the first ten minutes: walks, lures, holds, sells, buys the next beamer.
-- No debug help except reading the profile. Walking uses the real Humanoid, prompts the real ProximityPrompt.
local ProximityPromptService = game:GetService("ProximityPromptService")
local dev = RS:WaitForChild("DevClient", 10)
local began = os.clock()
local function stamp(text)
	table.insert(lines, string.format("%6.1f s  %s", os.clock() - began, text))
end
local function guide(name, ...)
	return dev:Invoke("call", "Controllers/GuideController", name, ...)
end
local function walk(goal, stopAt)
	local humanoid = me.Character:FindFirstChildOfClass("Humanoid")
	local root = me.Character.HumanoidRootPart
	local from = os.clock()
	while os.clock() - from < 25 do
		local flat = (goal - root.Position) * Vector3.new(1, 0, 1)
		if flat.Magnitude < stopAt then
			humanoid:MoveTo(root.Position)
			return os.clock() - from
		end
		humanoid:MoveTo(goal)
		task.wait(0.1)
	end
	return nil
end
local triggered = {}
ProximityPromptService.PromptTriggered:Connect(function(prompt)
	table.insert(triggered, prompt.ActionText)
end)
local function usePrompt(word)
	for _, prompt in workspace.World.pompom_meadow:GetDescendants() do
		if prompt:IsA("ProximityPrompt") and string.find(string.lower(prompt.ActionText .. prompt.Name), word) then
			prompt:InputHoldBegin()
			task.wait(prompt.HoldDuration + 0.3)
			prompt:InputHoldEnd()
			return prompt
		end
	end
	return nil
end
local start = debug("get")
check("new profile", start.tutorial == 1 and start.stardust == 0 and #start.backpack == 0, { step = start.tutorial, dust = start.stardust })
check("text 1", guide("getTextKey") == "guide.1")
local target = guide("getTarget")
check("arrow to the flower patch", target ~= nil and target.id == "meadow_flowers")
local seconds = walk(target.position, 10)
check("walked to the spot", seconds ~= nil, seconds and string.format("%.1f s", seconds) or "stuck")
task.wait(2)
check("step 2 lure", debug("get").tutorial == 2)

dev:Invoke("pilot", "perfect")
local function catchOne()
	dev:Invoke("lure")
	local t = os.clock()
	repeat
		task.wait(0.2)
	until (dev:Invoke("phase") == "Idle" and os.clock() - t > 2) or os.clock() - t > 40
end
catchOne()
local first = debug("get")
stamp("first catch done")
check("first alien", #first.backpack == 1, first.backpack[1])
check("step 4 sell", first.tutorial == 4, { step = first.tutorial })
target = guide("getTarget")
check("arrow to the kiosk", target ~= nil and target.kind == "kiosk")
local rounds = 1
local function worth()
	local profile = debug("get")
	return profile.stardust + Value.total(profile.backpack)
end
local function kiosk()
	local place = workspace.World.pompom_meadow.Kiosk:GetPivot() * CFrame.new(0, 0, -9)
	return walk(place.Position, 3)
end
seconds = kiosk()
check("walked to the kiosk", seconds ~= nil, seconds and string.format("%.1f s", seconds) or "stuck")
task.wait(1.2) -- a prompt only reacts once it is on screen
check("sell prompt", usePrompt("sell") ~= nil and #triggered == 1, { prompts = #triggered })
task.wait(0.5)
check("kiosk window opens", dev:Invoke("call", "UI/Windows", "isOpen", "Kiosk"))
dev:Invoke("call", "UI/Windows", "close", "Kiosk")
local sold = call("Inv.SellAll")
check("sold", sold.ok, sold)
check("step 5 buy", debug("get").tutorial == 5)
stamp("first sale done")
while worth() < 60 and rounds < 12 do
	if rounds == 1 then
		check("text says catch more", guide("getTextKey") == "guide.more")
		walk(guide("getTarget").position, 10)
		task.wait(0.8)
	end
	catchOne()
	rounds += 1
end
stamp(`{rounds} catches, worth {worth()}`)
check("back to the kiosk", kiosk() ~= nil)
if #debug("get").backpack > 0 then
	call("Inv.SellAll")
end
local bought = call("Gear.Buy", "beamer")
check("bought the next beamer", bought.ok, bought)
local final = debug("get")
check("tutorial finished", final.tutorial == 6, { step = final.tutorial, dust = final.stardust, beamer = final.gear.beamer })
stamp("beamer bought")
dev:Invoke("pilot", "off")
-- something for the rejoin check that is not the default
RS:SetAttribute("Expected", final.stardust)
