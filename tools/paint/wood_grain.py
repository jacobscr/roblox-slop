"""Paints the one picture of wood grain for every trunk, board and post (the lines run along U, it repeats on all sides).
Grey and light: the colours come from the vertices of the models. Writes wood_grain.png (512 x 512).

  python tools/paint/wood_grain.py OUT.png
"""
import sys

import numpy as np
from PIL import Image

N = 512
rng = np.random.default_rng(12)


def streaks(along: float, across: float) -> np.ndarray:
    """Periodic noise, stretched along U; mean 0, spread 1."""
    f = np.fft.fftfreq(N)
    keep = np.exp(-2 * np.pi**2 * ((f[None, :] * along) ** 2 + (f[:, None] * across) ** 2))
    out = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * keep).real
    return (out - out.mean()) / out.std()


def main() -> None:
    bend = streaks(70, 30) * 7  # the lines are not ruled
    rows, cols = np.mgrid[0:N, 0:N]

    def bent(field: np.ndarray) -> np.ndarray:
        at = (rows + bend) % N
        low = at.astype(int)
        part = at - low
        return field[low % N, cols] * (1 - part) + field[(low + 1) % N, cols] * part

    broad, middle, fine = bent(streaks(120, 14)), bent(streaks(70, 4)), bent(streaks(26, 1.1))
    cracks = np.clip(bent(streaks(48, 2.2)) - 1.25, 0, 1.2) / 1.2
    light = 0.86 + 0.035 * broad + 0.045 * middle + 0.03 * fine - 0.42 * cracks**0.8
    lip = np.roll(cracks, 2, axis=0)  # a light edge beside every crack
    light += 0.08 * np.clip(lip - cracks, 0, 1)
    Image.fromarray((np.clip(light, 0.3, 1) * 255).astype("uint8")).save(sys.argv[1])


main()
