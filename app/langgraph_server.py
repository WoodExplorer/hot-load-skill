from __future__ import annotations

import argparse
import json
import os

from langgraph_api.cli import run_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Run LangGraph API with custom HTTP routes.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("--no-reload", action="store_true")
    parser.add_argument("--config", default="langgraph.json")
    parser.add_argument("--n-jobs-per-worker", type=int, default=None)
    parser.add_argument("--runtime-edition", default="inmem")
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as file:
        config_data = json.load(file)

    kwargs = {}
    if args.runtime_edition == "postgres":
        kwargs["__redis_uri__"] = os.getenv("REDIS_URI")
        kwargs["__database_uri__"] = os.getenv("DATABASE_URI")
        kwargs["__migrations_path__"] = os.getenv("MIGRATIONS_PATH")

    run_server(
        host=args.host,
        port=args.port,
        reload=not args.no_reload,
        graphs=config_data.get("graphs", {}),
        n_jobs_per_worker=args.n_jobs_per_worker,
        env=config_data.get("env"),
        auth=config_data.get("auth"),
        http=config_data.get("http"),
        ui=config_data.get("ui"),
        webhooks=config_data.get("webhooks"),
        ui_config=config_data.get("ui_config"),
        checkpointer=config_data.get("checkpointer"),
        runtime_edition=args.runtime_edition,
        **kwargs,
    )


if __name__ == "__main__":
    main()
