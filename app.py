"""Streamlit UI: streamlit run app.py"""
import os
import tempfile
from pathlib import Path

import streamlit as st

try:  # optional: read keys from a .env file next to this script
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).with_name(".env"))
except ImportError:
    pass

from agent import report_to_markdown, run_check

st.set_page_config(page_title="Rishta Check", page_icon="🔍")
st.title("🔍 Rishta Check")
st.caption("Biodata ke claims ko public info se verify karo, before you say yes.")

missing = [k for k in ("ANTHROPIC_API_KEY", "SERPAPI_API_KEY", "IMGBB_API_KEY") if not os.environ.get(k)]
if "ANTHROPIC_API_KEY" in missing:
    st.error("ANTHROPIC_API_KEY is not set, so the check can't run. See README > Setup.")
elif missing:
    st.warning(f"Not set: {', '.join(missing)}. Reverse image search / web search will fail, "
               "so the report will mostly be unverified.")

biodata = st.file_uploader("Biodata (image)", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
photos = st.file_uploader("Photos of the person", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
notes = st.text_area("Extra notes", placeholder="e.g. Rishtedaar keh rahe hain ki wo Bangalore mein rehta hai")
with st.expander("📱 Phone number check (optional)"):
    st.caption("Apne GPay/PhonePe mein number daal kar 'Pay' screen tak jao (paise mat bhejo), "
               "jo naam dikhe wo yahan likho. Number model ko nahi bheja jaata.")
    phone = st.text_input("Number jo unhone diya")
    upi_name = st.text_input("GPay/PhonePe par dikha naam")
    caller_id_name = st.text_input("Caller-ID app par dikha naam")
language = st.selectbox("Report language", ["Hinglish", "English", "Hindi"])


def _save(files, d, prefix):
    """Save uploads under unique names (two files called image.jpg must not overwrite each other)."""
    paths = []
    for i, f in enumerate(files, 1):
        p = Path(d) / f"{prefix}_{i}{Path(f.name).suffix.lower()}"
        p.write_bytes(f.getvalue())
        paths.append(str(p))
    return paths


can_run = bool(biodata) and "ANTHROPIC_API_KEY" not in missing
if st.button("Check profile", type="primary", disabled=not can_run):
    st.session_state.pop("report_md", None)
    with tempfile.TemporaryDirectory() as d, st.status("Checking…", expanded=True) as status:
        try:
            report = run_check(_save(biodata, d, "biodata"), _save(photos or [], d, "photo"), notes,
                               language, on_step=status.write, phone=phone, upi_name=upi_name,
                               caller_id_name=caller_id_name)
            status.update(label="Done", state="complete")
        except Exception as e:
            status.update(label="Failed", state="error")
            st.error(str(e))
            st.stop()
    # Keep the report across reruns (clicking Download reruns the script).
    st.session_state["report_md"] = report_to_markdown(report)

if md := st.session_state.get("report_md"):
    st.markdown(md)
    st.download_button("Download report", md, file_name="rishta_check_report.md")
