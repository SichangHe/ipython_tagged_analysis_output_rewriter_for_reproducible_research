"""Tagged heredoc output rewriting for plain-Python analysis workflows."""

from .rewriter import (
    DEFAULT_LARGE_OUTPUT_DIR as DEFAULT_LARGE_OUTPUT_DIR,
    DEFAULT_MAX_INLINE_CHARS as DEFAULT_MAX_INLINE_CHARS,
    rewrite_script as rewrite_script,
)
