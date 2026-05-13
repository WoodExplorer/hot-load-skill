from __future__ import annotations

import ast
import json
import sys


def main() -> None:
    payload = json.loads(sys.argv[1] if len(sys.argv) > 1 else "{}")
    expression = str(payload.get("expression", ""))
    allowed = set("0123456789+-*/(). ")
    if any(ch not in allowed for ch in expression):
        print(json.dumps({"error": "Only simple arithmetic expressions are allowed."}, ensure_ascii=False))
        return
    try:
        ast.parse(expression, mode="eval")
        result = eval(expression, {"__builtins__": {}}, {})
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return
    print(json.dumps({"expression": expression, "result": result}, ensure_ascii=False))


if __name__ == "__main__":
    main()
