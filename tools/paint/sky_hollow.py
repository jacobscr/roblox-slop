"""Paints the skies of Crystal Hollow: "day" is a deep blue dusk, "night" is black-blue with the milky way. Helpers: sky_meadow.py.

  python tools/paint/sky_hollow.py OUT [--size 512]     OUT/<mood>_<Face>.png
  python tools/paint/sky_hollow.py OUT --try day        shows them in the edit session without an upload (gone with the next light)
"""

import argparse
import base64
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1])]
import sky_meadow as s  # noqa: E402

AFTERGLOW = s.at(-62, 0)  # where the sun went down: west-north-west, behind the high shell
MOON, MOON_RADIUS = s.at(38, 34), math.radians(3.4)
STOPS = {  # height of the look, colour
    "day": [(-1, (34, 50, 92)), (-0.08, (72, 104, 150)), (0.0, (118, 150, 184)), (0.10, (84, 120, 170)), (0.28, (48, 78, 138)), (0.6, (26, 46, 98)), (1, (18, 32, 76))],
    "night": [(-1, (10, 14, 34)), (-0.08, (22, 34, 66)), (0.0, (36, 56, 92)), (0.12, (22, 36, 72)), (0.35, (13, 21, 50)), (1, (7, 11, 32))],
}


def moon(d, night):
    """A cold grey companion, half lit from the afterglow."""
    right, up = s.frame(MOON)
    x, y = d @ right / math.sin(MOON_RADIUS), d @ up / math.sin(MOON_RADIUS)
    r = np.where(d @ MOON > 0, np.hypot(x, y), 9)
    edge = 1 - s.smooth(0.975, 1.02, r)
    n = np.stack([x, y, np.sqrt(np.maximum(1 - r * r, 0))], -1)
    spots = s.fbm3(n * 2.1 + 3, 51, 4, 0.58)
    way = np.array([-0.78, -0.1, 0.6])
    lit = s.smooth(-0.05, 0.75, n @ way / np.linalg.norm(way) + spots * 0.06)
    tone = s.mix(s.lin(112, 124, 150), s.lin(206, 214, 226), s.smooth(-0.3, 0.35, spots)[..., None])
    return tone * (lit * (0.9 if night else 0.75))[..., None], edge * (0.25 + 0.75 * lit)


def paint(mood, face, size):
    a = (np.arange(size) + 0.5) / size * 2 - 1
    u, v = np.meshgrid(a, -a)
    d = s.direction(face, u, v).astype(np.float32)
    night, y = mood == "night", d[..., 1]
    heights, tones = zip(*STOPS[mood])
    tones = np.array([s.lin(*t) for t in tones])
    c = np.stack([np.interp(y, heights, tones[:, k]) for k in range(3)], -1)
    toward = np.maximum(d @ AFTERGLOW, 0)
    low = np.exp(-np.abs(y) / 0.16)
    c = c + s.lin(150, 120, 110) * (toward ** 6 * low * (0.05 if night else 0.55))[..., None] + s.lin(70, 150, 170) * (toward ** 2 * np.exp(-np.abs(y - 0.05) / 0.2) * (0.05 if night else 0.35))[..., None]
    # long thin veils, lit from below where the sun went down
    flat = d / np.maximum(y, 0.06)[..., None]
    veil = s.fbm3(np.stack([flat[..., 0] * 0.55 + 3, flat[..., 2] * 1.5, flat[..., 0] * 0.0], -1) * 0.8, 91, 5, 0.55)
    veil = s.smooth(0.05, 0.75, veil) * s.smooth(0.05, 0.22, y) * 0.55
    clear = 1 - veil * 0.8
    c = s.mix(c, (s.lin(20, 30, 58) if night else s.lin(104, 128, 168)) + s.lin(150, 120, 120) * (toward ** 3)[..., None] * (0 if night else 0.3), veil[..., None] * (0.5 if night else 0.6))
    stars = s.star_light(face, size, (0, size), d)
    above = s.smooth(-0.01, 0.1, y)
    c = c + stars * (above * clear * (1.35 if night else 0.35 * 1))[..., None] * (1 if night else s.smooth(0.12, 0.6, y)[..., None])
    c = c + s.milky_way(d) * (above * clear)[..., None] * (1.5 if night else 0.22)
    tone, cover = moon(d, night)
    c = c * (1 - cover[..., None]) + tone * cover[..., None]
    grain = np.random.default_rng(5).uniform(-0.5, 0.5, c.shape[:2])[..., None]
    return np.clip(s.encode(c) * 255 + grain, 0, 255).astype(np.uint8)


TRY = """
local data = game:GetService("EncodingService"):Base64Decode(buffer.fromstring("%s"))
local size, face = %d, "%s"
local pixels = buffer.create(size * size * 4)
for i = 0, size * size - 1 do buffer.writeu32(pixels, i * 4, 0xFF000000 + buffer.readu8(data, i * 3) + buffer.readu8(data, i * 3 + 1) * 256 + buffer.readu8(data, i * 3 + 2) * 65536) end
local image = game:GetService("AssetService"):CreateEditableImage({ Size = Vector2.new(size, size) })
image:WritePixelsBuffer(Vector2.zero, Vector2.new(size, size), pixels)
-- a Sky takes no unsaved picture, so six plates around the place carry it (only in Edit, never saved)
local box = workspace:FindFirstChild("SkyTry") or Instance.new("Folder")
box.Name, box.Parent = "SkyTry", workspace
local old = box:FindFirstChild(face) if old then old:Destroy() end
local v = Vector3.new
local out, up = unpack(({ Front = { v(0, 0, -1), v(0, 1, 0) }, Back = { v(0, 0, 1), v(0, 1, 0) }, Left = { v(1, 0, 0), v(0, 1, 0) }, Right = { v(-1, 0, 0), v(0, 1, 0) }, Up = { v(0, 1, 0), v(1, 0, 0) }, Down = { v(0, -1, 0), v(-1, 0, 0) } })[face])
local part = Instance.new("Part")
part.Name, part.Anchored, part.CanCollide, part.CanQuery, part.CastShadow, part.Transparency = face, true, false, false, false, 1
part.Size = v(2000, 2000, 1)
part.CFrame = CFrame.lookAt(v(0, 20, 3000) + out * 1000, v(0, 20, 3000), up)
local gui = Instance.new("SurfaceGui")
gui.Face, gui.LightInfluence, gui.MaxDistance, gui.SizingMode, gui.CanvasSize, gui.Brightness = Enum.NormalId.Front, 0, 0, Enum.SurfaceGuiSizingMode.FixedSize, Vector2.new(1024, 1024), 1
local label = Instance.new("ImageLabel")
label.Size, label.BorderSizePixel, label.ImageContent = UDim2.fromScale(1, 1), 0, Content.fromObject(image)
label.Parent = gui gui.Parent = part part.Parent = box
return "ok"
"""


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("out", type=Path)
    ask.add_argument("--size", type=int, default=1024)
    ask.add_argument("--try", dest="mood")
    args = ask.parse_args()
    if args.mood:
        from sync import Studio
        studio = Studio()
        try:
            for face in s.FACES:
                small = Image.open(args.out / f"{args.mood}_{face}.png").convert("RGB").resize((512, 512), Image.LANCZOS)
                print(face, studio.run(TRY % (base64.b64encode(small.tobytes()).decode(), 512, face)))
        finally:
            studio.close()
        return
    args.out.mkdir(parents=True, exist_ok=True)
    for mood in STOPS:
        for face in s.FACES:
            Image.fromarray(paint(mood, face, args.size)).save(args.out / f"{mood}_{face}.png")


if __name__ == "__main__":
    main()
