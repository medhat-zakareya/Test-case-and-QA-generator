"""Project 1: AI test-case generator.  Run:  python -m streamlit run app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

import export
import testgen
from common import llm

SAMPLES = Path(__file__).parent / "samples"

st.set_page_config(page_title="AI test-case generator", page_icon="🧪", layout="wide")
st.title("AI test-case generator")
st.caption("Paste requirements, get a structured test suite and the questions a QA engineer should ask the client.")

mode = llm.active_provider()
if mode == "demo":
    st.warning(
        "Demo mode: no API key found, so a rule-based generator is running. "
        "It is not an LLM. Use start_testgen.bat or set the variables in the README for real AI output."
    )
else:
    st.success(f"Connected to: {mode}")

default_req = (SAMPLES / "requirements.txt").read_text(encoding="utf-8")
req_text = st.text_area("Requirements or user stories (one per line)", value=default_req, height=260)

if st.button("Generate test cases", type="primary"):
    try:
        with st.spinner("Generating... the first run can take a while while the model loads."):
            st.session_state["tests"] = testgen.generate(req_text)
    except Exception as e:  # readable error instead of a stack trace
        st.error(f"Could not generate: {e}")

res = st.session_state.get("tests")
if res:
    cases = res["test_cases"]
    st.markdown(f"**{len(cases)} test cases** across {len({c['requirement'] for c in cases})} requirements")
    df = pd.DataFrame(
        [{**c, "steps": " | ".join(c["steps"]) if isinstance(c["steps"], list) else c["steps"]} for c in cases]
    )
    st.dataframe(df, width="stretch", hide_index=True)
    if res["ambiguities"]:
        st.markdown("#### Questions to raise with the client")
        st.dataframe(pd.DataFrame(res["ambiguities"]), width="stretch", hide_index=True)
    st.download_button(
        "Download as Excel (includes a Review column and Summary sheet)",
        export.test_suite_to_xlsx(res),
        file_name="test_suite.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    st.caption("Generated cases are drafts. A QA engineer must review them before use.")
