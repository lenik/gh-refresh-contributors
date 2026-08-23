# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""gh-makerelease package: modular GitHub release builder."""

from __future__ import annotations

__all__ = ["Context", "Options", "ctx_init"]

from .context import Context, Options, ctx_init
