"""Animals with bones: brings the finished meshes of tools/model/meadow_animals_*.py into Studio and their poses into the game.

  python tools/beasts.py put DIR name [name ...]   <name>.json (v, c, n, f, bones, w) as an unsaved preview into ServerStorage.StarPalsModels;
                                                   then `python tools/upload_models.py DIR name ...` publishes it
  python tools/beasts.py stock                     uploaded meshes + bones -> ReplicatedStorage.StarPals.Assets.Beasts (saved with the place)
  python tools/beasts.py config                    world/rigs/*.json -> src/shared/Config/Beasts.luau
"""

import json
import sys
from pathlib import Path

from model_preview import STOCK
from sync import ROOT, Studio
from upload_models import IDS, take

CHUNK = 150_000
MAKE = """
local data = game:GetService("HttpService"):JSONDecode(%s)
local stock = game.ServerStorage.StarPalsModels
local old = stock:FindFirstChild(data.name) if old then old:Destroy() end
local A = game:GetService("AssetService")
local mesh = A:CreateEditableMesh()
local function vec(p) return Vector3.new(p[1], p[2], p[3]) end
local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
for _, p in data.v do low = low:Min(vec(p)) high = high:Max(vec(p)) end
local middle = (low + high) / 2
local bones = {}
for i, b in data.bones do
	bones[i] = mesh:AddBone({ Name = b.name, CFrame = CFrame.new(vec(b.joint) - middle), Virtual = false, ParentId = if b.parent > 0 then bones[b.parent] else nil })
end
local v, c, n = {}, {}, {}
for i, p in data.v do
	v[i] = mesh:AddVertex(vec(p) - middle)
	local who, share = {}, {}
	for k, one in data.w[i] do who[k], share[k] = bones[one[1]], one[2] end
	mesh:SetVertexBones(v[i], who)
	mesh:SetVertexBoneWeights(v[i], share)
end
for i, p in data.c do c[i] = mesh:AddColor(Color3.fromRGB(p[1], p[2], p[3]), 1) end
for i, p in data.n do n[i] = mesh:AddNormal(vec(p)) end
local bad = 0
for _, f in data.f do
	local good, face = pcall(mesh.AddTriangle, mesh, v[f[1] + 1], v[f[2] + 1], v[f[3] + 1])
	if good and face then
		mesh:SetFaceColors(face, { c[f[1] + 1], c[f[2] + 1], c[f[3] + 1] })
		mesh:SetFaceNormals(face, { n[f[4] + 1], n[f[5] + 1], n[f[6] + 1] })
	else bad += 1 end
end
local part = A:CreateMeshPartAsync(Content.fromObject(mesh))
part.Name = data.name part.Anchored = true part.Color = Color3.new(1, 1, 1)
part.Material = if string.find(data.name, "glow") then Enum.Material.Neon else Enum.Material.SmoothPlastic
part.PivotOffset = CFrame.new(-middle)
part.Parent = stock
return data.name .. ": " .. #mesh:GetFaces() .. " triangles, " .. bad .. " refused, bones " .. #mesh:GetBones() .. ", skinned " .. tostring(part.HasSkinnedMesh) .. ", size " .. tostring(part.Size)
"""


def put(studio: Studio, path: Path) -> None:
    data = json.loads(path.read_text())
    data.pop("info", None)
    text = json.dumps(data, separators=(",", ":"))
    parts = [text[i : i + CHUNK] for i in range(0, len(text), CHUNK)]
    studio.run('local old = game.ServerStorage:FindFirstChild("BeastText") if old then old:Destroy() end local f = Instance.new("Folder") f.Name = "BeastText" f.Parent = game.ServerStorage return 1')
    for number, part in enumerate(parts, 1):
        studio.run(f'local s = Instance.new("StringValue") s.Name = "{number}" s.Value = [==[{part}]==] s.Parent = game.ServerStorage.BeastText return 1')
    join = f'(function() local t = {{}} for i = 1, {len(parts)} do t[i] = game.ServerStorage.BeastText[tostring(i)].Value end return table.concat(t) end)()'
    print(studio.run(MAKE % join), flush=True)
    studio.run("game.ServerStorage.BeastText:Destroy() return 1")


BUILD = """
local rig = game:GetService("HttpService"):JSONDecode([==[%s]==])
local stock = game.ServerStorage.StarPalsModels
local assets = game.ReplicatedStorage.StarPals:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name, assets.Parent = "Assets", game.ReplicatedStorage.StarPals
local folder = assets:FindFirstChild("Beasts") or Instance.new("Folder")
folder.Name, folder.Parent = "Beasts", assets
local old = folder:FindFirstChild(rig.name) if old then old:Destroy() end
local model = Instance.new("Model")
model.Name = rig.name
model:SetAttribute("Height", rig.height)
for _, mesh in rig.meshes do
	local part = stock[mesh[1]]:Clone()
	part.Name = mesh[2]
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
	part:PivotTo(CFrame.identity)
	local made = {}
	local at = part.CFrame.Position -- the joints are measured from the feet
	for i, b in rig.bones do
		local bone = Instance.new("Bone")
		bone.Name = b.name
		local joint = Vector3.new(b.joint[1], b.joint[2], b.joint[3])
		if b.parent > 0 then
			local p = rig.bones[b.parent].joint
			bone.CFrame = CFrame.new(joint - Vector3.new(p[1], p[2], p[3]))
			bone.Parent = made[b.parent]
		else
			bone.CFrame = CFrame.new(joint - at)
			bone.Parent = part
		end
		made[i] = bone
	end
	part.Parent = model
	if mesh[2] == "Body" then model.PrimaryPart = part end
end
model.PrimaryPart = nil
model.WorldPivot = CFrame.identity
model.Parent = folder
return rig.name .. " " .. #model:GetDescendants() .. " " .. tostring(model:GetExtentsSize())
"""


def stock(studio: Studio) -> None:
    ids = json.loads(IDS.read_text())
    for path in sorted((ROOT / "world" / "rigs").glob("*.json")):
        rig = json.loads(path.read_text())
        name, bones = rig["name"], rig["bones"]
        if f"{name}_skin" not in ids:
            print("not uploaded yet:", name)
            continue
        if isinstance(bones, dict):
            order = list(bones)
            bones = [{"name": b, "parent": order.index(r["parent"]) + 1 if r["parent"] else 0, "joint": r["joint"]} for b, r in bones.items()]
        else:
            order = [b["name"] for b in bones]
            bones = [{"name": b["name"], "parent": order.index(b["parent"]) + 1 if b["parent"] else 0, "joint": b["joint"]} for b in bones]
        meshes = [[f"{name}_skin", "Body"]] + [[f"{name}_{part}_skin", look] for part, look in (("glow", "Glow"), ("eyes", "EyesGlow")) if f"{name}_{part}_skin" in ids]
        for mesh, _ in meshes:
            studio.run(STOCK % json.dumps([mesh]))
            studio.run(take(mesh, ids[mesh]))
        print(studio.run(BUILD % json.dumps({"name": name, "height": rig["height"], "meshes": meshes, "bones": bones})), flush=True)


def lua(value) -> str:
    return "V(" + ", ".join(f"{round(float(x), 3):g}" for x in value) + ")"


def config() -> None:
    rows = []
    for path in sorted((ROOT / "world" / "rigs").glob("*.json")):
        rig = json.loads(path.read_text())
        rows.append(f"\t{rig['name']} = {{\n\t\theight = {rig['height']},\n")
        lift = rig.get("root_offset") or rig.get("root_move") or {}
        for pose in ("rest", "curious", "shy", "step"):
            turns = "".join(f" {bone} = {lua(turn)}," for bone, turn in rig["poses"].get(pose, {}).items() if any(turn))
            moves = "".join(f" {bone} = {lua(move)}," for bone, move in rig.get("moves", {}).get(pose, {}).items())
            rows.append(f"\t\t{pose} = {{ lift = {lua(lift.get(pose, (0, 0, 0)))}, turns = {{{turns} }}, moves = {{{moves} }} }},\n")
        blink = rig.get("blink") or rig["poses"].get("blink") or {}
        rows.append("\t\tblink = {" + "".join(f" {bone} = {lua(turn)}," for bone, turn in blink.items()) + " },\n" + (f"\t\tdim = {rig['dim']['shy']},\n" if rig.get("dim") else "") + "\t},\n")
    head = """--!strict
-- Poses of the animals with bones. WRITTEN BY tools/beasts.py config from world/rigs/*.json, do not edit by hand.
-- Degrees in the axes of the animal (right +X, up +Y, front -Z): Bone.Transform = CFrame.new(move) * CFrame.Angles(rad x, rad y, rad z).
-- `lift` moves the root bone. All in studs at the height the animal was modelled with.

local V = Vector3.new

export type Pose = { lift: Vector3, turns: { [string]: Vector3 }, moves: { [string]: Vector3 } }
export type Beast = { height: number, rest: Pose, curious: Pose, shy: Pose, step: Pose, blink: { [string]: Vector3 }, dim: number? }

local Beasts: { [string]: Beast } = {
"""
    (ROOT / "src/shared/Config/Beasts.luau").write_text(head + "".join(rows) + "}\n\nreturn Beasts\n", encoding="utf-8", newline="\n")
    print("Beasts.luau written")


if __name__ == "__main__":
    if sys.argv[1] == "config":
        config()
    elif sys.argv[1] == "stock":
        link = Studio()
        try:
            stock(link)
        finally:
            link.close()
    else:
        link = Studio()
        try:
            for name in sys.argv[3:]:
                put(link, Path(sys.argv[2]) / f"{name}.json")
        finally:
            link.close()
