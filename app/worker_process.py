from __future__ import annotations

import argparse
import logging
import os

import uvicorn
from fastapi import FastAPI

from app.agent import SkillAgent
from app.models import ChatRequest, ChatResponse, WorkerInfo
from app.paths import INSTALLED_SKILLS_DIR
from app.settings import settings


def create_app(generation: int) -> FastAPI:
    app = FastAPI(title=f"Skill Worker {generation}")
    agent = SkillAgent(INSTALLED_SKILLS_DIR, settings)

    def worker_info() -> WorkerInfo:
        return WorkerInfo(
            generation=generation,
            pid=os.getpid(),
            status="ready",
            loaded_skills=agent.skills,
        )

    @app.get("/health")
    async def health() -> WorkerInfo:
        return worker_info()

    @app.post("/chat")
    async def chat(request: ChatRequest) -> ChatResponse:
        answer, used_skills, tool_calls = await agent.chat(request.message)
        return ChatResponse(
            answer=answer,
            used_skills=used_skills,
            tool_calls=tool_calls,
            worker=worker_info(),
        )

    return app


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=settings.worker_host)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--generation", type=int, required=True)
    args = parser.parse_args()

    uvicorn.run(create_app(args.generation), host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
