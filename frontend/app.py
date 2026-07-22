"""Streamlit frontend — Video Scene Understanding Agent."""
import streamlit as st

st.set_page_config(
    page_title="Video Scene Understanding Agent",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "💬 Chat": "chat",
    "⏱️ Timeline": "timeline",
    "🔍 Scene Explorer": "scenes",
    "📊 Reports": "reports",
    "🏠 Home": "home",
    "⚙️ Settings": "settings",
    "📋 Logs": "logs",
}

with st.sidebar:
    st.title("🎬 Video Agent")
    st.markdown("---")
    page = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")

    # Show active video in sidebar
    video_id = st.session_state.get("current_video_id")
    meta = st.session_state.get("current_meta")
    if video_id and meta:
        st.markdown("---")
        st.caption("Active video")
        st.markdown(f"**{meta.get('filename', '')[:24]}**")
        mins, secs = divmod(int(meta.get("duration", 0)), 60)
        st.caption(f"{mins:02d}:{secs:02d} · {st.session_state.get('scene_count', 0)} frames analyzed")

    st.markdown("---")
    st.caption("Powered by Qwen2.5-VL 3B + Ollama")

page_key = PAGES[page]

if page_key == "chat":
    from frontend.pages import chat; chat.render()
elif page_key == "timeline":
    from frontend.pages import timeline; timeline.render()
elif page_key == "scenes":
    from frontend.pages import scenes; scenes.render()
elif page_key == "reports":
    from frontend.pages import reports; reports.render()
elif page_key == "home":
    from frontend.pages import home; home.render()
elif page_key == "settings":
    from frontend.pages import settings_page; settings_page.render()
elif page_key == "logs":
    from frontend.pages import logs; logs.render()
