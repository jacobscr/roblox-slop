"""Finds and measures licensed sounds in the Creator Store. No account, no upload, no Studio. Needs numpy and ffmpeg.

  python3 tools/sound_find.py search "cave drips" "desert wind:30" "@calm ambient:120"
      Pro Sound Effects; ":30" = at least 30 seconds, "@" in front = music of APM
  python3 tools/sound_find.py measure 9116970949 9112764806
      length, loudness (LUFS), how steady it is, level of both ends, share of the energy per band

Reading a measurement, and how the numbers get into the game: docs/stil/klang.md. Recordings stay in the temporary folder.
"""
import json, os, subprocess, sys, tempfile, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

API = "https://apis.roblox.com/toolbox-service/"
EFFECTS, MUSIC = 7462895450, 7462718749 # Pro Sound Effects, APMOfficial: the two libraries Roblox licenses for everybody
CACHE = os.path.join(tempfile.gettempdir(), "starpals_sounds")
SR = 32000
BANDS = ((20, 80), (80, 300), (300, 1000), (1000, 4000), (4000, 15900))


def ask(url):
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(API + url, timeout=30))
        except Exception as problem:
            error = problem
    raise error


def search(text):
    user, seconds = EFFECTS, None
    if text.startswith("@"):
        user, text = MUSIC, text[1:]
    if ":" in text:
        text, seconds = text.split(":")
    fields = {"searchCategoryType": "Audio", "query": text, "userId": user, "maxPageSize": 16}
    if seconds:
        fields["audioMinDurationSeconds"] = seconds
    found = ask("v2/assets:search?" + urllib.parse.urlencode(fields))
    lines = [f"## {text} {seconds or ''} ({found.get('totalResults')})"]
    for entry in found.get("creatorStoreAssets", []):
        asset = entry["asset"]
        about = (asset.get("description") or "").split("\n")[0][:80] if user == MUSIC else ""
        lines.append(f"{asset['id']} {asset['durationSeconds']}s {asset['name'].replace(' (SFX)', '')} {about}")
    return "\n".join(lines)


def file_of(asset):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, str(asset))
    if not os.path.exists(path):
        url = "https://assetdelivery.roblox.com/v1/asset?id=" + str(asset)
        subprocess.run(["curl", "-sSfL", "--compressed", "-m", "60", "-o", path, url], check=True)
    return path


def measure(asset):
    try:
        path = file_of(asset)
    except subprocess.CalledProcessError:
        return f"{asset} cannot be fetched: wrong id, or not free for everybody"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    sound = np.frombuffer(raw, dtype=np.float32)
    if len(sound) < 2000:
        return f"{asset} empty"
    report = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = [line for line in report.splitlines() if " I:" in line][-1].split()[1]
    window = int(SR * (0.5 if len(sound) > SR * 4 else 0.1))
    count = len(sound) // window
    level = 20 * np.log10(np.sqrt((sound[:count * window].reshape(count, window) ** 2).mean(1)) + 1e-6)
    middle = np.median(level)
    energy = np.abs(np.fft.rfft(sound * np.hanning(len(sound)))) ** 2
    pitch = np.fft.rfftfreq(len(sound), 1 / SR)
    share = [energy[(pitch >= low) & (pitch < high)].sum() for low, high in BANDS]
    share = [round(100 * part / sum(share)) for part in share]
    return (f"{asset} {len(sound) / SR:.1f}s {lufs} LUFS, wobble {level.std():.1f}, loudest +{level.max() - middle:.0f}, "
            f"head {level[0] - middle:+.0f}, tail {level[-1] - middle:+.0f}, bands {share}")


def details(ids):
    found = {}
    for start in range(0, len(ids), 40):
        for entry in ask("v1/items/details?assetIds=" + ",".join(ids[start:start + 40]))["data"]:
            asset = entry["asset"]
            tags = ",".join((asset["audioDetails"].get("tags") or [])[:7])
            found[str(asset["id"])] = f"{asset['name'].replace(' (SFX)', '')} | {(asset.get('description') or '').split(chr(10))[0][:140]} | {tags}"
    return found


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("search", "measure"):
        sys.exit(__doc__)
    job, wanted = sys.argv[1], list(dict.fromkeys(sys.argv[2:]))
    about = details(wanted) if job == "measure" else {}
    with ThreadPoolExecutor(8) as pool:
        for one, line in zip(wanted, pool.map(search if job == "search" else measure, wanted)):
            print(line, about.get(one, ""))
