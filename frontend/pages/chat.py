import time
from pathlib import Path

import streamlit as st

from frontend.api_client import (
    ask_question, get_status, get_timeline,
    process_video, upload_video,
)

SUGGESTIONS = [
    "What happens in this video?",
    "Summarize the video.",
    "Create a timeline of events.",
    "How many people appear?",
    "What objects are visible?",
    "What text appears?",
    "Describe the environment.",
    "What activities are happening?",
]

CSS = """
<style>
.block-container { padding-top: 1rem !important; max-width: 820px; }

/* suggestion chips */
div[data-testid="stHorizontalBlock"] button {
    background: transparent !important;
    border: 1px solid #334155 !important;
    color: #94a3b8 !important;
    border-radius: 999px !important;
    font-size: 0.8rem !important;
}
div[data-testid="stHorizontalBlock"] button:hover {
    border-color: #3b82f6 !important;
    color: #60a5fa !important;
}

/* status bar */
.status-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 6px 14px;
    font-size: 0.82rem;
    color: #94a3b8;
    margin-bottom: 6px;
}
.dot-green { width:8px; height:8px; border-radius:50%; background:#22c55e; flex-shrink:0; }
.dot-amber { width:8px; height:8px; border-radius:50%; background:#f59e0b; flex-shrink:0; }

/* hide streamlit file uploader label clutter */
[data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
[data-testid="stFileUploader"] section { padding: 0.4rem 0.6rem; border-radius: 8px; }
</style>
"""


def _fmt(s: float) -> str:
    m, sec = divmod(int(s), 60)
    return f"{m:02d}:{sec:02d}"


def _poll_status():
    """Check processing status, auto-rerun while busy."""
    video_id = st.session_state.get("current_video_id")
    if not video_id:
        return
    try:
        status = get_status(video_id)
    except Exception:
        return

    done = status.get("done", 0)
    total = status.get("total", 0)
    state = status.get("status", "idle")

    if done:
        st.session_state["scene_count"] = done

    if state == "processing":
        pct = done / total if total else 0
        st.markdown(
            f'<div class="status-bar"><div class="dot-amber"></div>'
            f'Analyzing… {done}/{total} frames &nbsp; ({int(pct*100)}%)</div>',
            unsafe_allow_html=True,
        )
        st.progress(pct)
        time.sleep(3)
        st.rerun()
    elif state == "done" or done:
        meta = st.session_state.get("current_meta") or {}
        name = meta.get("filename", "")[:32]
        dur = _fmt(meta.get("duration", 0))
        st.markdown(
            f'<div class="status-bar"><div class="dot-green"></div>'
            f'<b>{name}</b> &nbsp;·&nbsp; {dur} &nbsp;·&nbsp; {done} frames ready</div>',
            unsafe_allow_html=True,
        )


def render():
    st.markdown(CSS, unsafe_allow_html=True)

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    video_id = st.session_state.get("current_video_id")

    # ── Header ────────────────────────────────────────────────────────────────
    c1, c2 = st.columns([8, 1])
    c1.markdown("## 💬 Video Chat")
    if st.session_state.chat_history:
        if c2.button("🗑️", help="Clear chat"):
            st.session_state.chat_history = []
            st.rerun()

    # ── Empty / welcome state ─────────────────────────────────────────────────
    if not video_id and not st.session_state.chat_history:
        st.markdown(
            """
            <div style="text-align:center;padding:4rem 1rem 2rem;color:#475569;">
                <div style="font-size:3.5rem">🎬</div>
                <div style="font-size:1.25rem;color:#94a3b8;margin-top:0.6rem;">
                    Upload a video to get started
                </div>
                <div style="font-size:0.85rem;margin-top:0.3rem;">
                    Click the 📎 button below to attach a video file
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Suggestion chips (video ready, no messages yet) ───────────────────────
    if video_id and not st.session_state.chat_history:
        st.markdown(
            """
            <div style="text-align:center;padding:3rem 1rem 1.5rem;color:#475569;">
                <div style="font-size:2.5rem">🤖</div>
                <div style="font-size:1.1rem;color:#94a3b8;margin-top:0.5rem;">
                    Ask me anything about the video
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        cols = st.columns(4)
        for i, q in enumerate(SUGGESTIONS):
            if cols[i % 4].button(q, key=f"chip_{i}", use_container_width=True):
                st.session_state["_pending_q"] = q
                st.rerun()
        st.markdown("<br>", unsafe_allow_html=True)

    # ── Message history ───────────────────────────────────────────────────────
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("steps"):
                with st.expander("🔍 Reasoning", expanded=False):
                    for s in msg["steps"]:
                        st.caption(f"• {s}")

    # ── Status bar (above input) ──────────────────────────────────────────────
    _poll_status()

    # ── Upload attachment area (shown when 📎 toggled) ────────────────────────
    if st.session_state.get("show_upload"):
        with st.container(border=True):
            uploaded = st.file_uploader(
                "Attach video",
                type=["mp4", "mov", "avi", "mkv"],
                label_visibility="collapsed",
                key="chat_uploader",
            )
            if uploaded:
                col_fps, col_btn = st.columns([2, 3])
                fps = col_fps.selectbox("FPS", [0.5, 1.0, 2.0, 5.0], index=1, key="up_fps",
                                        label_visibility="collapsed")
                if col_btn.button("⬆️ Upload & Analyze", type="primary", use_container_width=True):
                    with st.spinner("Uploading…"):
                        try:
                            meta = upload_video(uploaded.getvalue(), uploaded.name)
                            st.session_state["current_video_id"] = meta["video_id"]
                            st.session_state["current_meta"] = meta
                            st.session_state["scene_count"] = 0
                            st.session_state["chat_history"] = []
                            st.session_state["show_upload"] = False
                            process_video(meta["video_id"], fps=fps)
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

    # ── Bottom bar: 📎 toggle + chat input ────────────────────────────────────
    bar_left, bar_right = st.columns([1, 12])
    with bar_left:
        icon = "📎" if not st.session_state.get("show_upload") else "✕"
        if st.button(icon, help="Attach video", use_container_width=True):
            st.session_state["show_upload"] = not st.session_state.get("show_upload", False)
            st.rerun()

    with bar_right:
        pending = st.session_state.pop("_pending_q", None)
        question = st.chat_input("Ask anything about the video…") or pending

    # ── Handle question ───────────────────────────────────────────────────────
    if question:
        if not video_id:
            st.warning("Please upload a video first using the 📎 button.")
            st.stop()

        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            placeholder = st.empty()
            placeholder.markdown("▌")
            try:
                result = ask_question(video_id, question)
                answer = result.get("answer") or "No answer generated."
                steps = result.get("reasoning_steps", [])
            except Exception as e:
                answer = f"⚠️ Error: {e}"
                steps = []
            placeholder.markdown(answer)
            if steps:
                with st.expander("🔍 Reasoning", expanded=False):
                    for s in steps:
                        st.caption(f"• {s}")

        st.session_state.chat_history.append(
            {"role": "assistant", "content": answer, "steps": steps}
        )
        st.rerun()
