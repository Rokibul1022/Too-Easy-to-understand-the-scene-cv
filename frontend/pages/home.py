import streamlit as st
import httpx


def render():
    st.title("🎬 Video Scene Understanding Agent")
    st.markdown("""
    An **offline AI agent** that understands recorded videos using **Qwen2.5-VL 3B** running locally via Ollama.

    ### Capabilities
    - 🔍 Frame-by-frame scene analysis
    - 🧠 Temporal memory across frames
    - ⏱️ Automatic timeline generation
    - 💬 Natural language Q&A about the video
    - 📊 Multi-format report generation

    ### Quick Start
    1. Go to **Upload Video** and upload an MP4/MOV/AVI/MKV file
    2. Click **Process** to extract and analyze frames
    3. Use **Chat** to ask questions about the video
    4. View the **Timeline** and **Scene Explorer**
    5. Export a **Report** in your preferred format
    """)

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("System Status")
        api_base = st.session_state.get("api_base", "http://localhost:8000")
        try:
            r = httpx.get(f"{api_base}/health", timeout=3)
            data = r.json()
            st.success(f"✅ Backend online — Model: `{data.get('model', 'unknown')}`")
            if data.get("ollama") == "online":
                st.success("✅ Ollama online")
            else:
                st.error(f"❌ {data.get('ollama', 'Ollama offline')}")
        except Exception:
            st.error("❌ Backend offline — run: `python run.py`")

    with col2:
        st.subheader("Sample Questions")
        for q in [
            "What happens in this video?",
            "Create a timeline of events.",
            "How many people appear?",
            "What objects are visible?",
            "Describe the environment.",
        ]:
            st.markdown(f"- *{q}*")
