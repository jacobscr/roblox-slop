--!strict
-- Written by tools/upload_paints.py: private image assets, painted by tools/paint. Listed in docs/assets.md.

export type Faces = { [string]: string }

local PaintIds = {}

-- MaterialVariant name -> colour map
PaintIds.textures = {
	SP_MeadowLawn = "rbxassetid://116261716213627&version=1",
	SP_WaterStreaks = "rbxassetid://73779657128343&version=1",
	SP_WoodGrain = "rbxassetid://94024388236706&version=1",
} :: { [string]: string }

-- "<lighting>_<mood>" -> face -> image
PaintIds.skies = {
	pompom_meadow_day = {
		Front = "rbxassetid://110124520506572&version=1",
		Left = "rbxassetid://113803364811807&version=1",
		Back = "rbxassetid://73147558793550&version=1",
		Right = "rbxassetid://106757545616421&version=1",
		Up = "rbxassetid://71023782252983&version=1",
		Down = "rbxassetid://138922677385272&version=1",
	},
	pompom_meadow_event = {
		Front = "rbxassetid://77227246797181&version=1",
		Left = "rbxassetid://93967177066857&version=1",
		Back = "rbxassetid://97985514843144&version=1",
		Right = "rbxassetid://131715244949390&version=1",
		Up = "rbxassetid://134018433720229&version=1",
		Down = "rbxassetid://126298456966437&version=1",
	},
	pompom_meadow_night = {
		Front = "rbxassetid://122567308912477&version=1",
		Left = "rbxassetid://70947073478990&version=1",
		Back = "rbxassetid://136295436330173&version=1",
		Right = "rbxassetid://119336259225140&version=1",
		Up = "rbxassetid://124186879150416&version=1",
		Down = "rbxassetid://113186792118810&version=1",
	},
} :: { [string]: Faces }

-- name of an icon in UI/Kit -> image
PaintIds.icons = {
	alien = "rbxassetid://112267085971362&version=1",
	aurora = "rbxassetid://89033693275195&version=1",
	auto = "rbxassetid://78509649833877&version=1",
	beamer = "rbxassetid://128669521249613&version=1",
	book = "rbxassetid://134133750758557&version=1",
	bubble_rain = "rbxassetid://99157947596215&version=1",
	buddy = "rbxassetid://113745736573728&version=1",
	calm = "rbxassetid://103183405865935&version=1",
	chances = "rbxassetid://114166631106872&version=1",
	check = "rbxassetid://121206623395978&version=1",
	click = "rbxassetid://98294304840407&version=1",
	clock = "rbxassetid://132342648263314&version=1",
	day = "rbxassetid://113654670950066&version=1",
	drop = "rbxassetid://96022060972839&version=1",
	gem = "rbxassetid://123029559518914&version=1",
	gift = "rbxassetid://106023517519634&version=1",
	hand = "rbxassetid://92691226187746&version=1",
	leaf = "rbxassetid://88538914400569&version=1",
	left = "rbxassetid://118576718246739&version=1",
	lock = "rbxassetid://94474974578629&version=1",
	map = "rbxassetid://119512056767442&version=1",
	moon_cake = "rbxassetid://89892405543253&version=1",
	night = "rbxassetid://110733369045439&version=1",
	pack = "rbxassetid://70907300636191&version=1",
	rocket = "rbxassetid://92027627295083&version=1",
	scanner = "rbxassetid://84792555630329&version=1",
	sell = "rbxassetid://120245741072200&version=1",
	settings = "rbxassetid://89124056313960&version=1",
	skull = "rbxassetid://76551242050772&version=1",
	sounds = "rbxassetid://125465042548454&version=1",
	speedy_snack = "rbxassetid://95254676231180&version=1",
	star = "rbxassetid://88072529349471&version=1",
	star_candy = "rbxassetid://129920459350020&version=1",
	stardust = "rbxassetid://72933515533373&version=1",
	tap = "rbxassetid://130901760461780&version=1",
	tasks = "rbxassetid://120269426389025&version=1",
	treat = "rbxassetid://119147483960728&version=1",
} :: { [string]: string }

return PaintIds
