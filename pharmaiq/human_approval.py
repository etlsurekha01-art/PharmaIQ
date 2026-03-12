"""Human approval simulation helper.

Provides a console-based approval flow used when the Critique agent returns
that human approval is required. For testability the function accepts an
`auto_response` override (e.g. 'yes' or 'no') so it can be exercised non-interactively.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional


def request_human_approval(plan: Dict[str, Any], decision: Dict[str, Any], auto_response: Optional[str] = None) -> Dict[str, Any]:
    """If `decision` indicates human approval is required, prompt the user.

    Args:
        plan: the action plan dict (expected to have key 'actions')
        decision: the Critique decision dict (will be updated and returned)
        auto_response: optional override for tests: 'yes' or 'no'

    Returns:
        Updated decision dict. Also mutates `plan` to set individual action approval flags.
    """
    human_required = bool(decision.get("human_approval_required"))
    if not human_required:
        # nothing to do
        return decision

    # Print the action plan for the human to review
    print("\n=== ACTION PLAN REQUIRING HUMAN APPROVAL ===")
    try:
        print(json.dumps(plan, indent=2))
    except Exception:
        print(plan)

    prompt = "Approve action plan? (yes/no): "

    resp = None
    if auto_response is not None:
        resp = auto_response.strip().lower()
        print(f"[AUTO RESPONSE] {resp}")
    else:
        # interactive prompt
        try:
            resp = input(prompt).strip().lower()
        except Exception:
            # fallback if input not available
            resp = "no"

    approved = resp in ("yes", "y")

    # Mutate plan actions: set 'approve' flag accordingly
    for a in plan.get("actions", []):
        # If action was already explicitly approved/denied, keep that choice
        if "approve" not in a:
            a["approve"] = bool(approved)

    # Update decision structure
    decision = dict(decision)  # shallow copy
    decision["approved"] = approved
    decision["human_approval_required"] = False
    if approved:
        # Clear actions requiring approval since user approved them
        decision["actions_requiring_approval"] = []
        decision.setdefault("reasons", []).append("Approved by human reviewer")
    else:
        # Keep actions_requiring_approval and mark reason
        decision.setdefault("reasons", []).append("Rejected by human reviewer")

    print(f"\nHuman approval result: {'APPROVED' if approved else 'REJECTED'}\n")
    return decision


if __name__ == "__main__":
    # Demo non-interactive run
    sample_plan = {"actions": [{"type": "adjust_shift", "details": {"store_id": "STORE_07", "delta_hours": 4}}]}
    sample_decision = {"approved": False, "human_approval_required": True, "reasons": ["staffing change requires review"], "actions_requiring_approval": sample_plan["actions"]}
    final = request_human_approval(sample_plan, sample_decision, auto_response="yes")
    import json

    print(json.dumps(final, indent=2))
