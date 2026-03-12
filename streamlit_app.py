"""PharmaIQ Streamlit dashboard.

Features:
- Trigger a single simulated event through the pipeline (auto-approve option)
- View recent entries from `operations/execution_log.ndjson`
- Quick agent insights demo using the LangGraph-style workflow with a DummyLLM

Run with the project's venv active:
    streamlit run streamlit_app.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st

from pharmaiq.graphs.langgraph_workflow import run_workflow


EXEC_LOG = Path.cwd() / "operations" / "execution_log.ndjson"


def tail_ndjson(path: Path, n: int = 20) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        lines = f.read().strip().splitlines()
    # take last n non-empty
    lines = [l for l in lines if l.strip()]
    tail = lines[-n:]
    out = []
    for ln in tail:
        try:
            out.append(json.loads(ln))
        except Exception:
            out.append({"raw": ln})
    return out


class _DummyLLM:
    def __call__(self, prompt: str):
        p = prompt.lower()
        if "disease alert" in p or "assess the following disease alert" in p:
            return '{"assessment":"dengue outbreak likely","likelihood":85,"recommendation":["Reorder Dengue_Kit","Increase pharmacist shift"]}'
        if "analyze these sales events" in p or "sales events" in p:
            return '{"spikes":[{"sku":"Paracetamol","sold":140},{"sku":"Dengue_Kit","sold":60}]}'
        if "forecast" in p:
            return '{"forecast_pct": {"Paracetamol": 140, "Dengue_Kit": 220}, "rationale": "signal-driven"}'
        if "summarize" in p:
            return '{"headline":"Dengue outbreak likely","bullets":["Paracetamol +140%","Dengue_Kit +220%"], "forecast": {"Paracetamol":140, "Dengue_Kit":220}}'
        return '{"text":"noop"}'


def run_pipeline_once(auto_approve: bool = True) -> Dict[str, Any]:
    """Run the project pipeline for a single event via the project's CLI.

    Uses the same Python interpreter that's running Streamlit (sys.executable)
    so the virtualenv is respected.
    """
    cmd = [sys.executable, "-m", "pharmaiq.main", "--run-pipeline", "1"]
    if auto_approve:
        cmd += ["--auto-approve", "yes"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except Exception as e:
        return {"error": str(e)}


def main():
    st.set_page_config(page_title="PharmaIQ Dashboard", layout="wide")
    st.title("PharmaIQ — Demo Dashboard")

    with st.sidebar:
        st.header("Controls")
        auto = st.checkbox("Auto-approve human steps", value=True)
        run_btn = st.button("Run 1 simulated event")
        st.markdown("---")
        st.markdown("View last entries from execution log or trigger pipeline runs.")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Execution Log (tail)")
        count = st.number_input("Lines to show", min_value=1, max_value=200, value=20)
        if EXEC_LOG.exists():
            entries = tail_ndjson(EXEC_LOG, n=int(count))
            for e in entries[::-1]:
                st.json(e)
        else:
            st.info("No execution log found yet. Run the pipeline to generate entries.")

    with col2:
        st.subheader("Agent Insights Demo")
        store = st.text_input("Store ID", value="STORE_07")
        disease = st.text_input("Disease", value="Dengue")
        if st.button("Run insights demo"):
            sample_event = {
                "event_type": "DISEASE_ALERT",
                "store_id": store,
                "disease_alert": {"signal": 7.5, "severity": "medium", "disease": disease, "region": "East Delhi"},
                "inventory_status": {"sku_levels": {"Paracetamol": 120, "Dengue_Kit": 20}},
            }
            out = run_workflow(sample_event, recent_sales=None, recent_events=None, llm=_DummyLLM())
            st.json(out)

    if run_btn:
        with st.spinner("Running pipeline for 1 event..."):
            res = run_pipeline_once(auto_approve=auto)
        st.subheader("Pipeline run output")
        if "error" in res:
            st.error(res["error"])
        else:
            st.text("STDOUT:\n" + (res.get("stdout") or ""))
            if res.get("stderr"):
                st.text_area("STDERR", res.get("stderr"))


if __name__ == "__main__":
    main()
