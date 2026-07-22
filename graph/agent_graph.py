"""LangGraph graph — wires retrieve → reason → format nodes."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langgraph.graph import END, StateGraph
from models import AgentState
from agents.nodes import format_node, reason_node, retrieve_node


def build_graph():
    builder = StateGraph(dict)
    builder.add_node("retrieve", _sync_retrieve)
    builder.add_node("reason", _sync_reason)
    builder.add_node("format", _sync_format)
    builder.set_entry_point("retrieve")
    builder.add_edge("retrieve", "reason")
    builder.add_edge("reason", "format")
    builder.add_edge("format", END)
    return builder.compile()


def _sync_retrieve(state: dict) -> dict:
    return retrieve_node(AgentState(**state)).model_dump()


def _sync_reason(state: dict) -> dict:
    import asyncio
    agent_state = AgentState(**state)
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # We're inside FastAPI's event loop — use a thread executor
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(asyncio.run, reason_node(agent_state))
            result = future.result()
    else:
        result = asyncio.run(reason_node(agent_state))
    return result.model_dump()


def _sync_format(state: dict) -> dict:
    return format_node(AgentState(**state)).model_dump()


async def run_agent(video_id: str, question: str) -> dict:
    """Run the agent from an async context (FastAPI)."""
    import asyncio
    graph = build_graph()
    initial = AgentState(video_id=video_id, question=question).model_dump()
    # graph.invoke is sync — run it in a thread to avoid blocking the event loop
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, graph.invoke, initial)
    return result
