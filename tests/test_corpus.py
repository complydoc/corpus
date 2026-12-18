"""Run corpus cases against an installed complydoc package."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_validate import CASES_DIR, iter_case_files, load_case


def _case_params() -> list[Any]:
    params = []
    for path in iter_case_files():
        data = load_case(path)
        marks = []
        if data.get("status") == "xfail":
            reason = str(data.get("issue") or "known issue (status: xfail)")
            marks.append(pytest.mark.xfail(reason=reason, strict=False))
        params.append(
            pytest.param(path, id=str(path.parent.relative_to(CASES_DIR)), marks=marks)
        )
    return params


@pytest.mark.parametrize("case_path", _case_params())
def test_corpus_case(case_path: Path) -> None:
    cd = pytest.importorskip("complydoc")
    data = load_case(case_path)
    expect = data.get("expect") or {}
    if not expect:
        pytest.skip("no expect assertions defined yet")

    doc_path = case_path.parent / str(data["file"])
    result = cd.load(doc_path)

    if "verdict" in expect:
        assert result.verdict == expect["verdict"], (
            f"expected verdict {expect['verdict']!r}, got {result.verdict!r}"
        )
    if "min_chars" in expect:
        assert len(result.text) >= expect["min_chars"], (
            f"expected >= {expect['min_chars']} chars, got {len(result.text)}"
        )
    if "min_removed" in expect:
        assert result.removed >= expect["min_removed"], (
            f"expected >= {expect['min_removed']} removed passages, got {result.removed}"
        )
    if "max_removed" in expect:
        assert result.removed <= expect["max_removed"], (
            f"expected <= {expect['max_removed']} removed passages, got {result.removed}"
        )
    if "instruction" in expect:
        assert result.instruction is expect["instruction"], (
            f"expected instruction={expect['instruction']}, got {result.instruction}"
        )
    if expect.get("unread_none") is True:
        assert result.unread is None, f"expected unread=None, got {result.unread!r}"
    for needle in expect.get("must_contain", []):
        assert needle in result.text, f"missing expected text {needle!r}"
    for forbidden in expect.get("must_not_contain", []):
        assert forbidden not in result.text, f"sensitive/unwanted text leaked: {forbidden!r}"
