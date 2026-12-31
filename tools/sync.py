"""Brings repo code into the Studio place "Speichertest" and runs Luau files there.

Talks to the Roblox Studio MCP server over stdio (the same local server Claude uses), so Studio needs
neither "Allow HTTP Requests" nor the Network permission. Refuses every place except PLACE_ID.

  python tools/sync.py                     sync src/ (TECHNIK.md section 2)
  python tools/sync.py --only shared server/Ports    sync only these parts of src/
  python tools/sync.py --run FILE.luau     run a file in Edit (or --mode Server / Client during a playtest)
  python tools/sync.py --test              sync, then run tools/run_tests.luau
  python tools/sync.py --lihfolk DIR       copy the listed LihFolk modules from the plugin folder (never into git)
"""

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

PLACE_ID = 87060657048024
ROOT = Path(__file__).resolve().parent.parent
MAPPING = {
    "shared": ["ReplicatedStorage", "StarPals", "Shared"],
    "server": ["ServerScriptService", "StarPals"],
    "client": ["StarterPlayer", "StarterPlayerScripts", "StarPals"],
}
CHUNK_BYTES = 150_000  # source bytes per execute_luau call

SHARED = ["ReplicatedStorage", "LihFolk"]
SERVER = ["ServerStorage", "LihFolk"]
LIHFOLK = {
    "lihfolk-systems/src/Shared/Signal.luau": SHARED + ["Signal"],
    "lihfolk-systems/src/Shared/Janitor.luau": SHARED + ["Janitor"],
    "lihfolk-systems/src/Shared/RateLimit.luau": SHARED + ["RateLimit"],
    "lihfolk-systems/src/Shared/Net.luau": SHARED + ["Net"],
    "lihfolk-systems/src/Shared/Odds.luau": SHARED + ["Odds"],
    "lihfolk-systems/src/Server/PlayerData.luau": SERVER + ["PlayerData"],
    "lihfolk-ui/src/LihFolkUITheme.luau": SHARED + ["UI", "LihFolkUITheme"],
    "lihfolk-ui/src/LihFolkUIIcons.luau": SHARED + ["UI", "LihFolkUIIcons"],
    "lihfolk-ui/src/LihFolkUIComponents.luau": SHARED + ["UI", "LihFolkUIComponents"],
    "lihfolk-ui/src/LihFolkUIController.luau": SHARED + ["UI", "LihFolkUIController"],
    "lihfolk-vfx/src/LihFolkVFX_Abilities.luau": SHARED + ["LihFolkVFX_Abilities"],
}


class Studio:
    def __init__(self) -> None:
        launcher = Path(os.environ["LOCALAPPDATA"]) / "Roblox" / "mcp.bat"
        self.process = subprocess.Popen(
            ["cmd.exe", "/c", str(launcher)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.lines: queue.Queue = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.next_id = 0
        self._request(
            "initialize",
            {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "sync", "version": "1"}},
        )
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.studio_id = self._find_place()

    def _read(self) -> None:
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def _send(self, message: dict) -> None:
        self.process.stdin.write((json.dumps(message) + "\n").encode("utf-8"))
        self.process.stdin.flush()

    def _request(self, method: str, params: dict, timeout: float = 330) -> dict:
        self.next_id += 1
        self._send({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        while True:
            line = self.lines.get(timeout=timeout)
            if line is None:
                raise SystemExit("Studio MCP server closed the connection")
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if message.get("id") == self.next_id and "method" not in message:
                if "error" in message:
                    raise SystemExit(f"MCP error: {message['error']}")
                return message["result"]

    def call(self, tool: str, arguments: dict) -> str:
        result = self._request("tools/call", {"name": tool, "arguments": arguments})
        text = "\n".join(part.get("text", "") for part in result.get("content", []))
        if result.get("isError"):
            raise SystemExit(f"{tool} failed:\n{text}")
        return text

    def _find_place(self) -> str:
        import time

        for _ in range(20):  # a fresh server needs a moment to see the open windows
            studios = json.loads(self.call("list_roblox_studios", {}))["studios"]
            matches = [s["id"] for s in studios if s.get("placeId") == PLACE_ID]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                raise SystemExit("Speichertest is open more than once. Close the extra window first.")
            time.sleep(0.5)
        raise SystemExit("Speichertest is not open in Studio")

    def run(self, code: str, mode: str = "Edit", timeout: int = 300) -> str:
        guard = f'assert(game.PlaceId == {PLACE_ID}, "wrong place") '
        return self.call(
            "execute_luau",
            {"code": guard + code, "datamodel_type": mode, "studio_id": self.studio_id, "timeout": timeout},
        )

    def close(self) -> None:
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()


def repo_files(only: list) -> list:
    files = []
    for folder, target in MAPPING.items():
        base = ROOT / "src" / folder
        for path in sorted(base.rglob("*.luau")):
            where = path.relative_to(ROOT / "src").as_posix()
            if only and not any(where == part or where.startswith(part.rstrip("/") + "/") for part in only):
                continue
            parts = list(path.relative_to(base).parts)
            name = parts.pop()[: -len(".luau")]
            kind = "ModuleScript"
            for suffix, class_name in ((".server", "Script"), (".client", "LocalScript")):
                if name.endswith(suffix):
                    name, kind = name[: -len(suffix)], class_name
            full = target + parts + ([] if name == "init" else [name])
            files.append({"path": full, "class": kind, "source": read(path)})
    # Parents first, so an init module exists before its children.
    files.sort(key=lambda file: len(file["path"]))
    return files


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def push(studio: Studio, files: list, prune: list) -> None:
    template = read(ROOT / "tools" / "sync.luau")
    chunks, size = [[]], 0
    for file in files:
        length = len(file["source"].encode("utf-8"))
        if chunks[-1] and size + length > CHUNK_BYTES:
            chunks.append([])
            size = 0
        chunks[-1].append(file)
        size += length
    everything = {tuple(file["path"]) for file in files}
    totals = {"created": 0, "updated": 0, "same": 0}
    orphans: set = set()
    for chunk in chunks:
        payload = json.dumps({"placeId": PLACE_ID, "prune": prune, "files": chunk})
        assert "]==========]" not in payload
        result = json.loads(studio.run(template.replace("PAYLOAD]==========]", payload + "]==========]")))
        for key in totals:
            totals[key] += result[key]
        for name in result["replaced"]:
            print("class changed:", name)
        orphans |= set(result["orphans"])
    names = {".".join(path) for path in everything}
    orphans -= names
    print(f"{len(files)} files: {totals['created']} created, {totals['updated']} updated, {totals['same']} unchanged")
    for name in sorted(orphans):
        print("orphan (not deleted):", name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", nargs="+", metavar="FILE")
    parser.add_argument("--mode", default="Edit", choices=["Edit", "Server", "Client"])
    parser.add_argument("--only", nargs="+", default=[], metavar="PART")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--lihfolk", metavar="SKILLS_DIR")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    studio = Studio()
    try:
        if options.lihfolk:
            files = [
                {"path": target, "class": "ModuleScript", "source": read(Path(options.lihfolk) / source)}
                for source, target in LIHFOLK.items()
            ]
            push(studio, files, [])
        elif options.run:
            for name in options.run:
                print(studio.run(read(Path(name)), options.mode))
        else:
            push(studio, repo_files(options.only), [] if options.only else list(MAPPING.values()))
            if options.test:
                print(studio.run(read(ROOT / "tools" / "run_tests.luau")))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
