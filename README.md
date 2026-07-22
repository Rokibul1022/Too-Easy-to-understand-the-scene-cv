# 🎬 Video Scene Understanding Agent

A production-ready **offline** AI agent that understands recorded videos using **Qwen2.5-VL 3B** running locally via Ollama. Optimized for MacBook Air M1 with 8 GB RAM.

---

## Architecture

```
Video Upload
    ↓
Video Processing (OpenCV + FFmpeg)
    ↓
Frame Extraction (streaming, no full-video RAM load)
    ↓
Image Preprocessing (resize, compress)
    ↓
Qwen2.5-VL 3B (via Ollama, local)
    ↓
Scene Understanding (objects, people, activities, OCR)
    ↓
Temporal Memory (cross-frame tracking)
    ↓
LangGraph Agent (retrieve → reason → format)
    ↓
Q&A / Timeline / Reports
```

### MCP Servers

| Server | Responsibilities |
|--------|-----------------|
| `video_server` | Load videos, extract frames, metadata, thumbnails |
| `vision_server` | Qwen2.5-VL inference, OCR, scene analysis |
| `timeline_server` | Store/retrieve events, generate timeline |
| `memory_server` | Temporal memory, object/people tracking |
| `report_server` | Markdown, JSON, HTML, PDF, CSV reports |

---

## Requirements

- macOS (Apple Silicon M1+)
- Python 3.11+
- [Ollama](https://ollama.ai) installed
- FFmpeg (optional, for format conversion)

---

## Installation

```bash
# 1. Clone / enter project
cd video_scene_understand

# 2. Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -e ".[dev]"

# 4. Pull the model
ollama pull qwen2.5vl:3b

# 5. Copy environment config
cp .env .env.local   # edit if needed
```

---

## Running

```bash
# Start everything (backend + frontend)
python run.py

# Backend only
python run.py --backend-only

# Frontend only
python run.py --frontend-only

# With MCP servers
python run.py --mcp
```

- **Backend API**: http://localhost:8000
- **Streamlit UI**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs

---

## Usage

### Via Streamlit UI

1. Open http://localhost:8501
2. Go to **Upload Video** → upload MP4/MOV/AVI/MKV
3. Select FPS and click **Upload & Process**
4. Go to **Chat** → ask questions
5. View **Timeline** and **Scene Explorer**
6. Export **Reports**

### Via API

```bash
# Upload video
curl -X POST http://localhost:8000/api/videos/upload \
  -F "file=@my_video.mp4"

# Process (returns video_id from upload)
curl -X POST http://localhost:8000/api/videos/{video_id}/process \
  -H "Content-Type: application/json" \
  -d '{"video_id": "{video_id}", "strategy": "fixed_fps", "fps": 1.0}'

# Ask a question
curl -X POST http://localhost:8000/api/videos/{video_id}/ask \
  -H "Content-Type: application/json" \
  -d '{"video_id": "{video_id}", "question": "What happens in this video?"}'

# Get timeline
curl http://localhost:8000/api/videos/{video_id}/timeline

# Generate report
curl -X POST http://localhost:8000/api/videos/{video_id}/report \
  -H "Content-Type: application/json" \
  -d '{"video_id": "{video_id}", "format": "markdown"}'
```

---

## Sample Questions

```
What happens in this video?
Summarize the video.
Create a timeline of events.
What happens at 00:45?
When does the person enter?
How many people appear?
Describe the room.
What objects are visible?
What text appears?
Generate a full report.
```

---

## Frame Extraction Strategies

| Strategy | Parameter | Example |
|----------|-----------|---------|
| `fixed_fps` | `fps` | 1.0 = 1 frame/sec |
| `every_n_frames` | `every_n_frames` | 30 = every 30th frame |
| `every_n_seconds` | `every_n_seconds` | 2.0 = every 2 seconds |

---

## Output Formats

| Format | Description |
|--------|-------------|
| Markdown | Full report with timeline and scenes |
| JSON | Machine-readable structured data |
| HTML | Styled web report |
| PDF | Printable document |
| CSV | Scene data for spreadsheets |

---

## Testing

```bash
# Unit tests
pytest tests/unit/ -v

# Integration tests (requires backend running)
pytest tests/integration/ -v

# All tests with coverage
pytest --cov=. --cov-report=html
```

---

## Project Structure

```
video_scene_understand/
├── config.py                    # Central settings (pydantic-settings)
├── models.py                    # All Pydantic schemas
├── run.py                       # Unified launcher
├── mcp_config.json              # MCP server configuration
├── .env                         # Environment variables
├── backend/
│   ├── api/main.py              # FastAPI app
│   └── utils/
│       ├── video_processor.py   # Frame extraction (streaming)
│       ├── vision_client.py     # Ollama/Qwen2.5-VL client
│       ├── store.py             # File-backed data store
│       └── logger.py            # Structured logging
├── agents/
│   └── nodes.py                 # LangGraph agent nodes
├── graph/
│   └── agent_graph.py           # LangGraph graph definition
├── mcp/
│   ├── video_server/server.py   # Video MCP server
│   ├── vision_server/server.py  # Vision MCP server
│   ├── timeline_server/server.py
│   ├── memory_server/server.py
│   └── report_server/server.py
├── frontend/
│   ├── app.py                   # Streamlit entry point
│   ├── api_client.py            # HTTP client for pages
│   └── pages/
│       ├── home.py
│       ├── upload.py
│       ├── timeline.py
│       ├── chat.py
│       ├── scenes.py
│       ├── reports.py
│       ├── settings_page.py
│       └── logs.py
├── uploads/                     # Uploaded videos
├── frames/                      # Extracted frames
├── cache/                       # Processed data (JSON)
├── reports/                     # Generated reports
└── tests/
    ├── unit/
    │   ├── test_video_processor.py
    │   └── test_store.py
    └── integration/
        └── test_api.py
```

---

## Memory & Performance

- Frames are extracted one at a time (generator) — no full video in RAM
- Frames are resized to max 1280×720 before inference
- Inference runs sequentially in batches of 4
- All data is stored as JSON files — no database required
- Processed frame cache prevents re-analysis

---

## Future Expansion

The architecture is designed for easy extension:

```python
# Add YOLO detection — just add a new node in agents/nodes.py
# Add Whisper audio — add audio_processor.py in backend/utils/
# Add live webcam — add a new endpoint in backend/api/main.py
# Add SAM2 segmentation — add a new MCP server in mcp/
```

---

## License

MIT
