"""The seed that rises from every catch ground: a little parachute of fine hairs on a stalk, in a soft glow. 128 x 128 with transparency.

  python tools/paint/mote.py OUT.png
"""

import sys

import numpy as np
from PIL import Image

N, K = 128, 4
axis = (np.arange(N * K) + 0.5) / (N * K) * 2 - 1
x, y = np.meshgrid(axis, -axis)  # y up


def line(ax, ay, bx, by, wide):
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.clip(1.3 - np.hypot(x - ax - t * dx, y - ay - t * dy) / wide, 0, 1)


def dot(cx, cy, size):
    return np.clip((size - np.hypot(x - cx, y - cy)) / (size * 0.35), 0, 1)


alpha = 0.62 * np.clip(1 - np.hypot(x, y - 0.12) / 0.86, 0, 1) ** 1.8  # the glow is what one sees from far
for i in range(11):
    turn = np.radians(14 + i * 15.2)
    long = 0.66 + 0.08 * np.sin(i * 2.4)
    tx, ty = np.cos(turn) * long, np.sin(turn) * long * 0.86
    alpha = np.maximum(alpha, 0.85 * line(0, 0, tx, ty, 0.018))
    alpha = np.maximum(alpha, dot(tx, ty, 0.05))
alpha = np.maximum(alpha, 0.95 * line(0, 0, 0.03, -0.62, 0.022))
alpha = np.maximum(alpha, dot(0, 0, 0.11))
alpha = np.maximum(alpha, np.clip(1.3 - np.hypot((x - 0.035) / 0.07, (y + 0.72) / 0.15), 0, 1))
alpha = np.clip(alpha, 0, 1).reshape(N, K, N, K).mean((1, 3))
picture = np.full((N, N, 4), 255, np.uint8)
picture[..., 3] = (alpha * 255).round()
Image.fromarray(picture, "RGBA").save(sys.argv[1])
