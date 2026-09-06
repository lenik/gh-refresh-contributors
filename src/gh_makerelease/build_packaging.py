# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build packaging/ targets (legacy fallback when zfr-package is missing).

Canonical implementation: ``zfr_lib.pkg`` / ``zfr package``.
"""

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


def _local_make(projectdir: Path, target: PackagingTarget, pkgdir: Path, *, jobs: int = 0) -> None:
    prev_force = os.environ.get("ZEPHYR_FORCE_LOCAL")
    prev_src = os.environ.get("ZEPHYR_SRCDIR")
    prev_makeflags = os.environ.get("MAKEFLAGS")
    os.environ["ZEPHYR_FORCE_LOCAL"] = "1"
    os.environ["ZEPHYR_SRCDIR"] = str(projectdir)
    if jobs and jobs > 0:
        os.environ["MAKEFLAGS"] = f"-j{jobs}"
    try:
        # Local RPM uses Makefile default TOPDIR (%_topdir / $HOME/rpmbuild).
        run("make", "-C", str(pkgdir), *target.make_goals)
    finally:
        if prev_force is None:
            os.environ.pop("ZEPHYR_FORCE_LOCAL", None)
        else:
            os.environ["ZEPHYR_FORCE_LOCAL"] = prev_force
        if prev_src is None:
            os.environ.pop("ZEPHYR_SRCDIR", None)
        else:
            os.environ["ZEPHYR_SRCDIR"] = prev_src
        if prev_makeflags is None:
            os.environ.pop("MAKEFLAGS", None)
        else:
            os.environ["MAKEFLAGS"] = prev_makeflags


def _merge_rpmbuild_into_topdir(src: Path) -> None:
    """Add files from *src* into ``%_topdir`` without overwriting or deleting.

    Safe additive merge into ``$HOME/rpmbuild`` (or ``rpm --eval '%{_topdir}'``):
    existing files are left untouched; nothing under ``%_topdir`` is removed.
    """
    from .artifacts import rpm_topdir

    if not src.is_dir():
        return
    top = rpm_topdir()
    added = 0
    skipped = 0
    for sub in ("RPMS", "SRPMS", "SOURCES", "SPECS"):
        src_sub = src / sub
        if not src_sub.exists():
            continue
        dest_sub = top / sub
        dest_sub.mkdir(parents=True, exist_ok=True)
        if not src_sub.is_dir():
            continue
        for item in src_sub.rglob("*"):
            if not item.is_file():
                continue
            rel = item.relative_to(src_sub)
            dest = dest_sub / rel
            if dest.exists():
                skipped += 1
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dest)
            added += 1
    if added or skipped:
        log1(
            f"Merged RPM artifacts into {top} "
            f"(added={added}, skipped_existing={skipped})"
        )


def _remote_make(projectdir: Path, target: PackagingTarget, pkgdir: Path) -> None:
    rel = pkgdir.relative_to(projectdir).as_posix()
    if target.kind == "rpm":
        # Build under packaging/rpm/out in the synced tree, fetch back, then
        # add new files into %_topdir (never overwrite or delete there).
        # When not preserved, remote_build removes only the remote build_dir.
        out_rel = f"{rel}/out"
        goals = " ".join(target.make_goals)
        cmd = [
            f'!make -C {shlex.quote(rel)} '
            f'TOPDIR="$ZEPHYR_SRCDIR/{out_rel}" {goals}'
        ]
        remote_build(
            projectdir,
            target.kind,
            local_cmd=cmd,
            out_rels=(out_rel,),
        )
        _merge_rpmbuild_into_topdir(projectdir / out_rel)
        return

    cmd = ["make", "-C", rel, *target.make_goals]
    remote_build(
        projectdir,
        target.kind,
        local_cmd=cmd,
        out_rels=target.out_rels,
    )


def build_packaging_target(
    projectdir: Path | str,
    target: PackagingTarget,
    *,
    jobs: int = 0,
) -> bool:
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
        _local_make(projectdir, target, pkgdir, jobs=jobs)
    else:
        log1(f"Building packaging/{target.kind} (remote .build-host)")
        _remote_make(projectdir, target, pkgdir)
    return True


def build_all_packaging(
    projectdir: Path | str,
    *,
    skip_rpm: bool = False,
    jobs: int = 0,
) -> None:
    projectdir = Path(projectdir)
    for target in list_available_targets(projectdir):
        if skip_rpm and target.kind == "rpm":
            log1("Skipping RPM build (--no-rpm)")
            continue
        build_packaging_target(projectdir, target, jobs=jobs)
