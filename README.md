# Shield

**Shield checks whether an AI reads the same facts in a scanned PDF that you see on the
page.**

![Shield shows a certificate with a violet light on it. The page says 4.90 Cr. Under the light, the text layer says 99.00 Cr](docs/images/shield.png)

## The problem

1. A company sends a bank a scanned certificate. The page shows a turnover of Rs. 4.90 Cr.
2. A scan often has invisible text behind the picture. Someone changed that text to 99.00 Cr.
3. The bank's system extracts the text for its AI, which writes: "Turnover: Rs. 99 Cr. Meets the minimum."
4. A busy officer opens the PDF. The page looks normal.
5. Shield says: "The page says 4.90 Cr. An AI that reads the text layer gets 99.00 Cr." A person decides.

The certificate is made up, like every document in this project.

## Results

Blind test 2, 29 December 2026: 90 changed and 135 honest scans, made by a separate AI
agent that never saw this code. Shield was frozen, the answers were committed, and then it
ran once.

| | Changed files marked serious | Serious or needs a look | **False alarms:** honest files marked serious |
|---|---|---|---|
| Simple rule: two or more characters differ | 57 of 90 (53-73%) | 57 of 90 | 96 of 135 (63-78%) |
| Shield with rules written by hand | 57 of 90 (53-73%) | 73 of 90 | 50 of 135 (29-45%) |
| **Shield with its model** | **55 of 90 (51-71%)** | **78 of 90 (78-92%)** | **42 of 135 (24-39%)** |
| hidden-text-detector* | 0 of 90 | 0 of 90 | 0 of 135 |
| 100 real public scans, Shield with its model | no changed files | | 27 of 100 (19-36%) |

<sub>*It looks for hidden text and wasn't built to compare the two layers. The real scans
were run with the version before the last fixes. Those fixes change none of these 27.</sub>

**In short: Shield is a warning light, not a judge.** Only 59 of the 135 honest files got
"No mismatch found", and 34 more needed a look.

"Serious" is the strongest of three results: *No mismatch found*, *Needs a look* and
*Serious mismatch*. The brackets show the 95% range.

**Most false alarms are real reading mistakes.** Scanners also store wrong numbers by
accident. In the 100 real scans, 66 places were marked serious, and in 55 of them the
stored text was wrong. Example: the page says 65,645 and the text layer says 66,645. Nobody
cheated, but an AI would still read the wrong number. An AI checked these places, not yet
a person.

The blind files show the same: in 40 of the 42 falsely marked files, at least one stored
value was truly wrong.

**What it catches, out of 10 each** (serious, then serious or needs a look):

| Amount | Small amount | Unit | Date | ID | Name | Meaning | Added line | Missing line |
|---|---|---|---|---|---|---|---|---|
| 10, 10 | 8, 8 | 6, 9 | 9, 10 | 9, 10 | 2, 8 | 2, 8 | 9, 9 | 0, 6 |

**This was the second blind test.** In the first one, an earlier version marked 61 of 90
changed files serious, sent 70 to a person, and had 29 false alarms in 135. It missed most
changed names and meanings. I fixed that, and the fixed version got new files. The second
set is different, so the two scores can't be compared one to one.

Speed: about 2.5 seconds a page on a laptop (Core i7-12650H, no graphics card).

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
    A[Scanned PDF] --> B[PDF reader: stored words]
    A --> C[OCR: words in the picture, read twice]
    B --> D[Match by place on the page]
    C --> D
    D --> E[14 clues for each difference]
    E --> F[Small trained model: a score]
    F --> G[Fixed rules: one of three results]
    G --> H[A person decides]
```

- **Code compares.** Words at the same place belong together. `8,25,583.00` and `825583`
  count as equal.
- **The model ranks.** A logistic regression scores each difference from 0 to 1.
- **A person decides.** Every flag shows the page, the place, both readings and a reason.
- If the two OCR readings disagree, or a check fails, the result is never "No mismatch
  found" for that place.

On normal PDFs, Shield also looks for text that a person can't see and marks orders to an
AI in it. In a small blind test of 24 files, all 12 hidden orders were
found: 3 as serious and 9 as "needs a look". None of the 12 honest files got a flag.

## Does the model help?

A little. In both blind tests it had 8 fewer false alarms than careful rules written by
hand (29 against 37, and 42 against 50), and it caught about as many changes. The price: it
sends more honest files to a person (34 against 8 in the second test).

Against the simple rule the difference is large: 42 false alarms instead of 96.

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

- It can't tell a forger from a bad scanner. Many honest files get a flag.
- Faint and blurred scans cause most of the false alarms.
- Small changes between lookalike digits, such as 8 to 3, can get through.
- A missing line is "Needs a look" at most, because scanners skip lines too.
- A changed name or a changed ordinary word is mostly "Needs a look", not "Serious".
- My changed files were made by a program. I had no real forged files to test.

**Not checked:** fonts that show one letter and store another, Word files, emails, web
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
