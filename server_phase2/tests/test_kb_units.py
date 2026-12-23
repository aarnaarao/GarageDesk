"""Phase 3A: parser wrapper, cleaner and the three chunkers (no HTTP here, just the building blocks)."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kb.chunkers import Doc, STRATEGIES, find_headings, get_chunker  # noqa: E402
from kb.cleaner import clean_pages  # noqa: E402
from kb.parsers import PARSERS, Page, ParseError, parse_pdf  # noqa: E402
from kb.tokens import count_tokens  # noqa: E402
from kb_samples.make_samples import owner_manual  # noqa: E402


@pytest.fixture(scope="module")
def manual(tmp_path_factory):
    path = tmp_path_factory.mktemp("kb") / "manual.pdf"
    owner_manual(path, pages_target=8)
    return path


@pytest.fixture(scope="module")
def cleaned(manual):
    pages, _ = clean_pages(parse_pdf(manual))
    return pages


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- parsers
@pytest.mark.parametrize("name", list(PARSERS))
def test_parsers_return_text_per_page_with_page_numbers(manual, name):
    pages = parse_pdf(manual, name)
    assert [p.number for p in pages] == list(range(1, len(pages) + 1))
    assert len(pages) >= 8 and all(isinstance(p, Page) and p.text.strip() for p in pages)
    assert "ENGINE OIL" in pages[0].text


def test_unknown_parser_and_non_pdf_raise_parse_error(tmp_path):
    with pytest.raises(ParseError):
        parse_pdf(tmp_path / "x.pdf", "nope")
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"%PDF-1.4\nthis is not really a pdf")
    with pytest.raises(ParseError):
        parse_pdf(bad)


# ---------------------------------------------------------------- cleaner
def test_cleaner_removes_running_headers_footers_and_page_numbers(manual):
    raw = parse_pdf(manual)
    assert "SYNTHETIC SAMPLE - not real data" in raw[2].text and "Page 3" in raw[2].text
    pages, report = clean_pages(raw)
    for p in pages:
        assert "SYNTHETIC SAMPLE" not in p.text and "Owner's Manual   |" not in p.text and not re.search(r"^Page \d+$", p.text, re.M)
    assert report.page_numbers_removed >= len(raw) and len(report.removed_lines) == 2
    assert "ENGINE OIL" in pages[0].text                      # real content survives


def test_cleaner_repairs_hyphenated_line_breaks_but_keeps_real_hyphens():
    pages = [Page(1, "Header\nCheck the tempera-\nture of the coolant and the well-\nKnown part.\nFooter 1"), Page(2, "Header\nSecond page text here.\nFooter 2"), Page(3, "Header\nThird.\nFooter 3")]
    out, report = clean_pages(pages)
    assert "temperature" in out[0].text and "well-\nKnown" in out[0].text
    assert report.hyphens_repaired == 1


def test_cleaner_keeps_a_line_that_is_only_on_one_page():
    pages = [Page(i, f"Running header\nBody {i}\nPage {i}") for i in range(1, 6)]
    pages[2] = Page(3, "Running header\nUnique note about brakes\nPage 3")
    out, _ = clean_pages(pages)
    assert "Unique note about brakes" in out[2].text and all("Running header" not in p.text for p in out)


def test_cleaner_reports_empty_pages():
    out, report = clean_pages([Page(1, "text here"), Page(2, "   "), Page(3, "more text")])
    assert report.empty_pages == [2]


# ---------------------------------------------------------------- headings
def test_heading_detection_is_careful():
    text = "1 ENGINE OIL\n1.1 Engine oil\nBody text here that is long enough to be a sentence.\n1. Park the car\n3.4 L\n0.9 L\n1.2 Specifications\nEngine oil grade\n0W-20\n3 TYRES (continued 1)\n3.1 Tyre pressure"
    titles = [h[3].split(" > ")[-1] for h in find_headings(text)]
    assert titles == ["1 ENGINE OIL", "1.1 Engine oil", "1.2 Specifications", "3 TYRES (continued 1)", "3.1 Tyre pressure"]


# ---------------------------------------------------------------- chunkers
@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("size,overlap", [(100, 0), (200, 15), (400, 15), (800, 15)])
def test_every_chunker_respects_size_and_fills_metadata(cleaned, strategy, size, overlap):
    chunks = get_chunker(strategy, size, overlap).chunk(cleaned)
    assert chunks
    for c in chunks:
        assert 0 < c.token_count <= size, (strategy, size, c.token_count)
        assert c.token_count == count_tokens(c.text)
        assert 1 <= c.page_start <= c.page_end <= len(cleaned)
    assert any(c.section_path for c in chunks)


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_page_numbers_are_correct(cleaned, strategy):
    """Find each chunk's text in the joined pages, work out its pages by counting characters, and compare with what the chunker stored."""
    joined, bounds = "", []
    for p in cleaned:
        if joined:
            joined += "\n\n"
        bounds.append((len(joined), len(joined) + len(p.text), p.number))
        joined += p.text

    def page_of(offset):
        return next(num for start, end, num in bounds if start <= offset <= end)

    cursor = 0
    for c in get_chunker(strategy, 200, 15).chunk(cleaned):
        start = joined.find(c.text, cursor)
        assert start >= 0, (strategy, c.text[:40])
        cursor = start
        assert c.page_start == page_of(start), (strategy, c.page_start, page_of(start))
        assert c.page_end == page_of(start + len(c.text) - 1), (strategy, c.page_end)


def test_every_word_of_the_manual_is_in_some_chunk(cleaned):
    text = " ".join(norm(p.text) for p in cleaned)
    for strategy in STRATEGIES:
        covered = " ".join(norm(c.text) for c in get_chunker(strategy, 200, 0).chunk(cleaned))
        for needle in ("Park on level ground", "WARNING: Hot oil", "Top-up between marks", "Wiper blades", "Service schedule"):
            assert needle in text and needle in covered, (strategy, needle)


def test_overlap_repeats_text_and_zero_overlap_does_not(cleaned):
    with_overlap = get_chunker("fixed", 100, 20).chunk(cleaned)
    none = get_chunker("fixed", 100, 0).chunk(cleaned)
    tail = " ".join(norm(with_overlap[0].text).split(" ")[-3:])
    assert tail in norm(with_overlap[1].text)
    assert len(with_overlap) > len(none)
    first_words = norm(none[1].text).split(" ")[:3]
    assert " ".join(first_words) not in norm(none[0].text)


def test_recursive_overlap_repeats_the_end_of_the_previous_chunk(cleaned):
    none = get_chunker("recursive", 200, 0).chunk(cleaned)
    some = get_chunker("recursive", 200, 20).chunk(cleaned)
    assert len(some) >= len(none)
    repeated = sum(1 for a, b in zip(some, some[1:]) if " ".join(norm(b.text).split(" ")[:4]) in norm(a.text))
    assert repeated >= len(some) // 2, (repeated, len(some))                 # most chunks begin with words that ended the chunk before
    assert sum(1 for a, b in zip(none, none[1:]) if " ".join(norm(b.text).split(" ")[:4]) in norm(a.text)) < repeated   # with 0% overlap far fewer do


def test_structure_keeps_warning_and_table_with_their_procedure(cleaned):
    chunks = get_chunker("structure", 400, 15).chunk(cleaned)
    proc = next(c for c in chunks if "Never remove the filler cap" in c.text)
    assert "Wait five minutes" in proc.text and "Recheck the level" in proc.text and "ENGINE OIL" in proc.section_path
    table = next(c for c in chunks if "Engine oil grade" in c.text)
    assert "Top-up between marks" in table.text


def test_fixed_chunks_cut_procedures_but_structure_does_not(cleaned):
    """The experiment in one test: a 100-token fixed window cannot hold the whole oil procedure, so some chunk ends in the middle of it."""
    fixed = get_chunker("fixed", 100, 0).chunk(cleaned)
    assert not any("Park on level ground" in c.text and "Recheck the level" in c.text for c in fixed)
    whole = [c for c in get_chunker("structure", 400, 0).chunk(cleaned) if "Park on level ground" in c.text]
    assert whole and "Recheck the level" in whole[0].text


def test_structure_chunks_carry_section_paths(cleaned):
    paths = {c.section_path for c in get_chunker("structure", 400, 15).chunk(cleaned)}
    assert any(p.startswith("1 ENGINE OIL") for p in paths) and any("COOLANT" in p for p in paths)


def test_bad_parameters_are_rejected():
    for args in (("fixed", 10, 15), ("fixed", 400, 80), ("recursive", 5000, 0)):
        with pytest.raises(ValueError):
            get_chunker(*args)
    with pytest.raises(ValueError):
        get_chunker("magic")


def test_tiny_and_empty_documents_do_not_crash():
    assert get_chunker("fixed", 100, 15).chunk([Page(1, "")]) == []
    assert len(get_chunker("recursive", 100, 15).chunk([Page(1, "Just one short line.")])) == 1
    assert len(get_chunker("structure", 100, 15).chunk([Page(1, "Just one short line.")])) == 1
    long_word = Page(1, "x" * 5000)
    for s in STRATEGIES:
        assert get_chunker(s, 100, 0).chunk([long_word])


# ---- real-manual regressions: encrypted-with-empty-password PDFs and surrogate characters ----
def _make_pdf(path, text="Hello engine oil 5W-30"):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(path)); c.drawString(72, 720, text); c.save()


def test_pdf_encrypted_with_empty_password_is_readable(tmp_path):
    from pypdf import PdfReader, PdfWriter
    from kb.parsers import parse_pdf
    src, dst = tmp_path / "a.pdf", tmp_path / "enc.pdf"
    _make_pdf(src)
    w = PdfWriter(clone_from=PdfReader(str(src)))
    w.encrypt(user_password="", owner_password="owner-secret", algorithm="AES-256")
    with open(dst, "wb") as f:
        w.write(f)
    assert "engine oil" in parse_pdf(dst)[0].text


def test_pdf_with_real_password_is_rejected_with_message(tmp_path):
    import pytest
    from pypdf import PdfReader, PdfWriter
    from kb.parsers import parse_pdf, ParseError
    src, dst = tmp_path / "a.pdf", tmp_path / "locked.pdf"
    _make_pdf(src)
    w = PdfWriter(clone_from=PdfReader(str(src)))
    w.encrypt(user_password="needs-pw", algorithm="AES-256")
    with open(dst, "wb") as f:
        w.write(f)
    with pytest.raises(ParseError, match="password"):
        parse_pdf(dst)


def test_sanitize_text_drops_surrogates_and_nul():
    from kb.parsers import sanitize_text
    out = sanitize_text("ab\udbc0cd\x00ef")
    assert out == "abcdef"
    out.encode("utf-8")
