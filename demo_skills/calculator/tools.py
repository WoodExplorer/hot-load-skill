from langchain_core.tools import tool


@tool
def calculate(expression: str) -> str:
    """执行简单数学表达式计算，例如 37 * 19。"""
    allowed = set("0123456789+-*/(). ")
    if any(ch not in allowed for ch in expression):
        return "Only simple arithmetic expressions are allowed."
    return str(eval(expression, {"__builtins__": {}}, {}))


def get_tools():
    return [calculate]
