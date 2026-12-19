"""CLI: envkey-diff LEFT RIGHT [--show-same] [--keys-only] [--strict]."""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from envkey_diff.compare import compare_env_files
from envkey_diff.dotenv import read_env_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envkey-diff",
        description=(
            "Compare two .env files by key and value drift without printing "
            "any secret. Values are shown only as a shape and a short fingerprint."
        ),
    )
    parser.add_argument("left", help="the reference env file, e.g. .env.example")
    parser.add_argument("right", help="the env file to check, e.g. .env")
    parser.add_argument(
        "--show-same", action="store_true", help="also list keys that are identical"
    )
    parser.add_argument(
        "--keys-only",
        action="store_true",
        help="compare key sets only; do not look at values at all",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when there is any drift (useful in CI)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        left = read_env_file(args.left)
    except OSError as exc:
        print(f"cannot read {args.left}: {exc.strerror}", file=sys.stderr)
        return 2

    try:
        right = read_env_file(args.right)
    except OSError as exc:
        print(f"cannot read {args.right}: {exc.strerror}", file=sys.stderr)
        return 2

    result = compare_env_files(left, right, compare_values=not args.keys_only)

    lines = result.render(show_same=args.show_same)
    if lines:
        print("\n".join(lines))
    print(result.summary(), file=sys.stderr)

    if args.strict and not result.clean:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
