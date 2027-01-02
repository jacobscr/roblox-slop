"""The protective suits (tools/concept/suit.mjs -> to_json.mjs -> tools/model/from_concept.py) into ReplicatedStorage.StarPals.Assets.Suits.suit_<tier>.

  python tools/suits.py stock             from the uploaded meshes, saved with the place
  python tools/suits.py preview DIR       from the files, nothing is published. tools/model_preview.py clear, then stock, before saving

Each piece keeps its pivot in the middle of its limb; src/client/Util/SuitFit.luau hangs it there.
"""
import json
import sys
from pathlib import Path

from model_preview import STOCK, mesh_code
from sync import Studio
from upload_models import IDS, take

PIECES = {1: "collar belt cuff tail_l tail_r", 2: "collar belt shoulder cuff boot", 3: "collar belt shoulder shoulder_glow cuff boot boot_glow"}
NAMES = [f"suit_{tier}_{piece}" for tier, pieces in PIECES.items() for piece in pieces.split()]
BUILD = """
local stock, assets = game.ServerStorage.StarPalsModels, game.ReplicatedStorage.StarPals.Assets
local old = assets:FindFirstChild("Suits") if old then old:Destroy() end
local suits, count = Instance.new("Folder"), 0
suits.Name, suits.Parent = "Suits", assets
for _, name in game:GetService("HttpService"):JSONDecode([==[%s]==]) do
	local suit, piece = name:match("^(suit_%%d)_(.+)$")
	local folder = suits:FindFirstChild(suit) or Instance.new("Folder")
	folder.Name, folder.Parent = suit, suits
	local part = stock[name]:Clone()
	part.Name, part.Anchored = piece, true
	part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
	part.Material = if piece:find("glow") then Enum.Material.Neon else Enum.Material.SmoothPlastic
	part:PivotTo(CFrame.identity)
	part.Parent = folder
	count += 1
end
return "suits " .. count
"""

if __name__ == "__main__":
    studio = Studio()
    try:
        studio.run(STOCK % json.dumps(NAMES))
        ids = json.loads(IDS.read_text())
        for name in NAMES:
            studio.run(mesh_code(Path(sys.argv[2]) / f"{name}.json") if sys.argv[1] == "preview" else take(name, ids[name]))
        print(studio.run(BUILD % json.dumps(NAMES)))
    finally:
        studio.close()
