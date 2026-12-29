# Plan

Shield checks whether an AI reads the same facts in a scanned document that a person
sees on the page. This page records Step 0: is the idea worth building, and what could
go wrong? Checked on 29 December 2026.

## Has someone done it already?

Comparing a PDF's text layer with OCR of the picture is **not new**. Several tools and
papers do it. The question was whether anyone has published all three of these:

- (a) a public set of business scans with honest **and** changed text layers,
- (b) a trained model that separates honest OCR mistakes from changes that matter,
- (c) false-alarm results on real scans.

| Work | Compares the layers? | (a) | (b) | (c) |
|---|---|---|---|---|
| [CheckFile.ai](https://www.checkfile.ai/en-US/blog/hidden-text-layer-pdf-fraud-detection-ai) | Recommends it, no implementation shown | no | no | no |
| [PQPDF](https://pqpdf.com/pdf-reality-drift.php) | Yes, by word overlap per page | no | no | no. It gives a rate for the whole scanner, not for this check |
| [Multilayer Forensic Tampering Detection](https://arxiv.org/abs/2609.38252) | Yes, one of eight modules | private files | no, weighted rules | no |
| [hidden-text-detector](https://github.com/wppoland/hidden-text-detector) | No. An open issue describes this gap | no | no | no |
| [PhantomLint](https://arxiv.org/abs/2508.17884) | Yes, to find hidden orders | no | no | on papers made digitally, not scans |
| [CrackedPDFs](https://arxiv.org/abs/2607.19396) | No. Scans are out of scope | digital PDFs only | a detector for hidden orders | no |
| [ocr-decision-0.8b](https://huggingface.co/davanstrien/ocr-decision-0.8b) | Yes, with a vision model | no | partly: it finds missing or broken layers, not changed facts | no rate given |
| [Split-View PDFs](https://arxiv.org/abs/2606.15020) | No. It studies digital PDFs | digital PDFs only | no | on digital PDFs |
| [unmasker](https://github.com/osintshifu/unmasker) | Yes, with an option | no | no | no |
| [File ingestion divergences](https://arxiv.org/abs/2611.05806) | Office files only | no | no | Office files only |

**Result: go on.** We found nobody who published all three. That is what we found in one
day of searching. It doesn't prove that nobody has.

## Names and licences

- `shield-pdf` is free on PyPI and as a repo name. `shield` is taken.
- Everything Shield needs to run is under a permissive licence (MIT, BSD or Apache 2.0).
- `fpdf2` (LGPL) and Tesseract (Apache 2.0) are only needed to rebuild the test set.
- PyMuPDF (AGPL or paid) is not used. hidden-text-detector needs it, so it runs in its
  own environment, and only for the comparison.

## Main risks

1. **Honest mistakes in numbers can look exactly like small changes.** Real scans decide
   whether Shield is usable. Step 6 measures it.
2. **We make the changes ourselves.** A good score shows that Shield catches changes like
   ours. It says less about a real forger.
3. **Leaks.** If changed files differ from honest ones in some other way, the model learns
   that instead. Step 3 tests for it.
4. **AI apps may read the picture.** Then the trick doesn't work on them. Step 1
   measured it: Gemini 3.5 Flash-Lite wasn't fooled by the PDF or a picture, only by
   extracted text.
5. **OCR can be wrong too.** Shield reads every page twice and says so when it isn't sure.
