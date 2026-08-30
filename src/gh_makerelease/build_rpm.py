# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""RPM / dist build via packaging/rpm/Makefile when present."""

from __future__ import annotations

from pathlib import Path

from .build_packaging import PackagingTarget, build_packaging_target


def build_dist_rpm(projectdir: Path | str) -> None:
    """Build RPM/SRPM if packaging/rpm (or legacy rpm/) exists and is buildable."""
    target = PackagingTarget(
        "rpm",
        "packaging/rpm",
        ("rpm", "srpm"),
        (),
    )
    build_packaging_target(projectdir, target)
