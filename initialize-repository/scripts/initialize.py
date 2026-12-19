"""在已有的空目录中初始化 Git，生成项目约定并完成首次本地提交。"""

import argparse
import os
import subprocess
from pathlib import Path
from string import Template

ASSETS = Path(__file__).resolve().parents[1] / "assets"
AGENTS_GUIDE = "docs/research/AGENTS编写指南.md"
README_GUIDE = "docs/research/README编写指南.md"
LOCAL_EXCLUDES = ("AGENTS.md", "AGENTS.override.md", "/docs/")
GITHUB_TEMPLATES = (
    "ISSUE_TEMPLATE/bug_report.yml",
    "ISSUE_TEMPLATE/feature_request.yml",
    "pull_request_template.md",
)


def git(root, *args, check=True):
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, encoding="utf-8", errors="replace"
    )
    if check and result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"git {args[0]} 失败")
    return result


def git_paths(root, command, *args):
    # 使用 NUL 分隔，避免 Git 转义中文路径。
    output = git(root, command, "--name-only", "-z", *args).stdout
    return output.rstrip("\0").split("\0") if output else []


def check_target(root):
    if not root.is_dir() or any(root.iterdir()):
        raise ValueError("请指定已有的空目录。不会覆盖文件或重新初始化仓库。")
    for key in (
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY"
    ):
        if key in os.environ:
            raise ValueError(f"环境变量 {key} 可能把 Git 操作指向其他位置。")
    if git(root, "rev-parse", "--git-dir", check=False).returncode == 0:
        raise ValueError("目标目录位于已有仓库内。")


def render_files(public, *, collaborative=False, github=False):
    template = (ASSETS / "AGENTS.md.tmpl").read_text(encoding="utf-8")
    message_rule = (
        "提交信息统一使用英文，提交类型使用小写。"
        if public
        else "提交类型使用小写英文，作用域使用英文。提交描述和正文使用中文。"
    )
    files = {
        ".gitignore": (ASSETS / "gitignore").read_text(encoding="utf-8"),
        ".gitattributes": (ASSETS / "gitattributes").read_text(encoding="utf-8"),
    }

    readme_rule = ""
    if public or collaborative:
        files["README.md"] = ""
        files[README_GUIDE] = (ASSETS / README_GUIDE).read_text(encoding="utf-8")
        readme_rule = f"\n\n编写或审查 README 时，参考[README 编写指南]({README_GUIDE})。"

    if public:
        template += "\n" + (ASSETS / "AGENTS.collaboration.md").read_text(encoding="utf-8")
        files["README.zh-CN.md"] = ""
        readme_rule += "英文版使用 `README.md`，简体中文版使用 `README.zh-CN.md`，在各自开头提供语言切换链接。"
        if github:
            source = ASSETS / "github" / "public"
            for path in GITHUB_TEMPLATES:
                files[f".github/{path}"] = (source / path).read_text(encoding="utf-8")

    files["AGENTS.md"] = Template(template).substitute(message_rule=message_rule, readme_rule=readme_rule)
    files[AGENTS_GUIDE] = (ASSETS / AGENTS_GUIDE).read_text(encoding="utf-8")
    return files


def initialize(root, public, dry_run, *, collaborative=False, github=False):
    check_target(root)
    files = render_files(public, collaborative=collaborative, github=github)
    if public:
        tracked = [".gitignore", ".gitattributes", "README.md", "README.zh-CN.md"]
        if github:
            tracked.extend(f".github/{path}" for path in GITHUB_TEMPLATES)
    else:
        tracked = list(files)
    message = "chore: initialize repository" if public else "chore: 初始化仓库"

    if dry_run:
        print(f"{root}  [main]\n{message}\n首次提交包含 {', '.join(tracked)}")
        print("生成 " + ", ".join(name for name, contents in files.items() if contents))
        empty = [name for name, contents in files.items() if not contents]
        if empty:
            print("创建空文件 " + ", ".join(empty))
        if public:
            print("本地排除 " + ", ".join(LOCAL_EXCLUDES))
        print("\n" + files["AGENTS.md"])
        return

    # 缺少提交身份时，在创建任何文件前提示用户。
    git(root, "var", "GIT_AUTHOR_IDENT")
    git(root, "var", "GIT_COMMITTER_IDENT")
    git(root, "init", "-b", "main")
    if public:
        exclude = root / ".git/info/exclude"
        exclude.parent.mkdir(exist_ok=True)
        with exclude.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write("\n" + "\n".join(LOCAL_EXCLUDES) + "\n")

    for name, contents in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(contents)

    # 即使忽略规则发生变化，提交范围也只限于明确选定的文件。
    git(root, "add", "--force", "--", *tracked)
    staged = git_paths(root, "diff", "--cached")
    if set(staged) != set(tracked):
        raise RuntimeError("暂存内容与计划不符，已停止提交。")
    git(root, "commit", "-m", message)
    committed = git_paths(root, "ls-tree", "-r", "HEAD")
    if set(committed) != set(tracked):
        raise RuntimeError("已创建本地提交，但提交文件与计划不符，请检查 HEAD。")
    print(f"{root}  [main]\n{git(root, 'log', '-1', '--oneline').stdout.strip()}")
    print("首次提交包含 " + ", ".join(committed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="已创建的空项目目录")
    parser.add_argument(
        "--profile", required=True, choices=("private", "public", "planned-public"),
        help="private 用于长期私有项目，public 和 planned-public 共用公开配置",
    )
    parser.add_argument(
        "--collaborative", action="store_true",
        help="为私有协作项目添加 README 和编写指南。",
    )
    parser.add_argument(
        "--github", action="store_true",
        help="确定使用 GitHub 时，为公开和计划公开的项目生成 Issue 表单和 PR 模板。",
    )
    parser.add_argument("--dry-run", action="store_true", help="预览提交规范和文件范围，不写入")
    args = parser.parse_args()
    try:
        initialize(
            args.directory.expanduser().resolve(), args.profile != "private", args.dry_run,
            collaborative=args.collaborative, github=args.github,
        )
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"初始化失败（{args.directory}）\n{error}\n")


if __name__ == "__main__":
    main()
