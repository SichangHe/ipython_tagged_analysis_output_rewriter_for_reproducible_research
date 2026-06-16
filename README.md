# ipython_tagged_analysis_output_rewriter_for_reproducible_research

Plain-Python analysis scripts can keep notebook-like cached output blocks
without hidden notebook state. The package rewrites the triple-quoted block
following one tagged output call.

## usage

```python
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
```

The CLI reads replacement content from stdin:

```sh
printf 'new report\n' | rewrite-analysis-output analysis.py row_count
```

## rules

- tags must be strict snake_case
- each tag must appear exactly once in the script
- the cached output block is a triple-double-quoted heredoc
- outputs larger than `--max-inline-chars` are written to a side file and the
  heredoc stores a pointer

## public extraction boundary

DW1-specific analysis runners, paths, and cohort names are excluded. The core
rewriter is stdlib-only.
