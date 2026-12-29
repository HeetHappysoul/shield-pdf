# Model card

**What it is:** a logistic regression with 14 inputs, saved as readable JSON in
[`src/shield_pdf/model.json`](../src/shield_pdf/model.json). It is a trained model, not a
language model.

**What it does:** Shield compares a scan with its text layer and finds places that
differ. For each one, the model gives a score from 0 (an honest scanning mistake) to 1 (a
change that matters). It never sees the document, only 14 numbers about the difference.

## Use

- **Meant for:** choosing which differences a person should look at first.
- **Not meant for:** accusing anyone, rejecting a document automatically, or deciding
  that a file is genuine.

## Training

| | |
|---|---|
| Data | 1,200 made-up scans from 300 pages, version 1 of the [test set](TESTSET.md) |
| Examples | 3,647 differences, 957 of them matter |
| Settings | L2 strength 0.001, seed 0, inputs scaled to average 0 and spread 1 |
| Cut-offs | 0.14 for "needs a look", 0.82 for "serious". Chosen on 600 validation files only |
| How they were chosen | One false alarm costs as much as five missed "serious" marks. At most 15% of honest files may need a look |

## Checks

- A version written from scratch in NumPy gives the same scores within 0.00006.
- With shuffled answers the model only guesses (0.46, where 0.5 is guessing).
- It ranks validation differences at 0.97, where 1 is perfect.

## Validation results

450 changed and 150 honest files. The cut-offs were chosen on these files, so the scores
are a little too good.

| | Serious | Serious or look | Honest files marked serious |
|---|---|---|---|
| Rules written by hand | 368 | 400 | 10 |
| **Logistic regression** | **364** | **435** | **5** |
| Boosted trees | 368 | 435 | 5 |

The trees aren't clearly better, so Shield uses the model that can be explained.

## Blind results

In two blind tests the model had 8 fewer false alarms than the hand-written rules each time
(29 against 37, and 42 against 50, of 135) and caught about the same number of changes. See
the [README](../README.md#results).

## What the model looks at

Largest weights first. They work as a team, so a single weight can mislead.

| Clue | Weight |
|---|---|
| Number of missing letters | +3.06 |
| Words on the page aren't stored | −2.39 |
| Both texts are tidy facts, and they differ | +2.33 |
| Stored words on blank paper | +1.83 |
| Share of the characters that differ | −1.07 |
| The stored text has the same tidy form as the printed one | +1.04 |

The other eight are below 0.8. All of them are explained in
[`clues.py`](../src/shield_pdf/clues.py).

## Weak spots

- **It can't tell a forger from a bad scanner.** When a scanner stores a wrong but tidy
  number, the score is high. That is most of its false alarms.
- It was trained on changes made by my own program and on one scanner program, Tesseract.
- It never saw unit changes, meaning changes or salary slips in training. Fixed rules in
  [`decide.py`](../src/shield_pdf/decide.py) cover lost "not"s, units and moved decimal
  points.
- A small change between lookalike digits, such as 8 to 3, scores low.
- On clean text it is only a little better than careful rules written by hand.
