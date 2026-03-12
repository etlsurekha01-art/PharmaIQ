"""MCP simulation tools for enterprise actions.

These functions simulate actions that an MCP (Management Control Plane)
might perform in an enterprise environment. They intentionally only print
human-readable simulation lines for safe testing and auditing.

Functions:
- reorder_drug()
- quarantine_batch()
- adjust_staff_shift()
- transfer_inventory()
- send_alert()
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Optional


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def reorder_drug(sku: str, quantity: int, store_id: Optional[str] = None) -> None:
    """Simulate placing a reorder for a drug/SKU.

    Prints a one-line simulation message. Does not call external systems.
    """
    target = f" for store {store_id}" if store_id else ""
    print(f"[{_ts()}] SIMULATED: Reorder placed{target}: SKU={sku}, quantity={quantity}")


def quarantine_batch(batch_id: str, store_id: Optional[str] = None, reason: Optional[str] = None) -> None:
    """Simulate quarantining a batch of inventory.

    Prints the quarantined batch id and optional reason/store.
    """
    parts = []
    if store_id:
        parts.append(f"store={store_id}")
    if reason:
        parts.append(f"reason={reason}")
    meta = ", ".join(parts)
    meta_str = f" ({meta})" if meta else ""
    print(f"[{_ts()}] SIMULATED: Batch quarantined: batch_id={batch_id}{meta_str}")


def adjust_staff_shift(store_id: str, role: str, delta_hours: float, approved_by: Optional[str] = None) -> None:
    """Simulate adjusting staff shift hours.

    delta_hours may be positive (increase) or negative (decrease).
    """
    approver = f", approved_by={approved_by}" if approved_by else ""
    print(f"[{_ts()}] SIMULATED: Staff shift adjusted: store={store_id}, role={role}, delta_hours={delta_hours}{approver}")


def transfer_inventory(from_store: str, to_store: str, sku: str, quantity: int) -> None:
    """Simulate an inventory transfer between two stores.

    Prints the transfer details only.
    """
    print(f"[{_ts()}] SIMULATED: Transfer inventory: from={from_store} -> to={to_store}, SKU={sku}, qty={quantity}")


def send_alert(recipients: Iterable[str], subject: str, message: str, method: str = "email") -> None:
    """Simulate sending an alert via a channel (e.g. email, sms).

    Recipients is an iterable of recipient addresses/ids. Only prints.
    """
    rec_list = ",".join(recipients) if isinstance(recipients, (list, tuple)) else str(recipients)
    print(f"[{_ts()}] SIMULATED: Send alert via {method}: to=[{rec_list}], subject={subject}, message={message}")
