# ipython_tagged_analysis_output_rewriter_for_reproducible_research

Purpose: extract DW1's tagged-output rewriter for notebook-like analysis scripts
that remain plain Python files.

Original DW1 sources:

- `../dw1/src/degentweb/data_analysis_rewrite.py`
- `../dw1/scripts/run_webis_analysis_ipython.py`
- examples in `../dw1/src/degentweb/classifying/*_analysis.py`

Initial contents to extract:

- `rewrite_script(script, tag, content, ...)`
- CLI wrapper for updating one tag
- optional IPython runner with timeout/watchdog support
- golden-file tests for insertion, replacement, large-output spill, and syntax
  edge cases

Dependencies:

- stdlib for the core rewriter
- optional `ipython`

Extraction notes:

- keep tag format strict snake_case
- reject duplicate tags loudly
- preserve line endings
- document the convention: a `w(tag, content)` call is followed by its cached
  triple-quoted output block

