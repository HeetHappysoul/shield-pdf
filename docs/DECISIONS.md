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
| 29 Dec 2026 | After blind test 1: "not available" against "available", a moved decimal point and a whole different word are caught by fixed rules | Blind test 1 missed 8 of 10 names and 8 of 10 meanings. A different word is only "needs a look", because old scans do this too |
| 29 Dec 2026 | A second blind set for the fixed version, and no third one | After a fix, the old files can't give a fair number. Testing again and again until the score looks good would make it worthless |
| 29 Dec 2026 | An honest file marked "serious" counts as a false alarm, even when its stored value is truly wrong | It is the stricter way to count. The other number is reported beside it |
| 29 Dec 2026 | The real-scan files and blind PDFs aren't in Git, only their hashes | The real ones belong to others, and the blind ones are 160 MB |
| 29 Dec 2026 | The route test uses Gemini 3.5 Flash-Lite for every file | Small and it worked. There is no 3.6 Flash-Lite for this key, and mixing models would make the table meaningless |
| 29 Dec 2026 | The README says that only systems with extracted text are fooled | Gemini repeated the changed value in 10 of 10 texts, but never from the PDF or a picture |
| 29 Dec 2026 | A file without any text is "needs a look", and a file without scans no longer says "the layers agree" | Nothing was compared, so the old sentence was wrong |
| 29 Dec 2026 | Pictures over 150 million pixels are refused | The largest that I found in the real scans has 34 million. Larger ones can fill the memory |
| 29 Dec 2026 | A Git hook checks every commit for keys before a push | A deleted key stays in the history, so checking only the current files isn't enough |
| 29 Dec 2026 | New web page: one page with a light that you move over it, in place of two pictures side by side | You see the difference in its place, and the page can be shown much larger. Banks check paper with ultraviolet light in the same way |
| 29 Dec 2026 | A small Starlette server and plain HTML, CSS and JavaScript replace Streamlit | Streamlit can't lay one picture over another and move it. Shield also needs far fewer packages now, and nothing has to be built |
| 29 Dec 2026 | The page may only load its own files (Content-Security-Policy), and text from a PDF is never used as HTML | The text comes from an untrusted file |
| 29 Dec 2026 | The logo is the lettering S.H.I.E.L.D, drawn from the page's own font with violet dots. The product name stays Shield | My choice. It is original lettering, with no artwork from anyone else |
| 29 Dec 2026 | A third blind test after all | I had written "no third one" for the same version. This is a new version with new files, and the older version ran on them too. All three results stay published |
| 29 Dec 2026 | Shield learns from the files of blind tests 1 and 2 | They can't give a fair score any more, and they have changes that my own files lack |
| 29 Dec 2026 | A table of digit slips, counted in honest scans only | Reading 1 as 4 was the most common slip by far. A change that looks like a typical slip is weaker evidence |
| 29 Dec 2026 | The model may look at the number of other mistakes on the page, but two tidy facts that differ always get "needs a look" | Without that rule, Shield said nothing about 97 of 291 amounts that I changed on real scans. With it, 25 |
| 29 Dec 2026 | Cut-offs from fixed limits: 10% of honest files serious, 33% a look | Easier to explain than "one false alarm costs as much as five misses". The scores no longer jump near the limit |
| 29 Dec 2026 | The real scans are not used for training | They stay a check on files that the model never learned from |
| 29 Dec 2026 | The logo is plain SHIELD, without the dots, in the page's own font. The I is violet, like the light | The version with dots looks like Marvel's name. This one can go public. It replaces the logo in the line above about lettering |
