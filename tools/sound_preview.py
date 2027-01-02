"""Renders what the game would play to an audio file, without Studio: the same numbers, the same recordings.

  lune run tools/sound_flight.luau 0 | python3 tools/sound_preview.py OUT.mp3
  lune run tools/sound_places.luau   | python3 tools/sound_preview.py OUT.mp3

Needs numpy, scipy, ffmpeg. Recordings are fetched from Roblox into a temporary folder and never belong into git.
Not the engine: no 3D, no reverb. Good for loudness, layers, seams and for letting Jacob listen before anything is built in.
Prints the loudness per second, so a hole in the sound can be seen: below -45 is silence on a laptop.
"""
import json, os, re, subprocess, sys, tempfile

import numpy as np
from scipy.signal import butter, sosfilt

SR = 32000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(tempfile.gettempdir(), "starpals_sounds")


def recording(asset, known={}):
    asset = str(asset)
    if asset not in known:
        os.makedirs(CACHE, exist_ok=True)
        path = os.path.join(CACHE, asset)
        if not os.path.exists(path):
            url = "https://assetdelivery.roblox.com/v1/asset?id=" + asset
            subprocess.run(["curl", "-sSfL", "--compressed", "-m", "60", "-o", path, url], check=True)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        known[asset] = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    return known[asset]


def cues():
    """id and volume of every one-shot, read from AudioController."""
    text = open(os.path.join(ROOT, "src/client/Controllers/AudioController.luau"), encoding="utf-8").read()
    ids = dict(re.findall(r'\["([\w.]+)"\] = "rbxassetid://(\d+)"', text))
    volumes = {name: float(volume) for name, volume in re.findall(r'\["([\w.]+)"\] = cue\(([\d.]+)', text)}
    return {name: (ids[name], volumes[name]) for name in ids if name in volumes}


def glide(wanted, step, rise, fall):
    now, out = 0.0, np.empty(len(wanted))
    for index, value in enumerate(wanted):
        now += (value - now) * (1 - np.exp(-3 * step / (rise if value > now else fall)))
        out[index] = now
    return out


def read(source, at):
    at = np.clip(at, 0, len(source) - 2)
    low = at.astype(np.int64)
    part = (at - low)[:, None].astype(np.float32)
    return source[low] * (1 - part) + source[low + 1] * part


def loop(sound, volume, speed, reference, most):
    """Util/SoundLoop: the end melts into the beginning, equal power."""
    source = recording(sound["id"])
    gain = min(most, 10 ** ((reference - sound["lufs"]) / 20))
    begin, end, fade = sound["from"], sound["to"], sound["fade"]
    period = end - begin - fade
    place = np.cumsum(speed * sound.get("speed", 1)) / SR % period
    main = read(source, (begin + fade + place) * SR)
    seam = np.clip((place - (period - fade)) / fade, 0, 1)
    again = read(source, (begin + place - (period - fade)) * SR) * (seam > 0)[:, None]
    mixed = main * np.cos(seam * np.pi / 2)[:, None] + again * np.sin(seam * np.pi / 2)[:, None]
    return mixed * (volume * gain)[:, None]


def main(out):
    data = json.load(sys.stdin)
    step, frames = data["step"], data["frames"]
    count = int(len(frames) * step * SR)
    when, ticks = np.arange(count) / SR, np.arange(len(frames)) * step
    bus, engine = np.zeros((count, 2), np.float32), np.zeros((count, 2), np.float32)
    for name, sound in data["loops"].items():
        if not any(name in frame["layers"] for frame in frames):
            continue
        volume = glide([frame["layers"].get(name, {"volume": 0})["volume"] for frame in frames], step, sound.get("rise", data["rise"]), sound.get("fall", data["fall"]))
        if volume.max() < 0.002:
            continue
        speed = np.array([frame["layers"].get(name, {"speed": 1})["speed"] for frame in frames])
        target = engine if name in data.get("filtered", []) else bus
        target += loop(sound, np.interp(when, ticks, volume), np.interp(when, ticks, speed), data["reference"], data["maxGain"]).astype(np.float32)
    if data.get("filtered"):  # the lowpass opens with the thrust
        block, state, cutoff = int(0.05 * SR), np.zeros((1, 2, 2)), 400.0
        for start in range(0, count, block):
            cutoff += (frames[min(len(frames) - 1, int(start / SR / step))]["cutoff"] - cutoff) * (1 - np.exp(-4 * 0.05))
            sos = butter(2, min(cutoff, SR * 0.49), fs=SR, output="sos")
            engine[start:start + block] = sos_step(sos, engine[start:start + block], state)
    bus += engine
    known = cues()
    for event in data["events"]:
        asset, volume = known[event["cue"]] if "cue" in event else (event["id"], 1)
        source = recording(asset)
        speed = event.get("speed", 1)
        piece = read(source, np.arange(int(len(source) / speed)) * speed) * volume * event.get("volume", 1)
        start = int(event["time"] * SR)
        piece = piece[: max(0, count - start)]
        bus[start:start + len(piece)] += piece
    peak = np.abs(bus).max()
    for second in range(0, count // SR):
        part = bus[second * SR:(second + 1) * SR]
        level = 20 * np.log10(np.sqrt((part ** 2).mean()) + 1e-6)
        print(f"{second:3d}s {level:6.1f} dB " + "#" * max(0, int(level + 50)))
    print(f"peak {peak:.2f}" + ("  CLIPS in the game" if peak > 1 else ""))
    wave = (np.clip(bus / max(1, peak), -1, 1) * 32767).astype(np.int16).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-b:a", "160k", out], input=wave, check=True)


def sos_step(sos, piece, state):
    filtered, after = sosfilt(sos, piece, axis=0, zi=state)
    state[:] = after
    return filtered


if __name__ == "__main__":
    main(sys.argv[1])
