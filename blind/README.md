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
| `blind-3` | 90 changed, 135 honest scans, new layouts and document types | `freeze-3` | [`results/blind-3.json`](../results/blind-3.json) |
| `blind-4` | 80 normal PDFs with a covered fact, 80 honest | `freeze-4` | [`results/blind-4.json`](../results/blind-4.json) |
| `blind-5` | 100 normal PDFs with a changed fact, 100 honest | `freeze-5` | [`results/blind-5.json`](../results/blind-5.json) |

| | Changed: serious | Changed: serious or a look | Honest: serious |
|---|---|---|---|
| `blind-1` | 61 of 90 | 70 of 90 | 29 of 135 |
| `blind-2` | 55 of 90 | 78 of 90 | 42 of 135 |
| `blind-3` | 61 of 90 | 83 of 90 | 9 of 135 |
| `blind-3` with the older `freeze-2` | 52 of 90 | 80 of 90 | 44 of 135 |

After `blind-1` I fixed what it showed. Those files can't give a fair number any more, so
the fixed version got `blind-2`. The same happened again: Shield learned from both used sets,
and `freeze-3` got `blind-3`.

Between a freeze and its run, only wording on the screen and the test scripts changed.
Check it with `git diff freeze-1 7b0ca3e -- src/shield_pdf` and
`git diff freeze-2 d33bc8d -- src/shield_pdf`. Between `freeze-3` and its run, nothing in
`src/` changed.

**What the false alarms were.** An AI looked at every marked place in the honest files. In
`blind-1`, the stored value was truly wrong in all 50. In `blind-2` it was wrong in 74 of
78, and the other 4 were junk words on blank paper. In `blind-3`, 9 places in 9 files were
marked: 7 where the stored text differs from what Shield reads on the page, and 2 with junk
words.

## Blind test 4: covered facts in normal PDFs

A review on 29 December 2026 found that a small picture over a number in a normal PDF got
past Shield. The first three sets had only full-page scans, so they couldn't show it. This
set tests that gap, so its numbers can't be compared with the three above.

| | Changed: serious | Changed: serious or a look | Honest: serious | Honest: a look |
|---|---|---|---|---|
| Before, `freeze-3` | 0 of 80 | 10 of 80 | 0 of 80 | 6 of 80 |
| After, `freeze-4` | 58 of 80 | 76 of 80 | 0 of 80 | 8 of 80 |

- **Ten of the 76 are weak.** They are part-page scans with invisible text. Shield says
  "there is hidden text here" and doesn't name the changed fact. Both honest files of this
  kind got the same warning, and so did all ten with the old version.
- **Four got no warning:** two filled form fields (Shield doesn't draw them, a PDF viewer
  does), one hidden "NOT", and one "kg" that became "tonnes".
- **The maker wasn't fully blind.** It never saw the code or my test files. It had read my
  task, which named the likely causes, one limit from the code and the two fixes. It says
  that it didn't use this for the files.
- A flag on a changed file counts only if it is on the changed place.
- The answers were committed in 67ac4ae, before the run. Nothing in `src/` changed between
  `freeze-4` and the run.
- The old version got the new scoring script, and nothing else.

After this test I fixed what it showed, so the new version got `blind-5`.

## Blind test 5: more ways to hide, and harder honest files

| | Changed: serious | Changed: serious or a look | Honest: serious | Honest: a look |
|---|---|---|---|---|
| Before the fix, `freeze-3` | 0 of 100 | 14 of 100 | 0 of 100 | 9 of 100 |
| First fix, `freeze-4` | 64 of 100 | 83 of 100 | 0 of 100 | 39 of 100 |
| Now, `freeze-5` | 75 of 100 | 86 of 100 | 1 of 100 | 31 of 100 |

- **Ten changed files got no warning.** Nine are units: "t" for "kg", or "cu ft" for "cu m".
  Four more got a flag only in another place, which doesn't count.
- **One honest file was marked serious.** A stamp was printed level across a line.
- **The maker wasn't fully blind.** It never saw the code or my test files. It had read my
  task, which named the likely causes, the planned fix and the tricks to test. It says that
  it didn't use this. It also reused helper code from the maker of `blind-4`.
- The answers were committed in 884c375, before the run. Nothing in `src/` changed between
  `freeze-5` and the run. The two older versions got the new scoring script and nothing else.
- No person has checked the answer key.

## Files

The PDFs are too large for Git. The generator is in `generator/`, kept as the agent wrote
it, and the hashes are in each `SHA256.txt`.

**Limits:** the scan damage is computer-made. All text layers come from one OCR program.
Each kind of change has 10 files per set, so one file moves that score by 10 points. The
sets were made by AI agents. The one for `blind-3` reused the scan damage of the first two,
and kept only pages where Tesseract read at least 62% of the words.
