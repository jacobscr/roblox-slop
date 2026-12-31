"""Screenshots of the running game. Starts and stops the playtest itself, with a fresh test profile.

  python tools/shots.py OUT_DIR DEVICE ui      every UI preview           (DEVICE: default or a simulator id such as iphone_14)
  python tools/shots.py OUT_DIR DEVICE world   the check shots of docs/welt/pompom_meadow.md
  python tools/shots.py OUT_DIR DEVICE world:night   the same at night (day, night, event)
"""

import base64
import sys
import time
from pathlib import Path

from server_plan import CLEAN, HELPERS, PROFILE
from sync import Studio, push

UI = ["touch", "ready", "full", "curious", "warning", "shy", "line", "new", "legendary", "sell", "upgrade", "odds", "treats", "toasts", "announce"]
CAMERAS = {
    "arrival": ([-1.5, 9.5, 91.9], [8, 14, 0]),
    "pond": ([29, 8, -13], [66, 2, -23]),
    "overview": ([0, 125, 165], [0, 0, -10]),
    "flowers": ([-2, 7, 62], [-13, 3, 36]),
    "kiosk": ([8, 7, 62], [30, 5, 46]),
    "tree": ([12, 9, -18], [16, 24, -66]),
    "hideout": ([-40, 11, -28], [-64, 7, -44]),
    "west": ([-10, 9, 20], [-90, 8, 20]),
}
SKY = {"day": 300, "night": 1500, "event": 60}
DEVICE = """
local simulator = game:GetService("StudioDeviceSimulatorService")
if "%s" == "default" then
	if simulator:GetDeviceAsync() ~= "default" then simulator:StopSimulationAsync() end
else
	simulator:SetDeviceAsync("%s") task.wait(0.3)
	pcall(function() simulator:SetOrientationAsync(Enum.ScreenOrientation.LandscapeRight) end) -- desktops have none
end
task.wait(0.3)
return simulator:GetDeviceAsync()
"""


class Camera:
    def __init__(self, studio: Studio, folder: Path, prefix: str) -> None:
        self.studio, self.folder, self.prefix = studio, folder, prefix

    def shoot(self, name: str, place=None) -> None:
        arguments = {"studio_id": self.studio.studio_id, "datamodel_type": "Client", "capture_id": f"shot_{name}"}
        if place:
            arguments |= {"camera_position": place[0], "look_at_position": place[1]}
        result = self.studio._request("tools/call", {"name": "screen_capture", "arguments": arguments})
        for part in result["content"]:
            if part.get("type") == "image":
                (self.folder / f"{self.prefix}_{name}.jpg").write_bytes(base64.b64decode(part["data"]))
                return
        print("no image for", name, str(result)[:300])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    folder, device, (kind, _, option) = Path(sys.argv[1]), sys.argv[2], sys.argv[3].partition(":")
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    camera = Camera(studio, folder, f"{kind}{option if kind != 'ui' else ''}_{device}")
    client = lambda code: studio.run(code, "Client", 60)
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        print(studio.run(DEVICE % (device, device)))
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        bridge = 'local dev = game.ReplicatedStorage:WaitForChild("DevBridge", 10) '
        if kind == "ui":
            camera.shoot("start")
            client(bridge + 'dev:InvokeServer("standAt", "meadow_flowers") dev:InvokeServer("fill", 5) dev:InvokeServer("fill", 2, "noctulip") dev:InvokeServer("set", "stardust", 740) dev:InvokeServer("set", "treats", { star_candy = 3 }) dev:InvokeServer("set", "tutorial", 6)')
            time.sleep(1.5)
            for name in option.split(",") if option else UI:
                client(f'local gui = game.Players.LocalPlayer.PlayerGui gui:SetAttribute("StarPalsPreview", "{name}")')
                time.sleep(3.4 if name in ("new", "legendary") else 1.3)
                camera.shoot(name)
                client('game.Players.LocalPlayer.PlayerGui:SetAttribute("StarPalsPreview", "off")')
                if name in ("sell", "upgrade", "odds"):
                    client(f'game.ReplicatedStorage:WaitForChild("DevClient"):Invoke("call", "UI/Windows", "close", "{"Odds" if name == "odds" else "Kiosk"}")')
                time.sleep(0.6 if name not in ("new", "legendary") else 2.5)
        else:
            client(bridge + f'dev:InvokeServer("sky", {SKY[option or "day"]})')
            time.sleep(12 if option in ("night", "event") else 5)
            for name, place in CAMERAS.items():
                camera.shoot(name, place)
        text = studio.call("get_console_output", {"studio_id": studio.studio_id})
        for line in text.splitlines():
            if line.strip() and not line.endswith(("ready", "started")):
                print("console:", line)
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        studio.run(DEVICE % ("default", "default"))
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
