--!strict
-- Every species blinks a sign of its own: one line over a 3 x 3 grid of lights, 1 = top left, 3 = top right, 9 = bottom
-- right. Whoever has caught the species can read it. Three signs stand on a sign stone (docs/WEITERSPIELEN.md).
-- No two signs are the same, not even turned or mirrored; LightSigns.spec checks that.

local Types = require(script.Parent.Parent.Types)
local SpaceAliens = require(script.Parent.SpaceAliens)
local Freeze = require(script.Parent.Parent.Freeze)

local codes: { [string]: string } = {
	tuftle = "1259",
	blibbo = "1568",
	wadlo = "123547",
	blumsy = "248965",
	lillop = "245786",
	hummbo = "159632",
	glubbin = "12658",
	noctulip = "21486",
	pearlo = "247895",
	solmellow = "152698",
	sandoo = "248635",
	pebbo = "24756",
	breezlo = "123685",
	palmoo = "124589",
	boldozy = "126874",
	fennip = "214596",
	kitelo = "215984",
	melodune = "1269",
	duskaboo = "12569",
	mirajoo = "152368",
	razkorn = "123578",
	prizzle = "153698",
	glintle = "152684",
	fungloo = "123584",
	chimbo = "123657",
	flapsi = "125489",
	opalou = "124859",
	lumello = "125786",
	quartzel = "123598",
	starloom = "124568",
	kaleidoo = "215368",
	chillop = "123698",
	flurrbo = "123568",
	mittsy = "247856",
	plungo = "15962",
	glissy = "24586",
	sealumi = "24786",
	hushoo = "24856",
	lunafin = "15698",
	auroo = "24895",
	polaroo = "214756",
	glaskrag = "12589",
	twinkip = "126578",
	moofin = "214586",
	crumbit = "124753",
	zippet = "214896",
	glimsy = "12459",
	snoozle = "126548",
	floofel = "126857",
	orbitoo = "214856",
	cometot = "21586",
	noodlune = "126598",
	nebbit = "215486",
	flarepup = "125684",
	shelluna = "124869",
	wispern = "156874",
	mooncalf = "2486",
	saturnip = "126957",
	veiloo = "21596",
	novabun = "1268",
	eclipsoo = "126985",
	vastara = "12586",
}

-- When a species is happiest; catching it then is one of its five notes in the book. "weather" is the weather of its
-- planet, "trace" a place where the cover moves. The Starsea has its tides for that.
local moments: { [string]: string } = {
	tuftle = "day",
	blibbo = "weather",
	wadlo = "weather",
	blumsy = "day",
	lillop = "night",
	hummbo = "day",
	glubbin = "night",
	noctulip = "trace",
	pearlo = "night",
	solmellow = "day",
	sandoo = "day",
	pebbo = "night",
	breezlo = "weather",
	palmoo = "day",
	boldozy = "night",
	fennip = "night",
	kitelo = "day",
	melodune = "night",
	duskaboo = "weather",
	mirajoo = "day",
	razkorn = "weather",
	prizzle = "day",
	glintle = "night",
	fungloo = "night",
	chimbo = "weather",
	flapsi = "day",
	opalou = "weather",
	lumello = "night",
	quartzel = "day",
	starloom = "weather",
	kaleidoo = "day",
	chillop = "day",
	flurrbo = "day",
	mittsy = "night",
	plungo = "day",
	glissy = "day",
	sealumi = "night",
	hushoo = "night",
	lunafin = "weather",
	auroo = "weather",
	polaroo = "day",
	glaskrag = "night",
	vastara = "comet_pass",
}
for alienId, tide in SpaceAliens.tides do
	moments[alienId] = tide
end

-- spot: reading the stone marks this hidden place. call: reading it makes this species come for certain at the next
-- throw in `at`, until it is caught once.
export type Stone = { id: string, site: string, signs: { string }, spot: string?, call: { alien: string, at: string }? }
local stones: { Stone } = {
	{ id = "meadow_1", site = "pompom_meadow", signs = { "tuftle", "blibbo", "wadlo" }, spot = "meadow_crown" },
	{ id = "meadow_2", site = "pompom_meadow", signs = { "blumsy", "lillop", "hummbo" }, spot = "meadow_grotto" },
	{
		id = "meadow_3",
		site = "pompom_meadow",
		signs = { "glubbin", "noctulip", "pearlo" },
		call = { alien = "solmellow", at = "meadow_scree" },
	},
}
local stoneById: { [string]: Stone } = {}
for _, stone in stones do
	stoneById[stone.id] = stone
end

-- Was it caught at its favourite moment? `weather` is also the tide of the Starsea.
local function isMoment(alienId: string, ctx: Types.CatchContext): boolean
	local wanted = moments[alienId]
	if wanted == "day" then
		return not ctx.night
	elseif wanted == "night" then
		return ctx.night
	elseif wanted == "weather" then
		return ctx.weather ~= nil
	elseif wanted == "trace" then
		return ctx.trace == true
	end
	return wanted ~= nil and ctx.weather == wanted
end

return Freeze.deep({
	codes = codes,
	moments = moments,
	isMoment = isMoment,
	stones = { list = stones, byId = stoneById },
	tag = "SignStone", -- BasePart with the attribute StoneId; its front (-Z) shows the signs
	range = 14, -- studs from the middle of the part
	pollEvery = 0.5, -- seconds
})
