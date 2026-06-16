from ipython_tagged_analysis_output_rewriter_for_reproducible_research import (
    rewrite_script,
)


SCRIPT = __file__


def w(tag: str, content: object) -> None:
    rewrite_script(SCRIPT, tag, content)


w("row_count", 42)

"""
42
"""
