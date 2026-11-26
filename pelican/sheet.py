"""Contact sheet of all PNGs in a results folder: sheet.py <dir> <out.png>"""
import sys, pathlib
from PIL import Image, ImageDraw
d = pathlib.Path(sys.argv[1]); names = [f"{l}-{i}" for l in ("off", "on", "deep") for i in (1, 2, 3)]
W, H = 400, 330
s = Image.new("RGB", (W * 3, (H + 24) * 3), "white"); dr = ImageDraw.Draw(s)
for k, n in enumerate(names):
    r, c = divmod(k, 3); x, y = c * W, r * (H + 24)
    dr.text((x + 8, y + 6), n, fill="black")
    p = d / f"{n}.png"
    if p.exists():
        im = Image.open(p).convert("RGB"); im.thumbnail((W - 10, H)); s.paste(im, (x + 5, y + 24))
    else:
        dr.text((x + 150, y + 160), "no SVG", fill="red")
    dr.rectangle([x, y, x + W - 1, y + H + 23], outline="#ccc")
s.save(sys.argv[2])
