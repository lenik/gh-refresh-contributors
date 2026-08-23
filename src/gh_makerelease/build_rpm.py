# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""RPM / dist build via rpm/Makefile when present."""

from __future__ import annotations

from pathlib import Path

from gh_utils_lib import log1, run

from .detect import has_rpm_makefile


def build_dist_rpm(projectdir: Path | str) -> None:
    projectdir = Path(projectdir)
    if not has_rpm_makefile(projectdir):
        return
    log1("Building dist and RPM (rpm/Makefile)")
    # rpm depends on spec/dist; srpm is a separate RPM source package.
    run("make", "-C", str(projectdir / "rpm"), "rpm", "srpm")
