#!/usr/bin/env python3
# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""gh-makerelease — shortcut for ``zfr-publish``.

Release / publish logic lives in zephyr. This command only finds
``zfr-publish`` (or ``zfr publish``) on PATH and execs it with the same
argv.
"""

from __future__ import annotations

import os
import shutil
import sys


def main(argv: list[str] | None = None) -> int:
    args = list(argv[1:] if argv is not None else sys.argv[1:])

    exe = shutil.which("zfr-publish")
    if exe:
        os.execv(exe, [exe, *args])

    zfr = shutil.which("zfr")
    if zfr:
        os.execv(zfr, [zfr, "publish", *args])

    print(
        "gh-makerelease: zfr-publish not found on PATH "
        "(install the zephyr package)",
        file=sys.stderr,
    )
    return 127


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        raise SystemExit(130)
