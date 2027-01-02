"""Pink Dunes in the running game, no interface, real light: the cameras of sample.py.

  python tools/dunes4/play.py OUT_DIR [day,gold,night] [names or x,y,z,x,y,z ...]
  python tools/dunes4/play.py --phone OUT_DIR ...     as an iPhone 14 sees it, with the interface and the figure
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from edit_shots import capture  # noqa: E402
from layout import AT, ground  # noqa: E402
from sample import CAMERAS, spot_of  # noqa: E402
from server_plan import CLEAN, HELPERS, PROFILE  # noqa: E402
from shots import DEVICE, EVENT_LIB  # noqa: E402
from sync import Studio, push  # noqa: E402

PHASE = {"day": 170, "gold": 545, "night": 720}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    phone = "--phone" in sys.argv
    if phone: sys.argv.remove("--phone")
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True)
    moods = [m for m in (sys.argv[2] if len(sys.argv) > 2 else "day").split(",")]
    names = sys.argv[3:] or list(CAMERAS)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        if phone: print(studio.run(DEVICE % ("iphone_14", "iphone_14")))
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(11)
        studio.run(EVENT_LIB + """debug("set", "tutorial", 6) debug("gear", "rocket", 1) debug("set", "site", "pompom_dunes") debug("place", Vector3.new(3006, 8, 62)) task.wait(4) call("Controllers/GuideController", "skip") """ + ("return 1" if phone else """
for _, gui in me.PlayerGui:GetChildren() do if gui:IsA("ScreenGui") then gui.Enabled = false end end
for _, part in me.Character:GetDescendants() do if part:IsA("BasePart") or part:IsA("Decal") then part.Transparency = 1 end end return 1"""), "Client", 60)
        for mood in moods:
            studio.run(EVENT_LIB + f'debug("sky", {PHASE[mood]}) task.wait(8) return 1', "Client", 40)
            for name in names:
                eye, look = spot_of(name)
                studio.run(EVENT_LIB + f"go(Vector3.new({eye[0]}, {eye[1]}, {eye[2]}), 0.3) return 1", "Client", 40)
                if phone:  # from behind the figure, as in the game
                    away = [eye[0] - look[0], eye[2] - look[2]]
                    far = max((away[0] ** 2 + away[1] ** 2) ** 0.5, 0.1)
                    eye = [eye[0] + away[0] / far * 11, eye[1] + 4, eye[2] + away[1] / far * 11]
                short = name.replace(",", "_")[:24]
                capture(studio, short, eye, look, "Client")
                time.sleep(1.5)
                (folder / f"{short}_{mood}.jpg").write_bytes(capture(studio, short, eye, look, "Client"))
    finally:
        errors = studio.call("get_console_output", {"studio_id": studio.studio_id})
        (folder / "console.txt").write_text(str(errors), encoding="utf-8")
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        if phone: studio.run(DEVICE % ("default", "default"))
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
