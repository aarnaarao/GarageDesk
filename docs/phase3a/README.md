# Phase 3A: Data and Chunking (week 1)

What is built (code), and what is yours (the learning). The gate at the end of the brief only passes when the "yours" part is done with your real manuals.

## Built for you
| Brief item | Where |
|---|---|
| pgvector + `documents`, `ingestion_jobs`, `chunks` | `server_phase2/migrations/versions/0006_knowledge_base.py` (embedding column `vector(1024)`, empty) |
| `kb.manage` permission (Owner) | `permissions.py`, migration 0006, shown in the Roles page |
| Upload and registry (PDF only, size limit, hash duplicates, metadata, list, view, soft-delete) | `routers/kb.py`, `kb/service.py` |
| Pipeline parse, clean, chunk, each stage in `ingestion_jobs` with status and error | `kb/service.py` (`run_pipeline`) |
| Parser wrapper (text per page with page number), cleaner | `kb/parsers.py` (pypdf, pdfplumber), `kb/cleaner.py` |
| Three chunkers behind one interface | `kb/chunkers.py` (`fixed`, `recursive`, `structure`) |
| Knowledge base screen (upload form, progress, chunk inspector) | `web/src/pages/KnowledgeBase.jsx`, `KbDocument.jsx` |
| Experiment helpers | `server_phase2/kb_experiments/` |
| Synthetic warranty and internal policy, plus sample manuals for testing | `server_phase2/kb_samples/` (all labelled SYNTHETIC) |
| Templates | this folder: experiment log, chunking comparison, golden questions, teach-back |

## Yours (do these with real documents)
1. Download real manuals: at least 3 documents and about 300 pages, mixing an owner's manual, a service-style manual and a policy. Upload them in the Knowledge base screen. Use the synthetic warranty and policy files for the restricted tiers (set "who may get answers": warranty = Owner and Advisor, internal policy = Owner only).
2. Parser comparison: `python kb_experiments/compare_parsers.py manual.pdf --pages 12,13,14,15,16` (include a page with a table), then write what broke in each.
3. Chunk size and overlap: `python kb_experiments/chunk_experiments.py manual.pdf --samples 20`, then read 20 samples in the inspector and note every procedure cut in the middle.
4. Strategy comparison: half a page in `CHUNKING_COMPARISON.md`, naming the strategy, size and overlap you will use.
5. Golden questions: finish `GOLDEN_QUESTIONS.csv` (about 30; the roles and hold-out flags are drafted, the vehicle, document and page are yours to fill from the real manuals).
6. Experiment log: at least three real entries in `EXPERIMENT_LOG.md`.
7. Teach-back answers in your own words (`TEACHBACK.md`).

## Honest limits to be ready to explain
- Heading detection is a set of rules (numbered headings, ALL CAPS lines, "Chapter N", short title-case lines). It works on text only, because the parsers give no font sizes. A manual with unusual headings needs the rules tuned.
- Token counts are an approximation (words and punctuation). A real model tokenizer counts about 1.2 to 1.4 times as many. Week 2 can swap `kb/tokens.py`.
- Tables are kept together as a block of text lines, not rebuilt as a real table (that is the stretch item).
- Scanned pages are not read: a fully scanned PDF fails with a clear message (OCR is the stretch item).
- Processing runs inside the API process (a background task). If the server restarts mid-run, the document shows "processing" until you press Run again (a run older than 15 minutes counts as lost).
- The embedding column is `vector(1024)`. If your week 2 model has another size, change it in a new migration before filling it.

## Golden questions
`GOLDEN_QUESTIONS.csv` has 30 draft questions: 12 mechanic, 8 advisor, 5 owner, 5 that cannot be answered or are restricted. 10 are marked `holdout = yes`: do not tune your chunking against those. The question wording is generic on purpose. For every row, open your real manual, check the question makes sense for it, then fill in `vehicle`, `expected_document` and `expected_page` yourself (change or replace any question your manuals do not cover). Do not commit it as "done" until those columns are filled.
