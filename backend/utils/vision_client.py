from __future__ import annotations

import base64
import json

import httpx
from tenacity import retry, stop_after_attempt, wait_fixed

from config import get_settings
from models import FrameData, SceneAnalysis
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

SCENE_PROMPT = (
    "Analyze this video frame. Reply ONLY with valid JSON, no markdown:\n"
    '{"description":"one sentence scene description","objects":["obj1","obj2"],'
    '"people":["person description or empty list"],"activities":["activity1"],'
    '"environment":"indoor or outdoor and setting type",'
    '"lighting":"lighting conditions","text_detected":[],"ui_elements":[]}'
)

_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=settings.ollama_timeout)
    return _client


def _encode_image(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _parse_response(raw: str) -> dict:
    text = raw.strip()
    if "```" in text:
        start = text.find("{")
        end = text.rfind("}") + 1
        text = text[start:end]
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        text = text[start:end]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        logger.warning("JSON parse failed", raw=raw[:120])
        return {}


def _to_str(val) -> str:
    """Coerce any value to a clean string, stripping placeholder text."""
    if not val:
        return ""
    s = str(val).strip()
    placeholders = {"<1 sentence>", "...", "<conditions>", "<indoor/outdoor + setting>",
                    "one sentence scene description", "lighting conditions",
                    "indoor or outdoor and setting type"}
    return "" if s in placeholders else s


def _to_list(val) -> list[str]:
    """Coerce any value to list[str], dropping placeholders and empty entries."""
    if not val:
        return []
    items = val if isinstance(val, list) else [val]
    skip = {"...", "<...>", "obj1", "obj2", "activity1", "person description or empty list"}
    return [str(v).strip() for v in items if str(v).strip() and str(v).strip() not in skip]


@retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
async def analyze_frame(frame: FrameData) -> SceneAnalysis:
    payload = {
        "model": settings.ollama_model,
        "prompt": SCENE_PROMPT,
        "images": [_encode_image(frame.image_path)],
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 256},
    }
    resp = await _get_client().post(f"{settings.ollama_base_url}/api/generate", json=payload)
    resp.raise_for_status()
    raw = resp.json().get("response", "")
    p = _parse_response(raw)
    return SceneAnalysis(
        video_id=frame.video_id,
        frame_number=frame.frame_number,
        timestamp=frame.timestamp,
        description=_to_str(p.get("description")) or _to_str(raw[:200]),
        objects=_to_list(p.get("objects")),
        people=_to_list(p.get("people")),
        activities=_to_list(p.get("activities")),
        environment=_to_str(p.get("environment")),
        lighting=_to_str(p.get("lighting")),
        text_detected=_to_list(p.get("text_detected")),
        ui_elements=_to_list(p.get("ui_elements")),
        raw_response=raw,
    )


async def _analyze_safe(frame: FrameData) -> SceneAnalysis:
    try:
        analysis = await analyze_frame(frame)
        logger.info("Frame analyzed", frame=frame.frame_number, ts=frame.timestamp)
        return analysis
    except Exception as e:
        logger.error("Frame analysis failed", frame=frame.frame_number, error=str(e))
        return SceneAnalysis(
            video_id=frame.video_id,
            frame_number=frame.frame_number,
            timestamp=frame.timestamp,
            description="",
            confidence=0.0,
        )


async def analyze_frames_batch(frames: list[FrameData]) -> list[SceneAnalysis]:
    import asyncio
    return await asyncio.gather(*[_analyze_safe(f) for f in frames])
