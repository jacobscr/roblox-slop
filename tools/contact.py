"""python tools/contact.py FOLDER OUT.jpg COLUMNS WIDTH   one sheet of all jpg/png in a folder, with their names"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

files = sorted(p for p in Path(sys.argv[1]).iterdir() if p.suffix in (".jpg", ".png"))
columns, width = int(sys.argv[3]), int(sys.argv[4])
pictures = [Image.open(p).convert("RGB") for p in files]
pictures = [p.resize((width, round(p.height * width / p.width))) for p in pictures]
height = max(p.height for p in pictures)
sheet = Image.new("RGB", (columns * width, -(-len(pictures) // columns) * height), "white")
for index, (path, picture) in enumerate(zip(files, pictures)):
    at = index % columns * width, index // columns * height
    sheet.paste(picture, at)
    ImageDraw.Draw(sheet).text((at[0] + 8, at[1] + 6), path.stem, fill=(255, 0, 90))
sheet.save(sys.argv[2])
