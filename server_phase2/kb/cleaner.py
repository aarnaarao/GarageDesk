"""Cleaner: removes repeated headers and footers, repairs hyphenated line breaks, tidies whitespace. Returns the pages plus a report of what it did."""
import re
from collections import Counter
from dataclasses import dataclass, field

from .parsers import Page

LIGATURES = {"\ufb01": "fi", "\ufb02": "fl", "\ufb00": "ff", "\ufb03": "ffi", "\ufb04": "ffl", "\u00a0": " ", "\u00ad": "", "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"'}
PAGE_NUMBER = re.compile(r"^\s*(?:page\s+)?\d{1,4}(?:\s*(?:of|/)\s*\d{1,4})?\s*$", re.I)
HYPHEN_BREAK = re.compile(r"(?<=[A-Za-z])-\n(?=[a-z])")
LIST_START = re.compile(r"^\s*(?:[-*\u2022\u25cf]\s|\(?\d{1,2}[.)]\s|\(?[a-z][.)]\s|(?:WARNING|CAUTION|NOTE|DANGER|IMPORTANT)\b)", re.I)


@dataclass
class CleanReport:
    removed_lines: dict = field(default_factory=dict)    # {"normalised header text": pages it was removed from}
    hyphens_repaired: int = 0
    page_numbers_removed: int = 0
    empty_pages: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"removedRepeatedLines": self.removed_lines, "hyphensRepaired": self.hyphens_repaired,
                "pageNumbersRemoved": self.page_numbers_removed, "emptyPages": self.empty_pages}


def _norm(line: str) -> str:
    """Make 'Swift Owner's Manual  12' and 'Swift Owner's Manual  13' the same line: lowercase, digits become #."""
    return re.sub(r"\s+", " ", re.sub(r"\d+", "#", line.strip().lower()))


def _edge_lines(lines: list[str], n: int = 3) -> list[int]:
    """Indexes of the first and last few non-empty lines: the only places a running header or footer can be."""
    idx = [i for i, l in enumerate(lines) if l.strip()]
    return idx[:n] + idx[-n:]


def clean_pages(pages: list[Page], min_share: float = 0.4) -> tuple[list[Page], CleanReport]:
    report = CleanReport()
    for_page = []
    for p in pages:
        text = p.text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").replace("\x0c", "\n")
        for src, dst in LIGATURES.items():
            text = text.replace(src, dst)
        for_page.append([l.rstrip() for l in text.split("\n")])

    # 1. repeated headers/footers: an edge line (digits ignored) that shows up on at least 40% of the pages (and 3+ pages)
    counts: Counter = Counter()
    for lines in for_page:
        counts.update({_norm(lines[i]) for i in _edge_lines(lines) if lines[i].strip() and not PAGE_NUMBER.match(lines[i])})
    threshold = max(3, int(len(pages) * min_share))
    repeated = {k for k, c in counts.items() if c >= threshold and k}
    cleaned: list[Page] = []
    for p, lines in zip(pages, for_page):
        keep_flags = [True] * len(lines)
        for i in _edge_lines(lines):
            line = lines[i]
            if not line.strip():
                continue
            if PAGE_NUMBER.match(line):
                keep_flags[i] = False
                report.page_numbers_removed += 1
            elif _norm(line) in repeated:
                keep_flags[i] = False
                report.removed_lines.setdefault(_norm(line), []).append(p.number)
        kept = [l for l, k in zip(lines, keep_flags) if k]
        text = "\n".join(kept)
        # 2. hyphenated line breaks: "tempera-\nture" -> "temperature" (only when the next piece is lowercase, so "well-\nKnown" style stays)
        text, n = HYPHEN_BREAK.subn("", text)
        report.hyphens_repaired += n
        text = _reflow(text)
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not text:
            report.empty_pages.append(p.number)
        cleaned.append(Page(p.number, text))
    report.removed_lines = {k: sorted(set(v)) for k, v in report.removed_lines.items()}
    return cleaned, report


def _reflow(text: str) -> str:
    """Join a wrapped paragraph back into one line. A line break stays when the next line starts a list item, warning, table row or heading."""
    out: list[str] = []
    for line in text.split("\n"):
        if out and line.strip() and out[-1].strip():
            prev = out[-1]
            wraps = len(prev) >= 50 and not re.search(r"[.!?:;]\s*$", prev) and not re.search(r"\s{2,}\S", prev) and not re.search(r"\s{2,}\S", line)
            continues = line[:1].islower() and not LIST_START.match(line)
            if wraps and continues and not LIST_START.match(line):
                out[-1] = prev.rstrip() + " " + line.strip()
                continue
        out.append(line)
    return "\n".join(out)
