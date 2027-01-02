"""The cloth of the protective suits: one classic shirt and one pair of classic trousers per step, 585 x 559, painted here.

  python tools/suit_cloth.py paint OUT_DIR      suit_N_shirt.png, suit_N_pants.png and sheet.png

What stands off the body comes from tools/concept/suit.mjs. Cloth on the template lies exactly on the body, so the straps of the backpack stay above it.
Each limb is a strip of four sides 64 wide and 128 high; the lowest 14 % are the hand or the foot.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIZE, K = (585, 559), 3  # painted three times as large
TORSO = {"front": (231, 74, 128, 128), "back": (427, 74, 128, 128), "right": (165, 74, 64, 128), "left": (361, 74, 64, 128), "up": (231, 8, 128, 64), "down": (231, 204, 128, 64)}
RIGHT = {"left": (19, 355, 64, 128), "back": (85, 355, 64, 128), "right": (151, 355, 64, 128), "front": (217, 355, 64, 128), "up": (217, 289, 64, 64), "down": (217, 485, 64, 64)}
LEFT = {"front": (308, 355, 64, 128), "left": (374, 355, 64, 128), "back": (440, 355, 64, 128), "right": (506, 355, 64, 128), "up": (308, 289, 64, 64), "down": (308, 485, 64, 64)}


def rgb(text):
    return np.array([int(text[i : i + 2], 16) for i in (0, 2, 4)], float) / 255


CLOTH, LEATHER, DARK, ORANGE, WHITE, SLATE, COPPER, BROWN = (rgb(c) for c in ("b09a6c", "6b4a31", "3a4046", "cf6a2c", "dcd8cc", "56646d", "b0703f", "55402f"))
NOISE = np.random.default_rng(4)


def soft(h, w, cell):
    """Smooth noise, -1 .. 1."""
    grid = NOISE.uniform(-1, 1, (int(h / cell) + 3, int(w / cell) + 3))
    big = Image.fromarray((grid * 127 + 128).astype(np.uint8)).resize((int(grid.shape[1] * cell), int(grid.shape[0] * cell)), Image.BICUBIC)
    return (np.asarray(big)[:h, :w].astype(float) - 128) / 127


class Side:
    """One side of a limb. Places in parts of its width (-1 .. 1 from the middle) and its height (0 top .. 1)."""

    def __init__(self, w, h, color):
        self.w, self.h = w * K, h * K
        self.c = np.ones((self.h, self.w, 3)) * color
        y, x = np.mgrid[0 : self.h, 0 : self.w]
        self.y, self.x = (y + 0.5) / self.h, ((x + 0.5) / self.w) * 2 - 1
        self.px = x, y

    def fill(self, mask, color, much=1.0):
        m = np.clip(mask, 0, 1)[..., None] * much
        self.c = self.c * (1 - m) + color * m

    def area(self, x0, x1, y0, y1, edge=0.012):
        """Soft-edged rectangle as a mask."""
        e = edge * 128 * K / self.h * 2
        ex = edge * 128 * K / self.w * 2
        return np.clip((self.x - x0) / ex, 0, 1) * np.clip((x1 - self.x) / ex, 0, 1) * np.clip((self.y - y0) / e, 0, 1) * np.clip((y1 - self.y) / e, 0, 1)

    def seam(self, x0, y0, x1, y1, wide=1.1, stitch=False, color=None):
        """Dark groove with a light rim below; stitches beside it. In places of the side."""
        ax, ay, bx, by = (x0 + 1) / 2 * self.w, y0 * self.h, (x1 + 1) / 2 * self.w, y1 * self.h
        dx, dy = bx - ax, by - ay
        long = np.hypot(dx, dy)
        t = np.clip(((self.px[0] - ax) * dx + (self.px[1] - ay) * dy) / long**2, 0, 1)
        d = np.hypot(self.px[0] - ax - t * dx, self.px[1] - ay - t * dy) / K
        side = ((self.px[0] - ax) * dy - (self.px[1] - ay) * dx) / long / K
        if color is not None:
            self.fill(np.clip(wide + 0.5 - d, 0, 1), color)
            return
        self.c *= 1 - 0.42 * np.clip(wide + 0.5 - d, 0, 1)[..., None]
        self.c *= 1 + 0.12 * (np.clip(1 - np.abs(np.abs(side) - wide - 0.9), 0, 1) * (d < wide + 2.5))[..., None]
        if stitch:
            dash = ((t * long / K) % 5 < 3) * np.clip(0.9 - np.abs(side - wide - 2.6), 0, 1) * (t > 0) * (t < 1)
            self.fill(dash, self.c * 0.3 + np.array([0.93, 0.87, 0.72]) * 0.7, 0.8)

    def dot(self, x, y, r, color):
        d = np.hypot(self.px[0] - (x + 1) / 2 * self.w, self.px[1] - y * self.h) / K
        self.fill(np.clip(r + 1.2 - d, 0, 1), color * 0.45)
        self.fill(np.clip(r + 0.3 - d, 0, 1), color)
        self.fill(np.clip(r * 0.45 - np.hypot(self.px[0] - (x + 1) / 2 * self.w + r * K * 0.35, self.px[1] - y * self.h + r * K * 0.35) / K + 0.4, 0, 1), np.minimum(color * 1.35, 1))

    def patch(self, x0, x1, y0, y1, color, stitch=True):
        self.fill(self.area(x0 - 0.05, x1 + 0.05, y0 - 0.012, y1 + 0.022), self.c * 0.62)
        self.fill(self.area(x0, x1, y0, y1), color)
        if stitch:
            for a, b, c, d in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
                self.seam(a, b, c, d, 0.3)

    def shade(self, foot=0.16, edge=0.2):
        self.c *= (1 - edge * np.clip((np.abs(self.x) - 0.72) / 0.28, 0, 1) ** 1.5)[..., None]
        self.c *= (1.05 - foot * self.y)[..., None]


def weave(s, strong=0.05, spots=0.06):
    x, y = s.px
    s.c *= (1 + strong * (((x // K + y // K) % 2) - 0.5) + spots * soft(s.h, s.w, 26 * K) + 0.03 * soft(s.h, s.w, 5 * K))[..., None]


def quilt(s, rows, y0=0.0, y1=1.0, deep=0.34):
    """Padded rolls across the limb."""
    t = (s.y - y0) / (y1 - y0) * rows
    on = ((t >= 0) & (t < rows)).astype(float)
    r = np.abs(t % 1 - 0.46)
    s.c *= (1 + on * (0.06 - deep * np.clip((r - 0.3) / 0.24, 0, 1) ** 2))[..., None]


def coat(side, where, tone):  # ---- 1 Dust Coat
    s = side
    weave(s)
    if where == "torso":
        if tone == "front":
            s.seam(0.12, 0.0, 0.12, 1.0, 1.0, True)
            s.seam(-0.5, 0.0, 0.1, 0.2), s.seam(0.62, 0.0, 0.14, 0.2)
            for y in (0.3, 0.5, 0.7, 0.9):
                s.dot(0.0, y, 2.6, LEATHER)
            s.patch(0.34, 0.8, 0.36, 0.62, CLOTH * 0.97), s.patch(0.31, 0.83, 0.34, 0.43, CLOTH * 0.88), s.dot(0.57, 0.41, 1.8, ORANGE)
            s.seam(-0.85, 0.66, -0.3, 0.7, 1.0, True)
        if tone == "back":
            s.seam(-1, 0.24, 1, 0.24, 1.0, True), s.seam(0, 0.24, 0, 1, 1.2)
            s.seam(-0.5, 0.86, 0.5, 0.86, 1.6)
    if where == "arm":
        s.seam(0, 0, 0, 0.84, 0.6)
        if tone == "back":
            s.patch(-0.62, 0.62, 0.4, 0.6, LEATHER)
        s.fill(s.area(-1.2, 1.2, 0.85, 1.2), LEATHER * 0.9)
        s.seam(-1, 0.85, 1, 0.85, 0.9)
    if where == "leg":
        if tone == "front":
            s.patch(-0.66, 0.66, 0.4, 0.57, LEATHER * 1.15)
        s.fill(s.area(-1.2, 1.2, 0.66, 1.2), LEATHER * 0.62)
        s.seam(-1, 0.66, 1, 0.66, 1.4)
        for y in (0.74, 0.8) if tone == "front" else ():
            s.seam(-0.5, y, 0.5, y + 0.02, 1.0, color=CLOTH)
        s.fill(s.area(-1.2, 1.2, 0.965, 1.2), DARK * 0.6)
    s.shade()


def storm(side, where, tone):  # ---- 2 Storm Suit
    s = side
    weave(s, 0.03, 0.05)
    if where == "torso":
        if tone in ("front", "back"):
            s.fill(s.area(-1.2, -0.7, 0, 1.2) + s.area(0.7, 1.2, 0, 1.2), DARK)
            s.patch(-0.56, 0.56, 0.2, 0.56, WHITE)
            s.seam(0, 0.2, 0, 0.56, 0.9)
            for x in (-0.47, 0.47):
                for y in (0.25, 0.51):
                    s.dot(x, y, 1.5, DARK * 1.3)
            s.seam(-0.7, 0.66, 0.7, 0.66, 1.5, color=COPPER), s.seam(-0.7, 0.8, 0.7, 0.8, 1.0)
            if tone == "front":
                s.patch(0.14, 0.44, 0.29, 0.37, ORANGE)
            s.seam(-0.7, 0, -0.7, 1, 0.8), s.seam(0.7, 0, 0.7, 1, 0.8)
        else:
            s.fill(s.area(-1.2, 1.2, 0, 1.2), DARK)
            quilt(s, 9, 0.1, 1.0, 0.3)
    if where == "arm":
        s.fill(s.area(-1.2, 1.2, 0.45, 0.84), DARK)
        quilt(s, 5, 0.45, 0.84, 0.35)
        s.fill(s.area(-1.2, 1.2, 0.85, 1.2), DARK * 0.75)
        s.seam(-1, 0.85, 1, 0.85, 1.2, color=COPPER)
    if where == "leg":
        s.seam(0, 0, 0, 0.45, 0.7)
        if tone in ("left", "right"):
            s.seam(0, 0.0, 0, 0.5, 1.3, color=COPPER)
        s.fill(s.area(-1.2, 1.2, 0.5, 1.2), DARK * 0.85)
        s.fill(s.area(-1.2, 1.2, 0.95, 1.2), DARK * 0.45)
    s.shade()


def polar(side, where, tone):  # ---- 3 Polar Suit
    s = side
    weave(s, 0.02, 0.03)
    if where == "torso":
        quilt(s, 6, 0.24, 1.0)
        s.fill(s.area(-1.2, 1.2, -0.2, 0.24), ORANGE)
        s.seam(-1, 0.24, 1, 0.24, 1.4)
        if tone == "front":
            s.seam(0, 0.0, 0, 1, 2.2, color=DARK), s.seam(0, 0.0, 0, 1, 0.5, color=WHITE * 0.7)
            s.patch(-0.72, -0.3, 0.36, 0.5, SLATE), s.seam(-0.66, 0.4, -0.36, 0.4, 1.0, color=ORANGE)
        if tone == "back":
            s.seam(0, 0.24, 0, 1, 0.9)
    if where == "arm":
        quilt(s, 7, 0.0, 0.84)
        s.fill(s.area(-1.2, 1.2, 0.85, 1.2), DARK * 0.9)
        s.seam(-1, 0.85, 1, 0.85, 1.4, color=ORANGE)
    if where == "leg":
        quilt(s, 5, 0.0, 0.6, 0.26)
        s.fill(s.area(-1.2, 1.2, 0.6, 1.2), ORANGE)
        s.fill(s.area(-1.2, 1.2, 0.93, 1.2), DARK * 0.7)
    s.shade(0.1, 0.16)


SUITS = {1: (coat, CLOTH, BROWN), 2: (storm, SLATE, SLATE * 0.92), 3: (polar, WHITE, SLATE)}


def sheet(tier, trousers):
    paint, top, low = SUITS[tier]
    big = np.zeros((SIZE[1] * K, SIZE[0] * K, 4))
    for where, sides in (("torso", TORSO), ("leg" if trousers else "arm", RIGHT), ("leg" if trousers else "arm", LEFT)):
        color = low if where == "leg" else top
        for tone, (x, y, w, h) in sides.items():
            s = Side(w, h, color)
            if tone in ("up", "down"):  # top of the shoulder, palm, sole
                s.c[:] = ORANGE if tier == 3 and where == "torso" and tone == "up" else color
                if tone == "down":
                    s.c[:] = color if where == "torso" else DARK * 0.5 if where == "leg" else LEATHER * 0.9 if tier == 1 else DARK * 0.8
                weave(s, 0.03)
            else:
                paint(s, where, tone)
            big[y * K : (y + h) * K, x * K : (x + w) * K, :3] = np.clip(s.c, 0, 1)
            big[y * K : (y + h) * K, x * K : (x + w) * K, 3] = 1
    small = big.reshape(SIZE[1], K, SIZE[0], K, 4).mean(axis=(1, 3))
    return Image.fromarray((small * 255).round().astype(np.uint8), "RGBA")


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    look = Image.new("RGB", (SIZE[0] * 3, SIZE[1] * 2), (60, 70, 84))
    for tier in SUITS:
        for row, kind in enumerate(("shirt", "pants")):
            picture = sheet(tier, kind == "pants")
            picture.save(folder / f"suit_{tier}_{kind}.png")
            look.paste(picture, ((tier - 1) * SIZE[0], row * SIZE[1]), picture)
    look.save(folder / "sheet.png")
