import streamlit as st
from frontend.api_client import generate_report


def render():
    st.title("📊 Reports")

    video_id = st.session_state.get("current_video_id")
    if not video_id:
        st.warning("No video selected. Go to **Upload Video** first.")
        return

    st.caption(f"Video ID: `{video_id}`")

    fmt = st.selectbox(
        "Report Format",
        ["markdown", "json", "html", "pdf", "csv"],
        format_func=lambda x: {
            "markdown": "📝 Markdown",
            "json": "🔧 JSON",
            "html": "🌐 HTML",
            "pdf": "📄 PDF",
            "csv": "📊 CSV",
        }[x],
    )

    if st.button("📥 Generate Report", type="primary"):
        with st.spinner("Generating report..."):
            try:
                result = generate_report(video_id, fmt)
            except Exception as e:
                st.error(f"Report generation failed: {e}")
                return

        if fmt == "markdown":
            content = result.get("content", "")
            st.markdown(content)
            st.download_button("⬇️ Download .md", content, f"{video_id}_report.md", "text/markdown")

        elif fmt == "json":
            st.download_button("⬇️ Download JSON", result, f"{video_id}_report.json", "application/json")
            st.success("JSON report ready for download.")

        elif fmt == "html":
            st.download_button("⬇️ Download HTML", result, f"{video_id}_report.html", "text/html")
            st.components.v1.html(result.decode(), height=600, scrolling=True)

        elif fmt == "pdf":
            st.download_button("⬇️ Download PDF", result, f"{video_id}_report.pdf", "application/pdf")
            st.success("PDF report ready for download.")

        elif fmt == "csv":
            st.download_button("⬇️ Download CSV", result, f"{video_id}_scenes.csv", "text/csv")
            st.success("CSV report ready for download.")
