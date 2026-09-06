# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Orchestrate project build/package by calling ``zfr-build`` / ``zfr-package``.

Build and packaging logic lives in zephyr (zfr); this stage only invokes those
CLIs. Falls back to the legacy in-tree builders only when zfr is not on PATH.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from gh_utils_lib import log1, quit

from .artifacts import have_build_artifacts
from .build_debian import build_debian_package
from .build_nodejs import build_nodejs_package
from .build_packaging import build_all_packaging
from .context import Context, Options


def _find_tool(*names: str) -> str | None:
    for name in names:
        path = shutil.which(name)
        if path:
            return path
    return None


def _run_tool(cmd: list[str]) -> None:
    log1(" ".join(cmd))
    subprocess.run(cmd, check=True)


def _default_jobs() -> int:
    import os

    n = os.cpu_count()
    return max(1, int(n or 1))


def _compose_build_argv(opts: Options) -> list[str] | None:
    exe = _find_tool("zfr-build")
    if exe is None:
        zfr = _find_tool("zfr")
        if zfr is None:
            return None
        cmd = [zfr, "build"]
    else:
        cmd = [exe]
    if opts.chdir:
        cmd += ["-C", opts.chdir]
    jobs = opts.jobs if opts.jobs and opts.jobs > 0 else _default_jobs()
    cmd += ["-j", str(jobs)]
    return cmd


def _compose_package_argv(opts: Options) -> list[str] | None:
    exe = _find_tool("zfr-package")
    if exe is None:
        zfr = _find_tool("zfr")
        if zfr is None:
            return None
        cmd = [zfr, "package"]
    else:
        cmd = [exe]
    if opts.chdir:
        cmd += ["-C", opts.chdir]
    jobs = opts.jobs if opts.jobs and opts.jobs > 0 else _default_jobs()
    cmd += ["-j", str(jobs)]

    if opts.local or opts.no_upload:
        cmd.append("-U")
    else:
        cmd.append("-u")

    if opts.dput_host:
        cmd += ["-p", opts.dput_host]
    if opts.no_deb:
        cmd.append("-D")
    if opts.no_rpm:
        cmd.append("-Y")
    if opts.docker or opts.docker_server:
        cmd.append("-d")
        if opts.base_image:
            cmd += ["-B", opts.base_image]
        if opts.docker_server:
            cmd += ["-s", opts.docker_server]
    for opt in opts.dpkg_buildopts:
        if opt == "-b":
            cmd.append("--build-binary")
        elif opt == "-nc":
            cmd.append("--no-pre-clean")
        elif opt in ("-us", "-uc"):
            if "--unsigned" not in cmd:
                cmd.append("--unsigned")
    return cmd


def _legacy_build_project(project_type: str, projectdir: Path, opts: Options) -> None:
    if project_type == "debian":
        if opts.no_deb:
            log1("Skipping debian build (--no-deb)")
            return
        log1("Building debian package (legacy)")
        build_debian_package(projectdir, opts)
    elif project_type in ("vsix", "nodejs"):
        build_nodejs_package(project_type, opts)
    else:
        quit(f"Unknown project type: {project_type}")


def step_build(ctx: Context) -> None:
    """Build (zfr-build) and package (zfr-package), or reuse artifacts."""
    opts = ctx.opts
    need_build = True
    if opts.upload and have_build_artifacts(
        ctx.project_type,
        ctx.projectdir,
        ctx.version,
        ctx.pkgname,
        ctx.builddir,
    ):
        log1("Reusing existing build artifacts (--upload)")
        need_build = False

    if not need_build:
        return

    build_argv = _compose_build_argv(opts)
    package_argv = _compose_package_argv(opts)

    if build_argv is None or package_argv is None:
        log1("zfr-build/zfr-package not on PATH; using legacy builders")
        try:
            _legacy_build_project(ctx.project_type, ctx.projectdir, opts)
        except subprocess.CalledProcessError:
            quit("Build failed.")
        try:
            build_all_packaging(
                ctx.projectdir,
                skip_rpm=ctx.opts.no_rpm,
                jobs=ctx.opts.jobs,
            )
        except subprocess.CalledProcessError:
            quit(
                "Packaging build failed. If rpmbuild reported unpackaged "
                "files (.mo or locale man pages), add matching globs to "
                "packaging/rpm/*.spec %files (or run `zfr ize` / `zfr lint`)."
            )
        return

    try:
        _run_tool(build_argv)
    except subprocess.CalledProcessError:
        quit("Build failed (zfr-build).")

    try:
        _run_tool(package_argv)
    except subprocess.CalledProcessError:
        quit(
            "Packaging failed (zfr-package). If rpmbuild reported unpackaged "
            "files (.mo or locale man pages), add matching globs to "
            "packaging/rpm/*.spec %files (or run `zfr ize` / `zfr lint`)."
        )
