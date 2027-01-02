--!strict
-- Puts the buildings out of Blender into the world: all meshes of a model, its invisible boxes to stand on and bump into, lamps
-- and named points (world/anchors/*.json, pushed as ModelFacts). The meshes themselves never collide.

local CollectionService = game:GetService("CollectionService")
local ServerStorage = game:GetService("ServerStorage")

local Kit = require(script.Parent.Kit)
local Look = require(script.Parent.Look)
local Models = require(script.Parent.Models)
local facts = require(script.Parent.ModelFacts) :: any

type Context = Kit.Context
local v3 = Vector3.new

local Place = {}

export type Options = {
	skip: { string }?, -- pieces that stay away, `far` always does
	only: { string }?,
	scale: number?,
	stretch: number?, -- longer along Z only (rope bridges)
	wide: number?, -- wider along X only (bridges as wide as their way)
	solid: boolean?, -- false: no boxes
	near: boolean?, -- true: streams in piece by piece, for small things that stand far from every view
	lights: { { any } }?, -- { anchor, range, brightness }
	tint: { [string]: Color3 }?, -- by piece
	plain: boolean?, -- keeps its own colours instead of the stone and leaves of the site
	farFrom: number?, -- studs from which on the coarse copy is shown (DistanceController)
	lit: boolean?, -- its glowing pieces are on by day as well
}
export type Placed = { model: Model, at: CFrame, anchor: (name: string) -> CFrame, pieces: { [string]: MeshPart } }

-- A model of one mesh has the name of the model; its piece is called "whole".
local function meshName(model: string, piece: string): string
	return if piece == "whole" then model else `{model}_{piece}`
end

-- Which meshes belong to which model: the longest model name wins, so `reed_wall_bent_wood` is no piece of `reed_wall`.
local pieces: { [string]: { string } }? = nil
local FAR = 0 -- number of the last model with a coarse copy for the distance (DistanceController)
local LOOSE = { "wood", "metal", "fabric", "glow", "stone", "leaves", "timber", "rock", "glass", "flesh", "shell", "lining", "sinter", "water", "cap", "stem", "grass", "mud" }
local function piecesOf(name: string): { string }
	local known = pieces
	if known == nil then
		known = {}
		local stock = ServerStorage:FindFirstChild("StarPalsModels")
		for _, part in if stock then stock:GetChildren() else {} do
			local best = ""
			for model in facts do
				if part.Name == model then
					best = model
					break
				elseif #model > #best and string.sub(part.Name, 1, #model + 1) == model .. "_" then
					best = model
				end
			end
			if best == "" then -- models without facts
				for _, ending in LOOSE do
					if string.sub(part.Name, -#ending - 1) == "_" .. ending then
						best = string.sub(part.Name, 1, -#ending - 2)
					end
				end
			end
			if best ~= "" then
				(known :: any)[best] = (known :: any)[best] or {}
				table.insert((known :: any)[best], if part.Name == best then "whole" else string.sub(part.Name, #best + 2))
			end
		end
		pieces = known
	end
	return (known :: any)[name] or {}
end

function Place.has(name: string): boolean
	return #piecesOf(name) > 0
end

local WARM = Color3.fromRGB(255, 206, 150)

local function listed(list: { string }?, piece: string): boolean
	return list ~= nil and table.find(list, piece) ~= nil
end

local function frameOf(at: CFrame, one: any, scale: number, stretch: number, wide: number): CFrame
	local turn = one.turn or { one.tilt or 0, one.yaw or 0, 0 }
	return at * CFrame.new(v3(one.at[1] * wide, one.at[2], one.at[3] * stretch) * scale) * CFrame.fromOrientation(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
end

function Place.model(context: Context, parent: Instance, name: string, at: CFrame, options: Options?): Placed
	local wanted: Options = options or {}
	local scale, stretch, wide = wanted.scale or 1, wanted.stretch or 1, wanted.wide or 1
	local about = facts[name] or { anchors = {}, colliders = {} }
	local model = Kit.model(parent, name)
	model.ModelStreamingMode = if wanted.near then Enum.ModelStreamingMode.Default else Enum.ModelStreamingMode.Atomic
	local now = Look.now()
	local found: { [string]: MeshPart } = {}
	local list = piecesOf(name)
	if #list == 0 then
		Kit.warn(context, "no model " .. name)
	end
	local farAway: { string } = {}
	for _, piece in list do
		if (piece == "far" or string.find(piece, "_far$")) and not wanted.only and not listed(wanted.skip, piece) then
			table.insert(farAway, piece)
		end
		if piece == "far" or string.find(piece, "_far$") or listed(wanted.skip, piece) or (wanted.only and not listed(wanted.only, piece)) then
			continue
		end
		local source = Models.original(meshName(name, piece)) :: MeshPart
		local color = if wanted.tint and wanted.tint[piece] then wanted.tint[piece]
			elseif wanted.plain then nil
			elseif string.find(piece, "^stone") or string.find(piece, "^rock") then now.stone.color
			elseif string.find(piece, "^leaves") then now.leaf
			else nil
		local part = Models.put(model, meshName(name, piece), at, v3(wide, 1, stretch) * scale, { material = source.Material, color = color, shadow = not string.find(piece, "glow") })
		part.Name = piece
		if part.MeshId == "" then -- shown without an upload (tools/model_preview.py)
			part:SetAttribute("Mesh", meshName(name, piece))
		end
		if string.find(piece, "^water") then
			part.Transparency, part.CastShadow = 0.25, false
		elseif string.find(piece, "^leaves") then
			part.DoubleSided = true
		end
		found[piece] = part
		if piece == "pulse" then -- edge lights of a landing stand
			part.Material, part.CastShadow = Enum.Material.Neon, false
		end
		if string.find(piece, "^glow") and not wanted.lit then -- glass by day, light by night (AmbientController)
			part.Material = Enum.Material.SmoothPlastic
			part.Color = Color3.fromRGB(226, 214, 196)
			Kit.glowsAtNight(part, Color3.fromRGB(196, 176, 150))
		end
	end
	if wanted.solid ~= false then
		for index, box in about.colliders do
			local part = Instance.new("Part")
			part.Name = if box.walk then "Walk" else "Solid"
			part.Anchored, part.CanTouch, part.CastShadow, part.Transparency = true, false, false, 1
			part.Size = v3(box.size[1] * wide, box.size[2], box.size[3] * stretch) * scale
			part.CFrame = frameOf(at, box, scale, stretch, wide)
			part.Parent = model
			if box.walk then
				CollectionService:AddTag(part, "SP_Ground")
			end
		end
	end
	local function anchor(id: string): CFrame
		local one = about.anchors[id]
		if one == nil then
			Kit.warn(context, `{name} has no anchor {id}`)
			return at
		end
		return frameOf(at, one, scale, stretch, wide)
	end
	for _, lamp in wanted.lights or {} do
		local carrier = Kit.carrier(model, "Lamp", anchor(lamp[1]))
		Kit.light(carrier, "Light", lamp[2], lamp[3], lamp[4] or WARM)
	end
	if #farAway > 0 then
		if FAR == 0 and context.container:FindFirstChild("Far") then -- single models renewed in a finished world: go on counting
			for _, one in context.container.Far:GetChildren() do
				FAR = math.max(FAR, tonumber(one:GetAttribute("FarId")) or 0)
			end
		end
		FAR += 1
		model:SetAttribute("FarId", FAR)
		CollectionService:AddTag(model, "SP_Near")
		local folder = context.container:FindFirstChild("Far") or Kit.folder(context.container, "Far")
		local coarse = Kit.model(folder, name)
		coarse.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		coarse:SetAttribute("FarId", FAR)
		coarse:SetAttribute("From", wanted.farFrom)
		for _, piece in farAway do
			local source = Models.original(`{name}_{piece}`) :: MeshPart
			local part = Models.put(coarse, `{name}_{piece}`, at, scale, { material = source.Material, color = wanted.tint and wanted.tint[string.gsub(piece, "_far$", "")], shadow = false })
			part.LocalTransparencyModifier = 1 -- shown by DistanceController
			part.DoubleSided = true -- cloth, leaves and roofs are single sheets
		end
		CollectionService:AddTag(coarse, "SP_Far")
	end
	model.WorldPivot = at
	local biggest: MeshPart? = nil
	for _, part in found do
		if biggest == nil or part.Size.Magnitude > (biggest :: MeshPart).Size.Magnitude then
			biggest = part
		end
	end
	if biggest then
		Kit.setPivot(model, biggest, at)
	end
	Kit.breathe(context, #model:GetChildren())
	return { model = model, at = at, anchor = anchor, pieces = found }
end

-- One stone in the colour of the site.
function Place.stone(parent: Instance, at: CFrame, scale: number)
	local now = Look.now()
	if Models.has("boulder_small") then
		Models.put(parent, "boulder_small", at, scale, { material = now.stone.material, color = now.stone.color })
	end
end

-- On the ground at local (x, z).
function Place.ground(context: Context, x: number, z: number, yaw: number, lift: number?): CFrame
	local position = (Kit.ground(context, x, z))
	return Kit.at(position + v3(0, lift or 0, 0), yaw)
end

-- For everything people have built: looks at the ground under the whole footprint, not only under the middle, and stands a
-- little under its usual height. Says so when the ground there is no building ground (MeadowGround.level).
function Place.stand(context: Context, name: string, x: number, z: number, yaw: number, lift: number?): CFrame
	local low, high = v3(math.huge, 0, math.huge), v3(-math.huge, 0, -math.huge)
	for _, piece in piecesOf(name) do
		local source = Models.original(meshName(name, piece)) :: MeshPart
		local middle, half = -source.PivotOffset.Position, source.Size / 2
		if middle.Y - half.Y < 2 then -- a sign or a roof high up needs no ground
			low, high = low:Min(middle - half), high:Max(middle + half)
		end
	end
	if low.X > high.X then
		return Place.ground(context, x, z, yaw, lift)
	end
	local flat = Kit.at(context.origin + v3(x, 0, z), yaw)
	local heights = {}
	for a = 0, 1, 0.25 do
		for b = 0, 1, 0.25 do
			local at = flat * v3(low.X + (high.X - low.X) * (0.08 + 0.84 * a), 0, low.Z + (high.Z - low.Z) * (0.08 + 0.84 * b)) - context.origin
			table.insert(heights, (Kit.ground(context, at.X, at.Z)).Y)
		end
	end
	table.sort(heights)
	local lowest, highest, usual = heights[1], heights[#heights], heights[13]
	local y = math.max(lowest, usual - 0.35) -- most of it stands on the ground as drawn; a low corner has to come from the level, not from sinking the rest
	if highest - lowest > 0.9 then
		Kit.warn(context, string.format("%s at %.0f, %.0f: the ground under it rises by %.1f", name, x, z, highest - lowest))
	end
	return Kit.at(v3(context.origin.X + x, y + (lift or 0), context.origin.Z + z), yaw)
end

-- Same, but it lies with the slope (stones, benches, crates).
function Place.lying(context: Context, x: number, z: number, yaw: number, lift: number?): CFrame
	local position, normal = Kit.ground(context, x, z)
	return Kit.alignUp(position + normal * (lift or 0), normal, math.rad(yaw))
end

-- Dark plate with letters, for signs and boards.
function Place.sign(parent: Instance, name: string, at: CFrame, size: Vector2, text: string, color: Color3, writing: Kit.Writing?): SurfaceGui
	local plate = Kit.carrier(parent, name, at, v3(size.X, size.Y, 0.05))
	local gui = Kit.sign(plate, "SignGui", "Title", text, color, writing)
	gui.MaxDistance = 90
	return gui
end

-- A cable or rope that hangs between two points.
function Place.cable(parent: Instance, from: Vector3, to: Vector3, sag: number, width: number, color: Color3)
	local carrier = Kit.carrier(parent, "Cable", CFrame.new(from))
	local a, b = Instance.new("Attachment"), Instance.new("Attachment")
	a.Parent, b.Parent = carrier, carrier
	a.WorldPosition, b.WorldPosition = from, to
	local flat = (to - from)
	local function aim(attachment: Attachment, direction: Vector3)
		attachment.WorldCFrame = CFrame.fromMatrix(attachment.WorldPosition, direction.Unit, direction.Unit:Cross(Vector3.zAxis).Unit)
	end
	local down = Vector3.yAxis * sag * 4 / 3
	aim(a, flat / 3 - down)
	aim(b, flat / 3 + down)
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = a, b
	beam.CurveSize0, beam.CurveSize1 = (flat / 3 - down).Magnitude, (flat / 3 + down).Magnitude
	beam.Width0, beam.Width1, beam.Segments, beam.FaceCamera = width, width, 14, true
	beam.Color = ColorSequence.new(color)
	beam.LightInfluence, beam.LightEmission = 1, 0
	beam.Parent = carrier
end

return table.freeze(Place)
