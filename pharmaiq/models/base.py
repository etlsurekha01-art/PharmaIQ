"""Pydantic model examples for PharmaIQ."""
from pydantic import BaseModel
from typing import Literal


class PatientRecord(BaseModel):
    patient_id: str
    age: int
    treatment: Literal["A", "B", "placebo"]
    outcome: Literal["improved", "no_change", "worse"]
