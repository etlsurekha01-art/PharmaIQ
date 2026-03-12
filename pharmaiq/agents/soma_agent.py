"""SOMA agent for store operations monitoring and cold chain safety.

Responsibilities:
- detect cold chain breaches
- identify pharmacist scheduling gaps
- detect near-expiry inventory risks
- analyze store operations signals

The agent uses the configured LLM via `pharmaiq.config.llm_config.get_llm` when
available, and falls back to lightweight heuristics when not.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from pharmaiq.config.llm_config import get_llm
from pharmaiq.models.state import PharmaIQState


class SOMAAgent:
    """SOMA agent for cold-chain and operations monitoring."""

    def __init__(self, llm: Optional[Any] = None, name: str = "SOMA"):
        self.name = name
        self.llm = llm or get_llm()

    def _call_llm(self, prompt: str) -> str:
        """Call the configured LLM defensively and return text output."""
        try:
            out = self.llm(prompt)
            if isinstance(out, str):
                return out
            if hasattr(out, "content"):
                return out.content
            return str(out)
        except Exception:
            pass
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
        try:
            if hasattr(self.llm, "predict"):
                return self.llm.predict(prompt)
        except Exception:
            pass
        raise RuntimeError("Unable to call underlying LLM object; check configuration")

    @staticmethod
    def _try_parse_json(text: str) -> Optional[Dict[str, Any]]:
        try:
            start = text.find("{")
            if start == -1:
                return None
            return json.loads(text[start:])
        except Exception:
            return None

    def detect_cold_chain_breaches(self, temperature_events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect fridge temperature breaches from recent temperature events.

        Expects events with keys: store_id, temperature, timestamp.
        """
        prompt = "Analyze these temperature events and return breaches with details as JSON:\n" + json.dumps(temperature_events[:200])
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
        except Exception:
            pass

        # Heuristic fallback: breach if temperature > 8C or < 2C for any reading
        breaches = []
        for e in temperature_events:
            temp = e.get("temperature")
            if temp is None:
                continue
            if temp > 8.0 or temp < 2.0:
                breaches.append({"store_id": e.get("store_id"), "timestamp": e.get("timestamp"), "temperature": temp})
        return {"breaches": breaches, "count": len(breaches)}

    def identify_scheduling_gaps(self, shifts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify pharmacist scheduling gaps from a list of shift entries.

        Each shift entry may include: pharmacist, start, end (HH:MM) and day.
        """
        prompt = "Identify scheduling gaps and under-covered periods from these shifts, return JSON:\n" + json.dumps(shifts)
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
        except Exception:
            pass

        # Heuristic: check for missing coverage in 24h split by hour
        hours = [0] * 24
        for s in shifts:
            try:
                start_h = int(s.get("start", "00:00").split(":")[0])
                end = s.get("end", "00:00")
                end_h = int(end.split(":")[0])
            except Exception:
                continue
            h = start_h
            while True:
                hours[h % 24] += 1
                if h % 24 == end_h % 24:
                    break
                h += 1
        gaps = [i for i, c in enumerate(hours) if c == 0]
        return {"gaps_hours": gaps, "coverage_by_hour": hours}

    def detect_near_expiry_inventory_risks(self, inventory: Dict[str, Any], threshold_days: int = 14) -> Dict[str, Any]:
        """Detect items that are near their expiry date.

        Inventory entries may include expiry dates in ISO format under per-SKU metadata. Fallback: none.
        """
        prompt = "Detect near-expiry inventory items (within %d days) and return JSON:\n" % threshold_days + json.dumps(inventory)
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
        except Exception:
            pass

        near = []
        now = datetime.utcnow()
        # inventory expected format: {sku: {"quantity": int, "expiry": iso_str}} or sku->int
        for sku, v in inventory.items():
            if isinstance(v, dict):
                exp = v.get("expiry")
                qty = v.get("quantity", 0)
                if exp:
                    try:
                        exp_dt = datetime.fromisoformat(exp)
                        days = (exp_dt - now).days
                        if days <= threshold_days:
                            near.append({"sku": sku, "days_to_expiry": days, "quantity": qty})
                    except Exception:
                        continue
        return {"near_expiry": near, "count": len(near)}

    def analyze_store_operations(self, state: PharmaIQState, recent_events: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Analyze store-level operations signals and provide recommendations."""
        recent_events = recent_events or []
        prompt = "You are SOMA. Analyze operations signals and provide prioritized recommendations in JSON.\n" + json.dumps({"state": state.dict(), "events": recent_events[:200]})
        try:
            text = self._call_llm(prompt)
            parsed = self._try_parse_json(text)
            if parsed:
                return parsed
            return {"raw": text}
        except Exception:
            # Simple heuristic summary
            summary = {
                "cold_chain_issues": self.detect_cold_chain_breaches([e for e in recent_events if e.get("event_type") == "temperature"]),
                "scheduling_gaps": self.identify_scheduling_gaps(getattr(state, "shifts", [])),
                "near_expiry": self.detect_near_expiry_inventory_risks(getattr(state.inventory_status, "sku_levels", {})),
            }
            return {"summary": summary}

    def run(self, state_data: Any, recent_events: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        if isinstance(state_data, PharmaIQState):
            state = state_data
        else:
            try:
                state = PharmaIQState.parse_obj(state_data)
            except Exception:
                # minimal state fallback
                state = PharmaIQState(event_type=state_data.get("event_type", "unknown"), store_id=state_data.get("store_id", "unknown"))

        ops = self.analyze_store_operations(state, recent_events=recent_events)
        return ops


if __name__ == "__main__":
    # Demo run
    demo_state = PharmaIQState(event_type="temperature", store_id="STORE_7", temperature=5.5)
    demo_state.inventory_status = demo_state.inventory_status or None
    agent = SOMAAgent()
    sample_events = [
        {"store_id": "STORE_7", "event_type": "temperature", "temperature": 12.5, "timestamp": "2026-03-12T00:00:00Z"},
        {"store_id": "STORE_7", "event_type": "temperature", "temperature": 3.0, "timestamp": "2026-03-12T01:00:00Z"},
    ]
    out = agent.run(demo_state, recent_events=sample_events)
    print(json.dumps(out, indent=2))
