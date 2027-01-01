"""Pictures of the painted planet (tools/model/planet_paint.py, world/SpaceGlobe.luau).

  python tools/planet.py preview FOLDER     puts the pictures on the planet in Edit, for looking only, nothing is uploaded
  python tools/planet.py upload FOLDER      PERMANENT, private images: uploads what has no id yet and notes it in PaintIds.planet

The pictures travel in strips into ServerStorage.PaintRun, like the skies (tools/upload_paints.py).
"""

import base64
import re
import sys
from pathlib import Path

from PIL import Image

from sync import Studio
from upload_paints import IDS, SKY_START

NAMES = [f"planet_land_{k}" for k in range(8)] + ["planet_cloud_a", "planet_cloud_b", "planet_ring", "planet_ring_shadow", "planet_halo"]
STEP = 144000  # bytes per StringValue: 192000 letters, it holds 200000; divisible by 12
PART = 'do local v = Instance.new("StringValue") v.Name = "%d" v.Value = "%s" v.Parent = game.ServerStorage.PaintRun end\n'
IMAGE = """
local AssetService, EncodingService = game:GetService("AssetService"), game:GetService("EncodingService")
local run, size = game.ServerStorage.PaintRun, %d
local pixels, at = buffer.create(size * size * 4), 0
for index = 1, %d do
	local piece = EncodingService:Base64Decode(buffer.fromstring(run[tostring(index)].Value))
	buffer.copy(pixels, at, piece)
	at += buffer.len(piece)
	if index %% 4 == 0 then task.wait() end
end
assert(at == buffer.len(pixels), "the picture did not arrive whole")
local image = AssetService:CreateEditableImage({ Size = Vector2.new(size, size) })
image:WritePixelsBuffer(Vector2.zero, Vector2.new(size, size), pixels)
"""
SHOW = """
local done = 0
for _, part in workspace.World:GetDescendants() do
	if part:IsA("MeshPart") and part:GetAttribute("Paint") == "%s" then
		local skin = part:FindFirstChildOfClass("SurfaceAppearance")
		if skin then skin.ColorMapContent = Content.fromObject(image) else part.TextureContent = Content.fromObject(image) end
		done += 1
	end
end
return "shown on " .. done
"""
SEND = """
local good, answer = pcall(function()
	return AssetService:CreatePlatformContentAsync(image, Enum.AssetType.Image, { Name = "StarPals %s", Description = "Self-painted for Star Pals" }).Uri
end)
image:Destroy()
if good then return "OK " .. answer end
return "FAILED " .. (if type(answer) == "table" then game:GetService("HttpService"):JSONEncode(answer) else tostring(answer))
"""


def known() -> dict:
    text = IDS.read_text(encoding="utf-8").partition("PaintIds.planet = {")[2].partition("}")[0]
    return dict(re.findall(r'(\w+) = "([^"]+)"', text))


def save(ids: dict) -> None:
    text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
    block = "-- painted planet (world/SpaceGlobe.luau): picture -> image\nPaintIds.planet = {\n" + "".join(f'\t{k} = "{v}",\n' for k, v in sorted(ids.items())) + "} :: { [string]: string }\n"
    if "PaintIds.planet = {" in text:
        text = re.sub(r"-- painted planet.*?\n\} :: \{ \[string\]: string \}\n", lambda _: block, text, flags=re.S)
    else:
        text = text.replace("return PaintIds", block + "\nreturn PaintIds")
    IDS.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    mode, folder = sys.argv[1], Path(sys.argv[2])
    ids = known()
    studio = Studio()
    try:
        for name in sys.argv[3:] or NAMES:
            if mode == "upload" and name in ids:
                print("already there:", name)
                continue
            if mode == "preview" and name == "planet_halo":
                continue
            picture = Image.open(folder / f"{name}.png").convert("RGBA")
            data, size = picture.tobytes(), picture.width
            assert picture.height == size
            studio.run(SKY_START)
            parts = [PART % (k + 1, base64.b64encode(data[at:at + STEP]).decode()) for k, at in enumerate(range(0, len(data), STEP))]
            for k in range(0, len(parts), 4):
                studio.run("".join(parts[k:k + 4]) + 'return "strips"')
            answer = studio.run(IMAGE % (size, len(parts)) + (SEND if mode == "upload" else SHOW) % name)
            print(name, answer[:300], flush=True)
            if mode == "upload":
                if not answer.startswith("OK "):
                    break  # never retry by itself: a second try could leave a second copy
                ids[name] = answer[3:].strip()
                save(ids)
    finally:
        studio.run('local run = game.ServerStorage:FindFirstChild("PaintRun") if run then run:Destroy() end')
        studio.close()


if __name__ == "__main__":
    main()
