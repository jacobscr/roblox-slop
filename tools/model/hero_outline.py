"""Lays the black outline of a finished hero piece over the one of its drawing: same angle, same scale.

  python tools/model/hero_outline.py SKIN.json[,GLOW.json] DRAWING.png OUT.png --studs PIXELS_PER_STUD  x0,y0,x1,y1:yaw:pitch[:eye] [...]

Each box is a black silhouette on the drawing. Grey = both, orange = only the drawing, blue = only the model. Prints the shared share (1 = the same).
Template axes: y up, looks along +z, yaw turns the camera to the +x side. The model is read in Roblox axes (front -Z).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def outline(points, faces, yaw, pitch, scale, eye=0.0):
    a, b = math.radians(yaw), math.radians(pitch)
    back = np.array((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)))
    right = np.array((math.cos(a), 0, -math.sin(a)))
    q = (points - (points.min(0) + points.max(0)) / 2) @ np.stack([right, np.cross(back, right), back]).T
    if eye:
        q[:, :2] *= (eye / (eye - q[:, 2]))[:, None]
    flat = np.stack([q[:, 0], -q[:, 1]], 1) * scale
    flat -= flat.min(0) - 2
    image = Image.new("L", tuple(int(n) + 3 for n in flat.max(0)))
    pen = ImageDraw.Draw(image)
    for f in faces:
        pen.polygon([tuple(flat[i]) for i in f], fill=255)
    return np.asarray(image) > 127


def main():
    words = sys.argv[1:]
    studs = float(words.pop(words.index("--studs") + 1))
    words.remove("--studs")
    big = 4
    v, f, n = [], [], 0
    for path in words[0].split(","):
        data = json.loads(Path(path).read_text())
        v.append(np.array(data["v"], float) * (-1, 1, -1))
        f.append(np.array(data["f"])[:, :3] + n)
        n += len(v[-1])
    v, f = np.concatenate(v), np.concatenate(f)
    drawing, cells = Image.open(words[1]).convert("L"), []
    for word in words[3:]:
        box, yaw, pitch, *eye = word.split(":")
        x0, y0, x1, y1 = map(int, box.split(","))
        cut = drawing.crop((x0, y0, x1, y1)).resize(((x1 - x0) * big, (y1 - y0) * big), 3)
        theirs = np.asarray(cut) < 70
        ys, xs = np.where(theirs)
        theirs = theirs[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
        ours = outline(v, f, float(yaw), float(pitch), studs * big, float(eye[0]) if eye else 0)
        h, w = max(theirs.shape[0], ours.shape[0]) + 60, max(theirs.shape[1], ours.shape[1]) + 60
        best = None
        for dx in range(-40, 41, 4):  # same floor, slide sideways to the best fit
            layers = []
            for shape, off in ((theirs, 0), (ours, dx)):
                plane = np.zeros((h, w + 80), bool)
                left = (w + 80 - shape.shape[1]) // 2 + off
                plane[h - 30 - shape.shape[0] : h - 30, left : left + shape.shape[1]] = shape
                layers.append(plane)
            share = (layers[0] & layers[1]).sum() / (layers[0] | layers[1]).sum()
            if best is None or share > best[0]:
                best = share, *layers
        share, a, b = best
        cell = np.full((*a.shape, 3), 236, np.uint8)
        cell[a & b] = (88, 92, 96)
        cell[a & ~b] = (226, 120, 40)
        cell[b & ~a] = (40, 120, 210)
        print(f"yaw {yaw}: {share:.3f} shared")
        cells.append(Image.fromarray(cell))
    tall = max(c.height for c in cells)
    sheet, x = Image.new("RGB", (sum(c.width for c in cells), tall), (236, 236, 236)), 0
    for c in cells:
        sheet.paste(c, (x, tall - c.height))
        x += c.width
    sheet.save(words[2])


main()
