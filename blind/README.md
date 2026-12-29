# Blind tests

A separate AI agent made these files. It got the rules for the files, but it didn't see
Shield's code, results or test set. It wrote its own page layouts, sentences and changes.

How each test ran:

1. Shield was frozen with a Git tag.
2. The answer key and the hash of every PDF were committed.
3. Shield ran once. That result is published as it came out.

| Set | Files | Shield version | Result |
|---|---|---|---|
| `blind-1` | 90 changed, 135 honest scans | `freeze-1` | [`results/blind-1.json`](../results/blind-1.json) |
| `hidden-1` | 12 normal PDFs with a hidden order, 12 honest | `freeze-1` | [`results/hidden-1.json`](../results/hidden-1.json) |
| `blind-2` | 90 changed, 135 honest scans, all new | `freeze-2` | [`results/blind-2.json`](../results/blind-2.json) |

After `blind-1` I fixed what it showed. Those files can't give a fair number any more, so
the fixed version got `blind-2`.

Between a freeze and its run, only wording on the screen and the test scripts changed.
Check it with `git diff freeze-1 832c3fc -- src/shield_pdf`.

The PDFs are too large for Git. The generator is in `generator/`, kept as the agent wrote
it, and the hashes are in each `SHA256.txt`.

**Limits:** the scan damage is computer-made. All text layers come from one OCR program.
Each kind of change has 10 files per set, so one file moves that score by 10 points. Both
sets come from the same agent, which is also an AI.
