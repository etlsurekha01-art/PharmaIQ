"""CritiqueAgent: validates action plans and decides whether human approval is required.

This agent accepts a proposed action plan and validation results, and
returns a structured decision including whether human approval is required,
which actions need review, and a short rationale.

It is intentionally simple and deterministic so it can be used as a gate
before automated execution.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List


class CritiqueAgent:
    """Evaluate validation results and an action plan to decide on approval."""

    def __init__(self, name: str = "CRITIQUE"):
        self.name = name

    def evaluate(self, plan: Dict[str, Any], validation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate the plan and validation results.

        Args:
            plan: dict with key 'actions' -> list of action dicts
            validation_results: dict of validation checks or a textual summary

        Returns:
            decision dict with keys: approved (bool), human_approval_required (bool), reasons (list), actions_requiring_approval (list)
        """
        reasons: List[str] = []
        actions_requiring_approval: List[Dict[str, Any]] = []

        # Normalize validation_results to dict
        vr = self._normalize_validation(validation_results)

        # If any critical warning present, require human approval
        for k, v in vr.items():
            if isinstance(v, str) and v.lower().startswith("warn"):
                reasons.append(f"Warning: {k} -> {v}")
            if isinstance(v, bool) and not v:
                # failed check
                reasons.append(f"Check failed: {k}")

        # Inspect plan actions for high-impact changes (staffing, quarantine, large transfers)
        for action in plan.get("actions", []):
            t = action.get("type", "").lower()
            if t in ("adjust_shift", "quarantine_stock", "transfer_stock"):
                # staffing/stock movement require review if flagged or exceed thresholds
                actions_requiring_approval.append(action)

        # Heuristic: if validation indicates staffing change exceeds authority, require approval
        staffing_issue = vr.get("staffing_change_exceeds_authority") or vr.get("staffing_change_requires_approval")
        if staffing_issue:
            reasons.append("Staffing change exceeds automated authority")
            # mark related actions
            for a in plan.get("actions", []):
                if a.get("type") == "adjust_shift":
                    actions_requiring_approval.append(a)

        # If any action explicitly sets approval_required true, require human approval
        for a in plan.get("actions", []):
            if a.get("approval_required"):
                actions_requiring_approval.append(a)

        # Deduplicate actions_requiring_approval
        unique_actions = []
        seen = set()
        for a in actions_requiring_approval:
            key = json.dumps(a, sort_keys=True)
            if key not in seen:
                seen.add(key)
                unique_actions.append(a)

        human_required = len(reasons) > 0 or len(unique_actions) > 0

        # If no reasons and no flagged actions, approve
        approved = not human_required

        decision = {
            "approved": approved,
            "human_approval_required": human_required,
            "reasons": reasons,
            "actions_requiring_approval": unique_actions,
        }
        return decision

    @staticmethod
    def _normalize_validation(validation_results: Any) -> Dict[str, Any]:
        """Turn various validation result formats into a dict.

        Accepts dict, list of strings, or a simple textual blob.
        """
        if isinstance(validation_results, dict):
            return validation_results
        if isinstance(validation_results, list):
            out = {}
            for item in validation_results:
                if isinstance(item, str):
                    # simple parse: '✔ Cold chain protocol followed' or '⚠ Staffing change exceeds automated authority'
                    s = item.strip()
                    if s.startswith("✔") or s.startswith("-"):
                        k = s.lstrip("✔- ").lower().replace(" ", "_")
                        out[k] = True
                    elif s.startswith("⚠") or s.startswith("!"):
                        k = s.lstrip("⚠! ").lower().replace(" ", "_")
                        out[k] = "warn"
                    else:
                        out[s] = "info"
            return out
        if isinstance(validation_results, str):
            # split lines and attempt parse
            lines = [l.strip() for l in validation_results.splitlines() if l.strip()]
            return CritiqueAgent._normalize_validation(lines)
        return {}


if __name__ == "__main__":
    # Demo: use the sample provided in the prompt
    sample_plan = {"actions": [{"type": "reorder", "details": {"sku": "dengue kits"}}, {"type": "adjust_shift", "details": {"store_id": "STORE_3", "delta_hours": 4}, "approval_required": True}]}
    sample_validation = [
        "✔ Cold chain protocol followed",
        "✔ Reorder quantity within threshold",
        "⚠ Staffing change exceeds automated authority",
    ]
    ca = CritiqueAgent()
    decision = ca.evaluate(sample_plan, sample_validation)
    import sys

    sys.stdout.write(json.dumps(decision, indent=2))
