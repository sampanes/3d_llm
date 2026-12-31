"""Tile the combo renders into one labelled comparison sheet.

Usage: python sheet.py RENDER_DIR OUT.png [COLS]
"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
files = sorted(f for f in glob.glob(os.path.join(src, "*.png")) if os.path.abspath(f) != os.path.abspath(out))
ims = [Image.open(f).convert("RGB") for f in files]
w, h = ims[0].size
s = 0.5
tw, th, bar = int(w * s), int(h * s), 44
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * (th + bar)), "white")
try:
    font = ImageFont.truetype("arial.ttf", 28)
except OSError:
    font = ImageFont.load_default()
d = ImageDraw.Draw(sheet)
for k, (f, im) in enumerate(zip(files, ims)):
    x, y = (k % cols) * tw, (k // cols) * (th + bar)
    sheet.paste(im.resize((tw, th)), (x, y + bar))
    d.text((x + 12, y + 8), os.path.basename(f)[:-4].replace("_", " "), fill="black", font=font)
sheet.save(out)
print("[OK]", out)
