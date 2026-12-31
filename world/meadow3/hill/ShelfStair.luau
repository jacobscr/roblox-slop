--!strict
-- Mushroom Hill, set piece "Cap Stair": bracket mushrooms that grow out of a cliff as steps and platforms.
--
--   size   radius r   use                       parts
--   S      3.2        step                      6
--   M      4.5        step, bouncy ones         6
--   L      6.5        landing, end of the way   7
--   XL     9          rest platform             9
-- A shelf is not a mushroom cap: it has no stem, two pale growth rings on top and a belly that runs into the rock.
-- Its middle stands 0.72 r out of the wall, so the back quarter hides in the rock and uneven cliffs do not matter.
--
-- Pivot of a shelf: the point on the cliff, y = height of the walking surface, front (-Z) points away from the rock.
-- Example M at identity: the middle is at (0, 0, -3.24), the front edge at z -7.7, the surface at y 0 (0.1 higher in
-- the rings), solid 0.72 thick.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)
local Mushrooms = require(script.Parent.Mushrooms)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

export type ShelfSize = "S" | "M" | "L" | "XL"
export type ShelfOptions = { size: ShelfSize?, tone: string?, bounce: boolean?, seed: (number | Random)?, bare: boolean? } -- bare: 4 parts, for long ways
export type StairOptions = {
	wall: Vector3?, -- horizontal direction into the rock; default: to the right of somebody walking from -> to
	width: number?, -- how far the way swings along the cliff when it has to climb steeply, default 24
	bounceEvery: number?, -- every n-th step is bouncy, default 7; 0 = none
	tones: { string }?,
}

local ShelfStair = {}

local RADIUS: { [string]: number } = { S = 3.2, M = 4.5, L = 6.5, XL = 9 }
ShelfStair.RADIUS = RADIUS
local OUT = 0.72
local RISE = 2.6 -- normal step; a jump reaches 7
local TURN_RISE = 3.6 -- before and after a rest platform, so that nobody bumps their head on the next flight
local RUN = 5.6

function ShelfStair.shelf(parent: Instance, at: CFrame, options: ShelfOptions?): Model
	local chosen: ShelfOptions = options or {}
	local size: ShelfSize = chosen.size or "M"
	local r = RADIUS[size]
	local rng = Shapes.rng(chosen.seed)
	local look = Shapes.tones(chosen.tone, rng:NextInteger(1, 4))
	local model = Kit.model(parent, "Shelf_" .. size)
	local middle = at * CFrame.new(0, -0.16 * r, -OUT * r) * CFrame.Angles(0, math.rad(rng:NextNumber(-10, 10)), 0)
	local cap = Shapes.dome(model, "Cap", v3(r, 0.16 * r, r * 0.94), middle, look.cap, Shapes.SOLID)
	Shapes.ground(cap)
	Shapes.dome(model, "Ring_01", v3(0.86 * r, 0.178 * r, 0.8 * r), middle * CFrame.new(0, 0, r * 0.06), mix(look.cap, P.cream, 0.45))
	if not chosen.bare then
		Shapes.dome(model, "Ring_02", v3(0.52 * r, 0.19 * r, 0.47 * r), middle * CFrame.new(0, 0, r * 0.12), look.lip)
		Kit.part(model, "Root", "Egg", v3(0.95 * r, 1.05 * r, 1.0 * r), middle * CFrame.new(0, -0.42 * r, 0.5 * r), mix(look.gills, look.cap, 0.25))
	end
	local lip = Kit.part(model, "Lip", "Egg", v3(2.05 * r, 0.3 * r, 1.93 * r), middle, P.cream)
	Kit.part(model, "Belly", "Egg", v3(1.62 * r, 0.66 * r, 1.5 * r), middle * CFrame.new(0, -0.14 * r, 0.12 * r), look.gills)
	if chosen.bounce then
		-- Same signal as everywhere: gold is for the player. The pad is the part the controller measures.
		lip.Color = Kit.GOLD
		local pad = Kit.part(model, "Pad", "Upright", v3(1.25 * r, 0.7, 1.25 * r), middle * CFrame.new(0, 0.17 * r, 0), look.spot, Shapes.SOLID)
		Kit.part(model, "PadDot", "Upright", v3(0.6 * r, 0.2, 0.6 * r), middle * CFrame.new(0, 0.17 * r + 0.32, 0), look.cap)
		pad:SetAttribute("Power", 66) -- 66^2 / (2 * 196) = 11 studs, about four steps
		pad:SetAttribute("Bounce", true)
		model:SetAttribute("Bounce", true)
		Shapes.tag(pad, "BouncePad")
	elseif (size == "XL" or size == "L") and not chosen.bare then
		local corner = middle * CFrame.new(-0.6 * r, 0.09 * r, 0.32 * r)
		Mushrooms.build(model, corner, { species = "classic", height = 0.42 * r, tone = if chosen.tone == "lilac" then "coral" else "lilac", seed = rng, far = true, solid = false })
	end
	return Shapes.finish(model, cap, at)
end

type Step = { y: number, side: number, size: ShelfSize }

-- `from` and `to` lie on the cliff, `from` on the ground, `to` at the height where the player gets off.
-- Gentle ways run straight along the wall. Steep ones swing to and fro with a rest platform at every turn; they need 30
-- studs of cliff on both sides of the line and may end beside `to` (same height). `StairTop` marks the real end.
function ShelfStair.build(parent: Instance, from: Vector3, to: Vector3, seed: (number | Random)?, options: StairOptions?): Model
	local chosen: StairOptions = options or {}
	local rng = Shapes.rng(seed)
	local flat = v3(to.X - from.X, 0, to.Z - from.Z)
	local along = if flat.Magnitude > 1 then flat.Unit else Vector3.xAxis
	local wall = along:Cross(Vector3.yAxis) -- right of the walking direction
	if chosen.wall then
		wall = v3(chosen.wall.X, 0, chosen.wall.Z).Unit
	end
	local tangent = Vector3.yAxis:Cross(wall)
	local rise = to.Y - from.Y
	assert(rise > 0, "a shelf stair climbs from `from` to `to`")

	local steps: { Step } = {}
	local straight = math.max(math.ceil(rise / RISE), math.ceil(flat.Magnitude / 7.5))
	if flat.Magnitude / straight >= 4.8 then
		for index = 1, straight do
			local size: ShelfSize = if index == straight then "L" elseif index % 7 == 0 then "XL" elseif index % 2 == 0 then "S" else "M"
			table.insert(steps, { y = rise * index / straight, side = 0, size = size })
		end
	else
		local half = (chosen.width or 24) / 2
		local side, heading, y = -half, 1, 0
		local turned = false
		while y < rise - 0.5 do
			local ahead = side + heading * RUN
			local turns = heading * ahead >= half and #steps > 0
			y += if turns or turned then TURN_RISE else RISE
			if #steps > 0 then
				-- The platform (r 9) keeps 10.6 from the step below it: half of that step stays under the open sky, so one
				-- can jump. After the turn the next step starts 9 back, on the other edge of the platform.
				side += heading * (if turns then 10.6 elseif turned then 9 else RUN)
			end
			turned = turns
			table.insert(steps, { y = y, side = side, size = if turns then "XL" elseif #steps % 2 == 0 then "M" else "S" })
			if turns then
				heading = -heading
			end
		end
		-- Squeeze a little, so that the last one ends exactly at `to`.
		for _, step in steps do
			step.y *= rise / y
		end
		steps[#steps].size = "L"
	end

	local model = Kit.model(parent, "CapStair")
	local tones = chosen.tones or { "coral", "pink", "raspberry", "lilac" }
	local every = chosen.bounceEvery or 7
	-- A shelf has 6 to 9 parts, a bare one 4 to 6. That keeps ways up to about 90 studs of height under 160 parts;
	-- higher ones should be two stairs with a ledge between them.
	local bare = #steps > 20
	local first: BasePart? = nil
	local top = to
	for index, step in steps do
		local base = from:Lerp(to, step.y / rise)
		local place = v3(base.X, from.Y + step.y, base.Z) + tangent * step.side
		local bounce = every > 0 and index % every == math.min(3, every - 1) and step.size ~= "XL" and index < #steps
		local shelf = ShelfStair.shelf(model, CFrame.lookAt(place, place - wall), {
			size = if bounce then "M" else step.size,
			tone = tones[(index - 1) // 3 % #tones + 1], -- bands of colour: three of one tone, then the next
			bounce = bounce,
			seed = rng,
			bare = bare,
		})
		shelf.Name = string.format("Shelf_%02d", index)
		first = first or shelf.PrimaryPart
		top = place
	end
	model:SetAttribute("Steps", #steps)
	Shapes.marker(model, "StairTop", CFrame.lookAt(top, top - wall))
	return Shapes.finish(model, first :: BasePart, CFrame.lookAt(from, from - wall))
end

return table.freeze(ShelfStair)
