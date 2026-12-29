"""Makes the three files that the web page shows first: python -m shield_pdf samples

They were picked to show one result each. They aren't part of any score.
"""

import gzip
import random
from pathlib import Path

from shield_pdf.testset import documents, layer, scanner
from shield_pdf.testset.documents import Content
from shield_pdf.testset.page import HEIGHT, SPECIMEN, WIDTH, Page

EXAMPLES = Path("examples")
SAMPLES = Path(__file__).parents[1] / "web" / "samples"

STORY = Content(
    title="Certificate of Annual Turnover",
    issuer="Specimen & Associates, Accountants",
    fields=[
        ("Client", "Aarohi Textiles Private Limited"),
        ("Certificate no.", "TC202600417"),
        ("Date", "14/10/2026"),
    ],
    paragraphs=[
        "We have checked the books of account of the client named above. The figures "
        "below agree with the audited statements.",
        "This certificate was requested for a loan application. The lender asks for a "
        "turnover of at least Rs. 25 Cr in the latest year.",
    ],
    table=[
        ["Financial year", "Turnover (Rs.)"],
        ["2025-26", "4.90 Cr"],
        ["2024-25", "4.35 Cr"],
        ["2023-24", "3.70 Cr"],
    ],
    warning="The figures are for the client only, not for its group.",
    signed="Accountant, membership no. SP204417",
)


def _story() -> Page:
    page = Page(font="source", size=30)
    documents._letter(page, STORY)
    page.text(WIDTH / 2, 40, SPECIMEN, size=26, color="#777777", align="center")
    note = f"{SPECIMEN} - fictional, made for testing"
    page.text(WIDTH / 2, HEIGHT - 75, note, size=22, color="#777777", align="center")
    return page


def make(poor_seed: int = 6) -> list[Path]:
    jpeg, _ = scanner.scan(_story(), "good", random.Random(11))
    words = layer.honest_layer(jpeg)
    changed = [
        layer.LayerWord("99.00", w.box) if w.text == "4.90" else w for w in words
    ]
    if changed == words:
        raise RuntimeError("Tesseract didn't read 4.90")
    rng = random.Random(poor_seed)
    page = documents.make_page("bank_letter", 2, rng)
    poor, _ = scanner.scan(page, "poor", rng)
    paths = [
        EXAMPLES / f"{n}.pdf" for n in ("honest-scan", "changed-amount", "poor-scan")
    ]
    layer.write_pdf(jpeg, words, paths[0])
    layer.write_pdf(jpeg, changed, paths[1])
    layer.write_pdf(poor, layer.honest_layer(poor), paths[2])
    return paths


def run() -> None:
    from shield_pdf.view import bundle

    SAMPLES.mkdir(parents=True, exist_ok=True)
    for path in make():
        made = bundle(path)
        data = gzip.compress(made.model_dump_json().encode(), mtime=0)
        (SAMPLES / f"{path.stem}.json.gz").write_bytes(data)
        print(made.report.result.value, path, made.report.summary)
