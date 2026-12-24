#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同步产物数据完整性与脚本语法校验（纯标准库，无外部依赖）。

每日定时任务 sync-skills.yml 会自动抓取上游并写回多个 JSON / README 文件，
本脚本在 PR 与 main push 时充当门禁，防止坏数据或语法错误进入默认分支。

校验项：
1. 根目录 *.py 与 scripts/*.py 的 Python 语法；
2. SKILL_SOURCES.json 可解析且 total_count 与 sources 数量一致；
3. data/local_skills.json 与 public/data/local_skills.json 完全一致且结构完整；
4. public/data/skills.json 可解析、total 与 skills 数量一致、link 均为合法 http(s) URL；
5. README.md / README_EN.md 的自动同步标记成对且各出现一次。

用法: python scripts/check_integrity.py
"""

import ast
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
errors = []


def fail(message: str, file: str = None, line: int = None) -> None:
    """输出 GitHub Actions 错误注解并记录失败。"""
    location = f" file={file}" if file else ""
    if line is not None:
        location += f",line={line}"
    print(f"::error{location}::{message}")
    errors.append(message)


def is_safe_http_url(value) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = urlparse(value)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def check_python_syntax() -> None:
    files = sorted(ROOT.glob("*.py")) + sorted((ROOT / "scripts").glob("*.py"))
    before = len(errors)
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            fail(f"Python 语法/编码错误: {exc}", rel, getattr(exc, "lineno", None))
    if len(errors) == before:
        print(f"✓ Python 语法: {len(files)} 个文件")


def load_json(rel: str):
    try:
        return json.loads((ROOT / rel).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - 任何解析失败都应阻断门禁
        fail(f"JSON 解析失败: {exc}", rel)
        return None


def check_json() -> None:
    sources = load_json("SKILL_SOURCES.json")
    if isinstance(sources, dict):
        before = len(errors)
        entries = sources.get("sources")
        if not isinstance(entries, dict):
            fail("SKILL_SOURCES.json 缺少 sources 字典", "SKILL_SOURCES.json")
        else:
            declared = sources.get("total_count")
            if declared != len(entries):
                fail(
                    f"SKILL_SOURCES.json total_count={declared} 与 sources 实际数量 {len(entries)} 不一致",
                    "SKILL_SOURCES.json",
                )
        if len(errors) == before:
            print(f"✓ SKILL_SOURCES.json: {len(entries):,} 条索引")

    local_a = load_json("data/local_skills.json")
    local_b = load_json("public/data/local_skills.json")
    if isinstance(local_a, dict) and isinstance(local_b, dict):
        before = len(errors)
        if not isinstance(local_a.get("categories"), dict) or not isinstance(local_a.get("metadata"), dict):
            fail("data/local_skills.json 缺少 categories 或 metadata", "data/local_skills.json")
        if local_a != local_b:
            fail(
                "data/local_skills.json 与 public/data/local_skills.json 内容不一致（前端与 README 将出现分叉）",
                "public/data/local_skills.json",
            )
        if len(errors) == before:
            total = local_a.get("metadata", {}).get("total_skills")
            print(f"✓ local_skills.json x2 一致: {total} 个技能")

    search = load_json("public/data/skills.json")
    if isinstance(search, dict):
        skills = search.get("skills")
        if not isinstance(skills, list):
            fail("public/data/skills.json 缺少 skills 列表", "public/data/skills.json")
        else:
            if search.get("total") != len(skills):
                fail(
                    f"public/data/skills.json total={search.get('total')} 与 skills 实际数量 {len(skills)} 不一致",
                    "public/data/skills.json",
                )
            bad = [
                (s.get("name", "?") if isinstance(s, dict) else "?")
                for s in skills
                if not isinstance(s, dict) or not is_safe_http_url(s.get("link"))
            ]
            if bad:
                fail(
                    f"public/data/skills.json 含 {len(bad)} 条非法/非 http(s) link，其中前几条: {', '.join(bad[:5])}",
                    "public/data/skills.json",
                )
            else:
                print(f"✓ public/data/skills.json: {len(skills)} 条，链接协议均合法")


def check_readme_markers() -> None:
    expected = {
        "README.md": [
            "<!-- AUTO-SYNC-SKILLS-START -->",
            "<!-- AUTO-SYNC-SKILLS-END -->",
            "<!-- LOCAL-SKILLS-START -->",
            "<!-- LOCAL-SKILLS-END -->",
        ],
        "README_EN.md": [
            "<!-- AUTO-SYNC-SKILLS-START -->",
            "<!-- AUTO-SYNC-SKILLS-END -->",
        ],
    }
    before = len(errors)
    for rel, markers in expected.items():
        path = ROOT / rel
        if not path.exists():
            fail(f"缺少 {rel}", rel)
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            count = text.count(marker)
            if count != 1:
                fail(f"{rel} 中标记 {marker} 出现 {count} 次（应为 1 次）", rel)
    if len(errors) == before:
        print("✓ README / README_EN 自动同步标记成对且唯一")


def main() -> int:
    check_python_syntax()
    check_json()
    check_readme_markers()
    if errors:
        print(f"\n❌ 完整性校验失败：{len(errors)} 项错误")
        return 1
    print("\n✅ 全部完整性校验通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
