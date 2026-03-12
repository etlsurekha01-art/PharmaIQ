"""Generate dummy pharmacy JSON events for multiple stores.

Simulates:
- fridge temperature
- daily drug sales
- inventory levels
- pharmacist shift schedules
- disease outbreak signals

Usage (example):
    python -m pharmaiq.data_simulation.generate_events --stores 20 --events 20 --interval 0.1

Outputs newline-delimited JSON to stdout by default.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from typing import Dict, List


def iso_ts() -> str:
    return datetime.now(timezone.utc).isoformat()


class StoreState:
    def __init__(self, store_id: str):
        self.store_id = store_id
        # baseline fridge temperature (Celsius)
        self.base_temp = random.uniform(2.0, 8.0)
        # inventory for a small set of SKUs
        self.inventory = {f"DRUG_{i:03d}": random.randint(50, 300) for i in range(1, 6)}
        # sales counters (reset daily in this simple sim)
        self.daily_sales = {sku: 0 for sku in self.inventory}
        # shift schedule: list of (pharmacist_name, shift_start_hour, shift_end_hour)
        self.shifts = self._generate_shifts()
        # outbreak signal baseline
        self.outbreak_signal = 0.0

    def _generate_shifts(self):
        names = ["Alex", "Riley", "Taylor", "Jordan", "Casey"]
        shifts = []
        # simple two-shift schedule per day
        shifts.append({"pharmacist": random.choice(names), "start": "08:00", "end": "16:00"})
        shifts.append({"pharmacist": random.choice(names), "start": "16:00", "end": "00:00"})
        return shifts


def temperature_event(state: StoreState) -> Dict:
    # temperature can drift slightly, occasional spike
    temp = random.gauss(state.base_temp, 0.5)
    if random.random() < 0.01:
        # rare spike due to fridge fault
        temp += random.uniform(5.0, 15.0)
    return {"store_id": state.store_id, "event_type": "temperature", "timestamp": iso_ts(), "temperature": round(temp, 2)}


def sale_event(state: StoreState) -> Dict:
    sku = random.choice(list(state.inventory.keys()))
    qty = random.randint(1, 4)
    # if low inventory, reduce sale probability
    if state.inventory[sku] < qty:
        qty = state.inventory[sku]
    state.inventory[sku] = max(0, state.inventory[sku] - qty)
    state.daily_sales[sku] += qty
    return {
        "store_id": state.store_id,
        "event_type": "sale",
        "timestamp": iso_ts(),
        "sku": sku,
        "quantity": qty,
        "price_usd": round(random.uniform(5.0, 200.0), 2),
    }


def inventory_event(state: StoreState) -> Dict:
    # report inventory levels for all SKUs
    return {"store_id": state.store_id, "event_type": "inventory", "timestamp": iso_ts(), "inventory": state.inventory}


def shift_event(state: StoreState) -> Dict:
    # emit the current shift schedule snapshot
    return {"store_id": state.store_id, "event_type": "shift_schedule", "timestamp": iso_ts(), "shifts": state.shifts}


def outbreak_event(state: StoreState) -> Dict:
    # simulate outbreak signal using random walk
    change = random.gauss(0, 0.5)
    # occasional local spike
    if random.random() < 0.02:
        change += random.uniform(2.0, 6.0)
    state.outbreak_signal = max(0.0, state.outbreak_signal + change)
    severity = "none"
    if state.outbreak_signal > 8.0:
        severity = "high"
    elif state.outbreak_signal > 4.0:
        severity = "medium"
    elif state.outbreak_signal > 1.5:
        severity = "low"
    return {
        "store_id": state.store_id,
        "event_type": "outbreak",
        "timestamp": iso_ts(),
        "signal": round(state.outbreak_signal, 2),
        "severity": severity,
    }


EVENT_GENERATORS = [temperature_event, sale_event, inventory_event, shift_event, outbreak_event]


def generate_events(num_stores: int = 20, total_events: int = 100, interval: float = 0.2):
    """Generate `total_events` events across `num_stores`. Yields JSON objects."""
    stores = [StoreState(f"STORE_{i+1}") for i in range(num_stores)]

    for i in range(total_events):
        state = random.choice(stores)
        # choose generator with weighted probabilities (more sales & temperature)
        weights = [0.25, 0.35, 0.15, 0.1, 0.15]
        gen = random.choices(EVENT_GENERATORS, weights=weights, k=1)[0]
        event = gen(state)
        yield event
        time.sleep(interval)


def cli():
    parser = argparse.ArgumentParser(description="Generate dummy pharmacy JSON events")
    parser.add_argument("--stores", type=int, default=20, help="number of stores to simulate")
    parser.add_argument("--events", type=int, default=100, help="total events to emit")
    parser.add_argument("--interval", type=float, default=0.2, help="seconds between events")
    parser.add_argument("--ndjson", action="store_true", help="Write newline-delimited JSON (default stdout) - same as normal")
    args = parser.parse_args()

    try:
        for ev in generate_events(num_stores=args.stores, total_events=args.events, interval=args.interval):
            # write NDJSON line
            sys.stdout.write(json.dumps(ev) + "\n")
            sys.stdout.flush()
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)


if __name__ == "__main__":
    cli()
