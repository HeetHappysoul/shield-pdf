"""The command line: python -m shield_pdf scan file.pdf"""

import argparse
import sys
import threading
import webbrowser
from pathlib import Path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="shield-pdf", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="check one PDF")
    scan.add_argument("file", type=Path)
    scan.add_argument("--json", action="store_true", help="print the full report")
    inner = commands.add_parser("bundle", help="used by the web page")
    inner.add_argument("file", type=Path)
    web = commands.add_parser("web", help="open the web page on this computer")
    web.add_argument("--port", type=int, default=8501)
    web.add_argument("--no-open", action="store_true", help="don't open the browser")
    for name, meaning in _LAB.items():
        lab = commands.add_parser(name, help=meaning)
        if name == "false-alarms":
            lab.add_argument("which", choices=["practice", "first", "fresh"])
        elif name in ("blind", "compare"):
            lab.add_argument("folder", type=Path, help="files plus answers.json")
        elif name == "covered":
            lab.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()

    if args.command == "scan":
        from shield_pdf.scan import scan as run

        if not args.file.is_file():
            parser.error(f"There is no file at {args.file}")
        report = run(args.file)
        print(report.model_dump_json(indent=2) if args.json else report.as_text())
        return 0
    if args.command == "bundle":
        from shield_pdf.view import bundle

        print(bundle(args.file).model_dump_json())
        return 0
    if args.command == "web":
        return _web(args.port, not args.no_open)
    _lab(args)
    return 0


def _web(port: int, show: bool) -> int:
    import uvicorn

    from shield_pdf.web.server import app

    address = f"http://127.0.0.1:{port}"
    print(f"Shield is at {address}. Press Ctrl+C to stop it.")
    if show:
        threading.Timer(1.0, webbrowser.open, [address]).start()
    # 127.0.0.1 means that no other computer can reach the page.
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    return 0


_LAB = {
    "build": "make the synthetic test set (needs Tesseract's English data)",
    "samples": "make the three example files for the web page",
    "leaks": "check that nothing but the words gives the changes away",
    "planted": "change one amount on real scans and see if Shield notices",
    "train": "train the model and choose the cut-offs",
    "evaluate": "print and save every score on the test files",
    "routes": "test which ways of reading a PDF fool Gemini (needs a key in .env)",
    "real-scans": "download the public scans in data/real_scans.csv",
    "false-alarms": "run Shield on one set of the public scans",
    "blind": "score the blind files that were made by a separate agent",
    "covered": "score normal PDFs with a covered fact",
    "speed": "measure the seconds a page on this computer",
    "compare": "run hidden-text-detector on the same files",
}


def _lab(args: argparse.Namespace) -> None:
    """Commands for rebuilding the results. They need `uv sync --group data`."""
    command = args.command
    if command == "build":
        from shield_pdf.testset import build

        print(len(build.build()), "files written to", build.FOLDER)
    elif command == "samples":
        from shield_pdf.testset import samples

        samples.run()
    elif command == "leaks":
        from shield_pdf.lab import leaks

        leaks.run()
    elif command == "train":
        from shield_pdf.lab import train

        train.run()
    elif command == "evaluate":
        from shield_pdf.lab import evaluate

        evaluate.run()
    elif command == "routes":
        from shield_pdf.lab import routes

        routes.run()
    elif command == "real-scans":
        from shield_pdf.lab import real_scans

        real_scans.download()
    elif command == "false-alarms":
        from shield_pdf.lab import false_alarms

        false_alarms.run(args.which)
    elif command == "blind":
        from shield_pdf.lab import evaluate

        if args.folder.name.startswith("hidden"):
            evaluate.hidden_orders(args.folder)
        else:
            evaluate.blind(args.folder)
    elif command == "planted":
        from shield_pdf.lab import planted

        planted.run()
    elif command == "covered":
        from shield_pdf.lab import covered

        covered.run(args.folder)
    elif command == "speed":
        from shield_pdf.lab import speed_test

        speed_test.run()
    elif command == "compare":
        from shield_pdf.lab import other_tool

        other_tool.run(args.folder)


if __name__ == "__main__":
    raise SystemExit(main())
