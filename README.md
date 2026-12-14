# Release Note

一个可复用的 GitHub Actions / Forgejo Actions 变更日志 Action：优先提取 `CHANGELOG.md` 中指定版本的章节，缺少对应章节时回退到分类后的 Git 提交记录。

## 使用

为了让 Action 读取完整历史，调用前需要完整 checkout：

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      fetch-depth: 0

  - uses: ahaodev/act-release-note@main
    id: notes
    with:
      version: ${{ github.ref_name }}

  - run: cat "${{ steps.notes.outputs.changelog_file }}"
```

`changelog_file` 是工作区相对路径，可以直接传给 `ahaodev/act-pms-release` 或 `gh release`。Forgejo Actions 中使用对应实例的完整仓库地址即可。生产环境建议将 `@main` 固定为已发布的 tag 或提交 SHA。

### 输入与输出

| 名称 | 方向 | 说明 |
|---|---|---|
| `version` | 输入，必填 | 发布版本或标签名，例如 `github.ref_name` |
| `changelog_file` | 输出 | 当前工作区内的 Markdown 文件路径，包含生成或提取的发布说明 |

## 本地脚本

```bash
# 优先提取 CHANGELOG.md，缺少对应章节时收集 Git 提交
bash scripts/resolve-changelog.sh v1.0.0 changelog.md

# 始终收集 Git 提交；省略输出路径时写到 stdout
bash scripts/collect-changelog.sh v1.0.0 changelog.md
```

脚本只需要 Bash 3.2+、Git 以及 awk 等基础命令行工具。

## 行为说明

- **日志来源**：优先提取 `CHANGELOG.md` 中当前版本的二级标题章节，例如 `## [1.2.3] - 2026-11-10` 或 `## v1.2.3`。匹配忽略版本开头的 `v`，预发布版本独立匹配；缺少文件或章节时回退到 Git。章节不可读、为空或重复时停止。源文件不会被修改。
- **日志范围**：目标依次取版本标签、CI 提交 `GITHUB_SHA`、`HEAD`；基线是完整祖先图中最近的前序标签，不按版本号排序。
- **分类**：按标题前缀区分大小写。支持 `feat/feature`、`fix/bugfix`、`docs/doc`、`style/format`、`refactor`、`perf/performance`、`test`、`build/ci/cd`、`chore`；其余归入其他变更。
- **浅克隆**：先尝试从 `origin` 补齐历史和标签；失败或遇到权限、所有权等 Git 错误时停止。建议调用方使用 `fetch-depth: 0`。
- **回退**：只有系统没有 Git 或目录确实不在 Git 仓库中时，才生成最小化日志；存在损坏的 `.git` 条目或设置了 `GIT_DIR`/`GIT_WORK_TREE` 时按 Git 错误停止。

## 测试

```bash
for script in scripts/*.sh; do /bin/bash -n "$script"; done
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

测试需要 Git、Bash 和 Python 3。CI 同时覆盖 Linux 与 macOS。推送 `v*` 标签时，标签流水线在测试通过后创建或更新 GitHub Release，附上生成的发布说明和源码包 `act-release-note-source.tar.gz`。
