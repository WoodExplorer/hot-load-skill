from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path

from fastapi import UploadFile

from app.models import SkillInfo
from app.paths import INSTALLED_SKILLS_DIR
from app.skill_loader import discover_skills, parse_skill_md


class SkillPackageError(ValueError):
    pass


def list_installed_skills() -> list[SkillInfo]:
    return discover_skills(INSTALLED_SKILLS_DIR)


async def install_skill_zip(upload: UploadFile) -> SkillInfo:
    if not upload.filename or not upload.filename.endswith(".zip"):
        raise SkillPackageError("Only .zip skill packages are supported.")
    return install_skill_zip_bytes(await upload.read())


def install_skill_zip_bytes(content: bytes) -> SkillInfo:
    INSTALLED_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        archive_path = Path(tmp) / "skill.zip"
        archive_path.write_bytes(content)
        extract_dir = Path(tmp) / "extract"
        extract_dir.mkdir()
        _safe_extract(archive_path, extract_dir)

        skill_root = _find_skill_root(extract_dir)
        metadata, _ = parse_skill_md(skill_root / "SKILL.md")
        skill_name = str(metadata.get("name") or skill_root.name).strip()
        if not skill_name:
            raise SkillPackageError("Skill name is required.")
        if "/" in skill_name or "\\" in skill_name or skill_name in {".", ".."}:
            raise SkillPackageError("Skill name contains invalid path characters.")

        target = INSTALLED_SKILLS_DIR / skill_name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(skill_root, target)

    return next(skill for skill in list_installed_skills() if skill.name == skill_name)


def delete_skill(name: str) -> None:
    if "/" in name or "\\" in name or name in {".", ".."}:
        raise SkillPackageError("Invalid skill name.")
    target = INSTALLED_SKILLS_DIR / name
    if not target.exists():
        raise FileNotFoundError(name)
    shutil.rmtree(target)


def _safe_extract(archive_path: Path, target_dir: Path) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            destination = (target_dir / member.filename).resolve()
            if target_dir.resolve() not in destination.parents and destination != target_dir.resolve():
                raise SkillPackageError("Zip package contains unsafe paths.")
        archive.extractall(target_dir)


def _find_skill_root(extract_dir: Path) -> Path:
    direct = extract_dir / "SKILL.md"
    if direct.exists():
        return extract_dir

    candidates = [path.parent for path in extract_dir.rglob("SKILL.md")]
    if not candidates:
        raise SkillPackageError("Skill package must contain SKILL.md.")
    if len(candidates) > 1:
        raise SkillPackageError("Skill package must contain exactly one SKILL.md.")
    return candidates[0]
