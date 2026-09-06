# gh-utils-lenik

`gh-utils-lenik` 提供两个用 **Python 3** 实现的 GitHub CLI 辅助工具：

- `gh-refresh-contributors` — 通过临时重命名默认分支，强制 GitHub 刷新贡献者列表
- `gh-makerelease` — **快捷入口**：`exec` **`zfr-publish`**（zephyr 包）

发布/打包请直接使用 `zfr publish` / `zfr-publish`。

## 构建 / 安装

```bash
sudo apt install meson ninja-build asciidoctor gettext python3 zephyr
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
zfr-publish --test --unsigned
gh-makerelease --test --unsigned   # → zfr-publish
```

## 许可

AGPL-3.0-or-later（见 `LICENSE` 与 `debian/copyright`）。
