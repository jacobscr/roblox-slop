--!strict
-- The service robots of the outposts: eight builds, each for one job, and the paints they come in.
-- Everybody in Config/Residents, Config/Townsfolk and the crews of Config/Traffic is one of them.
-- The meshes are StarPals.Assets.Bots.<kind> (docs/integration/robots.md), drawn by client/Util/BotModel.

local Freeze = require(script.Parent.Parent.Freeze)

export type Kind = "carrier" | "surveyor" | "gardener" | "mechanic" | "trader" | "marshal" | "warden" | "courier"
export type Look = {
	kind: Kind,
	paint: Color3, -- tints only the mesh "paint"
	wear: number, -- 0 = fresh from the workshop, 1 = long in the sun
	light: Color3, -- lens
	height: number, -- studs
}
export type Build = { height: number, light: Color3, paints: { Color3 } }

local rgb = Color3.fromRGB

-- Earthy and a little faded. Nothing lighter than bone, nothing like candy.
local PAINT = {
	orange = rgb(196, 104, 52),
	teal = rgb(74, 122, 118),
	olive = rgb(110, 116, 72),
	bone = rgb(206, 198, 180),
	ochre = rgb(190, 146, 70),
	rust = rgb(150, 78, 56),
	blue = rgb(82, 100, 128),
	moss = rgb(92, 120, 84),
}
local AMBER, COOL, GREEN = rgb(255, 196, 150), rgb(160, 214, 220), rgb(176, 220, 160)

-- Heights as modelled (tools/model/robots.py), up to the top of the head.
local kinds: { [Kind]: Build } = {
	carrier = { height = 5.6, light = AMBER, paints = { PAINT.orange, PAINT.olive, PAINT.rust } },
	surveyor = { height = 7.7, light = COOL, paints = { PAINT.bone, PAINT.blue, PAINT.ochre } },
	gardener = { height = 5.1, light = GREEN, paints = { PAINT.moss, PAINT.bone, PAINT.teal } },
	mechanic = { height = 6.3, light = AMBER, paints = { PAINT.ochre, PAINT.blue, PAINT.rust } },
	trader = { height = 7.2, light = AMBER, paints = { PAINT.teal, PAINT.rust, PAINT.olive } },
	marshal = { height = 6.9, light = COOL, paints = { PAINT.orange, PAINT.bone, PAINT.ochre } },
	warden = { height = 6.5, light = GREEN, paints = { PAINT.olive, PAINT.teal, PAINT.blue } },
	courier = { height = 6.2, light = COOL, paints = { PAINT.blue, PAINT.orange, PAINT.moss } },
}

-- `paint` = number in the list of the build, `size` = share of its usual height.
local function look(kind: Kind, paint: number, wear: number, size: number?): Look
	local build = kinds[kind]
	return { kind = kind, paint = build.paints[paint], wear = wear, light = build.light, height = build.height * (size or 1) }
end

return table.freeze({
	worn = rgb(118, 108, 96), -- what paint turns into
	kinds = Freeze.deep(kinds),
	look = look,
})
