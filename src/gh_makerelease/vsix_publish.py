# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Publish VSIX to Visual Studio Marketplace and Open VSX."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from gh_utils_lib import log1, quit

from .context import Context
from .util import read_identity_token


def publish_vsix_marketplaces(
    projectdir: Path | str,
    pkgname: str,
    version: str,
) -> None:
    projectdir = Path(projectdir)
    vsix_rel = f"{pkgname}-{version}.vsix"
    vsix = projectdir / vsix_rel
    vs_id = Path.home() / ".identity" / "azure-devops.id"
    ovsx_id = Path.home() / ".identity" / "open-vsx.id"

    if not vsix.is_file():
        quit(f"VSIX not found: {vsix}")

    vs_pat = read_identity_token(vs_id)
    ovsx_pat = read_identity_token(ovsx_id)

    if not vs_pat:
        log1(f"  Skip Visual Studio Marketplace (no token in {vs_id})")
    else:
        log1("Publishing to Visual Studio Marketplace...")
        env = {**os.environ, "VSCE_PAT": vs_pat}
        r = subprocess.run(
            ["pnpm", "exec", "vsce", "publish", "--packagePath", vsix_rel],
            cwd=str(projectdir),
            env=env,
            check=False,
        )
        if r.returncode != 0:
            quit("vsce publish failed.")

    if not ovsx_pat:
        log1(f"  Skip Open VSX (no token in {ovsx_id})")
    else:
        log1("Publishing to Open VSX...")
        env = {**os.environ, "OVSX_PAT": ovsx_pat}
        r = subprocess.run(
            ["pnpm", "exec", "ovsx", "publish", vsix_rel],
            cwd=str(projectdir),
            env=env,
            check=False,
        )
        if r.returncode != 0:
            quit("ovsx publish failed.")


def step_vsix_publish(ctx: Context) -> None:
    if ctx.project_type != "vsix":
        return
    if ctx.opts.local or ctx.opts.no_publish:
        if ctx.opts.no_publish and not ctx.opts.local:
            log1("Skipping VSIX publish (--no-publish)")
        return
    publish_vsix_marketplaces(ctx.projectdir, ctx.pkgname, ctx.version)
