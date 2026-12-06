"""Render a drafts markdown note (headings, nested '- ' bullets, paragraphs, **bold**, *italic*) to a Letter PDF.
Source tags [src: ...] are stripped for reading; the .md keeps them and passes check_provenance.py.
Usage: .venv/bin/python scripts/deck/build_notes_pdf.py drafts/2026-11/interview_brief.md"""
import argparse, html, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSS = """@page { size: Letter; margin: 0.6in 0.7in 0.7in }
body { font: 10.5pt/1.42 "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1b1f27; -webkit-print-color-adjust: exact }
h1 { font-size: 19pt; color: #12355b; margin: 0 0 2pt } h1 + p { color: #667085; margin: 0 0 10pt; padding-bottom: 8pt; border-bottom: 1.5pt solid #12355b }
h2 { font-size: 12.5pt; color: #12355b; margin: 14pt 0 4pt; break-after: avoid } ul { margin: 2pt 0 4pt; padding-left: 15pt }
li { margin: 1.5pt 0 } li::marker { color: #12355b } p { margin: 4pt 0 } b { color: #0d1b2e } ol { padding-left: 17pt }"""


def inline(t):
    t = html.escape(re.sub(r"\s*\[src:[^\]]*\]", "", t).strip())
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)


def render(md):
    out, depth = [], 0  # depth = number of open <ul>
    def close(to):
        nonlocal depth
        while depth > to: out.append("</li></ul>"); depth -= 1
    for line in md.splitlines():
        m = re.match(r"( *)(- |\d+\. )(.*)", line)
        if m:
            lvl = len(m.group(1)) // 2 + 1
            if lvl > depth: out.append("<ul><li>" if lvl == depth + 1 else ""); depth = lvl
            else: close(lvl); out.append("</li><li>")
            out.append(inline(m.group(3) if m.group(2) == "- " else m.group(2) + m.group(3))); continue
        if line.startswith("  ") and depth and line.strip():  # continuation of a bullet
            out.append(" " + inline(line)); continue
        close(0)
        if h := re.match(r"(#{1,3}) (.*)", line): out.append(f"<h{len(h.group(1))}>{inline(h.group(2))}</h{len(h.group(1))}>")
        elif line.strip(): out.append(f"<p>{inline(line)}</p>")
    close(0)
    return "".join(out)


ap = argparse.ArgumentParser(); ap.add_argument("md"); a = ap.parse_args()
src = ROOT / a.md
page = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{render(src.read_text())}</body></html>"
out_html, out_pdf = src.with_suffix(".html"), src.with_suffix(".pdf")
out_html.write_text(page)
subprocess.run(["node", str(ROOT / "scripts/deck/print_pdf.mjs"), str(out_html), str(out_pdf)], check=True)
print("wrote", out_pdf)
