"""Executor for approved operational actions.

This module simulates execution of approved actions (quarantine, notify, reorder)
and appends an execution record to `operations/execution_log.ndjson`.

In a real system these would call external services (inventory API, pager, OMS).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List


LOG_DIR = os.path.join(os.getcwd(), "operations")
LOG_PATH = os.path.join(LOG_DIR, "execution_log.ndjson")


def _ensure_log_dir():
    os.makedirs(LOG_DIR, exist_ok=True)


def _log_action(record: Dict[str, Any]):
    _ensure_log_dir()
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def simulate_quarantine(details: Dict[str, Any]) -> Dict[str, Any]:
    # Simulate quarantining inventory or batch
    rec = {
        "action": "quarantine_vaccine_batch",
        "details": details,
        "status": "executed",
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    _log_action(rec)
    return rec


def simulate_notify(details: Dict[str, Any]) -> Dict[str, Any]:
    # Simulate sending a notification
    rec = {
        "action": "notify_supervisor",
        "details": details,
        "status": "notified",
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    _log_action(rec)
    return rec


def simulate_reorder(details: Dict[str, Any]) -> Dict[str, Any]:
    # Simulate placing an order
    rec = {
        "action": "reorder",
        "details": details,
        "status": "ordered",
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    _log_action(rec)
    return rec


def execute_decision(decision: Dict[str, Any]) -> Dict[str, Any]:
    """Execute approved actions in the decision dict and return an execution report."""
    executed = []
    for a in decision.get("actions", []):
        approve = a.get("approve", True)
        if not approve:
            executed.append({"action": a.get("type"), "status": "skipped", "reason": "not approved"})
            continue

        t = a.get("type")
        details = a.get("details", {})
        if t == "quarantine_vaccine_batch" or t == "quarantine_stock":
            rec = simulate_quarantine(details)
            executed.append(rec)
        elif t == "notify_supervisor" or t == "notify":
            rec = simulate_notify(details)
            executed.append(rec)
        elif t == "reorder" or t == "reorder_inventory":
            rec = simulate_reorder(details)
            executed.append(rec)
        else:
            # Generic log for unknown actions
            rec = {"action": t, "details": details, "status": "unknown_action", "ts": datetime.now(timezone.utc).isoformat()}
            _log_action(rec)
            executed.append(rec)

    report = {"executed": executed, "ts": datetime.now(timezone.utc).isoformat()}
    # also log the report
    _log_action({"action": "execution_report", "report": report, "ts": datetime.now(timezone.utc).isoformat()})
    return report


if __name__ == "__main__":
    # Demo decision matching the approved set from the critique conversation
    decision = {
        "actions": [
            {"type": "quarantine_vaccine_batch", "approve": True, "details": {"batch_id": "BATCH-2026-03-01"}},
            {"type": "notify_supervisor", "approve": True, "details": {"method": "email", "recipients": ["supervisor@example.com"]}},
            {"type": "reorder", "approve": True, "details": {"item": "dengue kits", "quantity": 150}},
            {"type": "increase_pharmacist_shift", "approve": False, "details": {"store_id": "STORE_3", "delta_hours": 4}},
        ],
        "human_approval_required": True,
    }

    report = execute_decision(decision)
    print(json.dumps(report, indent=2))
