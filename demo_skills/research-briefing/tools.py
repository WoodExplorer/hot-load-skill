from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
from langchain_core.tools import tool


@tool
def search_hacker_news(query: str, limit: int = 5) -> str:
    """搜索 Hacker News 最新/热门技术资讯，返回标题、链接、分数和评论数。"""
    safe_limit = max(1, min(int(limit), 10))
    response = httpx.get(
        "https://hn.algolia.com/api/v1/search",
        params={"query": query, "tags": "story", "hitsPerPage": safe_limit},
        timeout=10,
    )
    response.raise_for_status()
    hits = response.json().get("hits", [])
    items: list[dict[str, Any]] = []
    for hit in hits[:safe_limit]:
        items.append(
            {
                "title": hit.get("title") or hit.get("story_title"),
                "url": hit.get("url") or hit.get("story_url"),
                "hn_url": f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                "points": hit.get("points"),
                "comments": hit.get("num_comments"),
                "created_at": hit.get("created_at"),
            }
        )
    return json.dumps(items, ensure_ascii=False)


@tool
def read_research_briefing_reference(topic: str = "default") -> str:
    """读取 research-briefing 的详细简报模板，只有用户需要结构化简报时才调用。"""
    reference_path = Path(__file__).resolve().parent / "references" / "research_brief_template.md"
    return reference_path.read_text(encoding="utf-8")


def get_tools():
    return [search_hacker_news, read_research_briefing_reference]
