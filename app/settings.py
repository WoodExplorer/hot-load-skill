from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    allow_executable_skills: bool = os.getenv("ALLOW_EXECUTABLE_SKILLS", "false").lower() == "true"
    worker_host: str = os.getenv("WORKER_HOST", "127.0.0.1")
    worker_start_port: int = int(os.getenv("WORKER_START_PORT", "18800"))
    worker_reload_timeout_seconds: float = float(os.getenv("WORKER_RELOAD_TIMEOUT_SECONDS", "20"))


settings = Settings()
