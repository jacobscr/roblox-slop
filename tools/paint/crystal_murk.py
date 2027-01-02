"""Paints the inside of the Crystal Hollow crystals once, grey, for all colours of crystal (the mesh brings the colour).

  python tools/paint/crystal_murk.py OUT_DIR     -> murk.png (colour map) and murk_glow.png (what shines by itself), both tile

Across the picture = around the crystal, up = along it: dark clouds, growth lines across, scratches along, fine cracks that shine.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 1024
V, U = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing="ij")


def noise(rng, fu, fv, octaves=4, gain=0.5):
    """Smooth noise that tiles; fu, fv = bumps across and up."""
    out, size = np.zeros((N, N)), 1.0
    f = (np.fft.fftfreq(N) * N)
    FU, FV = f[None, :], f[:, None]
    for _ in range(octaves):
        spectrum = np.fft.fft2(rng.standard_normal((N, N))) * np.exp(-((FU / fu) ** 2 + (FV / fv) ** 2))
        layer = np.fft.ifft2(spectrum).real
        out += size * layer / layer.std()
        fu, fv, size = fu * 2.1, fv * 2.1, size * gain
    return out / out.std()


def bent(image, du, dv):
    return image[((V + dv) * N).astype(int) % N, ((U + du) * N).astype(int) % N]


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    wu, wv = noise(rng, 3, 3, 3) * 0.03, noise(rng, 3, 3, 3) * 0.03
    cloud = bent(noise(rng, 3.2, 2.2, 5, 0.55), wu * 1.6, wv * 1.6)
    fine = noise(rng, 24, 16, 3, 0.6)
    wave = noise(rng, 2.5, 1.5, 2) * 0.006
    lines = bent(noise(rng, 0.4, 26, 3, 0.8), 0 * U, wave)          # growth lines across
    some = step(-0.3, 1.0, noise(rng, 0.8, 2.5, 2))                 # only in some stretches
    along = noise(rng, 60, 0.9, 2, 0.6)                             # striae along the crystal
    light = 0.62 - 0.33 * step(-0.3, 1.3, cloud) + 0.18 * step(0.5, 2.0, -cloud)
    light *= 1 + 0.11 * lines * (0.3 + some) + 0.035 * along + 0.08 * fine
    light *= 1 - 0.30 * step(1.5, 2.1, lines) * some                 # a few sharp dark ones
    # cracks: the outline of a second cloud, thin, broken off, only in regions
    field = bent(noise(rng, 5.5, 0.75, 4, 0.42), wu * 0.35, wv)
    gv, gu = np.gradient(field)
    far = np.abs(field - 0.25) / np.maximum(np.hypot(gu, gv), 1e-4)  # pixels from the crack
    region = step(-0.15, 0.9, noise(rng, 3.2, 2.4, 2))
    wide = 1.0 + 6.0 * region * step(-0.5, 1.5, noise(rng, 7, 5, 2))
    crack = region * (1 - step(wide * 0.5, wide + 1.5, far))
    halo = region * np.exp(-far / 16) * 0.5
    light = np.clip(light + 0.3 * halo, 0.20, 0.8)
    light = light * (1 - crack) + 1.0 * crack
    # a narrow strip at the right border belongs to the worn edges of the crystals: it shines only in some stretches
    edge = step(-0.2, 1.1, noise(rng, 0.3, 5, 3))[:, :1] * 0.9
    strip = 1 - step(2.5, 4.5, np.abs((U - 0.99) * N))
    light = light * (1 - strip) + strip * (0.62 + 0.38 * edge)
    glow = np.maximum(np.clip(crack + 0.16 * halo, 0, 1), strip * (0.10 + edge))
    Image.fromarray((np.repeat(np.clip(glow, 0, 1)[..., None], 3, 2) * 255).astype(np.uint8)).save(out / "murk_glow.png")
    hue = step(-1.2, 1.2, noise(rng, 2.2, 1.6, 3))[..., None]
    tint = np.array([0.98, 1.0, 0.94]) * hue + np.array([0.80, 0.88, 1.0]) * (1 - hue)
    Image.fromarray((np.clip(light[..., None] * tint, 0, 1) * 255).astype(np.uint8)).save(out / "murk.png")
    print("mean light %.2f, bright cracks %.1f %% of the picture" % (light.mean(), (crack > 0.3).mean() * 100))


main()
