--!strict
-- Written by tools/ui/icons.js: where each line icon stands in the one picture PaintIds.lines.ui. Cells count from the top
-- left, row by row.

local LineIcons = {}

LineIcons.cell = 128 -- pixels
LineIcons.columns = 8

LineIcons.index = {
	book = 0,
	pack = 1,
	tasks = 2,
	settings = 3,
	gift = 4,
	map = 5,
	stardust = 6,
	chances = 7,
	treat = 8,
	speedy_snack = 9,
	star_candy = 10,
	moon_cake = 11,
	day = 12,
	night = 13,
	bubble_rain = 14,
	aurora = 15,
	lock = 16,
	buddy = 17,
	star = 18,
	beamer = 19,
	scanner = 20,
	rocket = 21,
	suit = 22,
	tap = 23,
	left = 24,
	auto = 25,
	click = 26,
	sounds = 27,
	music = 28,
	calm = 29,
	alien = 30,
	clock = 31,
	check = 32,
	hand = 33,
	sell = 34,
	leaf = 35,
	drop = 36,
	gem = 37,
	skull = 38,
	kiosk = 39,
	lure = 40,
	close = 41,
	next = 42,
	up = 43,
	heart = 44,
	talk = 45,
	unknown = 46,
	out = 47,
	away = 48,
	trace = 49,
	soft = 50,
} :: { [string]: number }

return table.freeze(LineIcons)
