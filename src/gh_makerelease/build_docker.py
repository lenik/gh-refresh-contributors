# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Debian package build via build4 (legacy fallback when zfr-package is missing).

Canonical implementation: ``zfr_lib.pkg_docker`` / ``zfr package -d``.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
from pathlib import Path

from gh_utils_lib import log1, quit, run

from .context import Context, Options


def prepare_build4_image(src: str) -> str:
    if ":" in src:
        name, tag = src.rsplit(":", 1)
    else:
        name, tag = src, "latest"
    dst = f"{name}:{tag}-build4"

    log1(f"Preparing build4 image {dst} from {src}")
    subprocess.run(["docker", "pull", src], check=False)
    # Interactive ENTRYPOINT ["/bin/bash","-i"] breaks build4's sh -c / argv form.
    dockerfile = f"FROM {src}\nENTRYPOINT []\n"
    build = subprocess.run(
        ["docker", "build", "-t", dst, "-"],
        input=dockerfile,
        text=True,
        check=False,
    )
    if build.returncode != 0:
        quit(f"Could not prepare build4 image from {src}")
    return dst


def _debian_build_inner(name: str, dpkg_buildopts: list[str]) -> str:
    opts_q = " ".join(shlex.quote(o) for o in dpkg_buildopts)
    if opts_q:
        opts_q += " "
    return f"""set -euo pipefail
cd {shlex.quote(name)}
if ! command -v debuild >/dev/null 2>&1 && ! command -v dpkg-buildpackage >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends build-essential debhelper devscripts dpkg-dev fakeroot
fi
if command -v mk-build-deps >/dev/null 2>&1 && [ -f debian/control ]; then
  mk-build-deps -i -r -t 'apt-get -y --no-install-recommends' || true
fi
if command -v debuild >/dev/null 2>&1; then
  debuild {opts_q}
else
  dpkg-buildpackage {opts_q}
fi"""


def build4_debian(projectdir: Path | str, opts: Options) -> None:
    """build4 mounts cwd at -w; cd to package parent and run from /workspace/<name>."""
    projectdir = Path(projectdir)
    parent = projectdir.parent
    name = projectdir.name

    if not shutil.which("build4"):
        quit("build4 not found (required for -d/--docker).")
    if not shutil.which("docker"):
        quit("docker not found (required for -d/--docker).")

    target = prepare_build4_image(opts.base_image)
    log1(f"build4 target={target} (from {opts.base_image}) package={name}")

    inner = _debian_build_inner(name, opts.dpkg_buildopts)
    build_cmd = f"bash -lc {shlex.quote(inner)}"

    print(" ", " ".join(["build4", "-t", target, "-w", "/workspace", "--", build_cmd]))
    subprocess.run(
        ["build4", "-t", target, "-w", "/workspace", "--", build_cmd],
        cwd=str(parent),
        check=True,
    )


def build4_debian_remote(projectdir: Path | str, opts: Options) -> None:
    projectdir = Path(projectdir)
    server = opts.docker_server
    parent = projectdir.parent
    name = projectdir.name

    log1(f"build4 remote ssh={server} base-image={opts.base_image}")
    if not shutil.which("rsync"):
        quit("rsync not found (required for -s/--docker-server).")

    try:
        remote_root = subprocess.check_output(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                server,
                "mktemp -d /tmp/gh-makerelease-XXXXXX",
            ],
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        quit(f"Could not create remote temp dir on {server}.")

    remote_parent = f"{remote_root}/work"
    remote_pkg = f"{remote_parent}/{name}"

    log1(f"Remote workdir: {server}:{remote_pkg}")
    subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            server,
            f"mkdir -p {shlex.quote(remote_pkg)}",
        ],
        check=True,
    )
    run(
        "rsync",
        "-a",
        "--delete",
        "--exclude",
        ".git/modules/",
        f"{projectdir}/",
        f"{server}:{remote_pkg}/",
    )

    build_inner = _debian_build_inner(name, opts.dpkg_buildopts)
    build_cmd = f"bash -lc {shlex.quote(build_inner)}"

    remote_script = f"""set -euo pipefail
command -v build4 >/dev/null || {{ echo "build4 not found on {server}" >&2; exit 1; }}
command -v docker >/dev/null || {{ echo "docker not found on {server}" >&2; exit 1; }}
docker pull {shlex.quote(opts.base_image)} || true
src={shlex.quote(opts.base_image)}
if [[ "$src" == *:* ]]; then
  dst="${{src%:*}}:${{src##*:}}-build4"
else
  dst="${{src}}:latest-build4"
fi
printf 'FROM %s\\nENTRYPOINT []\\n' "$src" | docker build -t "$dst" -
cd {shlex.quote(remote_parent)}
build4 -t "$dst" -w /workspace -- {shlex.quote(build_cmd)}
"""
    remote = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", server, "bash", "-s"],
        input=remote_script,
        text=True,
        check=False,
    )
    if remote.returncode != 0:
        subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                server,
                f"rm -rf {shlex.quote(remote_root)}",
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        quit(f"Remote build4 failed on {server}.")

    run(
        "rsync",
        "-a",
        f"--include={name}_*.deb",
        f"--include={name}-*_*.deb",
        f"--include={name}_*.dsc",
        f"--include={name}_*.changes",
        f"--include={name}_*.buildinfo",
        f"--include={name}_*.tar.*",
        f"--include={name}_*.orig.tar.*",
        f"--include={name}_*.debian.tar.*",
        "--exclude=*",
        f"{server}:{remote_parent}/",
        f"{parent}/",
    )

    subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            server,
            f"rm -rf {shlex.quote(remote_root)}",
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def build4_debian_for_ctx(ctx: Context) -> None:
    opts = ctx.opts
    if opts.docker_server:
        build4_debian_remote(ctx.projectdir, opts)
    else:
        build4_debian(ctx.projectdir, opts)
