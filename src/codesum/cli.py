"""Command line interface for codesum."""

from __future__ import annotations

import argparse
import sys

from codesum.pack import pack_repository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate LLM context packs for .NET repositories.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    pack_parser = subparsers.add_parser("pack", help="Generate a code-summary XML document.")
    pack_parser.add_argument("--root", default=".", help="Repository root to scan.")
    pack_parser.add_argument("--out", default="code-summary.xml", help="Output path.")
    pack_parser.add_argument("--budget", type=int, default=8000, help="Approximate character budget.")
    pack_parser.add_argument("--include-glob", action="append", default=[], help="Additional include glob.")
    pack_parser.add_argument("--exclude-glob", action="append", default=[], help="Additional exclude glob.")
    pack_parser.add_argument("--format", choices=["xml", "md"], default="xml", help="Output format.")
    pack_parser.add_argument("--no-rank", action="store_true", help="Skip ranking and include all files.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "pack":
        pack_repository(
            root=args.root,
            out_path=args.out,
            budget=args.budget,
            include_globs=args.include_glob,
            exclude_globs=args.exclude_glob,
            fmt=args.format,
            no_rank=args.no_rank,
        )
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

