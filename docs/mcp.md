# MCP Server Documentation

The system exposes 5 MCP servers, each responsible for a distinct capability.

## Configuration

`mcp_config.json` defines all servers for MCP-compatible clients (e.g., Claude Desktop, Amazon Q).

```json
{
  "mcpServers": {
    "video-server": { "command": "python", "args": ["mcp/video_server/server.py"] },
    "vision-server": { "command": "python", "args": ["mcp/vision_server/server.py"] },
    "timeline-server": { "command": "python", "args": ["mcp/timeline_server/server.py"] },
    "memory-server": { "command": "python", "args": ["mcp/memory_server/server.py"] },
    "report-server": { "command": "python", "args": ["mcp/report_server/server.py"] }
  }
}
```

---

## Video Server (`mcp/video_server/server.py`)

| Tool | Parameters | Returns |
|------|-----------|---------|
| `load_video` | `video_path: str` | `VideoMetadata dict` |
| `get_metadata` | `video_id: str` | `VideoMetadata dict` |
| `list_videos` | — | `list[VideoMetadata dict]` |
| `extract_video_frames` | `video_path, strategy, fps, every_n_frames, every_n_seconds` | `{video_id, frames_extracted}` |
| `get_thumbnail` | `video_path, timestamp` | `{thumbnail_path}` |
| `get_frame_paths` | `video_id` | `list[str]` |

---

## Vision Server (`mcp/vision_server/server.py`)

| Tool | Parameters | Returns |
|------|-----------|---------|
| `analyze_single_frame` | `video_id, frame_number, timestamp, image_path, width, height` | `SceneAnalysis dict` |
| `analyze_all_frames` | `video_id` | `{video_id, frames_analyzed}` |
| `get_scene_at` | `video_id, timestamp, window` | `list[SceneAnalysis dict]` |
| `get_all_scenes` | `video_id` | `list[SceneAnalysis dict]` |

---

## Timeline Server (`mcp/timeline_server/server.py`)

| Tool | Parameters | Returns |
|------|-----------|---------|
| `build_timeline` | `video_id` | `list[TimelineEvent dict]` |
| `get_timeline` | `video_id` | `list[TimelineEvent dict]` |
| `add_event` | `video_id, timestamp, frame_number, event_type, description, objects, people` | `TimelineEvent dict` |
| `search_timeline` | `video_id, query` | `list[TimelineEvent dict]` |
| `get_events_in_range` | `video_id, start, end` | `list[TimelineEvent dict]` |
| `format_timeline_text` | `video_id` | `str` |

---

## Memory Server (`mcp/memory_server/server.py`)

| Tool | Parameters | Returns |
|------|-----------|---------|
| `get_memory` | `video_id` | `TemporalMemory dict` |
| `get_tracked_objects` | `video_id` | `dict[str, {appearances, count}]` |
| `get_tracked_people` | `video_id` | `dict[str, {appearances, count}]` |
| `get_scene_transitions` | `video_id` | `list[float]` |
| `update_memory_summary` | `video_id, summary` | `{status, video_id}` |
| `get_context_at` | `video_id, timestamp, window` | context dict |

---

## Report Server (`mcp/report_server/server.py`)

| Tool | Parameters | Returns |
|------|-----------|---------|
| `generate_markdown_report` | `video_id` | `str` (markdown content) |
| `generate_json_report` | `video_id` | `str` (file path) |
| `generate_html_report` | `video_id` | `str` (file path) |
| `generate_pdf_report` | `video_id` | `str` (file path) |
| `generate_csv_report` | `video_id` | `str` (file path) |

---

## Running MCP Servers Standalone

```bash
# Each server runs via stdio transport
python mcp/video_server/server.py
python mcp/vision_server/server.py
python mcp/timeline_server/server.py
python mcp/memory_server/server.py
python mcp/report_server/server.py
```

Or start all with:
```bash
python run.py --mcp
```
