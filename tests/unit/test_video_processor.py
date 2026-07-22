"""Unit tests for video processor utilities."""
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.utils.video_processor import preprocess_frame, _frame_indices
from models import ExtractionStrategy, ProcessingRequest, VideoMetadata


def _make_meta(total_frames=100, fps=25.0) -> VideoMetadata:
    return VideoMetadata(
        video_id="test123",
        filename="test.mp4",
        path="/tmp/test.mp4",
        duration=total_frames / fps,
        total_frames=total_frames,
        fps=fps,
        width=1920,
        height=1080,
        size_bytes=1024 * 1024,
        format="MP4",
    )


def test_frame_indices_fixed_fps():
    meta = _make_meta(total_frames=100, fps=25.0)
    req = ProcessingRequest(video_id="test", strategy=ExtractionStrategy.fixed_fps, fps=1.0)
    indices = _frame_indices(meta, req)
    assert indices[0] == 0
    assert all(indices[i + 1] - indices[i] == 25 for i in range(len(indices) - 1))


def test_frame_indices_every_n_frames():
    meta = _make_meta(total_frames=100, fps=25.0)
    req = ProcessingRequest(video_id="test", strategy=ExtractionStrategy.every_n_frames, every_n_frames=10)
    indices = _frame_indices(meta, req)
    assert indices == list(range(0, 100, 10))


def test_frame_indices_every_n_seconds():
    meta = _make_meta(total_frames=100, fps=25.0)
    req = ProcessingRequest(video_id="test", strategy=ExtractionStrategy.every_n_seconds, every_n_seconds=2.0)
    indices = _frame_indices(meta, req)
    assert all(indices[i + 1] - indices[i] == 50 for i in range(len(indices) - 1))


def test_preprocess_frame_resizes():
    """Large frame should be resized to fit within max dimensions."""
    frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    img = preprocess_frame(frame)
    assert img.width <= 1280
    assert img.height <= 720


def test_preprocess_frame_small_unchanged():
    """Small frame should not be upscaled."""
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    img = preprocess_frame(frame)
    assert img.width == 640
    assert img.height == 480
