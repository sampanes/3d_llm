"""Overview pictures of makerworld/colors (after render_colors.py): all_colors.jpg and all_angles.jpg."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent / "makerworld" / "colors"
VIEWS = ("left", "right", "front", "back")


def sheet(items, cols, out, w):
    h, font = w * 3 // 4, ImageFont.load_default(w // 20)
    page = Image.new("RGB", (cols * w, -(-len(items) // cols) * h))
    draw = ImageDraw.Draw(page)
    for i, (path, text) in enumerate(items):
        x, y = i % cols * w, i // cols * h
        page.paste(Image.open(path).resize((w, h), Image.LANCZOS), (x, y))
        draw.text((x + w // 40, y + w // 50), text, font=font, fill="white")
    page.save(HERE / out, quality=90)


names = sorted(p.stem[:-5] for p in HERE.glob("*_left.jpg"))
label = {n: n.replace("_", " + ").replace("hotpink", "hot pink") for n in names}
sheet([(HERE / f"{n}_left.jpg", label[n]) for n in names], 4, "all_colors.jpg", 800)
sheet([(HERE / f"{n}_{v}.jpg", label[n] if v == "left" else "") for n in names for v in VIEWS], 4, "all_angles.jpg", 480)
