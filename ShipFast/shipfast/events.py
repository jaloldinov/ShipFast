"""T5–T6: tracking events and delivery metrics."""
from __future__ import annotations
from dataclasses import field
from os import stat

import pandas as pd
import json
import pathlib

from .parsing import parse_datetime


EVENT_FIELDS = ["event_id", "shipment_id", "type", "ts"]

def is_empty(value) -> bool:
    return value is None or str(value).strip() == ""


def read_events(folder) -> tuple[pd.DataFrame, dict]:
    """T5. Read every *.jsonl file in folder -> (events DataFrame, stats dict)."""

    files = sorted(pathlib.Path(folder).glob("*.jsonl"))
    stats = {
        "files": len(files),
        "lines": 0,
        "bad_lines": 0,
        "duplicates": 0,
        "events": 0,
        }
    seen_ids = set()
    rows = []

    for file in files:
        with open(file, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.strip() == "":
                    continue
                stats["lines"] += 1

                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    stats["bad_lines"] += 1
                    continue
                if not isinstance(obj, dict):
                    stats["bad_lines"] += 1
                    continue
                if any(is_empty(obj.get(field)) for field in EVENT_FIELDS):
                    stats["bad_lines"] += 1
                    continue
                try:
                    ts = parse_datetime(obj["ts"])
                except ValueError:
                    stats["bad_lines"] += 1
                    continue
                    
                if obj["event_id"] in seen_ids:
                    stats["duplicates"] += 1
                    continue
                seen_ids.add(obj["event_id"])
                rows.append({
                    "event_id": obj["event_id"],
                    "shipment_id": obj["shipment_id"],
                    "type": obj["type"],
                    "ts": ts,
                })

    events = pd.DataFrame(rows, columns=EVENT_FIELDS)
    events = events.sort_values(["ts", "event_id"]).reset_index(drop=True)
    stats["events"] = len(events)
    return events, stats


def delivery_metrics(clean: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """T6. One row per clean shipment: shipment_id, delivered_at, transit_hours, on_time."""
    raise NotImplementedError
