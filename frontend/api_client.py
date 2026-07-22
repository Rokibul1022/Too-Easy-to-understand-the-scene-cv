"""Shared HTTP client for Streamlit pages → FastAPI backend."""
import httpx
import streamlit as st

DEFAULT_API_BASE = "http://localhost:8000"


def _base() -> str:
    try:
        return st.session_state.get("api_base", DEFAULT_API_BASE)
    except Exception:
        return DEFAULT_API_BASE


def upload_video(file_bytes: bytes, filename: str) -> dict:
    r = httpx.post(f"{_base()}/api/videos/upload", files={"file": (filename, file_bytes)}, timeout=60)
    r.raise_for_status()
    return r.json()


def list_videos() -> list[dict]:
    r = httpx.get(f"{_base()}/api/videos", timeout=10)
    r.raise_for_status()
    return r.json()


def get_video(video_id: str) -> dict:
    r = httpx.get(f"{_base()}/api/videos/{video_id}", timeout=10)
    r.raise_for_status()
    return r.json()


def get_status(video_id: str) -> dict:
    r = httpx.get(f"{_base()}/api/videos/{video_id}/status", timeout=5)
    r.raise_for_status()
    return r.json()


def process_video(video_id: str, fps: float = 1.0, strategy: str = "fixed_fps") -> dict:
    r = httpx.post(
        f"{_base()}/api/videos/{video_id}/process",
        json={"video_id": video_id, "strategy": strategy, "fps": fps},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def get_scenes(video_id: str) -> list[dict]:
    r = httpx.get(f"{_base()}/api/videos/{video_id}/scenes", timeout=10)
    r.raise_for_status()
    return r.json()


def get_timeline(video_id: str) -> list[dict]:
    r = httpx.get(f"{_base()}/api/videos/{video_id}/timeline", timeout=10)
    r.raise_for_status()
    return r.json()


def get_memory(video_id: str) -> dict:
    r = httpx.get(f"{_base()}/api/videos/{video_id}/memory", timeout=10)
    r.raise_for_status()
    return r.json()


def ask_question(video_id: str, question: str) -> dict:
    r = httpx.post(
        f"{_base()}/api/videos/{video_id}/ask",
        json={"video_id": video_id, "question": question},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()


def generate_report(video_id: str, fmt: str = "markdown") -> dict | bytes:
    r = httpx.post(
        f"{_base()}/api/videos/{video_id}/report",
        json={"video_id": video_id, "format": fmt},
        timeout=60,
    )
    r.raise_for_status()
    if fmt in ("json", "html", "pdf", "csv"):
        return r.content
    return r.json()
