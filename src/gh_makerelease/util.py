# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shared helpers for gh-makerelease modules."""

from __future__ import annotations

import os
import shlex
from pathlib import Path

# Re-export run/quit for convenience within the package.
from gh_utils_lib import quit, run  # noqa: F401


def default_options_file() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / "gh-makerelease.options"
    return Path.home() / ".config" / "gh-makerelease.options"


def load_default_options(path: Path | None = None) -> list[str]:
    """Load default CLI tokens from the options file (CLI overrides).

    One token group per line (e.g. ``-p s1`` or ``--dput-host=bodz``).
    Blank lines and ``#`` comments are ignored.
    """
    cfg = path if path is not None else default_options_file()
    if not cfg.is_file():
        return []
    result: list[str] = []
    with cfg.open(encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            result.extend(shlex.split(line))
    return result


def read_identity_token(path: str | Path) -> str | None:
    """First non-empty line from an identity file (trimmed), or None."""
    f = Path(path)
    if not f.is_file():
        return None
    with f.open(encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if line:
                return line
    return None
