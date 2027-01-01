--!strict
-- FlightHud and SpaceMarkers draw signs on the same screen without knowing each other. Here each says where its signs
-- stand and gets told how to show them: with words, as a plain dot, or not at all because a neighbour speaks for it.
-- Few words at a time: the nearest targets and those the player looks at. Selected ones always have theirs.

local SignRoom = {}

type Claim = { owner: string, x: number, y: number, distance: number, pinned: boolean, name: string, far: string }
export type Look = {
	words: boolean,
	hidden: boolean, -- named in the sign of a neighbour
	more: string, -- lines for the neighbours that are named here, each with its own line break in front
}
type Rect = { left: number, top: number, right: number, bottom: number }
type Group = { lead: string, rest: { string } }

local MAX_WORDS = 4 -- targets with text at the same time, over all owners
local MERGE, SPLIT = 40, 54 -- pixels; the gap keeps two signs from joining and parting all the time
local WIDTH, HEIGHT = 120, 50 -- units of the interface, between two signs with words
local SIDEWAYS, UP, DOWN = 62, 12, 48 -- units a sign with words needs round its dot
local STEP = 0.15 -- seconds; words that change every frame cannot be read
local LOYALTY = 0.85 -- a sign that has words keeps them until another one is clearly better
local PLAIN: Look = { words = false, hidden = false, more = "" }

local claims: { [string]: Claim } = {}
local looks: { [string]: Look } = {}
local leads: { [string]: string } = {} -- sign -> the one it was joined to
local solvedAt = -math.huge
local isDirty = false

-- Other parts of the interface ----------------------------------------------------------------

local reserved: { GuiObject } = {}
local rects: { Rect } = {}
local rectsAt = -math.huge

-- No sign stands on the visible children of this frame: menu buttons, the row in the top right corner.
function SignRoom.reserve(frame: GuiObject)
	table.insert(reserved, frame)
end

local function isShown(frame: GuiObject): boolean
	local item: Instance? = frame
	while item and item:IsA("GuiObject") do
		if not item.Visible then
			return false
		end
		item = item.Parent
	end
	return item ~= nil and item:IsA("ScreenGui") and item.Enabled
end

local function readRects()
	table.clear(rects)
	for _, frame in reserved do
		if not isShown(frame) then
			continue
		end
		local rect: Rect = { left = math.huge, top = math.huge, right = -math.huge, bottom = -math.huge }
		for _, child in frame:GetChildren() do
			if child:IsA("GuiObject") and child.Visible and child.AbsoluteSize.X > 0 and child.AbsoluteSize.Y > 0 then
				local from, size = child.AbsolutePosition, child.AbsoluteSize
				rect.left, rect.top = math.min(rect.left, from.X), math.min(rect.top, from.Y)
				rect.right, rect.bottom = math.max(rect.right, from.X + size.X), math.max(rect.bottom, from.Y + size.Y)
			end
		end
		if rect.right > rect.left then
			table.insert(rects, rect)
		end
	end
end

-- The shortest way off a reserved place that stays on the screen. `origin` = AbsolutePosition of the screen of the signs.
local function stepAside(x: number, y: number, view: Vector2, origin: Vector2, scale: number): (number, number)
	local sideways, up, down = SIDEWAYS * scale, UP * scale, DOWN * scale
	for _, rect in rects do
		local left, right = rect.left - origin.X - sideways, rect.right - origin.X + sideways
		local top, bottom = rect.top - origin.Y - down, rect.bottom - origin.Y + up
		if x <= left or x >= right or y <= top or y >= bottom then
			continue
		end
		local newX, newY, best = x, y, math.huge
		for _, way in { { left, y }, { right, y }, { x, top }, { x, bottom } } do
			local toX, toY = way[1], way[2]
			local length = math.abs(toX - x) + math.abs(toY - y)
			if length < best and toX >= sideways and toX <= view.X - sideways and toY >= up and toY <= view.Y - down then
				newX, newY, best = toX, toY, length
			end
		end
		x, y = newX, newY
	end
	return x, y
end

-- Where the sign of a place in the world stands, in pixels: on the place itself, or at the border between `low` and
-- `high` in the direction in which the player has to turn.
function SignRoom.spot(camera: Camera, position: Vector3, low: Vector2, high: Vector2, origin: Vector2, scale: number): (number, number)
	local now = os.clock()
	if now - rectsAt > STEP then
		rectsAt = now
		readRects()
	end
	local at = camera:WorldToViewportPoint(position)
	local x, y = at.X, at.Y
	if at.Z <= 0 or x < low.X or y < low.Y or x > high.X or y > high.Y then
		local way = camera.CFrame:PointToObjectSpace(position)
		local flat = Vector2.new(way.X, -way.Y)
		flat = if flat.Magnitude < 1e-3 then Vector2.new(0, 1) else flat.Unit
		local middle = (low + high) / 2
		local half = Vector2.new(math.max(1, (high.X - low.X) / 2), math.max(1, (high.Y - low.Y) / 2))
		local reach = math.min(half.X / math.max(1e-3, math.abs(flat.X)), half.Y / math.max(1e-3, math.abs(flat.Y)))
		x, y = middle.X + flat.X * reach, middle.Y + flat.Y * reach
	end
	return stepAside(x, y, camera.ViewportSize, origin, scale)
end

-- Who gets words --------------------------------------------------------------------------------

local function gap(a: Claim, b: Claim): number
	return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2)
end

-- Selected first, then the smaller value; signs that already have words count a little less.
local function sortBy(keys: { string }, valueOf: (Claim) -> number)
	local values: { [string]: number } = {}
	for _, key in keys do
		local look = looks[key]
		values[key] = valueOf(claims[key]) * (if look and look.words then LOYALTY else 1)
	end
	table.sort(keys, function(a: string, b: string): boolean
		if claims[a].pinned ~= claims[b].pinned then
			return claims[a].pinned
		elseif values[a] ~= values[b] then
			return values[a] < values[b]
		end
		return a < b
	end)
end

local function solve(view: Vector2, scale: number)
	local keys: { string } = {}
	for key in claims do
		table.insert(keys, key)
	end
	sortBy(keys, function(claim: Claim): number
		return claim.distance
	end)

	-- Signs that lie on each other become one. The list is sorted, so the nearest one leads.
	local grow = math.max(1, scale)
	local groups: { [string]: Group } = {}
	local near: { string } = {} -- leads, nearest first
	local joined: { [string]: string } = {}
	for _, key in keys do
		for _, lead in near do
			local reach = (if leads[key] == lead or leads[lead] == key then SPLIT else MERGE) * grow
			if gap(claims[key], claims[lead]) < reach then
				joined[key] = lead
				table.insert(groups[lead].rest, key)
				break
			end
		end
		if joined[key] == nil then
			groups[key] = { lead = key, rest = {} }
			table.insert(near, key)
		end
	end
	leads = joined

	local central = table.clone(near) -- leads, closest to the middle of the picture first
	local middle = view / 2
	sortBy(central, function(claim: Claim): number
		return (Vector2.new(claim.x, claim.y) - middle).Magnitude
	end)

	local result: { [string]: Look } = {}
	local speaking: { string } = {}
	local left = MAX_WORDS
	local function speak(lead: string)
		local claim = claims[lead]
		if result[lead] or (left <= 0 and not claim.pinned) then
			return
		end
		for _, other in speaking do
			local taken = claims[other]
			if not claim.pinned and math.abs(taken.x - claim.x) < WIDTH * scale and math.abs(taken.y - claim.y) < HEIGHT * scale then
				return -- words on words: this one stays a dot
			end
		end
		left -= 1
		local more, unnamed = "", 0
		for _, key in groups[lead].rest do
			result[key] = { words = false, hidden = true, more = "" }
			if left > 0 or claims[key].pinned then
				left -= 1
				more ..= `\n{claims[key].name} {claims[key].far}`
			else
				unnamed += 1
			end
		end
		if unnamed > 0 then
			more ..= `\n+{unnamed}`
		end
		result[lead] = { words = true, hidden = false, more = more }
		table.insert(speaking, lead)
	end
	-- In turns, so that neither the nearest nor the ones in view take all the words.
	for index = 1, #near do
		speak(near[index])
		speak(central[index])
	end
	looks = result
end

-- Says where a sign stands and answers how it has to look. `name` and `far` are its words, without icons.
function SignRoom.take(
	owner: string,
	id: string,
	sign: { x: number, y: number, distance: number, pinned: boolean, name: string, far: string },
	view: Vector2,
	scale: number
): Look
	local key = `{owner}:{id}`
	if claims[key] == nil then
		isDirty = true
	end
	claims[key] = {
		owner = owner,
		x = sign.x,
		y = sign.y,
		distance = sign.distance,
		pinned = sign.pinned,
		name = sign.name,
		far = sign.far,
	}
	local now = os.clock()
	if isDirty or now - solvedAt > STEP then
		isDirty = false
		solvedAt = now
		solve(view, scale)
	end
	return looks[key] or PLAIN
end

-- Gives back the room of all signs of an owner, or of those that are not in `keep`.
function SignRoom.leave(owner: string, keep: { [string]: boolean }?)
	for key, claim in claims do
		if claim.owner == owner and not (keep and keep[string.sub(key, #owner + 2)]) then
			claims[key] = nil
			looks[key] = nil
			isDirty = true
		end
	end
end

return SignRoom
