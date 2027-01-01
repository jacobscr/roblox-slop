"""Things a player holds or wears (tools/model/hero_beamer.py and its family): models into the game, grips and poses into the code.

  python tools/held.py stock              uploaded meshes + bones -> ReplicatedStorage.StarPals.Assets.Held.<id> (saved with the place)
  python tools/held.py preview DIR id ..  the same from the unsaved previews of `heroes.py put DIR <id> <id>_glow`, nothing is published
  python tools/held.py config             world/held/*.json -> src/shared/Config/Held.luau

world/held/<id>.json: bones (name, parent, joint), poses (rest, open), tip, scale (size in the hand), all measured from the middle of the grip (up +Y, front -Z).
"""
import json
import sys

from beasts import BUILD, lua
from model_preview import STOCK
from sync import ROOT, Studio
from upload_models import IDS, take

RIGS = ROOT / "world" / "held"
HEAD = """--!strict
-- Grips and poses of what players hold. WRITTEN BY tools/held.py config from world/held/*.json, do not edit by hand.
-- Everything is measured from the middle of the grip: up +Y, front -Z. Turns are degrees per bone.
-- `rest` is how it is carried, `open` how it works. `turns`: bones that go round by themselves, or to and fro when the limit is below 180 degrees. `swing`: loose parts, degrees at a run.
-- `ratio`: how often a bone turns while the main one turns once. `drift`: studs up and down. `gauge`: the hand that shows how full a backpack is, in degrees.
-- `ground`: how a treat lies as bait, height of its middle above the soil.

local V = Vector3.new

export type Turn = { axis: Vector3, limit: number, ratio: number }
export type Held = { tip: Vector3, rest: { [string]: Vector3 }, open: { [string]: Vector3 }, turns: { [string]: Turn }, swing: { [string]: Vector3 }, ground: { turn: Vector3, height: number }?, drift: { [string]: Vector3 }?, gauge: { bone: string, axis: Vector3, empty: number, full: number }? }

local Held: { [string]: Held } = {
"""


def rigs():
    return [(path.stem, json.loads(path.read_text())) for path in sorted(RIGS.glob("*.json"))]


def stock(studio: Studio, preview: bool, only: list[str]) -> None:
    ids = json.loads(IDS.read_text())
    for name, rig in rigs():
        if only and name not in only:
            continue
        order = [b["name"] for b in rig["bones"]]
        bones = [{"name": b["name"], "parent": order.index(b["parent"]) + 1 if b["parent"] else 0, "joint": b["joint"]} for b in rig["bones"]] if len(order) > 1 else []
        meshes = [[name, "Body"]] + ([[f"{name}_glow", "Glow"]] if rig.get("glow_triangles") else [])
        if not preview:
            for mesh, _ in meshes:
                studio.run(STOCK % json.dumps([mesh]))
                studio.run(take(mesh, ids[mesh]))
        build = BUILD.replace('"Beasts"', '"Held"').replace("model.Parent = folder", f"model:ScaleTo({rig.get('scale', 1)})\nmodel.Parent = folder")
        print(studio.run(build % json.dumps({"name": name, "height": rig["size"][1], "meshes": meshes, "bones": bones})), flush=True)


def config() -> None:
    rows = []
    for name, rig in rigs():
        turns = {pose: "".join(f" {bone} = {lua(turn)}," for bone, turn in rig.get("poses", {}).get(pose, {}).items() if any(turn)) for pose in ("rest", "open")}
        axes = {"x": "V(1, 0, 0)", "y": "V(0, 1, 0)", "z": "V(0, 0, 1)"}
        turning = "".join(f" {b['name']} = {{ axis = {lua(b['axis']) if b['turns'] == 'axis' else axes[b['turns']]}, limit = {max(map(abs, b.get('limit', [180])))}, ratio = {b.get('ratio', 1)} }}," for b in rig["bones"] if b.get("turns"))
        swing = "".join(f" {bone} = {lua(turn)}," for bone, turn in rig.get("swing", {}).items())
        lies = rig.get("ground")
        ground = f"\t\tground = {{ turn = {lua(lies['turn'])}, height = {lies['height']} }},\n" if lies else ""
        drift = "".join(f" {b['name']} = {lua(b['drift'])}," for b in rig["bones"] if b.get("drift"))
        ground += f"\t\tdrift = {{{drift} }},\n" if drift else ""
        for b in rig["bones"]:
            if b["name"] == "needle" and b.get("hinge"):
                ground += f"\t\tgauge = {{ bone = \"needle\", axis = {axes[b['hinge']]}, empty = {b['limit'][1]}, full = {b['limit'][0]} }},\n"
        rows.append(f"\t{name} = {{\n\t\ttip = {lua([x * rig.get('scale', 1) for x in rig.get('tip', (0, 0, 0))])},\n\t\trest = {{{turns['rest']} }},\n\t\topen = {{{turns['open']} }},\n\t\tturns = {{{turning} }},\n\t\tswing = {{{swing} }},\n{ground}\t}},\n")
    (ROOT / "src/shared/Config/Held.luau").write_text(HEAD + "".join(rows) + "}\n\nreturn table.freeze(Held)\n", encoding="utf-8", newline="\n")
    print(len(rows), "held things")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "config":
        config()
    else:
        studio = Studio()
        try:
            stock(studio, what == "preview", sys.argv[3 if what == "preview" else 2 :])
        finally:
            studio.close()
