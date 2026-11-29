"""Draw the site's favicon: site/icon.png.

Usage (from the tbos folder):  python -I site/tools/make_icon.py
A blue rounded square with a white leaf, matching the site's accent colour.
"""
import os, sys
import pymupdf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLUE = (0x24 / 255, 0x57 / 255, 0xD6 / 255)
WHITE = (1, 1, 1)


def draw(size):
    doc = pymupdf.open()
    page = doc.new_page(width=100, height=100)
    s = page.new_shape()
    s.draw_rect(pymupdf.Rect(4, 4, 96, 96), radius=0.22)
    s.finish(fill=BLUE, color=None)
    # leaf: two arcs meeting at the tips, plus a midrib
    a, b = pymupdf.Point(27, 75), pymupdf.Point(73, 25)
    s.draw_bezier(a, pymupdf.Point(22, 40), pymupdf.Point(45, 22), b)
    s.draw_bezier(b, pymupdf.Point(78, 60), pymupdf.Point(55, 78), a)
    s.finish(fill=WHITE, color=None, closePath=True)
    s.draw_line(pymupdf.Point(31, 71), pymupdf.Point(64, 36))
    s.finish(color=BLUE, width=4, lineCap=1)
    s.commit()
    pix = page.get_pixmap(matrix=pymupdf.Matrix(size / 100, size / 100), alpha=True, clip=page.rect)
    return pix.tobytes("png")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(os.path.join(ROOT, "site", "icon.png"), "wb") as f:
        f.write(draw(128))
    print("wrote site/icon.png")


if __name__ == "__main__":
    main()
