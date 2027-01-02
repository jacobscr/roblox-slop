"""Hero pieces (tools/model/hero*.py): one mesh, with bones or without, and one painted texture.

  python tools/heroes.py put DIR name [name ...]      <name>.json + <name>.png as an unsaved preview into ServerStorage.StarPalsModels
  python tools/heroes.py plain DIR name               the same with vertex colours instead of the texture, as <name>_plain (only to compare)
  python tools/heroes.py upload DIR name [name ...]   PERMANENT: texture, then mesh (tools/upload_models.py counts the meshes)

A piece without <name>.png (glowing parts) keeps its vertex colours and becomes Neon.
"""
import base64
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

from beasts import CHUNK
from sync import ROOT, Studio
from upload_models import IDS
from upload_paints import SKY_PART, SKY_PARTS, SKY_ROWS, SKY_START, picture_calls

MAKE = """
local data = game:GetService("HttpService"):JSONDecode(%s)
local size, strips, name = %d, %d, "%s"
local stock = game.ServerStorage.StarPalsModels
local old = stock:FindFirstChild(name) if old then old:Destroy() end
local A, E = game:GetService("AssetService"), game:GetService("EncodingService")
local mesh = A:CreateEditableMesh()
local function vec(p) return Vector3.new(p[1], p[2], p[3]) end
local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
for _, p in data.v do low = low:Min(vec(p)) high = high:Max(vec(p)) end
local middle = (low + high) / 2
local bones = {}
if #data.bones > 1 then
	for i, b in data.bones do
		bones[i] = mesh:AddBone({ Name = b.name, CFrame = CFrame.new(vec(b.joint) - middle), Virtual = false, ParentId = if b.parent > 0 then bones[b.parent] else nil })
	end
end
local v, c, n, u = {}, {}, {}, {}
for i, p in data.v do
	v[i] = mesh:AddVertex(vec(p) - middle)
	if #bones > 0 then
		local who, share = {}, {}
		for k, one in data.w[i] do who[k], share[k] = bones[one[1]], one[2] end
		mesh:SetVertexBones(v[i], who)
		mesh:SetVertexBoneWeights(v[i], share)
	end
end
if size == 0 then for i, p in data.c do c[i] = mesh:AddColor(Color3.fromRGB(p[1], p[2], p[3]), 1) end end
for i, p in data.n do n[i] = mesh:AddNormal(vec(p)) end
for i, p in data.uv or {} do u[i] = mesh:AddUV(Vector2.new(p[1], p[2])) end
local bad = 0
for _, f in data.f do
	local good, face = pcall(mesh.AddTriangle, mesh, v[f[1] + 1], v[f[2] + 1], v[f[3] + 1])
	if good and face then
		if size == 0 then mesh:SetFaceColors(face, { c[f[1] + 1], c[f[2] + 1], c[f[3] + 1] }) end
		mesh:SetFaceNormals(face, { n[f[4] + 1], n[f[5] + 1], n[f[6] + 1] })
		if f[7] then mesh:SetFaceUVs(face, { u[f[7] + 1], u[f[8] + 1], u[f[9] + 1] }) end
	else bad += 1 end
end
local part = A:CreateMeshPartAsync(Content.fromObject(mesh))
part.Name = name part.Anchored = true part.Color = Color3.new(1, 1, 1)
part.Material = if string.find(name, "glow") or string.find(name, "_eyes_") then Enum.Material.Neon else Enum.Material.SmoothPlastic
part.PivotOffset = CFrame.new(-middle)
if size > 0 then
	local pixels, at = buffer.create(size * size * 4), 0
	for index = 1, strips do
		local rgb = E:Base64Decode(buffer.fromstring(game.ServerStorage.PaintRun[tostring(index)].Value))
		for i = 0, buffer.len(rgb) - 1, 3 do
			buffer.writeu32(pixels, at, 0xFF000000 + buffer.readu16(rgb, i) + buffer.readu8(rgb, i + 2) * 0x10000)
			at += 4
		end
	end
	local image = A:CreateEditableImage({ Size = Vector2.new(size, size) })
	image:WritePixelsBuffer(Vector2.zero, Vector2.new(size, size), pixels)
	part.TextureContent = Content.fromObject(image)
end
part.Parent = stock
return name .. ": " .. #mesh:GetFaces() .. " triangles, " .. bad .. " refused, bones " .. #mesh:GetBones() .. ", size " .. tostring(part.Size)
"""


def put(studio: Studio, folder: Path, name: str, plain: bool = False) -> None:
    data = json.loads((folder / f"{name}.json").read_text())
    data.pop("info", None)
    text = json.dumps(data, separators=(",", ":"))
    parts = [text[i : i + CHUNK] for i in range(0, len(text), CHUNK)]
    studio.run('local old = game.ServerStorage:FindFirstChild("BeastText") if old then old:Destroy() end local f = Instance.new("Folder") f.Name = "BeastText" f.Archivable = false f.Parent = game.ServerStorage return 1')
    for number, part in enumerate(parts, 1):
        studio.run(f'local s = Instance.new("StringValue") s.Name = "{number}" s.Value = [==[{part}]==] s.Parent = game.ServerStorage.BeastText return 1')
    size, strips, picture = 0, 0, folder / f"{name}.png"
    if picture.exists() and not plain:
        image = Image.open(picture).convert("RGB")
        size, rgb = image.size[0], image.tobytes()
        step = size * 3 * SKY_ROWS
        rows = [SKY_PART % (i + 1, base64.b64encode(rgb[at : at + step]).decode()) for i, at in enumerate(range(0, len(rgb), step))]
        strips = len(rows)
        studio.run(SKY_START)
        for i in range(0, strips, SKY_PARTS):
            studio.run("".join(rows[i : i + SKY_PARTS]) + 'return "strips"')
    join = f"(function() local t = {{}} for i = 1, {len(parts)} do t[i] = game.ServerStorage.BeastText[tostring(i)].Value end return table.concat(t) end)()"
    print(studio.run(MAKE % (join, size, strips, name + ("_plain" if plain else ""))), flush=True)
    studio.run('game.ServerStorage.BeastText:Destroy() local p = game.ServerStorage:FindFirstChild("PaintRun") if p then p:Destroy() end return 1')


def mean_color(picture: Path) -> str:
    """Shown while the texture is still on its way: the colour of the thing itself instead of glaring white."""
    used = [p for p in Image.open(picture).convert("RGB").resize((128, 128)).getdata() if sum(p) > 24]
    return "%02x%02x%02x" % tuple(round(sum(p[i] for p in used) / len(used)) for i in range(3))


def upload(studio: Studio, folder: Path, name: str) -> None:
    ids = json.loads(IDS.read_text())
    if name in ids:
        print("already there:", name)
        return
    uri = None
    if (folder / f"{name}.png").exists():
        kept = folder / f"{name}.uploaded.json"  # the answer of an upload that worked, so that a second run does not repeat it
        if kept.exists():
            uri = json.loads(kept.read_text())["uri"]
        else:
            image = Image.open(folder / f"{name}.png").convert("RGB")
            for call in picture_calls(image.tobytes(), *image.size, f"{name} paint"):
                answer = studio.run(call)
            studio.run('local p = game.ServerStorage:FindFirstChild("PaintRun") if p then p:Destroy() end return 1')
            print(name, "texture", answer[:300], flush=True)
            if not answer.startswith("OK "):
                raise SystemExit("texture failed, nothing else sent")
            uri = answer[3:].strip()
            kept.write_text(json.dumps({"uri": uri}))
    put(studio, folder, name)
    subprocess.run([sys.executable, str(ROOT / "tools/upload_models.py"), str(folder), name, "--ready"], check=True)
    ids = json.loads(IDS.read_text())
    if uri and name in ids:
        ids[name]["texture"] = uri
        ids[name]["color"] = mean_color(folder / f"{name}.png")
        IDS.write_text(json.dumps(ids, indent=1, sort_keys=True), encoding="utf-8", newline="\n")


def main() -> None:
    what, folder, names = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    studio = Studio()
    try:
        for name in names:
            if what == "upload":
                upload(studio, folder, name)
            else:
                put(studio, folder, name, what == "plain")
    finally:
        studio.close()


if __name__ == "__main__":
    main()
