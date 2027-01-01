"""Paints the final skies and ground textures in Edit and publishes them as private images on the account that is
signed in to Studio. PERMANENT: only run it for images Jacob has approved by himself.

  python tools/upload_paints.py --list
  python tools/upload_paints.py SP_MeadowLawn                 one texture
  python tools/upload_paints.py pompom_meadow_day             the six faces of one sky
  python tools/upload_paints.py file SP_WaterStreaks PICTURE.png     one finished picture, up to 256 x 256
  python tools/upload_paints.py grey SP_WoodGrain PICTURE.png        the same, only grey, up to 512 x 512
  python tools/upload_paints.py icons FOLDER                  menu icons painted by tools/paint/icons.py

Images that already have an id in src/shared/Config/PaintIds.luau are skipped, so a stopped run can go on.
Afterwards: python tools/sync.py, and list the ids in docs/assets.md.
"""

import base64
import json
import re
import sys
from pathlib import Path

from PIL import Image

from paint_preview import push_painters
from sync import ROOT, Studio

IDS = ROOT / "src" / "shared" / "Config" / "PaintIds.luau"
FACES = ("Front", "Left", "Back", "Right", "Up", "Down")
TEXTURES = ("SP_MeadowLawn", "SP_MeadowPath", "SP_MeadowCliff")
SKIES = ("pompom_meadow_day", "pompom_meadow_night", "pompom_meadow_event")
UPLOAD = """
local shared = game.ServerStorage.PaintRun
local AssetService = game:GetService("AssetService")
local good, answer = pcall(function()
	local Paints, Sky, Tex = require(shared.Paints), require(shared.SkyPainter), require(shared.TexturePainter)
	local name, face = "%s", "%s"
	local pixels, size
	if face == "" then
		size = Paints.textureSize
		pixels = Tex.paint(Paints.textures[name], size)
	else
		local site, mood = string.match(name, "^(.+)_(%%a+)$")
		pixels, size = Sky.paintOne(Paints.skies[site][mood], face, Paints.skySize)
	end
	local extent = Vector2.new(size, size)
	local image = AssetService:CreateEditableImage({ Size = extent })
	image:WritePixelsBuffer(Vector2.zero, extent, pixels)
	local title = "StarPals " .. name .. (if face == "" then "" else " " .. face)
	local content = AssetService:CreatePlatformContentAsync(image, Enum.AssetType.Image, { Name = title, Description = "Self-painted for Star Pals" })
	image:Destroy()
	return content.Uri
end)
if good then return "OK " .. answer end
return "FAILED " .. (if type(answer) == "table" then game:GetService("HttpService"):JSONEncode(answer) else tostring(answer))
"""

GREY = """
	local grey = EncodingService:Base64Decode(buffer.fromstring("%s"))
	local pixels = buffer.create(buffer.len(grey) * 4)
	for i = 0, buffer.len(grey) - 1 do buffer.writeu32(pixels, i * 4, 0xFF000000 + buffer.readu8(grey, i) * 0x10101) end
"""
ICONS = (  # file name; the name in UI/Kit.luau is the same unless ICON_NAMES says otherwise
    "book backpack tasks settings gift starmap rocket stardust chances treat speedy_snack star_candy moon_cake "
    "day night bubble_rain aurora lock buddy beamer scanner medal_star "
    "tap click left auto sounds calm alien clock check hand sell leaf drop gem skull"
).split()
ICON_NAMES = {"backpack": "pack", "starmap": "map", "medal_star": "star"}
UPLOAD_ICON = """
local AssetService, EncodingService = game:GetService("AssetService"), game:GetService("EncodingService")
local good, answer = pcall(function()
	local pixels = EncodingService:Base64Decode(buffer.fromstring("%s"))
	local extent = Vector2.new(%d, %d)
	assert(buffer.len(pixels) == extent.X * extent.Y * 4, "size")
	local image = AssetService:CreateEditableImage({ Size = extent })
	image:WritePixelsBuffer(Vector2.zero, extent, pixels)
	local content = AssetService:CreatePlatformContentAsync(image, Enum.AssetType.Image, { Name = "StarPals icon %s", Description = "Self-painted for Star Pals" })
	image:Destroy()
	return content.Uri
end)
if good then return "OK " .. answer end
return "FAILED " .. (if type(answer) == "table" then game:GetService("HttpService"):JSONEncode(answer) else tostring(answer))
"""


def known_icons() -> dict:
    text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
    return dict(re.findall(r'^\t(\w+) = "([^"]+)",$', text.partition("PaintIds.icons")[2], re.M))


def upload_icons(folder: Path) -> None:
    ids = known_icons()
    studio = Studio()
    try:
        for file in ICONS:
            name = ICON_NAMES.get(file, file)
            if name in ids:
                print("already there:", name, ids[name])
                continue
            picture = Image.open(folder / f"{file}.png").convert("RGBA")
            answer = studio.run(UPLOAD_ICON % (base64.b64encode(picture.tobytes()).decode(), *picture.size, name))
            print(name, answer[:300], flush=True)
            if not answer.startswith("OK "):
                break  # never retry by itself: a second try could leave a second copy
            ids[name] = answer[3:].strip()
            rows = "".join(f'\t{key} = "{uri}",\n' for key, uri in sorted(ids.items()))
            text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
            text = re.sub(r"PaintIds\.icons = \{.*?\} ::", lambda _: "PaintIds.icons = {\n" + rows + "} ::", text, flags=re.S)
            IDS.write_text(text, encoding="utf-8", newline="\n")
    finally:
        studio.close()


def save(ids: dict) -> None:
    textures = "".join(f'\t{name} = "{uri}",\n' for (name, face), uri in sorted(ids.items()) if not face)
    skies = ""
    for sky in sorted({name for name, face in ids if face}):
        faces = "".join(f'\t\t{face} = "{ids[sky, face]}",\n' for face in FACES if (sky, face) in ids)
        skies += f"\t{sky} = {{\n{faces}\t}},\n"
    text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
    text = re.sub(r"PaintIds\.textures = \{.*?\} ::", lambda _: "PaintIds.textures = {" + ("\n" + textures if textures else "") + "} ::", text, flags=re.S)
    text = re.sub(r"PaintIds\.skies = \{.*?\} :: \{ \[string\]: Faces", lambda _: "PaintIds.skies = {" + ("\n" + skies if skies else "") + "} :: { [string]: Faces", text, flags=re.S)
    IDS.write_text(text, encoding="utf-8", newline="\n")


def known() -> dict:
    text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
    ids = {(name, ""): uri for name, uri in re.findall(r'^\t(SP_\w+) = "([^"]+)",$', text, re.M)}
    for sky, body in re.findall(r"^\t(\w+) = \{\n(.*?)^\t\},$", text, re.M | re.S):
        for face, uri in re.findall(r'^\t\t(\w+) = "([^"]+)",$', body, re.M):
            ids[sky, face] = uri
    return ids


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["icons"]:
        upload_icons(Path(sys.argv[2]))
        return
    ids = known()
    if sys.argv[1:2] in (["file"], ["grey"]):
        grey = sys.argv[1] == "grey"
        name, picture = sys.argv[2], Image.open(sys.argv[3]).convert("L" if grey else "RGBA")
        assert name.startswith("SP_") and (name, "") not in ids, "already there"
        studio = Studio()
        code = UPLOAD_ICON
        if grey:
            code = code.replace('\tlocal pixels = EncodingService:Base64Decode(buffer.fromstring("%s"))\n', GREY.lstrip("\n"))
        answer = studio.run(code % (base64.b64encode(picture.tobytes()).decode(), *picture.size, name))
        studio.close()
        print(name, answer[:300])
        if answer.startswith("OK "):
            ids[name, ""] = answer[3:].strip()
            save(ids)
        return
    if sys.argv[1:] == ["--list"]:
        print(json.dumps({" ".join(key).strip(): uri for key, uri in ids.items()}, indent=1))
        return
    wanted = []
    for name in sys.argv[1:]:
        assert name in TEXTURES + SKIES, name
        wanted += [(name, "")] if name in TEXTURES else [(name, face) for face in FACES]
    studio = Studio()
    try:
        push_painters(studio)
        for key in wanted:
            if key in ids:
                print("already there:", *key, ids[key])
                continue
            answer = studio.run(UPLOAD % key)
            print(*key, answer)
            if not answer.startswith("OK "):
                break  # never retry by itself: a second try could leave a second copy
            ids[key] = answer[3:].strip()
            save(ids)
    finally:
        studio.run('local run = game.ServerStorage:FindFirstChild("PaintRun") if run then run:Destroy() end')
        studio.close()


if __name__ == "__main__":
    main()
