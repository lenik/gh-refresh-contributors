# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Unit tests for util helpers (default options)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gh_makerelease.util import (  # noqa: E402
    default_options_file,
    load_default_options,
    read_identity_token,
)


def test_default_options_file_xdg(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert default_options_file() == tmp_path / "xdg" / "gh-makerelease.options"


def test_default_options_file_home(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("HOME", "/tmp/fakehome")
    assert default_options_file() == Path(
        "/tmp/fakehome/.config/gh-makerelease.options"
    )


def test_load_default_options(tmp_path: Path) -> None:
    cfg = tmp_path / "gh-makerelease.options"
    cfg.write_text(
        "# comment\n"
        "\n"
        "-p s1\n"
        "--dput-host=bodz\n"
        "  -l  \n"
        "# trailing\n",
        encoding="utf-8",
    )
    assert load_default_options(cfg) == ["-p", "s1", "--dput-host=bodz", "-l"]


def test_load_default_options_missing(tmp_path: Path) -> None:
    assert load_default_options(tmp_path / "nope") == []


def test_read_identity_token(tmp_path: Path) -> None:
    f = tmp_path / "token.id"
    f.write_text("\n  \n  secret-pat  \n# not used\n", encoding="utf-8")
    assert read_identity_token(f) == "secret-pat"
    assert read_identity_token(tmp_path / "missing") is None
