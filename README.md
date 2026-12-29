# Shield

**Shield checks whether an AI reads the same facts in a scanned PDF that you see on the
page.**

![Shield shows a certificate. The page says 4.90 Cr, but the text layer says 99.00 Cr](docs/images/side-by-side.png)

## The problem

1. A company sends a bank a scanned certificate. The page shows a turnover of Rs. 4.90 Cr.
2. A scan often has invisible text behind the picture. Someone changed that text to 99.00 Cr.
3. The bank's AI reads the invisible text and writes: "Turnover: Rs. 99 Cr. Meets the minimum."
4. A busy officer opens the PDF. The page looks normal.
5. Shield says: "The page says 4.90 Cr. An AI that reads the text layer gets 99.00 Cr." A person decides.

The certificate is made up, like every document in this project.

## Results

{{B2_README_TABLE}}

"Serious" is the strongest of three results: *No mismatch found*, *Needs a look* and
*Serious mismatch*. The brackets show the 95% range.

**Most false alarms are real reading mistakes.** Scanners also store wrong numbers by
accident. In the 100 real scans, 66 places were marked serious, and in 55 of them the
stored text was wrong. Example: the page says 65,645 and the text layer says 66,645. Nobody
cheated, but an AI would still read the wrong number. An AI checked these places, not yet
a person.

{{B2_README_BLIND1}}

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
AI in it. {{HIDDEN}}

## Does the model help?

{{B2_README_MODEL}}

## Which AI routes get fooled?

{{ROUTES}}

## Where it fails

- It can't tell a forger from a bad scanner. Many honest files get a flag.
- Faint and blurred scans cause most of the false alarms.
- Small changes between lookalike digits, such as 8 to 3, can get through.
- A missing line is "Needs a look" at most, because scanners skip lines too.
- {{B2_README_FAILS}}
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
