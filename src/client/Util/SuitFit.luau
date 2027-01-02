--!strict
-- How the pieces of a protective suit sit on a figure, R15 or R6. The meshes (StarPals.Assets.Suits.suit_<tier>, tools/suits.py) were made
-- around the middle of a limb of a blocky figure; here each is stretched to the limb it meets, so nothing sticks through on thin or tall ones.

type Seat = { limb: string, flat: string, at: Vector3, grow: number }
type Slot = { made: Vector3, seats: { Seat } }

local function V(x: number, y: number, z: number): Vector3
	return Vector3.new(x, y, z)
end

-- limb = R15, flat = R6 with the place on that longer limb and how much of its height the piece keeps
local function pair(limb: string, arm: boolean, at: number, grow: number): { Seat }
	local flat = if arm then "Arm" else "Leg"
	return {
		{ limb = "Left" .. limb, flat = "Left " .. flat, at = V(0, at, 0), grow = grow },
		{ limb = "Right" .. limb, flat = "Right " .. flat, at = V(0, at, 0), grow = grow },
	}
end
local ARM = 0.86

local SLOTS: { [string]: Slot } = {
	collar = { made = V(2, 1.6, 1), seats = { { limb = "UpperTorso", flat = "Torso", at = V(0, 0.2, 0), grow = 1 } } },
	belt = { made = V(2, 0.4, 1), seats = { { limb = "LowerTorso", flat = "Torso", at = V(0, -0.8, 0), grow = 1 } } },
	shoulder = { made = V(1, 1.17, 1), seats = pair("UpperArm", true, 0.47, ARM) },
	cuff = { made = V(1, 1.05, 1), seats = pair("LowerArm", true, -0.43, ARM) },
	tail_l = { made = V(1, 1.22, 1), seats = { { limb = "LeftUpperLeg", flat = "Left Leg", at = V(0, 0.45, 0), grow = 1 } } },
	tail_r = { made = V(1, 1.22, 1), seats = { { limb = "RightUpperLeg", flat = "Right Leg", at = V(0, 0.45, 0), grow = 1 } } },
	boot = { made = V(1, 1.19, 1), seats = pair("LowerLeg", false, -0.44, 1) },
}
local STRETCH = { 0.6, 1.7 }

local SuitFit = {}

local function stretch(size: number, made: number): number
	return math.clamp(size / made, STRETCH[1], STRETCH[2])
end

-- Hangs copies of all pieces on the character and returns them in a model. Nil when the figure has no limbs yet.
function SuitFit.dress(character: Model, template: Instance): Model?
	local suit = Instance.new("Model")
	suit.Name = "WornSuit"
	for _, piece in template:GetChildren() do
		local slot = SLOTS[(piece.Name:gsub("_glow$", ""))]
		if slot == nil or not piece:IsA("MeshPart") then
			continue
		end
		for _, seat in slot.seats do
			local limb, at, height = character:FindFirstChild(seat.limb), Vector3.zero, 0
			if limb and limb:IsA("BasePart") then
				height = stretch(limb.Size.Y, slot.made.Y)
			else
				limb = character:FindFirstChild(seat.flat)
				if limb == nil or not limb:IsA("BasePart") then
					continue
				end
				at, height = seat.at * limb.Size.Y / 2, seat.grow * limb.Size.Y / 2
			end
			local wide, deep = stretch(limb.Size.X, slot.made.X), stretch(limb.Size.Z, slot.made.Z)
			if slot == SLOTS.collar then -- keeps its height and hangs from the neck
				if at == Vector3.zero then
					at = V(0, (limb.Size.Y - slot.made.Y * wide) / 2, 0)
				end
				height = wide
			end
			local scale = V(wide, height, deep)
			local part = piece:Clone()
			part.Size = piece.Size * scale
			part.Anchored, part.Massless = false, true
			part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = limb, part
			weld.C0 = CFrame.new(at - piece.PivotOffset.Position * scale) -- the pivot of a piece is the middle of its limb
			weld.Parent = part
			part.Parent = suit
		end
	end
	if #suit:GetChildren() == 0 then
		suit:Destroy()
		return nil
	end
	return suit
end

return SuitFit
