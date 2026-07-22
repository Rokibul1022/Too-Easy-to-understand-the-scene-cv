"""Unit tests for VideoStore."""
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from models import SceneAnalysis, TemporalMemory, TimelineEvent, VideoMetadata
import time
import uuid


@pytest.fixture
def tmp_store(tmp_path, monkeypatch):
    """Create a VideoStore backed by a temp directory."""
    import config
    settings = config.get_settings()
    monkeypatch.setattr(settings, "cache_dir", tmp_path)

    # Reset singleton
    import backend.utils.store as store_mod
    store_mod._store = None
    store = store_mod.get_store()
    store._cache_dir = tmp_path
    return store


def _make_meta(video_id="vid1") -> VideoMetadata:
    return VideoMetadata(
        video_id=video_id, filename="test.mp4", path="/tmp/test.mp4",
        duration=60.0, total_frames=1500, fps=25.0,
        width=1280, height=720, size_bytes=1024, format="MP4",
    )


def _make_analysis(video_id="vid1", ts=0.0) -> SceneAnalysis:
    return SceneAnalysis(
        video_id=video_id, frame_number=int(ts * 25), timestamp=ts,
        description="A person sits at a desk.",
        objects=["desk", "chair", "laptop"],
        people=["person in blue shirt"],
        activities=["sitting", "typing"],
    )


def test_save_and_get_metadata(tmp_store):
    meta = _make_meta()
    tmp_store.save_metadata(meta)
    loaded = tmp_store.get_metadata("vid1")
    assert loaded is not None
    assert loaded.filename == "test.mp4"


def test_append_and_get_analyses(tmp_store):
    a1 = _make_analysis(ts=0.0)
    a2 = _make_analysis(ts=1.0)
    tmp_store.append_analysis(a1)
    tmp_store.append_analysis(a2)
    results = tmp_store.get_analyses("vid1")
    assert len(results) == 2


def test_get_analyses_near(tmp_store):
    for ts in [0.0, 5.0, 10.0, 15.0]:
        tmp_store.append_analysis(_make_analysis(ts=ts))
    near = tmp_store.get_analyses_near("vid1", timestamp=5.0, window=3.0)
    timestamps = [a.timestamp for a in near]
    assert 5.0 in timestamps
    assert 0.0 not in timestamps
    assert 10.0 not in timestamps


def test_memory_update(tmp_store):
    a = _make_analysis(ts=2.0)
    tmp_store.append_analysis(a)
    tmp_store.update_memory_from_analysis(a)
    mem = tmp_store.get_memory("vid1")
    assert "desk" in mem.tracked_objects
    assert "person in blue shirt" in mem.tracked_people


def test_list_videos(tmp_store):
    tmp_store.save_metadata(_make_meta("v1"))
    tmp_store.save_metadata(_make_meta("v2"))
    videos = tmp_store.list_videos()
    ids = {v.video_id for v in videos}
    assert "v1" in ids
    assert "v2" in ids
