"""Command-line interface for Cutline."""

from __future__ import annotations

import argparse
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cutline",
        description="Reviewable rough cuts for Korean talking-head videos.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze", help="Analyze a video and create plan.json")
    analyze.add_argument("input", type=Path)
    analyze.add_argument("--preset", choices=["lecture", "interview", "vlog"], default="lecture")
    analyze.add_argument("--model", default="small")
    analyze.add_argument("--out", type=Path, default=Path("out"))

    render = subparsers.add_parser("render", help="Render a preview from plan.json")
    render.add_argument("plan", type=Path)
    render.add_argument("--out", type=Path, default=Path("out/preview.mp4"))

    export = subparsers.add_parser("export", help="Export captions and editor timelines")
    export.add_argument("plan", type=Path)
    export.add_argument("--export", choices=["all", "premiere", "resolve", "captions"], default="all")
    export.add_argument("--out", type=Path, default=Path("out"))

    roughcut = subparsers.add_parser("roughcut", help="Analyze, render, and export in one run")
    roughcut.add_argument("input", type=Path)
    roughcut.add_argument("--preset", choices=["lecture", "interview", "vlog"], default="lecture")
    roughcut.add_argument("--model", default="small")
    roughcut.add_argument("--export", choices=["all", "premiere", "resolve", "captions"], default="all")
    roughcut.add_argument("--out", type=Path, default=Path("out"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    print(f"cutline {args.command}: MVP pipeline is not implemented yet.")
    print("See docs/roadmap.md for the implementation plan.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
