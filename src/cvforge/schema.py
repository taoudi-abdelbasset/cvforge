"""Validates a profile JSON document against a template's declared required fields."""
from __future__ import annotations

from typing import Any


class ValidationError(Exception):
    def __init__(self, missing: list[str]):
        self.missing = missing
        super().__init__(
            "Profile JSON is missing required field(s): " + ", ".join(missing)
        )


def _get_path(data: Any, path: str) -> tuple[bool, Any]:
    """Resolve a dotted path like 'experience[].company' against `data`.

    A '[]' segment means "for each item in this list, check the rest of the
    path"; returns (found, _) where found is False if the field is absent
    from any relevant item, or the list itself is missing/empty-required.
    """
    parts = path.split(".")
    return _walk(data, parts)


def _walk(data: Any, parts: list[str]) -> tuple[bool, Any]:
    if not parts:
        return True, data

    part = parts[0]
    rest = parts[1:]

    if part.endswith("[]"):
        key = part[:-2]
        if not isinstance(data, dict) or key not in data:
            return False, None
        items = data[key]
        if not isinstance(items, list):
            return False, None
        if not rest:
            return True, items
        for item in items:
            found, _ = _walk(item, rest)
            if not found:
                return False, None
        return True, items

    if not isinstance(data, dict) or part not in data:
        return False, None
    return _walk(data[part], rest)


def validate(data: dict[str, Any], required_fields: list[str]) -> None:
    """Raise ValidationError listing every missing field, if any are missing."""
    missing = [field for field in required_fields if not _get_path(data, field)[0]]
    if missing:
        raise ValidationError(missing)
