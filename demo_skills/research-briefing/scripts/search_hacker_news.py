from __future__ import annotations

import json
import sys
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen


def main() -> None:
    payload = json.loads(sys.argv[1] if len(sys.argv) > 1 else "{}")
    query = str(payload.get("query", "")).strip() or "agent"
    limit = max(1, min(int(payload.get("limit", 5)), 10))
    url = "https://hn.algolia.com/api/v1/search?" + urlencode(
        {"query": query, "tags": "story", "hitsPerPage": limit}
    )
    with urlopen(url, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    items: list[dict[str, Any]] = []
    for hit in data.get("hits", [])[:limit]:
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
    print(json.dumps(items, ensure_ascii=False))


if __name__ == "__main__":
    main()
