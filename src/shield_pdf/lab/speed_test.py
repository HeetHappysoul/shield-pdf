"""How long does one page take on this computer?

python -m shield_pdf speed
"""

import json
import platform
from pathlib import Path
from statistics import median

from shield_pdf.scan import scan
from shield_pdf.testset import build


def run(files: int = 30) -> None:
    answers = [a for a in build.load_answers() if a["split"] == "validation"]
    chosen = answers[:: len(answers) // files][:files]
    scan(build.FOLDER / chosen[0]["file"])  # the first scan also loads the OCR models
    seconds = [
        page.seconds
        for answer in chosen
        for page in scan(build.FOLDER / answer["file"]).pages
    ]
    data = {
        "pages": len(seconds),
        "middle, seconds a page": median(seconds),
        "slowest": max(seconds),
        "computer": f"{platform.processor()}, no graphics card used",
    }
    print(data)
    text = json.dumps(data, indent=1) + "\n"
    Path("results/speed.json").write_text(text, encoding="utf-8", newline="\n")
