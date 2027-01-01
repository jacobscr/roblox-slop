--!strict
-- Bodies for aliens that are only decor and are moved by a script: scenes, tram passengers, rocket guests.
-- Built by AlienModels like the wild aliens, kept in a pool per species, drawn with one BulkMoveTo of the owner.
-- Each body may wear one small thing (a party hat, a drum), so that everybody sees what the group is doing.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)

local AlienModels = require(script.Parent.AlienModels)
local Fx = require(script.Parent.Fx)

local rgb = Color3.fromRGB

local SPARE_PER_SPECIES = 8

-- Too small to see from afar: hidden there and then not moved either.
local DETAILS: { [string]: boolean } = {
	Cheek = true, Lip = true, Tongue = true, Tooth = true, EyeGlint = true, EyeIris = true, Mouth = true,
	Medal = true, Bud = true, ScarfStripe = true, EarInner = true,
}

export type Piece = {
	part: BasePart,
	offset: CFrame,
	size: Vector3,
	eye: boolean,
	arm: boolean,
	detail: boolean,
	hinge: Vector3,
}
export type Body = {
	species: string,
	motion: string,
	model: Model,
	pieces: { Piece },
	lift: number,
	height: number,
	width: number,
	hasArm: boolean,
	detailed: boolean,
	closed: boolean,
	worn: { Piece },
	wears: string?,
}
export type Wear = "cone" | "flower" | "helmet" | "cap" | "drum" | "horn" | "brush" | "ring" | "lantern"

local CastBody = {}

local spare: { [string]: { Body } } = {}

-- Things to wear ---------------------------------------------------------------------------

local PINK, CREAM, CORAL = rgb(255, 158, 178), rgb(255, 240, 222), rgb(255, 138, 128)
local LILAC, WATER, LEAF = rgb(190, 150, 255), rgb(120, 226, 240), rgb(120, 208, 150)
local PLASTIC, NEON = Enum.Material.SmoothPlastic, Enum.Material.Neon

type Item = { size: Vector3, color: Color3, at: CFrame, material: Enum.Material?, clear: number? }

-- Sizes and places for a body of the given height and width.
local WEARS: { [string]: (h: number, w: number) -> { Item } } = {
	cone = function(h: number, _w: number): { Item }
		return {
			{ size = Vector3.new(0.34, 0.56, 0.34) * h, color = CORAL, at = CFrame.new(0, h * 1.1, 0) },
			{ size = Vector3.one * 0.18 * h, color = CREAM, at = CFrame.new(0, h * 1.4, 0) },
		}
	end,
	flower = function(h: number, _w: number): { Item }
		return {
			{ size = Vector3.new(0.6, 0.12, 0.6) * h, color = PINK, at = CFrame.new(0, h * 1.02, 0) },
			{ size = Vector3.new(0.24, 0.18, 0.24) * h, color = CREAM, at = CFrame.new(0, h * 1.07, 0) },
		}
	end,
	helmet = function(h: number, w: number): { Item }
		local size = math.max(h * 1.15, w * 1.15)
		return { { size = Vector3.one * size, color = rgb(206, 240, 255), at = CFrame.new(0, h * 0.55, 0), clear = 0.72 } }
	end,
	cap = function(h: number, _w: number): { Item }
		return {
			{ size = Vector3.new(0.6, 0.34, 0.6) * h, color = rgb(120, 176, 255), at = CFrame.new(0, h, 0) },
			{ size = Vector3.new(0.5, 0.07, 0.4) * h, color = CREAM, at = CFrame.new(0, h * 0.97, -h * 0.3) },
		}
	end,
	drum = function(h: number, w: number): { Item }
		local at = CFrame.new(0, h * 0.28, -w * 0.5 - h * 0.2)
		return {
			{ size = Vector3.new(0.62, 0.4, 0.62) * h, color = CORAL, at = at },
			{ size = Vector3.new(0.56, 0.1, 0.56) * h, color = CREAM, at = at * CFrame.new(0, h * 0.17, 0) },
		}
	end,
	horn = function(h: number, w: number): { Item }
		local at = CFrame.new(0, h * 0.5, -w * 0.5) * CFrame.Angles(math.rad(15), 0, 0)
		return {
			{ size = Vector3.new(0.14, 0.14, 0.7) * h, color = LILAC, at = at * CFrame.new(0, 0, -h * 0.25) },
			{ size = Vector3.new(0.42, 0.42, 0.2) * h, color = PINK, at = at * CFrame.new(0, 0, -h * 0.58) },
		}
	end,
	brush = function(h: number, w: number): { Item }
		local at = CFrame.new(w * 0.45, h * 0.45, -w * 0.4) * CFrame.Angles(math.rad(-50), 0, 0)
		return {
			{ size = Vector3.new(0.09, 0.7, 0.09) * h, color = CREAM, at = at },
			{ size = Vector3.new(0.16, 0.26, 0.16) * h, color = WATER, at = at * CFrame.new(0, h * 0.42, 0) },
		}
	end,
	ring = function(h: number, w: number): { Item }
		local wide = w * 1.35
		return { { size = Vector3.new(wide, h * 0.2, wide), color = PINK, at = CFrame.new(0, h * 0.24, 0) } }
	end,
	lantern = function(h: number, w: number): { Item }
		local at = CFrame.new(w * 0.55, h * 0.75, -w * 0.3)
		return {
			{ size = Vector3.one * 0.3 * h, color = rgb(255, 206, 226), at = at, material = NEON },
			{ size = Vector3.new(0.2, 0.08, 0.2) * h, color = LEAF, at = at * CFrame.new(0, h * 0.17, 0) },
		}
	end,
}

function CastBody.canWear(name: string): boolean
	return WEARS[name] ~= nil
end

local function undress(body: Body)
	for _, piece in body.worn do
		piece.part:Destroy()
	end
	body.worn = {}
	body.wears = nil
end

-- nil takes everything off. Keeps what already fits, so a body from the pool costs nothing.
function CastBody.dress(body: Body, name: string?)
	if body.wears == name then
		return
	end
	undress(body)
	local design = if name then WEARS[name] else nil
	if name == nil or design == nil or body.model:GetAttribute("Beast") then -- real animals wear nothing
		return
	end
	for _, item in design(body.height, body.width) do
		local part = Fx.egg("Wear", item.size, item.color, item.material or PLASTIC)
		part.Transparency = item.clear or 0
		part.Parent = body.model
		table.insert(body.worn, {
			part = part,
			offset = item.at,
			size = item.size,
			eye = false,
			arm = false,
			detail = false,
			hinge = item.at.Position,
		})
	end
	body.wears = name
end

-- Bodies -----------------------------------------------------------------------------------

-- A body that is not in the world yet; the owner sets model.Parent. nil for an unknown species.
-- May yield on the very first call, see AlienModels.build.
function CastBody.take(species: string, size: string?): Body?
	local wanted = size or "normal"
	local pool = spare[species .. wanted]
	local ready = if pool then table.remove(pool) else nil
	if ready then
		return ready
	end
	local def = Aliens.byId[species]
	if def == nil then
		return nil
	end
	local built = AlienModels.build(def.look, { size = wanted })
	built.model.Name = "Cast"
	built.model:SetAttribute("Size", wanted)
	built.model:AddTag("SP_Living") -- counted by tools/liveliness.py
	local body: Body = {
		species = species,
		motion = def.look.motion,
		model = built.model,
		pieces = {},
		lift = built.lift,
		height = built.size.Y,
		width = math.min(built.size.X, built.size.Z),
		hasArm = false,
		detailed = true,
		closed = false,
		worn = {},
		wears = nil,
	}
	local pivot = built.model:GetPivot()
	for _, item in built.model:GetDescendants() do
		if item:IsA("Light") or item:IsA("ParticleEmitter") then
			item:Destroy()
		elseif item:IsA("BasePart") then
			item.CastShadow = item.Name == "Body"
			local offset = pivot:ToObjectSpace(item.CFrame)
			local hinge = item:GetAttribute("Hinge")
			local at = if typeof(hinge) == "Vector3" then hinge else offset.Position
			local isArm = item.Name == "Arm" and at.X > 0
			body.hasArm = body.hasArm or isArm
			table.insert(body.pieces, {
				part = item,
				offset = offset,
				size = item.Size,
				eye = item:GetAttribute("Role") == "eye",
				arm = isArm,
				detail = DETAILS[item.Name] == true,
				hinge = at,
			})
		end
	end
	return body
end

function CastBody.setDetails(body: Body, shown: boolean)
	if body.detailed == shown then
		return
	end
	body.detailed = shown
	for _, piece in body.pieces do
		if piece.detail then
			piece.part.LocalTransparencyModifier = if shown then 0 else 1
		end
	end
end

function CastBody.setClosed(body: Body, closed: boolean)
	if body.closed == closed then
		return
	end
	body.closed = closed
	for _, piece in body.pieces do
		if piece.eye then
			piece.part.Size = if closed then piece.size * Vector3.new(1, 0.12, 1) else piece.size
		end
	end
end

-- Back into the pool.
function CastBody.give(body: Body)
	CastBody.setDetails(body, true)
	CastBody.setClosed(body, false)
	body.model.Parent = nil
	local size = body.model:GetAttribute("Size")
	local key = body.species .. (if type(size) == "string" then size else "normal")
	local pool = spare[key]
	if pool == nil then
		pool = {}
		spare[key] = pool
	end
	if #pool < SPARE_PER_SPECIES then
		table.insert(pool, body)
	else
		body.model:Destroy()
	end
end

-- Appends the frames of all visible parts to `parts` and `frames`. `feet` is where it stands.
-- `wave` 0 = no, 1 = arm up; `time` only drives the waving.
function CastBody.draw(body: Body, feet: CFrame, squash: number, wave: number, time: number, parts: { BasePart }, frames: { CFrame })
	local root = feet * CFrame.new(0, body.lift, 0)
	local stretch = Vector3.new(2 - squash, squash, 2 - squash)
	local closed, waving = body.closed, wave > 0.01
	for _, piece in body.pieces do
		if piece.detail and not body.detailed then
			continue
		end
		local offset = piece.offset
		if piece.eye and closed then
			offset = offset.Rotation + Vector3.new(offset.X, piece.hinge.Y + (offset.Y - piece.hinge.Y) * 0.12, offset.Z)
		elseif piece.arm and waving then
			local lift = (1.9 + math.sin(time * 13) * 0.45) * wave
			offset = CFrame.new(piece.hinge) * CFrame.Angles(0, 0, lift) * CFrame.new(-piece.hinge) * offset
		end
		table.insert(parts, piece.part)
		table.insert(frames, root * (offset.Rotation + offset.Position * stretch))
	end
	for _, piece in body.worn do
		table.insert(parts, piece.part)
		table.insert(frames, root * (piece.offset.Rotation + piece.offset.Position * stretch))
	end
end

return table.freeze(CastBody)
