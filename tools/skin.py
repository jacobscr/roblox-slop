"""One mesh with bones per animal instead of one mesh per body part.

  python tools/skin.py SPECIES_DIR species     joins the pieces, one bone per piece, puts it into ServerStorage.StarPalsModels as <species>_skin
"""

import json
import sys
from pathlib import Path

from sync import Studio

MAKE = """
local data = game:GetService("HttpService"):JSONDecode([==[%s]==])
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
	mesh:SetVertexBones(v[i], { bones[data.b[i]] })
	mesh:SetVertexBoneWeights(v[i], { 1 })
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
part.Name = data.name part.Anchored = true part.Color = Color3.new(1, 1, 1) part.Material = Enum.Material.Leather
part.PivotOffset = CFrame.new(-middle)
part.Parent = stock
local made = {}
for _, d in part:GetDescendants() do table.insert(made, d.ClassName .. " " .. d.Name) end
return data.name .. ": " .. #mesh:GetFaces() .. " triangles, " .. bad .. " refused, bones in mesh " .. #mesh:GetBones() .. ", skinned " .. tostring(part.HasSkinnedMesh) .. ", children " .. #made .. " " .. table.concat(made, ", ")
"""


def main() -> None:
    folder, species = Path(sys.argv[1]), sys.argv[2]
    pieces = json.loads((folder / f"{species}_rig.json").read_text())["pieces"]
    order = list(pieces)
    out = {"name": f"{species}_skin", "v": [], "c": [], "n": [], "f": [], "b": [], "bones": []}
    for i, (name, piece) in enumerate(pieces.items()):
        out["bones"].append({"name": name, "joint": piece["joint"], "parent": order.index(piece["parent"]) + 1 if piece["parent"] else 0})
        data = json.loads((folder / piece["mesh"]).read_text())
        first, normals = len(out["v"]), len(out["n"])
        out["v"] += [[round(a + b, 4) for a, b in zip(p, piece["joint"])] for p in data["v"]]
        out["b"] += [i + 1] * len(data["v"])
        out["c"] += data["c"]
        out["n"] += data["n"]
        out["f"] += [[a + first for a in f[:3]] + [a + normals for a in f[3:]] for f in data["f"]]
    studio = Studio()
    try:
        print(studio.run(MAKE % json.dumps(out, separators=(",", ":"))))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
