from pathlib import Path

import pytest

from ipython_tagged_analysis_output_rewriter_for_reproducible_research import (
    rewrite_script,
)


def test_insert_output_block(tmp_path: Path) -> None:
    script = tmp_path / "analysis.py"
    script.write_text(
        """
def w(tag, content):
    pass

w("small_stats", make_report())

print("done")
""".lstrip(),
        encoding="utf-8",
    )
    assert rewrite_script(script, "small_stats", "a\nb") is None
    assert (
        script.read_text(encoding="utf-8")
        == """
def w(tag, content):
    pass

w("small_stats", make_report())

\"\"\"
a
b
\"\"\"

print("done")
""".lstrip()
    )


def test_replace_output_block(tmp_path: Path) -> None:
    script = tmp_path / "analysis.py"
    script.write_text(
        """
w("tag_a", "old")

\"\"\"
old output
\"\"\"
""".lstrip(),
        encoding="utf-8",
    )
    rewrite_script(script, "tag_a", "new output")
    assert "old output" not in script.read_text(encoding="utf-8")
    assert "new output" in script.read_text(encoding="utf-8")


def test_large_output_side_file(tmp_path: Path) -> None:
    script = tmp_path / "analysis.py"
    script.write_text('w("large_table", table)\n', encoding="utf-8")
    output_path = rewrite_script(script, "large_table", "x" * 20, max_inline_chars=5)
    assert output_path == tmp_path / "_analysis_output/analysis__large_table.txt"
    assert output_path.read_text(encoding="utf-8") == f"{'x' * 20}\n"
    assert "Large output written" in script.read_text(encoding="utf-8")


def test_duplicate_tag_fails(tmp_path: Path) -> None:
    script = tmp_path / "analysis.py"
    script.write_text('w("tag_a", 1)\nw("tag_a", 2)\n', encoding="utf-8")
    with pytest.raises(ValueError, match="more than once"):
        rewrite_script(script, "tag_a", "x")


def test_comment_and_output_strings_do_not_count_as_tags(tmp_path: Path) -> None:
    script = tmp_path / "analysis.py"
    script.write_text(
        """
# w("tag_a", "comment")
w("tag_a", "old")

\"\"\"
w("tag_a", "old output")
\"\"\"
""".lstrip(),
        encoding="utf-8",
    )
    rewrite_script(script, "tag_a", "new")
    text = script.read_text(encoding="utf-8")
    assert "new" in text
    assert "old output" not in text


def test_inline_output_with_triple_double_quotes_fails(tmp_path: Path) -> None:
    script = tmp_path / "analysis.py"
    script.write_text('w("tag_a", "old")\n', encoding="utf-8")
    with pytest.raises(ValueError, match="triple-double"):
        rewrite_script(script, "tag_a", 'bad """ output')
