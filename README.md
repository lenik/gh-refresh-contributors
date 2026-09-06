# gh-utils-lenik

GitHub CLI helper tools: refresh the repository contributors list and create
releases from `debian/changelog` (or `package.json`).

**Author:** Lenik <gh-utils-lenik@bodz.net>  
**Copyright:** 2026  
**License:** AGPL-3.0-or-later  
**Language:** Python 3

## Requirements

- Python 3
- Git
- [GitHub CLI](https://cli.github.com/) (`gh`), authenticated (`gh auth login`)
- Repository with remote `origin` pointing to the GitHub repo
- Build: meson, ninja-build, asciidoctor, gettext, python3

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

Detects debian (if `debian/control` exists), vsix (if `package.json` `scripts.package` contains `vsce package`), or nodejs (if `package.json` exists). When `packaging/` recipes exist (RPM, win32, macos, arch, freebsd), builds them locally if tools match the host, or remotely via `.config/zephyr/<packaging>.build-host`, and attaches artifacts to the GitHub release.

Implemented as a Python package (`gh_makerelease/`) with a shared building context (`Context` / `Options`). Pipeline: detect → prereqs → git tag → build → vsix publish → deb upload → GitHub release.

```bash
gh-makerelease [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `-C`, `--chdir DIR` | Change to DIR before detecting project (monorepo subdirs) |
| `-b`, `--build-binary` | Debian binary-only build (no `.dsc`; default is full source+binary) |
| `-n`, `--no-pre-clean` | Reuse Debian build cache |
| `-u`, `--upload` | Reuse existing artifacts; build only if missing |
| `--unsigned` | Build unsigned Debian packages |
| `-p`, `--dput-host HOST` | `dput` upload host for `.changes` (or set in `~/.config/gh-makerelease.options`) |
| `-d`, `--docker` | Build debian package with `build4` (default image `b4f-debian:trixie`) |
| `-B`, `--base-image IMAGE` | `build4` target image |
| `-s`, `--docker-server SERVER` | Run `build4` over SSH on SERVER (implies `-d`) |
| `-l`, `--local` | Build only; no tag/push/marketplace/release (implies `-U` `-P`) |
| `-t`, `--test` | Alias for `-l` `-I` (local build, skip install) |
| `-f`, `--force` | Replace existing release and tag if present |
| `-I`, `--no-install` | Skip `sudo dpkg -i` (still locate `.deb` / `.changes`) |
| `-T`, `--no-tag` | Skip git tag create/push |
| `-U`, `--no-upload` | Skip `dput` upload to deb pool (not the same as `-u` reuse; implied by `-l`) |
| `-R`, `--no-release` | Skip GitHub release |
| `-P`, `--no-publish` | Skip VSIX marketplace publish (implied by `-l`) |
| `-Y`, `--no-rpm` | Skip RPM build when `packaging/rpm` exists |
| `-D`, `--no-deb` | Skip Debian debuild |
| `-v`, `--verbose` | Verbose logging |
| `-q`, `--quiet` | Less output |
| `-h`, `--help` | Show help |

Default options may be placed in `~/.config/gh-makerelease.options` (one flag group per line; `#` comments). Example: `-p s1`. CLI overrides the file.

## Install

```bash
sudo apt install meson ninja-build asciidoctor gettext python3
meson setup /build
ninja -C /build
meson test -C /build
meson install -C /build
```

Or Debian packaging:

```bash
dpkg-buildpackage -us -uc
sudo dpkg -i ../gh-utils-lenik_*.deb
```

## License

AGPL-3.0-or-later (see `LICENSE` and `debian/copyright`).
