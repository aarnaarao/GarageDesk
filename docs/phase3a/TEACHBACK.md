# Teach-back (for the weekly review)

Write your own answer first, then check it against the pointers. Say it out loud once.

## 1. Why does the quality of the parsed text matter more than the choice of LLM?
My answer:

Pointers to check against: the model only ever sees the text you give it, so a missing table cell or a merged column cannot be recovered later; repeated headers and footers add noise to every chunk; a wrong page number breaks every citation; an example from your own parser comparison is the best proof.

## 2. Why is a bigger chunk not always better, and what does overlap buy you?
My answer:

Pointers to check against: a big chunk mixes several topics, so retrieval gets less precise and the answer prompt gets longer and costlier; a small chunk can lose the context that makes it understandable; overlap repeats the end of one chunk at the start of the next so a sentence or step that falls on a boundary still appears whole somewhere, at the price of more chunks and repeated text. Use your 200, 400 and 800 numbers.
