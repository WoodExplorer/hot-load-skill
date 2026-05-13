---
name: calculator
description: 当用户要求计算数学表达式、乘法、除法、加减运算时使用。
version: 0.1.0
---

# Calculator Skill

当用户要求计算数学表达式时：

1. 调用 `list_skill_resources` 查看 calculator 的 scripts。
2. 调用 `run_skill_script` 执行 `calculate.py`，参数格式为 `{"expression":"37 * 19"}`。
3. 基于脚本返回的 JSON 给出结果。

回答时直接给出计算结果，并简短说明使用了 calculator skill。
