"""Vision MCP Server — Qwen2.5-VL inference, OCR, scene analysis."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP
from config import get_settings
from models import FrameData, SceneAnalysis
from backend.utils.vision_client import analyze_frame, analyze_frames_batch
from backend.utils.store import get_store
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()
mcp = FastMCP("vision-server")
store = get_store()


@mcp.tool()
def analyze_single_frame(
    video_id: str,
    frame_number: int,
    timestamp: float,
    image_path: str,
    width: int = 0,
    height: int = 0,
) -> dict:
    """Analyze a single frame with Qwen2.5-VL and store the result."""
    frame = FrameData(
        video_id=video_id,
        frame_number=frame_number,
        timestamp=timestamp,
        image_path=image_path,
        width=width,
        height=height,
    )
    analysis = asyncio.run(analyze_frame(frame))
    store.append_analysis(analysis)
    store.update_memory_from_analysis(analysis)
    return analysis.model_dump()


@mcp.tool()
def analyze_all_frames(video_id: str) -> dict:
    """Analyze all extracted frames for a video. Returns count."""
    frame_dir = settings.frames_dir / video_id
    if not frame_dir.exists():
        return {"error": "No frames found. Run extract_video_frames first."}

    frame_paths = sorted(frame_dir.glob("frame_*.jpg"))
    frames = []
    for p in frame_paths:
        # Parse frame number from filename: frame_000042.jpg
        num = int(p.stem.split("_")[1])
        meta = store.get_metadata(video_id)
        fps = meta.fps if meta else 25.0
        frames.append(FrameData(
            video_id=video_id,
            frame_number=num,
            timestamp=round(num / fps, 3),
            image_path=str(p),
            width=0,
            height=0,
        ))

    # Process in batches to manage memory
    batch_size = settings.batch_size
    total = 0
    for i in range(0, len(frames), batch_size):
        batch = frames[i:i + batch_size]
        results = asyncio.run(analyze_frames_batch(batch))
        for r in results:
            store.append_analysis(r)
            store.update_memory_from_analysis(r)
        total += len(results)
        logger.info("Batch processed", batch=i // batch_size + 1, total=total)

    return {"video_id": video_id, "frames_analyzed": total}


@mcp.tool()
def get_scene_at(video_id: str, timestamp: float, window: float = 5.0) -> list[dict]:
    """Return scene analyses near a given timestamp."""
    return [a.model_dump() for a in store.get_analyses_near(video_id, timestamp, window)]


@mcp.tool()
def get_all_scenes(video_id: str) -> list[dict]:
    """Return all scene analyses for a video."""
    return [a.model_dump() for a in store.get_analyses(video_id)]


if __name__ == "__main__":
    mcp.run(transport="stdio")
