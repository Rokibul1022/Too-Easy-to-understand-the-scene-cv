# API Documentation

Base URL: `http://localhost:8000`

Interactive docs: `http://localhost:8000/docs`

---

## Endpoints

### Health

```
GET /health
```
Returns `{"status": "ok", "model": "qwen2.5vl:3b"}`

---

### Videos

#### Upload Video
```
POST /api/videos/upload
Content-Type: multipart/form-data

file: <video file>
```
Returns `VideoMetadata` including `video_id`.

#### List Videos
```
GET /api/videos
```
Returns `list[VideoMetadata]`

#### Get Video
```
GET /api/videos/{video_id}
```
Returns `VideoMetadata`

---

### Processing

#### Process Video
```
POST /api/videos/{video_id}/process
Content-Type: application/json

{
  "video_id": "string",
  "strategy": "fixed_fps" | "every_n_frames" | "every_n_seconds",
  "fps": 1.0,
  "every_n_frames": 30,
  "every_n_seconds": 1.0
}
```
Starts background processing. Returns `{"status": "processing_started"}`.

---

### Data

#### Get Scenes
```
GET /api/videos/{video_id}/scenes
```
Returns `list[SceneAnalysis]`

#### Get Timeline
```
GET /api/videos/{video_id}/timeline
```
Returns `list[TimelineEvent]` sorted by timestamp.

#### Get Memory
```
GET /api/videos/{video_id}/memory
```
Returns `TemporalMemory`

---

### Q&A

#### Ask Question
```
POST /api/videos/{video_id}/ask
Content-Type: application/json

{
  "video_id": "string",
  "question": "What happens in this video?"
}
```
Returns:
```json
{
  "answer": "string",
  "reasoning_steps": ["string"]
}
```

---

### Reports

#### Generate Report
```
POST /api/videos/{video_id}/report
Content-Type: application/json

{
  "video_id": "string",
  "format": "markdown" | "json" | "html" | "pdf" | "csv"
}
```
- `markdown`: returns `{"content": "...", "format": "markdown"}`
- `json`, `html`, `pdf`, `csv`: returns file download

---

## Data Models

### VideoMetadata
```json
{
  "video_id": "abc123",
  "filename": "video.mp4",
  "path": "/uploads/...",
  "duration": 120.5,
  "total_frames": 3012,
  "fps": 25.0,
  "width": 1920,
  "height": 1080,
  "size_bytes": 52428800,
  "format": "MP4"
}
```

### SceneAnalysis
```json
{
  "video_id": "abc123",
  "frame_number": 25,
  "timestamp": 1.0,
  "description": "A person sits at a desk typing on a laptop.",
  "objects": ["desk", "laptop", "chair", "monitor"],
  "people": ["person in blue shirt"],
  "activities": ["sitting", "typing"],
  "environment": "indoor office",
  "lighting": "artificial overhead lighting",
  "text_detected": ["HELLO WORLD"],
  "ui_elements": [],
  "confidence": 1.0
}
```

### TimelineEvent
```json
{
  "event_id": "uuid",
  "video_id": "abc123",
  "timestamp": 5.0,
  "frame_number": 125,
  "event_type": "activity",
  "description": "Person starts typing",
  "objects": ["laptop", "keyboard"],
  "people": ["person in blue shirt"],
  "metadata": {}
}
```
