--!strict
-- Entry point of the UI. Main.client.luau calls start() after the controllers and before the profile request.
-- A part that fails is reported and skipped; the others keep running.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Sites = require(Shared.Config.Sites)
local Value = require(Shared.Logic.Value)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Backpack = require(script.Parent.Backpack)
local Book = require(script.Parent.Book)
local CatchButton = require(script.Parent.CatchButton)
local CatchHud = require(script.Parent.CatchHud)
local CatchView = require(script.Parent.CatchView)
local Celebrate = require(script.Parent.Celebrate)
local DayArc = require(script.Parent.DayArc)
local DangerHud = require(script.Parent.DangerHud)
local Dialogue = require(script.Parent.Dialogue)
local FlightHud = require(script.Parent.FlightHud)
local GroundPanel = require(script.Parent.GroundPanel)
local Hud = require(script.Parent.Hud)
local HudMenu = require(script.Parent.HudMenu)
local Kiosk = require(script.Parent.Kiosk)
local Loading = require(script.Parent.Loading)
local Marker = require(script.Parent.Marker)
local Odds = require(script.Parent.Odds)
local PipGuide = require(script.Parent.PipGuide)
local Prompts = require(script.Parent.Prompts)
local PromptView = require(script.Parent.PromptView)
local RevealCard = require(script.Parent.RevealCard)
local SettingsMenu = require(script.Parent.SettingsMenu)
local SpaceBanner = require(script.Parent.SpaceBanner)
local SpaceHud = require(script.Parent.SpaceHud)
local SpaceMarkers = require(script.Parent.SpaceMarkers)
local StarMap = require(script.Parent.StarMap)
local Tasks = require(script.Parent.Tasks)
local TideClock = require(script.Parent.TideClock)
local Toasts = require(script.Parent.Toasts)
local TravelFade = require(script.Parent.TravelFade)
local TreatMenu = require(script.Parent.TreatMenu)
local WorldHud = require(script.Parent.WorldHud)

-- Listeners before senders: CatchView comes after everything that draws it.
local PARTS: { { name: string, start: () -> () } } = {
	{ name = "Loading", start = Loading.start },
	{ name = "TravelFade", start = TravelFade.start },
	{ name = "Hud", start = Hud.start },
	{ name = "DayArc", start = DayArc.start },
	{ name = "Toasts", start = Toasts.start },
	{ name = "TreatMenu", start = TreatMenu.start },
	{ name = "CatchHud", start = CatchHud.start },
	{ name = "CatchButton", start = CatchButton.start },
	{ name = "FlightHud", start = FlightHud.start },
	{ name = "SpaceBanner", start = SpaceBanner.start }, -- writes into the banner of FlightHud
	{ name = "SpaceHud", start = SpaceHud.start },
	{ name = "SpaceMarkers", start = SpaceMarkers.start },
	{ name = "TideClock", start = TideClock.start },
	{ name = "RevealCard", start = RevealCard.start },
	{ name = "PipGuide", start = PipGuide.start },
	{ name = "Marker", start = Marker.start },
	{ name = "WorldHud", start = WorldHud.start },
	{ name = "DangerHud", start = DangerHud.start },
	{ name = "GroundPanel", start = GroundPanel.start },
	{ name = "Dialogue", start = Dialogue.start },
	{ name = "Kiosk", start = Kiosk.start },
	{ name = "Odds", start = Odds.start },
	{ name = "Book", start = Book.start },
	{ name = "Backpack", start = Backpack.start },
	{ name = "StarMap", start = StarMap.start },
	{ name = "Tasks", start = Tasks.start },
	{ name = "SettingsMenu", start = SettingsMenu.start },
	{ name = "HudMenu", start = HudMenu.start },
	{ name = "Prompts", start = Prompts.start },
	{ name = "PromptView", start = PromptView.start },
	{ name = "CatchView", start = CatchView.start },
}

local PREVIEW_ATTRIBUTE = "StarPalsPreview"
-- Not used in this game. The player list would cover the HUD in the top right corner.
local HIDDEN_CORE_GUI = { Enum.CoreGuiType.Health, Enum.CoreGuiType.Backpack, Enum.CoreGuiType.PlayerList }

local App = {}

local started = false

-- Screenshots in Studio ------------------------------------------------------------
-- The command bar has its own copy of every module, so previews are asked for with an attribute instead:
--   game.Players.LocalPlayer.PlayerGui:SetAttribute("StarPalsPreview", "shy")
-- An unknown name prints the list. "off" returns to the real catch state.

local function sample(rarity: Types.RarityId): Types.AlienDef
	for _, alien in Aliens.list do
		if alien.rarity == rarity then
			return alien
		end
	end
	return Aliens.list[1]
end

local function reveal(rarity: Types.RarityId, isNew: boolean, special: boolean)
	local caught: Types.CaughtAlien =
		{ u = "preview", a = sample(rarity).id, z = "big", sh = special, wv = special and not isNew, t = 0 }
	RevealCard.show({
		catchId = 0,
		spotId = Sites.startSpot,
		caught = caught,
		value = Value.of(caught),
		isNew = isNew,
		isRecord = not isNew,
		perfect = true,
		bonus = Value.perfectBonus(caught),
		quick = false,
		auto = false,
		suspense = 0,
	})
end

local function beam(mood: CatchView.Mood, holding: boolean, progress: number)
	CatchView.preview("beam", mood, holding)
	CatchHud.setPreviewProgress(progress)
end

local PREVIEWS: { [string]: () -> () } = {
	off = function()
		TreatMenu.close()
		CatchButton.forceTouch(false)
		CatchView.endPreview()
	end,
	touch = function()
		CatchButton.forceTouch(true)
	end,
	ready = function()
		CatchView.preview("ready", "curious", false)
	end,
	full = function()
		CatchView.preview("full", "curious", false)
	end,
	curious = function()
		beam("curious", true, 0.4)
	end,
	warning = function()
		beam("warning", true, 0.65)
	end,
	shy = function()
		beam("shy", true, 0.7)
	end,
	line = function()
		reveal("uncommon", false, false)
	end,
	-- The widest line: home, Shiny and a weather variant.
	lineSpecial = function()
		reveal("uncommon", false, true)
	end,
	lineFull = function()
		CatchView.preview("full", "curious", false)
		reveal("uncommon", false, false)
	end,
	shyWait = function()
		beam("shy", false, 0.7)
	end,
	mythic = function()
		reveal("mythic", true, false)
	end,
	new = function()
		reveal("rare", true, true)
	end,
	legendary = function()
		reveal("legendary", true, false)
	end,
	sell = function()
		Kiosk.open("sell", nil)
	end,
	upgrade = function()
		Kiosk.open("upgrade", nil)
	end,
	odds = function()
		Odds.open(State.getSpot() or Sites.startSpot)
	end,
	treats = function()
		TreatMenu.toggle()
	end,
	toasts = function()
		State.showToast("success", "kiosk.sold", { amount = 120 })
		State.showToast("info", "common.soon")
		State.showError("full")
		State.showError("full")
	end,
	catchToasts = function()
		State.showToast("info", "common.soon")
		State.showError("full")
		beam("curious", true, 0.4)
		task.wait(0.2)
		State.showToast("success", "kiosk.sold", { amount = 120 })
	end,
	announce = function()
		local alien = sample("legendary")
		State.announced:Fire({ player = (Players.LocalPlayer :: Player).DisplayName, alien = alien.id, rarity = alien.rarity, z = "normal" })
	end,
	travelGlimmer = function()
		TravelFade.out("glimmer_lake")
		TravelFade.back()
	end,
	book = Book.open,
	pack = Backpack.open,
	map = StarMap.open,
	tasks = Tasks.open,
	settings = SettingsMenu.open,
	party = function()
		Celebrate.show({ glyph = "gift", title = "Your gift!", items = { { glyph = "stardust", text = "50" }, { glyph = "speedy_snack", text = "Speedy Snack ×3" } } })
	end,
	travel = function()
		TravelFade.out("pompom_dunes")
		TravelFade.back()
	end,
}

function App.debugShow(name: string)
	if not RunService:IsStudio() then
		return
	end
	local preview = PREVIEWS[name]
	if preview then
		task.spawn(preview)
		return
	end
	local names: { string } = {}
	for id in PREVIEWS do
		table.insert(names, id)
	end
	table.sort(names)
	print(`[StarPals] previews: {table.concat(names, ", ")}`)
end

-- Clearing the attribute afterwards lets the same name be asked for twice in a row.
local function listenForPreviews()
	local playerGui = (Players.LocalPlayer :: Player):WaitForChild("PlayerGui")
	playerGui:GetAttributeChangedSignal(PREVIEW_ATTRIBUTE):Connect(function()
		local name = playerGui:GetAttribute(PREVIEW_ATTRIBUTE)
		if type(name) == "string" then
			playerGui:SetAttribute(PREVIEW_ATTRIBUTE, nil)
			App.debugShow(name)
		end
	end)
end

function App.start()
	if started then
		return
	end
	started = true
	for _, kind in HIDDEN_CORE_GUI do
		StarterGui:SetCoreGuiEnabled(kind, false)
	end
	for _, part in PARTS do
		local good, problem = pcall(part.start)
		if not good then
			warn(`[StarPals] UI/{part.name} failed: {tostring(problem)}`)
		end
	end
	if RunService:IsStudio() then
		listenForPreviews()
	end
end

return App
