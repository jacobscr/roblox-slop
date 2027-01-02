--!strict
-- The panel for everything that can kill: a storm on its way, air under water, time left in bad weather, and the health
-- once it goes down. First place in the stack at the top. The edge of the screen takes the colour of the danger.
-- Nothing blinks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Hazards = require(Shared.Config.Hazards)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)

local HazardController = require(script.Parent.Parent.Controllers.HazardController)
local State = require(script.Parent.Parent.State)
local Kit = require(script.Parent.Kit)

local C = Kit.C
local BAR_HEIGHT = 12
local SMOOTH = 0.25 -- a little longer than one step of the server
local WATER = Color3.fromRGB(122, 200, 236)
local LAVA = Color3.fromRGB(255, 122, 62)
local HULL = Color3.fromRGB(255, 150, 70)
local EDGE = 0.22 -- share of the screen
local EDGE_MAX = 0.6 -- of the colour at the rim

type Look = {
	title: string,
	hint: string,
	color: Color3,
	left: number?, -- the upper bar, 1 = full
	edge: number, -- 0..1
}

local DangerHud = {}

local function newBar(parent: Instance, name: string, order: number): (Frame, Frame)
	local track = Kit.box(parent, {
		name = name,
		size = UDim2.new(1, 0, 0, BAR_HEIGHT),
		order = order,
		color = Kit.Color.sunken,
		radius = Kit.Radius.round,
	})
	local fill = Kit.box(track, { name = "Fill", color = Kit.Color.good, radius = Kit.Radius.round })
	return track, fill
end

-- Four strips that fade towards the middle.
local function newEdge(): (Color3, number) -> ()
	local gui = Kit.screen("DangerEdge", Kit.Order.marker - 1, Enum.ScreenInsets.None)
	local strips: { Frame } = {}
	local places: { [string]: { size: UDim2, anchor: Vector2, turn: number } } = {
		Top = { size = UDim2.fromScale(1, EDGE), anchor = Vector2.new(0, 0), turn = 90 },
		Bottom = { size = UDim2.fromScale(1, EDGE), anchor = Vector2.new(0, 1), turn = 270 },
		Left = { size = UDim2.fromScale(EDGE * 0.6, 1), anchor = Vector2.new(0, 0), turn = 0 },
		Right = { size = UDim2.fromScale(EDGE * 0.6, 1), anchor = Vector2.new(1, 0), turn = 180 },
	}
	for name, place in places do
		local strip = Kit.box(gui, {
			name = name,
			size = place.size,
			anchor = place.anchor,
			position = UDim2.fromScale(place.anchor.X, place.anchor.Y),
			color = Color3.new(1, 1, 1),
		})
		local gradient = Instance.new("UIGradient")
		gradient.Rotation = place.turn
		gradient.Transparency = NumberSequence.new(0, 1)
		gradient.Parent = strip
		strip.BackgroundTransparency = 1
		table.insert(strips, strip)
	end
	return function(color: Color3, strength: number)
		for _, strip in strips do
			strip.BackgroundColor3 = color
			Kit.fade(strip, SMOOTH, { BackgroundTransparency = 1 - EDGE_MAX * math.clamp(strength, 0, 1) })
		end
	end
end

local function lookOf(view: HazardController.View): Look?
	local danger, storm = view.danger, view.storm
	local site = Sites.byId[State.getSite()]
	if view.strain and site and site.ship then
		return {
			title = site.ship.danger,
			hint = Strings.get(if view.strain > 0 then "flight.strain.hint" else "flight.strain.above", { part = site.ship.part }),
			color = HULL,
			left = 1 - view.strain,
			edge = view.strain,
		}
	elseif danger == "lava" then
		return { title = Strings.get("hazard.lava"), hint = Strings.get("hazard.lava.hint"), color = LAVA, edge = 1 }
	elseif view.air < 1 then
		return {
			title = Strings.get("hazard.water"),
			hint = if danger ~= "water"
				then ""
				elseif view.air <= 0 then Strings.get("hazard.hurt")
				else Strings.get("hazard.water.hint"),
			color = WATER,
			left = view.air,
			edge = 1 - view.air,
		}
	end
	local active = storm ~= nil and storm.phase == "active"
	local def = if danger then Hazards.byId[danger] else nil
	if def then
		local isStorm = storm ~= nil and active and storm.def.id == def.id
		return {
			title = if isStorm and storm
				then Strings.get("hazard.storm", { name = def.name, time = Format.time(storm.left) })
				else def.name,
			hint = if view.exposure >= 1
				then Strings.get("hazard.hurt")
				else Strings.get(if def.roof then "hazard.roof" else "hazard.leave"),
			color = def.color,
			left = 1 - view.exposure,
			edge = view.exposure,
		}
	elseif storm and storm.phase ~= "calm" then
		return {
			title = if active
				then Strings.get("hazard.storm", { name = storm.def.name, time = Format.time(storm.left) })
				else Strings.get("hazard.warning", { name = storm.def.name, time = Format.time(storm.nextIn) }),
			hint = Strings.get(if active then "hazard.shelter" else "hazard.warning.hint"),
			color = storm.def.color,
			left = if view.exposure > 0 then 1 - view.exposure else nil,
			edge = view.exposure,
		}
	elseif view.exposure > 0 or danger == "shelter" then
		return {
			title = Strings.get("hazard.shelter"),
			hint = "",
			color = Kit.Color.good,
			left = 1 - view.exposure,
			edge = 0,
		}
	end
	return nil
end

function DangerHud.start()
	local root = Kit.box(Kit.topStack(), {
		name = "Danger",
		size = UDim2.new(1, 0, 0, 0),
		order = -1,
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	root.AutomaticSize = Enum.AutomaticSize.Y
	root.Visible = false
	Kit.glass(root, 0.08)
	local border = C.outline(root, 2, Kit.Color.line)
	C.pad(root, 7, 12, 9, 12)
	C.list(root, Enum.FillDirection.Vertical, 4, Enum.HorizontalAlignment.Left)
	local motion = Kit.motionScale(root)
	local title = Kit.text(root, { name = "Title", size = 20, order = 1, maxWidth = 300 })
	local hint = Kit.text(root, { name = "Hint", size = Kit.TextSize.body, order = 2, maxWidth = 300 })
	local leftTrack, leftFill = newBar(root, "Left", 3)
	local healthTrack, healthFill = newBar(root, "Health", 4)
	healthFill.BackgroundColor3 = Kit.Color.bad
	local drawEdge = newEdge()

	local shown = "" -- title without the time: pops only for something new
	local edgeColor = Kit.Color.bad
	HazardController.changed:Connect(function(view: HazardController.View)
		local look: Look? = lookOf(view)
		root.Visible = look ~= nil and view.health > 0
		if look == nil then
			shown = ""
			drawEdge(edgeColor, 0)
			return
		end
		title.Text = look.title
		title.TextColor3 = Kit.readable(look.color)
		hint.Text = look.hint
		hint.Visible = look.hint ~= ""
		border.Color = look.color
		leftTrack.Visible = look.left ~= nil
		if look.left then
			leftFill.BackgroundColor3 = look.color
			Kit.fade(leftFill, SMOOTH, { Size = UDim2.fromScale(look.left, 1) }, Enum.EasingStyle.Linear)
		end
		healthTrack.Visible = view.health < 1
		Kit.fade(healthFill, SMOOTH, { Size = UDim2.fromScale(view.health, 1) }, Enum.EasingStyle.Linear)
		edgeColor = look.color
		drawEdge(look.color, if view.health > 0 then math.max(look.edge * 0.7, if look.edge >= 1 then 1 else 0) else 0)

		local key = `{view.danger}|{look.hint}`
		if key ~= shown then
			shown = key
			Kit.bump(motion, 1.1)
		end
	end)
end

return DangerHud
