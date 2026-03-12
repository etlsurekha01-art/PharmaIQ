"""Pydantic state model for PharmaIQ system.

This model captures the canonical runtime state used by LangGraph orchestration:
- event_type
- store_id
- temperature
- disease_alert
- inventory_status
- demand_forecast
- action_plan
- approval_required

Use this model for validation, serialization, and as a source of truth for
the LangGraph state schema helper in `pharmaiq/graphs/state_schema.py`.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DiseaseAlert(BaseModel):
    signal: float = Field(0.0, description="numeric outbreak signal")
    severity: Optional[str] = Field(None, description="none|low|medium|high")
    details: Optional[Dict[str, Any]] = None


class InventoryStatus(BaseModel):
    sku_levels: Dict[str, int] = Field(default_factory=dict)
    risk_items: List[str] = Field(default_factory=list)


class DemandForecast(BaseModel):
    next_7_days: Dict[str, float] = Field(default_factory=dict)
    confidence: Optional[float] = None


class ActionPlanItem(BaseModel):
    action_id: str
    description: str
    assigned_to: Optional[str] = None
    eta: Optional[str] = None


class PharmaIQState(BaseModel):
    """Canonical state model for LangGraph orchestration and agents."""

    event_type: str
    store_id: str
    temperature: Optional[float] = Field(None, description="fridge temperature in Celsius")
    disease_alert: Optional[DiseaseAlert] = Field(default_factory=DiseaseAlert)
    inventory_status: Optional[InventoryStatus] = Field(default_factory=InventoryStatus)
    demand_forecast: Optional[DemandForecast] = Field(default_factory=DemandForecast)
    action_plan: List[ActionPlanItem] = Field(default_factory=list)
    approval_required: bool = Field(False, description="Does the generated action require human approval?")
    timestamp: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "event_type": "temperature",
                "store_id": "STORE_14",
                "temperature": 9.4,
                "disease_alert": {"signal": 0.5, "severity": "none"},
                "inventory_status": {"sku_levels": {"DRUG_001": 120}},
                "demand_forecast": {"next_7_days": {"DRUG_001": 12.4}},
                "action_plan": [],
                "approval_required": False,
            }
        }
