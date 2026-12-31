"""Paints the menu icons of Star Pals: python tools/paint/icons.py OUTDIR [--silhouettes] [--only name,name [--sheet]]

Every icon is a function below that places rounded shapes on a 256 x 256 drawing board. The kit does the rest:
  * An outline is the same shape grown by INK on all sides (exact, so it is even everywhere).
  * Every icon is measured first, then scaled and moved so that it fills its share of the canvas. The outline
    is not scaled with it, so all icons share one line width.
  * Shading is the shape minus a shifted copy of itself: light from the top left, shade at the bottom right.
Needs only numpy and Pillow. Writes NAME.png (256 x 256, transparent) and sheet.png.
"""

import argparse
import math
import os
import time

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SIZE = 256
OVER = 8  # drawn this many times larger
INK = 14.0  # outline width in icon pixels, 5.5 % of the icon
INK_RGB = (0x16, 0x0F, 0x2B)


def rgb(text):
    return tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))


# base, shade, light
PINK = (rgb("FF6FAE"), rgb("D83E90"), rgb("FFABD2"))
RED = (rgb("FF5C70"), rgb("CF2F62"), rgb("FF9FA8"))
ORANGE = (rgb("FF9540"), rgb("E8602C"), rgb("FFC184"))
GOLD = (rgb("FFD65A"), rgb("F59E2C"), rgb("FFF1AE"))
GREEN = (rgb("62DF78"), rgb("27A968"), rgb("B9F7A4"))
CYAN = (rgb("4FD2F7"), rgb("2494DD"), rgb("ABF1FF"))
BLUE = (rgb("5B9DFF"), rgb("3567DC"), rgb("A6CDFF"))
PURPLE = (rgb("A274FF"), rgb("7044DF"), rgb("CFB2FF"))
LILAC = (rgb("D6BEFF"), rgb("A583EC"), rgb("F1E6FF"))
STEEL = (rgb("C3BFEE"), rgb("8F87D2"), rgb("ECEAFF"))
CREAM = (rgb("F7F3FF"), rgb("C6BCEF"), rgb("FFFFFF"))
DOUGH = (rgb("E39A55"), rgb("B5643A"), rgb("FBC98A"))
HOLLOW = (rgb("514A8C"), rgb("3A3370"), rgb("6F67B0"))
WHITE = (255, 255, 255)


# Shapes -------------------------------------------------------------------
# A shape is a list of (points, radius, closed): the polygon or line, grown by the radius.


def poly(points, r=0.0):
    return [(np.array(points, float), float(r), True)]


def line(points, r):
    return [(np.array(points, float), float(r), False)]


def circle(x, y, r):
    return [(np.array([[x, y]], float), float(r), True)]


def ellipse(x, y, rx, ry, rot=0.0, steps=72):
    a = np.linspace(0, 2 * math.pi, steps, endpoint=False)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    px, py = rx * np.cos(a), ry * np.sin(a)
    return poly(np.stack([x + px * c - py * s, y + px * s + py * c], 1))


def rrect(x0, y0, x1, y1, r):
    return poly([(x0 + r, y0 + r), (x1 - r, y0 + r), (x1 - r, y1 - r), (x0 + r, y1 - r)], r)


def arc(x, y, r, a0, a1, steps=40):
    a = np.radians(np.linspace(a0, a1, steps))
    return np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)


def smooth(points, closed=True, steps=14):
    """Catmull-Rom curve through the points."""
    p = np.array(points, float)
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = (p[(i + k) % n] for k in (-1, 0, 1, 2))
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n - 1)]
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def star(x, y, outer, inner, r, rot=0.0, n=5):
    """Fat star; `outer` already includes the rounding radius."""
    points = []
    for i in range(2 * n):
        a = math.radians(rot - 90 + 180 / n * i)
        d = (outer - r) if i % 2 == 0 else (inner - r * 0.6)
        points.append((x + d * math.cos(a), y + d * math.sin(a)))
    return poly(points, r)


def spark(x, y, size, r, power=0.62):
    """Four-pointed sparkle with curved sides."""
    a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    d = size - r
    e = 2 / power
    return poly(np.stack([x + d * np.sign(c) * np.abs(c) ** e, y + d * np.sign(s) * np.abs(s) ** e], 1), r)


def crescent(x, y, R, bx, by, B, r):
    """Circle (x, y, R) minus circle (bx, by, B) with horns rounded by r."""
    R, B = R - r, B + r
    d = math.hypot(bx - x, by - y)
    base = math.degrees(math.atan2(by - y, bx - x))
    at_a = math.degrees(math.acos((d * d + R * R - B * B) / (2 * d * R)))
    at_b = math.degrees(math.acos((d * d + B * B - R * R) / (2 * d * B)))
    outer = arc(x, y, R, base + at_a, base + 360 - at_a, 90)
    inner = arc(bx, by, B, base + 180 + at_b, base + 180 - at_b, 60)
    return poly(np.concatenate([outer, inner]), r)


# Drawing board ------------------------------------------------------------


class Board:
    def __init__(self, scale=1.0, shift=(0.0, 0.0), measure=False):
        self.scale, self.shift, self.measure = scale, shift, measure
        self.low, self.high = np.full(2, 1e9), np.full(2, -1e9)
        self.stack = [np.array([[1, 0, 0], [0, 1, 0]], float)]
        self.px = SIZE * OVER
        self.last = None
        if not measure:
            self.image = Image.new("RGBA", (self.px, self.px), INK_RGB + (0,))

    # with b.turn(20): ... rotates (and shrinks) everything drawn inside
    def turn(self, angle, x=128, y=128, zoom=1.0, dx=0.0, dy=0.0):
        board = self

        class Turn:
            def __enter__(self):
                c, s = zoom * math.cos(math.radians(angle)), zoom * math.sin(math.radians(angle))
                m = np.array([[c, -s, x + dx - c * x + s * y], [s, c, y + dy - s * x - c * y]])
                top = board.stack[-1]
                full = top[:, :2] @ m
                full[:, 2] += top[:, 2]
                board.stack.append(full)

            def __exit__(self, *_):
                board.stack.pop()

        return Turn()

    def _place(self, shape):
        m = self.stack[-1]
        k = math.sqrt(abs(np.linalg.det(m[:, :2])))
        return [(p @ m[:, :2].T + m[:, 2], r * k, closed) for p, r, closed in shape]

    def _mask(self, shape, grow=0.0):
        mask = Image.new("L", (self.px, self.px), 0)
        draw = ImageDraw.Draw(mask)
        k = self.scale * OVER
        for p, r, closed in self._place(shape):
            q = (p * self.scale + self.shift) * OVER
            rad = r * k + grow * OVER
            if rad < 0:
                continue
            if closed and len(q) > 2:
                draw.polygon([tuple(v) for v in q], fill=255)
            if rad < 0.5:
                continue
            for v in q:
                draw.ellipse((v[0] - rad, v[1] - rad, v[0] + rad, v[1] + rad), fill=255)
            ends = np.roll(q, -1, 0) if closed else q[1:]
            for a, b in zip(q, ends):
                d = b - a
                n = math.hypot(*d)
                if n > 1e-6:
                    o = np.array([-d[1], d[0]]) / n * rad
                    draw.polygon([tuple(a + o), tuple(b + o), tuple(b - o), tuple(a - o)], fill=255)
        return mask

    def _shifted(self, mask, dx, dy):
        out = Image.new("L", mask.size, 0)
        out.paste(mask, (round(dx * self.scale * OVER), round(dy * self.scale * OVER)))
        return out

    def _blend(self, colour, mask, alpha=1.0):
        if alpha < 1:
            mask = mask.point(lambda v: int(v * alpha))
        self.image.paste(colour + (255,), (0, 0), mask)

    def _soft(self, mask, clip, blur):
        if blur:
            mask = mask.filter(ImageFilter.GaussianBlur(blur * OVER))
        return ImageChops.multiply(mask, clip)

    def part(self, shape, colour, hole=None, shade=13, rim=5, ink=True, blend=None):
        """An outlined, shaded piece. `hole` is cut out. `blend` = (colour, y0, y1) adds a vertical fade."""
        if self.measure:
            for p, r, _ in self._place(shape):
                self.low = np.minimum(self.low, p.min(0) - r)
                self.high = np.maximum(self.high, p.max(0) + r)
            return
        mask = self._mask(shape)
        outline = self._mask(shape, INK) if ink else None
        if hole:
            mask = ImageChops.subtract(mask, self._mask(hole))
            if ink:
                outline = ImageChops.subtract(outline, self._mask(hole, -INK))
        if ink:
            self._blend(INK_RGB, outline)
        base, dark, light = colour
        self._blend(base, mask)
        if blend:
            self._fade(mask, *blend)
        if shade:
            deep = ImageChops.subtract(mask, self._shifted(mask, -shade * 0.7, -shade))
            self._blend(dark, self._soft(deep, mask, 1.0), 0.95 if not blend else 0.45)
        if rim:
            lit = ImageChops.subtract(mask, self._shifted(mask, rim * 0.8, rim))
            self._blend(light, self._soft(lit, mask, 0.8), 0.95 if not blend else 0.7)
        self.last = mask

    def _fade(self, mask, colour, y0, y1):
        k = self.scale * OVER
        y = (np.arange(self.px) - self.shift[1] * OVER) / k
        t = np.clip((y - y0) / (y1 - y0), 0, 1)
        ramp = np.repeat((t * t * (3 - 2 * t) * 255).astype(np.uint8)[:, None], self.px, 1)
        self._blend(colour, ImageChops.multiply(Image.fromarray(ramp), mask))

    def fill(self, shape, colour, alpha=1.0, blur=0.0, clip=True):
        """Paint without an outline, inside the last part."""
        if self.measure:
            return
        mask = self._mask(shape)
        if clip and self.last is not None:
            mask = self._soft(mask, self.last, blur)
        self._blend(colour, mask, alpha)

    def gloss(self, x, y, length, r, angle=-45):
        """The one white highlight."""
        a = math.radians(angle)
        dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
        self.fill(line([(x - dx, y - dy), (x + dx, y + dy)], r), WHITE, 0.92)

    def finish(self):
        a = np.asarray(self.image, np.float32) / 255
        a[..., :3] *= a[..., 3:]
        n = SIZE
        a = a.reshape(n, OVER, n, OVER, 4).mean((1, 3))
        alpha = a[..., 3:]
        colour = np.where(alpha > 0, a[..., :3] / np.maximum(alpha, 1e-6), np.array(INK_RGB) / 255)
        return Image.fromarray((np.concatenate([colour, alpha], 2) * 255 + 0.5).astype(np.uint8), "RGBA")


def face(b, x, y, size=1.0, gap=22, mouth=True, cheeks=True, asleep=False):
    """The face of the aliens: big dark eyes with a glint, blush, a small smile."""
    s = size
    for side in (-1, 1):
        ex = x + side * gap * s
        if cheeks:
            b.fill(ellipse(ex + side * 11 * s, y + 17 * s, 9 * s, 5.5 * s), rgb("FF7FB4"), 0.9)
        if asleep:
            b.fill(line(arc(ex, y - 5 * s, 10 * s, 20, 160, 12), 3.6 * s), INK_RGB)
        else:
            b.fill(ellipse(ex, y, 10 * s, 13.5 * s), INK_RGB)
            b.fill(circle(ex - 3 * s, y - 5 * s, 4.4 * s), WHITE)
    if mouth:
        b.fill(line(arc(x, y + 9 * s, 7 * s, 25, 155, 12), 3 * s), INK_RGB)


# Icons --------------------------------------------------------------------
# name -> (function, share of the canvas, nudge right, nudge down)

ICONS = {}


def icon(name, fill=0.88, dx=0.0, dy=0.0):
    def add(fn):
        ICONS[name] = (fn, fill, dx, dy)
        return fn

    return add


@icon("book", 0.89)
def book(b):
    with b.turn(-7):
        b.part(line([(98, 40), (88, 0)], 7) + circle(87, -4, 15) + line([(154, 40), (164, 0)], 7) + circle(165, -4, 15), GREEN, shade=5, rim=3)
        b.part(rrect(28, 140, 224, 254, 20), (PURPLE[1], rgb("5230B4"), PURPLE[0]), shade=0, rim=0)
        b.fill(rrect(28, 140, 240, 239, 16), INK_RGB)
        b.fill(rrect(52, 140, 250, 225, 9), CREAM[0])
        b.fill(rrect(60, 217, 250, 225, 0), CREAM[1])
        b.part(poly([(160, 180), (190, 180), (190, 262), (175, 247), (160, 262)], 3), PINK, shade=0, rim=0)
        b.part(rrect(28, 28, 224, 176, 20), PURPLE)
        b.fill(rrect(10, 0, 52, 230, 0), PURPLE[1], 0.75)
        b.gloss(76, 50, 12, 5)
        b.part(ellipse(138, 104, 58, 46), GREEN, shade=10)
        face(b, 138, 100, 1.35, gap=20)


@icon("backpack", 0.89, dy=-4)
def backpack(b):
    b.part(line(arc(128, 52, 28, 180, 360), 9), RED, shade=5, rim=3)
    b.part(rrect(8, 142, 90, 222, 20), RED)
    b.part(rrect(166, 142, 248, 222, 20), RED)
    b.part(rrect(48, 52, 208, 242, 42), ORANGE)
    b.part(rrect(84, 168, 172, 212, 14), ORANGE, shade=8)
    b.part(rrect(48, 52, 208, 134, 40), RED, shade=11)
    b.gloss(80, 80, 20, 6)
    b.part(rrect(113, 114, 143, 162, 9), CREAM, shade=7, rim=0)


@icon("tasks", 0.89)
def tasks(b):
    b.part(rrect(38, 40, 218, 244, 22), BLUE)
    b.fill(rrect(58, 60, 198, 226, 12), CREAM[1])
    b.fill(rrect(58, 60, 198, 220, 12), CREAM[0])
    for y in (126, 184):
        b.fill(line([(78, y), (93, y + 15), (121, y - 17)], 9), rgb("1FAE62"))
        b.fill(line([(150, y), (176, y)], 8.5), rgb("A79CDE"))
    b.part(circle(128, 24, 20) + rrect(84, 30, 172, 70, 14), STEEL, shade=9)
    b.fill(circle(128, 27, 8), INK_RGB)


@icon("settings", 0.89)
def settings(b):
    teeth = []
    for i in range(6):
        a = math.radians(60 * i + 15)
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        c = np.array([128, 128])
        teeth += poly([c + u * 50 - v * 26, c + u * 101 - v * 16, c + u * 101 + v * 16, c + u * 50 + v * 26], 6)
    b.part(circle(128, 128, 74) + teeth, STEEL, hole=circle(128, 128, 36))
    b.gloss(84, 88, 22, 6)


@icon("gift", 0.88)
def gift(b):
    b.part(rrect(46, 118, 210, 240, 16), PINK)
    b.fill(rrect(108, 100, 148, 250, 0), GOLD[0])
    b.fill(rrect(137, 100, 148, 250, 0), GOLD[1])
    b.part(rrect(30, 90, 226, 140, 14), PINK, shade=10)
    b.fill(rrect(108, 60, 148, 170, 0), GOLD[0])
    b.fill(rrect(137, 60, 148, 170, 0), GOLD[1])
    b.gloss(56, 108, 16, 5, 0)
    for side in (-1, 1):
        loop = smooth([(128, 78), (128 + side * 26, 38), (128 + side * 62, 26), (128 + side * 76, 50), (128 + side * 58, 76)])
        b.part(poly(loop, 4), GOLD, shade=9)
        b.fill(ellipse(128 + side * 48, 55, 15, 9, -side * 25), rgb("C96F1C"))
    b.part(rrect(108, 48, 148, 88, 14), GOLD, shade=8)


@icon("starmap", 0.9)
def starmap(b):
    xs = (24, 93, 163, 232)
    top, low = (58, 34, 58, 34), (222, 198, 222, 198)
    shape = list(zip(xs, top)) + list(zip(xs[::-1], low[::-1]))
    b.part(poly(shape, 8), CYAN)
    b.fill(poly([(93, 0), (163, 0), (163, 256), (93, 256)]), rgb("2FA9E8"))
    b.fill(line([(93, 0), (93, 256)], 3), CYAN[1])
    b.fill(line([(163, 0), (163, 256)], 3), CYAN[1])
    b.fill(circle(56, 170, 16), WHITE)
    b.fill(circle(56, 170, 9), PINK[1])
    for x, y in ((86, 184), (113, 179), (133, 160)):
        b.fill(circle(x, y, 8.5), WHITE)
    b.gloss(46, 74, 18, 5, -20)
    b.part(star(176, 90, 46, 27, 7, 8), GOLD, shade=8, rim=4)


@icon("rocket", 0.9)
def rocket(b):
    with b.turn(40):
        b.part(poly(smooth([(128, 262), (100, 226), (104, 190), (152, 190), (156, 226)]), 4), ORANGE, shade=8)
        b.fill(ellipse(128, 206, 13, 26), rgb("FFE9CF"))
        for side in (-1, 1):
            b.part(poly([(128 + side * 34, 122), (128 + side * 74, 172), (128 + side * 70, 208), (128 + side * 34, 188)], 8), RED, shade=10)
        hull = poly(smooth([(128, 8), (164, 48), (178, 104), (170, 160), (152, 194), (104, 194), (86, 160), (78, 104), (92, 48)]))
        b.part(hull, CREAM, shade=15)
        b.fill(poly([(60, -10), (200, -10), (200, 58), (60, 58)]), RED[0])
        b.fill(poly([(142, -10), (200, -10), (200, 58), (152, 58)]), RED[1])
        b.fill(line([(40, 62), (220, 62)], INK / 2), INK_RGB)
        hull_mask = b.last
        b.part(circle(128, 116, 24), CYAN, shade=9)
        b.gloss(120, 108, 6, 4.5, -45)
        b.last = hull_mask


@icon("stardust", 0.9)
def stardust(b):
    b.part(spark(214, 44, 38, 5, 0.66), GOLD, shade=6, rim=3)
    b.part(spark(34, 220, 32, 5, 0.66), GOLD, shade=5, rim=3)
    b.part(spark(120, 134, 116, 7, 0.62), GOLD, shade=13, rim=6)
    b.fill(spark(114, 128, 46, 5, 0.64), WHITE, 0.9, 1.5)


@icon("chances", 0.89)
def chances(b):
    h, w = 54, 94
    c = np.array([128.0, 128.0])
    down, right, left = np.array([0, 108.0]), np.array([w, -h], float), np.array([-w, -h], float)
    corners = (left + right, right, right + down, down, left + down, left)
    b.part(poly([c + p * 0.88 for p in corners], 13), CREAM, shade=0, rim=0)
    b.fill(poly([c, c + left * 1.5, c + left * 1.5 + down * 1.6, c + down * 1.6]), STEEL[0])
    b.fill(poly([c, c + right * 1.5, c + right * 1.5 + down * 1.6, c + down * 1.6]), rgb("9A8FDD"))
    for end in (left, right, down):
        b.fill(line([c, c + end * 1.2], 3.5), WHITE, 0.9)

    def pip(axis_a, axis_b, u, v, r, colour):
        a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        spot = c + axis_a * u + axis_b * v
        b.fill(poly(spot + np.outer(np.cos(a) * r, axis_a) + np.outer(np.sin(a) * r, axis_b)), colour)

    pip(left, right, 0.5, 0.5, 0.21, RED[0])
    for u, v in ((0.27, 0.27), (0.72, 0.72)):
        pip(left, down, u, v, 0.15, INK_RGB)
    for u, v in ((0.23, 0.75), (0.5, 0.5), (0.77, 0.25)):
        pip(right, down, u, v, 0.14, INK_RGB)


@icon("treat", 0.9)
def treat(b):
    with b.turn(-32):
        for side in (-1, 1):
            fan = [(56, 0), (98, -54), (110, -26), (121, 0), (110, 26), (98, 54)]
            b.part(poly([(128 + side * x, 128 + y) for x, y in fan], 9), CYAN, shade=10)
            b.fill(line([(128 + side * 82, 128), (128 + side * 104, 128)], 4), CYAN[1])
        b.part(circle(128, 128, 67), PINK, shade=0, rim=0)
        for x in (-62, -8, 46):
            curve = [(x - 12, -74), (x + 14, 0), (x - 12, 74), (x + 14, 78), (x + 42, 0), (x + 14, -78)]
            b.fill(poly(smooth([(128 + u, 128 + v) for u, v in curve])), CREAM[0])
    b.fill(crescent(128, 128, 69, 117, 113, 70, 1), PINK[1], 0.5)
    b.gloss(104, 92, 16, 6.5)


@icon("speedy_snack", 0.9)
def speedy_snack(b):
    half = [(84, 192), (112, 146), (138, 96), (162, 56), (202, 54), (232, 98), (226, 156), (186, 202), (128, 218)]
    strand = smooth(half + [(256 - x, y) for x, y in half[-2::-1]], closed=False)
    b.part(line(strand, 17), DOUGH, shade=9, rim=5)
    for x, y, a in ((46, 78, 50), (38, 140, -80), (88, 206, 20), (150, 214, -20), (212, 168, -50), (206, 62, 40), (128, 116, 90)):
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 4
        b.fill(line([(x, y) - d, (x, y) + d], 5), WHITE)


@icon("star_candy", 0.9, dx=5, dy=3)
def star_candy(b):
    with b.turn(16):
        b.part(rrect(116, 150, 140, 250, 11), CREAM, shade=6, rim=0)
        b.part(star(128, 98, 106, 66, 18), PINK, shade=13)
        b.fill(star(126, 99, 63, 39, 9), CREAM[0])
        b.fill(star(126, 99, 40, 24, 6), PINK[0])
        b.gloss(118, 21, 12, 5, -72)


@icon("moon_cake", 0.9, dy=-5)
def moon_cake(b):
    b.part(poly([(62, 170), (194, 170), (178, 232), (78, 232)], 10), PURPLE)
    for x0, x1 in ((92, 99), (128, 128), (164, 157)):
        b.fill(line([(x0, 150), (x1, 250)], 6.5), PURPLE[2], 0.8)
    b.part(crescent(124, 50, 54, 146, 30, 42, 7), GOLD, shade=8, rim=4)
    b.part(ellipse(128, 154, 96, 28) + ellipse(128, 126, 68, 27), LILAC)
    b.gloss(90, 124, 16, 6)


@icon("day", 0.9)
def day(b):
    rays = []
    for i in range(8):
        a = math.radians(45 * i)
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        c = np.array([128, 128])
        rays += poly([c + u * 64 - v * 22, c + u * 112, c + u * 64 + v * 22], 7)
    b.part(circle(128, 128, 60) + rays, (ORANGE[1], rgb("CF4526"), ORANGE[0]), shade=8)
    b.part(circle(128, 128, 58), (rgb("FFA94A"), ORANGE[0], rgb("FFD9A0")), shade=14)
    b.gloss(100, 100, 18, 6.5)


@icon("night", 0.88, dx=3)
def night(b):
    b.part(crescent(118, 134, 104, 162, 104, 78, 12), (rgb("B9C6FF"), rgb("7F86E8"), rgb("EEF2FF")), shade=14, rim=7)
    b.part(spark(180, 84, 38, 7), CREAM, shade=6, rim=0)
    b.last = None


@icon("bubble_rain", 0.9)
def bubble_rain(b):
    b.part(circle(72, 60, 38) + circle(130, 40, 50) + circle(188, 62, 36) + poly([(72, 60), (188, 60), (188, 98), (72, 98)]), LILAC)
    b.gloss(98, 22, 18, 6)
    for x, y, r in ((50, 194, 31), (128, 157, 24), (202, 202, 34)):
        b.part(circle(x, y, r), (rgb("8FEBFF"), CYAN[0], WHITE), shade=0, rim=0)
        b.fill(crescent(x, y, r, x - 6, y - 7, r * 0.96, 1), rgb("FF86C2"))
        b.fill(circle(x - r * 0.3, y - r * 0.32, r * 0.3), WHITE)


@icon("aurora", 0.9)
def aurora(b):
    hem = smooth([(24, 176), (48, 208), (82, 212), (114, 184), (146, 164), (178, 182), (206, 212), (232, 206)], closed=False)
    top = smooth([(232, 84), (212, 30), (190, 72), (164, 44), (142, 66), (112, 10), (86, 70), (62, 38), (42, 78), (24, 72)], closed=False)
    b.part(poly(np.concatenate([hem, top]), 8), PURPLE, shade=0, blend=(GREEN[0], 80, 172))
    folds = ((86, 122), (184, 208))
    for x0, x1 in folds:  # the curtain turns away from the light here
        b.fill(poly([(x0, -20), (x1, -20), (x1, 240), (x0, 240)]), rgb("4A2FC0"), 0.42, 2)
    for x, y0, y1 in ((56, 66, 160), (150, 76, 130), (222, 90, 160)):
        b.fill(line([(x, y0), (x, y1)], 5), WHITE, 0.5, 1)
    b.fill(line(hem - (0, 5), 8), GREEN[2], 1, 1)


@icon("lock", 0.88, dy=-3)
def lock(b):
    arch = np.concatenate([[(80, 130)], arc(128, 74, 48, 180, 360), [(176, 130)]])
    b.part(line(arch, 14), STEEL, shade=8)
    b.part(rrect(38, 114, 218, 240, 32), PURPLE)
    b.fill(circle(128, 162, 19), INK_RGB)
    b.fill(line([(128, 170), (128, 200)], 9), INK_RGB)
    b.gloss(68, 138, 18, 6)


@icon("buddy", 0.9)
def buddy(b):
    for x, tilt in ((160, -12), (226, 12)):
        b.part(ellipse(x, 80, 21, 34, tilt), PINK, shade=6, rim=3)
        b.fill(ellipse(x, 86, 9, 20, tilt), PINK[2])
    b.part(ellipse(192, 146, 66, 62), PINK)
    face(b, 207, 142, 1.2, gap=19)
    b.part(line([(50, 110), (36, 42)], 7) + circle(35, 38, 16) + line([(92, 110), (104, 40)], 7) + circle(105, 36, 16), GREEN, shade=5, rim=3)
    b.part(ellipse(72, 160, 70, 66), GREEN)
    face(b, 72, 156, 1.4)


@icon("beamer", 0.9)
def beamer(b):
    with b.turn(40):
        b.part(poly([(90, 60), (166, 60), (204, -8), (52, -8)], 10), (rgb("C9F8FF"), CYAN[2], WHITE), shade=9)
        b.fill(line([(92, 4), (100, 24)], 6), WHITE)
        b.part(rrect(96, 140, 160, 252, 20), PURPLE)
        b.fill(line([(128, 194), (128, 210)], 10.5), PINK[0])
        b.part(poly([(82, 90), (174, 90), (158, 148), (98, 148)], 10), CYAN)
        b.part(rrect(64, 72, 192, 102, 13), CREAM, shade=8)


@icon("scanner", 0.89)
def scanner(b):
    b.part(poly([(104, 160), (136, 160), (164, 236), (72, 236)], 8), PURPLE)
    with b.turn(38, 128, 110):
        b.part(line([(128, 110), (128, 44)], 6), STEEL, shade=0, rim=0)
        bowl = np.concatenate([arc(128, 100, 84, 0, 180, 60)])
        b.part(poly(bowl, 8), CREAM, shade=16)
        b.part(ellipse(128, 100, 88, 24), (CYAN[1], rgb("1C6FBE"), CYAN[0]), shade=8, rim=0)
        b.part(line([(128, 100), (128, 44)], 5), STEEL, shade=0, rim=0)
        b.part(circle(128, 40, 16), PINK, shade=7)


@icon("medal_star", 0.9)
def medal_star(b):
    b.part(star(128, 128, 120, 74, 20), GOLD, shade=16, rim=8)
    b.gloss(98, 98, 20, 7)


@icon("medal_star_empty", 0.9)
def medal_star_empty(b):
    b.part(star(128, 128, 120, 74, 20), (HOLLOW[0], HOLLOW[2], HOLLOW[1]), shade=7, rim=13)


# Hints, settings, rarity and kiosk ----------------------------------------


@icon("tap", 0.9)
def tap(b):
    with b.turn(-24):
        b.part(line(arc(112, 50, 54, 192, 348), 8), CYAN, shade=0, rim=3)
        hand = line([(112, 52), (112, 170)], 21) + line([(150, 128), (150, 170)], 20) + line([(186, 142), (186, 176)], 19)
        hand += line([(56, 152), (92, 200)], 18) + rrect(76, 130, 205, 240, 42)
        b.part(hand, CREAM)
        for x, y in ((131, 126), (168, 140)):
            b.fill(line([(x, y - 20), (x, y + 32)], 5), INK_RGB)
        b.gloss(105, 62, 16, 5, 90)


@icon("click", 0.9)
def click(b):
    with b.turn(10):
        b.part(line(smooth([(128, 60), (126, 26), (146, 4), (172, -2)], closed=False), 6), STEEL, shade=0, rim=0)
        b.part(rrect(58, 36, 198, 242, 68), CREAM, shade=15)
        b.fill(poly([(20, 0), (128, 0), (128, 124), (20, 124)]), GOLD[0])
        b.fill(poly([(128, 0), (230, 0), (230, 124), (128, 124)]), CREAM[0])
        b.fill(line([(20, 124), (236, 124)], 6), INK_RGB)
        b.fill(line([(128, 20), (128, 124)], 6), INK_RGB)
        body = b.last
        b.part(rrect(116, 66, 140, 106, 12), CYAN, shade=5, rim=0)
        b.last = body
        b.gloss(86, 76, 18, 6, -55)


@icon("left", 0.89)
def left(b):
    b.part(circle(128, 154, 104), (GOLD[1], rgb("D9782A"), GOLD[1]), shade=6, rim=0)
    b.part(circle(128, 120, 104), GOLD, shade=12, rim=7)
    b.fill(line([(80, 120), (180, 120)], 15) + line([(118, 76), (74, 120), (118, 164)], 15), INK_RGB)


@icon("auto", 0.91)
def auto(b):
    b.part(line([(112, 70), (112, 22)], 6), STEEL, shade=0, rim=0)
    b.part(circle(112, 14, 20), GOLD, shade=7, rim=4)
    for side in (-1, 1):
        b.part(rrect(112 + side * 106 - 22, 100, 112 + side * 106 + 22, 168, 20), GOLD, shade=7, rim=3)
    b.part(ellipse(112, 134, 98, 80), CREAM, shade=12)
    b.fill(rrect(32, 80, 192, 190, 50), rgb("2E2654"))
    for side in (-1, 1):
        b.fill(ellipse(112 + side * 36, 120, 14, 22), rgb("6FF3F0"))
        b.fill(ellipse(112 + side * 56, 152, 12, 8), rgb("FF7FA8"))
    b.fill(line(arc(112, 144, 17, 25, 155, 14), 5.5), rgb("6FF3F0"))
    b.part(circle(206, 210, 40), GREEN, shade=7, rim=0)
    b.fill(line(arc(206, 210, 20, 20, 290, 30), 6.5), WHITE)
    b.fill(poly([(208, 178), (208, 204), (228, 191)], 3), WHITE)


@icon("music", 0.89)
def music(b):
    note = ellipse(66, 204, 36, 28, -20) + ellipse(186, 180, 36, 28, -20)
    note += line([(92, 200), (92, 56)], 10) + line([(212, 176), (212, 32)], 10)
    note += poly([(92, 56), (212, 32), (212, 66), (92, 90)], 10)
    b.part(note, PINK, shade=11)
    b.gloss(56, 196, 14, 5.5, -25)


@icon("sounds", 0.9)
def sounds(b):
    b.part(line(arc(128, 128, 100, -42, 42), 11), GOLD, shade=5, rim=3)
    b.part(line(arc(128, 128, 56, -42, 42), 11), GOLD, shade=5, rim=3)
    b.part(rrect(14, 88, 90, 168, 16), PURPLE, shade=10)
    b.part(poly([(66, 92), (126, 42), (126, 214), (66, 164)], 12), CREAM, shade=13)
    b.gloss(106, 74, 18, 5.5, -42)


@icon("calm", 0.9)
def calm(b):
    sky, vein = (rgb("D3F3FF"), rgb("86CBF5"), WHITE), rgb("5AA6E2")
    with b.turn(30):
        b.part(line(smooth([(122, 190), (118, 226), (106, 262)], closed=False), 6), CREAM, shade=0, rim=0)
        right = smooth([(138, -8), (166, 0), (188, 34), (194, 74), (188, 108)], closed=False)
        low = smooth([(178, 146), (160, 184), (124, 214), (88, 196), (70, 158)], closed=False)
        up = smooth([(64, 118), (62, 88), (68, 64)], closed=False)
        tip = smooth([(76, 42), (102, 8), (138, -8)], closed=False)
        b.part(poly(np.concatenate([right, [(142, 142)], low, [(106, 152)], up, [(102, 88)], tip]), 6), sky, shade=13)
        b.fill(line(smooth([(146, 30), (134, 90), (126, 160), (118, 226)], closed=False), 5.5), vein)


@icon("alien", 0.9)
def alien(b):
    for side in (-1, 1):
        b.part(line([(128 + side * 40, 90), (128 + side * 58, 8)], 9) + circle(128 + side * 60, 2, 21), GREEN, shade=6, rim=4)
    b.part(poly(smooth([(128, 60), (196, 76), (230, 132), (204, 194), (128, 226), (52, 194), (26, 132), (60, 76)])), GREEN, shade=15)
    face(b, 128, 140, 2.15, gap=23)
    b.gloss(74, 92, 18, 6.5, -38)


@icon("clock", 0.9)
def clock(b):
    for side in (-1, 1):
        b.part(line([(128 + side * 56, 200), (128 + side * 76, 232)], 11), STEEL, shade=0, rim=0)
        b.part(ellipse(128 + side * 66, 42, 40, 28, side * 38), GOLD, shade=8, rim=4)
    b.part(circle(128, 136, 98), RED)
    b.fill(circle(128, 136, 72), CREAM[1])
    b.fill(circle(130, 139, 69), CREAM[0])
    b.fill(line([(128, 92), (128, 138), (160, 156)], 9.5), INK_RGB)


@icon("check", 0.9)
def check(b):
    b.part(line([(46, 138), (102, 194), (212, 66)], 30), GREEN, shade=14, rim=7)
    b.gloss(196, 68, 20, 6.5, -49)


@icon("hand", 0.9)
def hand(b):
    palm = line([(88, 156), (48, 74)], 19) + line([(112, 140), (98, 28)], 19) + line([(148, 140), (158, 28)], 19)
    palm += line([(170, 156), (212, 74)], 18) + line([(88, 204), (14, 160)], 19) + rrect(68, 124, 190, 244, 48)
    b.part(palm, CREAM)
    b.fill(ellipse(130, 190, 33, 26), PINK[2], 0.85)


@icon("leaf", 0.92)
def leaf(b):
    with b.turn(42):
        b.part(line([(128, 190), (128, 262)], 9), GREEN, shade=5, rim=0)
        blade = np.concatenate([smooth([(128, -8), (184, 48), (202, 118), (178, 180), (128, 212)], closed=False), smooth([(128, 212), (78, 180), (54, 118), (72, 48), (128, -8)], closed=False)])
        b.part(poly(blade, 5), GREEN, shade=16, rim=7)
        b.fill(line([(128, 58), (128, 230)], 7), rgb("127A4C"))
        for side in (-1, 1):
            b.fill(line([(128, 158), (128 + side * 36, 122)], 6), rgb("127A4C"))


@icon("drop", 0.92)
def drop(b):
    sides = np.concatenate([smooth([(128, 8), (160, 62), (196, 112), (210, 160)], closed=False), arc(128, 164, 82, 0, 180, 60), smooth([(46, 160), (60, 112), (96, 62), (128, 8)], closed=False)])
    b.part(poly(sides, 6), BLUE, shade=17, rim=7)
    b.gloss(86, 150, 34, 9, -68)


@icon("gem", 0.92)
def gem(b):
    b.part(poly([(74, 40), (182, 40), (232, 102), (128, 226), (24, 102)], 9), PURPLE, shade=0, rim=0)
    b.fill(poly([(0, 102), (74, 20), (100, 102)]), PURPLE[2])
    b.fill(poly([(74, 20), (182, 20), (164, 102), (92, 102)]), rgb("E6D6FF"))
    b.fill(poly([(182, 20), (256, 102), (164, 102)]), PURPLE[0])
    b.fill(poly([(0, 102), (92, 102), (128, 250)]), PURPLE[0])
    b.fill(poly([(92, 102), (164, 102), (128, 250)]), rgb("8A5BF2"))
    b.fill(poly([(164, 102), (256, 102), (128, 250)]), rgb("5E34C4"))
    b.gloss(74, 72, 22, 6, -50)


@icon("skull", 0.92)
def skull(b):
    b.part(ellipse(128, 110, 106, 92) + rrect(78, 150, 178, 230, 22), CREAM, shade=15)
    for side in (-1, 1):
        b.fill(ellipse(128 + side * 45, 118, 30, 34, side * 8), rgb("A3183C"))
        b.fill(ellipse(128 + side * 45, 124, 20, 23, side * 8), rgb("4A0A22"))
        b.fill(circle(128 + side * 45 - 9, 104, 9.5), WHITE)
        b.fill(line([(128 + side * 18, 208), (128 + side * 18, 260)], 5), INK_RGB)
    b.fill(poly([(128, 158), (139, 173), (117, 173)], 4), INK_RGB)


@icon("sell", 0.9)
def sell(b):
    with b.turn(-38):
        b.part(poly([(56, 128), (102, 72), (232, 72), (232, 184), (102, 184)], 18), ORANGE, shade=14)
        b.fill(circle(84, 128, 20), CREAM[0])
        b.fill(circle(84, 128, 12), INK_RGB)
        with b.turn(38, 174, 128):
            b.fill(spark(174, 128, 54, 6, 0.6), WHITE)


# Output -------------------------------------------------------------------


def paint(name):
    fn, share, dx, dy = ICONS[name]
    probe = Board(measure=True)
    fn(probe)
    span = probe.high - probe.low
    scale = (share * SIZE - 2 * INK) / span.max()
    shift = SIZE / 2 - (probe.low + probe.high) / 2 * scale + (dx, dy)
    board = Board(scale, shift)
    fn(board)
    return board.finish()


def contact_sheet(icons, path, grounds=("2D2852", "6E66B3", "3FA7E8", "25C773"), black=False):
    font = ImageFont.load_default(13)
    names, columns = list(icons), 6
    cell_w, cell_h = 128 + 48 + 26 + 20 + 50, 150
    rows = math.ceil(len(names) / columns)
    sheet = Image.new("RGB", (cell_w * columns, cell_h * rows * len(grounds)))
    draw = ImageDraw.Draw(sheet)
    for g, ground in enumerate(grounds):
        top = g * rows * cell_h
        draw.rectangle((0, top, sheet.width, top + rows * cell_h), fill=rgb(ground))
        for i, name in enumerate(names):
            x, y = i % columns * cell_w + 8, top + i // columns * cell_h + 4
            pic = icons[name]
            if black:
                pic = Image.merge("RGBA", [Image.new("L", pic.size, 0)] * 3 + [pic.getchannel("A")])
            for size, ox, oy in ((128, 0, 0), (48, 138, 10), (26, 196, 21), (20, 232, 24)):
                small = pic.convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
                sheet.paste(small, (x + ox, y + oy), small)
            draw.text((x + 138, y + 100), name, fill=(0, 0, 0) if black else WHITE, font=font)
    sheet.save(path)


def main():
    args = argparse.ArgumentParser(description="Paint the Star Pals menu icons.")
    args.add_argument("outdir")
    args.add_argument("--only", help="comma separated icon names, writes no sheet")
    args.add_argument("--sheet", action="store_true", help="write the sheet for --only as well")
    args.add_argument("--silhouettes", action="store_true", help="also write silhouettes.png")
    args = args.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    began = time.time()
    icons = {}
    for name in args.only.split(",") if args.only else ICONS:
        icons[name] = paint(name)
        icons[name].save(os.path.join(args.outdir, name + ".png"))
    if args.sheet or not args.only:
        contact_sheet(icons, os.path.join(args.outdir, "sheet.png"))
    if args.silhouettes:
        contact_sheet(icons, os.path.join(args.outdir, "silhouettes.png"), ("FFFFFF",), True)
    print(f"{len(icons)} icons in {time.time() - began:.1f} s -> {args.outdir}")


if __name__ == "__main__":
    main()
