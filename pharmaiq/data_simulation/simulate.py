"""Data simulation helpers for PharmaIQ."""
from typing import List, Dict
import random


def generate_synthetic_data(n: int = 10) -> List[Dict[str, object]]:
    """Generate n synthetic clinical trial / pharma-like records.

    This is a deterministic, minimal example for testing and development.
    """
    outcomes = ["improved", "no_change", "worse"]
    records = []
    for i in range(n):
        rec = {
            "patient_id": f"P{i+1:05d}",
            "age": random.randint(18, 85),
            "treatment": random.choice(["A", "B", "placebo"]),
            "outcome": random.choice(outcomes),
        }
        records.append(rec)
    return records
