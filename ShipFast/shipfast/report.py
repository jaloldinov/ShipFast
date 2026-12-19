"""T8: carrier report."""
from __future__ import annotations

import pandas as pd

REPORT_COLUMNS = ["carrier_code", "carrier_name", "shipments", "delivered", "on_time_rate",
                  "avg_transit_hours", "revenue_usd"]


def carrier_report(clean: pd.DataFrame, metrics: pd.DataFrame, carriers: list[dict], get_rate) -> pd.DataFrame:
    """T8. One row per carrier in carriers.json, sorted by carrier_code. get_rate(date, currency) -> float."""
    data = clean.merge(metrics[["shipment_id", "delivered_at", "transit_hours", "on_time"]], on="shipment_id", how="left")

    data = data.loc[data["status"] != "cancelled"]

    rows = []
    for carrier in sorted(carriers, key=lambda c: c["code"]):
        code = carrier["code"]
        group = data.loc[data["carrier_code"] == code]
        delivered = group.loc[group["delivered_at"].notna()]
        judged = group["on_time"].dropna()

        on_time_rate = None
        if len(judged) > 0:
            on_time_rate = round(float((judged==True).sum())/len(judged), 4)

        avg_transit_hours = None
        if len(delivered) > 0:
            avg_transit_hours = round(float(delivered["transit_hours"].astype(float).mean()), 2)

        revenue = 0.0
        for ship in group.to_dict("records"):
            rate = get_rate(ship["created_at"].date(), ship["currency"])
            revenue += float(ship["cost"]) / rate

        rows.append({
            "carrier_code": code,
            "carrier_name": carrier["name"],
            "shipments": len(group),
            "delivered": len(delivered),
            "on_time_rate": on_time_rate,
            "avg_transit_hours": avg_transit_hours,
            "revenue_usd": round(revenue, 2),
        })

    return pd.DataFrame(rows, columns=REPORT_COLUMNS, dtype=object)
