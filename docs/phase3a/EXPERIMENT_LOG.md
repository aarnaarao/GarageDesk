# Experiment log

One row per experiment. Change ONE thing at a time. Write the before and after as numbers, and your reason in your own words (a guess is fine, say it is a guess).

| Date | The one thing I changed | Before | After | Why I think it happened |
|---|---|---|---|---|
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |

## Suggested first three (from the brief)
1. Parser comparison: pypdf vs pdfplumber on the same five pages, including one with a table.
2. Chunk size: 200 vs 400 vs 800 tokens, each with 0% and 15% overlap (count of chunks, procedures cut in the middle out of 20 samples read).
3. Strategy: fixed vs recursive vs structure-aware on the same pages.

Where the numbers come from: `python kb_experiments/chunk_experiments.py <pdf>` (counts) and the chunk inspector (what you read yourself).
