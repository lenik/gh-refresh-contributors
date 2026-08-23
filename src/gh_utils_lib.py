# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shared helpers for gh-utils-lenik Python tools."""

from __future__ import annotations

import gettext
import locale
import os
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

TEXT_DOMAIN = "gh-utils-lenik"
try:
    from gh_utils_version import VERSION as _PACKAGED_VERSION
except ImportError:  # uninstalled / tests
    _PACKAGED_VERSION = "2.0.0"
VERSION = os.environ.get("GH_UTILS_VERSION") or _PACKAGED_VERSION

_log_level = 1
_translation: gettext.NullTranslations | None = None


def init_i18n(argv0: str = "") -> gettext.NullTranslations:
    """Bind gettext domain ``gh-utils-lenik`` (safe to call multiple times)."""
    global _translation
    if _translation is not None:
        return _translation
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass

    localedirs: list[str] = []
    env = os.environ.get("GH_UTILS_LOCALEDIR") or os.environ.get("ZEPHYR_LOCALEDIR")
    if env:
        localedirs.append(env)
    if argv0 and "/" in argv0:
        build_po = Path(argv0).resolve().parent / "po"
        if build_po.is_dir():
            localedirs.append(str(build_po))
    here = Path(__file__).resolve().parent
    # src/ → ../po in source tree
    localedirs.append(str(here.parent / "po"))
    localedirs.extend(["/usr/share/locale", "/usr/local/share/locale"])

    for d in localedirs:
        try:
            _translation = gettext.translation(
                TEXT_DOMAIN, localedir=d, fallback=False
            )
            _translation.install()
            return _translation
        except OSError:
            continue
    _translation = gettext.NullTranslations()
    _translation.install()
    return _translation


def _(message: str) -> str:
    if _translation is None:
        init_i18n()
    assert _translation is not None
    return _translation.gettext(message)


def quiet() -> None:
    global _log_level
    _log_level -= 1


def verbose() -> None:
    global _log_level
    _log_level += 1


def get_log_level() -> int:
    return _log_level


def set_log_level(level: int) -> None:
    global _log_level
    _log_level = level


def log0(msg: str) -> None:
    if _log_level >= 0:
        print(msg, file=sys.stderr)


def log1(msg: str) -> None:
    if _log_level >= 1:
        print(msg, file=sys.stderr)


def log2(msg: str) -> None:
    if _log_level >= 2:
        print(msg, file=sys.stderr)


def log3(msg: str) -> None:
    if _log_level >= 3:
        print(msg, file=sys.stderr)


# Bash-style aliases used in ports of _logN helpers.
_log0 = log0
_log1 = log1
_log2 = log2
_log3 = log3


def quit(msg: str) -> NoReturn:
    """Print *msg* to stderr and exit with status 1."""
    print(msg, file=sys.stderr)
    raise SystemExit(1)


def run(*argv: str | Path) -> None:
    """Print ``  cmd`` then run *argv* with ``check=True``."""
    cmd = [str(a) for a in argv]
    print(" ", " ".join(cmd))
    subprocess.run(cmd, check=True)
