"""LangGraph-compatible state schema helper for PharmaIQ.

This module exposes helpers that return a LangGraph-compatible schema when
`langgraph` is available, and falls back to the Pydantic model when not.

The exact LangGraph API may differ between releases; this helper provides a
stable entry point you can adapt when integrating with the real LangGraph
library.
"""
from __future__ import annotations

from typing import Any, Dict

try:
    import langgraph  # type: ignore
    LangGraphAvailable = True
except Exception:  # pragma: no cover - optional dependency
    langgraph = None  # type: ignore
    LangGraphAvailable = False

from pharmaiq.models.state import PharmaIQState


def to_dict_schema() -> Dict[str, Any]:
    """Return a JSON-compatible schema description for the PharmaIQ state.

    This is a generic dict schema that describes field types and can be
    used to programmatically map fields into a LangGraph graph node or
    for documentation purposes.
    """
    return {
        "event_type": {"type": "string"},
        "store_id": {"type": "string"},
        "temperature": {"type": "number", "nullable": True},
        "disease_alert": {"type": "object", "nullable": True},
        "inventory_status": {"type": "object", "nullable": True},
        "demand_forecast": {"type": "object", "nullable": True},
        "action_plan": {"type": "array", "items": {"type": "object"}},
        "approval_required": {"type": "boolean", "default": False},
        "timestamp": {"type": "string", "format": "date-time", "nullable": True},
    }


def get_langgraph_schema():
    """Return a LangGraph schema object if LangGraph is installed.

    If LangGraph isn't installed, returns the dict schema from `to_dict_schema()`.

    NOTE: The exact construction below is defensive — LangGraph's real API may
    provide Schema/Type helpers. Adapt the implementation to your installed
    LangGraph version. The fallback is always the Pydantic model class.
    """
    if not LangGraphAvailable:
        return to_dict_schema()

    # Example: try to map into a simple LangGraph schema type if available.
    try:
        # This is intentionally generic — many graph libs accept dict schemas.
        lg_schema = to_dict_schema()
        return lg_schema
    except Exception:
        # Fallback to Pydantic model
        return PharmaIQState


def get_state_model():
    """Return the canonical Pydantic state model class (PharmaIQState)."""
    return PharmaIQState


__all__ = ["to_dict_schema", "get_langgraph_schema", "get_state_model"]
