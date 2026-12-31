--!strict
-- The landing beacon of one site: a column of light on the globe with a ring on top. The ship flies down through it.
-- `at`: on the surface, Y axis out of the planet (Globes.siteFrame).
--
--   ring       at Height (default 250) over the ground, outside of the air shells; opening 88 wide
--   GateVolume invisible, 80 wide and 60 high around the ring. The PC agent adds the tag LandingGate, SiteId, MinRocket.
--   NamePoint  35 over the ring, for the name of the site
-- Locked: grey violet instead of the planet's colour, a friendly padlock in the opening instead of the arrows.

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

export type Options = {
	siteId: string?,
	color: Color3?, -- of the planet
	locked: boolean?,
	height: number?,
}

local V = Vector3.new
local RADIUS, TUBE = 49, 10
local LOCKED = Forms.SPACE.haze

local Beacons = {}

local function padlock(model: Model, at: CFrame)
	local lock = Forms.model(model, "Lock")
	local add = Forms.adder(lock, at)
	local body = add("Body", "Egg", V(40, 32, 18), CFrame.new(0, -4, 0), Kit.GOLD)
	Forms.ring(add, "Shackle", CFrame.new(0, 8, 0) * Forms.turn(90, 0, 0), {
		radius = 12, tube = 6, segments = 7, colors = { Kit.CREAM }, from = -90, to = 90,
	})
	for _, side in { -1, 1 } do
		add(if side < 0 then "PostLeft" else "PostRight", "Upright", V(6, 10, 6), CFrame.new(12 * side, 6, 0), Kit.CREAM)
	end
	for index, z in { -9, 9 } do -- readable from both sides
		add(`Hole_0{index}`, "Ball", Vector3.one * 8, CFrame.new(0, -2, z), Kit.INK)
		add(`Slot_0{index}`, "Egg", V(4, 11, 5), CFrame.new(0, -7, z), Kit.INK)
	end
	Kit.setPivot(lock, body, at)
	Forms.motion(lock, { spin = 20 })
end

-- Example: height 250 on Pompom: the ring is 950 from the middle of the planet, the outer air shell ends at 860.
function Beacons.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local locked = options.locked == true
	local color = if locked then LOCKED else options.color or Forms.POMPOM.base
	local bright = Kit.mix(color, Kit.WHITE, 0.4)
	local height = options.height or 250
	local model = Forms.model(parent, "Beacon_" .. (options.siteId or "site"), true)
	model:SetAttribute("Locked", locked)
	local add = Forms.adder(model, at)

	local foot = add("Foot", "Egg", V(120, 30, 120), CFrame.new(0, 14, 0), bright)
	add("FootGlow", "Upright", V(84, 6, 84), CFrame.new(0, 29, 0), color, Forms.NEON)
	local reach = height - 26
	for index, layer in { { wide = 16, alpha = 0.45 }, { wide = 36, alpha = 0.76 }, { wide = 60, alpha = 0.88 } } do
		local look = Forms.glow(if locked then math.min(layer.alpha + 0.12, 0.95) else layer.alpha)
		local beam = add(`Column_0{index}`, "Upright", V(layer.wide, reach, layer.wide), CFrame.new(0, 26 + reach / 2, 0), bright, look)
		beam:SetAttribute("Pulse", 0.25)
		beam:SetAttribute("PulseSeconds", 3)
	end

	local gate = Forms.model(model, "Gate")
	local gateAt = at * CFrame.new(0, height, 0)
	local addGate = Forms.adder(gate, gateAt)
	local ring = Forms.ring(addGate, "Ring", CFrame.identity, {
		radius = RADIUS, tube = TUBE, segments = 16, colors = if locked then { Kit.INK, LOCKED } else { Kit.CREAM, Kit.CREAM, color, color },
	})
	for index = 1, if locked then 0 else 6 do -- lamps, seen against the sky from every side
		local lamp = Forms.around(index * 60, RADIUS + TUBE * 0.55)
		addGate(`Lamp_0{index}`, "Ball", Vector3.one * 7, lamp, Forms.SPACE.lamp, Forms.NEON)
	end
	Kit.setPivot(gate, ring[1], gateAt)
	Forms.motion(gate, { spin = if locked then 0 else 8 })

	if locked then
		padlock(model, gateAt * Forms.turn(90, 0, 0)) -- its front looks up, to whoever arrives
	else
		local arrows = Forms.model(model, "Arrows")
		local arrowsAt = at * CFrame.new(0, height + 44, 0)
		local addArrow = Forms.adder(arrows, arrowsAt)
		local first: Part? = nil
		for index, wide in { 34, 22, 10 } do -- three plates that get smaller: an arrow that points down from all sides
			local part = addArrow(`Arrow_0{index}`, "Egg", V(wide, 9, wide), CFrame.new(0, 10 - index * 9, 0), bright, Forms.glow(0.1 * index))
			first = first or part
		end
		Kit.setPivot(arrows, first :: Part, arrowsAt)
		Forms.motion(arrows, { bob = 8, bobSeconds = 2 })
	end

	local volume = Forms.marker(model, "GateVolume", gateAt, V(80, 60, 80))
	if options.siteId then
		volume:SetAttribute("SiteId", options.siteId)
	end
	Forms.marker(model, "NamePoint", gateAt * CFrame.new(0, 85, 0))
	Kit.setPivot(model, foot, at)
	return model
end

return Beacons
