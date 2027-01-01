# Model card

**What it is:** a logistic regression with 18 inputs, saved as readable JSON in
[`src/shield_pdf/model.json`](../src/shield_pdf/model.json). It is a trained model, not a
language model.

**What it does:** Shield compares a page with its stored text and finds places that
differ. For each one, the model gives a score from 0 (an honest scanning mistake) to 1 (a
change that matters). It never sees the document, only 18 numbers about the difference.

## Use

- **Meant for:** choosing which differences a person should look at first.
- **Not meant for:** accusing anyone, rejecting a document automatically, or deciding
  that a file is genuine.

## Training

| | |
|---|---|
| Data | 1,800 made-up scans from my [test set](TESTSET.md), and the 450 files of blind tests 1 and 2, which count three times |
| Examples | 9,339 differences, 1,651 of them matter |
| Settings | L2 strength 0.001, seed 0, inputs scaled to average 0 and spread 1 |
| Slip table | How often honest scans read one digit as another: [`slips.json`](../src/shield_pdf/slips.json) |
| Cut-offs | 0.18 for "needs a look", 0.60 for "serious" |
| How they were chosen | At most 10% of honest blind files may be marked serious, and at most 33% may need a look |

The test files, the real scans and blind tests 3, 4 and 5 were not used for training.

**The model learned from scans only.** Since version `freeze-4` it also scores normal PDFs.
It wasn't trained again. Fixed rules were added for them instead.

## Checks

- A version written from scratch in NumPy gives the same weights within 0.00006.
- With shuffled answers the model only guesses (0.47, where 0.5 is guessing).
- It ranks differences at 0.98, where 1 is perfect. Each page was scored by a model that
  hadn't seen it.

## Which model?

The files were split into five parts, and each part was scored by a model trained on the
other four. These are the scores on the files of blind test 2. The cut-offs were chosen
here, so they are a little too good.

| | Serious, of 90 | Serious or look, of 90 | Honest files marked serious, of 135 |
|---|---|---|---|
| Rules written by hand | 70 | 78 | 49 |
| **Logistic regression** | **66** | **84** | **18** |
| Boosted trees | 65 | 82 | 19 |

The trees aren't better, so Shield uses the model that can be explained.

## Blind results

Blind test 3: 61 of 90 changed files marked serious, 83 of 90 serious or a look, and 9 of
135 honest files marked serious. The hand-written rules had 54 false alarms. See the
[README](../README.md#results) for the first three tests.

Blind test 5, normal PDFs in which one fact shows another value than it stores: 75 of 100
marked serious, 86 of 100 serious or a look, 1 of 100 honest files marked serious and 31 of
100 that need a look. The version before the fix marked 0 of 100 as serious. That gap was in
the code around the model: these pages never reached it. A review on 29 December 2026 found
it. See [The gap](../README.md#the-gap-and-blind-tests-4-and-5), also for blind test 4.

## What the model looks at

Largest weights first. They work as a team, so a single weight can mislead.

| Clue | Weight |
|---|---|
| Number of missing letters | +2.02 |
| Stored words on blank paper | +1.33 |
| Many other changed places on the page | −1.28 |
| Words on the page aren't stored | −1.10 |
| The stored text has the same tidy form as the printed one | +1.04 |
| Both texts are tidy facts, and they differ | +1.01 |
| The stored text is only the start or the end of the printed one | −0.74 |

The other eleven are 0.6 or below. All of them are explained in
[`clues.py`](../src/shield_pdf/clues.py).

## Weak spots

- **It can't tell a forger from a bad scanner.** A wrong but tidy number can come from both.
- Someone who knows the slip table could pick a typical slip, such as 1 to 4. The place
  then scores low, but two tidy facts that differ still get "needs a look".
- A number that lost its first or last digits can get no warning at all.
- On a page with many mistakes the score drops, so a change there is "needs a look" at most.
- On scans, Shield now also compares a second stored word that lies on top of a correct one.
  In the files of blind test 1 this marks one more honest file as serious (8, before 7),
  because of a stray "8" on a number.
- On normal PDFs, small unit changes are mostly missed: 5 of 14 got a flag in blind test 5.
- The slip table comes from one scanner program, Tesseract. Others make other mistakes.
- Fixed rules in [`decide.py`](../src/shield_pdf/decide.py) cover lost "not"s, opposite
  words, units and moved decimal points.
