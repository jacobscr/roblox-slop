--!strict
-- Palettes and shared shapes for everything in the Starsea. Edit mode only, like Kit. Models: docs/weltraum/modelle.md.
--
-- WHAT THE CLIENT MOVES. Builders only write attributes; Forms.motion also adds the tag SP_Moving.
-- On a Model they turn it around its pivot, on a part around the part's own frame.
--   Spin        degrees per second around the pivot's Y axis (negative = the other way)
--   Sway        degrees to either side, around the pivot axis SwayAxis ("X", "Y" or "Z", default "Z")
--   SwaySeconds, SwayPhase (0..1)     one period, and where in it the piece starts
--   Bob         studs up and down along the pivot's Y axis, BobSeconds
--   Pulse       0..1: how far a glow fades (transparency) at its darkest, PulseSeconds
--   Scroll      studs per second along the +Z axis of the model's pivot, wraps after ScrollLength
--   Thrust      1 = the size it was built with. Scale Size.Z by the thrust, never move the part: half of every
--               flame is inside the nozzle, so it always starts at the mouth.
-- Shells of a globe have the attribute ShellRadius and never move.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local Kit = require(script.Parent.Parent.Kit)

export type Look = Kit.Look
export type ShapeName = Kit.ShapeName
export type Add = (name: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?) -> Part
export type Motion = {
	spin: number?,
	sway: number?,
	swayAxis: ("X" | "Y" | "Z")?,
	swaySeconds: number?,
	swayPhase: number?,
	bob: number?,
	bobSeconds: number?,
	pulse: number?,
	pulseSeconds: number?,
	scroll: number?,
	scrollLength: number?,
}

local rgb = Color3.fromRGB

local Forms = {}

-- One table per theme. Gold (Kit.GOLD) stays what it is on the ground: only things the player can use.
Forms.SPACE = {
	deep = rgb(34, 28, 78), -- darkest body colour, still brighter than the sky
	night = rgb(58, 50, 118),
	dusk = rgb(96, 84, 172),
	haze = rgb(150, 132, 224),
	rock = rgb(152, 136, 198),
	rockDark = rgb(110, 94, 160),
	rockWarm = rgb(206, 160, 184),
	lamp = rgb(255, 206, 150), -- the warm light of everything that is inhabited
	star = rgb(255, 246, 220),
	rose = rgb(255, 150, 190),
	teal = rgb(110, 226, 220),
}
Forms.POMPOM = {
	base = rgb(255, 178, 204),
	band = rgb(255, 206, 196),
	cream = rgb(255, 240, 224),
	meadow = rgb(126, 220, 198),
	meadowDark = rgb(92, 196, 180),
	dune = rgb(247, 150, 178),
	duneLight = rgb(255, 196, 200),
	lake = rgb(120, 206, 246),
	puffs = { rgb(255, 150, 196), rgb(255, 214, 232), rgb(255, 224, 150), rgb(206, 178, 255) },
	cloud = rgb(255, 250, 246),
	air = rgb(255, 206, 224),
	bubble = rgb(206, 240, 255),
}
Forms.GLIMMER = {
	base = rgb(66, 52, 126),
	land = rgb(92, 76, 164),
	landDark = rgb(50, 40, 104),
	vein = rgb(120, 236, 244),
	veinWarm = rgb(208, 130, 255),
	ice = rgb(222, 244, 252),
	jade = rgb(142, 214, 208),
	crystals = { rgb(146, 112, 255), rgb(196, 160, 255), rgb(104, 208, 244) },
	air = rgb(150, 128, 255),
	aurora = { rgb(120, 255, 200), rgb(104, 226, 240), rgb(178, 128, 255) },
}
Forms.STATION = {
	hull = rgb(255, 246, 236),
	shade = rgb(214, 206, 236),
	trim = rgb(122, 226, 196),
	coral = rgb(255, 138, 128),
	ink = Kit.INK,
	deck = rgb(206, 200, 226),
	deckLight = rgb(236, 230, 246),
	leaf = rgb(126, 214, 160),
	glass = rgb(190, 232, 255),
	window = rgb(255, 214, 158),
}

local SMOOTH_GLASS: Look = { material = Enum.Material.Glass, transparency = 0.6 }
local NEON: Look = { material = Enum.Material.Neon }
Forms.GLASS = SMOOTH_GLASS
Forms.NEON = NEON

function Forms.glow(transparency: number): Look
	return { material = Enum.Material.Neon, transparency = transparency }
end

function Forms.pale(transparency: number): Look
	return { transparency = transparency }
end

-- Models -----------------------------------------------------------------------

-- `far`: always streamed in, for what has to be visible from thousands of studs away.
function Forms.model(parent: Instance, name: string, far: boolean?): Model
	local model = Kit.model(parent, name)
	if far then
		model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	end
	return model
end

-- Kit.part with frames relative to `at`. Nothing casts a shadow unless `shadows` is set: in open space there is
-- nothing for a shadow to fall on.
function Forms.adder(parent: Instance, at: CFrame, shadows: boolean?): Add
	return function(name: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?): Part
		local part = Kit.part(parent, name, shape, size, at * offset, color, look)
		if not shadows then
			part.CastShadow = false
		end
		return part
	end
end

-- Invisible part for tags, seats, prompts and zones. Never solid, never hit by rays.
function Forms.marker(parent: Instance, name: string, at: CFrame, size: Vector3?): Part
	return Kit.carrier(parent, name, at, size)
end

function Forms.motion(instance: Instance, move: Motion)
	instance:SetAttribute("Spin", move.spin)
	instance:SetAttribute("Sway", move.sway)
	instance:SetAttribute("SwayAxis", move.swayAxis)
	instance:SetAttribute("SwaySeconds", move.swaySeconds)
	instance:SetAttribute("SwayPhase", move.swayPhase)
	instance:SetAttribute("Bob", move.bob)
	instance:SetAttribute("BobSeconds", move.bobSeconds)
	instance:SetAttribute("Pulse", move.pulse)
	instance:SetAttribute("PulseSeconds", move.pulseSeconds)
	instance:SetAttribute("Scroll", move.scroll)
	instance:SetAttribute("ScrollLength", move.scrollLength)
	CollectionService:AddTag(instance, "SP_Moving")
end

function Forms.setPivot(model: Model, primary: BasePart, at: CFrame)
	Kit.setPivot(model, primary, at)
end

-- Call last: makes the finished model `scale` times as large around its pivot. Attributes stay as they are.
function Forms.rescale(model: Model, scale: number?)
	if scale and scale ~= 1 then
		model:ScaleTo(scale)
	end
end

-- Frames -----------------------------------------------------------------------

function Forms.turn(x: number, y: number, z: number): CFrame -- degrees
	return CFrame.Angles(math.rad(x), math.rad(y), math.rad(z))
end

-- Latitude and longitude in degrees. (0, 0) is the front (-Z), longitude 90 is +X, latitude 90 is up.
function Forms.direction(latitude: number, longitude: number): Vector3
	local lat, lon = math.rad(latitude), math.rad(longitude)
	return Vector3.new(math.cos(lat) * math.sin(lon), math.sin(lat), -math.cos(lat) * math.cos(lon))
end

-- A frame at `position` whose Y axis is `up`; any direction works. `yaw` in degrees turns it around `up`.
-- Example: up = -Z gives right = Y x -Z = -X, back = right x up = -X x -Z = -Y; a proper rotation.
function Forms.outward(position: Vector3, up: Vector3, yaw: number?): CFrame
	local unit = up.Unit
	local reference = if math.abs(unit.Y) < 0.99 then Vector3.yAxis else Vector3.xAxis
	return CFrame.fromMatrix(position, reference:Cross(unit).Unit, unit) * CFrame.Angles(0, math.rad(yaw or 0), 0)
end

-- A frame in the middle between two points, looking (-Z) from the first to the second.
function Forms.between(from: Vector3, to: Vector3): (CFrame, number)
	local along = to - from
	local up = if math.abs(along.Unit.Y) > 0.99 then Vector3.xAxis else Vector3.yAxis
	return CFrame.lookAt((from + to) / 2, to, up), along.Magnitude
end

-- Points on a circle in the XZ plane: 0 is the front (-Z), 90 is -X. The frame looks outwards.
function Forms.around(degrees: number, radius: number, height: number?): CFrame
	return CFrame.Angles(0, math.rad(degrees), 0) * CFrame.new(0, height or 0, -radius)
end

-- Compound shapes -----------------------------------------------------------------

export type RingSpec = {
	radius: number, -- to the middle of the tube
	tube: number, -- diameter
	segments: number,
	colors: { Color3 }, -- one after the other
	flat: number?, -- height of the tube, makes a flat band of blocks instead of a round tube
	from: number?, -- degrees, default 0
	to: number?, -- default 360
	look: Look?,
}

-- Ring around the Y axis of `at`. Every stretch is as long as the outer edge needs, so the outline is closed
-- and the overlap is on the inside. Example: radius 80, tube 13, 30 segments: 2 * 86.5 * tan(6 deg) = 18.2 studs.
function Forms.ring(add: Add, name: string, at: CFrame, spec: RingSpec): { Part }
	local parts: { Part } = {}
	local from, to = spec.from or 0, spec.to or 360
	local step = (to - from) / spec.segments
	local length = 2 * (spec.radius + spec.tube / 2) * math.tan(math.rad(step / 2))
	for index = 1, spec.segments do
		local frame = at * Forms.around(from + (index - 0.5) * step, spec.radius)
		local color = spec.colors[(index - 1) % #spec.colors + 1]
		local label = string.format("%s_%02d", name, index)
		if spec.flat then
			table.insert(parts, add(label, "Block", Vector3.new(length, spec.flat, spec.tube), frame, color, spec.look))
		else
			table.insert(parts, add(label, "Side", Vector3.new(length, spec.tube, spec.tube), frame, color, spec.look))
		end
	end
	return parts
end

-- Two eyes and a mouth on an ellipsoid, front is -Z of `center`. `asleep` draws closed eyes like the trees and the comet
-- on the ground. `size` is the height of an eye. 9 parts each.
export type FaceSpec = {
	radii: Vector3,
	size: number,
	spread: number, -- from the middle to an eye
	height: number,
	ink: Color3,
	blush: Color3,
	asleep: boolean?,
}
function Forms.face(add: Add, center: CFrame, spec: FaceSpec)
	local radii, size = spec.radii, spec.size
	local function on(name: string, x: number, y: number, roll: number, dims: Vector3, color: Color3, lift: number)
		local inside = math.max(1 - (x / radii.X) ^ 2 - (y / radii.Y) ^ 2, 0.05)
		local place = Vector3.new(x, y, -radii.Z * math.sqrt(inside))
		local normal = (place / (radii * radii)).Unit
		local frame = CFrame.lookAt(place, place + normal) * CFrame.new(0, 0, -lift) * Forms.turn(0, 0, roll)
		add(name, "Egg", dims, center * frame, color)
	end
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local x = spec.spread * side
		if spec.asleep then
			for _, wing in { -1, 1 } do
				local name = `Eye{suffix}{if wing == side then "Outer" else "Inner"}`
				on(name, x + wing * size * 0.42, spec.height + size * 0.1, 30 * wing, Vector3.new(size * 0.7, size * 0.26, size * 0.3), spec.ink, 0)
			end
			on("Lid" .. suffix, x, spec.height, 0, Vector3.new(size * 0.8, size * 0.27, size * 0.3), spec.ink, 0)
		else
			on("Eye" .. suffix, x, spec.height, 0, Vector3.new(size * 0.8, size, size * 0.4), spec.ink, 0)
			local glint = Vector3.new(size * 0.28, size * 0.34, size * 0.2)
			on("Glint" .. suffix, x + size * 0.14, spec.height + size * 0.2, 0, glint, Kit.WHITE, size * 0.16)
		end
		local cheek = Vector3.new(size * 0.95, size * 0.55, size * 0.25)
		on("Blush" .. suffix, x + side * size * 0.85, spec.height - size * 0.75, 0, cheek, spec.blush, 0)
	end
	if spec.asleep then
		on("Mouth", 0, spec.height - size * 0.8, 0, Vector3.one * size * 0.42, spec.ink, 0)
	else
		for _, side in { -1, 0, 1 } do -- a small "U"
			local y = spec.height - size * (if side == 0 then 0.78 else 0.7)
			on(`Smile_0{side + 2}`, side * size * 0.24, y, 32 * side, Vector3.new(size * 0.36, size * 0.15, size * 0.2), spec.ink, 0)
		end
	end
end

-- Carved shapes ------------------------------------------------------------------
-- CSG only where it changes the outline. Every master is made once and then cloned with its own size and colour.
-- When CSG is not available the caller builds its version out of plain parts.

local masters: { [string]: PartOperation } = {}
local failed: { [string]: boolean } = {}

local function rawPart(shape: Enum.PartType, size: Vector3, frame: CFrame): Part
	local part = Instance.new("Part")
	part.Shape = shape
	part.Anchored = true
	part.Size = size
	part.CFrame = frame
	return part
end

function Forms.rawBall(diameter: number, x: number, y: number, z: number): Part
	return rawPart(Enum.PartType.Ball, Vector3.one * diameter, CFrame.new(x, y, z))
end

function Forms.rawBlock(size: Vector3, frame: CFrame): Part
	return rawPart(Enum.PartType.Block, size, frame)
end

export type Carving = {
	adds: () -> { BasePart }, -- joined; the first one lies at the origin and is not turned
	cuts: (() -> { BasePart })?, -- taken away afterwards
	smooth: number, -- edges flatter than this many degrees are shaded round
}

-- The master, or nil if CSG fails. Its CFrame says where its middle lies in the drawing.
function Forms.carving(key: string, spec: Carving): PartOperation?
	local known = masters[key]
	if known then
		return known
	end
	if failed[key] then
		return nil
	end
	local options = {
		CollisionFidelity = Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
	local scrap: { BasePart } = {}
	local ok, result = pcall(function(): PartOperation
		local function combine(first: BasePart, others: { BasePart }, cut: boolean): BasePart
			if #others == 0 then
				return first
			end
			local made = if cut
				then (GeometryService:SubtractAsync(first, others, options) :: any)[1]
				else (GeometryService:UnionAsync(first, others, options) :: any)[1]
			assert(made, "nothing left over")
			table.insert(scrap, made)
			return made
		end
		local parts = spec.adds()
		for _, part in parts do
			table.insert(scrap, part)
		end
		local others = table.clone(parts)
		table.remove(others, 1)
		local whole = combine(parts[1], others, false)
		if spec.cuts then
			local cuts = spec.cuts()
			for _, part in cuts do
				table.insert(scrap, part)
			end
			whole = combine(whole, cuts, true)
		end
		return whole :: PartOperation
	end)
	for _, part in scrap do
		if not ok or part ~= result then
			part:Destroy()
		end
	end
	if not ok then
		failed[key] = true
		warn(`Forms: "{key}" is built from plain parts, CSG failed: {result}`)
		return nil
	end
	local made = result :: PartOperation
	made.UsePartColor = true
	made.SmoothingAngle = spec.smooth
	masters[key] = made
	return made
end

-- Copy of a carved master, `scale` times as large, drawn around `at`.
function Forms.stamp(parent: Instance, name: string, master: PartOperation, scale: Vector3, at: CFrame, color: Color3, look: Look?): PartOperation
	local style: Look = look or {}
	local part = master:Clone()
	part.Name = name
	part.Size = master.Size * scale
	part.CFrame = at * CFrame.new(master.CFrame.Position * scale) * master.CFrame.Rotation
	part.Color = color
	part.Material = style.material or Enum.Material.SmoothPlastic
	part.Transparency = style.transparency or 0
	part.Reflectance = style.reflectance or 0
	part.Anchored = true
	part.CanCollide = style.collide == true
	part.CanQuery = style.collide == true
	part.CanTouch = false
	part.CastShadow = false
	part.Parent = parent
	return part
end

-- Half a ball that hangs under `at`, flat side up. Without CSG three plates that get smaller.
function Forms.bowl(parent: Instance, name: string, at: CFrame, width: number, depth: number, color: Color3)
	local master = Forms.carving("Bowl", {
		smooth = 40,
		adds = function(): { BasePart }
			return { Forms.rawBall(10, 0, 0, 0) }
		end,
		cuts = function(): { BasePart }
			return { Forms.rawBlock(Vector3.new(20, 10, 20), CFrame.new(0, 5, 0)) }
		end,
	})
	if master then
		Forms.stamp(parent, name, master, Vector3.new(width / 10, depth / 5, width / 10), at, color)
		return
	end
	for index, share in { 0.98, 0.84, 0.55 } do
		local size = Vector3.new(width * share, depth / 3, width * share)
		local plate = at * CFrame.new(0, -depth * (index - 0.5) / 3, 0)
		Kit.part(parent, `{name}_0{index}`, "Upright", size, plate, color).CastShadow = false
	end
end

-- The opposite: a dome of glass on top of `at`. Without CSG a whole ball.
function Forms.dome(parent: Instance, name: string, at: CFrame, width: number, height: number, color: Color3, look: Look)
	local master = Forms.carving("Dome", {
		smooth = 40,
		adds = function(): { BasePart }
			return { Forms.rawBall(10, 0, 0, 0) }
		end,
		cuts = function(): { BasePart }
			return { Forms.rawBlock(Vector3.new(20, 10, 20), CFrame.new(0, -5, 0)) }
		end,
	})
	if master then
		Forms.stamp(parent, name, master, Vector3.new(width / 10, height / 5, width / 10), at, color, look)
	else
		Kit.part(parent, name, "Egg", Vector3.new(width, height * 2, width), at, color, look).CastShadow = false
	end
end

-- A crystal: six sides, widest at two thirds, a roof of six slanted faces. Drawn 1 wide and 1 high, foot at y 0.
local function crystalCarving(): Carving
	return {
		smooth = 0,
		adds = function(): { BasePart }
			return { Forms.rawBlock(Vector3.new(10, 10, 10), CFrame.identity) }
		end,
		cuts = function(): { BasePart }
			local cuts: { BasePart } = {}
			for index = 1, 6 do
				local turn = CFrame.Angles(0, math.rad(index * 60), 0)
				-- Side: through radius 3.4 at the foot and 4.7 at y 2; roof: from there to the tip at y 5.
				local lean = math.atan2(4.7 - 3.4, 7)
				local side = turn * CFrame.new(0, -5, -3.4) * CFrame.Angles(-lean, 0, 0) * CFrame.new(0, 0, -15)
				table.insert(cuts, Forms.rawBlock(Vector3.new(30, 60, 30), side))
				local top = 1.2 + index % 3 * 0.7
				local slope = math.atan2(4.7 - 0.5, 5 - top)
				local roof = turn * CFrame.new(0, 5, -0.5) * CFrame.Angles(slope, 0, 0) * CFrame.new(0, 0, -15)
				table.insert(cuts, Forms.rawBlock(Vector3.new(60, 60, 30), roof))
			end
			return cuts
		end,
	}
end

-- One crystal with its foot at `at`, growing along +Y. One part; two without CSG.
function Forms.crystal(parent: Instance, name: string, at: CFrame, width: number, height: number, color: Color3, look: Look?)
	local master = Forms.carving("Crystal", crystalCarving())
	if master then
		-- The master is about 10 high with its foot at y -5; the middle of the drawing moves up by half the height.
		local scale = Vector3.new(width / 9.4, height / 10, width / 9.4)
		Forms.stamp(parent, name, master, scale, at * CFrame.new(0, height / 2, 0), color, look)
		return
	end
	local shaft = at * CFrame.new(0, height * 0.35, 0)
	Kit.part(parent, name, "Block", Vector3.new(width * 0.75, height * 0.7, width * 0.75), shaft, color, look).CastShadow = false
	local tip = at * CFrame.new(0, height * 0.62, 0) * Forms.turn(45, 0, 45)
	Kit.part(parent, name .. "Tip", "Block", Vector3.one * width * 0.72, tip, color, look).CastShadow = false
end

return Forms
