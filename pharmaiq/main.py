"""Main entrypoint for PharmaIQ.

Provides a tiny CLI to run the FastAPI MCP server or run a simulation.
"""
import argparse
import os
from pathlib import Path

from pharmaiq.mcp_servers.server import create_app, run_server
from pharmaiq.data_simulation.simulate import generate_synthetic_data

# Orchestration imports
from typing import Optional
from pharmaiq.graphs.langgraph_workflow import run_workflow
from pharmaiq.human_approval import request_human_approval
from pharmaiq.execution.executor_mcp import execute_plan
from pharmaiq.config.llm_config import get_llm
import os


class _DummyLLM:
    """Simple deterministic stub LLM for local testing when Gemini/LLM is unavailable."""

    def __call__(self, prompt: str):
        p = prompt.lower()
        # Provide conservative, structured JSON outputs expected by agents
        if "disease alert" in p or "assess the following disease alert" in p:
            return '{"assessment":"dengue outbreak likely","likelihood":85,"recommendation":["Reorder Dengue_Kit","Increase pharmacist shift"]}'
        if "analyze these sales events" in p or "sales events" in p:
            return '{"spikes":[{"sku":"Paracetamol","sold":140},{"sku":"Dengue_Kit","sold":60}]}'
        if "forecast % demand" in p or "forecast" in p:
            return '{"forecast_pct": {"Paracetamol": 140, "Dengue_Kit": 220}, "rationale": "signal-driven"}'
        if "summarize the following analysis" in p or "summarize" in p:
            return '{"headline":"Dengue outbreak likely","bullets":["Paracetamol +140%","Dengue_Kit +220%"], "forecast": {"Paracetamol":140, "Dengue_Kit":220}}'
        return '{"text":"noop"}'


def main():
    parser = argparse.ArgumentParser(prog="pharmaiq")
    parser.add_argument("--run-server", action="store_true", help="Run the FastAPI MCP server")
    parser.add_argument("--simulate", type=int, nargs="?", const=5, help="Run data simulation (n samples)")
    parser.add_argument("--run-pipeline", type=int, nargs="?", const=5, help="Run the end-to-end pipeline for N simulated events")
    parser.add_argument("--auto-approve", choices=["yes", "no"], help="If provided, auto-respond to human approval prompts with yes/no (for testing)")
    args = parser.parse_args()

    if args.run_server:
        run_server()
        return

    if args.simulate is not None:
        n = args.simulate
        data = generate_synthetic_data(n)
        print(f"Generated {len(data)} synthetic records. Example:\n", data[:1])
        return

    if args.run_pipeline is not None:
        n = args.run_pipeline
        auto = args.auto_approve

        # Choose LLM: try real LLM, otherwise fall back to dummy
        llm = None
        try:
            # only create real LLM if API key present
            if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
                llm = get_llm()
        except Exception:
            llm = None
        if llm is None:
            llm = _DummyLLM()

        # Generate events and run pipeline sequentially
        events = generate_synthetic_data(n)
        for ev in events:
            print("\n--- Processing event:\n", ev)
            # Run LangGraph-style workflow
            out = run_workflow(ev, recent_sales=None, recent_events=None, llm=llm)
            plan = out.get("plan", {})
            decision = out.get("decision", {})

            # If critique requests human approval, prompt or auto-respond
            if decision.get("human_approval_required"):
                decision = request_human_approval(plan, decision, auto_response=auto)

            # If final decision approved, execute actions
            if decision.get("approved"):
                report = execute_plan(plan, store_id=ev.get("store_id"))
                print("Execution report:\n", report)
            else:
                print("Plan not approved; skipping execution. Decision:\n", decision)

        return

    parser.print_help()


if __name__ == "__main__":
    main()
