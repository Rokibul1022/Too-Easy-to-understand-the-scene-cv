"""LangGraph agent nodes — each node is a pure function on AgentState."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from config import get_settings
from models import AgentState
from backend.utils.store import get_store
from backend.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()
store = get_store()


# ── Node: retrieve relevant frames ─────────────────────────────────────────

def retrieve_node(state: AgentState) -> AgentState:
    """Retrieve scene analyses relevant to the question."""
    question = state.question.lower()
    analyses = store.get_analyses(state.video_id)

    # Keyword-based relevance scoring
    def score(a):
        text = f"{a.description} {' '.join(a.objects)} {' '.join(a.activities)}".lower()
        return sum(1 for word in question.split() if len(word) > 3 and word in text)

    ranked = sorted(analyses, key=score, reverse=True)
    state.retrieved_frames = ranked[:10]  # top 10 most relevant

    # Also get timeline events
    state.timeline_events = store.get_events(state.video_id)
    state.memory = store.get_memory(state.video_id)
    state.reasoning_steps.append(f"Retrieved {len(state.retrieved_frames)} relevant frames")
    return state


# ── Node: reason with Ollama (text-only) ───────────────────────────────────

async def reason_node(state: AgentState) -> AgentState:
    """Send context + question to Ollama for reasoning."""
    if not state.retrieved_frames and not state.timeline_events:
        state.answer = "No video data found. Please process the video first."
        return state

    # Build context
    timeline_text = "\n".join(
        f"- {int(e.timestamp//60):02d}:{int(e.timestamp%60):02d} {e.description}"
        for e in state.timeline_events[:30]
    )

    scenes_text = "\n".join(
        f"[{int(a.timestamp//60):02d}:{int(a.timestamp%60):02d}] {a.description}"
        + (f" Objects: {', '.join(a.objects[:5])}" if a.objects else "")
        for a in state.retrieved_frames[:8]
    )

    mem = state.memory
    objects_summary = ", ".join(list(mem.tracked_objects.keys())[:15]) if mem else ""
    people_summary = ", ".join(list(mem.tracked_people.keys())[:10]) if mem else ""

    prompt = f"""You are a video analysis assistant. Answer the question based on the video data below.

## Timeline
{timeline_text or "No timeline available."}

## Relevant Scenes
{scenes_text or "No scene data available."}

## Tracked Objects
{objects_summary or "None"}

## People
{people_summary or "None"}

## Question
{state.question}

Provide a clear, accurate answer based only on the video data above. Include timestamps where relevant."""

    try:
        async with httpx.AsyncClient(timeout=settings.ollama_timeout) as client:
            resp = await client.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 1024},
                },
            )
            resp.raise_for_status()
            state.answer = resp.json().get("response", "").strip()
    except Exception as e:
        logger.error("Reasoning failed", error=str(e))
        state.answer = f"Reasoning error: {e}"

    state.reasoning_steps.append("Generated answer via Ollama")
    return state


# ── Node: format answer ────────────────────────────────────────────────────

def format_node(state: AgentState) -> AgentState:
    """Post-process and clean the answer."""
    if state.answer and not state.error:
        state.answer = state.answer.strip()
    return state
