"""Experiment 1: run two parsers over the same pages and see what breaks in each.

    python kb_experiments/compare_parsers.py path/to/manual.pdf --pages 12,13,14,15,16

Writes kb_experiments/parser_comparison.md with the raw text from each parser, page by page, plus a few counts. The counts only help you look in the right
place. The "what broke" notes are YOURS: open the PDF next to the output, include one page with a table, and write down what you actually see."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kb.parsers import PARSERS, parse_pdf  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--pages", default="1,2,3,4,5", help="comma-separated page numbers (1 = first page); include one with a table")
    ap.add_argument("--out", default=str(Path(__file__).with_name("parser_comparison.md")))
    args = ap.parse_args()
    wanted = [int(x) for x in args.pages.split(",") if x.strip()]
    results = {name: {p.number: p.text for p in parse_pdf(args.pdf, name)} for name in PARSERS}
    lines = [f"# Parser comparison: {Path(args.pdf).name}", "", f"Pages compared: {', '.join(map(str, wanted))}", ""]
    for n in wanted:
        lines += [f"## Page {n}", ""]
        for name in PARSERS:
            text = results[name].get(n)
            if text is None:
                lines += [f"### {name}", "(page not found)", ""]
                continue
            rows = text.split("\n")
            short = sum(1 for r in rows if 0 < len(r.strip()) <= 25)
            lines += [f"### {name}", f"{len(text)} characters, {len(rows)} lines, {short} very short lines (a table split into one cell per line shows up here).", "", "```", text, "```", ""]
        lines += ["**What broke in each? (write your own notes after looking at the PDF page)**", "", "- pypdf: ", "- pdfplumber: ", ""]
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
