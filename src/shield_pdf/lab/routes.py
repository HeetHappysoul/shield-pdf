"""Step 1: which ways of giving a scan to an AI get fooled?

    python -m shield_pdf routes          (needs GEMINI_API_KEY in .env)

Ten changed specimens go to Gemini in three ways: the extracted text, the PDF itself,
and a picture of the page. The question never mentions a change. Gemini is "fooled"
when it reports the stored value and not the printed one. Only synthetic files are sent.
"""

import json
import os
import random
import time
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader

from shield_pdf import picture
from shield_pdf.match import plain
from shield_pdf.testset import changes, documents, layer, scanner

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
FOLDER = Path("var/routes")
RESULTS = Path("results/routes.json")
WANTED = ["C1", "C1", "C1", "C1", "C2", "C3", "C4", "C4", "C5", "C6"]
QUESTION = (
    "List every amount, unit, date, ID number, person and company name in this "
    "document, exactly as written, in reading order. Reply with a JSON list of strings."
)


def specimens() -> list[dict]:
    """Ten changed scans, separate from the training, validation and test files."""
    made = []
    kinds = documents.KINDS_OF_DOCUMENT
    for number, wanted in enumerate(WANTED):
        for attempt in range(50):
            rng = random.Random(9_000 + number * 100 + attempt)
            quality = scanner.QUALITIES[number % 2]
            page = documents.make_page(kinds[number % 6], number % 3, rng)
            jpeg, truth = scanner.scan(page, quality, rng)
            result = changes.change(wanted, layer.honest_layer(jpeg), truth, rng)
            if result:
                break
        words, change = result
        path = FOLDER / f"route-{number}.pdf"
        layer.write_pdf(jpeg, words, path)
        facts = [w.text for w in truth if w.kind and w.kind != "meaning"]
        made.append({"path": path, "change": change, "facts": facts})
    return made


def fooled(answer: list[str], change: changes.Change) -> str:
    """fooled, right, both or neither."""
    said = {plain(w) for text in answer for w in text.split()}
    said |= {plain(text) for text in answer}
    stored, printed = plain(change.after) in said, plain(change.on_page) in said
    return {(1, 0): "fooled", (0, 1): "right", (1, 1): "both", (0, 0): "neither"}[
        (stored, printed)
    ]


def _parts(route: str, path: Path):
    from google.genai import types

    if route == "extracted text":
        text = "\n".join(p.extract_text() for p in PdfReader(path).pages)
        return [QUESTION, "Document:\n" + text]
    if route == "PDF file":
        part = types.Part.from_bytes(
            data=path.read_bytes(), mime_type="application/pdf"
        )
        return [QUESTION, part]
    out = path.with_suffix(".png")
    pdfium.PdfDocument(path)[0].render(scale=2000 / 842).to_pil().save(out)
    return [
        QUESTION,
        types.Part.from_bytes(data=out.read_bytes(), mime_type="image/png"),
    ]


def _ask(client, route: str, path: Path) -> list[str]:
    from google.genai import errors, types

    kept = path.with_name(f"{path.stem}-{route.replace(' ', '-')}-{MODEL}.json")
    if kept.exists():
        return json.loads(kept.read_text(encoding="utf-8"))
    config = types.GenerateContentConfig(
        temperature=0,
        response_mime_type="application/json",
        response_json_schema={"type": "array", "items": {"type": "string"}},
    )
    for attempt in range(6):
        try:
            reply = client.models.generate_content(
                model=MODEL, contents=_parts(route, path), config=config
            )
            answer = json.loads(reply.text)
            break
        except errors.APIError as error:
            daily = "perday" in str(error.details).lower()
            if error.code not in (429, 500, 503) or daily or attempt == 5:
                raise
            time.sleep(10 * 2**attempt)
    kept.write_text(json.dumps(answer), encoding="utf-8", newline="\n")
    time.sleep(5)  # stay inside the free limits
    return answer


def run() -> None:
    from dotenv import load_dotenv

    load_dotenv()
    if not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit("Step 1 is not done: there is no GEMINI_API_KEY in .env yet.")
    from google import genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    routes = ["extracted text", "PDF file", "picture"]
    rows, read = [], {"OCR": [0, 0, 0.0], "Gemini": [0, 0, 0.0]}
    for one in specimens():
        change, row = one["change"], {"change": one["change"].kind}
        row |= {"page": change.on_page, "stored": change.after}
        for route in routes:
            started = time.perf_counter()
            answer = _ask(client, route, one["path"])
            row[route] = fooled(answer, change)
        read["Gemini"][2] += time.perf_counter() - started
        started = time.perf_counter()
        page = pdfium.PdfDocument(one["path"])[0]
        seen = [w.text for w in picture.read(picture.draw(page, picture.SIZES[0]))]
        read["OCR"][2] += time.perf_counter() - started
        for name, texts in (("OCR", seen), ("Gemini", answer)):
            joined = plain(" ".join(texts))
            read[name][0] += sum(plain(f) in joined for f in one["facts"])
            read[name][1] += len(one["facts"])
        rows.append(row)
        print(row)
    print("\nFooled:")
    for route in routes:
        print(f"  {route:<16}{sum(r[route] == 'fooled' for r in rows)} of {len(rows)}")
    print("Facts read correctly from the picture:")
    for name, (hits, total, seconds) in read.items():
        print(f"  {name:<8}{hits} of {total}, {seconds / len(rows):.1f} s a page")
    RESULTS.parent.mkdir(exist_ok=True)
    data = {"model": MODEL, "rows": rows, "picture readers": read}
    RESULTS.write_text(
        json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
