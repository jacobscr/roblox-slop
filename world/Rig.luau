--!strict
-- Puts an animal together from its rigid pieces and poses it. Joints: SpeciesRigs; meshes: Models "<species>_<piece>".

local Models = require(script.Parent.Models)
local SpeciesRigs = require(script.Parent.SpeciesRigs) :: any

local Rig = {}

local v3 = Vector3.new

export type Animal = { model: Model, species: string, parts: { [string]: MeshPart }, scale: number }

function Rig.build(parent: Instance, species: string, scale: number): Animal
	local model = Instance.new("Model")
	model.Name = species
	local parts: { [string]: MeshPart } = {}
	for _, piece in SpeciesRigs[species] do
		local name = `{species}_{piece.name}`
		local part = Models.put(model, name, CFrame.identity, scale, nil)
		part.Name = piece.name
		part.Material = (Models.original(name) :: MeshPart).Material
		if part.Material == Enum.Material.SmoothPlastic then
			part.Material = Enum.Material.Leather -- plastic shines like a toy
		end
		part.Transparency = piece.clear or 0
		if part.Material == Enum.Material.Neon or piece.clear then
			part.CastShadow = false
		end
		parts[piece.name] = part
	end
	model.Parent = parent
	return { model = model, species = species, parts = parts, scale = scale }
end

-- `at` = where it stands, front -Z; `t` seconds; moving or standing still.
function Rig.pose(animal: Animal, at: CFrame, t: number, moving: boolean)
	local frames: { [string]: { CFrame | Vector3 } } = {}
	for _, piece in SpeciesRigs[animal.species] do
		local joint = v3(piece.joint[1], piece.joint[2], piece.joint[3]) * animal.scale
		local up = piece.parent and frames[piece.parent]
		local frame = if up then (up[1] :: CFrame) * CFrame.new(joint - (up[2] :: Vector3)) else at * CFrame.new(joint)
		local swing = if moving then piece.go else piece.idle
		if swing and piece.axis then
			local angle = swing[4] + swing[1] * math.sin(2 * math.pi * (swing[2] * t + swing[3]))
			frame *= CFrame.fromAxisAngle(v3(piece.axis[1], piece.axis[2], piece.axis[3]), math.rad(angle))
		end
		frames[piece.name] = { frame, joint }
		animal.parts[piece.name]:PivotTo(frame)
	end
end

return table.freeze(Rig)
