"""Scans one untrusted file in a process of its own, with a time limit. A bad PDF can
crash or freeze that process, but not the app."""

import json
import subprocess
import sys
from pathlib import Path

from shield_pdf.opening import MAX_SECONDS
from shield_pdf.report import Check, Report, Result


def scan_safely(path: Path, seconds: float = MAX_SECONDS) -> Report:
    command = [sys.executable, "-m", "shield_pdf", "scan", str(path), "--json"]
    try:
        done = subprocess.run(command, capture_output=True, timeout=seconds, check=True)
        return Report.model_validate(json.loads(done.stdout))
    except subprocess.TimeoutExpired:
        problem = f"It took longer than {seconds:.0f} seconds, so Shield stopped."
    except (subprocess.CalledProcessError, ValueError):
        problem = "The file made the reader crash."
    return Report(
        file=path.name,
        result=Result.LOOK,
        summary=f"Shield couldn't check this file. {problem}",
        findings=[],
        checks=[Check(name="Read the file", status="failed", note=problem)],
        pages=[],
        model="none",
    )
