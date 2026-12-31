--!strict
-- Turns the proximity prompts of the world into windows. A prompt is recognised by its name or its texts,
-- so the world builder only has to call it "Sell", "Upgrade", "Odds", "Star Map" or "Alien Book".

local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Sites = require(Shared.Config.Sites)

local State = require(script.Parent.Parent.State)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local Book = require(script.Parent.Book)
local CatchView = require(script.Parent.CatchView)
local Kiosk = require(script.Parent.Kiosk)
local Odds = require(script.Parent.Odds)
local StarMap = require(script.Parent.StarMap)

local Prompts = {}

-- Where the kiosk stands, and whether it is one of the small robots that only buy aliens.
local function kioskOf(prompt: ProximityPrompt): (Vector3?, boolean)
	local node: Instance? = prompt.Parent
	while node and node ~= workspace do
		if node:HasTag("Kiosk") and node:IsA("PVInstance") then
			return node:GetPivot().Position, node:GetAttribute("KioskKind") == "bot" -- the server measures from here as well
		end
		node = node.Parent
	end
	local parent = prompt.Parent
	return if parent and parent:IsA("BasePart") then parent.Position else nil, false
end

local function spotOf(prompt: ProximityPrompt): string?
	local node: Instance? = prompt
	while node and node ~= workspace do
		local id = node:GetAttribute("SpotId")
		if type(id) == "string" and Sites.spots.byId[id] then
			return id
		elseif Sites.spots.byId[node.Name] then
			return node.Name
		end
		node = node.Parent
	end
	return State.getSpot()
end

local ACTIONS: { [string]: (prompt: ProximityPrompt) -> () } = {
	sell = function(prompt: ProximityPrompt)
		local position, onlySells = kioskOf(prompt)
		Kiosk.open("sell", position, onlySells)
	end,
	upgrade = function(prompt: ProximityPrompt)
		Kiosk.open("upgrade", (kioskOf(prompt)))
	end,
	odds = function(prompt: ProximityPrompt)
		local spotId = spotOf(prompt)
		if spotId then
			Odds.open(spotId)
		end
	end,
	starmap = StarMap.open,
	alienbook = Book.open,
	openalienbook = Book.open,
}
ACTIONS.openkiosk = ACTIONS.sell

-- "Star Map" -> "starmap"
local function normalise(text: string): string
	local clean = string.gsub(string.lower(text), "[^%w]", "")
	return clean
end

function Prompts.start()
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
		local action = ACTIONS[normalise(prompt.Name)]
			or ACTIONS[normalise(prompt.ActionText)]
			or ACTIONS[normalise(prompt.ObjectText)]
		if action and not TravelController.isTravelling() and not CatchView.isCatching(CatchView.get().stage) then
			action(prompt)
		end
	end)
end

return Prompts
