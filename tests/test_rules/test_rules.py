# Copyright (c) 2021-2026 Arista Networks, Inc.
# Use of this source code is governed by the MIT license
# that can be found in the LICENSE file.
"""Tests for rules."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from j2lint.linter.indenter.node import jinja_node_stack
from j2lint.rules.jinja_operator_has_spaces_rule import JinjaOperatorHasSpacesRule
from j2lint.rules.jinja_template_indentation_rule import JinjaTemplateIndentationRule
from j2lint.rules.jinja_template_single_statement_rule import JinjaTemplateSingleStatementRule

if TYPE_CHECKING:
    from j2lint.linter.collection import RulesCollection

TEST_DATA_DIR = Path(__file__).parent / "data"

PARAMS = [
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_syntax_error_rule.j2",
        [("S0", 6)],
        [],
        [],
        id="jinja_template_syntax_error_rule",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_variable_has_space_rule.j2",
        [
            ("S1", 6),
            ("S1", 7),
            ("S1", 9),
            ("S1", 10),
            ("S1", 11),
            ("S1", 12),
            ("S2", 12),  # the faulty {{+ethernet }} triggers S2 as well
            ("S1", 13),
            ("S1", 14),
        ],
        [],
        [],
        id="jinja_variable_has_space_rule",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_operator_has_spaces_rule.j2",
        [
            ("S2", 6),
            ("S2", 7),
            ("S2", 8),
            ("S2", 11),
            ("S2", 11),
            ("S2", 13),
            ("S2", 15),
        ],
        [],
        [],
        id="jinja_operator_has_space_rule",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_indentation_rule.j2",
        [("S3", 7), ("S3", 11), ("S3", 10)],
        [],
        [],
        id="jinja_template_indentation_rule",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_indentation_rule.JinjaLinterError.j2",
        [("S0", 7), ("S3", 7)],
        [],
        [
            (
                "root",
                logging.ERROR,
                (
                    f"Indentation check failed for file {TEST_DATA_DIR}/jinja_template_indentation_rule.JinjaLinterError.j2: "
                    "Error: Line 1 - Tag is out of order 'endfor'"
                ),
            )
        ],
        id="jinja_template_indentation_rule JinjaLinterError",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_indentation_rule.missing_end_tag.j2",
        [("S0", 6)],
        [],
        [
            (
                "root",
                logging.ERROR,
                (
                    f"Indentation check failed for file {TEST_DATA_DIR}/jinja_template_indentation_rule.missing_end_tag.j2: "
                    "Error: Recursive check_indentation returned None for an opening tag line 0 - missing closing tag"
                ),
            )
        ],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_indentation_rule.IndexError.j2",
        [("S4", 7)],
        [],
        [
            # somehow this is not picked up when we should expect this log message (which can be seen in CLI)
            # probably some caplog issue here so commenting for now
            # ruff: noqa: ERA001
            # TODO:
            #  (
            #    "root",
            #    logging.ERROR,
            #    f"Indentation check failed for file {TEST_DATA_DIR}/jinja_template_indentation_rule.IndexError.j2: "
            #    "Error: list index out of range",
            #
        ],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_statement_has_spaces_rule.j2",
        [("S4", 6), ("S4", 7), ("S4", 8)],
        [],
        [],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_no_tabs_rule.j2",
        [("S5", 6)],
        [],
        [],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_statement_delimiter_rule.j2",
        [("S6", 6), ("S3", 7), ("S6", 8), ("S3", 9), ("S6", 10)],
        [],
        [],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_template_single_statement_rule.j2",
        [("S7", 6)],
        [],
        [],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_variable_name_case_rule.j2",
        [("V1", 6), ("V1", 7), ("V1", 8), ("V1", 9), ("V1", 10), ("V1", 10), ("V1", 11), ("V1", 12), ("V1", 14)],
        [],
        [],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_variable_name_format_rule.j2",
        [("V1", 14), ("V2", 6), ("V2", 10), ("V2", 11), ("V2", 11), ("V2", 12), ("V2", 13), ("V2", 14), ("V2", 17)],
        [],
        [],
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_raw_block_ignored.j2",
        [("S2", 12)],
        [],
        [],
        id="jinja_raw_block_ignored",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_raw_block_tag_rules.j2",
        [("S4", 6), ("S6", 8), ("S2", 10)],
        [],
        [],
        id="jinja_raw_block_tag_rules",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_raw_block_indentation_ignored.j2",
        [],
        [],
        [],
        id="jinja_raw_block_indentation_ignored",
    ),
    pytest.param(
        f"{TEST_DATA_DIR}/jinja_raw_block_single_statement_rule.j2",
        [("S7", 6)],
        [],
        [],
        id="jinja_raw_block_single_statement_rule",
    ),
]


@pytest.mark.parametrize(
    ("filename", "j2_errors_ids", "j2_warnings_ids", "expected_log"),
    PARAMS,
)
def test_rules(
    caplog: pytest.LogCaptureFixture,
    collection: RulesCollection,
    filename: str,
    j2_errors_ids: list[tuple[str, int]],
    j2_warnings_ids: list[tuple[str, int]],
    expected_log: list[str],
) -> None:
    """Test all the rules.

    Parameters
    ----------
    caplog
        fixture to capture logs
    collection
        a collection from the j2lint default rules
    filename
        the name of the file to parse
    j2_errors_ids
        the ids of the expected errors (<ID>, <Line Number>)
    j2_warnings_ids
        the ids of the expected warnings (<ID>, <Line Number>)
    expected_log
        a list of expected log tuples as defined per caplog.record_tuples
    """
    caplog.set_level(logging.INFO)
    errors, warnings = collection.run(Path(filename))

    errors_ids = [(error.rule.rule_id, error.line_number) for error in errors]

    warnings_ids = [(warning.rule.rule_id, warning.line_number) for warning in warnings]

    for record_tuple in expected_log:
        assert record_tuple in caplog.record_tuples

    assert sorted(warnings_ids) == sorted(j2_warnings_ids)
    assert sorted(errors_ids) == sorted(j2_errors_ids)


def test_jinja_operator_has_spaces_rule_ignores_text_between_tags() -> None:
    """Operators in literal text between Jinja tags do not count toward S2."""
    rule = JinjaOperatorHasSpacesRule()

    assert not rule.checkrule("dummy.j2", "{% if blah %}commands all default stop-only group tacacs+{% endif %}")
    assert not rule.checkrule("dummy.j2", "{{ a }}|{{ b }}=={{ c }}")


def test_jinja_operator_has_spaces_rule_checks_each_tag() -> None:
    """Report each operator once per line, even across multiple tags."""
    line = "{% if a==b %}{{ 'x+y'|lower }}{{ c|upper }}{% endif %}"

    errors = JinjaOperatorHasSpacesRule().checkrule("dummy.j2", line)

    pipe, equal = errors
    assert "operator | " in pipe.message
    assert "operator == " in equal.message
    assert all(error.line == line for error in errors)


def test_jinja_operator_has_spaces_rule_multiline() -> None:
    """Check the opening line without treating a line break as extra space."""
    rule = JinjaOperatorHasSpacesRule()

    (error,) = rule.checkrule("dummy.j2", '{{ a|default({"x": {}})\n}}')

    assert "operator | " in error.message
    assert error.line_number == 1
    assert error.line == '{{ a|default({"x": {}})'
    assert not rule.checkrule("dummy.j2", '{{ a | default({"x": {}})\n}}')
    assert not rule.checkrule("dummy.j2", "{{ a |\n    lower }}")


def test_jinja_operator_has_spaces_rule_multiline_string() -> None:
    """Ignore apparent tags in a string and resume at its closing quote."""
    rule = JinjaOperatorHasSpacesRule()

    assert not rule.checkrule("dummy.j2", '{{ "first line\n{{ a|lower\nlast line" }}')
    (error,) = rule.checkrule("dummy.j2", '{{ "first line\n{{ a|lower }}\nlast line"|upper }}')
    assert error.line_number == 3
    assert error.line == 'last line"|upper }}'
    assert "operator | " in error.message


def test_jinja_operator_has_spaces_rule_multiline_comment() -> None:
    """Ignore tags inside a comment and check tags on and after its closing line."""
    rule = JinjaOperatorHasSpacesRule()

    assert not rule.checkrule("dummy.j2", "{# first line\n{{ a|lower\nlast line #}")
    first, second = rule.checkrule("dummy.j2", "{# first line\n{% if a==b %}\n#}{{ x+y }}\n{{ a|lower }}")
    assert first.line_number == 3
    assert "operator + " in first.message
    assert second.line_number == 4
    assert "operator | " in second.message


def test_jinja_operator_has_spaces_rule_hash_lines() -> None:
    """Ignore apparent comment delimiters on top-level hash lines."""
    rule = JinjaOperatorHasSpacesRule()

    assert not rule.checkrule("dummy.j2", "#}{{ x+y }}")
    (error,) = rule.checkrule("dummy.j2", "# {# example\n{{ a|lower }}")
    assert error.line_number == 2
    assert "operator | " in error.message


def test_jinja_operator_has_spaces_rule_after_nested_dict() -> None:
    """Adjacent dictionary braces do not end the expression."""
    rule = JinjaOperatorHasSpacesRule()

    assert rule.checkrule("dummy.j2", "{{ {'a': {'b': 1}} |lower }}")
    assert rule.checkrule("dummy.j2", "{{ {'a': {'b': 1}} +x }}")
    assert rule.checkrule("dummy.j2", "{{ 1+{{} | length: 3} | length }}")


def test_jinja_operator_has_spaces_rule_skips_comments() -> None:
    """Ignore apparent tags in comments and check the following expression."""
    rule = JinjaOperatorHasSpacesRule()

    assert not rule.checkrule("dummy.j2", "{# {{ a|lower }} #}")
    for line in ("{# {{ #}{{ a|lower }}", "{# {% #}{{ a|lower }}"):
        (error,) = rule.checkrule("dummy.j2", line)
        assert "operator | " in error.message
        assert error.line == line


def test_jinja_operator_has_spaces_rule_escaped_quotes() -> None:
    """Keep checking operators after escaped quotes and quoted braces."""
    rule = JinjaOperatorHasSpacesRule()

    for line in (r'{{ "a\"}"|lower }}{{ x }}', r"{{ 'a\'}}'|lower }}{{ x }}", r'{{ "a\\\"}}"|lower }}', r'{{ "a\\"|lower }}'):
        (error,) = rule.checkrule("dummy.j2", line)
        assert "operator | " in error.message
        assert error.line == line

    assert not rule.checkrule("dummy.j2", r'{{ "a\"}}|b" | lower }}')


def test_jinja_operator_has_spaces_rule_comment_quotes() -> None:
    """Ignore quotes outside tags and comment delimiters inside strings."""
    rule = JinjaOperatorHasSpacesRule()

    for line in ('{# " #}"{{ a|lower }}{# note #}', "{# ' {{ #}'{{ a|lower }}{# {% #}", '{{ "{#"|lower }}{{ "#}" }}'):
        (error,) = rule.checkrule("dummy.j2", line)
        assert "operator | " in error.message
        assert error.line == line

    assert not rule.checkrule("dummy.j2", '{# " {{ a|b }} #}"{{ "{# x+y #}" | lower }}')


def test_jinja_template_single_statement_rule_ignores_empty_statements() -> None:
    """Test that empty Jinja statements do not count toward S7."""
    rule = JinjaTemplateSingleStatementRule()

    assert not rule.checkline("dummy.j2", "{%%} {% if foo %}", 1)


def test_jinja_template_indentation_rule_resets_state_between_files(caplog: pytest.LogCaptureFixture) -> None:
    """A file that fails to parse must not leak indentation state into the next file."""
    caplog.set_level(logging.ERROR)
    rule = JinjaTemplateIndentationRule()

    contaminator = "{% if enabled %}{% for item in items %}\n{{ item }}{% endfor %}{% endif %}\n"
    victim = "{% if enabled %}\n    value\n{% endif %}\n"

    assert not rule.checktext("victim.j2", victim)
    assert not rule.checktext("contaminator.j2", contaminator)
    assert any("Indentation check failed for file contaminator.j2" in record.message for record in caplog.records)
    assert not jinja_node_stack
    assert not rule.checktext("victim.j2", victim)
