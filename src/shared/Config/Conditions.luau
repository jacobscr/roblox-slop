--!strict
-- Day/night cycle and weather events. Night = (t % cycleLength) >= dayLength.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local SpaceZones = require(script.Parent.SpaceZones)

local rgb = Color3.fromRGB

local weatherList: { Types.WeatherDef } = {
	{
		id = "bubble_rain",
		planet = "pompom",
		name = "Bubble Rain",
		variantName = "Bubbly",
		luck = 0.35,
		startKey = "weather.bubble_rain.start",
		endKey = "weather.bubble_rain.end",
		color = rgb(140, 225, 255),
	},
	{
		id = "aurora",
		planet = "glimmer",
		name = "Aurora",
		variantName = "Aurora",
		luck = 0.35,
		startKey = "weather.aurora.start",
		endKey = "weather.aurora.end",
		color = rgb(110, 255, 190),
	},
}

local weatherById: { [string]: Types.WeatherDef } = {}
for _, def in weatherList do
	weatherById[def.id] = def
end
-- The tides of the Starsea have their own clock (SpaceZones.tideAt), so they are not in the list.
for _, def in SpaceZones.weather do
	weatherById[def.id] = def
end

return Freeze.deep({
	dayLength = 600,
	nightLength = 300,
	goldSeconds = 120, -- low sun before the night, on sites that have a preset for it
	cycleLength = 900,
	weatherInterval = 600, -- start to start, planets take turns
	weatherDuration = 180,
	weather = { list = weatherList, byId = weatherById },
})
