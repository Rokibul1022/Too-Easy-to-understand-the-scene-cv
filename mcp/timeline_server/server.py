"""Timeline MCP Server — store/retrieve events, generate timeline."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP
from models import TimelineEvent
from backend.utils.store import get_store
from backend.utils.logger import get_logger

logger = get_logger(__name__)
mcp = FastMCP("timeline-server")
store = get_store()


@mcp.tool()
def build_timeline(video_id: str) -> list[dict]:
    """Derive and store timeline events from scene analyses."""
    events = store.build_timeline_events(video_id)
    return [e.model_dump() for e in events]


@mcp.tool()
def get_timeline(video_id: str) -> list[dict]:
    """Return all timeline events sorted by timestamp."""
    return [e.model_dump() for e in store.get_events(video_id)]


@mcp.tool()
def add_event(
    video_id: str,
    timestamp: float,
    frame_number: int,
    event_type: str,
    description: str,
    objects: list[str] | None = None,
    people: list[str] | None = None,
) -> dict:
    """Manually add a timeline event."""
    event = TimelineEvent(
        event_id=str(uuid.uuid4()),
        video_id=video_id,
        timestamp=timestamp,
        frame_number=frame_number,
        event_type=event_type,
        description=description,
        objects=objects or [],
        people=people or [],
    )
    store.append_event(event)
    return event.model_dump()


@mcp.tool()
def search_timeline(video_id: str, query: str) -> list[dict]:
    """Search timeline events by keyword."""
    q = query.lower()
    return [
        e.model_dump()
        for e in store.get_events(video_id)
        if q in e.description.lower()
        or any(q in o.lower() for o in e.objects)
        or any(q in p.lower() for p in e.people)
    ]


@mcp.tool()
def get_events_in_range(video_id: str, start: float, end: float) -> list[dict]:
    """Return events within a time range [start, end] seconds."""
    return [
        e.model_dump()
        for e in store.get_events(video_id)
        if start <= e.timestamp <= end
    ]


@mcp.tool()
def format_timeline_text(video_id: str) -> str:
    """Return a human-readable timeline string."""
    events = store.get_events(video_id)
    if not events:
        return "No timeline events found."
    lines = []
    for e in events:
        mins = int(e.timestamp // 60)
        secs = int(e.timestamp % 60)
        lines.append(f"{mins:02d}:{secs:02d}  {e.description}")
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run(transport="stdio")
