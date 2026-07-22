"""Integration tests for FastAPI backend."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


@pytest.fixture(scope="module")
def client(tmp_path_factory, monkeypatch):
    tmp = tmp_path_factory.mktemp("data")
    import config
    s = config.get_settings()
    monkeypatch.setattr(s, "upload_dir", tmp / "uploads")
    monkeypatch.setattr(s, "frames_dir", tmp / "frames")
    monkeypatch.setattr(s, "cache_dir", tmp / "cache")
    monkeypatch.setattr(s, "reports_dir", tmp / "reports")
    s.ensure_dirs()

    import backend.utils.store as store_mod
    store_mod._store = None

    from backend.api.main import app
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_videos_empty(client):
    r = client.get("/api/videos")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_upload_invalid_format(client):
    r = client.post(
        "/api/videos/upload",
        files={"file": ("test.txt", b"not a video", "text/plain")},
    )
    assert r.status_code == 400


def test_get_nonexistent_video(client):
    r = client.get("/api/videos/nonexistent")
    assert r.status_code == 404


def test_ask_nonexistent_video(client):
    r = client.post(
        "/api/videos/nonexistent/ask",
        json={"video_id": "nonexistent", "question": "What happens?"},
    )
    assert r.status_code == 404
