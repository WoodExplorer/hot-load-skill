from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph


class DemoState(TypedDict, total=False):
    message: str
    response: str


def echo_node(state: DemoState) -> DemoState:
    return {"response": f"LangGraph demo graph is alive: {state.get('message', '')}"}


builder = StateGraph(DemoState)
builder.add_node("echo", echo_node)
builder.set_entry_point("echo")
builder.add_edge("echo", END)
graph = builder.compile()
