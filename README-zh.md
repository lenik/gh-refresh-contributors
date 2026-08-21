# gh-utils-lenik

`gh-utils-lenik` 提供两个基于 [bash-shlib](http://uni.bodz.net/base/bash-shlib)
（`import cliboot`）的 GitHub CLI 辅助工具：

- `gh-refresh-contributors` — 通过临时重命名默认分支，强制 GitHub 刷新贡献者列表
- `gh-makerelease` — 按 `debian/changelog` 版本打标签、打包并创建 GitHub Release

## 构建 / 安装

```bash
sudo apt install meson ninja-build asciidoctor bash-shlib
meson setup /build
ninja -C /build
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
gh-makerelease -l -u
gh-makerelease -d -B b4f-debian:trixie -s s1
```

## 许可

AGPL-3.0-or-later（见 `LICENSE` 与 `debian/copyright`）。
