"""Validate every case.yaml manifest and document constraint."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = REPO_ROOT / "cases"
MAX_FILE_BYTES = 10 * 1024 * 1024

REQUIRED_KEYS = {"id", "file", "origin", "license", "status"}
ALLOWED_KEYS = REQUIRED_KEYS | {"observed_version", "issue", "notes", "expect"}
ALLOWED_STATUS = {"active", "xfail"}
ALLOWED_VERDICTS = {"ready", "careful", "stop", "unread"}
ALLOWED_EXPECT_KEYS = {
    "verdict",
    "min_chars",
    "min_removed",
    "max_removed",
    "instruction",
    "unread_none",
    "must_contain",
    "must_not_contain",
}


def iter_case_files() -> list[Path]:
    if not CASES_DIR.exists():
        return []
    return sorted(
        p for p in CASES_DIR.glob("*/*/case.yaml") if not p.parent.parent.name.startswith("_")
    )


def load_case(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path}: case.yaml must be a YAML mapping"
    return data


def test_template_is_valid_yaml() -> None:
    template = CASES_DIR / "_template" / "case.yaml"
    assert template.exists(), "cases/_template/case.yaml must exist"
    data = load_case(template)
    assert REQUIRED_KEYS.issubset(data.keys())
    assert set(data.keys()).issubset(ALLOWED_KEYS)


def test_case_ids_are_unique() -> None:
    seen: dict[str, Path] = {}
    for path in iter_case_files():
        case_id = str(load_case(path).get("id", ""))
        assert case_id not in seen, f"Duplicate case id {case_id!r} in {path} and {seen[case_id]}"
        seen[case_id] = path


def _is_strict_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def validate_expect(expect: Any, case_path: Path | str = "<case>") -> None:
    assert isinstance(expect, dict), f"{case_path}: expect must be a mapping"
    unknown_expect = set(expect.keys()) - ALLOWED_EXPECT_KEYS
    assert not unknown_expect, f"{case_path}: unknown expect keys {sorted(unknown_expect)}"
    if "verdict" in expect:
        assert expect["verdict"] in ALLOWED_VERDICTS
    for int_key in ("min_chars", "min_removed", "max_removed"):
        if int_key in expect:
            assert _is_strict_non_negative_int(expect[int_key]), (
                f"{case_path}: {int_key!r} must be a non-negative integer, got {expect[int_key]!r}"
            )
    if "min_removed" in expect and "max_removed" in expect:
        assert expect["min_removed"] <= expect["max_removed"], (
            f"{case_path}: min_removed ({expect['min_removed']}) must be <= "
            f"max_removed ({expect['max_removed']})"
        )
    for bool_key in ("instruction", "unread_none"):
        if bool_key in expect:
            assert isinstance(expect[bool_key], bool)
    for list_key in ("must_contain", "must_not_contain"):
        if list_key in expect:
            assert isinstance(expect[list_key], list) and all(
                isinstance(x, str) for x in expect[list_key]
            )


@pytest.mark.parametrize(
    "bad_expect",
    [
        {"min_chars": True},
        {"min_removed": False},
        {"max_removed": True},
        {"min_removed": -1},
        {"min_removed": 5, "max_removed": 2},
    ],
)
def test_validate_expect_rejects_invalid_bounds_and_booleans(bad_expect: dict[str, Any]) -> None:
    with pytest.raises(AssertionError):
        validate_expect(bad_expect, "synthetic/case.yaml")


@pytest.mark.parametrize(
    "case_path",
    iter_case_files(),
    ids=lambda p: str(p.relative_to(CASES_DIR)),
)
def test_case_manifest(case_path: Path) -> None:
    data = load_case(case_path)

    missing = REQUIRED_KEYS - set(data.keys())
    assert not missing, f"{case_path}: missing required keys {sorted(missing)}"

    unknown = set(data.keys()) - ALLOWED_KEYS
    assert not unknown, f"{case_path}: unknown keys {sorted(unknown)}"

    assert data["id"] == case_path.parent.name, (
        f"{case_path}: id {data['id']!r} must match folder name {case_path.parent.name!r}"
    )
    assert data["status"] in ALLOWED_STATUS, (
        f"{case_path}: status must be one of {sorted(ALLOWED_STATUS)}"
    )
    for text_key in ("origin", "license"):
        assert isinstance(data[text_key], str) and data[text_key].strip(), (
            f"{case_path}: {text_key!r} must be a non-empty string"
        )

    doc_path = case_path.parent / str(data["file"])
    assert doc_path.is_file(), f"{case_path}: referenced file {doc_path.name!r} does not exist"
    size = doc_path.stat().st_size
    assert 0 < size <= MAX_FILE_BYTES, (
        f"{doc_path}: size {size} bytes exceeds limit ({MAX_FILE_BYTES} bytes)"
    )

    expect = data.get("expect")
    if expect is not None:
        validate_expect(expect, case_path)
