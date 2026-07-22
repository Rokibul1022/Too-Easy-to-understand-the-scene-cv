import streamlit as st
from frontend.api_client import get_timeline, get_memory


def _fmt(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def render():
    st.title("⏱️ Timeline")

    video_id = st.session_state.get("current_video_id")
    if not video_id:
        st.warning("No video selected. Go to **Upload Video** first.")
        return

    st.caption(f"Video ID: `{video_id}`")

    try:
        events = get_timeline(video_id)
        memory = get_memory(video_id)
    except Exception as e:
        st.error(f"Failed to load timeline: {e}")
        return

    if not events:
        st.info("No timeline events yet. Process the video first.")
        return

    # Filter
    event_types = list({e["event_type"] for e in events})
    selected_types = st.multiselect("Filter by event type", event_types, default=event_types)
    filtered = [e for e in events if e["event_type"] in selected_types]

    st.markdown(f"**{len(filtered)} events**")
    st.markdown("---")

    for e in filtered:
        col1, col2 = st.columns([1, 5])
        with col1:
            st.markdown(f"### `{_fmt(e['timestamp'])}`")
        with col2:
            badge = {"activity": "🏃", "object_appear": "📦", "scene_change": "🎬"}.get(e["event_type"], "•")
            st.markdown(f"{badge} **{e['description']}**")
            if e.get("objects"):
                st.caption(f"Objects: {', '.join(e['objects'][:5])}")
            if e.get("people"):
                st.caption(f"People: {', '.join(e['people'][:3])}")
        st.markdown("---")

    # Memory summary
    with st.expander("🧠 Temporal Memory"):
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Tracked Objects")
            for obj, tss in list(memory.get("tracked_objects", {}).items())[:20]:
                st.markdown(f"- **{obj}**: {len(tss)} appearances")
        with col2:
            st.subheader("People")
            for p, tss in list(memory.get("tracked_people", {}).items())[:10]:
                st.markdown(f"- **{p}**: {len(tss)} appearances")

        transitions = memory.get("scene_transitions", [])
        if transitions:
            st.subheader("Scene Transitions")
            st.markdown(", ".join(_fmt(t) for t in transitions))
