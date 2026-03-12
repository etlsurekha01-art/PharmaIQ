"""PULSE agent for epidemic intelligence.

Responsibilities:
- analyze disease alerts
- analyze sales spikes
- forecast drug demand
- produce structured insights

The agent uses the Gemini LLM via the `get_llm()` helper in
`pharmaiq.config.llm_config`. If LangChain LLM objects are available the
agent will call them; otherwise it falls back to simple heuristic logic.

The `run()` method accepts a PharmaIQ state (dict or Pydantic model) and
returns a structured dict of insights including reasoning and forecasts.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from pharmaiq.config.llm_config import get_llm
from pharmaiq.models.state import PharmaIQState


class PULSEAgent:
    """PULSE agent for epidemic intelligence and demand forecasting."""

    def __init__(self, llm: Optional[Any] = None, name: str = "PULSE"):
        self.name = name
        self.llm = llm or get_llm()

    def _call_llm(self, prompt: str) -> str:
        """Call the configured LLM with a prompt and return text output.

        This is intentionally defensive because different LLM objects expose
        different call signatures (LangChain LLMs, vendor SDKs, etc.).
        """
        # Try common call patterns
        try:
            # LangChain-style __call__
            out = self.llm(prompt)
            if isinstance(out, str):
                return out
            # Some LLM objects return dict-like or objects with a 'text' attr
            if hasattr(out, "content"):
                return out.content
            return str(out)
        except Exception:
            pass

        try:
            # try generate([...]) pattern
            res = self.llm.generate([prompt])
            # LLMResult -> generations -> list[list[Generation]]
            gens = getattr(res, "generations", None)
            if gens:
                return gens[0][0].text
            # Some clients return a dictionary
            if isinstance(res, dict) and "text" in res:
                return res["text"]
            return str(res)
        except Exception:
            pass

        try:
            # try predict or call-like fn
            if hasattr(self.llm, "predict"):
                return self.llm.predict(prompt)
        except Exception:
            pass

        raise RuntimeError("Unable to call underlying LLM object; check configuration")

    def analyze_disease_alert(self, state: PharmaIQState) -> Dict[str, Any]:
        """Analyze disease alert signals and return structured assessment."""
        da = state.disease_alert or {}
        prompt = (
            "You are PULSE, an epidemic intelligence analyst. "
            f"Assess the following disease alert for store {state.store_id}: {da}. "
            "Provide a short assessment and a likelihood (0-100) and suggested next actions."
        )
        try:
            text = self._call_llm(prompt)
            # ask LLM to produce JSON is better; try to parse JSON from response
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
            return {"raw_assessment": text}
        except Exception:
            # fallback heuristic
            sig = getattr(state.disease_alert, "signal", 0)
            severity = getattr(state.disease_alert, "severity", None)
            likelihood = min(100, int(sig * 12.5))
            assessment = "outbreak likely" if likelihood > 50 else "monitor"
            return {
                "assessment": assessment,
                "likelihood": likelihood,
                "severity": severity,
                "recommendation": ["Increase testing", "Notify public health team"] if likelihood > 50 else ["Monitor trends"],
            }

    def analyze_sales_spikes(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze recent sales events and identify spikes and potential causes."""
        prompt = (
            "You are PULSE, analyze these sales events and identify notable spikes, "
            "likely causes, and which SKUs are most at risk. Provide JSON with fields: spikes, causes, sku_impact.\n"
            + json.dumps(events[:50])
        )
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
            return {"raw": text}
        except Exception:
            # simple heuristic: find SKUs with sudden high quantities
            counts = {}
            for e in events:
                if e.get("event_type") == "sale":
                    sku = e.get("sku")
                    counts[sku] = counts.get(sku, 0) + e.get("quantity", 0)
            sorted_skus = sorted(counts.items(), key=lambda x: x[1], reverse=True)
            spikes = [{"sku": k, "sold": v} for k, v in sorted_skus[:5]]
            return {"spikes": spikes, "causes": ["local outbreak", "promotion", "supply shock"]}

    def forecast_demand(self, state: PharmaIQState) -> Dict[str, Any]:
        """Produce a demand forecast for key SKUs. Returns percentages relative to baseline."""
        prompt = (
            "You are PULSE. Based on the state below, forecast % demand change over next 7 days for key SKUs. "
            "Return JSON mapping sku->percent_change and a short rationale.\n"
            + state.json()
        )
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
            return {"raw": text}
        except Exception:
            # quick heuristic: if disease alert severity is medium/high, increase analgesics and kits
            sig = getattr(state.disease_alert, "signal", 0)
            multiplier = 1.0
            if sig > 8:
                multiplier = 3.0
            elif sig > 4:
                multiplier = 2.0
            # baseline: take inventory SKUs
            inv = state.inventory_status.sku_levels if state.inventory_status else {}
            forecast = {sku: int((multiplier - 1.0) * 100) for sku in list(inv.keys())[:5]}
            rationale = "Signal-driven multiplier applied to baseline demand"
            return {"forecast_pct": forecast, "rationale": rationale}

    def produce_structured_insights(self, state: PharmaIQState, recent_sales: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """Run end-to-end analysis and produce structured insights.

        Returns a dict with keys: summary, reasoning, forecast, recommendations
        """
        if recent_sales is None:
            recent_sales = []

        disease_result = self.analyze_disease_alert(state)
        sales_result = self.analyze_sales_spikes(recent_sales)
        forecast = self.forecast_demand(state)

        # Compose a concise summary using the LLM for natural language reasoning
        prompt = (
            "You are PULSE. Summarize the following analysis into a short, actionable intelligence report. "
            "Include a one-line headline and bullet forecasts. Return JSON with keys: headline, bullets, forecast, raw_reasoning.\n"
            + json.dumps({"disease": disease_result, "sales": sales_result, "forecast": forecast})
        )
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
            # fallback: assemble structured dict
            return {
                "headline": f"{state.store_id}: potential outbreak signal",
                "bullets": ["Investigate disease signals", "Prioritize restock for forecasted SKUs"],
                "forecast": forecast,
                "disease_analysis": disease_result,
                "sales_analysis": sales_result,
                "raw_reasoning": text,
            }
        except Exception:
            return {
                "headline": f"{state.store_id}: analysis (fallback)",
                "forecast": forecast,
                "disease_analysis": disease_result,
                "sales_analysis": sales_result,
            }

    def run(self, state_data: Any, recent_sales: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """Entrypoint: accept dict or PharmaIQState and return agent insights."""
        if isinstance(state_data, PharmaIQState):
            state = state_data
        else:
            # try to parse into Pydantic model
            try:
                state = PharmaIQState.parse_obj(state_data)
            except Exception:
                # minimal wrapper
                state = PharmaIQState(
                    event_type=state_data.get("event_type", "unknown"),
                    store_id=state_data.get("store_id", "unknown"),
                )

        return self.produce_structured_insights(state, recent_sales=recent_sales)

    @staticmethod
    def _try_parse_json(text: str) -> Optional[Dict[str, Any]]:
        """Try to extract JSON object from LLM output."""
        try:
            # some LLMs append text; find first { .. }
            start = text.find("{")
            if start == -1:
                return None
            sub = text[start:]
            return json.loads(sub)
        except Exception:
            return None


if __name__ == "__main__":
    # tiny demo using a synthetic state
    demo_state = PharmaIQState(
        event_type="temperature",
        store_id="STORE_CLUSTER_3",
        temperature=9.4,
        disease_alert=PharmaIQState.__fields__["disease_alert"].type_.construct() if False else None,
    )
    # Build a simple manual disease alert instance
    demo_state.disease_alert = demo_state.disease_alert or {}
    agent = PULSEAgent()
    insights = agent.run({"event_type": "temperature", "store_id": "STORE_CLUSTER_3", "temperature": 12.3, "disease_alert": {"signal": 6.2, "severity": "medium"}}, recent_sales=[{"event_type":"sale","sku":"Paracetamol","quantity":30}, {"event_type":"sale","sku":"Dengue_Kit","quantity":15}])
    print(json.dumps(insights, indent=2))
