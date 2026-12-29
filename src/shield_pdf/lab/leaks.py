"""Leak checks: can anything except the words tell changed files from honest ones?

python -m shield_pdf leaks
"""

import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from pypdf import PdfReader
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict

from shield_pdf.testset import build


def check_splits(answers: list[dict]) -> list[str]:
    """Problems with the way the files are divided. An empty list is good."""
    problems = []
    where = defaultdict(set)
    for a in answers:
        where[("base", a["base"])].add(a["split"])
        where[("template", a["document"], a["template"])].add(a["split"])
        change = a["change"]["kind"] if a["change"] else None
        if a["split"] != "test":
            if a["document"] == build.UNSEEN_KIND:
                problems.append(f"{a['file']} shows the unseen document type")
            if change in build.UNSEEN_CHANGES:
                problems.append(f"{a['file']} shows the unseen change {change}")
    problems += [f"{key} is in {s}" for key, s in where.items() if len(s) > 1]
    return problems


def file_clues(path: Path) -> list[float]:
    """Everything about a file that isn't its words: size, dates and structure."""
    data = path.read_bytes()
    reader = PdfReader(path)
    about = reader.metadata or {}
    return [
        len(data),
        len(reader.xref_objStm) + sum(len(v) for v in reader.xref.values()),
        data.count(b" obj"),
        data.count(b"stream"),
        len(str(about.get("/Producer", ""))),
        len(str(about.get("/CreationDate", ""))),
        len(re.findall(rb"/Filter", data)),
        ord(path.stem[-1]),
    ]


def metadata_score(folder: Path, answers: list[dict]) -> tuple[float, int]:
    """Train a strong model on file facts only. 0.5 means that it is guessing.

    Each fact is measured against the average of the same base, because a twin differs
    from its honest file by a few bytes while two bases differ by thousands.
    """
    use = [a for a in answers if a["split"] == "test"]
    rows = np.array([file_clues(folder / a["file"]) for a in use], dtype=float)
    base = np.array([a["base"] for a in use])
    truth = np.array([a["change"] is not None for a in use])
    for one in np.unique(base):
        rows[base == one] -= rows[base == one].mean(axis=0)
    model = HistGradientBoostingClassifier(max_iter=60, random_state=0)
    guess = cross_val_predict(
        model, rows, truth, groups=base, cv=GroupKFold(5), method="predict_proba"
    )[:, 1]
    return float(roc_auc_score(truth, guess)), len(use)


def run() -> None:
    answers = build.load_answers()
    problems = check_splits(answers)
    print("Problems with the splits:", problems or "none")
    score, files = metadata_score(build.FOLDER, answers)
    print(f"Telling twins apart by file facts only: {score:.2f} on {files} files.")
    print("0.5 is guessing. The shuffled-answers check is part of `train`.")
