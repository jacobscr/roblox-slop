"""Every model from every side, before it may stay in the game (docs/STIL.md, Rundum-Prüfung).

  python tools/all_round.py OUT_DIR [--night] [names ...]     pages of three models; each row: front, right, back, left, from above, from below
  python tools/all_round.py OUT_DIR --new DIR                 only the models of which DIR has a piece, before the upload (first: model_preview.py stock DIR)

Takes the uploaded pieces out of ServerStorage.StarPalsModels, puts them on a stage far above the world and clears it again.
"""

import io
import json
import re
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from edit_shots import capture
from sync import ROOT, Studio

AT = (0, 900, -1800)
ROWS = 3
PIECES = re.compile(r"_(metal|metal_head|glow|glow_head|stone|rock|leaves|fabric|wood|timber|cap|sinter|water|flesh|floor|paint|grass|glass|ice|paper|pulse|skin|leg_l|leg_r|wheel|sock|whole|canvas|rope|bark|moss|crystal|low|mid|high|top|stem|cloud|rotor|lining|shell|legs|lens|mud|body|fin_l|fin_r|tail_1|tail_2|dark|outer|metal_b|hand_hour|hand_minute|glow_1|glow_2|glow_3|pylon)$")
SETUP = """
local names, night = game:GetService("HttpService"):JSONDecode([==[%s]==]), %s
local old = workspace:FindFirstChild("AllRound") if old then old:Destroy() end
local stage = Instance.new("Folder") stage.Name = "AllRound" stage.Archivable = false
local at = Vector3.new(%d, %d, %d)
local wall = Instance.new("Part") wall.Anchored, wall.CastShadow, wall.Size = true, false, Vector3.new(220, 160, 1)
wall.Color, wall.Material = Color3.fromRGB(112, 122, 128), Enum.Material.SmoothPlastic
wall.Position, wall.Parent = at + Vector3.new(0, 0, 14), stage
local views = {
	CFrame.identity, CFrame.Angles(0, math.rad(90), 0), CFrame.Angles(0, math.rad(180), 0), CFrame.Angles(0, math.rad(-90), 0),
	CFrame.Angles(math.rad(-62), 0, 0) * CFrame.Angles(0, math.rad(35), 0), CFrame.Angles(math.rad(50), 0, 0) * CFrame.Angles(0, math.rad(35), 0),
}
local stock, out = game.ServerStorage.StarPalsModels, {}
for row, pieces in names do
	local low, high, list = Vector3.one * math.huge, -Vector3.one * math.huge, {}
	for _, name in pieces do
		local source = stock:FindFirstChild(name)
		if source and source:IsA("MeshPart") then
			local middle = source.PivotOffset:Inverse().Position
			low, high = low:Min(middle - source.Size / 2), high:Max(middle + source.Size / 2)
			table.insert(list, source)
		end
	end
	if #list == 0 then table.insert(out, "not in the stock") continue end
	local size, middle = high - low, (low + high) / 2
	local k = 9 / math.max(size.Magnitude * 0.8, 0.1)
	for column, view in views do
		local base = CFrame.new(at + Vector3.new((3.5 - column) * 10.5, ((#names + 1) / 2 - row) * 10.5, 0)) * view -- front to the camera in the -Z; the sun stands behind it
		for _, source in list do
			local part = source:Clone()
			part.Size = source.Size * k
			part.PivotOffset = CFrame.new(source.PivotOffset.Position * k)
			part.Anchored, part.CanCollide = true, false
			part:PivotTo(base * CFrame.new(-middle * k))
			if string.find(part.Name, "glow") and not night then part.Material, part.Color = Enum.Material.SmoothPlastic, Color3.fromRGB(226, 214, 196) end
			part.Parent = stage
		end
	end
	table.insert(out, string.format("%%.1f x %%.1f x %%.1f", size.X, size.Y, size.Z))
end
stage.Parent = workspace
pcall(function() game:GetService("ContentProvider"):PreloadAsync({ stage }) end)
if workspace:GetAttribute("AllRoundClock") == nil then workspace:SetAttribute("AllRoundClock", game.Lighting.ClockTime) end
game.Lighting.ClockTime = if night then 0 else 15
return table.concat(out, "|")
"""
CLEAR = """
local old = workspace:FindFirstChild("AllRound") if old then old:Destroy() end
local clock = workspace:GetAttribute("AllRoundClock")
if clock then game.Lighting.ClockTime = clock workspace:SetAttribute("AllRoundClock", nil) end
return "cleared"
"""


def families(new: list) -> dict:
    found = {}
    for piece in sorted({*json.loads((ROOT / "world" / "model_ids.json").read_text(encoding="utf-8")), *new}):
        if piece not in new and (piece.endswith("_far") or re.match(r"ways|ground_|cloud|far_|cave_?(glow|spore|blue|root|mole)|backdrop", piece)):
            continue
        name = piece
        while PIECES.search(name):
            name = PIECES.sub("", name)
        name = name.replace("space_station_ring", "space_station")
        found.setdefault(name, []).append(piece)
    return {name: pieces for name, pieces in found.items() if not new or set(pieces) & set(new)}


def main() -> None:
    new = []
    if "--new" in sys.argv:
        at = sys.argv.index("--new")
        new = [p.stem for p in Path(sys.argv[at + 1]).glob("*.json")]
        del sys.argv[at : at + 2]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    night, out = "--night" in sys.argv, Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    every = families(new)
    names = [n for n in sorted(every) if not args[1:] or n in args[1:]]
    studio = Studio()
    try:
        capture(studio, "round", [AT[0], AT[1], AT[2] - 30], list(AT))
        for start in range(0, len(names), ROWS):
            page = names[start:start + ROWS]
            sizes = studio.run(SETUP % (json.dumps([every[n] for n in page]), "true" if night else "false", *AT)).split("|")
            capture(studio, "round", [AT[0], AT[1], AT[2] - 30], list(AT))
            time.sleep(1.2)
            data = capture(studio, f"round{start}", [AT[0], AT[1], AT[2] - 30], list(AT))
            image = Image.open(io.BytesIO(data)).convert("RGB")
            draw = ImageDraw.Draw(image)
            for row, name in enumerate(page):
                draw.text((12, int(image.height * (row + 0.06) / len(page))), f"{name}  {sizes[row]}", fill=(255, 255, 0))
            image.save(out / f"{'night' if night else 'day'}_{start // ROWS:02d}.jpg", quality=88)
            print(start // ROWS, *page, flush=True)
    finally:
        print(studio.run(CLEAR))
        studio.close()


if __name__ == "__main__":
    main()
