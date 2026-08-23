# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Install built .deb packages locally and dput .changes when configured."""

from __future__ import annotations

from gh_utils_lib import log1, quit, run

from .artifacts import find_changes_file, find_deb_files
from .context import Context
from .util import default_options_file


def step_deb_upload(ctx: Context) -> None:
    if ctx.project_type != "debian":
        return

    opts = ctx.opts
    assert ctx.builddir is not None
    ctx.deb_files = find_deb_files(ctx.projectdir, ctx.builddir, ctx.version)
    if not ctx.deb_files:
        quit("No .deb files found.")
    log1(f"Debian files: {' '.join(ctx.deb_files)}")

    if not opts.no_install:
        run("sudo", "dpkg", "-i", *ctx.deb_files)

    ctx.changes_file = find_changes_file(
        ctx.projectdir, ctx.builddir, ctx.version
    )
    if not ctx.changes_file:
        quit("No .changes file found.")
    log1(f"Changes file: {ctx.changes_file}")

    if opts.local or opts.no_upload:
        if opts.no_upload and not opts.local:
            log1("Skipping dput (--no-upload)")
        return

    if opts.dput_host:
        run("dput", "-f", opts.dput_host, ctx.changes_file)
    else:
        log1(
            "Skipping dput (no -p/--dput-host; set in "
            f"{default_options_file()})"
        )
