"""Paints skies and ground textures in Edit, to look at them without a playtest. They are never saved with the place.

  python tools/paint_preview.py                      all textures
  python tools/paint_preview.py pompom_meadow day    textures plus this sky in Lighting
  python tools/paint_preview.py --clean              removes the preview sky
"""

import sys

from sync import Studio

CLEAN = """
local L, S = game:GetService("Lighting"), game:GetService("ServerStorage")
for _, c in L:GetChildren() do if c:IsA("Sky") and c.Name == "SP_Preview" then c:Destroy() end end
for _, name in { "Sky", "Atmosphere" } do
	local kept = S:FindFirstChild(name)
	if kept and not L:FindFirstChildOfClass(name) then kept.Parent = L end
end
return "clean"
"""
PAINT = """
local shared = game.ReplicatedStorage.StarPals.Shared:Clone()
shared.Name = "PaintRun" shared.Parent = game.ServerStorage
local good, message = xpcall(function()
	local began = os.clock()
	local Paints, Sky, Tex = require(shared.Config.Paints), require(shared.SkyPainter), require(shared.TexturePainter)
	local out = {}
	for name, texture in Paints.textures do
		local variant = game:GetService("MaterialService"):FindFirstChild(name)
		if variant then variant.ColorMapContent = Sky.toContent(Tex.paint(texture, Paints.textureSize), Paints.textureSize) end
		table.insert(out, name .. (if variant then "" else " NO VARIANT"))
	end
	table.insert(out, string.format("textures %%.1f s", os.clock() - began))
	if "%s" ~= "" then
		began = os.clock()
		local sky = Sky.paint(Paints.skies["%s"]["%s"], Paints.skySize)
		table.insert(out, string.format("sky %%.1f s", os.clock() - began))
		sky.Name = "SP_Preview" sky.SunAngularSize = if "%s" == "night" then 0 else 9 sky.MoonAngularSize = 0
		local L = game:GetService("Lighting")
		for _, c in L:GetChildren() do if c:IsA("Sky") then if c.Name == "SP_Preview" then c:Destroy() else c.Parent = game.ServerStorage end end end
		sky.Parent = L
	end
	return table.concat(out, ", ")
end, debug.traceback)
shared:Destroy()
return tostring(message)
"""


def main() -> None:
    studio = Studio()
    try:
        if "--clean" in sys.argv:
            print(studio.run(CLEAN))
        else:
            site, mood = (sys.argv[1:3] + ["", ""])[:2]
            print(studio.run(PAINT % (site, site, mood, mood)))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
