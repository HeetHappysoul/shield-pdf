# The test set

720 made-up business pages, saved as 2,340 scanned PDFs. Each page exists as an honest
scan and as one or three "twins", where one fact in the invisible text layer was changed
and the picture was left alone.

Everything is fictional and carries the words SYNTHETIC SPECIMEN. There are no real
people, companies, emblems, signatures or QR codes. The IDs can't belong to anyone: for
example, every PAN has X as its fourth letter, which real ones never have.

## How one file is made

1. Draw a page. Six document types, five layouts and wordings for each.
2. Turn it into a scan: tilt, blur, noise, shadow, JPEG, and sometimes a stamp, a
   scribble or a fold line. Three qualities: good, average, poor.
3. Read the scan with Tesseract and store its words, mistakes included. That is what a
   scanner app does, so this is the honest file.
4. For a twin, change one fact in the stored words only. The PDF is then built by the
   same code, with the same date and the same file size.

Shield itself reads pages with another OCR program (RapidOCR). If both used the same one,
the test would be too easy.

## The nine changes

| | Change | Example |
|---|---|---|
| C1 | Amount | 4.90 becomes 99.00 |
| C2 | Small amount change | 8,532 becomes 8,632 |
| C3 | Unit | Lakh becomes Crore |
| C4 | Date or year | 31/03/2026 becomes 31/03/2027 |
| C5 | ID | one character of a GSTIN or account number |
| C6 | Name | one word of a company name |
| C7 | Meaning | "not eligible" becomes "eligible" |
| C8 | Added line | stored text where the paper is blank |
| C9 | Missing line | a printed warning that isn't stored |

## The splits

| Part | Pages | Files | Layouts |
|---|---|---|---|
| Training | 300 | 1,200 | 1 to 3 |
| Validation | 150 | 600 | 4 |
| Test | 270 | 540 | 5 |

A page and its twins always stay in the same part. Salary slips, unit changes (C3) and
meaning changes (C7) appear only in the test part.

## Checks for leaks

- A model that sees only file facts (size, dates, number of parts and so on) can't tell
  twins apart: 0.53, where 0.5 is guessing. The first version gave 0.81, because changed
  files had a slightly different size. That is why the files are padded.
- Trained on shuffled answers, the model also guesses: 0.46 on average over 40 tries.

## Rebuild it

You need Tesseract's English data file in `var/tessdata/`
([eng.traineddata](https://github.com/tesseract-ocr/tessdata_fast)). Tesseract itself
comes with the Python packages.

```
uv sync
uv run shield-pdf build
uv run shield-pdf leaks
```

## Limits

- I made the changes with a program. A real forger may do something else.
- The pages are simpler than many real ones, and the damage from scanning is simulated.
- All text is English. The amounts, dates and IDs follow Indian styles.
- Tesseract stands in for every scanner app. Others make other mistakes.

## The other two sets

- **Blind set** (`blind/`): made by a separate AI agent that never saw this code or its
  results. See `blind/README.md`.
- **Real scans** (`data/real_scans.csv`): 225 public documents with someone else's text
  layer. Only the web address, file hash and page numbers are published here, not the
  files.

## Licence

MIT, like the code.
