"""Shows models from tools/model in Studio without uploading anything: an EditableMesh in the edit session, gone on clear.

  python tools/model_preview.py show MODEL_DIR OUT_DIR name [name ...]     lines them up on a stage and takes pictures
  python tools/model_preview.py show MODEL_DIR OUT_DIR name --beside Tree  with an old part-built model next to them
  python tools/model_preview.py stock MODEL_DIR [names]     puts them into ServerStorage.StarPalsModels for world/Models.luau
  python tools/model_preview.py clear                                      always before save_place
"""

import json
import re
import sys
import time
from pathlib import Path

import numpy as np

from edit_shots import capture
from sync import Studio

AT = (0, 600, -1500)
STAGE = """
local old = workspace:FindFirstChild("ModelPreview") if old then old:Destroy() end
local stage = Instance.new("Folder") stage.Name = "ModelPreview" stage.Parent = workspace
local floor = Instance.new("Part") floor.Name = "Floor" floor.Anchored = true floor.Size = Vector3.new(600, 1, 600)
floor.Color = Color3.fromRGB(110, 214, 190) floor.Material = Enum.Material.Grass floor.Position = Vector3.new(%d, %d - 0.5, %d) floor.Parent = stage
return "stage"
"""
MESH = """
local data = game:GetService("HttpService"):JSONDecode([==[%s]==])
local mesh = game:GetService("AssetService"):CreateEditableMesh()
local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
for _, p in data.v do local q = Vector3.new(p[1], p[2], p[3]) low = low:Min(q) high = high:Max(q) end
local middle = (low + high) / 2 -- a mesh part turns around its own middle
local v, c, n = {}, {}, {}
for i, p in data.v do v[i] = mesh:AddVertex(Vector3.new(p[1], p[2], p[3]) - middle) end
for i, p in data.c do c[i] = mesh:AddColor(Color3.fromRGB(p[1], p[2], p[3]), 1) end
for i, p in data.n do n[i] = mesh:AddNormal(Vector3.new(p[1], p[2], p[3])) end
-- Built-in materials need texture coordinates: every face is projected from the side it looks to, `tile` studs per picture.
local tile, uvs = data.info and data.info.tile or 7, {}
-- Built-in materials ignore these coordinates, so wood has its own picture (tools/paint/wood_grain.py). Its lines run along the first one; `grain` (0 X, 1 Y, 2 Z) = where they should run on this face.
local GRAIN = { X = 2, Y = 0, Z = 0 } -- what the first coordinate is on a face that looks to X, Y, Z
local function uv(p, axis, grain)
	local a, b = if axis == "X" then p[3] else p[1], if axis == "Y" then p[3] else -p[2]
	if grain and GRAIN[axis] ~= grain then a, b = b, a end
	local key = string.format("%%.2f %%.2f", a, b)
	if not uvs[key] then uvs[key] = mesh:AddUV(Vector2.new(a / tile, b / tile)) end
	return uvs[key]
end
local own = {} -- a mesh with a painted picture brings its own coordinates: `uv`, and `t` = three of them per face
for i, p in data.uv or {} do own[i] = mesh:AddUV(Vector2.new(p[1], p[2])) end
local bad = 0
for i, f in data.f do
	local a, b, d = f[1] + 1, f[2] + 1, f[3] + 1
	local ok, face = pcall(mesh.AddTriangle, mesh, v[a], v[b], v[d])
	if ok and face then
		mesh:SetFaceColors(face, { c[a], c[b], c[d] })
		local pa, pb, pd = data.v[a], data.v[b], data.v[d]
		local away = Vector3.new(pb[1] - pa[1], pb[2] - pa[2], pb[3] - pa[3]):Cross(Vector3.new(pd[1] - pa[1], pd[2] - pa[2], pd[3] - pa[3])):Abs()
		local axis = if away.Y >= away.X and away.Y >= away.Z then "Y" elseif away.X >= away.Z then "X" else "Z"
		local t = data.t and data.t[i]
		mesh:SetFaceUVs(face, if t then { own[t[1] + 1], own[t[2] + 1], own[t[3] + 1] } else { uv(pa, axis, f[7]), uv(pb, axis, f[7]), uv(pd, axis, f[7]) })
		mesh:SetFaceNormals(face, { n[f[4] + 1], n[f[5] + 1], n[f[6] + 1] })
	else bad += 1 end
end
local part = game:GetService("AssetService"):CreateMeshPartAsync(Content.fromObject(mesh))
part.Name = data.name part.Anchored = true part.Color = Color3.new(1, 1, 1) part.Material = Enum.Material[data.info and data.info.material or (if string.find(data.name, "_wood$") or string.find(data.name, "_stalk$") then "Wood" elseif string.find(data.name, "_glow$") then "Neon" else "SmoothPlastic")]
if part.Material == Enum.Material.Neon then -- plain Neon burns out to white, so half of the mean colour goes on top
	local sum = Vector3.zero
	for _, p in data.c do sum += Vector3.new(p[1], p[2], p[3]) end
	sum /= #data.c
	part.Color = Color3.fromRGB(sum.X, sum.Y, sum.Z):Lerp(Color3.new(1, 1, 1), 0.55)
end
part.DoubleSided = (data.info and data.info.double) or string.find(data.name, "_leaves") ~= nil or string.find(data.name, "_fabric$") ~= nil
if part.Material == Enum.Material.Wood then part.TextureID = "@WOOD@" end
part.PivotOffset = CFrame.new(-middle)
part:PivotTo(CFrame.new(%f, %f, %f))
part.Parent = %s
return string.format("%%s: %%d triangles, %%d refused, size %%s", data.name, #data.f, bad, tostring(part.Size))
"""


def grain(data: dict) -> None:
    """Adds the direction of the grain to every face (0 X, 1 Y, 2 Z): along the board, the trunk or the branch it belongs to.
    The sides of a branch look everywhere but along it, so its direction is the one the normals around a face share least."""
    points, faces = np.array(data["v"], float), np.array([f[:3] for f in data["f"]])
    _, same = np.unique(points.round(2), axis=0, return_inverse=True)
    corner = same.reshape(-1)[faces]
    away = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    spread = np.einsum("fi,fj->fij", away, away) / np.maximum(np.linalg.norm(away, axis=1), 1e-9)[:, None, None]
    for turn in range(40):
        at = np.zeros((same.max() + 1, 3, 3))
        for k in range(3):
            np.add.at(at, corner[:, k], spread)
        wider = at[corner].sum(1)
        wider /= np.maximum(np.trace(wider, axis1=1, axis2=2), 1e-9)[:, None, None]
        small = np.linalg.eigvalsh(wider)[:, 0] > 0.12  # not yet round enough to tell: look farther around
        spread = wider if turn < 4 else np.where(small[:, None, None], wider, spread)
        if turn >= 4 and not small.any():
            break
    line = np.linalg.eigh(spread)[1][:, :, 0]
    for f, k in zip(data["f"], np.abs(line).argmax(1)):
        f.append(int(k))


WOOD = re.search(r'SP_WoodGrain = "([^"]+)"', (Path(__file__).parents[1] / "src/shared/Config/PaintIds.luau").read_text(encoding="utf-8")).group(1)
LIFT = {"elder_tree_wood_low": 0.78, "elder_tree_wood_high": 0.82}  # painted too dark for the shaded side


def mesh_code(path: Path, x: float = 0, y: float = 0, z: float = 0, parent: str = "game.ServerStorage.StarPalsModels") -> str:
    """Luau that builds the mesh. Wood gets the direction of its grain first: along every separate board or trunk."""
    text = path.read_text()
    data = json.loads(text)
    material = (data.get("info") or {}).get("material")
    if material == "Wood" or (material is None and path.stem.endswith(("_wood", "_stalk"))):
        grain(data)
        if path.stem in LIFT:
            data["c"] = [[round(255 * (k / 255) ** LIFT[path.stem]) for k in c] for c in data["c"]]
        text = json.dumps(data, separators=(",", ":"))
    return (MESH % (text, x, y, z, parent)).replace("@WOOD@", WOOD)


BESIDE = """
local name = "%s"
local world, templates = workspace:FindFirstChild("World"), game.ServerStorage:FindFirstChild("StarPalsTemplates")
local source = templates and templates:FindFirstChild(name) or world and world:FindFirstChild(name, true)
if not source then return "missing" end
local copy = source:Clone()
for _, tag in copy:GetTags() do copy:RemoveTag(tag) end
for _, d in copy:GetDescendants() do for _, tag in d:GetTags() do d:RemoveTag(tag) end if d:IsA("BasePart") then d.Anchored = true end end
local model = Instance.new("Model") copy.Parent = model model.Name = "Old_" .. name model.Parent = workspace.ModelPreview
local _, size = model:GetBoundingBox()
model:ScaleTo(%f / size.Y)
local box, now = model:GetBoundingBox()
model:PivotTo(CFrame.new(Vector3.new(%f, %f + now.Y / 2, %f) - box.Position) * model:GetPivot())
return "old " .. name .. " " .. tostring(now)
"""
STOCK = """
local stock = game.ServerStorage:FindFirstChild("StarPalsModels") or Instance.new("Folder")
stock.Name = "StarPalsModels" stock.Parent = game.ServerStorage
for _, name in game:GetService("HttpService"):JSONDecode([==[%s]==]) do local old = stock:FindFirstChild(name) if old then old:Destroy() end end
return "stock"
"""
# Only what has no id: the uploaded models in the same folder stay, the whole world is built from them.
CLEAR = """
local gone, kept = 0, 0
local stock = game.ServerStorage:FindFirstChild("StarPalsModels")
for _, one in if stock then stock:GetChildren() else {} do
	if one:IsA("MeshPart") and one.MeshId == "" then one:Destroy() gone += 1 else kept += 1 end
end
local stage = workspace:FindFirstChild("ModelPreview")
if stage then stage:Destroy() end
return ("preview cleared: %d without id removed, %d uploaded kept"):format(gone, kept)
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio = Studio()
    try:
        if sys.argv[1] == "clear":
            print(studio.run(CLEAR))
            return
        arguments = sys.argv[2:]
        if sys.argv[1] == "stock":
            folder = Path(arguments[0])
            names = arguments[1:] or sorted(p.stem for p in folder.glob("*.json"))
            studio.run(STOCK % json.dumps(names))
            for name in names:
                print(studio.run(mesh_code(folder / f"{name}.json")))
            return
        beside = []
        if "--beside" in arguments:
            at = arguments.index("--beside")
            beside, arguments = arguments[at + 1 :], arguments[:at]
        folder, out, names = Path(arguments[0]), Path(arguments[1]), arguments[2:]
        out.mkdir(parents=True, exist_ok=True)
        print(studio.run(STAGE % AT))
        x, tallest, spots = AT[0], 0, []
        for name in names:
            text = (folder / f"{name}.json").read_text()
            points = json.loads(text)["v"]
            wide = max(p[0] for p in points) - min(p[0] for p in points)
            tall = max(p[1] for p in points)
            print(studio.run(mesh_code(folder / f"{name}.json", x + wide / 2, AT[1], AT[2], "workspace.ModelPreview")))
            spots.append((name, x + wide / 2, tall))
            x, tallest = x + wide * 1.15, max(tallest, tall)
        for name in beside:
            print(studio.run(BESIDE % (name, tallest, x + tallest * 0.45, AT[1], AT[2])))
            x += tallest
        time.sleep(1)
        middle, wide = AT[0] + (x - AT[0]) / 2, max(x - AT[0], tallest)
        for shot, eye in {"front": (0, 0.22, -1), "quarter": (-0.6, 0.45, -0.8)}.items():
            place = [middle + eye[0] * wide * 0.62, AT[1] + tallest * 0.45 + eye[1] * wide * 0.5, AT[2] + eye[2] * wide * 0.62]
            (out / f"{shot}.jpg").write_bytes(capture(studio, shot, place, [middle, AT[1] + tallest * 0.45, AT[2]]))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
