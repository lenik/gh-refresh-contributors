# gh-utils-lenik

GitHub CLI helper tools.

**Author:** Lenik <gh-utils-lenik@bodz.net>  
**Copyright:** 2026  
**License:** AGPL-3.0-or-later  
**Language:** Python 3

## Requirements

- Python 3
- Git
- [GitHub CLI](https://cli.github.com/) (`gh`), authenticated (`gh auth login`)
- **zephyr** (`zfr-publish`) — required by `gh-makerelease`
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

Simple shortcut for **`zfr-publish`**: finds `zfr-publish` (or `zfr publish`)
on `PATH` and `exec`s it with the same arguments. All release / publish
behavior is defined by zephyr — see `zfr-publish(1)` / `zfr publish -h`.

```bash
gh-makerelease [OPTIONS]    # → zfr-publish [OPTIONS]
zfr-publish --test --unsigned
```

## Install

```bash
sudo apt install meson ninja-build asciidoctor gettext python3 zephyr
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
