from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Generator

import cv2
import numpy as np
from PIL import Image

from config import get_settings
from models import ExtractionStrategy, FrameData, ProcessingRequest, VideoMetadata
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

SUPPORTED_FORMATS = {".mp4", ".mov", ".avi", ".mkv"}


def get_video_id(path: str) -> str:
    return hashlib.md5(path.encode()).hexdigest()[:12]


def get_video_metadata(video_path: str) -> VideoMetadata:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video: {video_path}")
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps > 0 else 0.0
        p = Path(video_path)
        return VideoMetadata(
            video_id=get_video_id(video_path),
            filename=p.name,
            path=video_path,
            duration=duration,
            total_frames=total_frames,
            fps=fps,
            width=width,
            height=height,
            size_bytes=p.stat().st_size,
            format=p.suffix.lstrip(".").upper(),
        )
    finally:
        cap.release()


def _frame_indices(meta: VideoMetadata, req: ProcessingRequest) -> list[int]:
    """Compute which frame indices to extract based on strategy."""
    fps = meta.fps
    total = meta.total_frames

    if req.strategy == ExtractionStrategy.fixed_fps:
        step = max(1, int(fps / req.fps))
    elif req.strategy == ExtractionStrategy.every_n_frames:
        step = max(1, req.every_n_frames)
    else:  # every_n_seconds
        step = max(1, int(fps * req.every_n_seconds))

    return list(range(0, total, step))


def preprocess_frame(frame: np.ndarray) -> Image.Image:
    """Resize and convert BGR frame to PIL Image optimized for Qwen2.5-VL."""
    h, w = frame.shape[:2]
    max_w, max_h = settings.max_frame_width, settings.max_frame_height
    if w > max_w or h > max_h:
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))


def extract_frames(
    video_path: str,
    req: ProcessingRequest,
    output_dir: Path | None = None,
) -> Generator[FrameData, None, None]:
    """Stream frames one at a time — never loads full video into RAM."""
    meta = get_video_metadata(video_path)
    indices = _frame_indices(meta, req)
    out_dir = output_dir or (settings.frames_dir / meta.video_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video: {video_path}")

    try:
        prev_pos = -1
        for idx in indices:
            if idx != prev_pos + 1:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if not ret:
                break
            prev_pos = idx

            img = preprocess_frame(frame)
            frame_path = out_dir / f"frame_{idx:06d}.jpg"
            img.save(frame_path, "JPEG", quality=settings.frame_quality, optimize=True)

            yield FrameData(
                video_id=meta.video_id,
                frame_number=idx,
                timestamp=round(idx / meta.fps, 3),
                image_path=str(frame_path),
                width=img.width,
                height=img.height,
            )
    finally:
        cap.release()


def generate_thumbnail(video_path: str, timestamp: float = 0.0) -> str:
    """Extract a single frame as thumbnail, return path."""
    meta = get_video_metadata(video_path)
    cap = cv2.VideoCapture(video_path)
    frame_idx = int(timestamp * meta.fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        raise ValueError("Could not read frame for thumbnail")
    img = preprocess_frame(frame)
    thumb_path = settings.cache_dir / f"{meta.video_id}_thumb.jpg"
    img.save(thumb_path, "JPEG", quality=80)
    return str(thumb_path)
