# Decisions

Small choices, and why. Newest at the bottom.

| Date | Choice | Why |
|---|---|---|
| 29 Dec 2026 | Tesseract through the `tesserocr` package | It installs like any Python package. No installer or admin rights needed |
| 29 Dec 2026 | Python 3.13 | Every package has a Windows build for it, and it runs on this PC |
| 29 Dec 2026 | Twins are padded to the same file size | File size alone told changed files apart (0.81 against 0.50 for guessing). After padding it is 0.53 |
| 29 Dec 2026 | OCR reads each page at two sizes, 2000 and 1500 pixels, and finds the text on a 1280 pixel copy | A reading that changes with the size can't be trusted. The smaller copy was faster and missed 9 words instead of 18 on three pages |
| 29 Dec 2026 | Logistic regression, not boosted trees | On validation files both catch about the same number at the same number of false alarms. The simpler one can be explained on one page |
| 29 Dec 2026 | A missing line is "needs a look" at most | Scanners also skip whole lines, and the two cases look the same |
| 29 Dec 2026 | The first score on the test files was bad (57 of 270 serious), and it stays in `results/test_first_look.json` | The test layout has dotted lines, which the scanner stored as junk words. Two clues about page noise made the model doubt real changes. They were removed. Every later score on these files is a second look, so the blind test is the number to trust |
| 29 Dec 2026 | Two fixed rules on top of the model: a lone "not" is gone, or one real unit became another | The model never saw these changes in training, and no honest training or validation page has them |
| 29 Dec 2026 | If most of a page doesn't line up, nothing on it is "serious" | On old scans the whole text layer can sit in the wrong place, so an empty spot proves nothing |
| 29 Dec 2026 | The cut-offs come from a trade-off: one false alarm costs as much as five missed "serious" marks | A fixed limit of 2% landed on a cliff, where a small step halved the catches |
| 29 Dec 2026 | 100 more real scans, collected after the fixes | The first 100 showed mistakes that I then fixed, so they can't give the published number |
| 29 Dec 2026 | The program asks Windows not to slow it down | Windows kept it on the slow cores, and one reading took 29 seconds instead of 4 to 5 |
