"""Three chunkers behind one interface:  chunker.chunk(pages) -> list[Chunk].

  fixed      every `size` tokens, stepping forward by size minus overlap. Simple, fast, cuts anywhere.
  recursive  split on paragraph, then line, then sentence, then word until the pieces fit, then pack pieces up to `size`.
  structure  split on headings; a WARNING/CAUTION/NOTE or a table stays with the procedure it belongs to; a heading stays with its text.

Every chunk carries its page range, section path (the headings above it) and token count.
Overlap is given as a percentage of the chunk size (0 to 50)."""
import re
from bisect import bisect_right
from dataclasses import dataclass

from .parsers import Page
from .tokens import count_tokens, token_spans

STRATEGIES = ("fixed", "recursive", "structure")
MIN_SIZE, MAX_SIZE = 50, 2000


@dataclass
class Chunk:
    text: str
    page_start: int
    page_end: int
    section_path: str
    token_count: int


class Doc:
    """All pages joined into one string, remembering which characters came from which page."""

    def __init__(self, pages: list[Page]):
        self.text = ""
        self.spans: list[tuple[int, int, int]] = []
        for p in pages:
            if not p.text.strip():
                continue
            if self.text:
                self.text += "\n\n"
            self.spans.append((len(self.text), len(self.text) + len(p.text), p.number))
            self.text += p.text
        self._starts = [s for s, _, _ in self.spans]
        self.headings = find_headings(self.text)
        self._h_starts = [h[0] for h in self.headings]

    def page_at(self, offset: int) -> int:
        i = max(0, bisect_right(self._starts, offset) - 1)
        return self.spans[i][2] if self.spans else 1

    def pages_for(self, start: int, end: int) -> tuple[int, int]:
        return self.page_at(start), self.page_at(max(start, end - 1))

    def path_at(self, offset: int) -> str:
        i = bisect_right(self._h_starts, offset) - 1
        return self.headings[i][3] if i >= 0 else ""

    def make(self, start: int, end: int, path: str | None = None) -> Chunk:
        text = self.text[start:end].strip()
        a, b = self.pages_for(start, end)
        return Chunk(text, a, b, self.path_at(start) if path is None else path, count_tokens(text))


# ---------------------------------------------------------------- headings, warnings, tables, steps
WARN = re.compile(r"^\s*(WARNING|CAUTION|NOTE|DANGER|ATTENTION|IMPORTANT)\b", re.I)
STEP = re.compile(r"^\s*(?:\d{1,2}[.)]|[-*\u2022\u25cf])\s+\S")
NUM_HEADING = re.compile(r"^\d{1,2}(?:\.\d{1,2}){1,3}\s+[A-Za-z][A-Za-z].*$")      # 3.2 Engine oil   (a single "3." is a step; "3.4 L" is a value)
UNITS = re.compile(r"^\d+(?:\.\d+)+\s+(?:l|ml|km|kg|mm|cm|psi|bar|kpa|nm|v|a|ah|rpm|mph|kmph|litres?|hours?|months?)\b", re.I)
CAPS_NUM_HEADING = re.compile(r"^\d{1,2}\s+[A-Z][A-Z0-9 ,&/'-]{3,}(?:\s*\([^)]*\))?$")    # 3 ENGINE   or   3 ENGINE (continued)
CHAPTER = re.compile(r"^(chapter|section|part)\s+\d+\b.*$", re.I)


def _is_table_row(line: str) -> bool:
    """A line that is clearly laid out in columns (tabs, pipes, or wide gaps)."""
    s = line.strip()
    if not s or STEP.match(line) or WARN.match(line):
        return False
    return "\t" in s or "|" in s or bool(re.search(r"\S\s{3,}\S", s))


def _is_short_cell(line: str) -> bool:
    """Parsers often put each table cell on its own short line ("Engine oil grade" / "0W-20"). Short, no full stop, not a step or warning."""
    s = line.strip()
    return bool(s) and len(s) <= 40 and not STEP.match(line) and not WARN.match(line) and not re.search(r"[.!?:]$", s)


def _table_lines(lines: list[str], headings_at: set[int], offs: list[int]) -> list[bool]:
    """Mark lines that belong to a table: a run of 4+ short cell lines where at least 40% contain a digit, or a run of 3+ column-laid-out lines."""
    flags = [False] * len(lines)
    i = 0
    while i < len(lines):
        if _is_table_row(lines[i]) or (_is_short_cell(lines[i]) and offs[i] not in headings_at):
            strong = _is_table_row(lines[i])
            j = i
            while j < len(lines) and offs[j] not in headings_at and (_is_table_row(lines[j]) if strong else _is_short_cell(lines[j])):
                j += 1
            n = j - i
            digits = sum(1 for k in range(i, j) if re.search(r"\d", lines[k]))
            if (strong and n >= 3) or (not strong and n >= 4 and digits / n >= 0.4):
                for k in range(i, j):
                    flags[k] = True
            i = max(j, i + 1)
        else:
            i += 1
    return flags


def _heading_level(line: str, prev_blank: bool, next_nonblank: bool) -> int | None:
    s = line.strip()
    words = s.split()
    if not s or len(s) > 90 or len(words) > 12 or not re.search(r"[A-Za-z]", s) or WARN.match(s) or STEP.match(line):
        return None
    if re.search(r"[.,;]$", s):
        return None
    if NUM_HEADING.match(s) and not UNITS.match(s):
        return min(4, s.split()[0].count(".") + 1)
    if CHAPTER.match(s):
        return 1
    if CAPS_NUM_HEADING.match(s):
        return 1
    letters = re.sub(r"[^A-Za-z]", "", s)
    if len(letters) >= 4 and s.upper() == s and len(words) <= 8 and not re.search(r"\s{3,}", s):
        return 1
    caps = sum(1 for w in words if w[:1].isupper())
    if prev_blank and next_nonblank and len(words) <= 6 and caps >= max(1, int(len(words) * 0.6)) and not _is_table_row(line):
        return 2
    return None


def find_headings(text: str) -> list[tuple[int, int, int, str]]:
    """[(start, end, level, path)]: where each heading is, and the full path of headings above and including it ("Engine > Oil > Draining")."""
    lines = text.split("\n")
    out: list[tuple[int, int, int, str]] = []
    stack: list[tuple[int, str]] = []
    pos = 0
    for i, line in enumerate(lines):
        prev_blank = i == 0 or not lines[i - 1].strip()
        next_nonblank = i + 1 < len(lines) and bool(lines[i + 1].strip())
        level = _heading_level(line, prev_blank, next_nonblank)
        if level is not None:
            title = re.sub(r"\s+", " ", line.strip())
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            out.append((pos, pos + len(line), level, " > ".join(t for _, t in stack)))
        pos += len(line) + 1
    return out


# ---------------------------------------------------------------- shared helpers
def _overlap_tokens(size: int, overlap_pct: float) -> int:
    return int(round(size * overlap_pct / 100))


def _check(size: int, overlap_pct: float) -> None:
    if not MIN_SIZE <= size <= MAX_SIZE:
        raise ValueError(f"Chunk size must be between {MIN_SIZE} and {MAX_SIZE} tokens.")
    if not 0 <= overlap_pct <= 50:
        raise ValueError("Overlap must be between 0% and 50% of the chunk size.")


SEPARATORS = [re.compile(r"\n\s*\n"), re.compile(r"\n"), re.compile(r"(?<=[.!?])\s+"), re.compile(r"\s+")]


def _split_span(text: str, start: int, end: int, size: int, level: int = 0) -> list[tuple[int, int]]:
    """Cut text[start:end] into pieces of at most `size` tokens, using the biggest natural break that works: paragraph, line, sentence, word."""
    if count_tokens(text[start:end]) <= size:
        return [(start, end)]
    if level >= len(SEPARATORS):                           # no natural break left: hard cut by tokens
        spans = token_spans(text[start:end])
        return [(start + spans[i][0], start + spans[min(i + size, len(spans)) - 1][1]) for i in range(0, len(spans), size)]
    pieces, cursor = [], start
    for m in SEPARATORS[level].finditer(text, start, end):
        if m.start() > cursor:
            pieces.append((cursor, m.start()))
        cursor = m.end()
    if cursor < end:
        pieces.append((cursor, end))
    out: list[tuple[int, int]] = []
    for a, b in pieces:
        if text[a:b].strip():
            out.extend(_split_span(text, a, b, size, level + 1))
    return out


TAIL_BREAK = re.compile(r"(?<=[.!?])\s+|\n")


def _tail_start(text: str, start: int, end: int, budget: int) -> int | None:
    """Where the last part of text[start:end] begins, at a sentence or line break, so that it holds at most `budget` tokens (as many as fit)."""
    if budget < 5:
        return None
    best = None
    for m in TAIL_BREAK.finditer(text, start, end):
        if m.end() >= end:
            continue
        if count_tokens(text[m.end():end]) <= budget:
            best = m.end()
            break
    return best


def _pack(items: list[dict], size: int, overlap: int, min_tokens: int = 0, text: str | None = None) -> list[list[dict]]:
    """Group consecutive items into chunks of at most `size` tokens. After a chunk is full, the next one starts with the end of the previous one:
    whole items that fit inside `overlap` tokens and, when `text` is given, the tail of one more item, cut at a sentence or line break.
    An item marked new_section closes a chunk that already has `min_tokens`, without overlap."""
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    tok = 0
    for item in items:
        t = item["tok"]
        full = cur and tok + t > size
        section_break = cur and item.get("new_section") and tok >= min_tokens
        if full or section_break:
            chunks.append(cur)
            carry: list[dict] = []
            ct = 0
            if full and not section_break:
                for prev in reversed(cur):
                    if ct + prev["tok"] <= overlap:
                        carry.insert(0, {**prev, "carried": True})
                        ct += prev["tok"]
                        continue
                    if text is not None:
                        b = _tail_start(text, prev["start"], prev["end"], overlap - ct)
                        if b is not None:
                            part = {**prev, "start": b, "tok": count_tokens(text[b:prev["end"]]), "carried": True}
                            carry.insert(0, part)
                            ct += part["tok"]
                    break
            while carry and ct + t > size:
                ct -= carry.pop(0)["tok"]
            cur, tok = carry, ct
        cur.append(item)
        tok += t
    if cur:
        chunks.append(cur)
    return chunks


def _drop_redundant(chunks: list[list[dict]]) -> list[list[dict]]:
    """A last chunk made only of carried-over overlap adds nothing."""
    return [c for c in chunks if any(not i.get("carried") for i in c)]


# ---------------------------------------------------------------- the three chunkers
class FixedChunker:
    name = "fixed"

    def __init__(self, size: int = 400, overlap_pct: float = 15):
        _check(size, overlap_pct)
        self.size, self.overlap_pct = size, overlap_pct

    def chunk(self, pages: list[Page]) -> list[Chunk]:
        doc = Doc(pages)
        spans = token_spans(doc.text)
        step = max(1, self.size - _overlap_tokens(self.size, self.overlap_pct))
        out, i = [], 0
        while i < len(spans):
            j = min(i + self.size, len(spans))
            out.append(doc.make(spans[i][0], spans[j - 1][1]))
            if j >= len(spans):
                break
            i += step
        return out


class RecursiveChunker:
    name = "recursive"

    def __init__(self, size: int = 400, overlap_pct: float = 15):
        _check(size, overlap_pct)
        self.size, self.overlap_pct = size, overlap_pct

    def chunk(self, pages: list[Page]) -> list[Chunk]:
        doc = Doc(pages)
        items = [{"start": a, "end": b, "tok": count_tokens(doc.text[a:b])} for a, b in _split_span(doc.text, 0, len(doc.text), self.size)]
        groups = _drop_redundant(_pack(items, self.size, _overlap_tokens(self.size, self.overlap_pct), text=doc.text))
        return [doc.make(g[0]["start"], g[-1]["end"]) for g in groups]


class StructureChunker:
    name = "structure"

    def __init__(self, size: int = 400, overlap_pct: float = 15):
        _check(size, overlap_pct)
        self.size, self.overlap_pct = size, overlap_pct

    def _units(self, doc: Doc) -> list[dict]:
        """Walk the text line by line and cut it into units: heading, warning, steps, table or text."""
        lines = doc.text.split("\n")
        offs, pos = [], 0
        for l in lines:
            offs.append(pos)
            pos += len(l) + 1
        heading_at = {h[0]: h for h in doc.headings}
        in_table = _table_lines(lines, set(heading_at), offs)
        units: list[dict] = []
        cur: dict | None = None

        def close():
            nonlocal cur
            if cur:
                units.append(cur)
            cur = None

        def add(kind, i):
            nonlocal cur
            if cur and cur["kind"] == kind:
                cur["end"] = offs[i] + len(lines[i])
            else:
                close()
                cur = {"kind": kind, "start": offs[i], "end": offs[i] + len(lines[i])}

        for i, line in enumerate(lines):
            if not line.strip():
                close()
            elif offs[i] in heading_at:
                close()
                add("heading", i)
                close()
            elif WARN.match(line):
                close()
                add("warning", i)
            elif cur and cur["kind"] == "warning" and not STEP.match(line):
                add("warning", i)
            elif in_table[i]:
                add("table", i)
            elif STEP.match(line):
                add("steps", i)
            elif cur and cur["kind"] == "steps":
                add("steps", i)                              # wrapped continuation of a step
            else:
                add("text", i)
        close()
        return units

    def chunk(self, pages: list[Page]) -> list[Chunk]:
        doc = Doc(pages)
        units = self._units(doc)
        # glue units into groups that must stay together
        groups: list[dict] = []
        for idx, u in enumerate(units):
            u = {**u, "text": doc.text[u["start"]:u["end"]]}
            prev = groups[-1] if groups else None
            glue = False
            if prev:
                if u["kind"] in ("warning", "table"):
                    glue = True                                             # a warning or table belongs to what came before it
                elif prev["kinds"][-1] == "heading":
                    glue = True                                         # a heading belongs to its first paragraph
                elif prev["kinds"][-1] == "text" and prev["text_last"].rstrip().endswith(":"):
                    glue = True                                         # "Follow these steps:" belongs to the steps
                elif u["kind"] == "steps" and prev["kinds"][-1] in ("warning", "table") and "steps" in prev["kinds"]:
                    glue = True                                         # the procedure carries on after a warning
            if glue:
                prev["end"] = u["end"]
                prev["kinds"].append(u["kind"])
                prev["text_last"] = u["text"]
            else:
                groups.append({"start": u["start"], "end": u["end"], "kinds": [u["kind"]], "text_last": u["text"]})
        # a group that is too big is cut with the recursive splitter; its pieces keep the group's section path
        items: list[dict] = []
        for g in groups:
            path = doc.path_at(g["start"])
            starts_section = g["kinds"][0] == "heading"
            tok = count_tokens(doc.text[g["start"]:g["end"]])
            if tok <= self.size:
                items.append({"start": g["start"], "end": g["end"], "tok": tok, "path": path, "new_section": starts_section})
            else:
                for n, (a, b) in enumerate(_split_span(doc.text, g["start"], g["end"], self.size)):
                    items.append({"start": a, "end": b, "tok": count_tokens(doc.text[a:b]), "path": path, "new_section": starts_section and n == 0})
        chunks = _drop_redundant(_pack(items, self.size, _overlap_tokens(self.size, self.overlap_pct), min_tokens=self.size // 2))
        out = []
        for c in chunks:
            first_new = next(i for i in c if not i.get("carried"))
            out.append(doc.make(c[0]["start"], c[-1]["end"], first_new["path"]))
        return out


def get_chunker(strategy: str, size: int = 400, overlap_pct: float = 15):
    if strategy == "fixed":
        return FixedChunker(size, overlap_pct)
    if strategy == "recursive":
        return RecursiveChunker(size, overlap_pct)
    if strategy == "structure":
        return StructureChunker(size, overlap_pct)
    raise ValueError(f"Unknown chunking strategy '{strategy}'. Use one of: {', '.join(STRATEGIES)}.")
