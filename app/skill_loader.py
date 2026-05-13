from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from textwrap import shorten
from types import ModuleType
from typing import Any

import yaml

from app.models import SkillInfo


class SkillLoadError(RuntimeError):
    pass


def parse_skill_md(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}, text.strip()

    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text.strip()

    frontmatter = yaml.safe_load(parts[1]) or {}
    body = parts[2].strip()
    if not isinstance(frontmatter, dict):
        raise SkillLoadError(f"Invalid frontmatter in {path}")
    return frontmatter, body


def discover_skills(installed_dir: Path) -> list[SkillInfo]:
    installed_dir.mkdir(parents=True, exist_ok=True)
    skills: list[SkillInfo] = []
    for skill_dir in sorted(p for p in installed_dir.iterdir() if p.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        metadata, body = parse_skill_md(skill_md)
        name = str(metadata.get("name") or skill_dir.name)
        description = str(metadata.get("description") or "")
        version = str(metadata.get("version") or "")
        skills.append(
            SkillInfo(
                name=name,
                description=description,
                version=version,
                path=str(skill_dir),
                has_tools=(skill_dir / "tools.py").exists(),
                body_preview=shorten(body.replace("\n", " "), width=180, placeholder="..."),
            )
        )
    return skills


def build_skill_prompt(installed_dir: Path) -> tuple[str, list[SkillInfo]]:
    skills = discover_skills(installed_dir)
    blocks: list[str] = []
    for skill in skills:
        metadata, body = parse_skill_md(Path(skill.path) / "SKILL.md")
        blocks.append(
            "\n".join(
                [
                    f"## Skill: {skill.name}",
                    f"Description: {skill.description}",
                    f"Version: {skill.version or 'n/a'}",
                    "",
                    body,
                ]
            )
        )
    if not blocks:
        return "No installed skills are available yet.", skills

    prompt = (
        "Installed skills are available below. Use them when the user's request matches their "
        "description or instructions. When you use a skill, mention the skill name briefly in the answer.\n\n"
        + "\n\n".join(blocks)
    )
    return prompt, skills


def load_skill_tools(installed_dir: Path, *, allow_executable_skills: bool) -> list[Any]:
    if not allow_executable_skills:
        return []

    tools: list[Any] = []
    for skill in discover_skills(installed_dir):
        tools_py = Path(skill.path) / "tools.py"
        if not tools_py.exists():
            continue
        module = _load_module_from_path(tools_py, module_name=f"skill_{skill.name.replace('-', '_')}_{id(tools_py)}")
        if not hasattr(module, "get_tools"):
            raise SkillLoadError(f"{tools_py} must expose get_tools()")
        skill_tools = module.get_tools()
        if not isinstance(skill_tools, list):
            raise SkillLoadError(f"{tools_py}: get_tools() must return a list")
        tools.extend(skill_tools)
    return tools


def _load_module_from_path(path: Path, module_name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise SkillLoadError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def guess_used_skills(message: str, skills: list[SkillInfo]) -> list[str]:
    text = message.lower()
    used: list[str] = []
    for skill in skills:
        haystack = " ".join([skill.name, skill.description, skill.body_preview]).lower()
        tokens = [t for t in skill.name.replace("_", "-").split("-") if len(t) >= 3]
        if skill.name.lower() in text or any(t in text and t in haystack for t in tokens):
            used.append(skill.name)
            continue
        if any(word in message and word.lower() in haystack for word in _common_demo_keywords()):
            used.append(skill.name)
            continue
        if any(word in text for word in _keywords(skill.description)):
            used.append(skill.name)
    return used


def _common_demo_keywords() -> set[str]:
    return {
        "儿童",
        "早餐",
        "退房",
        "入住",
        "取消",
        "酒店",
        "加床",
        "天气",
        "出门",
        "带伞",
        "温度",
        "计算",
        "数学",
        "表格",
        "字段",
        "汇总",
        "CSV",
    }


def _keywords(description: str) -> set[str]:
    raw = description.replace("，", " ").replace("。", " ").replace(",", " ").split()
    return {word.lower() for word in raw if len(word) >= 3}
