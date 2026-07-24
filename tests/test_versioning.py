from cvforge.versioning import (
    load_versions,
    next_version,
    parse_base_and_version,
    record_build,
    versioned_filename,
)


def test_parse_base_and_version_no_suffix():
    assert parse_base_and_version("cv_backend_distamed") == ("cv_backend_distamed", None)


def test_parse_base_and_version_with_suffix():
    assert parse_base_and_version("cv_backend_distamed_v3") == ("cv_backend_distamed", 3)


def test_parse_base_and_version_ignores_non_trailing_v():
    # 'v' inside the name shouldn't be mistaken for a version suffix.
    assert parse_base_and_version("cv_dev_ops") == ("cv_dev_ops", None)


def test_next_version_starts_at_one():
    assert next_version([], "cv_x") == 1


def test_next_version_bumps_existing_max():
    entries = [
        {"base": "cv_x", "version": 1},
        {"base": "cv_x", "version": 2},
        {"base": "cv_y", "version": 5},
    ]
    assert next_version(entries, "cv_x") == 3


def test_next_version_ignores_other_bases():
    entries = [{"base": "cv_y", "version": 9}]
    assert next_version(entries, "cv_x") == 1


def test_versioned_filename():
    assert versioned_filename("cv_x", 2, ".pdf") == "cv_x_v2.pdf"


def test_record_build_persists_and_accumulates(tmp_path):
    versions_path = tmp_path / ".versions.json"

    record_build(
        versions_path,
        base="cv_x",
        version=1,
        filename="cv_x_v1.pdf",
        template="modern-tech",
        data_file="data/profile.json",
        data_sha256="abc123",
        timestamp="2026-07-24T00:00:00Z",
    )
    record_build(
        versions_path,
        base="cv_x",
        version=2,
        filename="cv_x_v2.pdf",
        template="modern-tech",
        data_file="data/profile.json",
        data_sha256="def456",
        timestamp="2026-07-24T00:01:00Z",
    )

    entries = load_versions(versions_path)
    assert len(entries) == 2
    assert [e["version"] for e in entries] == [1, 2]
    assert next_version(entries, "cv_x") == 3
