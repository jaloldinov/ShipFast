"""T10: the pipeline.

    python -m shipfast.main --data data --out out --api-url http://localhost:8000 --api-key dev-key [--dsn ...]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path
from time import strftime

from _pytest.stash import D
import pandas as pd

from shipfast import events
from shipfast.api import ApiClient
from shipfast.cleaning import clean_shipments, load_reference, read_shipments
from shipfast.events import delivery_metrics, read_events
from shipfast.load import load_shipments
from shipfast.report import carrier_report


def formatting_value(value, decimals=None) -> str:
    if value is None:
        return ""

    if isinstance(value, bool):
        return "true" if value else "false"
    
    if isinstance(value, dt.datetime):
        if pd.isna(value):
            return ""
        return value.strftime("%Y-%m-%d %H:%M:%S")
    
    if isinstance(value, dt.date):
        return strftime("%Y-%m-%d")
    
    if isinstance(value, float) and pd.isna(value):
        return ""
    
    if decimals is not None:
        return f"{value:.{decimals}f}"
    return str(value)


def write_csv(df: pd.DataFrame, path: Path, decimals: dict) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(df.columns)

        for record in df.to_dict("records"):
            writer.writerow([formatting_value(record[col], decimals.get(col)) for col in df.columns])



def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--api-url", required=True)
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--dsn", help="optional: also load the clean shipments into PostgreSQL")
    a = ap.parse_args(argv)

    data = Path(a.data)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    carriers, cities = load_reference(data)
    raw = read_shipments(data/"shipments.csv")
    clean, rejects = clean_shipments(raw, carriers, cities)

    events, event_stats = read_events(data/"events")
    metrics = delivery_metrics(clean, events)

    api = ApiClient(a.api_url, a.api_key)
    report = carrier_report(clean, metrics, carriers, api.get_rate)

    customers = api.get_all_customers()

    if a.dsn:
        load_shipments(clean, a.dsn)
        

    write_csv(clean, out / "clean_shipments.csv", {"weight_kg": 3, "cost": 2})
    write_csv(rejects, out / "rejects.csv", {})
    write_csv(metrics, out / "delivery_metrics.csv", {"transit_hours": 2})
    write_csv(report, out / "carrier_report.csv",
              {"on_time_rate": 4, "avg_transit_hours": 2, "revenue_usd": 2})

    summary = {
        "rows_read": len(raw),
        "clean": len(clean),
        "rejected": len(rejects),
        "rejects_by_reason": {reason: int(n) for reason, n in rejects["reason"].value_counts().items()},
        "events": event_stats,
        "customers": len(customers),
    }
    with open(out / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"done: {len(clean)} clean, {len(rejects)} rejected -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
