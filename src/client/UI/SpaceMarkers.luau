--!strict
-- Signs for what is going on in the Starsea: shoals, comet, Luma, station, races, photo spots, wormholes, and zones the
-- next rocket opens. FlightHud has the signs for gates and pads. At most MAX at once, the important ones first.
-- A shoal shows its species; an unknown one only as a dark shape. A sign outside of the view sits at the screen edge.
-- SignRoom decides which signs have words; the others are small dots.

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
local PICTURE, DOT, DOT_PLAIN = 46, 16, 8 -- units; the last one is a dot without words
local PILL = Kit.Radius.round
local MIDDLE = Vector2.new(0.5, 0.5)
local OWNER = "space"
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
	local root = Kit.box(parent, { name = "Mark", size = UDim2.new(), anchor = Vector2.new(0.5, 0) })
	root.AutomaticSize = Enum.AutomaticSize.XY
	root.Visible = false
	Kit.fit(root)
	Kit.C.list(root, Enum.FillDirection.Vertical, 1, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	local picture = Kit.box(root, {
		name = "Picture",
		size = UDim2.fromOffset(PICTURE, PICTURE),
		order = 1,
		color = Kit.Color.sunken,
		radius = PILL,
		stroke = 2,
	})
	local thumb = Thumb.new(picture, PICTURE - 8)
	thumb.root.AnchorPoint = MIDDLE
	thumb.root.Position = UDim2.fromScale(0.5, 0.5)
	thumb.root.BackgroundTransparency = 1
	local dot = Kit.box(root, {
		name = "Dot",
		size = UDim2.fromOffset(DOT, DOT),
		order = 1,
		color = Kit.Color.calm,
		radius = PILL,
		stroke = 2,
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

local function nameOf(mark: SpaceController.Mark): string
	local alien = if mark.alien then Aliens.byId[mark.alien] else nil
	if alien then
		return if State.isKnown(alien.id) then alien.name else Strings.get("space.mark.shoal")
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
	if alien then
		sign.thumb.show(alien, known, false, false, true)
	end
	if sign.ring then
		sign.ring.Color = Kit.readable(mark.color)
	end
	sign.dot.BackgroundColor3 = if mark.locked then Kit.Color.calm else Kit.readable(mark.color)
	sign.name.Text = if mark.locked then `{Kit.iconGlyph("lock")} {nameOf(mark)}` else nameOf(mark)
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

	local standing: { [string]: boolean } = {} -- marks that have a sign in this frame
	local function draw()
		local camera = Workspace.CurrentCamera
		local hull = FlightController.getHull()
		if camera == nil or hull == nil then
			return
		end
		local view = camera.ViewportSize
		local scale = Kit.getScale()
		local low = Vector2.new(SIDE, TOP) * scale
		local high = view - Vector2.new(SIDE, BOTTOM) * scale
		table.clear(standing)
		for index, sign in signs do
			local mark = list[index]
			if mark == nil then
				sign.root.Visible = false
				continue
			end
			dress(sign, mark)
			local id = `{mark.kind}:{mark.id}`
			standing[id] = true
			local x, y = SignRoom.spot(camera, mark.position, low, high, gui.AbsolutePosition, scale)
			local distance = (mark.position - hull.Position).Magnitude
			local far = Strings.get("flight.distance", { distance = math.floor(distance / 10 + 0.5) * 10 })
			local look = SignRoom.take(OWNER, id, {
				x = x,
				y = y,
				distance = distance,
				pinned = mark.rank == 0, -- the next ring of a race, a buyer for a full bag
				name = nameOf(mark),
				far = far,
			}, view, scale)
			sign.root.Visible = not look.hidden
			sign.name.Visible, sign.distance.Visible = look.words, look.words
			-- Only a sign with words is worth a picture.
			local isPicture = look.words and mark.alien ~= nil
			sign.picture.Visible, sign.dot.Visible = isPicture, not isPicture
			local size = if isPicture then PICTURE elseif look.words then DOT else DOT_PLAIN
			if not isPicture then
				sign.dot.Size = UDim2.fromOffset(size, size)
			end
			sign.root.Position = UDim2.fromOffset(x, y - size / 2 * scale) -- the dot lies on the target, the words below
			far ..= look.more
			if sign.distance.Text ~= far then
				sign.distance.Text = far
			end
		end
		SignRoom.leave(OWNER, standing)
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
			SignRoom.leave(OWNER)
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
