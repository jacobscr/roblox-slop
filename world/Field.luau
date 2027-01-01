--!strict
-- What the game needs on open ground, in the look of the outpost: catch spots, signposts with picture signs, sales robots,
-- the lift of air. Names, tags and attributes are the contract of docs/TECHNIK.md, section 7.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Look = require(script.Parent.Look)
local Models = require(script.Parent.Models)
local Place = require(script.Parent.Place)

type Context = Kit.Context
local v3 = Vector3.new
local rgb = Color3.fromRGB

local Field = {}

local INK = rgb(34, 36, 40)
local TEAL, TEAL_NIGHT, TEAL_LIT = rgb(52, 112, 108), rgb(56, 130, 130), rgb(84, 196, 184)
local MOSS = { "glow_moss_a", "glow_moss_b", "glow_moss_c" }

-- Signposts --------------------------------------------------------------------------

-- The three plates of the model signpost, top down: middle of the plate in front of it, and which way it points.
local PLATES = {
	{ at = CFrame.new(-1.45, 8.4, -0.42) * CFrame.Angles(0, math.rad(9), 0), way = -1, size = 1.3 },
	{ at = CFrame.new(1.15, 6.5, -0.42) * CFrame.Angles(0, math.rad(-16), 0), way = 1, size = 1.2 },
	{ at = CFrame.new(-0.75, 4.6, -0.42) * CFrame.Angles(0, math.rad(4), math.rad(-8)), way = -1, size = 1.1 },
}
export type Goal = { icon: string, name: string, x: number, z: number }
local BEHIND = 0.5 -- studs from the front of a plate to its back

-- Icon and one short word on a plate, printed on both sides.
local function picture(parent: Instance, name: string, at: CFrame, size: number, goal: Goal)
	local icons = (require :: any)(ReplicatedStorage.StarPals.Shared.Config.PaintIds).icons
	local width = 2.7
	for index, side in { CFrame.identity, CFrame.new(0, 0, BEHIND) * CFrame.Angles(0, math.pi, 0) } do
		local plate = Kit.carrier(parent, if index == 1 then name else name .. "_Back", at * side, v3(width, size, 0.05))
		local gui = Instance.new("SurfaceGui")
		gui.Name = "PictureGui"
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 64
		gui.LightInfluence = 0.9
		gui.MaxDistance = 70
		local image = Instance.new("ImageLabel")
		image.Name = "Picture"
		image.BackgroundTransparency = 1
		image.Size = UDim2.fromScale(0.8 * size / width, 0.8)
		image.Position = UDim2.fromScale(0.02, 0.1)
		image.Image = icons[goal.icon] or ""
		image.Parent = gui
		local label = Instance.new("TextLabel")
		label.Name = "Title"
		label.BackgroundTransparency = 1
		label.Position, label.Size = UDim2.fromScale(0.86 * size / width, 0.18), UDim2.fromScale(0.96 - 0.86 * size / width, 0.64)
		label.FontFace = Font.fromName("FredokaOne")
		label.Text, label.TextColor3, label.TextScaled = goal.name, INK, true
		label.TextXAlignment = Enum.TextXAlignment.Left
		label.Parent = gui
		gui.Parent = plate
	end
end

-- Every plate takes the goal that lies best in its direction.
local function pictures(context: Context, model: Instance, at: CFrame, goals: { Goal })
	local left = table.clone(goals)
	for index, plate in PLATES do
		local way = (at * plate.at):VectorToWorldSpace(v3(plate.way, 0, 0))
		local best, found = -2, 0
		for number, goal in left do
			local to = (context.origin + v3(goal.x, at.Y, goal.z) - at.Position) * v3(1, 0, 1)
			if way:Dot(to.Unit) > best then
				best, found = way:Dot(to.Unit), number
			end
		end
		if found > 0 and best > 0 then
			picture(model, "Plate_" .. index, at * plate.at, plate.size, left[found])
			table.remove(left, found)
		end
	end
	if #left > 0 then
		Kit.warn(context, "signpost: no board points to " .. left[1].name)
	end
end

function Field.signpost(context: Context, parent: Instance, x: number, z: number, yaw: number, goals: { Goal }): Model
	local at = Place.stand(context, "signpost", x, z, yaw, -0.05)
	local model = Place.model(context, parent, "signpost", at, { near = true }).model
	local pole = Kit.carrier(model, "Solid", at * CFrame.new(0, 4.6, 0), v3(0.8, 9.2, 0.8))
	pole.CanCollide = true
	pictures(context, model, at, goals)
	return model
end

-- Catch spots --------------------------------------------------------------------------

export type Spot = {
	id: string, name: string, x: number, z: number, radius: number, yaw: number, -- where the alien looks
	y: number?, -- floor under something (cave, tree)
	over: number?, -- local height the alien appears at; else on the ground
	sign: { x: number, z: number, y: number? }, -- the counter; it looks at the middle of the spot by itself
	hidden: boolean?,
}

function Field.spot(context: Context, parent: Instance, spot: Spot): (Model, Folder)
	local function floor(x: number, z: number, y: number?): number
		if y == nil then
			return (Kit.ground(context, x, z)).Y - context.origin.Y
		end
		local solid = RaycastParams.new()
		solid.RespectCanCollide = true
		solid.IgnoreWater = true
		local hit = Workspace:Raycast(context.origin + v3(x, y + 4, z), v3(0, -12, 0), solid)
		if hit == nil then
			Kit.warn(context, `{spot.id}: no floor at {x}, {y}, {z}`)
			return y
		end
		return hit.Position.Y - context.origin.Y
	end
	local ground = floor(spot.x, spot.z, spot.y)
	local ceiling = context.ceiling
	if spot.y then
		context.ceiling = spot.y + 5
	end
	local below = (Kit.ground(context, spot.x, spot.z)).Y - context.origin.Y -- a nest in a tree: Kit only knows the ground
	local model, habitat = Kit.spot(context, parent, {
		id = spot.id, name = spot.name, x = spot.x, y = below, z = spot.z, radius = spot.radius, hidden = spot.hidden,
		anchorY = (spot.over or ground) + 0.4, anchorYaw = spot.yaw, accent = TEAL,
		sign = { x = spot.sign.x, y = (Kit.ground(context, spot.sign.x, spot.sign.z)).Y - context.origin.Y, z = spot.sign.z, yaw = 0 },
	})
	context.ceiling = ceiling
	local zone = (model :: any).Zone :: BasePart
	zone.CFrame += v3(0, ground - below, 0)
	for _, dash in (model :: any).Ring:GetChildren() do -- a broken line of small lights, not a candy ring
		dash.Size *= 0.6
		dash.Color = TEAL
		dash:SetAttribute("NightColor", TEAL_NIGHT)
		if spot.y then
			local at = dash.Position - context.origin
			dash.CFrame += v3(0, floor(at.X, at.Z, spot.y) - at.Y, 0)
		end
	end
	-- Instead of painted dashes: patches of moss with tiny glowing caps. The caps keep the name, so they light up like the dashes did.
	local ring = (model :: any).Ring :: Folder
	local moss = Kit.folder(model, "RingMoss")
	for index, dash in ring:GetChildren() do
		local name = MOSS[index % #MOSS + 1]
		local at = CFrame.new(dash.Position - v3(0, 0.05, 0)) * CFrame.Angles(0, index * 2.4, 0)
		local scale = 0.9 + index * 7 % 5 * 0.1
		Models.put(moss, name .. "_leaves", at, scale, { shadow = false, color = Look.now().leaf }).DoubleSided = true
		local caps = Models.put(ring, name .. "_glow", at, scale, { shadow = false, material = Enum.Material.Neon, color = TEAL_LIT })
		caps.Name = dash.Name
		caps:SetAttribute("NightColor", TEAL_LIT)
		dash:Destroy()
	end
	-- the marks over a spot look like tags of the station: dark plate, cream letters, corners barely rounded
	local function flat(label: TextLabel)
		local corner, stroke = label:FindFirstChildOfClass("UICorner"), label:FindFirstChildOfClass("UIStroke")
		if corner then
			corner.CornerRadius = UDim.new(0, 5)
		end
		if stroke then
			stroke.Enabled = false
		end
	end
	local beacon = model:FindFirstChild("Beacon")
	if beacon then
		for _, item in beacon:GetDescendants() do
			if item:IsA("Beam") then
				item.Color = ColorSequence.new(rgb(150, 232, 220))
				item.Width0 *= 0.32
				item.Width1 *= 0.32
			elseif item:IsA("PointLight") then
				item.Color, item.Brightness = rgb(150, 232, 220), 0.6
			elseif item:IsA("TextLabel") and item.Name == "Star" then
				item.BackgroundColor3, item.BackgroundTransparency = INK, 0.2
				item.TextColor3 = rgb(236, 226, 206)
				flat(item)
			elseif item:IsA("TextLabel") and item.Name == "Title" then
				item.BackgroundColor3, item.BackgroundTransparency, item.TextColor3 = INK, 0.2, rgb(236, 226, 206)
				flat(item)
			elseif item:IsA("BillboardGui") and item.Name == "Symbol" then
				item.Size, item.MaxDistance = UDim2.fromOffset(30, 30), 130
			end
		end
	end
	-- The counter of the researchers: its lens watches the spot, its screen shows the chances to whoever stands behind it.
	local post = (model :: any).SignPost :: Model
	local turn = math.deg(math.atan2(spot.sign.x - spot.x, spot.sign.z - spot.z))
	local at = if spot.sign.y then Kit.at(context.origin + v3(spot.sign.x, floor(spot.sign.x, spot.sign.z, spot.sign.y), spot.sign.z), turn)
		else Place.stand(context, "spot_counter", spot.sign.x, spot.sign.z, turn)
	for _, item in post:GetChildren() do
		if item.Name ~= "OddsPrompt" then
			item:Destroy()
		end
	end
	local counter = Place.model(context, post, "spot_counter", at, {})
	counter.model.Name = "Counter"
	local odds = (post :: any).OddsPrompt :: BasePart
	odds.Size, odds.CFrame = v3(2, 1.1, 0.05), counter.anchor("screen") * CFrame.new(0, 0, -0.04)
	for _, item in odds:GetDescendants() do
		if item:IsA("TextLabel") then
			item.Text, item.TextColor3 = "ODDS  %", rgb(150, 232, 220)
		elseif item:IsA("SurfaceGui") then
			item.LightInfluence, item.Brightness, item.MaxDistance = 0.2, 1.4, 60
		end
	end
	local plate = Kit.carrier(post, "Name", counter.anchor("name") * CFrame.new(0, 0, -0.03), v3(2.5, 0.62, 0.05))
	local gui = Kit.sign(plate, "SignGui", "Title", spot.name, INK)
	gui.MaxDistance = 60
	local pole = Kit.carrier(post, "Pole", at * CFrame.new(0, 1.2, 0), v3(0.8, 2.4, 0.8))
	Kit.setPivot(post, pole, at)
	if spot.hidden then
		Kit.hiddenMark(post, spot.id)
	end
	return model, habitat
end

-- Sales robot -----------------------------------------------------------------------------

function Field.bot(context: Context, parent: Instance, name: string, x: number, z: number, yaw: number): Model
	local at = Place.stand(context, "pip_bot", x, z, yaw)
	local model = Kit.model(parent, name)
	model:SetAttribute("KioskKind", "bot")
	local floor = Kit.carrier(model, "Floor", at * CFrame.new(0, 2, 1), v3(3, 4, 3))
	floor.CanCollide = true
	Place.model(context, model, "pip_bot", at, {})
	Kit.prompt(Kit.carrier(model, "SellPrompt", at * CFrame.new(0, 3.6, -3)), { name = "Sell", action = "Sell", object = "Pip Bot", distance = 12 })
	CollectionService:AddTag(model, "Kiosk")
	Kit.setPivot(model, floor, at)
	return model
end

-- Landing stand ----------------------------------------------------------------------------

-- Where a rocket may come down. The tag and the attributes belong to FlightService, the name "LandingPad" to TravelController.
-- `at` = middle of the stand, on top of whatever is under it; the thing itself is invisible.
function Field.pad(context: Context, parent: Instance, name: string, id: string, at: CFrame, radius: number): Model
	local model = Kit.model(parent, name)
	local deck = Instance.new("Part")
	deck.Name = "Deck"
	deck.Shape = Enum.PartType.Cylinder
	deck.Size = v3(1.2, radius * 2, radius * 2)
	deck.CFrame = at * CFrame.new(0, -0.58, 0) * CFrame.Angles(0, 0, math.rad(90))
	deck.Anchored, deck.CanTouch, deck.CastShadow, deck.Transparency = true, false, false, 1
	deck.Parent = model
	Kit.markGround(context, deck)
	Kit.setPivot(model, deck, at)
	model:SetAttribute("PadId", id)
	model:SetAttribute("SiteId", "pompom_meadow")
	CollectionService:AddTag(model, "LandingPad")
	return model
end

-- Lift ---------------------------------------------------------------------------------------

-- A column of warm air out of a ring of stones; it carries a bubble with the player up to `to`.
function Field.lift(context: Context, parent: Instance, id: string, from: Vector3, to: Vector3, secret: string?): Model
	local model = Kit.model(parent, id)
	local height = to.Y - from.Y
	local at = Kit.at(context.origin + from, math.deg(math.atan2(from.X - to.X, from.Z - to.Z)))
	local base = Kit.part(model, "Base", "Upright", v3(7, 1.2, 7), at, rgb(74, 78, 82), { transparency = 1 })
	base.CastShadow = false
	Place.model(context, model, "air_lift", at, {})
	local column = Kit.carrier(model, "Column", at * CFrame.new(0, 1, 0), v3(3.4, 0.4, 3.4))
	local air = Instance.new("ParticleEmitter")
	air.Texture = "rbxasset://textures/particles/smoke_main.dds"
	air.Rate, air.Lifetime, air.Speed = 9, NumberRange.new(4, 6), NumberRange.new(9, 13)
	air.EmissionDirection, air.SpreadAngle = Enum.NormalId.Top, Vector2.new(3, 3)
	air.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.4), NumberSequenceKeypoint.new(1, 5) })
	air.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.15, 0.84), NumberSequenceKeypoint.new(1, 1) })
	air.Color, air.LightInfluence, air.RotSpeed = ColorSequence.new(rgb(214, 236, 232)), 0.9, NumberRange.new(-20, 20)
	air.Parent = column
	model:SetAttribute("Height", height)
	model:SetAttribute("Speed", math.clamp(height / 3, 10, 20))
	local exit = Instance.new("Attachment")
	exit.Name = "LiftExit"
	exit.Parent = base
	exit.WorldPosition = context.origin + to
	if secret then
		model:SetAttribute("SpotId", secret)
		Kit.hiddenMark(model, secret)
	end
	CollectionService:AddTag(model, "BubbleLift")
	Kit.setPivot(model, base, at)
	return model
end

return table.freeze(Field)
