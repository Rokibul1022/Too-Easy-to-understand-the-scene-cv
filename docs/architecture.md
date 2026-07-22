# Architecture Documentation

## Overview

The Video Scene Understanding Agent is built around a **streaming pipeline** that processes videos frame-by-frame without loading the entire video into memory. All AI inference runs locally via Ollama.

---

## Core Design Principles

1. **Memory efficiency** — frames are extracted as a Python generator; only one frame is in memory at a time
2. **Offline-first** — no cloud APIs; Qwen2.5-VL 3B runs entirely on-device via Ollama
3. **Modular MCP servers** — each capability is an independent MCP server, replaceable without touching the core
4. **File-backed store** — no database required; JSON files in `cache/` hold all state
5. **Extensible agent** — LangGraph nodes are pure functions; new reasoning steps are just new nodes

---

## Data Flow

```
1. User uploads video → FastAPI saves to uploads/
2. ProcessingRequest triggers background task
3. video_processor.extract_frames() yields FrameData one at a time
4. Each frame is preprocessed (resize to ≤1280×720, JPEG compress)
5. Batches of 4 frames sent to Qwen2.5-VL via Ollama
6. SceneAnalysis stored to cache/{video_id}_scenes.json
7. TemporalMemory updated (object tracking, scene transitions)
8. TimelineEvents derived from analyses
9. LangGraph agent answers questions using stored data
```

---

## LangGraph Agent

```
retrieve_node → reason_node → format_node → END
```

- **retrieve_node**: keyword-scores all SceneAnalysis records, returns top 10 + full timeline
- **reason_node**: builds a text prompt with timeline + scenes + memory, calls Ollama text generation
- **format_node**: cleans and returns the final answer

---

## MCP Server Design

Each MCP server is a standalone Python process using `FastMCP`. They communicate via stdio (MCP protocol). The FastAPI backend imports them directly as Python modules for simplicity; in production they can run as separate processes.

### Tool Registry

| Server | Tools |
|--------|-------|
| video_server | `load_video`, `get_metadata`, `list_videos`, `extract_video_frames`, `get_thumbnail`, `get_frame_paths` |
| vision_server | `analyze_single_frame`, `analyze_all_frames`, `get_scene_at`, `get_all_scenes` |
| timeline_server | `build_timeline`, `get_timeline`, `add_event`, `search_timeline`, `get_events_in_range`, `format_timeline_text` |
| memory_server | `get_memory`, `get_tracked_objects`, `get_tracked_people`, `get_scene_transitions`, `update_memory_summary`, `get_context_at` |
| report_server | `generate_markdown_report`, `generate_json_report`, `generate_html_report`, `generate_pdf_report`, `generate_csv_report` |

---

## Temporal Memory

The `TemporalMemory` model tracks:

- `tracked_objects`: dict mapping object name → list of timestamps when seen
- `tracked_people`: dict mapping person description → list of timestamps
- `scene_transitions`: timestamps where object overlap between consecutive frames < 30%
- `active_activities`: activities from the most recent frame
- `summary`: optional LLM-generated summary

Scene transition detection uses Jaccard similarity on object sets between consecutive frames.

---

## Storage Layout

```
cache/
  {video_id}_meta.json      # VideoMetadata
  {video_id}_scenes.json    # list[SceneAnalysis]
  {video_id}_timeline.json  # list[TimelineEvent]
  {video_id}_memory.json    # TemporalMemory
  {video_id}_thumb.jpg      # Thumbnail

frames/
  {video_id}/
    frame_000000.jpg
    frame_000025.jpg
    ...

uploads/
  {uuid}.mp4

reports/
  {video_id}_report.md
  {video_id}_report.json
  {video_id}_report.html
  {video_id}_report.pdf
  {video_id}_scenes.csv
```

---

## Extending the System

### Adding YOLO Detection

```python
# backend/utils/yolo_detector.py
from ultralytics import YOLO
model = YOLO("yolov8n.pt")

def detect_objects(image_path: str) -> list[dict]:
    results = model(image_path)
    return [{"label": r.names[int(c)], "confidence": float(s)}
            for r, c, s in zip(results, results[0].boxes.cls, results[0].boxes.conf)]
```

Then add a `yolo_node` in `agents/nodes.py` and wire it into the graph.

### Adding Whisper Audio

```python
# backend/utils/audio_transcriber.py
import whisper
model = whisper.load_model("base")

def transcribe(video_path: str) -> str:
    return model.transcribe(video_path)["text"]
```

Add a new MCP server `mcp/audio_server/server.py` following the same pattern.

### Adding Live Webcam

Add a new FastAPI endpoint that reads from `cv2.VideoCapture(0)` and streams frames through the same pipeline.
