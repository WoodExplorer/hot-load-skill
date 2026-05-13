# Wormhole Auto Skill Demo

一个基于 LangGraph / LangChain 的 Skill 动态加载 demo。它不在运行中的 Agent 里热插拔 Python 模块，而是采用类似 Nginx reload 的方式：Skill 变化后启动新 Worker，新 Worker 加载最新 Skill，ready 后切换流量，再关闭旧 Worker。

## 启动

```bash
cp .env.example .env
# 在 .env 填入 OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL
uv sync
uv run python -m app.langgraph_server --host 0.0.0.0 --port 8800 --no-reload --config langgraph.json
```

说明：当前 `langgraph_api.cli` 0.8.7 的 CLI 入口没有把 `langgraph.json` 的 `http.app` 参数传给底层 server。`app.langgraph_server` 是一个很薄的本地启动器，仍然调用 `langgraph_api.cli.run_server`，只是补上传入 `http` 配置。

打开：

```text
http://localhost:8800/
```

## Skill 格式

Skill 是一个 zip 包，解压后必须包含 `SKILL.md`：

```text
my-skill/
├── SKILL.md
├── references/    # 可选
├── scripts/       # 可选，需 ALLOW_EXECUTABLE_SKILLS=true 才能执行
└── assets/        # 可选
```

zip 可以有顶层目录，也可以没有顶层目录。下面两种都支持：

```text
hotel-policy.zip
└── hotel-policy/
    └── SKILL.md
```

```text
hotel-policy.zip
└── SKILL.md
```

如果一个 zip 里出现多个 `SKILL.md`，服务会拒绝安装，避免加载目标不明确。

`SKILL.md` 使用 YAML frontmatter：

```md
---
name: hotel-policy
description: 当用户询问酒店早餐、入住、取消、儿童政策时使用。
---

# 酒店政策 Skill

当用户询问酒店政策时，参考本 Skill 的说明回答。
```

`scripts/` 可选。Worker 不会 import skill 代码；如果需要执行脚本，会通过固定内置工具 `run_skill_script` 以子进程运行 `scripts/*.py`：

```text
run_skill_script(skill_name="calculator", relative_path="calculate.py", input_json="{\"expression\":\"37 * 19\"}")
```

Demo 里还包含一个更复杂的 `research-briefing` skill：

- `SKILL.md` 只放触发条件和轻量流程。
- `references/research_brief_template.md` 放详细简报模板，只有需要结构化简报时才通过工具读取。
- `scripts/search_hacker_news.py` 使用免 key 的 Hacker News Algolia API 查询开发者资讯。Agent 通过固定内置工具执行脚本，不 import skill 代码。

要启用脚本执行，需要在 `.env` 设置：

```env
ALLOW_EXECUTABLE_SKILLS=true
```

## 测试流程

```bash
uv run python scripts/smoke_test.py
```

流程：基础聊天 -> 上传 demo skill -> 等待 reload -> 再聊天 -> 检查 used_skills / tool_calls / worker generation。

## 安全说明

默认只加载 `SKILL.md` 文本指令和 references，不执行上传脚本。若设置 `ALLOW_EXECUTABLE_SKILLS=true`，Worker 可以通过固定内置工具以子进程运行上传 Skill 里的 `scripts/*.py`。这是 demo 级能力，不是生产沙箱。

TODO：
- 用容器或受限用户运行 executable skills。
- 给 Skill 包增加签名和依赖白名单。
- 给长时间 tool 调用增加更严格的 timeout / cancellation。

## LangGraph 用在哪里

- `langgraph.json` 声明了一个最小 graph：`app/graph.py:graph`，使项目可以通过 LangGraph API Server 启动。
- Web/API 通过 `langgraph.json` 的 `http.app` 挂载到 LangGraph API Server 上。
- 真正的聊天 Agent 在 Worker 子进程里使用 `langchain.agents.create_agent` 构建。LangChain v1 agent 底层构建在 LangGraph 之上，因此 tool 调用和 agent runtime 仍然走 LangGraph 体系。
- Agent 只注册固定内置工具：列 skill 资源、读取 reference、执行 scripts 子进程。上传的 skill 代码不会被 import。
- Worker reload、Skill 上传管理、页面 UI 是本 demo 自己实现的，不是 LangGraph 自带能力。

## LLM 日志

Worker 会记录每次请求送入模型的 system prompt、用户消息、当前 skills/tools，以及模型返回的完整 LangChain messages 和 token usage / response metadata。日志关键字：

```text
llm.request
llm.response
```
