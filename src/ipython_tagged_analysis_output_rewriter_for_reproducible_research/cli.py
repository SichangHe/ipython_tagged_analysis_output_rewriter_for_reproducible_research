from __future__ import annotations

import argparse
import sys

from .rewriter import DEFAULT_LARGE_OUTPUT_DIR, DEFAULT_MAX_INLINE_CHARS, rewrite_script


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rewrite one tagged heredoc output block from stdin.",
    )
    parser.add_argument("script")
    parser.add_argument("tag")
    parser.add_argument("--max-inline-chars", type=int, default=DEFAULT_MAX_INLINE_CHARS)
    parser.add_argument("--large-output-dir", default=DEFAULT_LARGE_OUTPUT_DIR)
    args = parser.parse_args()
    output_path = rewrite_script(
        args.script,
        args.tag,
        sys.stdin.read(),
        max_inline_chars=args.max_inline_chars,
        large_output_dir=args.large_output_dir,
    )
    if output_path is not None:
        print(output_path)
