---
name: research-briefing
description: 当用户要求查找最新技术资讯、开源项目动态、Hacker News 热点，并整理成简报、摘要、行动建议时使用。
version: 0.1.0
---

# Research Briefing Skill

这个 Skill 用于制作技术资讯简报。它采用渐进式披露：

1. 先判断用户是否需要“最新资讯、技术趋势、开源动态、HN 热点、开发者新闻”。
2. 如果只是普通解释，不要调用工具。
3. 如果需要最新条目，调用 `list_skill_resources` 查看 scripts，然后用 `run_skill_script` 执行 `search_hacker_news.py`，参数格式为 `{"query":"langgraph agent","limit":5}`。
4. 如果用户要求“简报、结构化分析、行动建议、给团队看的摘要”，先调用 `read_skill_reference` 读取 `research_brief_template.md`。

回答要求：

- 用中文回答，除非用户指定其它语言。
- 明确说明使用了 research-briefing skill。
- 引用工具结果里的标题、链接、分数和评论数。
- 不要声称已经访问正文网页；工具只返回 Hacker News / Algolia 索引数据。
