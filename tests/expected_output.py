"""Comparing a parser's whole output with its saved expected-output file, shared by the parser tests.

A missing expected file is written from the current output and its test fails, so it is never accepted unchecked:
check it against its source, then run again. To regenerate after a deliberate parser change, delete the file and run
twice.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest


def assert_matches_expected(parser_output: dict | list, expected_file: Path) -> None:
    """Compare a parse with its expected-output file; a missing file is written and fails the test."""
    # No expected file yet: save the current output as one, but fail, so it is checked by hand before it counts.
    if not expected_file.exists():
        # ensure_ascii=False keeps Polish letters readable in the file instead of escape codes.
        expected_file.write_text(json.dumps(parser_output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        pytest.fail(f"{expected_file.name} written: check it against its source, then run again")
    # Any changed value makes the two differ; pytest then shows where.
    assert parser_output == json.loads(expected_file.read_text(encoding="utf-8"))
