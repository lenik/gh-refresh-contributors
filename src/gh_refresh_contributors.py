#!/usr/bin/env python3
# Copyright (C) 2026 Lenik <gh-utils-lenik@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Force GitHub to refresh the contributors list by renaming the default branch."""

from __future__ import annotations

import argparse
import subprocess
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
    run,
    verbose,
)


def gh_default_branch() -> tuple[str, str, int]:
    """Return (name, stderr_or_combined, exit_code)."""
    r = subprocess.run(
        [
            "gh",
            "repo",
            "view",
            "--json",
            "defaultBranchRef",
            "-q",
            ".defaultBranchRef.name",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode != 0:
        err = (r.stdout or "") + (r.stderr or "")
        return "", err.strip(), r.returncode
    return r.stdout.strip(), "", 0


def detect_branch(opt_branch: str) -> str:
    if opt_branch:
        log1(f"Using branch from option: {opt_branch}")
        return opt_branch
    log1("Detecting branch from remote (main/master)...")
    for b in ("main", "master"):
        r = subprocess.run(
            ["git", "rev-parse", "--verify", f"origin/{b}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if r.returncode == 0:
            log1(f"  detected branch: {b}")
            return b
    quit("Could not detect branch (no origin/main or origin/master). Use -b NAME.")


def check_prereqs() -> None:
    log1("Checking prerequisites...")
    r = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if r.returncode != 0:
        quit("Not inside a git repository.")
    log1("  inside git repo")

    r = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode != 0:
        quit("No remote 'origin'.")
    log1(f"  remote origin: {r.stdout.strip()}")

    if not __import__("shutil").which("gh"):
        quit("gh CLI not found.")
    auth = subprocess.run(
        ["gh", "auth", "status", "-h", "github.com"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if auth.returncode != 0:
        quit("gh not authenticated.")
    log1("  gh authenticated")


def _remote_branch_exists(name: str) -> bool:
    r = subprocess.run(
        ["git", "rev-parse", "--verify", f"origin/{name}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return r.returncode == 0


def push_tmp_branch(opt_branch: str, opt_tmp_branch: str) -> None:
    current = subprocess.check_output(
        ["git", "branch", "--show-current"], text=True
    ).strip()
    log1(f"Current local branch: {current}")
    if current == opt_tmp_branch:
        if _remote_branch_exists(opt_tmp_branch):
            print(
                f"  Local branch is already '{opt_tmp_branch}' "
                "and remote exists; continuing."
            )
            log1("  (resume) local and remote tmp branch exist")
            return
        print(f"  Pushing existing local '{opt_tmp_branch}'.")
        run("git", "push", "--force", "origin", opt_tmp_branch)
        return
    if current != opt_branch:
        quit(
            f"Current branch is '{current}', expected '{opt_branch}'. "
            f"Checkout {opt_branch} first."
        )
    log1(f"Renaming local {opt_branch} -> {opt_tmp_branch} and pushing")
    run("git", "branch", "-m", opt_branch, opt_tmp_branch)
    # Temp branch is ephemeral; force so leftover from a previous run
    # doesn't cause non-fast-forward
    run("git", "push", "--force", "origin", opt_tmp_branch)
    if not _remote_branch_exists(opt_tmp_branch):
        quit(f"Remote {opt_tmp_branch} not found after push.")


def set_default_to_tmp(opt_branch: str, opt_tmp_branch: str) -> None:
    default, err, exit_code = gh_default_branch()
    if not default:
        if err:
            if get_log_level() >= 1:
                print(f"  gh stderr: {err}", file=sys.stderr)
            quit(
                "Could not get GitHub default branch. "
                "Run with -v to see gh output."
            )
        quit(
            "Could not get GitHub default branch "
            f"(gh exited {exit_code}; check repo and 'gh auth status')."
        )
    log1(f"GitHub default branch: {default}")
    if default == opt_tmp_branch:
        print(
            f"  GitHub default is already '{opt_tmp_branch}'; "
            "continuing (possible resume)."
        )
        log1("  (resume) default already set to tmp")
        return
    if default != opt_branch:
        quit(
            f"GitHub default branch is '{default}', expected '{opt_branch}'. "
            f"Use -b {default} or fix state."
        )
    if not _remote_branch_exists(opt_tmp_branch):
        quit(
            f"Remote {opt_tmp_branch} must exist before setting default "
            "(run previous step)."
        )
    log1(f"Setting GitHub default to {opt_tmp_branch}")
    run("gh", "repo", "edit", "--default-branch", opt_tmp_branch)
    default, _, _ = gh_default_branch()
    if default != opt_tmp_branch:
        quit(
            f"Failed to set default branch to {opt_tmp_branch} (got: {default})."
        )
    log1(f"  default is now: {default}")


def delete_remote_old(opt_branch: str) -> None:
    if not _remote_branch_exists(opt_branch):
        print(f"  Remote '{opt_branch}' already gone; continuing.")
        log1(f"  (resume) remote {opt_branch} already deleted")
        return
    log1(f"Deleting remote branch {opt_branch}")
    run("git", "push", "origin", "--delete", opt_branch)
    if _remote_branch_exists(opt_branch):
        quit(f"Remote {opt_branch} still exists after delete.")


def rename_back_and_push(opt_branch: str, opt_tmp_branch: str) -> None:
    current = subprocess.check_output(
        ["git", "branch", "--show-current"], text=True
    ).strip()
    log1(f"Current local branch: {current}")
    if current != opt_tmp_branch:
        quit(
            f"Current branch is '{current}', expected '{opt_tmp_branch}'."
        )
    log1(f"Renaming local {opt_tmp_branch} -> {opt_branch} and pushing")
    run("git", "branch", "-m", opt_tmp_branch, opt_branch)
    run("git", "push", "origin", opt_branch)
    if not _remote_branch_exists(opt_branch):
        quit(f"Remote {opt_branch} not found after push.")


def restore_default(opt_branch: str, opt_tmp_branch: str) -> None:
    default, _, _ = gh_default_branch()
    log1(f"GitHub default branch (before restore): {default or '<empty>'}")
    if default == opt_branch:
        print(f"  GitHub default is already '{opt_branch}'; done.")
        log1(f"  (resume) default already {opt_branch}")
        return
    if default != opt_tmp_branch:
        quit(
            f"GitHub default is '{default}', "
            f"expected {opt_tmp_branch} before restore."
        )
    if not _remote_branch_exists(opt_branch):
        quit(f"Remote {opt_branch} missing; cannot set as default.")
    log1(f"Setting GitHub default back to {opt_branch}")
    run("gh", "repo", "edit", "--default-branch", opt_branch)
    default, _, _ = gh_default_branch()
    if default != opt_branch:
        quit(f"Failed to set default branch to {opt_branch} (got: {default}).")
    log1(f"  default is now: {default}")


def delete_remote_tmp(opt_tmp_branch: str) -> None:
    if not _remote_branch_exists(opt_tmp_branch):
        print(f"  Remote '{opt_tmp_branch}' already gone; skipping.")
        log1("  (resume) remote tmp branch already deleted")
        return
    log1(f"Deleting remote branch {opt_tmp_branch}")
    run("git", "push", "origin", "--delete", opt_tmp_branch)
    if _remote_branch_exists(opt_tmp_branch):
        quit(f"Remote {opt_tmp_branch} still exists after delete.")


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="gh-refresh-contributors",
        description=_(
            "Force GitHub to refresh the contributors list by temporarily "
            "renaming the default branch"
        ),
        add_help=False,
    )
    p.add_argument(
        "-b",
        "--branch",
        metavar="NAME",
        default="",
        help=_("Branch to use (default: main or master)"),
    )
    p.add_argument(
        "-t",
        "--tmp-branch",
        metavar="NAME",
        default="temp-refresh-branch",
        help=_("Temporary branch name (default: temp-refresh-branch)"),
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
    p.add_argument("-h", "--help", action="help", help=_("Show help"))
    p.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    init_i18n((argv or sys.argv)[0] if argv or sys.argv else "")
    parser = _build_parser()
    ns = parser.parse_args(None if argv is None else argv[1:])
    for _i in range(ns.quiet):
        quiet()
    for _i in range(ns.verbose):
        verbose()

    log1(f"Starting (LOGLEVEL={get_log_level()})")
    check_prereqs()
    log1("Fetching origin...")
    subprocess.run(
        ["git", "fetch", "origin"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    opt_branch = detect_branch(ns.branch or "")
    opt_tmp_branch = ns.tmp_branch or "temp-refresh-branch"
    if not opt_tmp_branch:
        quit("Tmp branch name is empty.")
    if opt_branch == opt_tmp_branch:
        quit("Branch and tmp-branch must differ.")

    print(f"Using branch='{opt_branch}' tmp-branch='{opt_tmp_branch}'")
    log1(
        "Steps: 1=push tmp, 2=set default to tmp, 3=delete remote old, "
        "4=rename back&push, 5=restore default, 6=delete remote tmp"
    )
    print(f"[1/6] Rename local branch to {opt_tmp_branch} and push")
    push_tmp_branch(opt_branch, opt_tmp_branch)
    print(f"[2/6] Set GitHub default branch to {opt_tmp_branch}")
    set_default_to_tmp(opt_branch, opt_tmp_branch)
    print(f"[3/6] Delete remote {opt_branch}")
    delete_remote_old(opt_branch)
    print(f"[4/6] Rename local back to {opt_branch} and push")
    rename_back_and_push(opt_branch, opt_tmp_branch)
    print(f"[5/6] Restore GitHub default branch to {opt_branch}")
    restore_default(opt_branch, opt_tmp_branch)
    print(f"[6/6] Delete remote {opt_tmp_branch}")
    delete_remote_tmp(opt_tmp_branch)
    print("Done. Contributors list should refresh on GitHub shortly.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        quit("Interrupted.")
