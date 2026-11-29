"""Generate the Windows icon for the desktop build (run once, or after a redesign).

Draws a rounded blue tile with "TBO" in white and saves a multi-size .ico
plus a 128px PNG. Requires Pillow.
"""
import pathlib

from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "src-tauri" / "icons"
OUT.mkdir(parents=True, exist_ok=True)

ACCENT = (36, 87, 214, 255)
SIZE = 256


def font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("segoeuib.ttf", "arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.rounded_rectangle((8, 8, SIZE - 8, SIZE - 8), radius=52, fill=ACCENT)

text = "TBO"
f = font(96)
box = draw.textbbox((0, 0), text, font=f)
w, h = box[2] - box[0], box[3] - box[1]
draw.text(((SIZE - w) / 2 - box[0], (SIZE - h) / 2 - box[1] - 8), text, font=f, fill="white")

# small "archive" bar underneath
draw.rounded_rectangle((76, 186, SIZE - 76, 200), radius=7, fill=(255, 255, 255, 200))

img.save(OUT / "128x128.png")
img.save(OUT / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"wrote {OUT / 'icon.ico'} and 128x128.png")
