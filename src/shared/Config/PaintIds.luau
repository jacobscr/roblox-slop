--!strict
-- Written by tools/upload_paints.py: private image assets, painted by tools/paint. Listed in docs/assets.md.

export type Faces = { [string]: string }

local PaintIds = {}

-- MaterialVariant name -> colour map
PaintIds.textures = {
	SP_CrystalGlow = "rbxassetid://135632642025851&version=1",
	SP_CrystalMurk = "rbxassetid://139663004592355&version=1",
	SP_Dust = "rbxassetid://84082860223203&version=1",
	SP_MeadowLawn = "rbxassetid://116261716213627&version=1",
	SP_Mote = "rbxassetid://72862888051396&version=1",
	SP_Ripple = "rbxassetid://129603717672264&version=1",
	SP_Scrap = "rbxassetid://136232804135079&version=1",
	SP_WaterStreaks = "rbxassetid://73779657128343&version=1",
	SP_WoodGrain = "rbxassetid://94024388236706&version=1",
} :: { [string]: string }

-- "<lighting>_<mood>" -> face -> image
PaintIds.skies = {
	glimmer_hollow_day = {
		Front = "rbxassetid://107981271068179&version=1",
		Left = "rbxassetid://81793362590656&version=1",
		Back = "rbxassetid://104325561479441&version=1",
		Right = "rbxassetid://111608461240911&version=1",
		Up = "rbxassetid://94520181449452&version=1",
		Down = "rbxassetid://91957501096142&version=1",
	},
	glimmer_hollow_night = {
		Front = "rbxassetid://86331952058899&version=1",
		Left = "rbxassetid://95186374927561&version=1",
		Back = "rbxassetid://130388080496404&version=1",
		Right = "rbxassetid://129942489445065&version=1",
		Up = "rbxassetid://140135726257671&version=1",
		Down = "rbxassetid://78890694690643&version=1",
	},
	pompom_meadow_day = {
		Front = "rbxassetid://104314378967123&version=1",
		Left = "rbxassetid://93967021454822&version=1",
		Back = "rbxassetid://96205984689550&version=1",
		Right = "rbxassetid://135660598092890&version=1",
		Up = "rbxassetid://72564941838362&version=1",
		Down = "rbxassetid://102951801689222&version=1",
	},
	pompom_meadow_event = {
		Front = "rbxassetid://121291752366550&version=1",
		Left = "rbxassetid://92167466322678&version=1",
		Back = "rbxassetid://125706737919395&version=1",
		Right = "rbxassetid://100223907447652&version=1",
		Up = "rbxassetid://101139939323997&version=1",
		Down = "rbxassetid://105216413842098&version=1",
	},
	pompom_meadow_night = {
		Front = "rbxassetid://132146435648781&version=1",
		Left = "rbxassetid://133570258305292&version=1",
		Back = "rbxassetid://77589543530454&version=1",
		Right = "rbxassetid://73273025987817&version=1",
		Up = "rbxassetid://84549540635613&version=1",
		Down = "rbxassetid://118851920966937&version=1",
	},
	starsea_day = {
		Front = "rbxassetid://81740187000390&version=1",
		Left = "rbxassetid://106884142543565&version=1",
		Back = "rbxassetid://104359887664827&version=1",
		Right = "rbxassetid://86036337492614&version=1",
		Up = "rbxassetid://71633875126975&version=1",
		Down = "rbxassetid://130389122582071&version=1",
	},
} :: { [string]: Faces }

-- ui = all line icons of the interface in one picture (tools/ui/icons.js, cells in Config/LineIcons)
PaintIds.lines = {
	ui = "rbxassetid://75571031344194&version=1",
} :: { [string]: string }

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

-- painted planet (world/SpaceGlobe.luau): picture -> image
PaintIds.planet = {
	planet_cloud_a = "rbxassetid://85104540027599&version=1",
	planet_cloud_b = "rbxassetid://110723076852938&version=1",
	planet_halo = "rbxassetid://130304267570198&version=1",
	planet_land_0 = "rbxassetid://135307500671224&version=1",
	planet_land_1 = "rbxassetid://119111071483623&version=1",
	planet_land_2 = "rbxassetid://113922544325556&version=1",
	planet_land_3 = "rbxassetid://117745810832591&version=1",
	planet_land_4 = "rbxassetid://94077654672173&version=1",
	planet_land_5 = "rbxassetid://134162602473135&version=1",
	planet_land_6 = "rbxassetid://116169424772492&version=1",
	planet_land_7 = "rbxassetid://125143865248047&version=1",
	planet_ring = "rbxassetid://97485866420304&version=1",
	planet_ring_shadow = "rbxassetid://135060140605104&version=1",
} :: { [string]: string }

-- cloth of the protective suits (tools/suit_cloth.py): suit_<tier>_shirt and _pants -> classic template
PaintIds.suits = {
	suit_1_pants = "rbxassetid://75000155445184&version=1",
	suit_1_shirt = "rbxassetid://85612388837103&version=1",
	suit_2_pants = "rbxassetid://123507312297882&version=1",
	suit_2_shirt = "rbxassetid://77236833076061&version=1",
	suit_3_pants = "rbxassetid://95423931918029&version=1",
	suit_3_shirt = "rbxassetid://131547028831845&version=1",
} :: { [string]: string }

-- pictures of the places for the star map and the flight curtain (docs/bilder/orte): site -> image
PaintIds.places = {
	glimmer_hollow = "rbxassetid://105819080391692&version=1",
	glimmer_lake = "rbxassetid://109653247638757&version=1",
	pompom_dunes = "rbxassetid://136243041873322&version=1",
	pompom_meadow = "rbxassetid://111754750783536&version=1",
} :: { [string]: string }

return PaintIds
