# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Local or dockerized Debian package build."""

from __future__ import annotations

import shutil
from pathlib import Path

from gh_utils_lib import run

from .build_docker import build4_debian, build4_debian_remote
from .context import Options


def build_debian_package(projectdir: Path | str, opts: Options) -> None:
    projectdir = Path(projectdir)
    if opts.docker:
        if opts.docker_server:
            build4_debian_remote(projectdir, opts)
        else:
            build4_debian(projectdir, opts)
    else:
        if shutil.which("debuild"):
            run("debuild", *opts.dpkg_buildopts)
        else:
            run("dpkg-buildpackage", *opts.dpkg_buildopts)
