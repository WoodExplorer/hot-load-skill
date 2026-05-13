from __future__ import annotations

import asyncio
import zipfile
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "http://127.0.0.1:8800"


def build_zip(skill_name: str) -> Path:
    skill_dir = ROOT / "demo_skills" / skill_name
    archive_path = ROOT / "dist" / "demo_skills" / f"{skill_name}.zip"
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file_path in sorted(skill_dir.rglob("*")):
            if file_path.is_file():
                archive.write(file_path, file_path.relative_to(skill_dir.parent))
    return archive_path


async def main() -> None:
    async with httpx.AsyncClient(timeout=60) as client:
        status = (await client.get(f"{BASE_URL}/api/worker")).json()
        print("initial_worker:", status)

        basic = (await client.post(f"{BASE_URL}/api/chat", json={"message": "你好，简单介绍一下你自己"})).json()
        print("basic_chat:", basic)

        archive_path = build_zip("hotel-policy")
        with archive_path.open("rb") as file:
            upload = await client.post(
                f"{BASE_URL}/api/skills",
                files={"file": (archive_path.name, file, "application/zip")},
            )
        upload.raise_for_status()
        print("upload:", upload.json())

        after = (await client.post(f"{BASE_URL}/api/chat", json={"message": "儿童早餐怎么收费？可以几点退房？"})).json()
        print("skill_chat:", after)

        assert "hotel-policy" in after.get("used_skills", []), after
        assert after["worker"]["generation"] >= status["generation"] + 1, after


if __name__ == "__main__":
    asyncio.run(main())
