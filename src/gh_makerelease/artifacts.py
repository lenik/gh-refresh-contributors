# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Locate version-scoped build outputs for install / upload / release."""

from __future__ import annotations

from pathlib import Path

from gh_utils_lib import log1, quit, run

from .context import Context, ctx_reset_artifacts
from .detect import has_rpm_makefile


def find_attachments(
    project_type: str,
    projectdir: Path | str,
    version: str,
    pkg: str,
) -> list[str]:
    projectdir = Path(projectdir)
    found: list[str] = []
    if project_type == "vsix":
        for f in projectdir.glob(f"{pkg}-{version}.vsix"):
            if f.is_file():
                found.append(str(f))
    elif project_type == "nodejs":
        for f in projectdir.glob(f"{pkg}-{version}-dist.zip"):
            if f.is_file():
                found.append(str(f))
    return found


def _control_packages(control: Path, field: str) -> list[str]:
    pkgs: list[str] = []
    if not control.is_file():
        return pkgs
    prefix = f"{field}:"
    with control.open(encoding="utf-8") as fh:
        for line in fh:
            if line.startswith(prefix):
                pkg = line.split(":", 1)[1].strip()
                if pkg:
                    pkgs.append(pkg)
    return pkgs


def find_deb_files(
    project_dir: Path | str,
    output_dir: Path | str,
    version: str,
) -> list[str]:
    """Find .deb files for all Package: names in debian/control (incl. -dbgsym)."""
    project_dir = Path(project_dir)
    output_dir = Path(output_dir)
    found: list[str] = []
    for pkg in _control_packages(project_dir / "debian" / "control", "Package"):
        for f in output_dir.glob(f"{pkg}_{version}_*.deb"):
            if f.is_file():
                found.append(str(f))
        for f in output_dir.glob(f"{pkg}-dbgsym_{version}_*.deb"):
            if f.is_file():
                found.append(str(f))
    return found


def find_artifacts_dir(dir_path: Path | str) -> Path | None:
    d = Path(dir_path)
    while True:
        art = d / "artifacts"
        if art.is_dir():
            return art
        parent = d.parent
        if parent == d:
            return None
        d = parent


def find_changes_file(
    project_dir: Path | str,
    output_dir: Path | str,
    version: str,
) -> str:
    project_dir = Path(project_dir)
    output_dir = Path(output_dir)
    for pkg in _control_packages(project_dir / "debian" / "control", "Source"):
        matches = sorted(
            str(f)
            for f in output_dir.glob(f"{pkg}_{version}_*.changes")
            if f.is_file()
        )
        if matches:
            return matches[0]
    return ""


def find_rpm_artifacts(
    projectdir: Path | str,
    pkg: str,
    version: str,
) -> list[str]:
    projectdir = Path(projectdir)
    topdir = projectdir / "rpmbuild"
    if not topdir.is_dir():
        return []
    found: list[str] = []
    rpms = topdir / "RPMS"
    if rpms.is_dir():
        for arch_dir in rpms.iterdir():
            if not arch_dir.is_dir():
                continue
            for f in arch_dir.glob(f"{pkg}-{version}-*.rpm"):
                if f.is_file():
                    found.append(str(f))
    srpm = topdir / "SRPMS"
    if srpm.is_dir():
        for f in srpm.glob(f"{pkg}-{version}-*.rpm"):
            if f.is_file():
                found.append(str(f))
    return found


def find_dist_tarball(
    projectdir: Path | str,
    pkg: str,
    version: str,
) -> str | None:
    projectdir = Path(projectdir)
    candidates = [
        projectdir / "rpmbuild" / "SOURCES" / f"{pkg}-{version}.tar.xz",
        projectdir / "rpmbuild" / "SOURCES" / f"{pkg}-{version}.tar.gz",
        projectdir / "rpmbuild" / "SOURCES" / f"{pkg}_{version}.orig.tar.xz",
        projectdir / "rpmbuild" / "SOURCES" / f"{pkg}_{version}.orig.tar.gz",
    ]
    for f in candidates:
        if f.is_file():
            return str(f)
    return None


def find_dsc_files(
    project_dir: Path | str,
    output_dir: Path | str,
    version: str,
) -> list[str]:
    project_dir = Path(project_dir)
    output_dir = Path(output_dir)
    found: list[str] = []
    suffixes = [
        f"_{version}.dsc",
        f"_{version}.tar.xz",
        f"_{version}.tar.gz",
        f"_{version}.orig.tar.xz",
        f"_{version}.orig.tar.gz",
        f"_{version}.debian.tar.xz",
        f"_{version}.debian.tar.gz",
    ]
    for pkg in _control_packages(project_dir / "debian" / "control", "Source"):
        for suf in suffixes:
            f = output_dir / f"{pkg}{suf}"
            if f.is_file():
                found.append(str(f))
    return found


def have_build_artifacts(
    project_type: str,
    projectdir: Path | str,
    version: str,
    pkg: str,
    builddir: Path | str | None,
) -> bool:
    """True if version-scoped build outputs already exist (for --upload reuse)."""
    projectdir = Path(projectdir)
    if project_type == "debian":
        if builddir is None:
            return False
        if not find_deb_files(projectdir, builddir, version):
            return False
    elif project_type in ("vsix", "nodejs"):
        if not find_attachments(project_type, projectdir, version, pkg):
            return False
    else:
        return False

    if has_rpm_makefile(projectdir):
        if not find_rpm_artifacts(projectdir, pkg, version):
            return False
    return True


def step_collect_artifacts(ctx: Context) -> None:
    """Collect release attachments into ctx.attachments / deb_files / tarball."""
    ctx_reset_artifacts(ctx)

    if ctx.project_type == "debian":
        assert ctx.builddir is not None
        ctx.deb_files = find_deb_files(ctx.projectdir, ctx.builddir, ctx.version)
        ctx.attachments.extend(ctx.deb_files)
        ctx.attachments.extend(
            find_dsc_files(ctx.projectdir, ctx.builddir, ctx.version)
        )

    ctx.attachments.extend(
        find_attachments(
            ctx.project_type, ctx.projectdir, ctx.version, ctx.pkgname
        )
    )
    ctx.attachments.extend(
        find_rpm_artifacts(ctx.projectdir, ctx.pkgname, ctx.version)
    )

    tarball = find_dist_tarball(ctx.projectdir, ctx.pkgname, ctx.version)
    if tarball:
        ctx.tarball = tarball
        log1(f"Using dist tarball {ctx.tarball}")
    else:
        log1("Creating source tarball preserving original sources")
        ctx.tarball = f"{ctx.pkgname}-{ctx.version}.tar.gz"
        run(
            "git",
            "archive",
            "--format=tar.gz",
            f"--prefix={ctx.pkgname}-{ctx.version}/",
            "-o",
            ctx.tarball,
            "HEAD",
        )

    if not ctx.attachments and not ctx.tarball:
        quit("No build artifacts produced.")
    log1(f"Attachments: {ctx.tarball} {' '.join(ctx.attachments)}")
