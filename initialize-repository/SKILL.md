---
name: initialize-repository
description: "用于在已有空目录中初始化 Git 仓库，按项目的公开计划和协作方式生成基础配置与项目约定，并完成首次本地提交。"
---

# 初始化项目仓库

## 选择配置

沿用用户已明确的安排，只询问会影响生成内容或提交范围的未决事项。

- 长期私有项目使用 `--profile private`。需要多人协作时加 `--collaborative`，生成 README。
- 公开项目使用 `--profile public`，目前私有但计划公开的项目使用 `--profile planned-public`。这两种配置都将 `AGENTS.md` 和 `docs/` 留在本地。确定使用 GitHub 时加 `--github`，生成 Issue 和 PR 模板。

## 执行初始化

使用用户指定的目录，未指定时使用当前项目根目录。用 Python 3 运行本技能的[初始化脚本](scripts/initialize.py)，先传入目标目录的绝对路径，再传入所选参数。

脚本会在 `main` 分支完成首次本地提交。仅预览时加 `--dry-run`，不写入文件。目标目录未通过检查时，保留原有内容。

简要说明采用的配置和初始化结果。除非用户另有要求，不额外生成项目脚手架、创建远程仓库或推送。
