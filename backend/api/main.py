"""FastAPI backend — video upload, processing, Q&A, reports."""
from __future__ import annotations

import asyncio
import shutil
import uuid
from pathlib import Path

import httpx
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from config import get_settings
from models import ProcessingRequest, QuestionRequest, ReportRequest
from backend.utils.store import get_store
from backend.utils.video_processor import extract_frames, get_video_metadata
from backend.utils.vision_client import analyze_frames_batch
from graph.agent_graph import run_agent
from backend.utils.logger import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)
settings = get_settings()
store = get_store()

app = FastAPI(title="Video Scene Understanding Agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Upload ──────────────────────────────────────────────────────────────────

@app.post("/api/videos/upload")
async def upload_video(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".mp4", ".mov", ".avi", ".mkv"}:
        raise HTTPException(400, f"Unsupported format: {suffix}")

    dest = settings.upload_dir / f"{uuid.uuid4()}{suffix}"
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    meta = get_video_metadata(str(dest))
    store.save_metadata(meta)
    logger.info("Video uploaded", video_id=meta.video_id, file=file.filename)
    return meta.model_dump()


# ── Videos ─────────────────────────────────────────────────────────────────

@app.get("/api/videos")
def list_videos():
    return [m.model_dump() for m in store.list_videos()]


@app.get("/api/videos/{video_id}")
def get_video(video_id: str):
    meta = store.get_metadata(video_id)
    if not meta:
        raise HTTPException(404, "Video not found")
    return meta.model_dump()


# ── Processing status tracker ───────────────────────────────────────────────
# video_id -> {"status": "processing"|"done"|"idle", "done": int, "total": int}
_processing_status: dict[str, dict] = {}


@app.get("/api/videos/{video_id}/status")
def get_processing_status(video_id: str):
    return _processing_status.get(video_id, {"status": "idle", "done": 0, "total": 0})


@app.post("/api/videos/{video_id}/process")
async def process_video(video_id: str, req: ProcessingRequest, background_tasks: BackgroundTasks):
    meta = store.get_metadata(video_id)
    if not meta:
        raise HTTPException(404, "Video not found")
    req.video_id = video_id
    _processing_status[video_id] = {"status": "processing", "done": 0, "total": 0}
    background_tasks.add_task(_process_video_task, meta.path, req)
    return {"status": "processing_started", "video_id": video_id}


async def _process_video_task(video_path: str, req: ProcessingRequest) -> None:
    """Background task: extract frames, skip already-analyzed, analyze in batches."""
    from backend.utils.video_processor import _frame_indices, get_video_metadata as _get_meta
    meta = _get_meta(video_path)
    total_frames = len(_frame_indices(meta, req))

    # Build set of already-analyzed frame numbers to skip re-work
    existing = {a.frame_number for a in store.get_analyses(req.video_id)}
    _processing_status[req.video_id] = {"status": "processing", "done": len(existing), "total": total_frames}

    frames = []
    done = len(existing)

    for frame in extract_frames(video_path, req):
        if frame.frame_number in existing:
            continue
        frames.append(frame)
        if len(frames) >= settings.batch_size:
            results = await analyze_frames_batch(frames)
            for r in results:
                store.append_analysis(r)
                store.update_memory_from_analysis(r)
            done += len(results)
            _processing_status[req.video_id]["done"] = done
            frames.clear()

    if frames:
        results = await analyze_frames_batch(frames)
        for r in results:
            store.append_analysis(r)
            store.update_memory_from_analysis(r)
        done += len(results)

    store.build_timeline_events(req.video_id)
    _processing_status[req.video_id] = {"status": "done", "done": done, "total": total_frames}
    logger.info("Processing complete", video_id=req.video_id, frames=done)


# ── Scenes & Timeline ───────────────────────────────────────────────────────

@app.get("/api/videos/{video_id}/scenes")
def get_scenes(video_id: str):
    return [a.model_dump() for a in store.get_analyses(video_id)]


@app.get("/api/videos/{video_id}/timeline")
def get_timeline(video_id: str):
    return [e.model_dump() for e in store.get_events(video_id)]


@app.get("/api/videos/{video_id}/memory")
def get_memory(video_id: str):
    return store.get_memory(video_id).model_dump()


# ── Q&A ─────────────────────────────────────────────────────────────────────

@app.post("/api/videos/{video_id}/ask")
async def ask_question(video_id: str, req: QuestionRequest):
    if not store.get_metadata(video_id):
        raise HTTPException(404, "Video not found")
    result = await run_agent(video_id=video_id, question=req.question)
    return {"answer": result.get("answer", ""), "reasoning_steps": result.get("reasoning_steps", [])}


# ── Reports ─────────────────────────────────────────────────────────────────

@app.post("/api/videos/{video_id}/report")
async def generate_report(video_id: str, req: ReportRequest):
    if not store.get_metadata(video_id):
        raise HTTPException(404, "Video not found")

    fmt = req.format.lower()
    if fmt == "markdown":
        from mcp.report_server.server import generate_markdown_report
        content = generate_markdown_report(video_id)
        return {"content": content, "format": "markdown"}
    elif fmt == "json":
        from mcp.report_server.server import generate_json_report
        path = generate_json_report(video_id)
        return FileResponse(path, media_type="application/json")
    elif fmt == "html":
        from mcp.report_server.server import generate_html_report
        path = generate_html_report(video_id)
        return FileResponse(path, media_type="text/html")
    elif fmt == "pdf":
        from mcp.report_server.server import generate_pdf_report
        path = generate_pdf_report(video_id)
        return FileResponse(path, media_type="application/pdf")
    elif fmt == "csv":
        from mcp.report_server.server import generate_csv_report
        path = generate_csv_report(video_id)
        return FileResponse(path, media_type="text/csv")
    else:
        raise HTTPException(400, f"Unsupported format: {fmt}")


# ── Health ──────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    ollama_ok = False
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            r = await client.get(f"{settings.ollama_base_url}/api/tags")
            ollama_ok = r.status_code == 200
    except Exception:
        pass
    return {
        "status": "ok",
        "model": settings.ollama_model,
        "ollama": "online" if ollama_ok else "offline — run: ollama serve",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.api.main:app", host=settings.api_host, port=settings.api_port, reload=True)
