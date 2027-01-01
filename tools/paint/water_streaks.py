"""Falling water: long torn fibres with clear gaps, tiles downwards. Image top = up.   python tools/paint/water_streaks.py OUT.png"""
import sys

import numpy as np
from PIL import Image

SIZE = 256
rng = np.random.default_rng(12)


def tile_noise(across, along):
    """Smooth noise that repeats in both directions: `across` x `along` knots."""
    knots = rng.random((along, across))
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    a, b = x * across, y * along
    i, j = a.astype(int), b.astype(int)
    s, t = a - i, b - j
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    k = lambda p, q: knots[q % along, p % across]
    return (k(i, j) * (1 - s) + k(i + 1, j) * s) * (1 - t) + (k(i, j + 1) * (1 - s) + k(i + 1, j + 1) * s) * t


bodies = tile_noise(7, 2)
fibres = 0.5 * tile_noise(30, 3) + 0.3 * tile_noise(58, 5) + 0.2 * tile_noise(100, 9)
torn = tile_noise(16, 7)
alpha = np.clip((bodies * 0.55 + fibres * 0.75 + torn * 0.25 - 0.62) * 2.3, 0, 1)
x = np.abs(np.linspace(-1, 1, SIZE))
alpha *= np.clip((1 - x) * 4.5, 0, 1) ** 0.8 * np.clip(1.35 - x + (tile_noise(20, 6) - 0.5) * 1.2, 0, 1)  # ragged sides
bright = np.clip(0.72 + 0.5 * (fibres - 0.4) + 0.25 * alpha, 0, 1)
low, high = np.array([176, 208, 208]), np.array([250, 254, 253])
rgb = low + (high - low) * bright[..., None]
Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA").save(sys.argv[1])
