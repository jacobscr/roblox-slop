"""Publishes finished Blender models as private mesh assets on the account that is signed in to Studio.
PERMANENT: only run it for models Jacob has approved by himself, final versions only.

  python tools/upload_models.py --list                      what is up there
  python tools/upload_models.py --doc                       writes the table of ids into docs/assets.md
  python tools/upload_models.py MODEL_DIR name [name ...]   uploads; names that already have an id are skipped
  python tools/upload_models.py --forget name [name ...]    drops ids of models that get a newer version and counts them as replaced
  python tools/upload_models.py --stock [name ...]          puts the uploaded models into ServerStorage.StarPalsModels

Ids go to world/model_ids.json. Afterwards list them in docs/assets.md. Never retries by itself: a second try could leave a second copy.
"""

import json
import re
import sys
from pathlib import Path

from model_preview import WOOD, STOCK, mesh_code
from sync import ROOT, Studio

IDS = ROOT / "world" / "model_ids.json"
REPLACED = 176  # uploaded, but a newer version is in use: count them too
LIMIT = 1400  # for Crystal Hollow (02.01.2027); more only after asking
SEND = """
local part = game.ServerStorage.StarPalsModels:FindFirstChild("%s")
local good, answer = pcall(function()
	return game:GetService("AssetService"):CreatePlatformContentAsync(part.MeshContent.Object, Enum.AssetType.Mesh, { Name = "StarPals %s", Description = "Self-made for Star Pals" }).Uri
end)
if good then
	local function round(k) return math.round(k * 1e4) / 1e4 end
	return "OK " .. answer .. " " .. HttpService:JSONEncode({
		pivot = { round(part.PivotOffset.X), round(part.PivotOffset.Y), round(part.PivotOffset.Z) }, material = part.Material.Name, double = part.DoubleSided, color = part.Color:ToHex(),
	})
end
return "FAILED " .. (if type(answer) == "table" then HttpService:JSONEncode(answer) else tostring(answer))
"""
TAKE = """
local name, uri, x, y, z = "%s", "%s", %f, %f, %f
local part = game:GetService("AssetService"):CreateMeshPartAsync(Content.fromUri(uri), { CollisionFidelity = Enum.CollisionFidelity.%s, RenderFidelity = Enum.RenderFidelity.%s })
part.Name = name part.Anchored = true part.Color = Color3.fromHex("%s") part.Material = Enum.Material.%s part.DoubleSided = %s
if part.Material == Enum.Material.Wood then part.TextureID = "%s" end
part.PivotOffset = CFrame.new(x, y, z)
local texture = "%s"
if texture ~= "" then -- hero pieces: a painted texture that can still be tinted (SurfaceAppearance.Color)
	local paint = Instance.new("SurfaceAppearance")
	paint.Name = "Paint"
	paint.ColorMapContent = Content.fromUri(texture)
	paint.Parent = part
end
part.Parent = game.ServerStorage.StarPalsModels
return name .. " " .. tostring(part.Size)
"""


DUNES = set("basalt_broken basalt_columns basalt_scree basalt_slab basalt_wall sand_arch sand_niche sand_tower sand_wall sand_wall_low wind_ring_high wind_ring_low wind_ring_mid wind_rock "
            "clay_house creeper_root_a creeper_root_b dune_well dust_filter fan_palm fan_palm_old fan_palm_young sail_roof sand_drift trader_place".split())  # later models of the place start with dn_


def shape(name: str) -> str:
    """Only rocks are solid themselves, everything else has its own boxes. Pink Dunes: what is hard is solid itself, leaves, cloth and ripples never."""
    if name.startswith("gh_"):  # Crystal Hollow: slate and crystals are solid themselves, what people built has its own boxes
        return "PreciseConvexDecomposition" if (name.endswith(("_rock", "_body")) or name.startswith("gh_cap")) and not name.startswith(("gh_far", "gh_shards")) else "Box"
    if name.startswith("dn_") or name in DUNES or name.rsplit("_", 1)[0] in DUNES:
        soft = name.endswith(("_leaves", "_fabric", "_glow", "_far")) or name.startswith("sand_ripples")
        return "Box" if soft else "Hull" if name.startswith("sand_drift") else "PreciseConvexDecomposition"
    if name.startswith(("cliff", "outcrop", "slab", "rock_", "waterfall_lip")):
        return "PreciseConvexDecomposition"
    return "Hull" if name.startswith(("boulder", "rubble", "scree", "plunge", "stepping", "river_bank", "sign_stone")) else "Box"


def take(name: str, entry: dict) -> str:
    fine = "Precise" if name.startswith(("ways_", "cloud_", "far_range", "water_", "space_globe_", "space_planet_", "space_moon_", "space_whale_", "space_rock_hole", "space_station")) else "Automatic"
    return TAKE % (name, entry["uri"], *entry["pivot"], shape(name), fine, entry.get("color", "ffffff"), entry.get("material", "SmoothPlastic"), "true" if entry.get("double") else "false", WOOD, entry.get("texture", ""))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ids = json.loads(IDS.read_text()) if IDS.exists() else {}
    if sys.argv[1:] == ["--list"]:
        print(len(ids), "of", LIMIT, json.dumps(ids, indent=1))
        return
    if sys.argv[1:2] == ["--forget"]:
        gone = [name for name in sys.argv[2:] if ids.pop(name, None)]
        me = Path(__file__)
        me.write_text(re.sub(r"(?m)^REPLACED = \d+", f"REPLACED = {REPLACED + len(gone)}", me.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        IDS.write_text(json.dumps(ids, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
        print("forgot", gone)
        return
    if sys.argv[1:2] == ["--twins"]:  # same mesh under another name, no upload: {"new": {"use": "old", "shift": [x, y, z]}}
        for name, one in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")).items():
            if one["use"] in ids:
                ids[name] = {**ids[one["use"]], "pivot": [round(a - b, 4) for a, b in zip(ids[one["use"]]["pivot"], one["shift"])], "twin": one["use"]}
        IDS.write_text(json.dumps(ids, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
        return
    if sys.argv[1:] == ["--doc"]:
        path = ROOT / "docs" / "assets.md"
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        head, rest = text.split("<!-- modelle -->")
        own = sum("twin" not in one for one in ids.values())
        count = own + REPLACED
        rows = "".join(f"| {name} | {re.search(r'\d+', entry['uri'])[0]} |\n" for name, entry in sorted(ids.items()))
        table = f"\n**Zähler: {count}** ({own} in Gebrauch, {REPLACED} ersetzt)\n\n| Name | ID |\n|---|---|\n{rows}"
        path.write_text(head + "<!-- modelle -->" + table + "<!-- /modelle -->" + rest.split("<!-- /modelle -->")[1], encoding="utf-8", newline="\n")
        print(count)
        return
    studio = Studio()
    try:
        if sys.argv[1] == "--stock":
            wanted = sys.argv[2:] or sorted(name for name in ids if not name.endswith("_skin"))
            studio.run(STOCK % json.dumps(wanted))
            if not sys.argv[2:]:  # previews do not survive saving
                print(studio.run("local ids, n = game:GetService('HttpService'):JSONDecode([==[" + json.dumps(wanted) + "]==]), 0 for _, one in game.ServerStorage.StarPalsModels:GetChildren() do if not table.find(ids, one.Name) then one:Destroy() n += 1 end end return n .. ' previews removed'"))
            for name in wanted:
                print(studio.run(take(name, ids[name])), flush=True)
            return
        folder, ready = Path(sys.argv[1]), "--ready" in sys.argv  # --ready: tools/heroes.py already put the piece there, with its bones and UVs
        for name in [one for one in sys.argv[2:] if one != "--ready"]:
            if name in ids:
                print("already there:", name)
                continue
            assert sum("twin" not in one for one in ids.values()) + REPLACED < LIMIT, "limit reached"
            if not ready and not name.endswith("_skin"):  # animals with bones: put there by tools/skin.py
                studio.run(STOCK % json.dumps([name]))
                print(studio.run(mesh_code(folder / f"{name}.json")))
            answer = studio.run('local HttpService = game:GetService("HttpService")\n' + SEND % (name, name))
            print(name, answer[:300], flush=True)
            if not answer.startswith("OK "):
                break
            uri, rest = answer[3:].split(" ", 1)
            ids[name] = {"uri": uri, **json.loads(rest)}
            IDS.write_text(json.dumps(ids, indent=1, sort_keys=True) + "\n")
    finally:
        studio.close()


if __name__ == "__main__":
    main()
