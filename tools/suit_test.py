"""One playtest for what a player wears and stands in front of: suits while standing, walking, jumping, catching and in the ship, and the sign stones.

  python tools/suit_test.py OUT_DIR [suits] [catch] [ship] [stones]      without words all of it; changes nothing in the place
"""
import base64
import io
import json
import sys
import time
from pathlib import Path

from PIL import Image

from catch_shots import GO, PHASE
from cover_shots import PLACE_
from edit_shots import capture
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import EVENT_LIB
from sync import Studio, push

WEAR = 'local p = game.Players:GetPlayers()[1] p:SetAttribute("SuitLevel", %d) p:SetAttribute("PackLevel", %d) p:SetAttribute("BeamerLevel", %d) return 1'
GAIT = """
workspace:SetAttribute("Gait", "%s")
task.spawn(function()
	local human, home, turn = me.Character.Humanoid, me.Character:GetPivot().Position, 0
	human.WalkSpeed = 16
	while workspace:GetAttribute("Gait") == "%s" and human.Parent do
		turn += 1
		human:MoveTo(home + Vector3.new(math.cos(turn), 0, math.sin(turn)) * 7)
		if %s then human.Jump = true end
		task.wait(0.5)
	end
end)
return 1"""
WORN = """
local character, out = me.Character, {}
local suit = character:FindFirstChild("WornSuit")
local function off(part) local w = part:FindFirstChildOfClass("Weld") return (part.Position - (w.Part0.CFrame * w.C0 * w.C1:Inverse()).Position).Magnitude end
local worst = 0
for _, part in if suit then suit:GetChildren() else {} do worst = math.max(worst, off(part)) end
local shirt, pants = character:FindFirstChildOfClass("Shirt"), character:FindFirstChildOfClass("Pants")
return ("%s pieces %d off %.2f shirt %s pants %s"):format(character.Humanoid.RigType.Name, if suit then #suit:GetChildren() else 0, worst, shirt and shirt.ShirtTemplate or "-", pants and pants.PantsTemplate or "-")
"""
STONES = EVENT_LIB + """
local RunService = game:GetService("RunService")
local id, known = "%s", %s
local plate
for _, one in game.CollectionService:GetTagged("SignStone") do if one:GetAttribute("StoneId") == id then plate = one end end
if not plate then return "no stone" end
local LightSigns = require(RS.StarPals.Shared.Config.LightSigns)
local index = {}
if known then for _, a in LightSigns.stones.byId[id].signs do index[a] = { n = 1, best = "normal" } end end
debug("reset") debug("set", "tutorial", 6) debug("set", "index", index) debug("resync")
local front = plate.CFrame.LookVector
go(plate.Position + front * 9 + Vector3.new(0, 2, 0), 3)
local root = me.Character.PrimaryPart
root.CFrame = CFrame.lookAt(root.Position, root.Position - front)
local said = {}
for _, label in me.PlayerGui:GetDescendants() do if label:IsA("TextLabel") and label.Visible and label.Text:lower():find("stone") then table.insert(said, label.Text) end end
local profile, gui = debug("get"), nil
for _, one in me.PlayerGui:GetDescendants() do if one:IsA("SurfaceGui") and one.Name == "Signs" and one.Adornee == plate then gui = one end end
gui = gui or plate:FindFirstChild("Signs")
return game.HttpService:JSONEncode({ id = id, known = known, gui = gui ~= nil, stones = profile.stones or {}, said = said, at = { plate.Position.X, plate.Position.Y, plate.Position.Z }, front = { front.X, front.Y, front.Z } })
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, parts = Path(sys.argv[1]), sys.argv[2:] or ["suits", "catch", "ship", "stones"]
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        studio.run(EVENT_LIB + 'debug("reset") debug("sky", 300) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) return 1', "Client")

        def shot(name, eye):
            Image.open(io.BytesIO(capture(studio, name, eye[:3], eye[3:], "Client"))).convert("RGB").save(out / f"{name}.jpg", quality=92)

        def snap(name, code="camera.Position, camera * Vector3.new(0, 0, -10)"):
            shot(name, json.loads(studio.run(f'local r = game.Players.LocalPlayer.Character.PrimaryPart.CFrame local camera = workspace.CurrentCamera.CFrame local e, l = {code} return game.HttpService:JSONEncode({{e.X, e.Y, e.Z, l.X, l.Y, l.Z}})', "Client")))

        def spot(ground):
            place = studio.run(PLACE_.replace("CEILING", "200").replace("ID", ground), "Client", 60)
            studio.run(GO % place, "Client", 40)

        if "suits" in parts:
            spot("west_fields")
            for tier, pack in ((0, 1), (1, 1), (2, 3), (3, 5)):
                studio.run(WEAR % (tier, pack, 1), "Server")
                time.sleep(1.5)
                print("suit", tier, studio.run(EVENT_LIB + WORN, "Client"))
                if tier == 0:
                    continue
                snap(f"s{tier}_a", "r * Vector3.new(2.5, 1, -6), r * Vector3.new(0, 0, 0)")
                snap(f"s{tier}_b", "r * Vector3.new(4, 2, 5), r * Vector3.new(0, 0, 0)")
                for gait, jump in (("run", "false"), ("jump", "true")):
                    studio.run(EVENT_LIB + GAIT % (gait, gait, jump), "Client")
                    time.sleep(0.8)
                    snap(f"s{tier}_{gait}1", "r * Vector3.new(3.5, 1, -5), r * Vector3.new(0, 0, 0)")
                    snap(f"s{tier}_{gait}2", "r * Vector3.new(-5, 0.5, 2.5), r * Vector3.new(0, 0, 0)")
                studio.run('workspace:SetAttribute("Gait", nil) return 1', "Client")
                time.sleep(0.8)
                print("  after moving", studio.run(EVENT_LIB + WORN, "Client"))
            studio.run(WEAR % (0, 0, 1), "Server")
            time.sleep(1.2)
            print("taken off", studio.run(EVENT_LIB + WORN, "Client"))
        if "catch" in parts:
            studio.run(EVENT_LIB + 'debug("gear", "beamer", 1) return 1', "Client")
            studio.run(WEAR % (2, 1, 1), "Server")
            spot("west_fields")
            steps = (("Throwing", 3, 0.35, "c_throw", 'debug("next", "tuftle") client:Invoke("pilot", "perfect") client:Invoke("lure")'), ("Beaming", 30, 1.2, "c_beam", ""), ("Result", 40, 1.0, "c_reveal", ""))
            for phase, wait, after, name, before in steps:
                print(phase, studio.run(PHASE % (before, wait, phase, after), "Client", 60))
                snap(name)
                if name == "c_beam":
                    snap("c_side", "r * Vector3.new(4, 1.5, -5), r * Vector3.new(0, 0.5, -1)")
            time.sleep(4)
        if "ship" in parts:
            for tier, rocket in ((1, 1), (2, 2), (3, 3)):
                studio.run(EVENT_LIB + f'debug("gear", "rocket", {rocket}) return 1', "Client")
                studio.run(WEAR % (tier, 1, 1), "Server")
                print("boards", studio.run(EVENT_LIB + """
for _, item in game.CollectionService:GetTagged("LandingPad") do if item:GetAttribute("PadId") == "LandingPad" then go(item:GetPivot().Position + Vector3.new(8, 5, 0), 1.5) end end
call("Controllers/FlightController", "board", "LandingPad")
task.wait(6)
return tostring(call("Controllers/FlightController", "getState"))""", "Client", 40))
                print("suit", tier, studio.run(EVENT_LIB + WORN, "Client"))
                snap(f"f{tier}_seen")
                for name, at in (("front", "1.6, 2.6, -4.5"), ("side", "4.5, 2.6, -1"), ("back", "-2, 3.4, 4")):  # past the camera of the flight
                    studio.run(f"""local s, me = game:GetService("RunService"), game.Players.LocalPlayer
pcall(s.UnbindFromRenderStep, s, "ShotCamera")
s:BindToRenderStep("ShotCamera", 5000, function() local r = me.Character.PrimaryPart.CFrame workspace.CurrentCamera.CFrame = CFrame.lookAt(r * Vector3.new({at}), r * Vector3.new(0, 0.3, 0)) end)
task.wait(0.6) return 1""", "Client")
                    Image.open(io.BytesIO(next(base64.b64decode(p["data"]) for p in studio._request("tools/call", {"name": "screen_capture", "arguments": {"studio_id": studio.studio_id, "datamodel_type": "Client", "capture_id": name}})["content"] if p.get("type") == "image"))).convert("RGB").save(out / f"f{tier}_{name}.jpg", quality=92)
                studio.run('game:GetService("RunService"):UnbindFromRenderStep("ShotCamera") return 1', "Client")
                print("leaves", studio.run(EVENT_LIB + """
call("Controllers/FlightController", "press", "autoLand")
local till = os.clock() + 40
while call("Controllers/FlightController", "getState") ~= "OnFoot" and os.clock() < till do task.wait(0.3) end
task.wait(1.5)
return tostring(call("Controllers/FlightController", "getState"))""", "Client", 60))
        if "stones" in parts:
            studio.run(WEAR % (0, 0, 0), "Server")
            for stone in ("meadow_1", "meadow_2", "meadow_3"):
                for known in ("false", "true"):
                    answer = studio.run(STONES % (stone, known), "Client", 40)
                    print("stone", answer[:400])
                    if answer.startswith("{"):
                        one = json.loads(answer)
                        at, front = one["at"], one["front"]
                        side = [-front[2], 0, front[0]]
                        place = lambda far, over, across: [at[i] + front[i] * far + side[i] * across + (over if i == 1 else 0) for i in range(3)] + at
                        shot(f"t_{stone}_{known}", place(11, 1, 4))
                        if known == "true":
                            shot(f"t_{stone}_far", place(34, 8, 12))
                            shot(f"t_{stone}_back", place(-13, 4, -7))
                            snap(f"t_{stone}_player")
            print(studio.run(EVENT_LIB + 'go(workspace.World.pompom_meadow.Spawn.Position + Vector3.new(0, 4, 0), 2) local s = workspace.World.pompom_meadow.Spawn.CFrame workspace.CurrentCamera.CFrame = CFrame.lookAt((s * CFrame.new(0, 7, 13)).Position, (s * CFrame.new(0, 3, -10)).Position) task.wait(1) return 1', "Client"))
            snap("t_start", "workspace.World.pompom_meadow.Spawn.CFrame * Vector3.new(0, 8, 13), workspace.World.pompom_meadow.Spawn.CFrame * Vector3.new(0, 4, -12)")
        for line in warnings(studio):
            print("log:", line[:220])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
