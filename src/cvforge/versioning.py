"""Auto-versioning for build outputs.

Pure logic (parsing, next-version selection, filename formatting) is kept
free of filesystem I/O so it can be unit tested directly. The thin
load/save helpers at the bottom are the only part that touches disk.

output/.versions.json holds a flat list of every build ever recorded:
[{base, version, filename, template, data_file, data_sha256, timestamp}, ...]
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

_VERSION_SUFFIX_RE = re.compile(r"^(?P<base>.+)_v(?P<version>\d+)$")


def parse_base_and_version(stem: str) -> tuple[str, int | None]:
    """Split a filename stem into (base, version). 'cv_x_v3' -> ('cv_x', 3).

    If there's no trailing _vN suffix, returns (stem, None).
    """
    match = _VERSION_SUFFIX_RE.match(stem)
    if not match:
        return stem, None
    return match.group("base"), int(match.group("version"))


def next_version(entries: list[dict[str, Any]], base: str) -> int:
    """Return the next version number for `base` given prior recorded entries."""
    existing = [e["version"] for e in entries if e.get("base") == base]
    return max(existing, default=0) + 1


def versioned_filename(base: str, version: int, suffix: str) -> str:
    """Build 'base_vN<suffix>', e.g. ('cv_x', 2, '.pdf') -> 'cv_x_v2.pdf'."""
    return f"{base}_v{version}{suffix}"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_versions(versions_path: Path) -> list[dict[str, Any]]:
    if not versions_path.exists():
        return []
    with open(versions_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_versions(versions_path: Path, entries: list[dict[str, Any]]) -> None:
    versions_path.parent.mkdir(parents=True, exist_ok=True)
    with open(versions_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)
        f.write("\n")


def record_build(
    versions_path: Path,
    *,
    base: str,
    version: int,
    filename: str,
    template: str,
    data_file: str,
    data_sha256: str,
    timestamp: str,
) -> None:
    entries = load_versions(versions_path)
    entries.append(
        {
            "base": base,
            "version": version,
            "filename": filename,
            "template": template,
            "data_file": data_file,
            "data_sha256": data_sha256,
            "timestamp": timestamp,
        }
    )
    save_versions(versions_path, entries)
