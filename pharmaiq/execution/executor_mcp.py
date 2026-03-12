"""Executor that performs approved action plans using MCP simulation tools.

This module maps plan action types to `pharmaiq.mcp_tools` functions and
executes them sequentially. Each executed action is appended as an NDJSON
record to `operations/execution_log.ndjson` for audit.

The MCP tools only print simulated actions; this executor records the
corresponding execution metadata (status, ts, details) for traceability.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

from pharmaiq import mcp_tools


LOG_DIR = os.path.join(os.getcwd(), "operations")
LOG_PATH = os.path.join(LOG_DIR, "execution_log.ndjson")


def _ensure_log_dir() -> None:
    os.makedirs(LOG_DIR, exist_ok=True)


def _log_action(record: Dict[str, Any]) -> None:
    _ensure_log_dir()
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def _execute_single_action(action: Dict[str, Any], store_id: Optional[str] = None) -> Dict[str, Any]:
    """Execute a single action dict against MCP tools and return an execution record."""
    a_type = (action.get("type") or "").lower()
    details = dict(action.get("details") or {})
    # Attach store_id if provided and not already in details
    if store_id and "store_id" not in details:
        details.setdefault("store_id", store_id)

    rec: Dict[str, Any] = {"action": a_type, "details": details, "ts": _ts()}

    try:
        if a_type in ("reorder", "reorder_inventory"):
            # determine qty
            qty = details.get("order_qty") or details.get("quantity")
            # fallback compute from qty_pct_increase and current_level if available
            if qty is None and details.get("qty_pct_increase") and details.get("current_level"):
                try:
                    qty = int(details.get("current_level") * (float(details.get("qty_pct_increase")) / 100.0))
                except Exception:
                    qty = None
            sku = details.get("sku") or details.get("item") or "unknown_sku"
            # Call MCP tool (prints simulation)
            if qty is None:
                # call with quantity 0 to indicate unspecified
                mcp_tools.reorder_drug(sku, 0, store_id=details.get("store_id"))
            else:
                mcp_tools.reorder_drug(sku, int(qty), store_id=details.get("store_id"))
            rec["status"] = "ordered"

        elif a_type in ("quarantine_vaccine_batch", "quarantine_stock", "quarantine"):
            batch_id = details.get("batch_id") or details.get("id") or "unknown_batch"
            reason = details.get("reason")
            mcp_tools.quarantine_batch(batch_id, store_id=details.get("store_id"), reason=reason)
            rec["status"] = "quarantined"

        elif a_type in ("adjust_shift", "adjust_staff_shift", "increase_pharmacist_shift"):
            role = details.get("role") or "pharmacist"
            delta = details.get("delta_hours") or details.get("hours") or 0
            approved_by = details.get("approved_by")
            # call MCP tool
            mcp_tools.adjust_staff_shift(details.get("store_id"), role, float(delta), approved_by=approved_by)
            rec["status"] = "scheduled"

        elif a_type in ("transfer_stock", "transfer_inventory", "transfer"):
            from_store = details.get("from_store") or details.get("from")
            to_store = details.get("to_store") or details.get("to")
            sku = details.get("sku")
            qty = details.get("quantity") or details.get("qty") or 0
            mcp_tools.transfer_inventory(from_store or "unknown", to_store or "unknown", sku or "unknown", int(qty))
            rec["status"] = "transferred"

        elif a_type in ("notify_supervisor", "notify", "alert", "send_alert"):
            method = details.get("method") or "email"
            recipients = details.get("recipients") or details.get("to") or []
            subject = details.get("subject") or details.get("message") or "Alert"
            message = details.get("message") or details.get("body") or ""
            # ensure recipients is iterable
            if isinstance(recipients, str):
                recipients = [recipients]
            mcp_tools.send_alert(recipients or [], subject, message, method=method)
            rec["status"] = "notified"

        else:
            # Unknown action type: log and mark unknown
            rec["status"] = "unknown_action"
            # still write a line via print for visibility
            print(f"[{_ts()}] SIMULATED: Unknown action type: {a_type}, details={details}")

    except Exception as exc:  # pragma: no cover - logging path
        rec["status"] = "error"
        rec["error"] = str(exc)

    # Write the action record into audit log
    _log_action(rec)
    return rec


def execute_plan(plan: Dict[str, Any], store_id: Optional[str] = None) -> Dict[str, Any]:
    """Execute all approved actions in the given plan sequentially.

    Args:
        plan: action plan dict containing key 'actions'
        store_id: optional store context to attach to actions

    Returns:
        execution report dict with executed action records and timestamp
    """
    executed: List[Dict[str, Any]] = []
    actions = plan.get("actions", []) if isinstance(plan, dict) else []

    for a in actions:
        approve = a.get("approve")
        # default to True if not present
        if approve is None:
            approve = True

        if not approve:
            rec = {"action": a.get("type"), "details": a.get("details", {}), "status": "skipped", "reason": "not approved", "ts": _ts()}
            _log_action(rec)
            executed.append(rec)
            continue

        # Execute and log
        rec = _execute_single_action(a, store_id=store_id)
        executed.append(rec)

    report = {"executed": executed, "ts": _ts()}
    # also write a summary report entry
    _log_action({"action": "execution_report", "report": report, "ts": _ts()})
    return report


if __name__ == "__main__":
    # Demo run
    sample_plan = {"actions": [
        {"type": "reorder", "details": {"sku": "Dengue_Kit", "order_qty": 180, "store_id": "STORE_07"}},
        {"type": "adjust_shift", "details": {"store_id": "STORE_07", "role": "pharmacist", "delta_hours": 4}},
        {"type": "notify_supervisor", "details": {"method": "email", "recipients": ["store_manager_STORE_07@pharmaiq.example"], "message": "Reorders placed and staffing increased."}},
    ]}
    import json

    print(json.dumps(execute_plan(sample_plan, store_id="STORE_07"), indent=2))
