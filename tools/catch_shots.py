"""catch_shots.py OUT_DIR ground_id [species] [--night] [--beamer N [--full]] [--walk]: one real catch in an own playtest, one picture per phase from the camera of the player.
Species: the server is told to hand out this one (DebugService), everything else runs as in the game. Changes nothing in the place."""
import io
import json
import sys
import time
from pathlib import Path

from PIL import Image

from cover_shots import PLACE_
from edit_shots import capture
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import EVENT_LIB
from sync import Studio, push

GO = EVENT_LIB + """
local p = game.HttpService:JSONDecode([==[%s]==])
local way = Vector3.new(p.wx, 0, p.wz)
local middle = Vector3.new(p.x, p.y, p.z)
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain }
local at = middle + way * (p.edge + 4)
local hit = workspace:Raycast(at + Vector3.new(0, 20, 0), Vector3.new(0, -60, 0), params)
go(hit.Position + Vector3.new(0, 3, 0), 1)
local root = me.Character.PrimaryPart
root.CFrame = CFrame.lookAt(root.Position, root.Position - way)
local camera = workspace.CurrentCamera
camera.CameraType = Enum.CameraType.Custom
camera.CFrame = CFrame.lookAt(root.Position + way * 9 + Vector3.new(0, 5, 0), root.Position - way * 8)
task.wait(1.5)
return tostring(client:Invoke("phase"))
"""
PHASE = EVENT_LIB + """
%s
local till = os.clock() + %f
while client:Invoke("phase") ~= "%s" and os.clock() < till do task.wait() end
task.wait(%f)
return tostring(client:Invoke("phase"))
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    level = sys.argv[sys.argv.index("--beamer") + 1] if "--beamer" in sys.argv else None
    if level:
        words.remove(level)
    out, ground, species = Path(words[0]), words[1], words[2] if len(words) > 2 else None
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        studio.run(EVENT_LIB + f'debug("sky", {1500 if "--night" in sys.argv else 300}) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) return 1', "Client")
        if level:
            studio.run(EVENT_LIB + f'debug("gear", "beamer", {level}) return 1', "Client")
            if "--full" in sys.argv:  # scanner and backpack of the same tier: how much of the view do they take?
                studio.run(EVENT_LIB + f'debug("gear", "scanner", {level}) debug("gear", "pack", {level}) return 1', "Client")
                studio.run(f'local p = game.Players:GetPlayers()[1] for _, n in {{ "ScannerLevel", "PackLevel", "BeamerLevel" }} do p:SetAttribute(n, {level}) end return 1', "Server")
            studio.run(f'game.Players:GetPlayers()[1]:SetAttribute("BeamerLevel", {level}) return 1', "Server")
        if species:
            print(studio.run(EVENT_LIB + f'return tostring(debug("next", "{species}"))', "Client"))
        place = studio.run(PLACE_.replace("CEILING", "200").replace("ID", ground), "Client", 60)
        print(studio.run(GO % place, "Client", 40))

        def eyes(code):
            return json.loads(studio.run(f'local r = game.Players.LocalPlayer.Character.PrimaryPart.CFrame local camera = workspace.CurrentCamera.CFrame local e, l = {code} return game.HttpService:JSONEncode({{e.X, e.Y, e.Z, l.X, l.Y, l.Z}})', "Client"))

        def snap(name, code="camera.Position, camera * Vector3.new(0, 0, -10)"):
            eye = eyes(code)
            Image.open(io.BytesIO(capture(studio, name, eye[:3], eye[3:], "Client"))).convert("RGB").save(out / f"{name}.jpg", quality=92)

        snap("0_ready")
        for name, at in (("h_front", "1.5, 1.2, -6"), ("h_side", "6.5, 1, -1"), ("h_back", "3, 2.5, 6")):
            snap(name, f"r * Vector3.new({at}), r * Vector3.new(0.6, 0.6, -0.8)")
        again = f'debug("next", "{species}") ' if species else ""
        if "--walk" in sys.argv:  # the thing in the hand: walking, running, jumping, from two sides, several moments of a step
            for gait, speed, jump in (("walk", 7, "false"), ("run", 16, "false"), ("jump", 16, "true")):
                studio.run(EVENT_LIB + f"""
workspace:SetAttribute("Gait", "{gait}")
task.spawn(function()
	local human, home, turn = me.Character.Humanoid, me.Character:GetPivot().Position, 0
	human.WalkSpeed = {speed}
	while workspace:GetAttribute("Gait") == "{gait}" and human.Parent do
		turn += 1
		human:MoveTo(home + Vector3.new(math.cos(turn), 0, math.sin(turn)) * 7)
		if {jump} then human.Jump = true end
		task.wait(0.5)
	end
end)
return 1""", "Client")
                time.sleep(1)
                for turn, (side, at) in enumerate((("front", "1.5, 1.2, -6"), ("side", "6.5, 1, -1"), ("front", "-1.5, 1.2, -6"), ("back", "3, 2, 6"))):
                    snap(f"w_{gait}_{turn}{side}", f"r * Vector3.new({at}), r * Vector3.new(0.3, 0.3, 0)")
            studio.run('workspace:SetAttribute("Gait", nil) return 1', "Client")
            return
        # the first one is only looked at and goes back into the cover, the second one is caught
        print("peek", studio.run(PHASE % ('client:Invoke("lure")', 30, "Greeting", 1.1), "Client", 60)); snap("2_peek")
        snap("2_near", "r * Vector3.new(-1.5, 2.5, -3), r * Vector3.new(0, -1.5, -10)")
        print("gone", studio.run(PHASE % ("", 30, "Idle", 1), "Client", 60))
        steps = (("Throwing", 3, 0.35, "1_throw", again + 'client:Invoke("pilot", "perfect") client:Invoke("lure")'), ("Beaming", 30, 1.2, "3_beam", ""), ("Result", 40, 1.0, "4_reveal", ""))
        for phase, wait, after, name, before in steps:
            print(phase, studio.run(PHASE % (before, wait, phase, after), "Client", 60))
            snap(name)
            if name == "3_beam":
                snap("3_side", "r * Vector3.new(7, 2, 2), r * Vector3.new(0, 0, -5)")
        time.sleep(1.2); snap("5_card")
        for line in warnings(studio):
            print("log:", line[:220])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
