# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Prerequisite checks for the detected project type."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from gh_utils_lib import log1, quit

from .context import Context
from .detect import has_rpm_makefile


def check_prereqs(projectdir: Path | str, project_type: str) -> None:
    projectdir = Path(projectdir)
    log1("Checking prerequisites...")
    log1("  inside git repo")
    log1(f"  📌 Project type detected: {project_type}")

    if project_type == "debian":
        n_tool = 0
        if shutil.which("debuild"):
            log1("  ✅ debuild available")
            n_tool += 1
        if shutil.which("dpkg-buildpackage"):
            log1("  ✅ dpkg-buildpackage available")
            n_tool += 1
        if n_tool == 0:
            quit("debuild or dpkg-buildpackage not found.")
        if has_rpm_makefile(projectdir):
            if shutil.which("make"):
                log1("  ✅ make available (rpm/)")
            else:
                quit("make not found (required for rpm/Makefile).")
            if shutil.which("rpmbuild"):
                log1("  ✅ rpmbuild available")
            else:
                quit("rpmbuild not found (required for rpm/Makefile).")
    elif project_type in ("vsix", "nodejs"):
        if shutil.which("pnpm"):
            log1("  ✅ pnpm available")
        else:
            quit("pnpm not found.")

    if shutil.which("gh"):
        log1("  ✅ gh CLI available")
    else:
        quit("gh CLI not found.")

    auth = subprocess.run(
        ["gh", "auth", "status", "-h", "github.com"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if auth.returncode == 0:
        log1("  ✅ gh authenticated")
    else:
        quit("gh not authenticated.")


def step_prereqs(ctx: Context) -> None:
    check_prereqs(ctx.projectdir, ctx.project_type)
