"""Crystal Hollow in the running game, real light and sky: the cameras of sample.py.

  python tools/hollow4/play.py OUT_DIR [day,night] [names or x,y,z,x,y,z ...]     without the interface
  python tools/hollow4/play.py --figure OUT_DIR x,z,toX,toZ ...                   the game's own camera behind the figure, as a player sees it
"""
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
from edit_shots import capture  # noqa: E402
from sample import CAMERAS, ground, spot_of  # noqa: E402
from server_plan import CLEAN, HELPERS, PROFILE  # noqa: E402
from shots import EVENT_LIB  # noqa: E402
from sync import Studio, push  # noqa: E402

PHASE = {"day": 170, "night": 720}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    figure = "--figure" in sys.argv
    if figure: sys.argv.remove("--figure")
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True)
    moods = ["day"] if figure else (sys.argv[2] if len(sys.argv) > 2 else "day").split(",")
    names = sys.argv[2:] if figure else sys.argv[3:] or list(CAMERAS)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(11)
        studio.run(EVENT_LIB + """debug("set", "tutorial", 6) debug("gear", "rocket", 2) debug("set", "site", "glimmer_hollow") debug("place", Vector3.new(-22, 14, 3133)) task.wait(4) call("Controllers/GuideController", "skip") """ + ("return 1" if figure else """
for _, gui in me.PlayerGui:GetChildren() do if gui:IsA("ScreenGui") then gui.Enabled = false end end
return 1"""), "Client", 60)
        for mood in moods:
            studio.run(EVENT_LIB + f'debug("sky", {PHASE[mood]}) task.wait(8) return 1', "Client", 40)
            for name in names:
                if figure:
                    x, z, tx, tz = (float(v) for v in name.split(","))
                    y = ground(x, z)
                    print(name, studio.run(EVENT_LIB + f"""go(Vector3.new({x}, {y + 4}, {3000 + z}), 0.3)
local camera, root = workspace.CurrentCamera, me.Character.HumanoidRootPart
local way = (Vector3.new({tx - x}, 0, {tz - z})).Unit
root.CFrame = CFrame.lookAt(root.Position, root.Position + way)
camera.CameraType = Enum.CameraType.Custom
camera.CFrame = CFrame.lookAt(root.Position - way * 12 + Vector3.yAxis * 5, root.Position + Vector3.yAxis * 1.5)
task.wait(1.5)
return string.format("camera %.1f studs behind the figure", (camera.CFrame.Position - root.Position).Magnitude)""", "Client", 40))
                    continue
                eye, look = spot_of(name)
                studio.run(EVENT_LIB + f"go(Vector3.new({eye[0]}, {eye[1]}, {eye[2]}), 0.3) task.wait(2.5) for _, part in me.Character:GetDescendants() do if part:IsA('BasePart') or part:IsA('Decal') then part.Transparency = 1 end end return 1", "Client", 40)
                short = name.replace(",", "_")[:24]
                capture(studio, short, eye, look, "Client")
                time.sleep(1.5)
                (folder / f"{short}_{mood}.jpg").write_bytes(capture(studio, short, eye, look, "Client"))
    finally:
        errors = studio.call("get_console_output", {"studio_id": studio.studio_id})
        (folder / "console.txt").write_text(str(errors), encoding="utf-8")
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
