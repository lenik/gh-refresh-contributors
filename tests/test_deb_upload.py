# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for Debian dput upload retries."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gh_makerelease import deb_upload  # noqa: E402


def test_dput_with_retries_succeeds_first_try(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runs: list[list[str]] = []

    def fake_run(cmd, check=True):  # type: ignore[no-untyped-def]
        runs.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(deb_upload.subprocess, "run", fake_run)
    sleeps: list[float] = []
    monkeypatch.setattr(deb_upload.time, "sleep", sleeps.append)

    deb_upload._dput_with_retries("s1", "/tmp/pkg.changes")
    assert runs == [["dput", "-f", "s1", "/tmp/pkg.changes"]]
    assert sleeps == []


def test_dput_with_retries_retries_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = {"n": 0}

    def fake_run(cmd, check=True):  # type: ignore[no-untyped-def]
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise subprocess.CalledProcessError(1, cmd)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(deb_upload.subprocess, "run", fake_run)
    sleeps: list[float] = []
    monkeypatch.setattr(deb_upload.time, "sleep", sleeps.append)

    deb_upload._dput_with_retries("s1", "/tmp/pkg.changes")
    assert attempts["n"] == 3
    assert sleeps == [1.0, 1.0]


def test_dput_with_retries_raises_after_exhaustion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run(cmd, check=True):  # type: ignore[no-untyped-def]
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(deb_upload.subprocess, "run", fake_run)
    sleeps: list[float] = []
    monkeypatch.setattr(deb_upload.time, "sleep", sleeps.append)

    with pytest.raises(subprocess.CalledProcessError):
        deb_upload._dput_with_retries("s1", "/tmp/pkg.changes")
    assert sleeps == [1.0, 1.0]
