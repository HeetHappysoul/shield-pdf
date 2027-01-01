"""Scores Shield on normal PDFs in which one fact is covered by another value.

python -m shield_pdf covered            compare two ways to fix the gap
python -m shield_pdf covered FOLDER     score a folder with an answers.json
"""

import json
import os
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pypdfium2.raw as raw

from shield_pdf import match, picture, scan
from shield_pdf.report import Result

WAYS = ("whole page", "areas only")
_COVERS = [raw.FPDF_PAGEOBJ_IMAGE, raw.FPDF_PAGEOBJ_PATH, raw.FPDF_PAGEOBJ_SHADING]


# --- The other fix that I tried: read only the areas under pictures and shapes ---


def _areas(page, words) -> list[tuple]:
    wide, tall = page.get_size()
    places = [o.get_bounds() for o in page.get_objects(filter=_COVERS, max_depth=6)]
    for at in range(raw.FPDFPage_GetAnnotCount(page)):
        note, box = raw.FPDFPage_GetAnnot(page, at), raw.FS_RECTF()
        raw.FPDFAnnot_GetRect(note, box)
        raw.FPDFPage_CloseAnnot(note)
        low, high = sorted((box.bottom, box.top))
        places.append((box.left, low, box.right, high))
    edge, areas = 0.012, []
    for left, low, right, high in places:
        area = (left / wide, 1 - high / tall, right / wide, 1 - low / tall)
        area = tuple(
            min(1.0, max(0.0, v + (-edge if at < 2 else edge)))
            for at, v in enumerate(area)
        )
        if any(_touch(area, w.box) for w in words):
            while near := next((a for a in areas if _touch(a, area)), None):
                areas.remove(near)
                area = (*map(min, near[:2], area[:2]), *map(max, near[2:], area[2:]))
            areas.append(area)
    return areas


def _touch(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _read_area(drawn, area) -> list[picture.SeenWord]:
    height, width = drawn.shape[:2]
    left, top = int(area[0] * width), int(area[1] * height)
    part = drawn[top : int(area[3] * height), left : int(area[2] * width)].copy()
    tall, wide = part.shape[:2]
    return [
        picture.SeenWord(
            w.text,
            (
                (left + w.box[0] * wide) / width,
                (top + w.box[1] * tall) / height,
                (left + w.box[2] * wide) / width,
                (top + w.box[3] * tall) / height,
            ),
            w.sure,
            w.line,
        )
        for w in picture.read(part)
    ]


def _differences_in_areas(page, words, typed=False):
    areas = _areas(page, words)
    words = [w for w in words if any(_touch(a, w.box) for a in areas)]
    drawn = [picture.draw(page, size) for size in picture.SIZES]
    first, second = ([w for a in areas for w in _read_area(d, a)] for d in drawn)
    return scan.clue_up(match.compare(words, first, second, typed), drawn[0])


# --- Scoring ---


def _one_file(job: tuple[Path, dict, str]) -> dict:
    folder, answer, way = job
    os.environ.setdefault("SHIELD_THREADS", "4")
    if way == "areas only":
        scan.differences = _differences_in_areas
    started = time.perf_counter()
    report = scan.scan(folder / answer["file"])
    findings = report.findings
    if answer["changed"]:  # only a mark on the right place counts
        page, box = answer.get("page") or 1, answer["box"]
        findings = [f for f in findings if f.page == page and _touch(f.box, box)]
    levels = {f.level for f in findings}
    return {
        "file": answer["file"],
        "group": answer.get("group") or ("changed" if answer["changed"] else "honest"),
        "how": answer["how"],
        "fact": answer.get("fact", ""),
        "changed": answer["changed"],
        "serious": Result.SERIOUS in levels,
        "flagged": bool(levels),
        "result": report.result.value,
        "seconds": round((time.perf_counter() - started) / len(report.pages or [1]), 2),
        "found": [
            f"{f.level.value}: page {f.page}, “{f.on_page}” | “{f.stored}”"
            for f in report.findings[:6]
        ],
    }


def score(folder: Path, way: str = WAYS[0]) -> dict:
    """Every number is [marked serious, serious or needs a look, files]."""
    answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(4) as pool:
        files = list(pool.map(_one_file, [(folder, a, way) for a in answers]))
    data = {"changed": defaultdict(_zero), "honest": defaultdict(_zero)}
    for row in files:
        part = data["changed" if row["changed"] else "honest"]
        fact = f"fact: {row['fact']}" if row["changed"] else None
        kind = row["group"] if "group" in answers[0] else row["how"]
        for key in ("all", kind, fact):
            if key:
                part[key][0] += row["serious"]
                part[key][1] += row["flagged"]
                part[key][2] += 1
    return {**data, "files": files}


def _zero() -> list[int]:
    return [0, 0, 0]


def show(data: dict) -> None:
    for part in ("changed", "honest"):
        for key, (serious, flagged, files) in sorted(data[part].items()):
            print(f"  {part:<8}{key:<28}{serious:>4} serious{flagged:>5} any{files:>5}")


def save(data, name: str) -> None:
    path = Path("results") / f"{name}.json"
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    print("Saved to", path)


def run(folder: Path | None) -> None:
    if folder:
        data = score(folder)
        show(data)
        save(data, folder.name)
        return
    from shield_pdf.testset import normal

    normal.build(normal.FOLDER, each=12, each_honest=6, first_seed=701)
    results = {}
    for way in WAYS:
        print(way)
        results[way] = score(normal.FOLDER, way)
        show(results[way])
    save(results, "covered_fixes")
