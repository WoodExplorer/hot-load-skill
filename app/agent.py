from __future__ import annotations

import ast
import json
import logging
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, messages_to_dict
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from app.models import ToolCallInfo
from app.settings import Settings
from app.skill_loader import build_skill_prompt, guess_used_skills, load_skill_tools


BASE_SYSTEM_PROMPT = """你是 Wormhole Auto Skill Demo 的聊天 Agent。
你可以使用当前 Worker 启动时加载的 skills。回答要简洁、直接。
如果用户的问题匹配某个 Skill 的说明，请优先遵循该 Skill 的指令。
"""

logger = logging.getLogger(__name__)


class SkillAgent:
    def __init__(self, installed_dir: Path, settings: Settings):
        self.installed_dir = installed_dir
        self.settings = settings
        self.skill_prompt, self.skills = build_skill_prompt(installed_dir)
        self.tools = load_skill_tools(
            installed_dir,
            allow_executable_skills=settings.allow_executable_skills,
        )
        self.system_prompt = BASE_SYSTEM_PROMPT + "\n\n" + self.skill_prompt
        self._agent = self._build_agent()

    async def chat(self, message: str) -> tuple[str, list[str], list[ToolCallInfo]]:
        if self._agent is None:
            logger.info(
                "llm.request.fallback %s",
                json.dumps(
                    {
                        "system_prompt": self.system_prompt,
                        "user_message": message,
                        "skills": [skill.model_dump() for skill in self.skills],
                    },
                    ensure_ascii=False,
                ),
            )
            response = self._fallback_chat(message)
            logger.info(
                "llm.response.fallback %s",
                json.dumps(
                    {
                        "answer": response[0],
                        "used_skills": response[1],
                        "tool_calls": [call.model_dump() for call in response[2]],
                        "token_usage": [],
                    },
                    ensure_ascii=False,
                ),
            )
            return response

        logger.info(
            "llm.request %s",
            json.dumps(
                {
                    "system_prompt": self.system_prompt,
                    "user_message": message,
                    "tools": [getattr(tool, "name", str(tool)) for tool in self.tools],
                    "skills": [skill.model_dump() for skill in self.skills],
                },
                ensure_ascii=False,
            ),
        )
        result = await self._agent.ainvoke({"messages": [HumanMessage(content=message)]})
        messages = result.get("messages", [])
        logger.info(
            "llm.response %s",
            json.dumps(
                {
                    "messages": messages_to_dict(messages),
                    "token_usage": _token_usage(messages),
                },
                ensure_ascii=False,
                default=str,
            ),
        )
        answer = _last_ai_content(messages) or "我已经处理完了，但模型没有返回文本。"
        tool_calls = _extract_tool_calls(messages)
        used_skills = guess_used_skills(message, self.skills)
        if tool_calls:
            used_skills = sorted(set(used_skills + _skills_for_tools(tool_calls, self.skills)))
        return answer, used_skills, tool_calls

    def _build_agent(self) -> Any | None:
        if not self.settings.openai_api_key:
            return None

        kwargs: dict[str, Any] = {
            "model": self.settings.openai_model,
            "api_key": self.settings.openai_api_key,
            "temperature": 0,
        }
        if self.settings.openai_base_url:
            kwargs["base_url"] = self.settings.openai_base_url

        llm = ChatOpenAI(**kwargs)
        return create_react_agent(llm, self.tools, prompt=self.system_prompt)

    def _fallback_chat(self, message: str) -> tuple[str, list[str], list[ToolCallInfo]]:
        used_skills = guess_used_skills(message, self.skills)
        tool_calls: list[ToolCallInfo] = []

        if self.settings.allow_executable_skills and self.tools and any(ch.isdigit() for ch in message):
            calc_tool = next((tool for tool in self.tools if "calc" in getattr(tool, "name", "").lower()), None)
            expr = _extract_expression(message)
            if calc_tool is not None and expr:
                output = calc_tool.invoke({"expression": expr})
                tool_calls.append(ToolCallInfo(tool=getattr(calc_tool, "name", "tool"), input=expr, output=str(output)))
                return f"计算结果是 {output}。", used_skills or ["calculator"], tool_calls

        if used_skills:
            return f"我会使用已加载的 Skill：{', '.join(used_skills)}。你问的是：{message}", used_skills, tool_calls
        return "基础聊天正常。当前没有命中已安装 Skill；填入 .env 的模型配置后可以得到真实模型回答。", [], tool_calls


def _last_ai_content(messages: list[Any]) -> str:
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and isinstance(msg.content, str) and msg.content:
            return msg.content
        if getattr(msg, "type", None) == "ai" and getattr(msg, "content", None):
            return str(msg.content)
    return ""


def _extract_tool_calls(messages: list[Any]) -> list[ToolCallInfo]:
    calls: list[ToolCallInfo] = []
    pending: dict[str, ToolCallInfo] = {}
    for msg in messages:
        for call in getattr(msg, "tool_calls", []) or []:
            call_id = call.get("id") or call.get("name")
            info = ToolCallInfo(tool=call.get("name", "tool"), input=call.get("args"))
            pending[str(call_id)] = info
            calls.append(info)
        if isinstance(msg, ToolMessage):
            call_id = str(getattr(msg, "tool_call_id", ""))
            if call_id in pending:
                pending[call_id].output = str(msg.content)
    return calls


def _token_usage(messages: list[Any]) -> list[dict[str, Any]]:
    usage: list[dict[str, Any]] = []
    for msg in messages:
        if isinstance(msg, AIMessage):
            usage.append(
                {
                    "usage_metadata": msg.usage_metadata,
                    "response_metadata": msg.response_metadata,
                }
            )
    return usage


def _skills_for_tools(tool_calls: list[ToolCallInfo], skills: list[Any]) -> list[str]:
    names: list[str] = []
    for call in tool_calls:
        call_name = call.tool.lower()
        for skill in skills:
            if skill.name.lower().replace("-", "_") in call_name or call_name in skill.name.lower():
                names.append(skill.name)
    return names


def _extract_expression(message: str) -> str:
    allowed = set("0123456789+-*/(). ")
    expr = "".join(ch for ch in message if ch in allowed).strip()
    try:
        ast.parse(expr, mode="eval")
    except SyntaxError:
        return ""
    return expr
