"""Two players in one server, started by Studio itself: python tools/two_players.py

Edit mode only. Uses the profiles of Studio's own test players, never Jacob's.
"""
import sys

from server_plan import CLEAN, FOLDER, HELPERS
from sync import Studio, push, read

MORE = [
    {"path": ["ServerScriptService", "TwoPlayers"], "class": "Script", "source": read(FOLDER / "two.server.luau")},
    {"path": ["StarterPlayer", "StarterPlayerScripts", "TwoPlayersClient"], "class": "LocalScript", "source": read(FOLDER / "two.client.luau")},
]
START = 'return tostring(game:GetService("StudioTestService"):ExecuteMultiplayerTestAsync(2, "two"))'
AWAY = """
for _, item in { game.ServerScriptService:FindFirstChild("TwoPlayers") or false, game.StarterPlayer.StarterPlayerScripts:FindFirstChild("TwoPlayersClient") or false } do
	if item then item:Destroy() end
end
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio = Studio()
    try:
        push(studio, HELPERS + MORE, [])
        studio.run('game.ServerStorage:SetAttribute("TestProfileKey", nil)')  # two players need two profiles
        print(studio.run(START, "Edit", 420))
        print(str(studio.call("get_console_output", {"studio_id": studio.studio_id}))[-4000:])
    finally:
        print(studio.run(AWAY + CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
