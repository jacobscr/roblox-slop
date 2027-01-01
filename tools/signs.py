"""Every sign of the world: measures it and takes pictures from the front, from behind and from both sides (docs/STIL.md, Schilder).

  python tools/signs.py OUT_DIR [--night] [--nopics]

A finding: writing that shines through or glows, is not level, sits out of the middle or runs over its board, or stands on both sides.
"""

import io
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from edit_shots import capture
from sync import Studio

LIST = """
local out = {}
for _, gui in workspace:GetDescendants() do
	local part = gui.Parent
	if not gui:IsA("SurfaceGui") or not part:IsA("BasePart") then continue end
	local texts, bad = {}, {}
	local face = part.Size * Vector3.new(1, 1, 0) * gui.PixelsPerStud
	local low, high = Vector2.one * math.huge, -Vector2.one * math.huge
	for _, item in gui:GetDescendants() do
		if item:IsA("TextLabel") or item:IsA("ImageLabel") then
			if item:IsA("TextLabel") then
				table.insert(texts, (string.gsub(item.Text, "\\n", " ")))
				if item.TextScaled then table.insert(bad, "scaled text") end
				if item.TextBounds.X > item.AbsoluteSize.X + 1 then table.insert(bad, "text wider than its label") end
			end
			low, high = low:Min(item.AbsolutePosition), high:Max(item.AbsolutePosition + item.AbsoluteSize)
		end
	end
	if #texts == 0 or part:IsDescendantOf(workspace.Dev) then continue end
	if gui.AlwaysOnTop then table.insert(bad, "always on top") end
	if gui.Face ~= Enum.NormalId.Front then table.insert(bad, "not on the front") end
	if gui.LightInfluence < 0.6 then table.insert(bad, "glows") end
	if math.abs(part.CFrame.RightVector.Y) > 0.05 then --[[ the open book leans back ]] table.insert(bad, "not level") end
	if low.X < -1 or low.Y < -1 or high.X > face.X + 1 or high.Y > face.Y + 1 then table.insert(bad, "runs over the board") end
	local middle = (low + high) / 2
	if math.abs(middle.X - face.X / 2) > 3 or math.abs(middle.Y - face.Y / 2) > 3 then table.insert(bad, "not in the middle") end
	for _, other in workspace:GetPartBoundsInRadius(part.Position, 0.8) do
		if other ~= part and other:FindFirstChildOfClass("SurfaceGui") and other.CFrame.LookVector:Dot(part.CFrame.LookVector) < -0.8 then
			table.insert(bad, "writing on both sides")
		end
	end
	local p, l, r = part.Position, part.CFrame.LookVector, part.CFrame.RightVector
	table.insert(out, { text = table.concat(texts, " "), path = part:GetFullName(), at = { p.X, p.Y, p.Z }, look = { l.X, l.Y, l.Z }, right = { r.X, r.Y, r.Z }, size = math.max(part.Size.X, part.Size.Y), bad = bad })
end
return game:GetService("HttpService"):JSONEncode(out)
"""


def main() -> None:
    out, night = Path(sys.argv[1]), "--night" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        signs = json.loads(studio.run(LIST))
        seen, rows = {}, []
        for sign in signs:
            print(sign["text"], "|", sign["path"].replace("Workspace.World.", ""), "|", ", ".join(sign["bad"]) or "ok")
        print(len(signs), "signs,", sum(1 for s in signs if s["bad"]), "with findings")
        if "--nopics" in sys.argv:
            return
        clock = studio.run("local c = game.Lighting.ClockTime " + ("game.Lighting.ClockTime = 0 " if night else "") + "return c")
        for sign in signs:
            kind = sign["path"].split(".")[-2] + sign["path"].split(".")[-1]
            if seen.setdefault(kind, 0) >= 2:
                continue  # two of a kind are enough to look at
            seen[kind] += 1
            p, l, r, d = sign["at"], sign["look"], sign["right"], sign["size"] * 1.3 + 3
            row = []
            for a, b in ((1, 0), (-1, 0), (0.55, 0.83), (0.55, -0.83)):
                eye = [p[i] + (l[i] * a + r[i] * b) * d for i in range(3)]
                capture(studio, "sign", eye, p)
                time.sleep(0.3)
                row.append(Image.open(io.BytesIO(capture(studio, "sign", eye, p))).convert("RGB").resize((480, 270)))
            strip = Image.new("RGB", (1920, 270))
            for i, image in enumerate(row):
                strip.paste(image, (i * 480, 0))
            ImageDraw.Draw(strip).text((6, 4), sign["text"] + "  front, back, sides", fill=(255, 255, 0))
            rows.append(strip)
        studio.run(f"game.Lighting.ClockTime = {clock}")
        for start in range(0, len(rows), 7):
            page = rows[start:start + 7]
            sheet = Image.new("RGB", (1920, 270 * len(page)))
            for i, strip in enumerate(page):
                sheet.paste(strip, (0, 270 * i))
            sheet.save(out / f"signs_{'night' if night else 'day'}_{start // 7}.jpg", quality=88)
    finally:
        studio.close()


if __name__ == "__main__":
    main()
