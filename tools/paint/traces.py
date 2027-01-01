"""What flies up where something rummages in a catch ground: a torn bit of leaf, a ring on the water, a puff of dust. White, the game
gives the colour. 128 x 128 with transparency.

  python tools/paint/traces.py OUT_DIR      SP_Scrap.png  SP_Ripple.png  SP_Dust.png
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

N, K = 128, 4
axis = (np.arange(N * K) + 0.5) / (N * K) * 2 - 1
x, y = np.meshgrid(axis, -axis)
rng = np.random.default_rng(4)


def wave(angle, parts, seed):
    r = np.random.default_rng(seed)
    return sum(r.uniform(0.4, 1) / (k + 1) * np.sin((k + 1) * angle + r.uniform(0, 6.3)) for k in range(parts))


def save(name, alpha, light=None):
    small = lambda a: np.clip(a, 0, 1).reshape(N, K, N, K).mean((1, 3))
    picture = np.full((N, N, 4), 255, np.uint8)
    if light is not None:
        picture[..., :3] = (small(light) * 255).round()[..., None]
    picture[..., 3] = (small(alpha) * 255).round()
    Image.fromarray(picture, "RGBA").save(Path(sys.argv[1]) / f"{name}.png")


# A narrow leaf with a torn end and a bent middle rib.
bend = 0.16 * np.sin(y * 2.2)
half = 0.34 * np.clip(1 - np.abs(y / 0.9) ** 2.2, 0, 1) * (1 + 0.10 * np.sin(y * 19))
inside = np.clip((half - np.abs(x - bend)) / 0.02, 0, 1)
torn = y < 0.52 + 0.10 * np.sin(x * 21) + 0.07 * np.sin(x * 47 + 1)
rib = np.clip(1 - np.abs(x - bend) / 0.03, 0, 1)
side = 0.5 + 0.5 * np.sin((y - np.abs(x - bend) * 0.9) * 26)
save("SP_Scrap", inside * torn, 0.80 + 0.16 * (x > bend) - 0.30 * rib - 0.10 * side)

# Two thin rings, uneven like on moving water.
r, a = np.hypot(x, y), np.arctan2(y, x)
ring = lambda at, wide, seed: np.exp(-(((r - at - 0.012 * wave(a, 5, seed)) / wide) ** 2)) * (0.72 + 0.28 * np.sin(a * 2 + seed))
save("SP_Ripple", 0.95 * ring(0.84, 0.040, 1) + 0.5 * ring(0.56, 0.035, 2) + 0.07 * (r < 0.84))

# A lumpy puff.
body = np.zeros_like(x)
for k in range(18):
    turn, far = k * 2.4, 0.10 + 0.40 * (k / 18) ** 0.6
    body += rng.uniform(0.35, 0.7) * np.exp(-((x - np.cos(turn) * far) ** 2 + (y - np.sin(turn) * far) ** 2) / rng.uniform(0.012, 0.035))
save("SP_Dust", 0.85 * (1 - np.exp(-1.1 * body)) * np.clip((0.97 - r) / 0.25, 0, 1), 0.82 + 0.16 * y + 0.06 * np.sin(x * 9) * np.sin(y * 8))
