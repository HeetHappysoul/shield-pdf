"""Runs hidden-text-detector on the same blind files, for comparison.

    python -m shield_pdf compare FOLDER

https://github.com/wppoland/hidden-text-detector (MIT) looks for hidden text. It wasn't
built to compare a scan with its text layer, so it isn't expected to find changed facts.
It needs PyMuPDF, so it lives in an environment of its own. SHIELD_OTHER_TOOL is the
folder that holds `.venv` and `hidden-text-detector`.
"""

import json
import os
import subprocess
from pathlib import Path

from shield_pdf.lab.scores import show

PLACE = Path(os.environ.get("SHIELD_OTHER_TOOL", "../shield-compare"))
BAD = ("CRITICAL", "WARNING")


def run(folder: Path) -> None:
    answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
    python = next(PLACE.glob(".venv/*/python*"))
    script = PLACE / "hidden-text-detector" / "scripts" / "scan.py"
    flagged = {}
    for start in range(0, len(answers), 40):
        files = [str(folder / a["file"]) for a in answers[start : start + 40]]
        command = [str(python), "-W", "ignore", str(script), "--json", *files]
        done = subprocess.run(command, capture_output=True, encoding="utf-8")
        for path, found in json.loads(done.stdout).items():
            kinds = sorted({f["type"] for f in found if f["severity"] in BAD})
            flagged[Path(path).name] = kinds
    changed = [a for a in answers if a.get("change") or a.get("hidden")]
    honest = [a for a in answers if a not in changed]
    data = {
        "bad files flagged": (
            sum(bool(flagged[a["file"]]) for a in changed),
            len(changed),
        ),
        "honest files flagged": (
            sum(bool(flagged[a["file"]]) for a in honest),
            len(honest),
        ),
    }
    for name, value in data.items():
        print(f"  {name:<24}{show(*value)}")
    text = json.dumps({**data, "flags": flagged}, indent=1) + "\n"
    save_as = Path(f"results/{folder.name}_hidden_text_detector.json")
    save_as.write_text(text, encoding="utf-8", newline="\n")
