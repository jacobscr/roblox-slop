--!strict
-- Written by tools/upload_paints.py: private image assets, painted by tools/paint. Listed in docs/assets.md.

export type Faces = { [string]: string }

local PaintIds = {}

-- MaterialVariant name -> colour map
PaintIds.textures = {
	SP_MeadowLawn = "rbxassetid://116261716213627&version=1",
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

return PaintIds
