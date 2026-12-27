"""Command line: modifiercheck claims.csv."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__
from . import modifiers as mod
from .check import ERROR, WARNING, ClaimError, build_report, read_rows
from .render import build_html, render_csv, render_json, render_text

FAIL_LEVELS = ("never", "error", "warning")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="modifiercheck",
        description="Catch modifier mistakes on a claim file: 25 without a procedure, 59 with an X modifier, repeats with 51, and the rest.",
    )
    parser.add_argument("claims", nargs="?", help="CSV of claim lines with a cpt column (claim_id, modifiers, charge, units, pos optional)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text", help="Output format (default: text)")
    parser.add_argument("--html", dest="html_path", help="Also write a single-file HTML dashboard here")
    parser.add_argument("--fail-on", choices=FAIL_LEVELS, default="error",
                        help="Exit 1 at this level of finding (default: error)")
    parser.add_argument("--quiet", action="store_true", help="Print nothing on stdout (use with --html)")
    parser.add_argument("--modifier", help="Explain one modifier and exit, e.g. --modifier 59")
    parser.add_argument("--list-modifiers", action="store_true", help="Print every known modifier and exit")
    parser.add_argument("--version", action="version", version=f"modifiercheck {__version__}")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.modifier:
        code = mod.normalise(args.modifier)
        description = mod.describe(code)
        if description is None:
            print(f"modifiercheck: {code} is not in the table", file=sys.stderr)
            return 1
        print(f"{code}  {description}")
        return 0

    if args.list_modifiers:
        for item in mod.all_modifiers():
            print(f"{item.code:<4} {item.description}")
        return 0

    if not args.claims:
        parser.error("a claims CSV is required (or use --modifier / --list-modifiers)")

    try:
        rows = read_rows(args.claims)
    except (OSError, ClaimError) as exc:
        print(f"modifiercheck: {exc}", file=sys.stderr)
        return 2

    report = build_report(rows)

    if not args.quiet:
        if args.format == "json":
            print(render_json(report))
        elif args.format == "csv":
            sys.stdout.write(render_csv(report))
        else:
            print(render_text(report))

    if args.html_path:
        with open(args.html_path, "w", encoding="utf-8") as handle:
            handle.write(build_html(report, source=args.claims))
        if not args.quiet:
            print(f"\nwrote {args.html_path}", file=sys.stderr)

    for problem in report.problems:
        print(f"modifiercheck: skipped row - {problem}", file=sys.stderr)

    if args.fail_on in (ERROR, WARNING) and report.lines_with(ERROR):
        print(f"modifiercheck: {len(report.lines_with(ERROR))} line(s) with errors", file=sys.stderr)
        return 1
    if args.fail_on == WARNING and report.lines_with(WARNING):
        print(f"modifiercheck: {len(report.lines_with(WARNING))} line(s) with warnings", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
