"""LangGraph-style workflow orchestrating PULSE -> SOMA -> Planner -> Critique.

This module provides a single `run_workflow` function which accepts an incoming
event (dict), optional recent sales/events, and returns a structured result that
includes updated shared state, agent insights, a plan, and the critique decision
indicating whether human approval is required.

The implementation intentionally avoids importing any external LangGraph
package so it remains runnable as a lightweight orchestration helper.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pharmaiq.agents.pulse_agent import PULSEAgent
from pharmaiq.agents.soma_agent import SOMAAgent
from pharmaiq.agents.planner_agent import PlannerAgent
from pharmaiq.agents.critique_agent import CritiqueAgent
from pharmaiq.models.state import PharmaIQState


def _build_state_from_event(event: Dict[str, Any]) -> PharmaIQState:
    """Construct a PharmaIQState from an incoming event dict.

    Falls back to minimal fields when needed.
    """
    try:
        state = PharmaIQState.parse_obj(event)
    except Exception:
        # best-effort minimal wrapper
        state = PharmaIQState(event_type=event.get("event_type", "unknown"), store_id=event.get("store_id", "unknown"))
        # copy known substructures if present
        if "disease_alert" in event:
            state.disease_alert = event.get("disease_alert")
        if "inventory_status" in event:
            state.inventory_status = event.get("inventory_status")
    return state


def run_workflow(
    event: Dict[str, Any],
    recent_sales: Optional[List[Dict[str, Any]]] = None,
    recent_events: Optional[List[Dict[str, Any]]] = None,
    validation_results: Optional[Any] = None,
    llm: Optional[Any] = None,
) -> Dict[str, Any]:
    """Run the orchestration pipeline for a single event.

    Steps:
    - build/update shared state
    - run PULSE (epidemic intelligence)
    - run SOMA (store ops)
    - run Planner to produce an action plan
    - run Critique to validate plan and determine human approval

    Returns a dict containing state, insights, plan, validation_results, and decision.
    """
    recent_sales = recent_sales or []
    recent_events = recent_events or []

    # Build shared canonical state
    state = _build_state_from_event(event)

    # Instantiate agents (accept injected llm for testing)
    pulse = PULSEAgent(llm=llm)
    soma = SOMAAgent(llm=llm)
    planner = PlannerAgent(llm=llm)
    critique = CritiqueAgent()

    # 1) PULSE analysis
    pulse_insights = pulse.produce_structured_insights(state, recent_sales=recent_sales)

    # 2) SOMA analysis
    soma_insights = soma.analyze_store_operations(state, recent_events=recent_events)

    # 3) Planner -> produce action plan
    plan = planner.plan_actions(pulse_insights, soma_insights)

    # 4) Critique -> validation and approval decision
    # If validation_results not provided, attempt lightweight automatic checks
    if validation_results is None:
        # Basic auto-validation heuristic
        validation_results = {}
        # example checks
        # - cold chain breaches present?
        if isinstance(soma_insights, dict):
            cold = soma_insights.get("cold_chain_issues") or soma_insights.get("breaches") or (soma_insights.get("summary") or {}).get("cold_chain_issues")
            if cold:
                validation_results["cold_chain_ok"] = False
            else:
                validation_results["cold_chain_ok"] = True

        # - reorder sizes (flag very large % increases)
        try:
            for a in plan.get("actions", []):
                if a.get("type") == "reorder":
                    d = a.get("details", {})
                    pct = d.get("qty_pct_increase") or d.get("qty_pct") or d.get("qty_pct_increase")
                    if pct and isinstance(pct, (int, float)) and pct > 500:
                        validation_results["reorder_exceeds_threshold"] = True
        except Exception:
            pass

    decision = critique.evaluate(plan, validation_results)

    # Optionally update state with plan / approval flags
    try:
        state.action_plan = plan
        state.approval_required = decision.get("human_approval_required", False)
    except Exception:
        # skip if pydantic assignment issues occur
        pass

    return {
        "state": state.dict() if hasattr(state, "dict") else state,
        "pulse_insights": pulse_insights,
        "soma_insights": soma_insights,
        "plan": plan,
        "validation_results": validation_results,
        "decision": decision,
    }


if __name__ == "__main__":
    # Quick demo run using a sample DISEASE_ALERT
    sample_event = {
        "event_type": "DISEASE_ALERT",
        "store_id": "STORE_07",
        "disease_alert": {"signal": 7.5, "severity": "medium", "disease": "Dengue", "region": "East Delhi"},
        "inventory_status": {"sku_levels": {"Paracetamol": 120, "Dengue_Kit": 20}},
    }

    out = run_workflow(sample_event, recent_sales=[{"event_type":"sale","sku":"Paracetamol","quantity":140},{"event_type":"sale","sku":"Dengue_Kit","quantity":60}], recent_events=[{"event_type":"temperature","store_id":"STORE_07","temperature":9.0,"timestamp":"2026-03-12T08:00:00Z"}])
    import json

    print(json.dumps(out, indent=2))
