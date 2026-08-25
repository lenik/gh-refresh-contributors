# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Orchestrate project build (debian / vsix / nodejs) and optional RPM."""

from __future__ import annotations

import subprocess
from pathlib import Path

from gh_utils_lib import log1, quit

from .artifacts import have_build_artifacts
from .build_debian import build_debian_package
from .build_nodejs import build_nodejs_package
from .build_rpm import build_dist_rpm
from .context import Context, Options


def build_project(
    project_type: str,
    projectdir: Path | str,
    opts: Options,
) -> None:
    projectdir = Path(projectdir)
    if project_type == "debian":
        if opts.no_deb:
            log1("Skipping debian build (--no-deb)")
            return
        log1("Building debian package")
        build_debian_package(projectdir, opts)
    elif project_type in ("vsix", "nodejs"):
        build_nodejs_package(project_type, opts)
    else:
        quit(f"Unknown project type: {project_type}")


def step_build(ctx: Context) -> None:
    """Build or reuse artifacts into the building context."""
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

    if need_build:
        try:
            build_project(ctx.project_type, ctx.projectdir, opts)
        except subprocess.CalledProcessError:
            quit("Build failed.")
        if ctx.opts.no_rpm:
            log1("Skipping RPM build (--no-rpm)")
        else:
            try:
                build_dist_rpm(ctx.projectdir)
            except subprocess.CalledProcessError:
                quit(
                    "RPM/dist build failed. If rpmbuild reported unpackaged "
                    "files (.mo or locale man pages), add matching globs to "
                    "rpm/*.spec %files (or run `zfr ize` / `zfr lint`)."
                )
