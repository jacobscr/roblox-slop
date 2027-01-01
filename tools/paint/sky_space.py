"""Paints the sky of the Starsea as six cube faces: blue black, a galaxy with lanes of dust, one big nebula of rust and
petrol in the direction of the Rust Nebula, a far green veil, thousands of stars. Same layout as sky_meadow.py.

  python tools/paint/sky_space.py OUT [--size 256]        OUT/day_<Face>.png, a view sheet, and the seams measured
Uploading: tools/upload_paints.py sky OUT starsea.
"""

import argparse
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import sky_meadow as base
from sky_meadow import FACES, at, direction, encode, fbm3, lin, mix, smooth

SUN = base.NIGHT_LIGHT  # SpaceZones: paintedClockTime 15, the star that lights the ships
NEBULA = np.array([0.13, 0.14, -0.98])  # from the harbour towards the Rust Nebula
NEBULA /= np.linalg.norm(NEBULA)
VEIL = at(75, 24)
SPAN = 0.62  # size of the nebula, sine of the angle


def stars():
    """All around, more of them in the galaxy, some in loose groups."""
    rng = np.random.default_rng(815)
    p = rng.normal(size=(90000, 3))
    groups = rng.normal(size=(26, 3))
    groups /= np.linalg.norm(groups, axis=1, keepdims=True)
    p /= np.linalg.norm(p, axis=1, keepdims=True)
    near = groups[rng.integers(0, 26, 2600)] + rng.normal(size=(2600, 3)) * (0.012 + 0.05 * rng.random((2600, 1)) ** 2)
    keep = rng.random(len(p)) < 0.20 + 0.80 * np.exp(-((p @ base.GALAXY / 0.22) ** 2))
    p = np.concatenate([p[keep], near / np.linalg.norm(near, axis=1, keepdims=True)])
    bright = np.minimum(0.024 * rng.random(len(p)) ** (-1 / 1.2), 1.8)
    warmth = rng.random(len(p))[:, None]
    cold, white, warm = np.array([0.66, 0.80, 1.0]), np.ones(3), np.array([1.0, 0.74, 0.48])
    color = np.where(warmth < 0.5, mix(cold, white, warmth / 0.5), mix(white, warm, np.maximum((warmth - 0.5) / 0.5, 0) ** 1.6))
    return p, bright, color


def cloud(d, centre, span, seed):
    """Density and lit edges of one nebula. Folding the directions first gives pillars and torn edges, not blobs."""
    fold = np.stack([fbm3(d * 2.2 + k * 5.1, seed + k, 4) for k in range(3)], -1)
    q = d * 2.4 + fold * 0.85
    body = fbm3(q, seed + 7, 6, 0.55)
    ridges = 1 - np.abs(fbm3(q * 1.5 + fold * 0.5, seed + 13, 4, 0.5)) * 1.5
    away = np.linalg.norm(d - centre, axis=-1) / span
    shape = np.clip(np.exp(-(away * 1.15) ** 2) * (1 + fold[..., 0] * 1.5 + fold[..., 1] * 0.9) - 0.07, 0, 1)
    gas = smooth(-0.15, 0.75, body + 0.25) * shape
    dust = smooth(0.05, 0.55, fbm3(q * 1.3 + 9.7, seed + 23, 6, 0.58)) * smooth(0.05, 0.6, shape)
    return gas, np.clip(ridges, 0, 1) ** 4 * shape * smooth(-0.2, 0.5, body), dust, away


def paint_strip(job):
    face, size, r0, r1 = job
    rng = np.random.default_rng([7, FACES.index(face), r0])
    g = (np.arange(size) + 0.5) / size * 2 - 1
    u, v = np.meshgrid(g, -g[r0:r1])
    d = direction(face, u, v)
    large = smooth(-0.5, 0.7, fbm3(d * 1.1, 91, 3))[..., None]
    color = mix(lin(8, 12, 26), lin(17, 27, 55), large)
    # far dust: two soft colours, so that no direction is empty
    color = color + lin(42, 52, 92) * smooth(0.05, 0.9, fbm3(d * 1.9 + 3, 61, 5, 0.55))[..., None] * 0.45
    color = color + lin(62, 42, 70) * smooth(0.10, 0.9, fbm3(d * 1.6 - 4, 71, 5, 0.55))[..., None] * 0.35
    light = base.star_light(face, size, (r0, r1), d)
    behind = light + base.milky_way(d) * np.array([1.25, 1.3, 1.5])

    gas, edge, dust, away = cloud(d, NEBULA, SPAN, 200)
    side = smooth(-0.6, 0.55, fbm3(d * 1.9, 241, 4) + (d @ base.frame(NEBULA)[0]) * 0.9)[..., None]
    tone = mix(lin(42, 98, 116), lin(172, 82, 58), side)
    heart = np.exp(-(away / 0.34) ** 2)[..., None]
    glow = gas[..., None] * tone * 0.85 + edge[..., None] * mix(lin(120, 190, 192), lin(246, 176, 118), side) * 0.26
    glow = glow + heart * gas[..., None] * lin(255, 206, 158) * 0.5
    shade = np.clip(dust * 0.88, 0, 0.9)[..., None]
    color = color + behind * (1 - 0.55 * gas[..., None]) * (1 - shade) + glow * (1 - shade)

    gas, edge, dust, away = cloud(d * [1, 0.55, 1], VEIL * [1, 0.55, 1], 0.5, 400)
    veil = gas[..., None] * lin(44, 104, 108) * 0.34 + edge[..., None] * lin(104, 110, 168) * 0.14
    color = color + veil * (1 - 0.8 * dust[..., None])

    # the star that gives the light: small, hard and white, with a short warm glare
    angle = np.arccos(np.clip(d @ SUN, -1, 1))[..., None]
    color = color + smooth(0.0135, 0.0115, angle) * lin(255, 250, 238) * 3 + lin(255, 214, 160) * (0.55 * np.exp(-angle / 0.022) + 0.10 * np.exp(-angle / 0.11))
    value = encode(color) * 255 + rng.random(d.shape) + rng.random(d.shape) - 1
    return r0, np.clip(np.round(value), 0, 255).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--workers", type=int, default=6)
    o = parser.parse_args()
    o.out.mkdir(parents=True, exist_ok=True)
    began, high = time.time(), max(8, o.size // 16)
    jobs = [(face, o.size, r, min(r + high, o.size)) for face in FACES for r in range(0, o.size, high)]
    images = {face: np.zeros((o.size, o.size, 3), np.uint8) for face in FACES}
    with ProcessPoolExecutor(o.workers, initializer=ready) as pool:
        for job, (r0, strip) in zip(jobs, pool.map(paint_strip, jobs)):
            images[job[0]][r0:r0 + len(strip)] = strip
    for face, image in images.items():
        Image.fromarray(image).save(o.out / f"day_{face}.png")
    print(f"{time.time() - began:.0f} s", flush=True)
    faces = base.load(o.out, "day")
    sheet = Image.new("RGB", (1930, 1930))
    north = math.degrees(math.atan2(NEBULA[0], -NEBULA[2]))
    for k, (azimuth, elevation) in enumerate(((north, 8), (75, 20), (160, 0), (251, 20), (20, -50), (60, 62))):
        sheet.paste(Image.fromarray(base.view(faces, azimuth, elevation)), (k % 2 * 970, k // 2 * 645))
    sheet.save(o.out / "views.jpg", quality=92)
    raise SystemExit(0 if base.check(o.out, "day") else 1)


def ready():
    """Every worker uses the stars of space instead of those of the meadow."""
    found = stars()
    base.make_stars = lambda: found


if __name__ == "__main__":
    main()
