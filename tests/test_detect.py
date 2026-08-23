# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Unit tests for project type detection."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gh_makerelease.detect import (  # noqa: E402
    detect_project_type,
    get_package_name,
    get_version,
    make_build_dir,
)


def test_detect_debian(tmp_path: Path) -> None:
    (tmp_path / "debian").mkdir()
    (tmp_path / "debian" / "control").write_text(
        "Source: foo\nPackage: foo\n", encoding="utf-8"
    )
    assert detect_project_type(tmp_path) == "debian"


def test_detect_vsix(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"ext","version":"1.0.0",'
        '"scripts":{"package":"vsce package"}}\n',
        encoding="utf-8",
    )
    assert detect_project_type(tmp_path) == "vsix"


def test_detect_nodejs(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"app","version":"2.0.0","scripts":{"package":"webpack"}}\n',
        encoding="utf-8",
    )
    assert detect_project_type(tmp_path) == "nodejs"


def test_detect_unknown(tmp_path: Path) -> None:
    assert detect_project_type(tmp_path) is None


def test_debian_preferred_over_package_json(tmp_path: Path) -> None:
    (tmp_path / "debian").mkdir()
    (tmp_path / "debian" / "control").write_text(
        "Source: foo\n", encoding="utf-8"
    )
    (tmp_path / "package.json").write_text(
        '{"name":"x","version":"1.0.0"}\n', encoding="utf-8"
    )
    assert detect_project_type(tmp_path) == "debian"


def test_get_version_debian(tmp_path: Path) -> None:
    (tmp_path / "debian").mkdir()
    (tmp_path / "debian" / "changelog").write_text(
        "foo (1.2.3-1) unstable; urgency=medium\n\n"
        "  * release\n\n"
        " -- Dev <d@e>  Sun, 23 Aug 2026 00:00:00 +0000\n",
        encoding="utf-8",
    )
    assert get_version("debian", tmp_path) == "1.2.3-1"


def test_get_version_nodejs(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"app","version":"9.8.7"}\n', encoding="utf-8"
    )
    assert get_version("nodejs", tmp_path) == "9.8.7"


def test_get_package_name_debian_fallback(tmp_path: Path) -> None:
    (tmp_path / "debian").mkdir()
    (tmp_path / "debian" / "control").write_text(
        "Package: bar\n", encoding="utf-8"
    )
    assert get_package_name("debian", tmp_path) == tmp_path.name


def test_make_build_dir() -> None:
    p = Path("/home/user/proj")
    assert make_build_dir("debian", p) == Path("/home/user")
    assert make_build_dir("vsix", p) == p
