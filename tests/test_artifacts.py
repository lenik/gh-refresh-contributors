# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Unit tests for artifact discovery."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gh_makerelease.artifacts import (  # noqa: E402
    find_attachments,
    find_changes_file,
    find_deb_files,
    find_dsc_files,
    have_build_artifacts,
)


def test_find_deb_files(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    out = tmp_path
    (project / "debian").mkdir(parents=True)
    (project / "debian" / "control").write_text(
        "Source: mypkg\n\nPackage: mypkg\n\nPackage: mypkg-tools\n",
        encoding="utf-8",
    )
    (out / "mypkg_1.0.0_amd64.deb").write_bytes(b"deb")
    (out / "mypkg-tools_1.0.0_all.deb").write_bytes(b"deb")
    (out / "mypkg-dbgsym_1.0.0_amd64.deb").write_bytes(b"deb")
    (out / "other_1.0.0_amd64.deb").write_bytes(b"deb")
    (out / "mypkg_2.0.0_amd64.deb").write_bytes(b"deb")

    found = sorted(Path(p).name for p in find_deb_files(project, out, "1.0.0"))
    assert found == [
        "mypkg-dbgsym_1.0.0_amd64.deb",
        "mypkg-tools_1.0.0_all.deb",
        "mypkg_1.0.0_amd64.deb",
    ]


def test_find_changes_file(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    out = tmp_path
    (project / "debian").mkdir(parents=True)
    (project / "debian" / "control").write_text(
        "Source: mypkg\n\nPackage: mypkg\n", encoding="utf-8"
    )
    changes = out / "mypkg_1.0.0_amd64.changes"
    changes.write_text("changes\n", encoding="utf-8")
    assert find_changes_file(project, out, "1.0.0") == str(changes)


def test_find_dsc_files(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    out = tmp_path
    (project / "debian").mkdir(parents=True)
    (project / "debian" / "control").write_text(
        "Source: mypkg\n", encoding="utf-8"
    )
    (out / "mypkg_1.0.0.dsc").write_text("dsc\n", encoding="utf-8")
    (out / "mypkg_1.0.0.tar.xz").write_bytes(b"xz")
    found = [Path(p).name for p in find_dsc_files(project, out, "1.0.0")]
    assert "mypkg_1.0.0.dsc" in found
    assert "mypkg_1.0.0.tar.xz" in found


def test_find_attachments_vsix(tmp_path: Path) -> None:
    vsix = tmp_path / "ext-3.2.1.vsix"
    vsix.write_bytes(b"vsix")
    assert find_attachments("vsix", tmp_path, "3.2.1", "ext") == [str(vsix)]


def test_have_build_artifacts_debian(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    out = tmp_path
    (project / "debian").mkdir(parents=True)
    (project / "debian" / "control").write_text(
        "Source: mypkg\n\nPackage: mypkg\n", encoding="utf-8"
    )
    assert not have_build_artifacts("debian", project, "1.0", "mypkg", out)
    (out / "mypkg_1.0_amd64.deb").write_bytes(b"deb")
    assert have_build_artifacts("debian", project, "1.0", "mypkg", out)
