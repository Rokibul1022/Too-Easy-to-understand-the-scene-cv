import streamlit as st
from pathlib import Path
from frontend.api_client import get_scenes


def _fmt(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def render():
    st.title("🔍 Scene Explorer")

    video_id = st.session_state.get("current_video_id")
    if not video_id:
        st.warning("No video selected. Go to **Upload Video** first.")
        return

    st.caption(f"Video ID: `{video_id}`")

    try:
        scenes = get_scenes(video_id)
    except Exception as e:
        st.error(f"Failed to load scenes: {e}")
        return

    if not scenes:
        st.info("No scenes analyzed yet. Process the video first.")
        return

    st.markdown(f"**{len(scenes)} frames analyzed**")

    # Search
    search = st.text_input("🔎 Search scenes", placeholder="e.g. person, laptop, outdoor")

    if search:
        q = search.lower()
        scenes = [
            s for s in scenes
            if q in s["description"].lower()
            or any(q in o.lower() for o in s.get("objects", []))
            or any(q in a.lower() for a in s.get("activities", []))
        ]
        st.caption(f"{len(scenes)} matching scenes")

    # Grid view
    cols_per_row = 2
    for i in range(0, len(scenes), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, scene in enumerate(scenes[i:i + cols_per_row]):
            with cols[j]:
                # Show thumbnail if available
                img_path = Path(scene.get("image_path", "")) if scene.get("image_path") else None
                # image_path is on FrameData, not SceneAnalysis — try frame path
                frame_path = Path("frames") / video_id / f"frame_{scene['frame_number']:06d}.jpg"
                if frame_path.exists():
                    st.image(str(frame_path), caption=_fmt(scene["timestamp"]), use_container_width=True)
                else:
                    st.markdown(f"**{_fmt(scene['timestamp'])}**")

                with st.expander("Details"):
                    st.markdown(f"**Description:** {scene['description']}")
                    if scene.get("objects"):
                        st.markdown(f"**Objects:** {', '.join(scene['objects'])}")
                    if scene.get("people"):
                        st.markdown(f"**People:** {', '.join(scene['people'])}")
                    if scene.get("activities"):
                        st.markdown(f"**Activities:** {', '.join(scene['activities'])}")
                    if scene.get("text_detected"):
                        st.markdown(f"**Text:** {', '.join(scene['text_detected'])}")
                    if scene.get("environment"):
                        st.markdown(f"**Environment:** {scene['environment']}")
                    if scene.get("lighting"):
                        st.markdown(f"**Lighting:** {scene['lighting']}")
