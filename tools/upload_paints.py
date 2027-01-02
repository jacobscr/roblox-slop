"""Paints the final skies and ground textures in Edit and publishes them as private images on the account that is
signed in to Studio. PERMANENT: only run it for images Jacob has approved by himself.

  python tools/upload_paints.py --list
  python tools/upload_paints.py SP_MeadowLawn                 one texture
  python tools/upload_paints.py pompom_meadow_day             the six faces of one sky
  python tools/upload_paints.py file SP_WaterStreaks PICTURE.png     one finished picture, up to 256 x 256
  python tools/upload_paints.py grey SP_WoodGrain PICTURE.png        the same, only grey, up to 512 x 512
  python tools/upload_paints.py icons FOLDER                  menu icons painted by tools/paint/icons.py
  python tools/upload_paints.py places docs/bilder/orte       pictures of the places (<site>.jpg, 1024 x 576) for star map and flight curtain;
                                                              a place with an id is skipped, name it to replace it: places FOLDER pompom_dunes
  python tools/upload_paints.py suits FOLDER                  shirts and trousers of the suits (tools/suit_cloth.py), 585 x 559; what has an id is skipped
  python tools/upload_paints.py lines tools/ui/lines.png      ALL line icons of the interface in one picture (node tools/ui/icons.js), REPLACES its id
  python tools/upload_paints.py sky FOLDER pompom_meadow      18 finished faces <mood>_<Face>.png (tools/paint/sky_meadow.py),
                                                              REPLACES the ids of this site; done ones are noted in FOLDER/uploaded.json

Images that already have an id in src/shared/Config/PaintIds.luau are skipped, so a stopped run can go on.
Afterwards: python tools/sync.py, and list the ids in docs/assets.md.
"""

import base64
import hashlib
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
SKIES = ("pompom_meadow_day", "pompom_meadow_night", "pompom_meadow_event", "starsea_day", "glimmer_hollow_day", "glimmer_hollow_night")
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

SKY_ROWS = 48  # rows per StringValue: 1024 x 48 x 3 bytes are 196608 letters, a StringValue holds 200000
SKY_PARTS = 4  # StringValues per call, together about 0.8 MB of Luau
SKY_START = """
local old = game.ServerStorage:FindFirstChild("PaintRun") if old then old:Destroy() end
local run = Instance.new("Folder") run.Name = "PaintRun" run.Archivable = false run.Parent = game.ServerStorage
return "ready"
"""
SKY_PART = """
do local v = Instance.new("StringValue") v.Name = "%d" v.Value = "%s" v.Parent = game.ServerStorage.PaintRun end
"""
UPLOAD_LINES = """
local AssetService, EncodingService = game:GetService("AssetService"), game:GetService("EncodingService")
local good, answer = pcall(function()
	local run, extent = game.ServerStorage.PaintRun, Vector2.new(%d, %d)
	local pixels, at, sum = buffer.create(extent.X * extent.Y * 4), 0, 0
	for index = 1, %d do
		local alpha = EncodingService:Base64Decode(buffer.fromstring(run[tostring(index)].Value))
		for i = 0, buffer.len(alpha) - 1 do
			local value = buffer.readu8(alpha, i)
			buffer.writeu32(pixels, at, 0xFFFFFF + value * 0x1000000) -- white, only as clear as the line says
			sum = (sum * 31 + value) %% 0x100000000
			at += 4
		end
	end
	assert(at == buffer.len(pixels) and sum == %d, "the picture did not arrive whole")
	local image = AssetService:CreateEditableImage({ Size = extent })
	image:WritePixelsBuffer(Vector2.zero, extent, pixels)
	local content = AssetService:CreatePlatformContentAsync(image, Enum.AssetType.Image, { Name = "StarPals line icons", Description = "Self-drawn for Star Pals" })
	image:Destroy()
	return content.Uri
end)
if good then return "OK " .. answer end
return "FAILED " .. (if type(answer) == "table" then game:GetService("HttpService"):JSONEncode(answer) else tostring(answer))
"""
UPLOAD_SKY = """
local AssetService, EncodingService = game:GetService("AssetService"), game:GetService("EncodingService")
local good, answer = pcall(function()
	local run, extent = game.ServerStorage.PaintRun, Vector2.new(%d, %d)
	local pixels, at, sum = buffer.create(extent.X * extent.Y * 4), 0, 0
	for index = 1, %d do
		local rgb = EncodingService:Base64Decode(buffer.fromstring(run[tostring(index)].Value))
		for i = 0, buffer.len(rgb) - 1, 3 do
			local color = buffer.readu16(rgb, i) + buffer.readu8(rgb, i + 2) * 0x10000
			buffer.writeu32(pixels, at, 0xFF000000 + color)
			sum = (sum * 31 + color) %% 0x100000000
			at += 4
		end
		if index %% 4 == 0 then task.wait() end
	end
	assert(at == buffer.len(pixels) and sum == %d, "the picture did not arrive whole")
	local image = AssetService:CreateEditableImage({ Size = extent })
	image:WritePixelsBuffer(Vector2.zero, extent, pixels)
	local content = AssetService:CreatePlatformContentAsync(image, Enum.AssetType.Image, { Name = "StarPals %s", Description = "Self-painted for Star Pals" })
	image:Destroy()
	return content.Uri
end)
if good then return "OK " .. answer end
return "FAILED " .. (if type(answer) == "table" then game:GetService("HttpService"):JSONEncode(answer) else tostring(answer))
"""


def picture_calls(rgb: bytes, width: int, height: int, title: str) -> list:
    """The Luau calls for one picture up to 1024 x 1024: clear, strips into ServerStorage.PaintRun, then put together and upload."""
    step = width * 3 * SKY_ROWS
    parts = [SKY_PART % (k + 1, base64.b64encode(rgb[at:at + step]).decode()) for k, at in enumerate(range(0, len(rgb), step))]
    checksum = 0
    for red, green, blue in zip(rgb[::3], rgb[1::3], rgb[2::3]):
        checksum = (checksum * 31 + red + green * 256 + blue * 65536) % 2**32
    strips = ["".join(parts[k:k + SKY_PARTS]) + 'return "strips"' for k in range(0, len(parts), SKY_PARTS)]
    return [SKY_START, *strips, UPLOAD_SKY % (width, height, len(parts), checksum, title)]


def upload_sky(folder: Path, site: str) -> None:
    moods = [sky[len(site) + 1:] for sky in SKIES if sky.startswith(site + "_")]
    assert moods, f"no sky is known for {site}"
    faces = []  # look at all pictures before the first upload
    for mood in moods:
        for face in FACES:
            picture = Image.open(folder / f"{mood}_{face}.png").convert("RGB")
            assert picture.size == (1024, 1024), (mood, face, picture.size)
            faces.append((f"{site}_{mood}", face, picture.tobytes()))
    log = folder / "uploaded.json"  # hash of the pixels -> id, or "?" while a call is under way
    done = json.loads(log.read_text(encoding="utf-8")) if log.exists() else {}

    def note() -> None:
        log.write_text(json.dumps(done, indent=1), encoding="utf-8")

    ids = known()
    studio = Studio()
    try:
        for sky, face, rgb in faces:
            key = f"{sky} {face} {hashlib.sha256(rgb).hexdigest()[:16]}"
            if done.get(key) == "?":
                print("unclear:", sky, face, f"- an earlier call gave no answer. Look for it in the creator dashboard, then put its id into {log} or delete the line.")
                break
            if key not in done:
                *strips, last = picture_calls(rgb, 1024, 1024, f"{sky} {face}")
                for code in strips:
                    studio.run(code)
                done[key] = "?"
                note()
                answer = studio.run(last)
                print(sky, face, answer[:300], flush=True)
                del done[key]
                if answer.startswith("OK "):
                    done[key] = answer[3:].strip()
                note()
                if key not in done:
                    break  # never retry by itself: a second try could leave a second copy
            else:
                print("already there:", sky, face, done[key])
            ids[sky, face] = done[key]
            save(ids)
    finally:
        studio.run('local run = game.ServerStorage:FindFirstChild("PaintRun") if run then run:Destroy() end')
        studio.close()


def known_in(table: str) -> dict:
    """name -> id in one flat table of PaintIds."""
    text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
    body = text.partition(f"PaintIds.{table} = ")[2].partition("} ::")[0]
    return dict(re.findall(r'^\t(\w+) = "([^"]+)",$', body, re.M))


def save_in(table: str, ids: dict) -> None:
    rows = "".join(f'\t{key} = "{uri}",\n' for key, uri in sorted(ids.items()))
    text = IDS.read_text(encoding="utf-8").replace("\r\n", "\n")
    text, count = re.subn(rf"PaintIds\.{table} = \{{.*?\}} ::", lambda _: f"PaintIds.{table} = {{\n{rows}}} ::", text, flags=re.S)
    assert count == 1, table
    IDS.write_text(text, encoding="utf-8", newline="\n")


def upload_places(folder: Path, again: list, table: str = "places", size: tuple = (1024, 576), kind: str = "jpg") -> None:
    """Never tries twice: after a call without an answer look into the creator dashboard first."""
    ids = known_in(table)
    pictures = {}
    for file in sorted(folder.glob(f"*_*.{kind}")):
        picture = Image.open(file).convert("RGB")
        assert picture.size == size, (file.name, picture.size)
        pictures[file.stem] = picture.tobytes()
    assert pictures and not set(again) - set(pictures), (list(pictures), again)
    wanted = [name for name in pictures if (name in again if again else name not in ids)]
    print("to upload:", wanted or "nothing")
    if not wanted:
        return
    studio = Studio()
    try:
        for name in wanted:
            *strips, last = picture_calls(pictures[name], *size, f"{table[:-1]} {name}")
            for code in strips:
                studio.run(code)
            answer = studio.run(last)
            print(name, answer[:300], flush=True)
            if not answer.startswith("OK "):
                break
            ids[name] = answer[3:].strip()
            save_in(table, ids)
    finally:
        studio.run('local run = game.ServerStorage:FindFirstChild("PaintRun") if run then run:Destroy() end')
        studio.close()


def upload_lines(file: Path) -> None:
    """The icons are white, so only their alpha travels. Never tries twice: without an answer look into the creator dashboard first."""
    picture = Image.open(file).convert("RGBA")
    assert picture.size == (1024, 1024), picture.size
    alpha, step = picture.getchannel("A").tobytes(), 1024 * 128
    parts = [SKY_PART % (k + 1, base64.b64encode(alpha[at:at + step]).decode()) for k, at in enumerate(range(0, len(alpha), step))]
    checksum = 0
    for value in alpha:
        checksum = (checksum * 31 + value) % 2**32
    studio = Studio()
    try:
        studio.run(SKY_START)
        for k in range(0, len(parts), SKY_PARTS):
            studio.run("".join(parts[k:k + SKY_PARTS]) + 'return "strips"')
        answer = studio.run(UPLOAD_LINES % (1024, 1024, len(parts), checksum))
        print("lines", answer[:300], flush=True)
        if answer.startswith("OK "):
            save_in("lines", {"ui": answer[3:].strip()})
    finally:
        studio.run('local run = game.ServerStorage:FindFirstChild("PaintRun") if run then run:Destroy() end')
        studio.close()


def upload_icons(folder: Path) -> None:
    ids = known_in("icons")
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
            save_in("icons", ids)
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
    if sys.argv[1:2] == ["lines"]:
        upload_lines(Path(sys.argv[2]))
        return
    if sys.argv[1:2] == ["places"]:
        upload_places(Path(sys.argv[2]), sys.argv[3:])
        return
    if sys.argv[1:2] == ["suits"]:
        upload_places(Path(sys.argv[2]), [], "suits", (585, 559), "png")
        return
    if sys.argv[1:2] == ["sky"]:
        upload_sky(Path(sys.argv[2]), sys.argv[3])
        return
    ids = known()
    if sys.argv[1:2] == ["picture"]:  # picture SP_Name FILE.png: one picture up to 1024 x 1024 without transparency
        name, picture = sys.argv[2], Image.open(sys.argv[3]).convert("RGB")
        assert name.startswith("SP_") and (name, "") not in ids, "already there"
        studio = Studio()
        try:
            for code in picture_calls(picture.tobytes(), *picture.size, name):
                answer = studio.run(code)
            print(name, answer[:300])
            if answer.startswith("OK "):
                ids[name, ""] = answer[3:].strip()
                save(ids)
        finally:
            studio.run('local run = game.ServerStorage:FindFirstChild("PaintRun") if run then run:Destroy() end')
            studio.close()
        return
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
