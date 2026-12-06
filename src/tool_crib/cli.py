"""Command line: tool-crib demo | check LOG.csv."""

from __future__ import annotations

import argparse
from importlib import resources
from pathlib import Path

from tool_crib import __version__
from tool_crib.routine import Result, read_log, recurring, replay


def render(res: Result) -> str:
    lines = [f"  {f.rule} line {f.seq:>2}: {f.message}" for f in res.findings]
    lines.append(f"Duplicate purchases: {res.duplicate_purchases} of {res.purchases} purchases")
    lines.append(f"Time spent searching: {res.search_minutes:g} minutes")
    if res.open_checkouts:
        lines.append(f"Still checked out: {', '.join(res.open_checkouts)}")
    rec = recurring(res)
    if rec:
        lines.append(
            "Recurring, review the routine and training: " + ", ".join(f"{r} x{n}" for r, n in rec)
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tool-crib")
    parser.add_argument("--version", action="version", version=f"tool-crib {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="replay the bundled MODEL log")
    c = sub.add_parser("check", help="replay your own log (CSV)")
    c.add_argument("log", type=Path)
    args = parser.parse_args(argv)
    if args.command == "demo":
        with resources.as_file(
            resources.files("tool_crib").joinpath("examples/model_log.csv")
        ) as path:
            res = replay(read_log(path))
        print("MODEL data: an invented month in a small machine shop's tool crib.")
    else:
        res = replay(read_log(args.log))
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
