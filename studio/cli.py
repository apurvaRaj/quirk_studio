"""`studio` command line."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__, doctor


def _cmd_doctor(args: argparse.Namespace) -> int:
    checks = doctor.run_checks()
    if args.json:
        print(json.dumps([c.as_dict() for c in checks], indent=2))
    else:
        print(doctor.format_table(checks))
    if args.strict and any(c.required and c.status != doctor.OK for c in checks):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="studio", description="Quirk Studio")
    ap.add_argument("--version", action="version", version=f"studio {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doctor", help="check the tools and machine this workflow needs")
    d.add_argument("--json", action="store_true", help="print the checks as JSON")
    d.add_argument("--strict", action="store_true", help="exit 1 if any required check is not ok")
    d.set_defaults(func=_cmd_doctor)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
