"""Generate site/data.js for the TBO archive website.

Usage (from the tbos folder):  python -I site/tools/build_data.py [--skill=<scripts dir>]

For every theory paper in site/tools/sections.json it rebuilds the section as
extract.py did (cover + page range of the source), and reuses the
tbo-exam-extract skill's parsers:
  tbo_scan.scan -> answer_key.answer_regions -> answer_key.parse_verdicts
so the answers are exactly the ones on the AnswerSheet PDFs. Papers marked
"separateKey" (TBO20 and TBO22 Part B: no answers in the source) take their answers from the "N.k T/F"
lines of the AnswerKey PDF instead. It also maps
each question to its page in the exam PDF (for "jump to question") and in the
AnswerKey PDF ("เฉลยข้อ N", for "Explanation").

Writes site/data.js as `window.TBO_DATA = {...}` (a script, not JSON, so the
site works when index.html is opened straight from disk).
"""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SKILL = (r"C:\Users\thanu\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\rpm\e22f2366"
         r"\44271cae\plugin_01B4p1ZJfbDAMW8BbnmLjsfb\skills\tbo-exam-extract\scripts")
for a in sys.argv[1:]:
    if a.startswith("--skill="):
        SKILL = a.split("=", 1)[1]
sys.path.insert(0, SKILL)
sys.stdout.reconfigure(encoding="utf-8")

import pymupdf  # noqa: E402
import tbo_scan, answer_key  # noqa: E402


def section_doc(src_path, p):
    src = pymupdf.open(src_path)
    doc = pymupdf.open()
    if p.get("cover"):
        doc.insert_pdf(src, from_page=p["cover"] - 1, to_page=p["cover"] - 1)
    doc.insert_pdf(src, from_page=p["start"] - 1, to_page=p["end"] - 1)
    return doc


def question_pages(pdf_path):
    """{question number: 1-based page} from the scanner's question events."""
    ev, _ = tbo_scan.scan(pymupdf.open(pdf_path))
    out = {}
    for pno, _, kind, label in ev:
        if kind == "q":
            out.setdefault(int(label), pno + 1)
    return out


def key_pages(pdf_path):
    out = {}
    for page in pymupdf.open(pdf_path):
        for m in re.finditer(r"เฉลยข้อ\s*(\d+)", page.get_text()):
            out.setdefault(int(m.group(1)), page.number + 1)
    return out


def separate_key(pdf_path):
    """({question: [T/F] * 4}, {question: page}) from a stand-alone key with
    "ข้อ N" headings and "N.k T/F explanation" lines (TBO20)."""
    answers, pages = {}, {}
    for page in pymupdf.open(pdf_path):
        text = page.get_text()
        for m in re.finditer(r"^ข้อ\s*(\d+)\s*$", text, re.M):
            pages.setdefault(int(m.group(1)), page.number + 1)
        for m in re.finditer(r"^\s*(\d+)\.([1-4])\s+([TF])\b", text, re.M):
            answers.setdefault(int(m.group(1)), ["?"] * 4)[int(m.group(2)) - 1] = m.group(3)
    return answers, pages


TOPICS = [("cell", "Cell Structure and Function"), ("plant", "Plant Anatomy and Physiology"),
          ("animal", "Animal Anatomy and Physiology"), ("ecolog|etholog", "Ethology and Ecology"),
          ("genetic", "Genetics and Evolution"), ("biosys", "Biosystematics")]
KW = "Cell|Plant|Animal|Ethology|Ecology|Genetic|Biosys"
# more lenient than tbo_scan's header rule: also "III Animal ..." (no dot, TBO22) and "1) Cell ..." (TBO17)
SEC_HDR = re.compile(rf"^([IVX]+\.(\s|$)|[IVX]+\s+({KW})|\d\)\s*({KW}))")


def sections_of(doc, ev):
    """[{name, start, end}]: questions grouped under section headers, names
    normalised to the six standard TBO topics (by keyword, else by order)."""
    marks = [(pno, y, "q", int(label)) for pno, y, kind, label in ev if kind == "q"]
    for page in doc:
        for r, t in tbo_scan.text_lines(page):
            if r.x0 < 90 and SEC_HDR.match(t):
                marks.append((page.number, r.y0, "h", t))
    marks.sort(key=lambda m: (m[0], m[1], m[2] == "q"))
    secs, cur = [], None
    for _, _, kind, val in marks:
        if kind == "h":
            cur = {"label": val, "start": None, "end": None}
            secs.append(cur)
        else:
            if cur is None:
                cur = {"label": "", "start": None, "end": None}
                secs.append(cur)
            cur["start"] = cur["start"] or val
            cur["end"] = val
    secs = [s for s in secs if s["start"]]
    used = set()
    for i, s in enumerate(secs):
        name = next((n for k, n in TOPICS if re.search(k, s["label"], re.I) and n not in used), None)
        if not name:  # bare "I." header: assume the standard order
            name = next((n for _, n in TOPICS[min(i, 5):] + TOPICS if n not in used), "Other")
        used.add(name)
        s["name"] = name
        del s["label"]
    return secs


def main():
    cfg = json.load(open(os.path.join(ROOT, "site", "tools", "sections.json"), encoding="utf-8"))
    years = []
    for y in cfg["years"]:
        ed, folder = y["edition"], y["folder"]
        papers = []
        for p in y["papers"]:
            base = f"{folder}/TBO{ed}_Theory_Part{p['part']}"
            exam, key, sheet = base + ".pdf", base + "_AnswerKey.pdf", base + "_AnswerSheet.pdf"
            doc = section_doc(os.path.join(ROOT, p["source"]), p)
            ev, _ = tbo_scan.scan(doc)
            qs = [int(q) for q in tbo_scan.questions(ev)]
            regions = answer_key.answer_regions(doc, ev)
            answers = None
            if regions:
                parsed, _ = answer_key.parse_verdicts(doc, regions)
                answers = [parsed.get(q, ["?"] * 4) for q in qs]
            has_key = os.path.exists(os.path.join(ROOT, key))
            exam_pages = question_pages(os.path.join(ROOT, exam))
            if p.get("separateKey"):
                parsed, kpages = separate_key(os.path.join(ROOT, key))
                answers = [parsed.get(q, ["?"] * 4) for q in qs]
            else:
                kpages = key_pages(os.path.join(ROOT, key)) if has_key else {}
            papers.append({
                "part": p["part"],
                "exam": exam,
                "key": key if has_key else None,
                "sheet": sheet if os.path.exists(os.path.join(ROOT, sheet)) else None,
                "first": qs[0] if qs else 1,
                "count": len(qs),
                "answers": answers,
                "examPages": [exam_pages.get(q) for q in qs],
                "keyPages": [kpages.get(q) for q in qs],
                "sections": sections_of(doc, ev),
            })
            flat = [v for a in (answers or []) for v in a]
            print(f"TBO{ed} Part {p['part']}: {len(qs)} questions ({qs[0] if qs else '-'}-{qs[-1] if qs else '-'}), "
                  + (f"{flat.count('T')} T / {flat.count('F')} F / {flat.count('?')} ?" if answers else "no answers")
                  + f", exam pages {sum(1 for q in qs if exam_pages.get(q))}/{len(qs)}"
                  + f", key pages {sum(1 for q in qs if kpages.get(q))}/{len(qs)}"
                  + f", {len(papers[-1]['sections'])} sections")
        years.append({"edition": ed, "be": y["be"], "ce": y["be"] - 543, "folder": folder, "papers": papers})
    years.sort(key=lambda y: -y["edition"])
    out = os.path.join(ROOT, "site", "data.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("// Generated by site/tools/build_data.py - do not edit by hand.\n")
        f.write("window.TBO_DATA = " + json.dumps({"years": years}, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"wrote {out} ({os.path.getsize(out) // 1024} KB)")


if __name__ == "__main__":
    main()
