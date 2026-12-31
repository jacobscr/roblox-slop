"""Opens and uses every menu with real key presses, focus moves and mouse clicks in a playtest (Studio, one player).

  python tools/menu_input.py
"""

import json
import sys
import time

from server_plan import CLEAN, HELPERS, PROFILE
from shots import DEVICE, SEED
from sync import Studio, push

LOOK = """
local GuiService = game:GetService("GuiService")
local dev = game.ReplicatedStorage:WaitForChild("DevClient")
local open = "-"
for _, name in { "Book", "Backpack", "StarMap", "Tasks", "Settings", "Kiosk", "Odds" } do
	if dev:Invoke("call", "UI/Windows", "isOpen", name) then open = name end
end
local s = GuiService.SelectedObject
local path = "-"
if s then
	local names, node = {}, s
	for _ = 1, 4 do table.insert(names, 1, node.Name) node = node.Parent if not node then break end end
	path = table.concat(names, "/")
end
local visible = s ~= nil and s.AbsoluteSize.X > 0
return game:GetService("HttpService"):JSONEncode({ open = open, focus = path, visible = visible })
"""


class Pad:
    def __init__(self, studio):
        self.studio = studio
        self.good = True

    def keys(self, *codes):
        actions = []
        for code in codes:
            actions += [{"action": "keyPress", "key_code": code}, {"action": "wait", "wait_time_ms": 350}]
        self.studio.call("user_keyboard_input", {"studio_id": self.studio.studio_id, "datamodel_type": "Client", "actions": actions})

    def click(self, code):
        x, y = json.loads(self.studio.run(code, "Client", 30))
        self.studio.call("user_mouse_input", {"studio_id": self.studio.studio_id, "datamodel_type": "Client", "actions": [
            {"action": "moveTo", "x": x, "y": y}, {"action": "wait", "wait_time_ms": 150}, {"action": "mouseButtonClick", "mouse_button": "left"}]})
        time.sleep(0.6)

    def look(self):
        time.sleep(0.4)
        return json.loads(self.studio.run(LOOK, "Client", 30))

    def check(self, name, good, detail=""):
        self.good = self.good and good
        print("PASS" if good else "FAIL", name, detail, flush=True)


def find(path: str) -> str:
    """Luau: `node` = the visible GuiObject below PlayerGui whose ancestors contain the '/'-separated names in order."""
    parts = ",".join(f'"{part}"' for part in path.split("/"))
    return f"""local parts = {{ {parts} }}
local node
for _, item in game.Players.LocalPlayer.PlayerGui:GetDescendants() do
	if item.Name == parts[#parts] and item:IsA("GuiObject") and item.AbsoluteSize.X > 0 and (item.Selectable or not item:IsA("GuiButton")) then
		local need, up, shown = #parts - 1, item.Parent, item.Visible
		while up and up.Name ~= "PlayerGui" do
			if up:IsA("GuiObject") and not up.Visible or up:IsA("ScreenGui") and not up.Enabled then shown = false end
			if need > 0 and up.Name == parts[need] then need -= 1 end
			up = up.Parent
		end
		if shown and need == 0 then node = item break end
	end
end
assert(node, "not visible: {path}")
"""


def centre(path: str) -> str:
    return find(path) + """local middle = node.AbsolutePosition + node.AbsoluteSize / 2
return game:GetService("HttpService"):JSONEncode({ middle.X, middle.Y })"""


def focus(path: str) -> str:
    return find(path) + """if not node.Selectable then node = node:FindFirstChildWhichIsA("GuiButton", true) end
game:GetService("GuiService").SelectedObject = node return node:GetFullName()"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio = Studio()
    pad = Pad(studio)
    state = lambda code: studio.run('local dev = game.ReplicatedStorage:WaitForChild("DevClient") local s = dev:Invoke("call", "State", "getProfile") return tostring(' + code + ")", "Client", 30)
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.run(DEVICE % ("default", "default"))
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        print(studio.run(SEED, "Client", 60))
        time.sleep(1)

        for key, name in {"One": "Book", "Two": "Backpack", "Three": "Tasks", "Four": "Settings"}.items():
            pad.keys(key)
            opened = pad.look()["open"]
            pad.keys("Q")
            pad.check(f"key {key} opens {name}, Q closes", opened == name and pad.look()["open"] == "-", opened)
        for button, name in {"book": "Book", "pack": "Backpack", "tasks": "Tasks", "settings": "Settings"}.items():
            pad.click(centre(f"StarPals_Menu/{button}/Button"))
            opened = pad.look()["open"]
            pad.keys("Q")
            pad.check(f"click on {button}", opened == name, opened)

        # Studio has no gamepad: simulated pad buttons arrive as a keyboard. The arrow keys move the same focus, so this
        # checks where it goes and that it never leaves the window. Opening by D-pad and closing by B stay unchecked.
        for key, name, first, moves in [
            ("One", "Book", "Left/Species/Cards/Alien", ["Right", "Down", "Down", "Up", "Up", "Up", "Up", "Right", "Left"]),
            ("Two", "Backpack", "Left/Holder/Alien", ["Right", "Down", "Down", "Down", "Right", "Right", "Right", "Right", "Right", "Down"]),
            ("Three", "Tasks", "Task2/Claim", ["Down", "Up", "Up", "Up", "Left", "Right"]),
            ("Four", "Settings", "tapToggle/Hit", ["Down", "Down", "Down", "Down", "Down", "Down", "Up"]),
        ]:
            pad.keys(key)
            studio.run(focus(first), "Client", 30)
            trail, fine = [], True
            for move in ["", *moves]:
                if move:
                    pad.keys(move)
                now = pad.look()
                trail.append(f"{move} {now['focus']}")
                fine = fine and now["open"] == name and now["visible"]
            pad.keys("Q")
            after = pad.look()
            pad.check(f"focus {name}", fine and after["open"] == "-", " > ".join(trail) + f" | after Q: {after['open']} {after['focus']}")
            studio.run('game:GetService("GuiService").SelectedObject = nil return ""', "Client", 30)

        # Real use: claim the finished task, choose a companion, switch a setting.
        pad.keys("Three")
        dust = int(state("s.stardust"))
        studio.run(focus("Task2/Claim"), "Client", 30)
        pad.keys("Return")
        time.sleep(1.5)
        pad.check("focus and confirm claims the task", int(state("s.stardust")) == dust + 400, f"{dust} -> {state('s.stardust')}")
        studio.run('game:GetService("GuiService").SelectedObject = nil return ""', "Client", 30)
        pad.keys("Q")
        time.sleep(2.5)
        pad.click(centre("StarPals_Menu/pack/Button"))
        pad.click(centre("Backpack/Pane/Act"))
        time.sleep(1)
        pad.check("click chooses the companion", state("s.companion") not in ("nil", ""), state("s.companion"))
        pad.keys("Q", "Four")
        pad.click(centre("leftHanded/Hit"))
        time.sleep(1)
        pad.check("click switches a setting", state("s.settings.leftHanded") == "true")
        pad.click(centre("calm/Hit"))
        time.sleep(0.6)
        calm = studio.run('return tostring(game.ReplicatedStorage.DevClient:Invoke("call", "Util/Motion", "isReduced"))', "Client", 30)
        pad.check("less motion is applied", calm == "true")
        pad.keys("Q")

        # The star map flies with a click, and no menu opens behind the curtain.
        studio.run('game.Players.LocalPlayer.PlayerGui:SetAttribute("StarPalsPreview", "map") return ""', "Client", 30)
        time.sleep(1)
        pad.click(centre("pompom_dunes/Fly"))
        pad.keys("One")
        behind = pad.look()["open"]
        time.sleep(7)
        pad.check("map flies to Pink Dunes", state("s.site") == "pompom_dunes" and behind == "-", f"site {state('s.site')}, window behind the curtain: {behind}")
        text = studio.call("get_console_output", {"studio_id": studio.studio_id})
        for line in dict.fromkeys(text.splitlines()):
            if line.strip() and not line.endswith(("ready", "started")):
                print("console:", line)
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()
    print("ALL PASS" if pad.good else "SOMETHING FAILED")


if __name__ == "__main__":
    main()
