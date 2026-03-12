"""Event streamer that periodically emits dummy pharmacy events and optionally sends them to Kafka.

Events emitted:
- temperature alerts
- disease (outbreak) alerts
- sales spikes
- inventory risk

Usage examples:
  # print 50 events with 2s interval
  python -m pharmaiq.data_simulation.event_streamer --stores 20 --events 50 --interval 2.0

  # run continuously and send events to Kafka topic 'pharmacy-events'
  python -m pharmaiq.data_simulation.event_streamer --continuous --kafka-bootstrap localhost:9092 --kafka-topic pharmacy-events

Kafka is optional. If enabled and `kafka-python` is not installed, an informative ImportError is raised.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional

try:
    from kafka import KafkaProducer
except Exception:  # kafka is optional
    KafkaProducer = None  # type: ignore

from pharmaiq.data_simulation.generate_events import StoreState


def iso_ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def pick_event_for_state(state: StoreState) -> Dict:
    """Pick and return a single event for a given store state.

    We intentionally focus on the four event types requested:
    - temperature alerts
    - disease alerts (outbreak)
    - sales spikes
    - inventory risk
    """
    # We reuse some of the logic from generate_events module but inline here
    roll = random.random()
    # probabilities biased toward sales & temperature
    if roll < 0.30:
        # temperature
        temp = random.gauss(state.base_temp, 0.6)
        # spike (alert) if temp outside safe range
        alert = None
        if temp > 10.0 or temp < 0.0:
            alert = "temperature_alert"
        return {
            "store_id": state.store_id,
            "event_type": "temperature",
            "timestamp": iso_ts(),
            "temperature": round(temp, 2),
            "alert": alert,
        }

    if roll < 0.60:
        # sale (normal or spike)
        sku = random.choice(list(state.inventory.keys()))
        # sometimes a sales spike (larger qty and higher chance)
        if random.random() < 0.08:
            qty = random.randint(5, 20)
            spike = True
        else:
            qty = random.randint(1, 4)
            spike = False
        qty = min(qty, state.inventory.get(sku, 0))
        state.inventory[sku] = max(0, state.inventory.get(sku, 0) - qty)
        return {
            "store_id": state.store_id,
            "event_type": "sale",
            "timestamp": iso_ts(),
            "sku": sku,
            "quantity": qty,
            "price_usd": round(random.uniform(5.0, 200.0), 2),
            "spike": spike,
        }

    if roll < 0.85:
        # inventory risk - report low stock for one or more SKUs
        low = {k: v for k, v in state.inventory.items() if v < 20}
        risk = False
        if not low:
            # occasionally create a low inventory for demo
            sku = random.choice(list(state.inventory.keys()))
            state.inventory[sku] = random.randint(0, 15)
            low = {sku: state.inventory[sku]}
        else:
            risk = True
        return {
            "store_id": state.store_id,
            "event_type": "inventory_risk",
            "timestamp": iso_ts(),
            "low_inventory": low,
            "risk": risk,
        }

    # otherwise outbreak (disease) alert
    change = random.gauss(0, 0.5)
    if random.random() < 0.05:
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
        "event_type": "disease_alert",
        "timestamp": iso_ts(),
        "signal": round(state.outbreak_signal, 2),
        "severity": severity,
    }


def create_kafka_producer(bootstrap_servers: str, **kwargs) -> "KafkaProducer":
    if KafkaProducer is None:
        raise ImportError("kafka-python is not installed; install it with `pip install kafka-python`")
    producer = KafkaProducer(
        bootstrap_servers=[s.strip() for s in bootstrap_servers.split(",")],
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        **kwargs,
    )
    return producer


def run_stream(
    num_stores: int = 20,
    interval: float = 2.0,
    total_events: Optional[int] = None,
    kafka_bootstrap: Optional[str] = None,
    kafka_topic: Optional[str] = None,
):
    stores = [StoreState(f"STORE_{i+1}") for i in range(num_stores)]

    producer = None
    if kafka_bootstrap and kafka_topic:
        producer = create_kafka_producer(kafka_bootstrap)

    sent = 0
    try:
        while True:
            state = random.choice(stores)
            event = pick_event_for_state(state)
            line = json.dumps(event)
            # print to stdout
            print(line)
            sys.stdout.flush()

            # optionally send to Kafka
            if producer is not None and kafka_topic:
                try:
                    producer.send(kafka_topic, event)
                except Exception as e:
                    print(f"Warning: failed to send to Kafka: {e}", file=sys.stderr)

            sent += 1
            if total_events is not None and sent >= total_events:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("Interrupted by user", file=sys.stderr)
    finally:
        if producer is not None:
            try:
                producer.flush(timeout=5)
            except Exception:
                pass


def cli():
    parser = argparse.ArgumentParser(description="Stream pharmacy events and optionally publish to Kafka")
    parser.add_argument("--stores", type=int, default=20, help="number of stores to simulate")
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between events")
    parser.add_argument("--events", type=int, default=None, help="total events to emit (omit for continuous)")
    parser.add_argument("--continuous", action="store_true", help="run continuously until interrupted")
    parser.add_argument("--kafka-bootstrap", type=str, help="Kafka bootstrap servers (comma-separated)")
    parser.add_argument("--kafka-topic", type=str, help="Kafka topic to publish events to")
    args = parser.parse_args()

    total_events = None if args.continuous else args.events
    run_stream(
        num_stores=args.stores,
        interval=args.interval,
        total_events=total_events,
        kafka_bootstrap=args.kafka_bootstrap,
        kafka_topic=args.kafka_topic,
    )


if __name__ == "__main__":
    cli()
