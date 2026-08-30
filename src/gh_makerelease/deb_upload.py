# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Install built .deb packages locally and dput .changes when configured."""

from __future__ import annotations

import subprocess
import time

from gh_utils_lib import log1, quit, run

from .artifacts import find_changes_file, find_deb_files
from .context import Context
from .util import default_options_file

# Transient post_upload SSH drops are common; retry dput a few times.
_DPUT_ATTEMPTS = 3
_DPUT_RETRY_DELAY_S = 1.0


def _dput_with_retries(host: str, changes_file: str) -> None:
    """Run ``dput -f`` up to *_DPUT_ATTEMPTS* times with a short delay."""
    cmd = ["dput", "-f", host, changes_file]
    last: subprocess.CalledProcessError | None = None
    for attempt in range(1, _DPUT_ATTEMPTS + 1):
        print(" ", " ".join(cmd))
        try:
            subprocess.run(cmd, check=True)
            return
        except subprocess.CalledProcessError as exc:
            last = exc
            if attempt >= _DPUT_ATTEMPTS:
                break
            log1(
                f"dput failed (attempt {attempt}/{_DPUT_ATTEMPTS}); "
                f"retrying in {_DPUT_RETRY_DELAY_S:g}s…"
            )
            time.sleep(_DPUT_RETRY_DELAY_S)
    assert last is not None
    raise last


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
        _dput_with_retries(opts.dput_host, ctx.changes_file)
    else:
        log1(
            "Skipping dput (no -p/--dput-host; set in "
            f"{default_options_file()})"
        )
