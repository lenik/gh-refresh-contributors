#!/usr/bin/env python3
# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Create a GitHub release with auto-detected project type."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gh_utils_lib import (  # noqa: E402
    VERSION,
    _,
    get_log_level,
    init_i18n,
    log1,
    quiet,
    quit,
    verbose,
)
from gh_makerelease.build import step_build  # noqa: E402
from gh_makerelease.context import Options, ctx_init  # noqa: E402
from gh_makerelease.deb_upload import step_deb_upload  # noqa: E402
from gh_makerelease.detect import step_detect  # noqa: E402
from gh_makerelease.gh_release import step_gh_release  # noqa: E402
from gh_makerelease.git_tag import step_git_tag_prepare, step_git_tag_push  # noqa: E402
from gh_makerelease.prereqs import step_prereqs  # noqa: E402
from gh_makerelease.util import load_default_options  # noqa: E402
from gh_makerelease.vsix_publish import step_vsix_publish  # noqa: E402


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="gh-makerelease",
        description=_(
            "Create a GitHub release with auto-detected project type"
        ),
        add_help=False,
    )
    p.add_argument(
        "-j",
        "--job",
        metavar="N",
        type=int,
        default=0,
        help=_("Parallel jobs for zfr-build/zfr-package (default: CPU cores)"),
    )
    p.add_argument(
        "-C",
        "--chdir",
        metavar="DIR",
        default="",
        help=_("Change to DIR before detecting project"),
    )
    p.add_argument(
        "-b",
        "--build-binary",
        action="store_true",
        help=_("Debian binary-only build (no .dsc)"),
    )
    p.add_argument(
        "-n",
        "--no-pre-clean",
        action="store_true",
        help=_("Reuse build cache"),
    )
    p.add_argument(
        "-u",
        "--upload",
        action="store_true",
        help=_("Reuse existing artifacts; build only if missing"),
    )
    p.add_argument(
        "--unsigned",
        action="store_true",
        help=_("Build unsigned packages"),
    )
    p.add_argument(
        "-p",
        "--dput-host",
        metavar="HOST",
        default="",
        help=_("dput upload host for .changes (debian)"),
    )
    p.add_argument(
        "-d",
        "--docker",
        action="store_true",
        help=_("Build debian package with build4 (Docker)"),
    )
    p.add_argument(
        "-B",
        "--base-image",
        metavar="IMAGE",
        default="b4f-debian:trixie",
        help=_("build4 target image (default: b4f-debian:trixie)"),
    )
    p.add_argument(
        "-s",
        "--docker-server",
        metavar="SERVER",
        default="",
        help=_("Run build4 over SSH on SERVER (implies -d)"),
    )
    p.add_argument(
        "-l",
        "--local",
        action="store_true",
        help=_("Build in local, no tag/push/release (implies -U -P)"),
    )
    p.add_argument(
        "-t",
        "--test",
        action="store_true",
        help=_("Alias for -l -I (local build, skip install)"),
    )
    p.add_argument(
        "-f",
        "--force",
        action="store_true",
        help=_("Replace existing release and tag if present"),
    )
    p.add_argument(
        "-I",
        "--no-install",
        action="store_true",
        help=_("Skip sudo dpkg -i (still find debs/changes)"),
    )
    p.add_argument(
        "-T",
        "--no-tag",
        action="store_true",
        help=_("Skip git tag create/push"),
    )
    p.add_argument(
        "-U",
        "--no-upload",
        action="store_true",
        help=_("Skip dput upload to deb pool (-u reuses build artifacts)"),
    )
    p.add_argument(
        "-R",
        "--no-release",
        action="store_true",
        help=_("Skip GitHub release"),
    )
    p.add_argument(
        "-P",
        "--no-publish",
        action="store_true",
        help=_("Skip VSIX marketplace publish"),
    )
    p.add_argument(
        "-Y",
        "--no-rpm",
        action="store_true",
        help=_("Skip RPM build (packaging/rpm)"),
    )
    p.add_argument(
        "-D",
        "--no-deb",
        action="store_true",
        help=_("Skip Debian debuild"),
    )
    p.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help=_("Verbose logging"),
    )
    p.add_argument(
        "-q",
        "--quiet",
        action="count",
        default=0,
        help=_("Less output"),
    )
    p.add_argument(
        "-h",
        "--help",
        action="help",
        help=_("Show help"),
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}",
    )
    return p


def parse_options(argv: list[str] | None = None) -> Options:
    defaults = load_default_options()
    args_in = list(argv) if argv is not None else sys.argv[1:]
    # Defaults prepended; CLI wins (later argparse values override via parse).
    combined = defaults + args_in

    parser = _build_parser()
    # argparse last-wins for store/store_true when using default then override —
    # with prepended defaults we need a single parse of the combined list.
    ns = parser.parse_args(combined)

    for _ in range(ns.quiet):
        quiet()
    for _ in range(ns.verbose):
        verbose()

    local = bool(ns.local) or bool(ns.test)
    opts = Options(
        force=bool(ns.force),
        local=local,
        upload=bool(ns.upload),
        docker=bool(ns.docker) or bool(ns.docker_server),
        dput_host=ns.dput_host or "",
        base_image=ns.base_image or "b4f-debian:trixie",
        docker_server=ns.docker_server or "",
        no_install=bool(ns.no_install) or bool(ns.test),
        no_tag=bool(ns.no_tag),
        no_upload=bool(ns.no_upload),
        no_release=bool(ns.no_release),
        no_publish=bool(ns.no_publish),
        no_rpm=bool(ns.no_rpm),
        no_deb=bool(ns.no_deb),
        chdir=ns.chdir or "",
        dpkg_buildopts=[],
        jobs=int(ns.job or 0),
    )
    # -l/--local (and -t/--test) imply -U/--no-upload and -P/--no-publish.
    if opts.local:
        opts.no_upload = True
        opts.no_publish = True
    if ns.build_binary:
        opts.dpkg_buildopts.append("-b")
    if ns.unsigned:
        opts.dpkg_buildopts.extend(["-us", "-uc"])
    if ns.no_pre_clean:
        opts.dpkg_buildopts.append("-nc")
    return opts


def main(argv: list[str] | None = None) -> int:
    init_i18n((argv or sys.argv)[0] if argv or sys.argv else "")
    opts = parse_options(None if argv is None else argv[1:])
    log1(f"Starting (LOGLEVEL={get_log_level()})")

    ctx = ctx_init(opts)
    step_detect(ctx)
    step_prereqs(ctx)
    step_git_tag_prepare(ctx)
    step_git_tag_push(ctx)
    step_build(ctx)
    step_vsix_publish(ctx)
    step_deb_upload(ctx)
    step_gh_release(ctx)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        quit("Interrupted.")
