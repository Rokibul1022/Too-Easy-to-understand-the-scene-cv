"""Memory MCP Server — temporal memory, object/people tracking."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP
from models import TemporalMemory
from backend.utils.store import get_store
from backend.utils.logger import get_logger

logger = get_logger(__name__)
mcp = FastMCP("memory-server")
store = get_store()


@mcp.tool()
def get_memory(video_id: str) -> dict:
    """Return the current temporal memory for a video."""
    return store.get_memory(video_id).model_dump()


@mcp.tool()
def get_tracked_objects(video_id: str) -> dict:
    """Return all tracked objects and their appearance timestamps."""
    mem = store.get_memory(video_id)
    return {
        obj: {"appearances": timestamps, "count": len(timestamps)}
        for obj, timestamps in mem.tracked_objects.items()
    }


@mcp.tool()
def get_tracked_people(video_id: str) -> dict:
    """Return all tracked people and their appearance timestamps."""
    mem = store.get_memory(video_id)
    return {
        person: {"appearances": timestamps, "count": len(timestamps)}
        for person, timestamps in mem.tracked_people.items()
    }


@mcp.tool()
def get_scene_transitions(video_id: str) -> list[float]:
    """Return timestamps where scene transitions were detected."""
    return store.get_memory(video_id).scene_transitions


@mcp.tool()
def update_memory_summary(video_id: str, summary: str) -> dict:
    """Update the memory summary for a video."""
    mem = store.get_memory(video_id)
    mem.summary = summary
    store.save_memory(mem)
    return {"status": "updated", "video_id": video_id}


@mcp.tool()
def get_context_at(video_id: str, timestamp: float, window: float = 10.0) -> dict:
    """Return memory context relevant to a specific timestamp."""
    mem = store.get_memory(video_id)
    analyses = store.get_analyses_near(video_id, timestamp, window)

    active_objects: set[str] = set()
    active_people: set[str] = set()
    activities: list[str] = []

    for a in analyses:
        active_objects.update(a.objects)
        active_people.update(a.people)
        activities.extend(a.activities)

    return {
        "timestamp": timestamp,
        "active_objects": list(active_objects),
        "active_people": list(active_people),
        "activities": list(set(activities)),
        "scene_transitions_nearby": [
            t for t in mem.scene_transitions if abs(t - timestamp) <= window
        ],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
