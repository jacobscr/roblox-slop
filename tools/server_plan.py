"""Runs docs/test-plan-server.md in a Studio playtest of "Speichertest" (one player).

  python tools/server_plan.py            all parts, each in its own playtest, plus the rejoin check
  python tools/server_plan.py 1 3        only these parts
  python tools/server_plan.py feel       a whole catch per rarity through the real client, and an escape
  python tools/server_plan.py --hold     install the helpers and leave them (for manual playtests)
  python tools/server_plan.py --clean    remove the helpers
"""

import re
import sys
import time

from sync import ROOT, Studio, push, read

FOLDER = ROOT / "tools" / "playtest"
PROFILE = "plan" + str(int(time.time()))
HELPERS = [
    {"path": ["ServerScriptService", "DevProbe"], "class": "Script", "source": read(FOLDER / "probe.server.luau")},
    {
        "path": ["StarterPlayer", "StarterPlayerScripts", "DevProbeClient"],
        "class": "LocalScript",
        "source": read(FOLDER / "probe.client.luau"),
    },
]
CLEAN = """
for _, probe in { game.ServerScriptService:FindFirstChild("DevProbe") or false, game.StarterPlayer.StarterPlayerScripts:FindFirstChild("DevProbeClient") or false } do
	if probe then probe:Destroy() end
end
game.ServerStorage:SetAttribute("TestProfileKey", nil)
return "helpers removed"
"""


def play(studio: Studio, start: bool) -> None:
    studio.call("start_stop_play", {"is_start": start, "studio_id": studio.studio_id})
    time.sleep(6 if start else 1)


def warnings(studio: Studio) -> list:
    text = studio.call("get_console_output", {"studio_id": studio.studio_id})
    noise = ("[StarPals] ", )
    lines = [l for l in text.splitlines() if l.strip() and not (l.startswith(noise) and l.endswith(("ready", "started")))]
    counts = {}
    for line in lines:
        counts[line] = counts.get(line, 0) + 1  # an error in a frame loop would fill the log
    # An error of our own client switches a whole system off without any check noticing: say it loudly.
    broken = [line for line in counts if re.search(r"StarPals.*:\d+: |: attempt to ", line)]
    if broken:
        print("FAIL own script error:", broken[0], flush=True)
    return [f"{line} (x{count})" if count > 1 else line for line, count in counts.items()]


def run_part(studio: Studio, name: str) -> None:
    play(studio, True)
    try:
        name, _, rounds = name.partition(":")
        head = "local ROUNDS = {" + ",".join(f'"{r}"' for r in (rounds or "common,flee").split(",")) + "}\n"
        code = head + read(FOLDER / "lib.luau") + read(FOLDER / f"{name}.luau") + '\nreturn table.concat(lines, "\\n")'
        print(f"--- {name}")
        try:
            text = studio.run(code, "Client", 290)
            # Without the right round names a part checks nothing, and nothing looks like "no failure".
            print(text if text.strip() else f"FAIL {name} checked nothing, rounds: {rounds or 'none'}", flush=True)
        except SystemExit as problem:
            print("ERROR", problem)
        time.sleep(1)
        for line in warnings(studio):
            print("  console:", line)
    finally:
        play(studio, False)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--help" in sys.argv:
        print(__doc__)
        return
    arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
    parts = [f"part{n}" if n.isdigit() else n for n in arguments] or [f"part{n}" for n in range(1, 8)] + ["rejoin1", "rejoin2"]
    studio = Studio()
    try:
        if "--clean" not in sys.argv:
            push(studio, HELPERS, [])
            studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
            if "--hold" in sys.argv:
                return
            for name in parts:
                run_part(studio, name)
    finally:
        if "--hold" not in sys.argv:
            print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
