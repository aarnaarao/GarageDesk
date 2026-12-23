"""Experiments 2 and 3: chunk size and overlap, and the three strategies, on the same pages.

    python kb_experiments/chunk_experiments.py path/to/manual.pdf
    python kb_experiments/chunk_experiments.py manual.pdf --strategies fixed,recursive --sizes 200,400,800 --overlaps 0,15 --samples 20

Prints a table (number of chunks, tokens per chunk, and a rough count of procedures cut in the middle) and writes experiment_results.csv.
With --samples N it also writes chunk_samples.md: N chunks picked evenly through the document, for you to READ.
The "cut procedure" count is a quick signal only (a numbered list that continues in the next chunk). Reading the samples is the real experiment."""
import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kb.chunkers import STRATEGIES, get_chunker  # noqa: E402
from kb.cleaner import clean_pages  # noqa: E402
from kb.parsers import parse_pdf  # noqa: E402

STEP = re.compile(r"^\s*(\d{1,2})[.)]\s+\S", re.M)


def cut_procedures(chunks) -> int:
    """Count boundaries where a chunk stops inside a numbered list: it holds steps up to n (never n+1) and the next chunk carries on mid-list,
    meaning its first numbered line is a later step (2 to n+1), not a new list starting at 1. (With overlap, a repeated "1." hides a cut, so this undercounts.)"""
    cuts = 0
    for a, b in zip(chunks, chunks[1:]):
        steps = [int(m) for m in STEP.findall(a.text)]
        nxt = [int(m) for m in STEP.findall(b.text)]
        if not steps or not nxt:
            continue
        n = max(steps)
        if n + 1 not in steps and 2 <= nxt[0] <= n + 1 and n + 1 in nxt:
            cuts += 1
    return cuts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--strategies", default=",".join(STRATEGIES))
    ap.add_argument("--sizes", default="200,400,800")
    ap.add_argument("--overlaps", default="0,15")
    ap.add_argument("--parser", default="pypdf")
    ap.add_argument("--first", type=int, default=1, help="first page to use")
    ap.add_argument("--last", type=int, default=0, help="last page to use (0 = to the end); use the same pages for every run")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--sample-config", default="", help="strategy:size:overlap for the samples file, e.g. recursive:400:15 (default: the first row)")
    args = ap.parse_args()
    pages = [p for p in parse_pdf(args.pdf, args.parser) if p.number >= args.first and (not args.last or p.number <= args.last)]
    pages, _ = clean_pages(pages)
    rows, kept = [], {}
    for strategy in args.strategies.split(","):
        for size in map(int, args.sizes.split(",")):
            for overlap in map(int, args.overlaps.split(",")):
                chunks = get_chunker(strategy, size, overlap).chunk(pages)
                toks = [c.token_count for c in chunks]
                row = {"strategy": strategy, "size": size, "overlapPct": overlap, "chunks": len(chunks), "minTokens": min(toks), "avgTokens": round(sum(toks) / len(toks), 1),
                       "maxTokens": max(toks), "cutProcedures": cut_procedures(chunks)}
                rows.append(row)
                kept[(strategy, size, overlap)] = chunks
    print(f"{Path(args.pdf).name}: pages {pages[0].number} to {pages[-1].number}, parser {args.parser}\n")
    head = ["strategy", "size", "overlapPct", "chunks", "minTokens", "avgTokens", "maxTokens", "cutProcedures"]
    print("  ".join(f"{h:>13}" for h in head))
    for r in rows:
        print("  ".join(f"{str(r[h]):>13}" for h in head))
    out = Path(__file__).with_name("experiment_results.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=head)
        w.writeheader()
        w.writerows(rows)
    print(f"\nWrote {out}")
    if args.samples:
        key = tuple(int(x) if x.isdigit() else x for x in args.sample_config.split(":")) if args.sample_config else next(iter(kept))
        chunks = kept[key]
        step = max(1, len(chunks) // args.samples)
        picked = chunks[::step][: args.samples]
        md = [f"# Chunk samples: {key[0]}, {key[1]} tokens, {key[2]}% overlap ({len(chunks)} chunks, every {step}th shown)", "",
              "For each one write: readable on its own? page number right? procedure cut? (put your notes in the experiment log)", ""]
        for c in picked:
            md += [f"## Pages {c.page_start}-{c.page_end} | {c.token_count} tokens | {c.section_path or '(no section)'}", "", "```", c.text, "```", ""]
        sample_out = Path(__file__).with_name("chunk_samples.md")
        sample_out.write_text("\n".join(md), encoding="utf-8")
        print(f"Wrote {sample_out}")


if __name__ == "__main__":
    main()
