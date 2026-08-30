# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for .build-host parsing and packaging discovery."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gh_makerelease.build_host import (  # noqa: E402
    can_build_local,
    find_build_host_file,
    parse_build_host_text,
)
from gh_makerelease.build_packaging import (  # noqa: E402
    _merge_rpmbuild_into_topdir,
    list_available_targets,
    packaging_dir,
)
from gh_makerelease.detect import has_rpm_makefile, resolve_rpm_dir  # noqa: E402


SAMPLE = """\
# jump host
name: bastion
host: jump.example.com:22
user: ops

name: winbuild
host: 10.0.0.8
user: builder
shell: powershell
build_dir: C:/build/proj
"""


def test_parse_build_host_hops() -> None:
    hosts = parse_build_host_text(SAMPLE)
    assert len(hosts) == 2
    assert hosts[0].name == "bastion"
    assert hosts[1].effective_shell("innosetup") == "powershell"
    assert hosts[1].effective_preserved() is True


def test_find_build_host_win32_fallback(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    home = tmp_path / "home"
    (home / ".config" / "zephyr").mkdir(parents=True)
    (home / ".config" / "zephyr" / "win32.build-host").write_text(
        "host: from-home\n", encoding="utf-8"
    )
    (root / ".config" / "zephyr").mkdir(parents=True)
    found = find_build_host_file(root, "mingw", home=home)
    assert found is not None
    assert found.name == "win32.build-host"


def test_resolve_rpm_prefers_packaging(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "packaging" / "rpm").mkdir(parents=True)
    (project / "packaging" / "rpm" / "Makefile").write_text("all:\n", encoding="utf-8")
    (project / "rpm").mkdir(parents=True)
    (project / "rpm" / "Makefile").write_text("all:\n", encoding="utf-8")
    assert resolve_rpm_dir(project) == project / "packaging" / "rpm"
    assert has_rpm_makefile(project)


def test_list_available_targets(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "packaging" / "win32" / "mingw").mkdir(parents=True)
    (project / "packaging" / "win32" / "mingw" / "Makefile").write_text(
        "all:\n", encoding="utf-8"
    )
    kinds = [t.kind for t in list_available_targets(project)]
    assert kinds == ["mingw"]
    assert packaging_dir(project, list_available_targets(project)[0]) is not None


def test_can_build_local_rpm_matches_rpmbuild() -> None:
    # Smoke: returns bool without raising.
    assert isinstance(can_build_local("rpm"), bool)


def test_merge_rpmbuild_into_topdir_skips_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    top = tmp_path / "home-rpmbuild"
    src = tmp_path / "packaging-rpm-out"
    (top / "RPMS" / "noarch").mkdir(parents=True)
    (src / "RPMS" / "noarch").mkdir(parents=True)
    (top / "RPMS" / "noarch" / "keep-1.rpm").write_bytes(b"old-keep")
    (top / "RPMS" / "noarch" / "same-1.rpm").write_bytes(b"old-same")
    (src / "RPMS" / "noarch" / "same-1.rpm").write_bytes(b"new-same")
    (src / "RPMS" / "noarch" / "fresh-1.rpm").write_bytes(b"new-fresh")
    (src / "SRPMS").mkdir(parents=True)
    (src / "SRPMS" / "fresh-1.src.rpm").write_bytes(b"srpm")

    monkeypatch.setattr(
        "gh_makerelease.artifacts.rpm_topdir", lambda: top
    )
    _merge_rpmbuild_into_topdir(src)

    assert (top / "RPMS" / "noarch" / "keep-1.rpm").read_bytes() == b"old-keep"
    assert (top / "RPMS" / "noarch" / "same-1.rpm").read_bytes() == b"old-same"
    assert (top / "RPMS" / "noarch" / "fresh-1.rpm").read_bytes() == b"new-fresh"
    assert (top / "SRPMS" / "fresh-1.src.rpm").read_bytes() == b"srpm"
