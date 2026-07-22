import streamlit as st


def render():
    st.title("⚙️ Settings")

    st.subheader("Backend Connection")
    api_base = st.text_input(
        "API Base URL",
        value=st.session_state.get("api_base", "http://localhost:8000"),
    )
    if st.button("Save"):
        st.session_state["api_base"] = api_base
        st.success("Saved!")

    st.markdown("---")
    st.subheader("Video Processing Defaults")
    st.markdown("""
    | Setting | Default | Description |
    |---------|---------|-------------|
    | FPS | 1.0 | Frames extracted per second |
    | Max Width | 1280 | Max frame width (px) |
    | Max Height | 720 | Max frame height (px) |
    | Batch Size | 4 | Frames per inference batch |
    | JPEG Quality | 85 | Frame compression quality |
    """)

    st.markdown("---")
    st.subheader("Model")
    st.code("qwen2.5vl:3b via Ollama (local)")
    st.markdown("""
    To change the model, edit `.env`:
    ```
    OLLAMA_MODEL=qwen2.5vl:3b
    ```
    Then restart the backend.
    """)

    st.markdown("---")
    st.subheader("Future Expansion")
    st.markdown("""
    The architecture supports adding:
    - 🎯 YOLO object detection
    - 🎭 SAM2 segmentation
    - 📏 Depth estimation
    - 🔊 Audio transcription (Whisper)
    - 📹 Live webcam streaming
    - 🤖 Multi-camera support
    """)
