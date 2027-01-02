--!strict
-- How a species behaves in the beam. One learns it by heart: the word stands on the catch panel and in the book.
-- Species without an entry are calm. Commons and uncommons are mostly calm, they have to stay easy.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)

local list: { Types.TemperDef } = {
	{ id = "calm", nameKey = "temper.calm", hintKey = "temper.calm.hint", curious = 1, shy = 1, warning = 1, fade = 1, hurry = 1, peek = 0 },
	-- Short looks, short scares: many changes.
	{ id = "jumpy", nameKey = "temper.jumpy", hintKey = "temper.jumpy.hint", curious = 0.72, shy = 0.6, warning = 1, fade = 1, hurry = 1, peek = 0 },
	-- Long looks, but it nods off when nobody shines.
	{ id = "dreamy", nameKey = "temper.dreamy", hintKey = "temper.dreamy.hint", curious = 1.2, shy = 1.35, warning = 0.95, fade = 2, hurry = 1, peek = 0 },
	-- Gets more nervous the longer it takes, so a strong lamp pays off most here.
	{ id = "stubborn", nameKey = "temper.stubborn", hintKey = "temper.stubborn.hint", curious = 1.15, shy = 1, warning = 1, fade = 1, hurry = 0.9, peek = 0 },
	-- Looks out once without meaning it. Who shines then startles it.
	{ id = "playful", nameKey = "temper.playful", hintKey = "temper.playful.hint", curious = 1, shy = 1.45, warning = 1, fade = 1, hurry = 1, peek = 0.6 },
}

local bySpecies: { [string]: Types.TemperId } = {
	-- Bubble Meadow
	blumsy = "jumpy",
	hummbo = "jumpy",
	glubbin = "playful",
	noctulip = "dreamy",
	pearlo = "stubborn",
	solmellow = "stubborn",
	-- Pink Dunes
	boldozy = "dreamy",
	fennip = "jumpy",
	kitelo = "playful",
	melodune = "dreamy",
	duskaboo = "playful",
	mirajoo = "playful",
	razkorn = "stubborn",
	-- Crystal Hollow
	flapsi = "jumpy",
	opalou = "stubborn",
	lumello = "dreamy",
	quartzel = "jumpy",
	starloom = "dreamy",
	kaleidoo = "playful",
	-- Frost Lake
	glissy = "jumpy",
	sealumi = "playful",
	hushoo = "dreamy",
	lunafin = "dreamy",
	auroo = "stubborn",
	polaroo = "stubborn",
	glaskrag = "jumpy",
	-- Starsea
	cometot = "jumpy",
	nebbit = "playful",
	flarepup = "jumpy",
	shelluna = "dreamy",
	wispern = "playful",
	mooncalf = "dreamy",
	saturnip = "stubborn",
	veiloo = "playful",
	novabun = "jumpy",
	eclipsoo = "playful",
	vastara = "stubborn",
}

local byId: { [string]: Types.TemperDef } = {}
for _, def in list do
	byId[def.id] = def
end

local function of(alienId: string?): Types.TemperDef
	return byId[if alienId then bySpecies[alienId] or "calm" else "calm"]
end

return Freeze.deep({ list = list, byId = byId, bySpecies = bySpecies, of = of })
