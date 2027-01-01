"""shrink.py DIR: turns the PNGs in DIR into 256-colour ones. Rare colours (glow, leaves) weigh more than in a plain median cut."""
import glob
import sys

import numpy as np
from PIL import Image


def shrink(path):
    image = Image.open(path)
    if image.mode == "P":
        return
    image = image.convert("RGB")
    flat = np.asarray(image).reshape(-1, 3).astype(np.int64)
    key = (flat >> 3) @ np.array([1024, 32, 1])
    _, where, back, count = np.unique(key, return_index=True, return_inverse=True, return_counts=True)
    mean = np.stack([np.bincount(back.ravel(), flat[:, c]) / count for c in range(3)], 1).round().astype(np.uint8)
    some = np.repeat(mean, np.maximum(1, (count**0.5 / 6)).astype(int), 0)
    sample = Image.fromarray(np.resize(some, (len(some) // 64 + 1, 64, 3)), "RGB")
    palette = sample.quantize(256, method=Image.Quantize.MEDIANCUT, kmeans=3)
    image.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG).save(path, optimize=True)


for name in glob.glob(sys.argv[1] + "/*.png"):
    shrink(name)
