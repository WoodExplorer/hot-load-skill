from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo_skills"
DIST_DIR = ROOT / "dist" / "demo_skills"


def main() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    for old in DIST_DIR.glob("*.zip"):
        old.unlink()
    for skill_dir in sorted(path for path in DEMO_DIR.iterdir() if path.is_dir()):
        archive_path = DIST_DIR / f"{skill_dir.name}.zip"
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for file_path in sorted(skill_dir.rglob("*")):
                if file_path.is_file():
                    archive.write(file_path, file_path.relative_to(skill_dir.parent))
        print(archive_path)


if __name__ == "__main__":
    main()
