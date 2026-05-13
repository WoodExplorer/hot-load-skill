
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from app.models import ChatRequest, ChatResponse, SkillInfo, WorkerInfo
from app.paths import ROOT_DIR
from app.skill_manager import SkillPackageError, delete_skill, install_skill_zip_bytes, list_installed_skills
from app.web import page_html
from app.worker_manager import worker_manager


@asynccontextmanager
async def lifespan(_: FastAPI):
    await worker_manager.ensure_started()
    try:
        yield
    finally:
        await worker_manager.shutdown()


app = FastAPI(title="Wormhole Auto Skill Demo", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return page_html()


@app.get("/api/worker")
async def worker_status() -> WorkerInfo:
    await worker_manager.ensure_started()
    return worker_manager.status()


@app.post("/api/worker/reload")
async def reload_worker() -> WorkerInfo:
    return await worker_manager.reload()


@app.post("/api/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    return await worker_manager.chat(request)


@app.get("/api/skills")
async def list_skills() -> list[SkillInfo]:
    return await asyncio.to_thread(list_installed_skills)


@app.get("/api/demo-skills")
async def list_demo_skills() -> list[str]:
    return await asyncio.to_thread(_list_demo_skill_paths)


def _list_demo_skill_paths() -> list[str]:
    demo_zip_dir = ROOT_DIR / "dist" / "demo_skills"
    if not demo_zip_dir.exists():
        return []
    return [str(path.relative_to(ROOT_DIR)) for path in sorted(demo_zip_dir.glob("*.zip"))]


@app.post("/api/skills")
async def upload_skill(file: UploadFile = File(...)) -> dict[str, object]:
    try:
        skill = await asyncio.to_thread(install_skill_zip_bytes, await file.read())
        worker = await worker_manager.reload()
        return {"skill": skill, "worker": worker}
    except SkillPackageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/skills/{name}")
async def remove_skill(name: str) -> WorkerInfo:
    try:
        await asyncio.to_thread(delete_skill, name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Skill not found: {name}") from exc
    except SkillPackageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return await worker_manager.reload()
