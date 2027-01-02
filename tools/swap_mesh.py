"""New version of an ordinary mesh: python tools/swap_mesh.py FOLDER name...
Uploads it (permanent, counter goes on) and puts it in place of every copy in the world and in the assets of the clients; place, scale, tags and attributes are kept."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
IDS, NOTES = ROOT / "world/model_ids.json", ROOT / "docs/assets.md"
MARK = "<!-- ersetzt -->"
number = lambda entry: re.search(r"\d+", entry["uri"])[0]
LUA = """
local new = game.ServerStorage.StarPalsModels:FindFirstChild("%s")
local was, is = Vector3.new(%s), Vector3.new(%s)
local out = {}
local all = workspace:GetDescendants()
for _, item in game.ReplicatedStorage:GetDescendants() do table.insert(all, item) end -- moving things the clients build
for _, old in all do
	if old:IsA("MeshPart") and string.find(old.MeshId, "%s", 1, true) then
		local scale = old.Size / old.MeshSize
		local part = new:Clone()
		for _, key in { "Name", "Anchored", "CanCollide", "CanTouch", "CanQuery", "CastShadow", "Color", "Material", "MaterialVariant", "CollisionGroup", "Transparency" } do
			part[key] = old[key]
		end
		for name, value in old:GetAttributes() do
			part:SetAttribute(name, value)
		end
		for _, tag in old:GetTags() do
			part:AddTag(tag)
		end
		for _, child in old:GetChildren() do
			child.Parent = part
		end
		part.PivotOffset = CFrame.identity
		part.Size = new.MeshSize * scale
		part.CFrame = old.CFrame * CFrame.new(was * scale) * CFrame.new(-is * scale)
		part.Parent = old.Parent
		table.insert(out, part:GetFullName() .. " scale " .. tostring(scale))
		old:Destroy()
	end
end
return #out .. " replaced\\n" .. table.concat(out, "\\n")
"""


def tool(*arguments: str) -> None:
    done = subprocess.run([sys.executable, *arguments], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    print(done.stdout.strip(), done.stderr.strip()[-400:], flush=True)
    done.check_returncode()


def main() -> None:
    folder, names = sys.argv[1], sys.argv[2:]
    before = json.loads(IDS.read_text())
    text = NOTES.read_text(encoding="utf-8")
    assert text.count(MARK) == 1 and all((Path(folder) / f"{name}.json").exists() for name in names)
    line = ", ".join(f"{name} {number(before[name])}" for name in names)
    NOTES.write_text(text.replace(MARK, f"{MARK}\nErsetzt: {line}.\n"), encoding="utf-8", newline="\n")
    tool("tools/upload_models.py", "--forget", *names)
    tool("tools/upload_models.py", folder, *names)
    after = json.loads(IDS.read_text())
    tool("tools/upload_models.py", "--stock", *names)
    for name in names:
        code = Path(folder) / f"swap_{name}.luau"
        code.write_text(LUA % (name, *(",".join(map(str, ids[name]["pivot"])) for ids in (before, after)), number(before[name])))
        tool("tools/sync.py", "--run", str(code))
    tool("tools/upload_models.py", "--doc")


if __name__ == "__main__":
    main()
