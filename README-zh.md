# gh-utils-lenik

`gh-utils-lenik` 提供两个用 **Python 3** 实现的 GitHub CLI 辅助工具：

- `gh-refresh-contributors` — 通过临时重命名默认分支，强制 GitHub 刷新贡献者列表
- `gh-makerelease` — 按 `debian/changelog`（或 `package.json`）版本打标签、打包并创建 GitHub Release

`gh-makerelease` 以模块化包 `gh_makerelease/` 组织流水线（detect → prereqs → git-tag → build → upload/publish → release），步骤间共享构建上下文。

## 构建 / 安装

```bash
sudo apt install meson ninja-build asciidoctor gettext python3
meson setup /build
ninja -C /build
meson test -C /build
meson install -C /build
```

或使用 Debian 打包：

```bash
dpkg-buildpackage -us -uc
sudo dpkg -i ../gh-utils-lenik_*.deb
```

## 示例

```bash
gh-refresh-contributors -v
gh-makerelease --test --unsigned
gh-makerelease -d -B b4f-debian:trixie -s s1
```

默认选项可写在 `~/.config/gh-makerelease.options`（每行一组参数）。例如 `-p s1`。

## 许可

AGPL-3.0-or-later（见 `LICENSE` 与 `debian/copyright`）。
