from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path
from typing import Final


DEFAULT_MAX_INLINE_CHARS: Final = 16_000
DEFAULT_LARGE_OUTPUT_DIR: Final = "_analysis_output"
_TAG_RE: Final = re.compile(r"^[a-z][a-z0-9_]*$")
_HEREDOC_START_RE: Final = re.compile(r'^[rRuUfF]{0,2}"""')


def _resolve_script_path(script: str | Path) -> Path:
    script_path = Path(script)
    return script_path if script_path.is_absolute() else Path.cwd() / script_path


def _validate_tag(tag: str) -> str:
    normalized_tag = tag.strip()
    if _TAG_RE.fullmatch(normalized_tag) is None:
        raise ValueError("`tag` must be snake_case.")
    return normalized_tag


def _normalize_text(content: object) -> str:
    content_text = str(content)
    return content_text[:-1] if content_text.endswith("\n") else content_text


def _find_unique_tag_line_index(source: str, tag: str) -> int:
    tree = ast.parse(source)
    matches = [
        node.lineno - 1
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and len(node.args) > 0
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == tag
    ]
    if len(matches) == 1:
        return matches[0]
    if len(matches) == 0:
        raise ValueError(f"Tag `{tag}` was not found in the script.")
    raise ValueError(f"Tag `{tag}` appears more than once in the script.")


def _next_non_empty_line_index(lines: list[str], start_index: int) -> int | None:
    line_index = start_index
    while line_index < len(lines) and len(lines[line_index].strip()) == 0:
        line_index += 1
    if line_index >= len(lines):
        return None
    return line_index


def _statement_end_line_index(lines: list[str], line_index: int) -> int:
    source = "".join(lines)
    nesting_level = 0
    reached_target_line = False
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            start_line = token.start[0] - 1
            end_line = token.end[0] - 1
            if not reached_target_line and start_line <= line_index <= end_line:
                reached_target_line = True
            if token.type == tokenize.OP:
                if token.string in "([{":
                    nesting_level += 1
                elif token.string in ")]}":
                    nesting_level = max(0, nesting_level - 1)
            if (
                reached_target_line
                and token.type == tokenize.NEWLINE
                and nesting_level == 0
            ):
                return start_line
    except tokenize.TokenError:
        return line_index
    return line_index


def _heredoc_block_after_line(
    lines: list[str],
    line_index: int,
) -> tuple[int, int] | None:
    start_line_index = _next_non_empty_line_index(lines, line_index + 1)
    if start_line_index is None:
        return None
    first_line = lines[start_line_index].lstrip()
    if _HEREDOC_START_RE.match(first_line) is None:
        return None
    if first_line.count('"""') >= 2:
        return start_line_index, start_line_index + 1
    for end_line_index in range(start_line_index + 1, len(lines)):
        if lines[end_line_index].strip() == '"""':
            return start_line_index, end_line_index + 1
    raise ValueError("Unterminated heredoc after tag.")


def _render_heredoc(content: str, line_sep: str) -> list[str]:
    normalized = _normalize_text(content).replace("\r\n", "\n").replace("\r", "\n")
    if '"""' in normalized:
        raise ValueError("Inline output cannot contain triple-double quotes.")
    body_lines = [] if normalized == "" else normalized.split("\n")
    return [
        f'"""{line_sep}',
        *[f"{line}{line_sep}" for line in body_lines],
        f'"""{line_sep}',
    ]


def _content_to_inline_or_file(
    *,
    content: object,
    script_path: Path,
    tag: str,
    max_inline_chars: int,
    large_output_dir: str,
) -> tuple[str, Path | None]:
    content_text = str(content)
    normalized_content = _normalize_text(content_text)
    if len(normalized_content) <= max_inline_chars:
        return normalized_content, None
    output_dir = script_path.parent / large_output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{script_path.stem}__{tag}.txt"
    output_path.write_text(
        content_text if content_text.endswith("\n") else f"{content_text}\n",
        encoding="utf-8",
    )
    try:
        output_ref = str(output_path.relative_to(Path.cwd()))
    except ValueError:
        output_ref = str(output_path)
    return f"Large output written to `{output_ref}`.", output_path


def rewrite_script(
    script: str | Path,
    tag: str,
    content: object,
    *,
    max_inline_chars: int = DEFAULT_MAX_INLINE_CHARS,
    large_output_dir: str = DEFAULT_LARGE_OUTPUT_DIR,
) -> Path | None:
    """Rewrite a script in place by updating the output heredoc for one tag."""

    normalized_tag = _validate_tag(tag)
    script_path = _resolve_script_path(script)
    original_text = script_path.read_text(encoding="utf-8")
    line_sep = "\r\n" if "\r\n" in original_text else "\n"
    lines = original_text.splitlines(keepends=True)
    tag_line_index = _find_unique_tag_line_index(original_text, normalized_tag)
    inline_content, output_path = _content_to_inline_or_file(
        content=content,
        script_path=script_path,
        tag=normalized_tag,
        max_inline_chars=max_inline_chars,
        large_output_dir=large_output_dir,
    )
    statement_end = _statement_end_line_index(lines, tag_line_index)
    heredoc_block = _heredoc_block_after_line(lines, statement_end)
    next_paragraph_start = _next_non_empty_line_index(lines, statement_end + 1)
    suffix_start = len(lines)
    if heredoc_block is not None:
        _block_start, block_end = heredoc_block
        suffix_start = block_end
    elif next_paragraph_start is not None:
        suffix_start = next_paragraph_start
    prefix = lines[: statement_end + 1]
    if len(prefix[-1]) > 0 and not prefix[-1].endswith(("\n", "\r")):
        prefix[-1] = f"{prefix[-1]}{line_sep}"
    suffix = lines[suffix_start:]
    while len(suffix) > 0 and len(suffix[0].strip()) == 0:
        suffix = suffix[1:]
    updated_lines = prefix + [line_sep] + _render_heredoc(inline_content, line_sep)
    if len(suffix) > 0:
        updated_lines += [line_sep] + suffix
    updated_text = "".join(updated_lines)
    if updated_text != original_text:
        script_path.write_text(updated_text, encoding="utf-8")
    return output_path
