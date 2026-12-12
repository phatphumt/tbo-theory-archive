"""Repair the hidden text of TBO PDFs so copy, search and text extraction work.

Usage: python -I fix_text.py IN.pdf OUT.pdf

Only the fonts' ToUnicode maps (glyph -> character) are rewritten. Page content,
fonts and images are untouched, so the pages look exactly as before.

What goes wrong in the source files: raised/lowered Thai mark glyphs (and, in
BrowalliaNew, some digit glyphs) are labelled with Latin Extended letters or
with Windows' private-use Thai codes, and the Symbol font uses private-use codes.

SARA AM is drawn as two glyphs (the circle and SARA AA) and extracts as those
two characters, U+0E4D U+0E32: it looks like SARA AM, and
text.replace("\u0e4d\u0e32", "\u0e33") gives the single character.
"""
import re
import sys

import pymupdf

# THSarabun: variant glyphs of vowels and tone marks
SARABUN = {
    "\u0159": "\u0e36", "\u015d": "\u0e4a", "\u015e": "\u0e4b", "\u016b": "\u0e4a",
    "ŗ": "ิ", "Ř": "ี", "Ś": "ื", "ś": "่",
    "Ŝ": "้", "ş": "์", "Š": "่", "š": "้",
    "Ţ": "๊", "Ť": "์", "Ŧ": "ั", "Ũ": "็",
    "ũ": "่", "Ū": "้",
}
# BrowalliaNew / CordiaNew: digits sit at U+0158 + n
BROWALLIA = {chr(0x158 + n): str(n) for n in range(10)}
BROWALLIA.update({"É": "่", "Ê": "้", "Í": "์"})
# Symbol font: code U+F0xx is byte xx of the Adobe Symbol encoding
_SYM = {0x22: "∀", 0x2d: "−", 0x3d: "=", 0x44: "Δ", 0x53: "Σ", 0x57: "Ω",
        0x61: "α", 0x62: "β", 0x63: "χ", 0x64: "δ", 0x65: "ε", 0x66: "φ",
        0x67: "γ", 0x68: "η", 0x6b: "κ", 0x6c: "λ", 0x6d: "μ", 0x6e: "ν",
        0x70: "π", 0x71: "θ", 0x72: "ρ", 0x73: "σ", 0x74: "τ", 0x77: "ω",
        0xa2: "′", 0xa3: "≤", 0xab: "↔", 0xac: "←", 0xad: "↑", 0xae: "→",
        0xaf: "↓", 0xb0: "°", 0xb1: "±", 0xb2: "″", 0xb3: "≥", 0xb4: "×",
        0xb7: "•", 0xb8: "÷", 0xb9: "≠", 0xbb: "≈", 0xde: "⇒"}
SYMBOL = {chr(0xf000 + k): v for k, v in _SYM.items()}
# Windows Thai private-use glyphs (shifted / lowered variants), U+F700..U+F71A
_PUA = (0x0e10, 0x0e34, 0x0e35, 0x0e36, 0x0e37, 0x0e48, 0x0e49, 0x0e4a, 0x0e4b, 0x0e4c,
        0x0e48, 0x0e49, 0x0e4a, 0x0e4b, 0x0e4c, 0x0e0d, 0x0e31, 0x0e4d, 0x0e47, 0x0e48,
        0x0e49, 0x0e4a, 0x0e4b, 0x0e4c, 0x0e38, 0x0e39, 0x0e3a)
PUA = {chr(0xf700 + i): chr(u) for i, u in enumerate(_PUA)}
ANY = {"ﬁ": "fi", "ﬂ": "fl", **PUA}

FAMILIES = [("thsarabun", SARABUN), ("browallia", BROWALLIA), ("cordia", BROWALLIA),
            ("symbol", SYMBOL)]


def table_for(font_name):
    name = font_name.lower()
    table = dict(ANY)
    for key, extra in FAMILIES:
        if key in name:
            table.update(extra)
    return table


def _text(hexstr):
    return bytes.fromhex(hexstr).decode("utf-16-be", "replace")


def _hex(text):
    return text.encode("utf-16-be").hex().upper()


def parse_cmap(data):
    """{source code (hex): text} from bfchar and bfrange blocks."""
    out = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", data, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
            out[src.upper()] = _text(dst)
    for block in re.findall(r"beginbfrange(.*?)endbfrange", data, re.S):
        item = r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]*>|\[.*?\])"
        for lo, hi, dst in re.findall(item, block, re.S):
            width = len(lo)
            codes = range(int(lo, 16), int(hi, 16) + 1)
            if dst.startswith("["):
                for code, d in zip(codes, re.findall(r"<([0-9A-Fa-f]*)>", dst)):
                    out[f"{code:0{width}X}"] = _text(d)
            else:
                start = _text(dst[1:-1])
                for i, code in enumerate(codes):
                    out[f"{code:0{width}X}"] = start[:-1] + chr(ord(start[-1]) + i)
    return out


def build_cmap(data, mapping):
    """Keep the original header/codespace, replace the mapping blocks."""
    head = re.split(r"\d+\s+beginbf(?:char|range)", data, maxsplit=1)[0]
    items = sorted(mapping.items())
    body = []
    for i in range(0, len(items), 100):
        chunk = items[i:i + 100]
        body.append(f"{len(chunk)} beginbfchar")
        body += [f"<{src}> <{_hex(dst)}>" for src, dst in chunk]
        body.append("endbfchar")
    tail = "endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
    return head + "\n".join(body) + "\n" + tail


def zero_width_codes(doc, font_xref):
    """Codes (hex) of a Type0 font's glyphs that have no advance width."""
    if doc.xref_get_key(font_xref, "Subtype")[1] != "/Type0":
        return set()
    number = lambda text: int(re.findall(r"(\d+) 0 R", text)[0])
    descendant = number(doc.xref_get_key(font_xref, "DescendantFonts")[1])
    listed = doc.xref_object(descendant, compressed=True).strip()
    if listed.startswith("["):  # DescendantFonts is itself an indirect array
        descendant = number(listed)
    kind, value = doc.xref_get_key(descendant, "W")
    if kind == "xref":
        value = doc.xref_object(number(value), compressed=True)
    tokens = re.findall(r"\[|\]|-?[\d.]+", value)[1:-1] if kind != "null" else []
    zero, i = set(), 0
    while i < len(tokens):
        first = int(float(tokens[i]))
        if tokens[i + 1] == "[":
            end = tokens.index("]", i + 2)
            zero |= {f"{first + k:04X}" for k, w in enumerate(tokens[i + 2:end]) if float(w) == 0}
            i = end + 1
        else:
            if float(tokens[i + 2]) == 0:
                zero |= {f"{c:04X}" for c in range(first, int(float(tokens[i + 1])) + 1)}
            i += 3
    return zero


def fix(doc):
    """Rewrite ToUnicode streams in place; returns the number of glyphs remapped."""
    fonts = {f[0]: f[3] for page in doc for f in page.get_fonts(full=True)}
    done, changed = set(), 0
    for xref, name in fonts.items():
        kind, ref = doc.xref_get_key(xref, "ToUnicode")
        if kind != "xref":
            continue
        stream = int(ref.split()[0])
        if stream in done:
            continue
        done.add(stream)
        table = table_for(name)
        if not table:
            continue
        data = doc.xref_stream(stream).decode("latin-1")
        mapping = parse_cmap(data)
        fixed = {s: "".join(table.get(c, c) for c in t) for s, t in mapping.items()}
        # SARA AM is drawn as a zero-width circle (labelled as a space) + SARA AA
        for code in zero_width_codes(doc, xref):
            if fixed.get(code) == " ":
                fixed[code] = "\u0e4d"
        n = sum(fixed[s] != mapping[s] for s in mapping)
        # Most of the bad glyphs have no entry at all, so readers fall back to the
        # glyph number (CID 0x0160 shows as "Š"). Add the missing entries.
        if doc.xref_get_key(xref, "Subtype")[1] == "/Type0":
            for char, text in table.items():
                code = f"{ord(char):04X}"
                if code not in fixed:
                    fixed[code] = text
                    n += 1
        if n:
            doc.update_stream(stream, build_cmap(data, fixed).encode("latin-1"))
            changed += n
    return changed


def main(src, dst):
    doc = pymupdf.open(src)
    n = fix(doc)
    doc.save(dst, garbage=3, deflate=True)
    print(f"{dst}: remapped {n} glyphs")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
