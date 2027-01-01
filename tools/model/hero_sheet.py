"""hero_sheet.py SHEET.json OUT.jpg: puts the pictures of one hero piece on one sheet.
SHEET.json: {"title": "...", "rows": [{"label": "...", "height": 420, "pictures": [["file", "caption", [x0, y0, x1, y1] or null], ...]}]}   boxes in shares of the picture (0..1)"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDE, GAP, BACK, INK = 2000, 14, (30, 34, 40), (236, 236, 230)


def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf" % ("b" if bold else ""), size)


def main():
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    rows = []
    for row in plan["rows"]:
        cells = []
        for name, caption, box in row["pictures"]:
            image = Image.open(name).convert("RGB")
            if box:
                w, h = image.size
                image = image.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
            cells.append((image, caption))
        shape = sum(i.width / i.height for i, _ in cells)  # all pictures of a row get the same height and fill the width
        tall = min(int((WIDE - GAP * (len(cells) + 1)) / shape), row.get("height", 9999))
        rows.append((row["label"], tall, [(i.resize((max(1, int(tall * i.width / i.height)), tall), Image.LANCZOS), c) for i, c in cells]))
    sheet = Image.new("RGB", (WIDE, 90 + sum(t + 62 for _, t, _ in rows) + GAP), BACK)
    pen = ImageDraw.Draw(sheet)
    pen.text((GAP, 18), plan["title"], INK, font(44, True))
    y = 90
    for label, tall, cells in rows:
        pen.text((GAP, y + 8), label, (240, 176, 90), font(28, True))
        y += 50
        x = (WIDE - sum(i.width + GAP for i, _ in cells) + GAP) // 2
        for image, caption in cells:
            sheet.paste(image, (x, y))
            if caption:
                w = pen.textlength(caption, font(22))
                pen.rectangle((x, y + tall - 34, x + w + 18, y + tall), BACK)
                pen.text((x + 9, y + tall - 33), caption, INK, font(22))
            x += image.width + GAP
        y += tall + 12
    sheet.save(sys.argv[2], quality=88)
    print(sheet.size)


main()
