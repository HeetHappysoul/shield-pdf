"""The command line: python -m shield_pdf scan file.pdf"""

import argparse
import sys
from pathlib import Path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="shield-pdf", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="check one PDF")
    scan.add_argument("file", type=Path)
    scan.add_argument("--json", action="store_true", help="print the full report")
    args = parser.parse_args()

    if args.command == "scan":
        from shield_pdf.scan import scan as run

        if not args.file.is_file():
            parser.error(f"There is no file at {args.file}")
        report = run(args.file)
        print(report.model_dump_json(indent=2) if args.json else report.as_text())
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
