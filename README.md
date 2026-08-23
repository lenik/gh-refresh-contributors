# gh-utils-lenik

GitHub CLI helper tools: refresh repository contributors list and create
releases from `debian/changelog`.

**Author:** Lenik <gh-utils-lenik@bodz.net>  
**Copyright:** 2026  
**License:** AGPL-3.0-or-later

## Requirements

- Git
- [GitHub CLI](https://cli.github.com/) (`gh`), authenticated (`gh auth login`)
- Repository with remote `origin` pointing to the GitHub repo
- Build: meson, ninja-build, asciidoctor, bash-shlib

## Tools

### gh-refresh-contributors

Force GitHub to refresh the repository contributors list by temporarily renaming the default branch and renaming it back.

```bash
gh-refresh-contributors [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `-b`, `--branch NAME` | Branch to use (default: auto-detect main or master) |
| `-t`, `--tmp-branch NAME` | Temporary branch name (default: temp-refresh-branch) |
| `-v`, `--verbose` | Verbose logging |
| `-q`, `--quiet` | Less output |
| `-h`, `--help` | Show help |

### gh-makerelease

Detects debian (if `debian/control` exists), vsix (if `package.json` contains `vsce package` script), or nodejs (if `package.json` exists) projects. When `rpm/Makefile` is present, also builds a source tarball and RPM packages (`make -C rpm rpm srpm`) and attaches them to the GitHub release.

Step modules live in `src/gh-makerelease/` (installed under `/usr/lib/*/gh-utils-lenik/gh-makerelease/`) and share a building context (`ctx_*`) for project path, type, version, tag, build dir, and artifacts.

| Module | Responsibility |
|--------|----------------|
| `context.bash` | Shared `ctx_*` building context |
| `detect.bash` / `prereqs.bash` | Project type, version, tool checks |
| `git-tag.bash` | Tag prepare / create / push |
| `build-debian.bash` / `build-docker.bash` / `build-rpm.bash` / `build-nodejs.bash` | Package builds |
| `artifacts.bash` | Find version-scoped outputs |
| `deb-upload.bash` | Local `dpkg -i` + `dput` |
| `vsix-publish.bash` | Marketplace / Open VSX publish |
| `gh-release.bash` | GitHub release create |

```bash
gh-makerelease [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `-b`, `--build-binary` | Debian binary-only build (no `.dsc`; default is full source+binary) |
| `-n`, `--no-pre-clean` | Reuse Debian build cache |
| `-u`, `--upload` | Reuse existing artifacts; build only if missing |
| `--unsigned` | Build unsigned Debian packages |
| `-p`, `--dput-host HOST` | `dput` upload host for `.changes` (or set in `~/.config/gh-makerelease.options`) |
| `-d`, `--docker` | Build debian package with `build4` (default image `b4f-debian:trixie`) |
| `-B`, `--base-image IMAGE` | `build4` target image (`b4f-<distro>:<dist>` = distro with CDN mirrors) |
| `-s`, `--docker-server SERVER` | Run `build4` over SSH on SERVER (implies `-d`) |
| `-l`, `--local` | Build only; no tag/push/marketplace/release |
| `-f`, `--force` | Replace existing release and tag if present |
| `-v`, `--verbose` | Verbose logging |
| `-q`, `--quiet` | Less output |
| `-h`, `--help` | Show help |

**Project type detection:**

| Type | Version Source | Build Command | Release Attachments |
|------|---------------|---------------|---------------------|
| debian | `debian/changelog` | `debuild` full (source+binary; + `make -C rpm rpm srpm` when `rpm/Makefile` exists) | `{pkg}_{version}_*.deb`, `{pkg}_{version}.dsc` (+ debian source tarballs), version-matched dist tarball + `{pkg}-{version}-*.rpm` / `.src.rpm` |
| vsix | `package.json` | `pnpm package` | `{pkg}-{version}.vsix` |
| nodejs | `package.json` | `pnpm package` | `{pkg}-{version}-dist.zip` |

**Release notes:**

- **debian**: Extracted from `debian/changelog` header
- **vsix/nodejs**: Git log message from most recent commit

Run from the repo root.

Default options may be placed in `~/.config/gh-makerelease.options` (one flag per line; `#` comments allowed). Example: `-p s1` sets the default dput host. Command-line options override the file.

## Install

### Meson

```bash
sudo apt install meson ninja-build asciidoctor bash-shlib
meson setup /build
ninja -C /build
meson install -C /build
```

### Debian package

```bash
dpkg-buildpackage -us -uc
sudo dpkg -i ../gh-utils-lenik_*.deb
```

## How gh-refresh-contributors works

1. Rename the local branch to the temporary name and push (so the temp branch exists on the remote).
2. Set GitHub default branch to the temporary name.
3. Delete the old branch on the remote.
4. Rename the local branch back and push.
5. Set GitHub default branch back to the original name.
6. Delete the remote temporary branch.

Each step checks the current state so the script can resume if interrupted.

## License

AGPL-3.0-or-later. See [LICENSE](LICENSE) and [debian/copyright](debian/copyright).
