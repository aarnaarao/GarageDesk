"""Token counting. This is an APPROXIMATION (words and punctuation marks), good enough to compare chunk sizes.
A real model tokenizer usually counts about 1.2 to 1.4 times as many tokens; week 2 can swap this one function."""
import re

TOKEN = re.compile(r"\w+|[^\w\s]")


def count_tokens(text: str) -> int:
    return len(TOKEN.findall(text))


def token_spans(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in TOKEN.finditer(text)]
