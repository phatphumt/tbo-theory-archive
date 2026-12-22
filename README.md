# TBO Theory Archive

Past theory papers from the Thailand Biology Olympiad (TBO 15–23), with an
on-screen multiple true/false exam mode.

## Contents

| Folder | Edition | Year |
|---|---|---|
| `tbo61` | TBO 15 | 2018 |
| `tbo62` | TBO 16 | 2019 (Part A only) |
| `tbo63` | TBO 17 | 2020 |
| `tbo65` | TBO 19 | 2022 |
| `tbo66` | TBO 20 | 2023 (unofficial answer key) |
| `tbo67` | TBO 21 | 2024 |
| `tbo68` | TBO 22 | 2025 (unofficial Part B answer key) |
| `tbo69` | TBO 23 | 2026 |

Each year folder holds `TBO<ed>_Theory_PartA.pdf` / `PartB.pdf` (answers removed),
plus `_AnswerKey.pdf` (explanations) and `_AnswerSheet.pdf` (one-page ✓/✗ grid)
for each part. TBO 20 and TBO 22 Part B were published without answers: their keys are unofficial ones
made for review, and mark debatable statements with ⚠. The original reports (`tbo*/source/`) are not in the repository.

## Using the archive

- **In a browser:** open `index.html` in Chrome or Edge.
- **As a desktop app:** build the installer (see below) and run `TBO Archive Setup.exe`.

Pick a paper and answer the T/F statements. Each question is checked as soon as
all 4 statements are answered: 4 right = 1 point, 3 = 0.6, 2 = 0.2, otherwise 0.
Progress is saved in the browser / app.

## Text in the PDFs

The source reports have damaged hidden text; `site/tools/fix_text.py` repairs it
so copy and search give real Thai. Where ◌ำ was drawn as two glyphs (TBO 15-17)
it extracts as `ํ` + `า`; in Python use `text.replace("\u0e4d\u0e32", "\u0e33")`.

## Building

- `python -I site/tools/build_data.py` regenerates `site/data.js` (answers, page
  maps, sections) from the PDFs. It needs PyMuPDF and the `tbo-exam-extract` skill's
  scripts (`--skill=<path>`).
- `powershell -ExecutionPolicy Bypass -File desktop\build.ps1` builds the Tauri app
  and its NSIS installer (see `desktop/README.md` for prerequisites).

## Third-party

PDFs are displayed with [PDF.js](https://github.com/mozilla/pdf.js) 6.5.438 (Apache-2.0):

- `site/pdfjs/` – the official **legacy** build (`pdfjs-6.5.438-legacy-dist.zip`, source maps and the sample PDF removed), used by the website. It includes polyfills, so it runs on Safari/iOS 17.4+ as well as current browsers. The modern build needs JavaScript features (`Map.prototype.getOrInsertComputed`, `Math.sumPrecise`) that Safari does not have yet.
- `desktop/pdfjs/` – the modern build, used by the desktop app (Chromium-based WebView2).
