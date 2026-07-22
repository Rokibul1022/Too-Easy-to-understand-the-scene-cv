"""Report MCP Server — generate Markdown, JSON, HTML, PDF, CSV reports."""
from __future__ import annotations

import csv
import io
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP
from config import get_settings
from backend.utils.store import get_store
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()
mcp = FastMCP("report-server")
store = get_store()


def _fmt_ts(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


@mcp.tool()
def generate_markdown_report(video_id: str) -> str:
    """Generate a full Markdown report for a video."""
    meta = store.get_metadata(video_id)
    analyses = store.get_analyses(video_id)
    events = store.get_events(video_id)
    mem = store.get_memory(video_id)

    lines = [f"# Video Analysis Report\n"]
    if meta:
        lines += [
            f"**File:** {meta.filename}  ",
            f"**Duration:** {_fmt_ts(meta.duration)}  ",
            f"**Resolution:** {meta.width}×{meta.height}  ",
            f"**FPS:** {meta.fps:.2f}  ",
            f"**Frames Analyzed:** {len(analyses)}\n",
        ]

    lines.append("## Timeline\n")
    for e in events:
        lines.append(f"- `{_fmt_ts(e.timestamp)}` — {e.description}")

    lines.append("\n## Scene Descriptions\n")
    for a in analyses:
        lines.append(f"### {_fmt_ts(a.timestamp)}")
        lines.append(f"{a.description}\n")
        if a.objects:
            lines.append(f"**Objects:** {', '.join(a.objects)}")
        if a.people:
            lines.append(f"**People:** {', '.join(a.people)}")
        if a.activities:
            lines.append(f"**Activities:** {', '.join(a.activities)}")
        if a.text_detected:
            lines.append(f"**Text:** {', '.join(a.text_detected)}")
        lines.append("")

    lines.append("## Tracked Objects\n")
    for obj, tss in mem.tracked_objects.items():
        lines.append(f"- **{obj}**: seen {len(tss)} times, first at {_fmt_ts(tss[0])}")

    if mem.tracked_people:
        lines.append("\n## People\n")
        for p, tss in mem.tracked_people.items():
            lines.append(f"- **{p}**: seen {len(tss)} times")

    report = "\n".join(lines)
    out = settings.reports_dir / f"{video_id}_report.md"
    out.write_text(report)
    return report


@mcp.tool()
def generate_json_report(video_id: str) -> str:
    """Generate a JSON report and return the file path."""
    meta = store.get_metadata(video_id)
    analyses = store.get_analyses(video_id)
    events = store.get_events(video_id)
    mem = store.get_memory(video_id)

    data = {
        "video_id": video_id,
        "metadata": meta.model_dump() if meta else {},
        "scenes": [a.model_dump() for a in analyses],
        "timeline": [e.model_dump() for e in events],
        "memory": mem.model_dump(),
        "generated_at": time.time(),
    }
    out = settings.reports_dir / f"{video_id}_report.json"
    out.write_text(json.dumps(data, indent=2, default=str))
    return str(out)


@mcp.tool()
def generate_html_report(video_id: str) -> str:
    """Generate an HTML report and return the file path."""
    md = generate_markdown_report(video_id)
    try:
        import markdown as md_lib
        body = md_lib.markdown(md, extensions=["tables", "fenced_code"])
    except ImportError:
        body = f"<pre>{md}</pre>"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Video Analysis Report</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; }}
  h1,h2,h3 {{ color: #1a1a2e; }}
  code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
  pre {{ background: #f4f4f4; padding: 1rem; border-radius: 6px; overflow-x: auto; }}
</style>
</head>
<body>{body}</body>
</html>"""
    out = settings.reports_dir / f"{video_id}_report.html"
    out.write_text(html)
    return str(out)


@mcp.tool()
def generate_pdf_report(video_id: str) -> str:
    """Generate a PDF report and return the file path."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    out = settings.reports_dir / f"{video_id}_report.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    meta = store.get_metadata(video_id)
    analyses = store.get_analyses(video_id)
    events = store.get_events(video_id)

    story.append(Paragraph("Video Analysis Report", styles["Title"]))
    if meta:
        story.append(Paragraph(f"File: {meta.filename} | Duration: {_fmt_ts(meta.duration)}", styles["Normal"]))
        story.append(Spacer(1, 12))

    story.append(Paragraph("Timeline", styles["Heading2"]))
    for e in events:
        story.append(Paragraph(f"<b>{_fmt_ts(e.timestamp)}</b> — {e.description}", styles["Normal"]))

    story.append(Spacer(1, 12))
    story.append(Paragraph("Scene Descriptions", styles["Heading2"]))
    for a in analyses:
        story.append(Paragraph(f"<b>{_fmt_ts(a.timestamp)}</b>: {a.description}", styles["Normal"]))
        story.append(Spacer(1, 6))

    doc.build(story)
    return str(out)


@mcp.tool()
def generate_csv_report(video_id: str) -> str:
    """Generate a CSV of all scene analyses and return the file path."""
    analyses = store.get_analyses(video_id)
    out = settings.reports_dir / f"{video_id}_scenes.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "timestamp", "frame_number", "description",
            "objects", "people", "activities", "environment", "lighting",
            "text_detected", "confidence",
        ])
        writer.writeheader()
        for a in analyses:
            writer.writerow({
                "timestamp": a.timestamp,
                "frame_number": a.frame_number,
                "description": a.description,
                "objects": "|".join(a.objects),
                "people": "|".join(a.people),
                "activities": "|".join(a.activities),
                "environment": a.environment,
                "lighting": a.lighting,
                "text_detected": "|".join(a.text_detected),
                "confidence": a.confidence,
            })
    return str(out)


if __name__ == "__main__":
    mcp.run(transport="stdio")
