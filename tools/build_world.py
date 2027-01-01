"""Builds a landing site in Studio (Edit) from world/<site>.luau. Rebuilds Workspace.World.<site> from scratch.

  python tools/build_world.py pompom_meadow blockout
  python tools/build_world.py pompom_meadow full
"""

import sys

from sync import ROOT, Studio, push, read

PARTS = {"meadow_highland": ("Look", "MeadowPlan", "Relief3", "Meadow3Plan", "Landforms", "Highland", "MeadowGround", "Models", "Growth"), "pompom_meadow": ("Big", "MeadowPlan", "MeadowOutskirts", "MeadowLife", "Lively", "MeadowBustle", "MeadowTown"), "landform_lab": ("Big", "Landforms", "Lively", "Rocks", "Cascade", "Flora", "Models"), "stilprobe": ("Landforms", "Models", "Rig", "SpeciesRigs")}  # modules a site needs besides Kit


def push_site(studio: Studio, site: str) -> None:
    files = [
        {"path": ["ServerStorage", "StarPalsWorld", name], "class": "ModuleScript", "source": read(ROOT / "world" / f"{name}.luau")}
        for name in ("Kit", *PARTS.get(site, ()), site)
    ]
    push(studio, files, [])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    site, stage = sys.argv[1], sys.argv[2]
    assert stage in ("blockout", "full") and (ROOT / "world" / f"{site}.luau").exists()
    studio = Studio()
    try:
        push_site(studio, site)
        # A clone is required fresh, so changed sources take effect.
        print(studio.run(f"""
for _, module in game.ServerStorage.StarPalsWorld:GetChildren() do
	local _, problem = loadstring(module.Source)
	if problem then return "BUILD FAILED\\n" .. module.Name .. ": " .. problem end
end
local copy = game.ServerStorage.StarPalsWorld:Clone()
copy.Name = "StarPalsWorldRun"
copy.Parent = game.ServerStorage
local good, stats = xpcall(function() return require(copy.{site}).build({{ stage = "{stage}" }}) end, debug.traceback)
copy:Destroy()
if not good then return "BUILD FAILED\\n" .. tostring(stats) end
return game:GetService("HttpService"):JSONEncode(stats)
"""))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
