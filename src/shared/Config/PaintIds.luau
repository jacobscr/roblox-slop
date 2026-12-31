--!strict
-- Written by tools/upload_paints.py: private image assets, painted by tools/paint. Listed in docs/assets.md.

export type Faces = { [string]: string }

local PaintIds = {}

-- MaterialVariant name -> colour map
PaintIds.textures = {} :: { [string]: string }

-- "<lighting>_<mood>" -> face -> image
PaintIds.skies = {} :: { [string]: Faces }

return PaintIds
