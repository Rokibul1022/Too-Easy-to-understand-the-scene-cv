from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from config import get_settings
from models import SceneAnalysis, TemporalMemory, TimelineEvent, VideoMetadata
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


class VideoStore:
    """Lightweight file-backed store — one JSON file per video."""

    def __init__(self) -> None:
        self._cache_dir = settings.cache_dir

    def _path(self, video_id: str, kind: str) -> Path:
        return self._cache_dir / f"{video_id}_{kind}.json"

    def _load(self, video_id: str, kind: str) -> list[dict] | dict:
        p = self._path(video_id, kind)
        if p.exists():
            return json.loads(p.read_text())
        return [] if kind != "memory" else {}

    def _save(self, video_id: str, kind: str, data: Any) -> None:
        p = self._path(video_id, kind)
        p.write_text(json.dumps(data, default=str))

    # ── Video Metadata ──────────────────────────────────────────────────────
    def save_metadata(self, meta: VideoMetadata) -> None:
        self._save(meta.video_id, "meta", meta.model_dump())

    def get_metadata(self, video_id: str) -> VideoMetadata | None:
        d = self._load(video_id, "meta")
        return VideoMetadata(**d) if d else None

    def list_videos(self) -> list[VideoMetadata]:
        results = []
        for p in self._cache_dir.glob("*_meta.json"):
            try:
                results.append(VideoMetadata(**json.loads(p.read_text())))
            except Exception:
                pass
        return results

    # ── Scene Analyses ──────────────────────────────────────────────────────
    def append_analysis(self, analysis: SceneAnalysis) -> None:
        existing: list[dict] = self._load(analysis.video_id, "scenes")  # type: ignore
        existing.append(analysis.model_dump())
        self._save(analysis.video_id, "scenes", existing)

    def get_analyses(self, video_id: str) -> list[SceneAnalysis]:
        raw: list[dict] = self._load(video_id, "scenes")  # type: ignore
        return [SceneAnalysis(**d) for d in raw]

    def get_analyses_near(self, video_id: str, timestamp: float, window: float = 5.0) -> list[SceneAnalysis]:
        return [a for a in self.get_analyses(video_id) if abs(a.timestamp - timestamp) <= window]

    # ── Timeline Events ─────────────────────────────────────────────────────
    def append_event(self, event: TimelineEvent) -> None:
        existing: list[dict] = self._load(event.video_id, "timeline")  # type: ignore
        existing.append(event.model_dump())
        self._save(event.video_id, "timeline", existing)

    def get_events(self, video_id: str) -> list[TimelineEvent]:
        raw: list[dict] = self._load(video_id, "timeline")  # type: ignore
        return sorted([TimelineEvent(**d) for d in raw], key=lambda e: e.timestamp)

    # ── Temporal Memory ─────────────────────────────────────────────────────
    def get_memory(self, video_id: str) -> TemporalMemory:
        d: dict = self._load(video_id, "memory")  # type: ignore
        if d:
            return TemporalMemory(**d)
        return TemporalMemory(video_id=video_id)

    def save_memory(self, memory: TemporalMemory) -> None:
        memory.last_updated = time.time()
        self._save(memory.video_id, "memory", memory.model_dump())

    def update_memory_from_analysis(self, analysis: SceneAnalysis) -> None:
        mem = self.get_memory(analysis.video_id)
        ts = analysis.timestamp

        for obj in analysis.objects:
            mem.tracked_objects.setdefault(obj, []).append(ts)
        for person in analysis.people:
            mem.tracked_people.setdefault(person, []).append(ts)

        # Detect scene transition: description changed significantly
        analyses = self.get_analyses(analysis.video_id)
        if len(analyses) >= 2:
            prev = analyses[-2]
            prev_objs = set(prev.objects)
            curr_objs = set(analysis.objects)
            if prev_objs and curr_objs:
                overlap = len(prev_objs & curr_objs) / max(len(prev_objs | curr_objs), 1)
                if overlap < 0.3:
                    mem.scene_transitions.append(ts)

        mem.active_activities = analysis.activities
        self.save_memory(mem)

    def build_timeline_events(self, video_id: str) -> list[TimelineEvent]:
        """Derive timeline events from stored analyses."""
        analyses = self.get_analyses(video_id)
        events: list[TimelineEvent] = []
        seen_objects: set[str] = set()

        for a in analyses:
            # New objects appearing
            new_objs = set(a.objects) - seen_objects
            if new_objs:
                events.append(TimelineEvent(
                    event_id=str(uuid.uuid4()),
                    video_id=video_id,
                    timestamp=a.timestamp,
                    frame_number=a.frame_number,
                    event_type="object_appear",
                    description=f"New objects: {', '.join(new_objs)}",
                    objects=list(new_objs),
                    people=a.people,
                ))
                seen_objects.update(new_objs)

            if a.activities:
                events.append(TimelineEvent(
                    event_id=str(uuid.uuid4()),
                    video_id=video_id,
                    timestamp=a.timestamp,
                    frame_number=a.frame_number,
                    event_type="activity",
                    description="; ".join(a.activities),
                    objects=a.objects,
                    people=a.people,
                ))

        # Save all events
        for e in events:
            self.append_event(e)
        return events


_store: VideoStore | None = None


def get_store() -> VideoStore:
    global _store
    if _store is None:
        _store = VideoStore()
    return _store
