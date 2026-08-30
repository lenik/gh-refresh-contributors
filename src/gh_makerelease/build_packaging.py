# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build optional packaging/ targets locally or via .build-host remotes."""

from __future__ import annotations

import os
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path

from gh_utils_lib import log1, run

from .build_host import can_build_local, find_build_host_file, remote_build
from .detect import resolve_rpm_dir


@dataclass(frozen=True)
class PackagingTarget:
    kind: str
    rel_dir: str
    """Directory under project root containing Makefile (or build scripts)."""
    make_goals: tuple[str, ...]
    out_rels: tuple[str, ...]
    """Relative out/ trees to fetch after a remote build (empty for RPM)."""


# Order: rpm first (source/binary packages), then installers.
PACKAGING_TARGETS: tuple[PackagingTarget, ...] = (
    PackagingTarget(
        "rpm",
        "packaging/rpm",
        ("rpm", "srpm"),
        (),
    ),
    PackagingTarget(
        "mingw",
        "packaging/win32/mingw",
        ("local",),
        ("packaging/win32/mingw/out",),
    ),
    PackagingTarget(
        "innosetup",
        "packaging/win32/innosetup",
        ("local",),
        ("packaging/win32/innosetup/out",),
    ),
    PackagingTarget(
        "wix",
        "packaging/win32/wix",
        ("local",),
        ("packaging/win32/wix/out",),
    ),
    PackagingTarget(
        "macos",
        "packaging/macos",
        ("local",),
        ("packaging/macos/out",),
    ),
    PackagingTarget(
        "arch",
        "packaging/arch",
        ("local",),
        ("packaging/arch/out",),
    ),
    PackagingTarget(
        "freebsd",
        "packaging/freebsd",
        ("local",),
        ("packaging/freebsd/out",),
    ),
)


def packaging_dir(projectdir: Path, target: PackagingTarget) -> Path | None:
    if target.kind == "rpm":
        return resolve_rpm_dir(projectdir)
    d = projectdir / target.rel_dir
    if (d / "Makefile").is_file():
        return d
    return None


def list_available_targets(projectdir: Path | str) -> list[PackagingTarget]:
    projectdir = Path(projectdir)
    found: list[PackagingTarget] = []
    for t in PACKAGING_TARGETS:
        if packaging_dir(projectdir, t) is not None:
            found.append(t)
    return found


def can_build_target(projectdir: Path, target: PackagingTarget) -> tuple[bool, str]:
    """Return (ok, mode) where mode is ``local``, ``remote``, or ``skip``."""
    if can_build_local(target.kind):
        return True, "local"
    if find_build_host_file(projectdir, target.kind) is not None:
        return True, "remote"
    return False, "skip"


def _local_make(projectdir: Path, target: PackagingTarget, pkgdir: Path) -> None:
    prev_force = os.environ.get("ZEPHYR_FORCE_LOCAL")
    prev_src = os.environ.get("ZEPHYR_SRCDIR")
    os.environ["ZEPHYR_FORCE_LOCAL"] = "1"
    os.environ["ZEPHYR_SRCDIR"] = str(projectdir)
    try:
        goals = list(target.make_goals)
        # RPM uses %_topdir ($HOME/rpmbuild); do not create project-local
        # rpmbuild/ (lint ZL030 / test_lint_zfr_cli_is_clean).
        run("make", "-C", str(pkgdir), *goals)
    finally:
        if prev_force is None:
            os.environ.pop("ZEPHYR_FORCE_LOCAL", None)
        else:
            os.environ["ZEPHYR_FORCE_LOCAL"] = prev_force
        if prev_src is None:
            os.environ.pop("ZEPHYR_SRCDIR", None)
        else:
            os.environ["ZEPHYR_SRCDIR"] = prev_src


def _merge_rpmbuild_into_topdir(projectdir: Path) -> None:
    """Move project-local rpmbuild/{RPMS,SRPMS,SOURCES} into %_topdir, then remove it."""
    from .artifacts import rpm_topdir

    local = projectdir / "rpmbuild"
    if not local.is_dir():
        return
    top = rpm_topdir()
    for sub in ("RPMS", "SRPMS", "SOURCES", "SPECS"):
        src = local / sub
        if not src.exists():
            continue
        dest = top / sub
        dest.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            for item in src.iterdir():
                target = dest / item.name
                if item.is_dir():
                    shutil.copytree(item, target, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, target)
        else:
            shutil.copy2(src, dest)
    shutil.rmtree(local, ignore_errors=True)


def _remote_make(projectdir: Path, target: PackagingTarget, pkgdir: Path) -> None:
    rel = pkgdir.relative_to(projectdir).as_posix()
    if target.kind == "rpm":
        # Build under a remote project-local TOPDIR, fetch, then merge into %_topdir
        # so the source tree never keeps rpmbuild/ (ZL030).
        goals = " ".join(target.make_goals)
        cmd = [
            f'!make -C {shlex.quote(rel)} TOPDIR="$ZEPHYR_SRCDIR/rpmbuild" {goals}'
        ]
        remote_build(
            projectdir,
            target.kind,
            local_cmd=cmd,
            out_rels=("rpmbuild/RPMS", "rpmbuild/SRPMS", "rpmbuild/SOURCES"),
        )
        _merge_rpmbuild_into_topdir(projectdir)
        return

    cmd = ["make", "-C", rel, *target.make_goals]
    remote_build(
        projectdir,
        target.kind,
        local_cmd=cmd,
        out_rels=target.out_rels,
    )


def build_packaging_target(projectdir: Path | str, target: PackagingTarget) -> bool:
    """Build one packaging target. Return True if built, False if skipped."""
    projectdir = Path(projectdir)
    pkgdir = packaging_dir(projectdir, target)
    if pkgdir is None:
        return False
    ok, mode = can_build_target(projectdir, target)
    if not ok:
        log1(
            f"Skipping packaging/{target.kind}: "
            "no local tools and no .build-host"
        )
        return False
    if mode == "local":
        log1(f"Building packaging/{target.kind} (local)")
        _local_make(projectdir, target, pkgdir)
    else:
        log1(f"Building packaging/{target.kind} (remote .build-host)")
        _remote_make(projectdir, target, pkgdir)
    return True


def build_all_packaging(projectdir: Path | str, *, skip_rpm: bool = False) -> None:
    projectdir = Path(projectdir)
    for target in list_available_targets(projectdir):
        if skip_rpm and target.kind == "rpm":
            log1("Skipping RPM build (--no-rpm)")
            continue
        build_packaging_target(projectdir, target)
