# Copyright (c) 2021-2026 Arista Networks, Inc.
# Use of this source code is governed by the MIT license
# that can be found in the LICENSE file.
"""jinja_operator_has_spaces_rule.py - Rule class to check if operator has surrounding spaces."""

from __future__ import annotations

import re
from typing import ClassVar

from j2lint.linter.error import LinterError
from j2lint.linter.rule import Rule
from j2lint.utils import mask_raw_block_contents


def _skip_string(line: str, pos: int) -> int:
    """Skip escaped characters and stop at the closing quote or past the line."""
    quote = line[pos]
    pos += 1
    while pos < len(line) and line[pos] != quote:
        pos += 2 if line[pos] == "\\" else 1
    return pos


def _scan_tag(line: str, start: int, end: str) -> tuple[str, int]:
    """Return the tag with string contents removed and the next scan position."""
    parts = []
    depth = 0
    pos = start + 2
    while pos < len(line):
        if depth == 0 and line.startswith(end, pos):
            parts.append(line[start : pos + 2])
            return "".join(parts), pos + 2
        char = line[pos]
        if char in ("'", '"'):
            parts.append(line[start : pos + 1])
            start = _skip_string(line, pos)
            parts.append("\n" * line.count("\n", pos, start))
            pos = start
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        pos += 1
    parts.append(line[start:])
    return "".join(parts) + end, len(line)


def _tag_fragments(tag: str, end: str) -> list[str]:
    """Supply delimiters for the line regexes without counting continuation indentation."""
    fragments = tag.replace("\r\n", "\n").split("\n")
    for offset, fragment in enumerate(fragments):
        prefix = tag[:2] + " " if offset else ""
        suffix = end if offset < len(fragments) - 1 else ""
        fragments[offset] = prefix + fragment.lstrip() + suffix
    return fragments


def _split_tags(text: str) -> list[list[str]]:
    """Group tag fragments by physical line, skipping literal text and comments."""
    lines: list[list[str]] = [[] for _ in range(text.count("\n") + 1)]
    start = re.compile(r"(?P<ignored>^[ \t]*#.*)|{{|{%|{#", re.MULTILINE)
    pos = index = 0
    while match := start.search(text, pos):
        index += text.count("\n", pos, match.start())
        pos = match.end()
        if match.lastgroup == "ignored":
            continue
        if match[0] == "{#":
            close = text.find("#}", pos)
            if close == -1:
                break
            index += text.count("\n", pos, close)
            pos = close + 2
            continue
        end = "}}" if match[0] == "{{" else "%}"
        tag, pos = _scan_tag(text, match.start(), end)
        fragments = _tag_fragments(tag, end)
        for offset, fragment in enumerate(fragments):
            lines[index + offset].append(fragment)
        index += len(fragments) - 1
    return lines


class JinjaOperatorHasSpacesRule(Rule):
    """Rule class to check if jinja filter has surrounding spaces."""

    rule_id = "S2"
    description = "When variables are used in combination with an operator, the operator should be enclosed by space: '{{ my_value | to_json }}'"
    short_description = "operator-enclosed-by-spaces"
    severity = "LOW"

    # pylint: disable=fixme
    # TODO: make the regex detect the operator position
    operators: ClassVar = ["|", "+", "=="]
    regexes: ClassVar = []
    for operator in operators:
        escaped_operator = "\\" + operator
        regex = (
            r"({[{|%](.*?)([^ |^}]"
            + escaped_operator
            + ")(.*?)[}|%]})|({[{|%](.*?)("
            + escaped_operator
            + r"[^ |^{])(.*?)[}|%]})|({[{|%](.*?)([^ |^}] \s+"
            + escaped_operator
            + ")(.*?)[}|%]})|({[{|%](.*?)("
            + escaped_operator
            + r" \s+[^ |^{])(.*?)[}|%]})"
        )
        regexes.append(re.compile(regex))

    def __init__(self, ignore: bool = False, warn: list[Rule] | None = None) -> None:
        super().__init__(ignore=ignore, warn=warn)

    def checktext(self, filename: str, text: str) -> list[LinterError]:
        """Scan the masked template once and report errors against original lines."""
        errors: list[LinterError] = []
        tags = _split_tags(mask_raw_block_contents(text))
        for line_no, (line, parts) in enumerate(zip(text.split("\n"), tags, strict=True), start=1):
            if parts:
                errors.extend(self._check_parts(filename, line, line_no, parts))
        return errors

    def checkline(self, filename: str, line: str, line_no: int) -> list[LinterError]:
        """Check if the given line matches the error regex.

        Parameters
        ----------
        filename
            The filename to which the line belongs.
        line
            The content of the line to check.
        line_no:
            The line number.

        Returns
        -------
        list[LinterError]
            The list of LinterError generated by this rule.
        """
        return self._check_parts(filename, line, line_no, _split_tags(line)[0])

    def _check_parts(self, filename: str, line: str, line_no: int, parts: list[str]) -> list[LinterError]:
        """Report each operator at most once across all tags on this line."""
        errors: list[LinterError] = []
        issues = [operator for regex, operator in zip(self.regexes, self.operators, strict=False) if any(regex.search(part) for part in parts)]
        errors.extend(
            LinterError(
                line_no,
                line,
                filename,
                self,
                f"The operator {issue} needs to be enclosed by a single space on each side",
            )
            for issue in issues
        )

        return errors
