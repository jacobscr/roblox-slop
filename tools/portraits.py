"""One sharp picture per model family, three quarter view, and a sheet: python tools/portraits.py OUT_DIR SHEET.jpg name[:label] ...

Same stage as all_round.py, but one model fills the picture and a lamp stands beside the camera.
"""
import io
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from all_round import CLEAR, SETUP, families
from edit_shots import capture
from sync import Studio

AT = (0, 900, -1800)
ONE = """
local stage = workspace.AllRound
local at = Vector3.new(0, 900, -1800)
for _, part in stage:GetChildren() do if part.Size.X < 200 and math.abs(part.Position.X - (at.X + 26.25)) > 5.2 then part:Destroy() end end
local turn = CFrame.Angles(math.rad(-14), 0, 0) * CFrame.Angles(0, math.rad(-32), 0)
local was = CFrame.new(at + Vector3.new(26.25, 0, 0))
for _, part in stage:GetChildren() do if part.Size.X < 200 then part.CFrame = CFrame.new(at) * turn * was:ToObjectSpace(part.CFrame) end end
for _, x in { -12, 14 } do
	local lamp = Instance.new("Part") lamp.Size, lamp.Transparency, lamp.Anchored, lamp.CanCollide = Vector3.one, 1, true, false
	lamp.Position, lamp.Parent = at + Vector3.new(x, 8, -15), stage
	local light = Instance.new("PointLight") light.Range, light.Brightness, light.Color, light.Parent = 46, 0.5, Color3.fromRGB(255, 240, 220), lamp
end
return 1
"""


def main() -> None:
    out, sheet = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    every, studio, made = families([]), Studio(), []
    try:
        for entry in sys.argv[3:]:
            name, _, label = entry.partition(":")
            studio.run(SETUP % (json.dumps([every[name]]), "false", *AT))
            studio.run(ONE)
            eye = [AT[0], AT[1] + 0.3, AT[2] - 8.6]
            capture(studio, "portrait", eye, list(AT))
            time.sleep(0.8)
            image = Image.open(io.BytesIO(capture(studio, "portrait", eye, list(AT)))).convert("RGB")
            w, h = image.size
            image = image.crop(((w - h) // 2, 0, (w + h) // 2, h))
            image = ImageEnhance.Brightness(image).enhance(1.25)
            image.save(out / f"{name}.jpg", quality=90)
            made.append((image.resize((420, 420), Image.LANCZOS), label or name))
    finally:
        print(studio.run(CLEAR))
        studio.close()
    columns = 7
    page = Image.new("RGB", (420 * columns, 460 * -(-len(made) // columns)), (24, 28, 34))
    draw, font = ImageDraw.Draw(page), ImageFont.truetype("arial.ttf", 22)
    for i, (image, label) in enumerate(made):
        x, y = 420 * (i % columns), 460 * (i // columns)
        page.paste(image, (x, y))
        draw.text((x + 10, y + 426), label, fill=(255, 220, 140), font=font)
    page.save(sheet, quality=86)


if __name__ == "__main__":
    main()
