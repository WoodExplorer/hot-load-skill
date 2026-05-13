from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from langchain_core.tools import tool

from app.models import SkillInfo


def build_builtin_skill_tools(skills: list[SkillInfo], *, allow_script_execution: bool):
    return [
        _make_list_skill_resources_tool(skills),
        _make_read_skill_reference_tool(skills),
        _make_run_skill_script_tool(skills, allow_script_execution=allow_script_execution),
    ]


def _make_list_skill_resources_tool(skills: list[SkillInfo]):
    @tool
    def list_skill_resources(skill_name: str) -> str:
        """列出某个已安装 skill 的 references 和 scripts 资源。"""
        skill_dir = _skill_dir(skills, skill_name)
        resources: dict[str, list[str]] = {"references": [], "scripts": []}
        for folder in resources:
            root = skill_dir / folder
            if root.exists():
                resources[folder] = [
                    str(path.relative_to(root))
                    for path in sorted(root.rglob("*"))
                    if path.is_file()
                ]
        return json.dumps(resources, ensure_ascii=False)

    return list_skill_resources


def _make_read_skill_reference_tool(skills: list[SkillInfo]):
    @tool
    def read_skill_reference(skill_name: str, relative_path: str) -> str:
        """读取某个 skill 的 references 文件。只有需要渐进式披露的详细资料时才调用。"""
        skill_dir = _skill_dir(skills, skill_name)
        path = _safe_child(skill_dir / "references", relative_path)
        if not path.exists() or not path.is_file():
            return f"Reference not found: {relative_path}"
        return path.read_text(encoding="utf-8")

    return read_skill_reference


def _make_run_skill_script_tool(skills: list[SkillInfo], *, allow_script_execution: bool):
    @tool
    def run_skill_script(skill_name: str, relative_path: str, input_json: str = "{}") -> str:
        """以子进程运行某个 skill 的 scripts 下 Python 脚本。input_json 会作为第一个参数传入。"""
        if not allow_script_execution:
            return "Script execution is disabled. Set ALLOW_EXECUTABLE_SKILLS=true to enable scripts."
        skill_dir = _skill_dir(skills, skill_name)
        script_path = _safe_child(skill_dir / "scripts", relative_path)
        if not script_path.exists() or not script_path.is_file():
            return f"Script not found: {relative_path}"
        if script_path.suffix != ".py":
            return "Only .py scripts are supported in this demo."
        completed = subprocess.run(
            [sys.executable, str(script_path), input_json],
            cwd=str(skill_dir),
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
        return json.dumps(
            {
                "returncode": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            },
            ensure_ascii=False,
        )

    return run_skill_script


def _skill_dir(skills: list[SkillInfo], skill_name: str) -> Path:
    for skill in skills:
        if skill.name == skill_name:
            return Path(skill.path)
    raise ValueError(f"Unknown skill: {skill_name}")


def _safe_child(root: Path, relative_path: str) -> Path:
    root = root.resolve()
    path = (root / relative_path).resolve()
    if path != root and root not in path.parents:
        raise ValueError("Path escapes skill directory.")
    return path
