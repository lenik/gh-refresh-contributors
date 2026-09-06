# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for the gh-makerelease → zfr-publish shortcut."""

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


def test_execs_zfr_publish(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, list[str]]] = []

    monkeypatch.setattr(_cli.shutil, "which", lambda name: "/usr/bin/zfr-publish" if name == "zfr-publish" else None)
    monkeypatch.setattr(
        _cli.os,
        "execv",
        lambda path, argv: calls.append((path, list(argv))) or (_ for _ in ()).throw(SystemExit(0)),
    )

    with pytest.raises(SystemExit) as ei:
        _cli.main(["gh-makerelease", "--test", "--unsigned"])
    assert ei.value.code == 0
    assert calls == [("/usr/bin/zfr-publish", ["/usr/bin/zfr-publish", "--test", "--unsigned"])]


def test_falls_back_to_zfr_publish_subcommand(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, list[str]]] = []

    def which(name: str) -> str | None:
        if name == "zfr":
            return "/usr/bin/zfr"
        return None

    monkeypatch.setattr(_cli.shutil, "which", which)
    monkeypatch.setattr(
        _cli.os,
        "execv",
        lambda path, argv: calls.append((path, list(argv))) or (_ for _ in ()).throw(SystemExit(0)),
    )

    with pytest.raises(SystemExit) as ei:
        _cli.main(["gh-makerelease", "-t"])
    assert ei.value.code == 0
    assert calls == [("/usr/bin/zfr", ["/usr/bin/zfr", "publish", "-t"])]


def test_missing_zfr_returns_127(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_cli.shutil, "which", lambda _name: None)
    assert _cli.main(["gh-makerelease"]) == 127
