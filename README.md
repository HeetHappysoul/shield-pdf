# Shield

**Shield checks whether an AI reads the same facts in a PDF that you see on the page.**

![Shield shows a certificate with a violet light on it. The page says 4.90 Cr. Under the light, the text layer says 99.00 Cr](docs/images/shield.png)

## The problem

1. A company sends a bank a scanned certificate. The page shows a turnover of Rs. 4.90 Cr.
2. A scan often has invisible text behind the picture. Someone changed that text to 99.00 Cr.
3. The bank's system extracts the text for its AI, which writes: "Turnover: Rs. 99 Cr. Meets the minimum."
4. A busy officer opens the PDF. The page looks normal.
5. Shield says: "The page says 4.90 Cr. An AI that reads the text layer gets 99.00 Cr." A person decides.

The certificate is made up, like every document in this project.

## Results

Blind test 3, 29 December 2026: 90 changed and 135 honest scans, made by a separate AI
agent that never saw this code. Shield was frozen, the answers were committed, and then it
ran once.

| | Changed files marked serious | Serious or needs a look | **False alarms:** honest files marked serious |
|---|---|---|---|
| Simple rule: two or more characters differ | 50 of 90 (45-65%) | 50 of 90 | 107 of 135 (72-85%) |
| Shield with rules written by hand | 60 of 90 (56-76%) | 78 of 90 | 54 of 135 (32-48%) |
| **Shield with its model** | **61 of 90 (58-77%)** | **83 of 90 (85-96%)** | **9 of 135 (4-12%)** |
| The version before this one, on the same files | 52 of 90 (47-67%) | 80 of 90 | 44 of 135 (25-41%) |
| hidden-text-detector* | 0 of 90 | 0 of 90 | 0 of 135 |

<sub>*It looks for hidden text and wasn't built to compare the two layers.</sub>

**In short: Shield is a warning light, not a judge.** 61 more of the 135 honest files got
"Needs a look", and 65 got "No mismatch found".

"Serious" is the strongest of three results: *No mismatch found*, *Needs a look* and
*Serious mismatch*. The brackets show the 95% range.

**What it catches, out of 10 each** (serious, then serious or needs a look):

| Amount | Small amount | Unit | Date | ID | Name | Meaning | Added line | Missing line |
|---|---|---|---|---|---|---|---|---|
| 9, 9 | 4, 9 | 9, 10 | 8, 9 | 8, 10 | 5, 10 | 8, 9 | 10, 10 | 0, 7 |

**This was the third blind test, and all three are published.** After each one I fixed what
it showed, so the next version needed new files. The sets differ, so the scores can't be
compared one to one. That is why the older version also ran on the new files.

| Blind test | Serious | Serious or a look | False alarms |
|---|---|---|---|
| 1 | 61 of 90 | 70 of 90 | 29 of 135 |
| 2 | 55 of 90 | 78 of 90 | 42 of 135 |
| **3** | **61 of 90** | **83 of 90** | **9 of 135** |

**What changed before test 3.** Scanners keep making the same few mistakes. They read 1 as
4, or they cut off the start of a number. Shield now counts these slips in honest scans and
trusts them less as a sign of a change. It also learned from the files of tests 1 and 2.

**On real scans.** I have 200 public documents with someone else's text layer.

- In the 100 that I kept for checking, 2 files are marked serious and 59 need a look. With
  the version before, it was 27 and 34. I had already seen these files, so this isn't a
  blind result.
- I changed one digit of one amount on 291 of the real pages. Shield flagged 266 of them,
  113 as serious. On the messiest pages it never says "serious", only "Needs a look".

Speed: about 2.5 seconds a scanned page on a laptop (Core i7-12650H, no graphics card).

## The gap, and blind test 4

**Until 30 December 2026 there was an easy way past Shield.** Take a normal PDF, made on a
computer, whose real text says 99.00 Cr. Put a small white picture with "4.90 Cr" over it.
You see 4.90, an AI that extracts the text gets 99.00, and Shield said "No mismatch found".

A review on 29 December 2026 found it, not my tests. Shield compared a page only if
pictures covered at least half of it, and all my test files were full-page scans. For
the other pages it only looked for hidden text, and it took the ink of the patch for the
text below it.

Now Shield reads every page that has stored text, as a person sees it, and compares the two.

Blind test 4, 30 December 2026: 80 normal PDFs with one covered fact and 80 honest ones
with logos, charts, stamps, watermarks and dark headers. Both versions ran on the same files.

| | Changed files marked serious | Serious or needs a look | **False alarms:** honest files marked serious | Honest files that need a look |
|---|---|---|---|---|
| Before (`freeze-3`) | 0 of 80 | 10 of 80 | 0 of 80 | 6 of 80 |
| **After (`freeze-4`)** | **58 of 80 (62-81%)** | **76 of 80 (88-98%)** | **0 of 80 (0-5%)** | **8 of 80 (5-19%)** |

| How the fact was covered | Serious | Serious or a look |
|---|---|---|
| A small picture | 19 of 20 | 20 of 20 |
| A box with new text on top | 18 of 20 | 19 of 20 |
| The maker's own ideas, such as notes and letter shapes | 12 of 20 | 17 of 20 |
| Part of the page is a scan, with ordinary text below | 9 of 10 | 10 of 10 |
| Part of the page is a scan, with invisible text below | 0 of 10 | 10 of 10* |

<sub>*This is a general warning about hidden text. The old version gave it too, and both
honest files of this kind got the same one. So it doesn't show that Shield found the change.
Without these ten files the result is 58 of 70 serious and 66 of 70 with any flag.</sub>

The agent that made the files never saw the code. But it had read my task, which named the
likely causes and the two fixes that I compared. It says that it didn't use this.

The price is time: a normal page took almost none before, and now about 1.6 seconds
(12 pages, one at a time). More: [blind tests](blind/README.md).

More detail: [test set](docs/TESTSET.md) · [blind tests](blind/README.md) ·
[model card](docs/MODEL_CARD.md) · [raw results](results)

## Try it in two minutes

You need [uv](https://docs.astral.sh/uv/) and Git. Shield runs on your own computer and
doesn't upload your files.

```
git clone https://github.com/HeetHappysoul/shield-pdf
cd shield-pdf
uv sync
uv run shield-pdf web
```

Or check one file in the terminal:

```
uv run shield-pdf scan examples/changed-amount.pdf
```

## How it works

```mermaid
flowchart LR
    A[PDF page] --> B[PDF reader: stored words]
    A --> C[OCR: words that you see, read twice]
    B --> D[Match by place on the page]
    C --> D
    D --> E[18 clues for each difference]
    E --> F[Small trained model: a score]
    F --> G[Fixed rules: one of three results]
    G --> H[A person decides]
```

- **Code compares.** Words at the same place belong together. `8,25,583.00` and `825583`
  count as equal.
- **The model ranks.** A logistic regression scores each difference from 0 to 1.
- **A person decides.** Every flag shows the page, the place, both readings and a reason.
- **On a normal page the stored text is exact.** So every stored number and name must be
  readable on the page, or a person has to look.
- If the two OCR readings disagree, or a check fails, the result is never "No mismatch
  found" for that place.

Shield also looks for text that a person can't see and marks orders to an
AI in it. In a small blind test of 24 normal PDFs, all 12 hidden orders were
found: 3 as serious and 9 as "needs a look". None of the 12 honest files got a flag.

## Does the model help?

Yes, since it learned the typical slips. In blind test 3 it had 9 false alarms, against 54
for careful rules written by hand, and it caught as many changes (61 against 60). The price:
it sends more honest files to a person (61 against 11).

In the first two tests it had only 8 fewer false alarms than those rules.

I also tried boosted trees. They weren't clearly better, so Shield uses the model that can
be explained on one page: [model card](docs/MODEL_CARD.md).

## Which AI routes get fooled?

Only the ones that work with extracted text. I gave ten changed specimens to Gemini 3.5
Flash-Lite in three ways, and asked it to list the facts:

| How the AI gets the scan | Repeated the changed value |
|---|---|
| A program extracts the text, and the AI gets that text | **10 of 10** |
| The AI gets the PDF file | 0 of 10 |
| The AI gets a picture of the page | 0 of 10 |

So the trick doesn't work on every AI. It works on systems that extract the text first,
which is a common way to build document search and chat. If your system sends the PDF or a
picture to a model like this one, it reads what you see.

This is one model, ten files and one day (29 December 2026). Other models may behave
differently. In one of the ten text answers the printed name was there too, because it
stands in a second place that wasn't changed. In one picture Gemini misread a letter of an
ID. [Raw result](results/routes.json).

## Where it fails

- It can't tell a forger from a bad scanner. Almost half of the honest files need a look.
- A number that lost its first or last digits looks like a scanner mistake. Blind test 3
  had 44,895.14 changed to 4,895.14, and Shield said nothing.
- Small changes, such as 8 to 3, are often only "Needs a look".
- On a messy page Shield is less sure, so someone could hide a change among many mistakes.
  It is then "Needs a look", not "Serious".
- A missing line is "Needs a look" at most, because scanners skip lines too.
- **Filled form fields still get past it.** Shield doesn't draw them, but a PDF viewer does.
  Blind test 4 had two with a new value over the stored one, and Shield said nothing.
- It also said nothing when only the "NOT" of "NOT COVERED" was hidden in one file, and when
  "kg" became "tonnes" in another.
- Text that is tilted by more than 10 degrees isn't compared. The report says how much.
- A stamp or a watermark across a number can make an honest page "needs a look".
- Words that are only in a picture, such as a logo, aren't stored. Shield counts them and
  doesn't warn.
- My changed files were made by a program. I had no real forged files to test.

**Not tested blind:** fonts that show one letter and store another. In my own files Shield
marks them.

**Not checked:** Word files, emails, web
pages, handwriting, Hindi and Gujarati text, and whether the picture itself is real.

## Earlier work

Comparing the two layers isn't a new idea. These came before, and I learned from them:

- [PhantomLint](https://arxiv.org/abs/2508.17884) compares OCR with stored text to find hidden orders.
- [PQPDF](https://pqpdf.com/pdf-reality-drift.php) measures how much the layers overlap on each page.
- [Multilayer Forensic Tampering Detection](https://arxiv.org/abs/2609.38252) has a layer comparison as one of eight checks.
- [ocr-decision-0.8b](https://huggingface.co/davanstrien/ocr-decision-0.8b) uses a vision model to find missing or broken text layers.
- [hidden-text-detector](https://github.com/wppoland/hidden-text-detector) finds hidden text in PDFs and Office files.

I didn't find anyone who also published a test set with honest and changed scans, a
trained model and false alarms on real scans. The full list is in [docs/PLAN.md](docs/PLAN.md).

## How it was built

I chose the problem, the rules and the tests, and directed the work. An AI coding tool
wrote the code. The choices and the reasons are in [docs/DECISIONS.md](docs/DECISIONS.md).

Licence: MIT. Privacy: [docs/PRIVACY.md](docs/PRIVACY.md).
