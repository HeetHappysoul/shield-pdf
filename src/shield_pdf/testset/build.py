"""Builds the whole test set: python -m shield_pdf build

Each base document becomes one honest PDF and one or more changed twins. The honest
file and its twins share the picture, the tools, the dates and the writing code, so
only the changed words can tell them apart.
"""

import hashlib
import json
import os
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from shield_pdf.testset import changes, documents, layer, scanner

VERSION = "1"
FOLDER = Path(os.environ.get("SHIELD_TESTSET", "var/testset"))
UNSEEN_KIND = "salary_slip"  # never in training or validation
UNSEEN_CHANGES = ("C3", "C7")  # never in training or validation

_TRAIN_TEMPLATES, _VALIDATION_TEMPLATE, _TEST_TEMPLATE = (0, 1, 2), 3, 4


@dataclass(frozen=True)
class Base:
    id: str
    split: str
    kind: str
    template: int
    quality: str
    seed: int
    changes: tuple[str, ...]


def plan() -> list[Base]:
    """The list of base documents. The same list comes out every time."""
    seen_kinds = [k for k in documents.KINDS_OF_DOCUMENT if k != UNSEEN_KIND]
    seen_changes = [c for c in changes.CHANGES if c not in UNSEEN_CHANGES]
    wanted = [
        (split, kind, template)
        for split, kinds, templates, copies in [
            ("train", seen_kinds, _TRAIN_TEMPLATES, 20),
            ("validation", seen_kinds, (_VALIDATION_TEMPLATE,), 30),
            ("test", documents.KINDS_OF_DOCUMENT, (_TEST_TEMPLATE,), 45),
        ]
        for copy in range(copies)
        for kind in kinds
        for template in templates
    ]
    bases, counts = [], {"train": 0, "validation": 0, "test": 0}
    for number, (split, kind, template) in enumerate(wanted):
        at = counts[split]
        counts[split] += 1
        if split == "test":
            # Walk through all pairs of document type and change evenly.
            which = (changes.CHANGES[(at + at // 9) % 9],)
        else:
            start = at * 3
            which = tuple(seen_changes[(start + n) % 7] for n in range(3))
        bases.append(
            Base(
                id=f"{number:04d}",
                split=split,
                kind=kind,
                template=template,
                quality=scanner.QUALITIES[(at // 6 + at) % 3],
                seed=1_000_000 + number,
                changes=which,
            )
        )
    return bases


def make(base: Base, folder: Path) -> list[dict]:
    """Write the honest file and its twins, and return one answer per file."""
    for attempt in range(20):
        rng = random.Random(base.seed * 100 + attempt)
        page = documents.make_page(base.kind, base.template, rng)
        jpeg, truth = scanner.scan(page, base.quality, rng)
        honest = layer.honest_layer(jpeg)
        if len(honest) < 0.5 * len(truth):
            continue  # Tesseract gave up, so there is no useful text layer
        versions: list[tuple[list, changes.Change | None]] = [(honest, None)]
        for kind in base.changes:
            if made := changes.change(kind, honest, truth, rng):
                versions.append(made)
        if len(versions) == 1 + len(base.changes):
            break
    else:
        raise RuntimeError(f"Could not make {base}")
    rng.shuffle(versions)  # so the file name doesn't say which one is honest
    paths = [folder / base.split / f"{base.id}-{x}.pdf" for x in "abcdefgh"]
    paths = paths[: len(versions)]
    for path, (words, _) in zip(paths, versions, strict=True):
        layer.write_pdf(jpeg, words, path)
    layer.same_size(paths)
    answers = []
    for path, (_, change) in zip(paths, versions, strict=True):
        answers.append(
            {
                "file": f"{base.split}/{path.name}",
                "base": base.id,
                "split": base.split,
                "document": base.kind,
                "template": base.template,
                "quality": base.quality,
                "change": change.as_dict() if change else None,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    return answers


def build(folder: Path = FOLDER, workers: int = 6) -> list[dict]:
    bases = plan()
    os.environ["OMP_THREAD_LIMIT"] = "1"  # one Tesseract thread for each worker
    with ProcessPoolExecutor(workers) as pool:
        answers = [
            answer
            for made in pool.map(make, bases, [folder] * len(bases), chunksize=8)
            for answer in made
        ]
    text = "\n".join(json.dumps(a) for a in answers) + "\n"
    (folder / "answers.jsonl").write_text(text, encoding="utf-8", newline="\n")
    about = {"version": VERSION, "files": len(answers), "bases": len(bases)}
    about["plan_example"] = asdict(bases[0])
    (folder / "about.json").write_text(
        json.dumps(about, indent=2), encoding="utf-8", newline="\n"
    )
    return answers


def load_answers(folder: Path = FOLDER) -> list[dict]:
    lines = (folder / "answers.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]
