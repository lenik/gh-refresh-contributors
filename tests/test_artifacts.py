# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Unit tests for artifact discovery."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gh_makerelease.artifacts import (  # noqa: E402
    find_attachments,
    find_changes_file,
    find_deb_files,
    find_debian_source_tarball,
    find_dsc_files,
    have_build_artifacts,
    step_collect_artifacts,
)
from gh_makerelease.context import Context, Options  # noqa: E402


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
    (out / "mypkg_1.0.0.debian.tar.xz").write_bytes(b"dxz")
    found = [Path(p).name for p in find_dsc_files(project, out, "1.0.0")]
    assert "mypkg_1.0.0.dsc" in found
    assert "mypkg_1.0.0.debian.tar.xz" in found
    assert "mypkg_1.0.0.tar.xz" not in found


def test_find_debian_source_tarball(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    out = tmp_path
    (project / "debian").mkdir(parents=True)
    (project / "debian" / "control").write_text(
        "Source: mypkg\n", encoding="utf-8"
    )
    upstream = out / "mypkg_1.0.0.tar.xz"
    upstream.write_bytes(b"xz")
    assert find_debian_source_tarball(project, out, "1.0.0") == str(upstream)


def test_step_collect_single_source_tarball_debian_and_rpm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "proj"
    out = tmp_path
    (project / "debian").mkdir(parents=True)
    (project / "packaging" / "rpm").mkdir(parents=True)
    (project / "packaging" / "rpm" / "Makefile").write_text("all:\n", encoding="utf-8")
    (project / "debian" / "control").write_text(
        "Source: mypkg\n\nPackage: mypkg\n", encoding="utf-8"
    )
    (out / "mypkg_1.0_amd64.deb").write_bytes(b"deb")
    (out / "mypkg_1.0.dsc").write_text("dsc\n", encoding="utf-8")
    deb_tar = out / "mypkg_1.0.tar.xz"
    deb_tar.write_bytes(b"deb-tar")
    topdir = tmp_path / "rpmbuild-home"
    rpm_tar = topdir / "SOURCES" / "mypkg-1.0.tar.xz"
    rpm_tar.parent.mkdir(parents=True)
    rpm_tar.write_bytes(b"rpm-tar")
    src_rpm = topdir / "SRPMS" / "mypkg-1.0-1.src.rpm"
    src_rpm.parent.mkdir(parents=True)
    src_rpm.write_bytes(b"srcrpm")
    bin_rpm = topdir / "RPMS" / "noarch" / "mypkg-1.0-1.noarch.rpm"
    bin_rpm.parent.mkdir(parents=True)
    bin_rpm.write_bytes(b"rpm")
    monkeypatch.setattr(
        "gh_makerelease.artifacts.rpm_topdir", lambda: topdir
    )

    ctx = Context(projectdir=project, opts=Options())
    ctx.project_type = "debian"
    ctx.version = "1.0"
    ctx.pkgname = "mypkg"
    ctx.builddir = out

    step_collect_artifacts(ctx)

    assert ctx.tarball == str(deb_tar)
    names = [Path(p).name for p in ctx.attachments]
    assert "mypkg_1.0_amd64.deb" in names
    assert "mypkg_1.0.dsc" in names
    assert "mypkg-1.0-1.noarch.rpm" in names
    assert "mypkg-1.0-1.src.rpm" in names
    assert "mypkg_1.0.tar.xz" not in names
    assert "mypkg-1.0.tar.xz" not in names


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
