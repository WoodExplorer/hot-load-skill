from __future__ import annotations

from pydantic import BaseModel, Field


class SkillInfo(BaseModel):
    name: str
    description: str = ""
    version: str = ""
    path: str
    has_tools: bool = False
    body_preview: str = ""


class WorkerInfo(BaseModel):
    generation: int
    pid: int | None = None
    port: int | None = None
    status: str = "stopped"
    loaded_skills: list[SkillInfo] = Field(default_factory=list)
    last_error: str | None = None


class ChatRequest(BaseModel):
    message: str


class ToolCallInfo(BaseModel):
    tool: str
    input: object | None = None
    output: str | None = None


class ChatResponse(BaseModel):
    answer: str
    used_skills: list[str] = Field(default_factory=list)
    tool_calls: list[ToolCallInfo] = Field(default_factory=list)
    worker: WorkerInfo
