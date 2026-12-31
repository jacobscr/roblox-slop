--!strict
-- Natural rock arches with a walkable top, and a pair of them with a vine bridge between.
--
-- DIMENSIONS (span = clear width between the feet at the ground, 30 to 60)
--   opening height   0.62 * span (or opts.height)
--   feet             0.36 * span wide (footWide * 1.34) at the ground, 0.24 at the top, 17 deep: 3 soft stones that lean into the arch
--   arch stones      7 to 11, 8 thick at the top, 11 at the feet, 14 deep
--   deck             grass, 13 deep; its middle lies 0.07 * span above its ends (at most 16 degrees); no railing on a
--                    grass lip that is 13 wide, but low cushions mark both rims
--   total            span * 1.54 wide, height + 9 to the deck
--
-- WORKED EXAMPLE span 40, at the origin: opening 24.8 high. Arch stone in the middle (angle 90 degrees): the curve is
-- (cos 90 * 20, sin 90 * 24.8) = (0, 24.8), pushed out by half its thickness 4 -> y 28.8, bottom at y 24.8. The deck top in the
-- middle lies at 24.8 + 8 + 1.2 = 34. At x = -25 (over the left foot) the crown has dropped by 0.07 * 40 = 2.8 to 31.2.
--
-- COLLISION: every stone is its own convex hull, so players walk through below without PreciseConvexDecomposition.
-- No union of the whole arch: single stones keep the masonry readable and stream as cheap copies.

local Forms = require(script.Parent.Forms)
local Cliff = require(script.Parent.Cliff)
local Walks = require(script.Parent.Walks)

local C, ROCK, SOLID = Forms.C, Forms.ROCK, Forms.SOLID
local v3 = Vector3.new

export type ArchOptions = { span: number?, height: number?, seed: number?, plants: boolean? }

local Arches = {}

-- Dark at the ground, light at the crown: neighbours look alike, so the stones read as one rock and not as masonry.
local function toneAt(share: number, rng: Random): Color3
	local tone = if share < 0.5
		then ROCK.dark:Lerp(ROCK.mid, share * 2)
		else ROCK.mid:Lerp(ROCK.light, share * 2 - 1)
	return Forms.vary(tone, rng, 0.05)
end

function Arches.arch(parent: Instance, at: CFrame, opts: ArchOptions?): Model
	local options: ArchOptions = opts or {}
	local span = math.clamp(options.span or 40, 24, 64)
	local height = options.height or span * 0.62
	local rng = Forms.rng((options.seed or 1) * 19)
	local model = Forms.model(parent, "RockArch")
	local crown = height + 9.2
	local rise = span * 0.07
	local footWide = span * 0.27
	local outer = span / 2 + footWide -- where the rock ends
	local function deckY(x: number): number
		return crown - rise * math.min(1, (x / (span / 2 + footWide * 0.5)) ^ 2)
	end

	-- Feet: three stones each, the upper ones lean inwards.
	local first: BasePart? = nil
	for _, left in { -1, 1 } do
		local top = deckY(left * outer) - 2.4
		local shares = { 0, 0.4, 0.74, 1 }
		for index = 1, 3 do
			local low, high = top * shares[index], top * shares[index + 1]
			local wide = footWide * (({ 1.34, 1.06, 0.9 })[index])
			local x = left * (span / 2 + footWide * (({ 0.6, 0.5, 0.42 })[index]))
			local tall = high - low + 3
			local place = at * CFrame.new(x, (low + high) / 2 - 0.6, rng:NextNumber(-0.8, 0.8)) * CFrame.Angles(0, rng:NextNumber(-0.12, 0.12), left * 0.03)
			local tone = toneAt((low + high) / 2 / crown, rng)
			local foot = Forms.loaf(model, "ArchFoot", v3(wide, tall, 18 - index * 1.4), place, tone, SOLID)
			first = first or foot
		end
		-- Toe stones widen the outline at the ground.
		local toe = footWide * 0.62
		local side = at * CFrame.new(left * (outer + toe * 0.12), toe * 0.26, -4.6) * CFrame.Angles(0, left * 0.4, 0)
		Forms.loaf(model, "ArchToe", v3(toe * 1.2, toe * 0.8, toe), side, ROCK.dark, SOLID)
	end

	-- Arch stones along the ellipse, thicker towards the feet.
	local count = math.clamp(math.round(span / 5), 7, 11)
	for index = 1, count do
		local angle = math.rad(14 + (index - 0.5) / count * 152)
		local x, y = -math.cos(angle) * span / 2, math.sin(angle) * height
		-- Normal of the ellipse x = a cos, y = b sin is (b cos, a sin).
		local normal = v3(-math.cos(angle) * height, math.sin(angle) * span / 2, 0).Unit
		local steep = math.abs(math.cos(angle))
		local thick = 8 + steep * 3 + rng:NextNumber(-0.3, 0.8)
		local step = math.rad(152 / count) * math.sqrt((math.sin(angle) * span / 2) ^ 2 + (math.cos(angle) * height) ^ 2)
		local center = v3(x, y, rng:NextNumber(-0.5, 0.5)) + normal * (thick / 2)
		local frame = CFrame.fromMatrix(center, normal:Cross(Vector3.zAxis), normal)
		local size = v3(step + 5, thick, 14 + rng:NextNumber(-0.6, 0.8))
		Forms.loaf(model, "ArchStone", size, at * frame, toneAt(y / crown, rng), SOLID)
	end

	-- Shoulders close the triangle between curve and deck.
	for _, left in { -1, 1 } do
		local x = left * span * 0.44
		local low = height * 0.62
		local tall = deckY(x) - 2 - low
		local place = at * CFrame.new(x, low + tall / 2, 0.2)
		Forms.loaf(model, "ArchShoulder", v3(span * 0.24, tall + 2, 13), place, toneAt(0.8, rng), SOLID)
	end

	-- Deck: grass slabs along the crown.
	local slabs = math.max(4, math.round(outer * 2 / 13))
	for index = 1, slabs do
		local x0 = -outer + (index - 1) / slabs * outer * 2
		local x1 = -outer + index / slabs * outer * 2
		local a, b = v3(x0, deckY(x0), 0), v3(x1, deckY(x1), 0)
		local along = (b - a).Unit
		local frame = CFrame.fromMatrix((a + b) / 2, along, Vector3.zAxis:Cross(along))
		local place = at * frame * CFrame.new(0, -2.1 - (index % 2) * 0.07, 0)
		Forms.loaf(model, "ArchGrass", v3((b - a).Magnitude + 6, 4.2, 15), place, Forms.vary(C.grass, rng, 0.06), SOLID)
		for _, front in { -1, 1 } do
			local shift = rng:NextNumber(-2.4, 2.4)
			local long = rng:NextNumber(3.6, 7)
			local drip = at * frame * CFrame.new(shift, -2.6 - long * 0.24, front * 6.7)
			Forms.egg(model, "GrassDrip", v3(rng:NextNumber(3.6, 5.2), long, 2.8), drip, Forms.vary(C.grass, rng, 0.06))
		end
		if index % 2 == 0 then
			local side = if index % 4 == 0 then 1 else -1
			local bump = at * frame * CFrame.new(rng:NextNumber(-2, 2), 0.3, side * 5.6)
			Forms.egg(model, "RimCushion", v3(4.6, 2.6, 3), bump, C.moss)
		end
	end

	if options.plants ~= false then
		for index = 1, 3 do
			local x = (index - 2) * span * 0.24 + rng:NextNumber(-1.5, 1.5)
			local from = at * CFrame.new(x, deckY(x) - 2.6, -7.4)
			Cliff.vine(model, from.Position, rng:NextNumber(7, 11), at.LookVector, rng)
		end
	end
	Forms.point(model, "TopLeft", at * CFrame.new(-outer + 1.5, deckY(-outer), 0))
	Forms.point(model, "TopRight", at * CFrame.new(outer - 1.5, deckY(outer), 0))
	Forms.point(model, "TopMiddle", at * CFrame.new(0, crown, 0))
	Forms.point(model, "Passage", at * CFrame.new(0, 3, 0), v3(span * 0.8, 6, 14))
	return Forms.finish(model, first :: BasePart, at)
end

-- Two arches in one line, a vine bridge between their tops, `gap` studs apart.
function Arches.archPair(parent: Instance, at: CFrame, opts: { gap: number?, seed: number? }?): Model
	local options = opts or {}
	local gap = options.gap or 34
	local seed = options.seed or 1
	local model = Forms.model(parent, "ArchPair")
	local spanA, spanB = 40, 30
	local outerA, outerB = spanA * 0.77, spanB * 0.77
	local big = Arches.arch(model, at * CFrame.new(-gap / 2 - outerA, 0, 0), { span = spanA, seed = seed })
	-- The small arch is stretched upwards, so that the bridge stays nearly level.
	local small = Arches.arch(model, at * CFrame.new(gap / 2 + outerB, 0, 2) * CFrame.Angles(0, math.rad(-8), 0), { span = spanB, height = 23, seed = seed + 1 })
	local from = (big:FindFirstChild("TopRight") :: BasePart).Position
	local to = (small:FindFirstChild("TopLeft") :: BasePart).Position
	Walks.vineBridge(model, from, to, 6, { seed = seed })
	return Forms.finish(model, big.PrimaryPart :: BasePart, at)
end

return Arches
