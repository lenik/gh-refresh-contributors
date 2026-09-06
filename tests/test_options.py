# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Unit tests for gh-makerelease CLI option parsing."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

_spec = importlib.util.spec_from_file_location(
    "gh_makerelease_cli",
    SRC / "gh_makerelease.py",
)
assert _spec and _spec.loader
_cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_cli)
parse_options = _cli.parse_options


def test_parse_skip_step_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        _cli,
        "load_default_options",
        lambda: [],
    )
    opts = parse_options(
        [
            "-T",
            "-U",
            "-R",
            "-P",
            "-Y",
            "-D",
            "-I",
            "-l",
        ]
    )
    assert opts.no_tag is True
    assert opts.no_upload is True
    assert opts.no_release is True
    assert opts.no_publish is True
    assert opts.no_rpm is True
    assert opts.no_deb is True
    assert opts.no_install is True
    assert opts.local is True
    assert opts.upload is False


def test_upload_reuse_not_no_dput(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        _cli,
        "load_default_options",
        lambda: [],
    )
    opts = parse_options(["-u"])
    assert opts.upload is True
    assert opts.no_upload is False


def test_parse_chdir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        _cli,
        "load_default_options",
        lambda: [],
    )
    opts = parse_options(["-C", "/tmp/myproject"])
    assert opts.chdir == "/tmp/myproject"
    opts = parse_options(["--chdir", "/var/foo"])
    assert opts.chdir == "/var/foo"


def test_local_implies_no_upload_no_publish(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_cli, "load_default_options", lambda: [])
    opts = parse_options(["-l"])
    assert opts.local is True
    assert opts.no_install is False
    assert opts.no_upload is True
    assert opts.no_publish is True


def test_test_alias_is_local_plus_no_install(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_cli, "load_default_options", lambda: [])
    opts = parse_options(["-t"])
    assert opts.local is True
    assert opts.no_install is True
    assert opts.no_upload is True
    assert opts.no_publish is True
    opts = parse_options(["--test"])
    assert opts.local is True
    assert opts.no_install is True
