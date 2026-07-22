import streamlit as st
from pathlib import Path


def render():
    st.title("📋 Logs")

    log_file = Path("app.log")
    if log_file.exists():
        content = log_file.read_text()
        lines = content.strip().split("\n")
        st.caption(f"{len(lines)} log entries")

        level_filter = st.multiselect(
            "Filter by level",
            ["INFO", "WARNING", "ERROR", "DEBUG"],
            default=["INFO", "WARNING", "ERROR"],
        )

        filtered = [l for l in lines if any(lvl in l for lvl in level_filter)]
        st.text_area("Log Output", "\n".join(filtered[-200:]), height=500)

        if st.button("🗑️ Clear Logs"):
            log_file.write_text("")
            st.rerun()
    else:
        st.info("No log file found. Logs appear here once the backend is running.")

    st.markdown("---")
    st.subheader("Cache & Storage")
    for d in ["uploads", "frames", "cache", "reports"]:
        p = Path(d)
        if p.exists():
            files = list(p.rglob("*"))
            size = sum(f.stat().st_size for f in files if f.is_file())
            st.markdown(f"- **{d}/**: {len(files)} files, {size / 1024 / 1024:.1f} MB")
        else:
            st.markdown(f"- **{d}/**: not found")
