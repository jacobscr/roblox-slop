"""Publishes finished Blender models as private mesh assets on the account that is signed in to Studio.
PERMANENT: only run it for models Jacob has approved by himself, final versions only.

  python tools/upload_models.py --list                      what is up there
  python tools/upload_models.py MODEL_DIR name [name ...]   uploads; names that already have an id are skipped
  python tools/upload_models.py --stock                     puts the uploaded models into ServerStorage.StarPalsModels

Ids go to world/model_ids.json. Afterwards list them in docs/assets.md. Never retries by itself: a second try could leave a second copy.
"""

import json
import sys
from pathlib import Path

from model_preview import MESH, STOCK
from sync import ROOT, Studio

IDS = ROOT / "world" / "model_ids.json"
LIMIT = 200  # what Jacob was asked for
SEND = """
local part = game.ServerStorage.StarPalsModels:FindFirstChild("%s")
local good, answer = pcall(function()
	return game:GetService("AssetService"):CreatePlatformContentAsync(part.MeshContent.Object, Enum.AssetType.Mesh, { Name = "StarPals %s", Description = "Self-made for Star Pals" }).Uri
end)
if good then return "OK " .. answer .. " " .. HttpService:JSONEncode({ part.PivotOffset.X, part.PivotOffset.Y, part.PivotOffset.Z }) end
return "FAILED " .. (if type(answer) == "table" then HttpService:JSONEncode(answer) else tostring(answer))
"""
TAKE = """
local name, uri, x, y, z = "%s", "%s", %f, %f, %f
local part = game:GetService("AssetService"):CreateMeshPartAsync(Content.fromUri(uri))
part.Name = name part.Anchored = true part.Color = Color3.new(1, 1, 1) part.Material = Enum.Material.SmoothPlastic
part.PivotOffset = CFrame.new(x, y, z)
part.Parent = game.ServerStorage.StarPalsModels
return name .. " " .. tostring(part.Size)
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ids = json.loads(IDS.read_text()) if IDS.exists() else {}
    if sys.argv[1:] == ["--list"]:
        print(len(ids), "of", LIMIT, json.dumps(ids, indent=1))
        return
    studio = Studio()
    try:
        if sys.argv[1:] == ["--stock"]:
            studio.run(STOCK % json.dumps(sorted(ids)))
            for name, entry in sorted(ids.items()):
                print(studio.run(TAKE % (name, entry["uri"], *entry["pivot"])))
            return
        folder = Path(sys.argv[1])
        for name in sys.argv[2:]:
            if name in ids:
                print("already there:", name)
                continue
            assert len(ids) < LIMIT, "limit reached"
            if not name.endswith("_skin"):  # animals with bones: put there by tools/skin.py
                studio.run(STOCK % json.dumps([name]))
                print(studio.run(MESH % ((folder / f"{name}.json").read_text(), 0, 0, 0, "game.ServerStorage.StarPalsModels")))
            answer = studio.run('local HttpService = game:GetService("HttpService")\n' + SEND % (name, name))
            print(name, answer[:300], flush=True)
            if not answer.startswith("OK "):
                break
            uri, pivot = answer[3:].split(" ", 1)
            ids[name] = {"uri": uri, "pivot": json.loads(pivot)}
            IDS.write_text(json.dumps(ids, indent=1, sort_keys=True) + "\n")
    finally:
        studio.close()


if __name__ == "__main__":
    main()
