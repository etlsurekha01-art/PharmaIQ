"""Planner agent that converts insights from PULSE and SOMA into operational actions.

Outputs structured JSON with recommended actions, priorities, and metadata.

Example output:
{
  "actions": [
    {"type": "reorder", "item": "dengue kits", "priority": "high", "approval_required": false},
    {"type": "adjust_shift", "store_id": "STORE_3", "delta_hours": 4, "priority": "medium", "approval_required": true},
    {"type": "alert", "channel": "ops", "message": "Cold chain breach at STORE_7", "priority": "high"}
  ]
}
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from pharmaiq.config.llm_config import get_llm


class PlannerAgent:
    """Planner that turns analytic insights into operational actions."""

    def __init__(self, llm: Optional[Any] = None, name: str = "PLANNER"):
        self.name = name
        self.llm = llm or get_llm()

    def _call_llm(self, prompt: str) -> str:
        try:
            out = self.llm(prompt)
            if isinstance(out, str):
                return out
            if hasattr(out, "content"):
                return out.content
            return str(out)
        except Exception:
            # try generate
            try:
                res = self.llm.generate([prompt])
                gens = getattr(res, "generations", None)
                if gens:
                    return gens[0][0].text
                if isinstance(res, dict) and "text" in res:
                    return res["text"]
                return str(res)
            except Exception:
                pass
        # last-ditch
        if hasattr(self.llm, "predict"):
            return self.llm.predict(prompt)
        raise RuntimeError("LLM call failed")

    @staticmethod
    def _try_parse_json(text: str) -> Optional[Dict[str, Any]]:
        try:
            start = text.find("{")
            if start == -1:
                return None
            return json.loads(text[start:])
        except Exception:
            return None

    def plan_actions(self, pulse_insights: Dict[str, Any], soma_insights: Dict[str, Any]) -> Dict[str, Any]:
        """Generate an action plan from PULSE and SOMA insights.

        Returns a dict with key `actions` which is a list of action dicts.
        """
        # Try asking the LLM for a JSON action plan
        prompt = (
            "You are PLANNER. Convert the following PULSE and SOMA insights into a concise operational action plan. "
            "Return strictly valid JSON with a single key 'actions' containing a list of action objects. "
            "Action object fields should include at least: type, priority, approval_required, and details.\n"
            + json.dumps({"pulse": pulse_insights, "soma": soma_insights}, indent=2)
        )
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed and "actions" in parsed:
                return parsed
        except Exception:
            pass

        # Fallback deterministic planner using simple rules
        actions: List[Dict[str, Any]] = []

        # SOMA: cold chain breaches
        cold = soma_insights.get("cold_chain_issues") or soma_insights.get("breaches") or soma_insights.get("summary", {}).get("cold_chain_issues")
        if cold:
            # If LLM provided structured breaches
            breaches = []
            if isinstance(cold, dict) and "breaches" in cold:
                breaches = cold.get("breaches", [])
            elif isinstance(cold, list):
                breaches = cold
            for b in breaches:
                actions.append({
                    "type": "alert",
                    "priority": "high",
                    "approval_required": False,
                    "details": {
                        "message": f"Cold chain breach at {b.get('store_id')}: {b.get('temperature')}C",
                        "store_id": b.get("store_id"),
                    },
                })
                actions.append({
                    "type": "quarantine_stock",
                    "priority": "high",
                    "approval_required": True,
                    "details": {"store_id": b.get("store_id"), "reason": "temperature breach"},
                })

        # SOMA: near expiry
        near = soma_insights.get("near_expiry") or soma_insights.get("summary", {}).get("near_expiry")
        if near:
            items = near if isinstance(near, list) else near.get("near_expiry", []) if isinstance(near, dict) else []
            for item in items:
                actions.append({
                    "type": "transfer_stock",
                    "priority": "medium",
                    "approval_required": False,
                    "details": {"sku": item.get("sku"), "quantity": item.get("quantity"), "days_to_expiry": item.get("days_to_expiry")},
                })

        # PULSE: forecast
        forecast = pulse_insights.get("forecast") or pulse_insights.get("forecast_pct") or pulse_insights.get("forecast_pct")
        if forecast:
            # forecast may be dict sku->pct or nested
            fc = {}
            if isinstance(forecast, dict) and "forecast_pct" in forecast:
                fc = forecast.get("forecast_pct", {})
            elif isinstance(forecast, dict):
                fc = forecast
            elif isinstance(forecast, list):
                # not expected
                fc = {}
            for sku, pct in fc.items():
                # if pct positive and large, reorder
                try:
                    val = float(pct)
                except Exception:
                    continue
                if val > 50:
                    actions.append({
                        "type": "reorder",
                        "priority": "high",
                        "approval_required": False,
                        "details": {"sku": sku, "qty_pct_increase": val},
                    })
                elif val > 20:
                    actions.append({
                        "type": "reorder",
                        "priority": "medium",
                        "approval_required": False,
                        "details": {"sku": sku, "qty_pct_increase": val},
                    })

        # PULSE: sales spikes
        sales = pulse_insights.get("spikes") or pulse_insights.get("sales_analysis")
        if sales and isinstance(sales, list):
            for s in sales[:5]:
                actions.append({
                    "type": "monitor_sales",
                    "priority": "medium",
                    "approval_required": False,
                    "details": {"sku": s.get("sku"), "sold": s.get("sold")},
                })

        # If no actions were generated, add a default monitoring action
        if not actions:
            actions.append({"type": "monitor", "priority": "low", "approval_required": False, "details": {}})

        return {"actions": actions}


if __name__ == "__main__":
    # tiny demo
    pulse = {
        "headline": "Dengue outbreak likely in Store Cluster 3",
        "forecast": {"Paracetamol": 140, "Dengue_Kit": 220},
    }
    soma = {
        "summary": {
            "cold_chain_issues": {"breaches": [{"store_id": "STORE_3", "temperature": 12.5, "timestamp": "2026-03-12T00:00:00Z"}]},
            "near_expiry": [{"sku": "DRUG_010", "days_to_expiry": 5, "quantity": 20}],
        }
    }
    planner = PlannerAgent()
    plan = planner.plan_actions(pulse, soma)
    print(json.dumps(plan, indent=2))
