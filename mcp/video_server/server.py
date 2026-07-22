"""Video MCP Server — load videos, extract frames, metadata, thumbnails."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP
from config import get_settings
from models import ExtractionStrategy, ProcessingRequest, VideoMetadata
from backend.utils.video_processor import (
    extract_frames,
    generate_thumbnail,
    get_video_id,
    get_video_metadata,
)
from backend.utils.store import get_store
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()
mcp = FastMCP("video-server")
store = get_store()


@mcp.tool()
def load_video(video_path: str) -> dict:
    """Load a video file and return its metadata."""
    if not Path(video_path).exists():
        return {"error": f"File not found: {video_path}"}
    suffix = Path(video_path).suffix.lower()
    if suffix not in {".mp4", ".mov", ".avi", ".mkv"}:
        return {"error": f"Unsupported format: {suffix}"}
    meta = get_video_metadata(video_path)
    store.save_metadata(meta)
    logger.info("Video loaded", video_id=meta.video_id, duration=meta.duration)
    return meta.model_dump()


@mcp.tool()
def get_metadata(video_id: str) -> dict:
    """Return stored metadata for a video."""
    meta = store.get_metadata(video_id)
    if not meta:
        return {"error": f"Video not found: {video_id}"}
    return meta.model_dump()


@mcp.tool()
def list_videos() -> list[dict]:
    """List all loaded videos."""
    return [m.model_dump() for m in store.list_videos()]


@mcp.tool()
def extract_video_frames(
    video_path: str,
    strategy: str = "fixed_fps",
    fps: float = 1.0,
    every_n_frames: int = 30,
    every_n_seconds: float = 1.0,
) -> dict:
    """Extract frames from a video and store them. Returns frame count."""
    meta = get_video_metadata(video_path)
    req = ProcessingRequest(
        video_id=meta.video_id,
        strategy=ExtractionStrategy(strategy),
        fps=fps,
        every_n_frames=every_n_frames,
        every_n_seconds=every_n_seconds,
    )
    count = 0
    for frame in extract_frames(video_path, req):
        count += 1
    logger.info("Frames extracted", video_id=meta.video_id, count=count)
    return {"video_id": meta.video_id, "frames_extracted": count}


@mcp.tool()
def get_thumbnail(video_path: str, timestamp: float = 0.0) -> dict:
    """Generate a thumbnail at the given timestamp."""
    path = generate_thumbnail(video_path, timestamp)
    return {"thumbnail_path": path}


@mcp.tool()
def get_frame_paths(video_id: str) -> list[str]:
    """Return sorted list of extracted frame paths for a video."""
    frame_dir = settings.frames_dir / video_id
    if not frame_dir.exists():
        return []
    return sorted(str(p) for p in frame_dir.glob("frame_*.jpg"))


if __name__ == "__main__":
    mcp.run(transport="stdio")
