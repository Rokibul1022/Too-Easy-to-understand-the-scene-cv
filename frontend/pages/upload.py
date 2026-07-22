import streamlit as st
from frontend.api_client import list_videos, process_video, upload_video


def render():
    st.title("📤 Upload Video")

    uploaded = st.file_uploader(
        "Choose a video file",
        type=["mp4", "mov", "avi", "mkv"],
        help="Supported: MP4, MOV, AVI, MKV",
    )

    if uploaded:
        st.video(uploaded)
        col1, col2 = st.columns(2)
        with col1:
            fps = st.selectbox("Extraction FPS", [0.5, 1.0, 2.0, 5.0], index=1)
        with col2:
            strategy = st.selectbox(
                "Strategy",
                ["fixed_fps", "every_n_seconds", "every_n_frames"],
            )

        if st.button("⬆️ Upload & Process", type="primary"):
            with st.spinner("Uploading..."):
                try:
                    meta = upload_video(uploaded.getvalue(), uploaded.name)
                    st.session_state["current_video_id"] = meta["video_id"]
                    st.success(f"✅ Uploaded: `{meta['filename']}` ({meta['duration']:.1f}s)")
                    st.json(meta)
                except Exception as e:
                    st.error(f"Upload failed: {e}")
                    return

            with st.spinner("Processing frames (this may take a while)..."):
                try:
                    result = process_video(meta["video_id"], fps=fps, strategy=strategy)
                    st.success(f"✅ Processing started for video `{meta['video_id']}`")
                    st.info("Switch to **Timeline** or **Chat** once processing completes.")
                except Exception as e:
                    st.error(f"Processing failed: {e}")

    st.markdown("---")
    st.subheader("Loaded Videos")
    try:
        videos = list_videos()
        if not videos:
            st.info("No videos loaded yet.")
        for v in videos:
            with st.expander(f"🎬 {v['filename']} ({v['duration']:.1f}s)"):
                st.json(v)
                if st.button("Select", key=f"sel_{v['video_id']}"):
                    st.session_state["current_video_id"] = v["video_id"]
                    st.success(f"Selected: {v['video_id']}")
    except Exception as e:
        st.warning(f"Could not load video list: {e}")
