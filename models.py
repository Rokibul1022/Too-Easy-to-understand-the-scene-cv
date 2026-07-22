from __future__ import annotations

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
import time


class ExtractionStrategy(str, Enum):
    every_n_seconds = "every_n_seconds"
    every_n_frames = "every_n_frames"
    fixed_fps = "fixed_fps"


class VideoMetadata(BaseModel):
    video_id: str
    filename: str
    path: str
    duration: float          # seconds
    total_frames: int
    fps: float
    width: int
    height: int
    size_bytes: int
    format: str


class FrameData(BaseModel):
    video_id: str
    frame_number: int
    timestamp: float         # seconds
    image_path: str
    width: int
    height: int


class SceneAnalysis(BaseModel):
    video_id: str
    frame_number: int
    timestamp: float
    description: str = ""
    objects: list[str] = Field(default_factory=list)
    people: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    environment: str = ""
    lighting: str = ""
    text_detected: list[str] = Field(default_factory=list)
    ui_elements: list[str] = Field(default_factory=list)
    confidence: float = 1.0
    raw_response: str = ""


class TimelineEvent(BaseModel):
    event_id: str
    video_id: str
    timestamp: float
    frame_number: int
    event_type: str          # scene_change | activity | object_appear | object_disappear | text
    description: str
    objects: list[str] = Field(default_factory=list)
    people: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TemporalMemory(BaseModel):
    video_id: str
    tracked_objects: dict[str, list[float]] = Field(default_factory=dict)   # obj -> [timestamps]
    tracked_people: dict[str, list[float]] = Field(default_factory=dict)
    scene_transitions: list[float] = Field(default_factory=list)
    active_activities: list[str] = Field(default_factory=list)
    last_updated: float = Field(default_factory=time.time)
    summary: str = ""


class AgentState(BaseModel):
    video_id: str
    question: str
    retrieved_frames: list[SceneAnalysis] = Field(default_factory=list)
    timeline_events: list[TimelineEvent] = Field(default_factory=list)
    memory: TemporalMemory | None = None
    reasoning_steps: list[str] = Field(default_factory=list)
    answer: str = ""
    error: str = ""


class ProcessingRequest(BaseModel):
    video_id: str
    strategy: ExtractionStrategy = ExtractionStrategy.fixed_fps
    fps: float = 1.0
    every_n_frames: int = 30
    every_n_seconds: float = 1.0


class QuestionRequest(BaseModel):
    video_id: str
    question: str


class ReportRequest(BaseModel):
    video_id: str
    format: str = "markdown"   # markdown | json | html | pdf | csv
    include_timeline: bool = True
    include_scenes: bool = True
