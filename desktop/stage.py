"""Assemble the static assets that get embedded into the desktop executable.

Copies the site (index.html + site/), the bundled PDF.js viewer, and every
theory PDF (exam / answer key / answer sheet) into desktop/dist. The large
`source/` folders are intentionally left out.

The staged index.html differs from the web version in two ways:
  * it sets window.TBO_DESKTOP = true before app.js runs, and
  * it drops the Google Fonts links (the app is fully offline).

Usage: python stage.py
"""
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = HERE / "dist"
SITE_FILES = ("app.css", "app.js", "data.js")


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)  # raises if a process still has dist/ open
    DIST.mkdir(parents=True)

    html = (ROOT / "index.html").read_text(encoding="utf-8")
    html = re.sub(r"\s*<link rel=\"preconnect\"[^>]*>", "", html)
    html = re.sub(r"\s*<link rel=\"stylesheet\" href=\"https://fonts\.googleapis\.com[^\"]*\"[^>]*>", "", html)
    html = html.replace(
        '<script src="site/data.js"></script>',
        '<script>window.TBO_DESKTOP = true;</script>\n<script src="site/data.js"></script>',
        1,
    )
    if "TBO_DESKTOP" not in html:
        print("error: could not inject window.TBO_DESKTOP into index.html", file=sys.stderr)
        return 1
    (DIST / "index.html").write_text(html, encoding="utf-8")

    (DIST / "site").mkdir()
    for name in SITE_FILES:
        shutil.copy2(ROOT / "site" / name, DIST / "site" / name)

    shutil.copytree(HERE / "pdfjs", DIST / "pdfjs")

    pdfs = 0
    for folder in sorted(ROOT.glob("tbo*")):
        if not folder.is_dir():
            continue
        out = DIST / folder.name
        out.mkdir()
        for pdf in sorted(folder.glob("*.pdf")):
            shutil.copy2(pdf, out / pdf.name)
            pdfs += 1

    size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"staged {pdfs} PDFs into {DIST} ({size / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
