--!strict
-- Signs for what is going on in the Starsea: shoals, comet, Luma, station, races, photo spots, wormholes, and zones the
-- next rocket opens. FlightHud has the signs for gates and pads. At most MAX at once, the important ones first.
-- A shoal shows its species; an unknown one only as a dark shape. A sign outside of the view sits at the screen edge.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Strings = require(Shared.Config.Strings)

local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local SpaceController = require(script.Parent.Parent.Controllers.SpaceController)
local State = require(script.Parent.Parent.State)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local SignRoom = require(script.Parent.SignRoom)
local Thumb = require(script.Parent.Thumb)

local MAX, MAX_SMALL = 4, 3
local SIDE = 150 -- at the sides: the menu buttons stand there
local TOP, BOTTOM = 112, 112 -- units kept free for the HUD and the numbers of the ship
local APART = 62 -- units between two signs at the edge
local PICTURE = 46
local PILL = UDim.new(0.5, 0)
local MIDDLE = Vector2.new(0.5, 0.5)
local HERE = 40 -- studs; so close a sign only stands in the way
-- What the sign says besides its own name.
local LABELS: { [string]: string } = {
	comet = "space.mark.comet",
	ring = "space.mark.ring",
	photo = "space.mark.photo",
	hole = "space.mark.hole",
	buoy = "space.mark.buoy",
	zone = "space.mark.zone",
	shoal = "space.mark.shoal",
}

type Sign = {
	root: Frame,
	picture: Frame,
	thumb: Thumb.Thumb,
	ring: UIStroke?,
	dot: Frame,
	name: TextLabel,
	distance: TextLabel,
	shown: string,
}

local SpaceMarkers = {}

local started = false

local function newSign(parent: Instance): Sign
	local root = Kit.box(parent, { name = "Mark", size = UDim2.fromOffset(0, 40), anchor = MIDDLE })
	root.AutomaticSize = Enum.AutomaticSize.XY
	root.Visible = false
	Kit.fit(root)
	Kit.C.list(root, Enum.FillDirection.Vertical, 1)
	local picture = Kit.box(root, {
		name = "Picture",
		size = UDim2.fromOffset(PICTURE, PICTURE),
		order = 1,
		color = Kit.Color.sunken,
		radius = PILL,
		stroke = 3,
	})
	local thumb = Thumb.new(picture, PICTURE - 8)
	thumb.root.AnchorPoint = MIDDLE
	thumb.root.Position = UDim2.fromScale(0.5, 0.5)
	thumb.root.BackgroundTransparency = 1
	local dot = Kit.box(root, {
		name = "Dot",
		size = UDim2.fromOffset(16, 16),
		order = 1,
		color = Kit.Color.calm,
		radius = PILL,
		stroke = 3,
		strokeColor = Kit.Color.ink,
	})
	return {
		root = root,
		picture = picture,
		thumb = thumb,
		ring = picture:FindFirstChildOfClass("UIStroke"),
		dot = dot,
		name = Kit.text(root, { name = "Name", size = Kit.TextSize.small, order = 2 }),
		distance = Kit.text(root, { name = "Distance", size = Kit.TextSize.small, order = 3, color = Kit.Color.textMid }),
		shown = "",
	}
end

local function textOf(mark: SpaceController.Mark): string
	local alien = if mark.alien then Aliens.byId[mark.alien] else nil
	if alien then
		return if State.isKnown(alien.id) then alien.name else Strings.get("space.mark.shoal")
	elseif mark.locked then
		return `{Kit.iconGlyph("lock")} {mark.name or Strings.get(LABELS.zone)}`
	end
	return mark.name or Strings.get(LABELS[mark.kind] or mark.kind)
end

-- What does not change while a sign stands for the same thing.
local function dress(sign: Sign, mark: SpaceController.Mark)
	local alien = if mark.alien then Aliens.byId[mark.alien] else nil
	local known = alien ~= nil and State.isKnown(alien.id)
	local key = `{mark.kind}:{mark.id}:{known}`
	if sign.shown == key then
		return
	end
	sign.shown = key
	sign.picture.Visible = alien ~= nil
	sign.dot.Visible = alien == nil
	if alien then
		sign.thumb.show(alien, known, false, false, true)
	end
	if sign.ring then
		sign.ring.Color = mark.color
	end
	sign.dot.BackgroundColor3 = if mark.locked then Kit.Color.calm else mark.color
	sign.name.Text = textOf(mark)
end

function SpaceMarkers.start()
	if started then
		return
	end
	started = true
	local gui = Kit.screen("SpaceMarks", Kit.Order.marker, Enum.ScreenInsets.None) -- same pixels as the camera
	gui.Enabled = false
	local signs: { Sign } = {}
	for index = 1, MAX do
		signs[index] = newSign(gui)
	end

	local list: { SpaceController.Mark } = {}
	local function choose()
		local hull = FlightController.getHull()
		list = {}
		if hull == nil then
			return
		end
		local from = hull.Position
		local sorted = table.clone(SpaceController.getMarks())
		table.sort(sorted, function(a: SpaceController.Mark, b: SpaceController.Mark): boolean
			if a.rank ~= b.rank then
				return a.rank < b.rank
			end
			return (a.position - from).Magnitude < (b.position - from).Magnitude
		end)
		local limit = if Kit.isSmall() then MAX_SMALL else MAX
		local count: { [string]: number } = {}
		for _, mark in sorted do
			-- Two of a kind are enough to choose from.
			count[mark.kind] = (count[mark.kind] or 0) + 1
			if #list < limit and count[mark.kind] <= 2 and ((mark.position - from).Magnitude > HERE or mark.kind == "ring") then
				table.insert(list, mark)
			end
		end
	end

	local function draw()
		local camera = Workspace.CurrentCamera
		local hull = FlightController.getHull()
		if camera == nil or hull == nil then
			return
		end
		local view = camera.ViewportSize
		local scale = Kit.getScale()
		local side, top, bottom = SIDE * scale, TOP * scale, BOTTOM * scale
		local middle = Vector2.new(view.X / 2, (top + view.Y - bottom) / 2)
		local half = Vector2.new(math.max(1, view.X / 2 - side), math.max(1, (view.Y - top - bottom) / 2))
		local taken: { Vector2 } = {}
		for index, sign in signs do
			local mark = list[index]
			if mark == nil then
				sign.root.Visible = false
				SignRoom.leave(`mark{index}`)
				continue
			end
			dress(sign, mark)
			local at = camera:WorldToViewportPoint(mark.position)
			local point = Vector2.new(at.X, at.Y)
			local off = point - middle
			local isOut = at.Z <= 0 or math.abs(off.X) > half.X or math.abs(off.Y) > half.Y
			if isOut then
				-- To the border, in the direction in which the player has to turn.
				local way = camera.CFrame:PointToObjectSpace(mark.position)
				local flat = Vector2.new(way.X, -way.Y)
				flat = if flat.Magnitude < 1e-3 then Vector2.new(0, 1) else flat.Unit
				local reach = math.min(half.X / math.max(1e-3, math.abs(flat.X)), half.Y / math.max(1e-3, math.abs(flat.Y)))
				point = middle + flat * reach
				-- The more important sign keeps its place, the next one moves along the border.
				local isSide = math.abs(math.abs(point.X - middle.X) - half.X) < 1
				for _, other in taken do
					if (other - point).Magnitude < APART * scale then
						point = if isSide
							then Vector2.new(point.X, other.Y + (if other.Y > middle.Y then -APART else APART) * scale)
							else Vector2.new(other.X + (if other.X > middle.X then -APART else APART) * scale * 1.6, point.Y)
					end
				end
				table.insert(taken, point)
			end
			sign.root.Position = UDim2.fromOffset(point.X, point.Y)
			sign.root.Visible = true
			local hasRoom = SignRoom.take(`mark{index}`, point.X, point.Y, 10 + index, scale)
			sign.name.Visible = not isOut and hasRoom
			sign.distance.Visible = hasRoom
			local distance = math.floor((mark.position - hull.Position).Magnitude / 10 + 0.5) * 10
			local text = Strings.get("flight.distance", { distance = distance })
			if sign.distance.Text ~= text then
				sign.distance.Text = text
			end
		end
	end

	local frame: RBXScriptConnection? = nil
	local function refresh()
		local wanted = State.isInSpace()
			and FlightController.canSteer()
			and not Menus.isAnyOpen()
			and not CatchView.isCatching(CatchView.get().stage)
		gui.Enabled = wanted
		if wanted and frame == nil then
			choose()
			frame = RunService.PreRender:Connect(draw)
		elseif not wanted and frame then
			frame:Disconnect()
			frame = nil
			for index in signs do
				SignRoom.leave(`mark{index}`)
			end
		end
	end
	SpaceController.marksChanged:Connect(function()
		choose()
		refresh()
	end)
	Menus.changed:Connect(refresh)
	CatchView.changed:Connect(refresh)
	FlightController.stateChanged:Connect(refresh)
end

return SpaceMarkers
