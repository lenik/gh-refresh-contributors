# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""VSIX / Node.js package build (pnpm package)."""

from __future__ import annotations

from gh_utils_lib import log1, quit, run

from .context import Options


def build_nodejs_package(project_type: str, opts: Options) -> None:
    if opts.docker:
        quit("Docker/build4 (-d/-s) is only supported for debian projects.")
    if project_type == "vsix":
        log1("Building vsix package")
        run("pnpm", "package")
    elif project_type == "nodejs":
        log1("Building nodejs package")
        run("pnpm", "package")
    else:
        quit(f"build_nodejs_package: unexpected type {project_type}")
