"""T4: shipment cleaning."""
from __future__ import annotations

import json
import pathlib

import pandas as pd

from .parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight  # noqa: F401

CLEAN_COLUMNS = ["shipment_id", "customer_phone", "carrier_code", "origin_city", "dest_city", "created_at",
                 "promised_date", "weight_kg", "cost", "currency", "status", "updated_at"]


def load_reference(data_dir) -> tuple[list[dict], dict]:
    """Given: returns (carriers, cities) from carriers.json and cities.json."""
    d = pathlib.Path(data_dir)
    carriers = json.loads((d / "carriers.json").read_text(encoding="utf-8"))["carriers"]
    cities = json.loads((d / "cities.json").read_text(encoding="utf-8"))
    return carriers, cities


def read_shipments(path) -> pd.DataFrame:
    """Given: every column as a string, empty cells as "" (not NaN)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")

REJECT_COLUMNS = ["row", "shipment_id", "reason"]
VALID_STATUSES = {"created", "in_transit", "delivered", "cancelled", "lost"}

def normalize_status(text: str) -> str:
    s = text.strip().lower().replace("-", "_").replace(" ", "_")

    if s == "canceled":
        return "cancelled"
    return s
 
def city_looking(cities: dict) -> dict:
    lookup = {}

    for canonical, aliases in cities.items():
        lookup[canonical.strip().casefold()] = canonical
        for alias in aliases:
            lookup[alias.strip().casefold()] = canonical
    return lookup


def row_checker(rec: dict, carrier_codes: set, city_lookup: dict):
    try:
        created_at = parse_datetime(rec["created_at"])
        promised_date = parse_date(rec["promised_date"])
    except ValueError:
        return "BAD_DATE"
    if created_at is None:
        return "BAD_DATE"

    try:
        weight = parse_weight(rec["weight_kg"])
    except ValueError:
        return "BAD_WEIGHT"
    if weight is None or weight <= 0:
        return "BAD_WEIGHT"

    try:
        cost = parse_amount(rec["cost"])
    except ValueError:
        return "BAD_COST"
    if cost is None or cost <= 0:
        return "BAD_COST"


    carrier = rec["carrier_code"].strip().upper()
    if carrier not in carrier_codes:
        return "UNKNOWN_CARRIER"

    origin = city_lookup.get(rec["origin_city"].strip().casefold())
    destination = city_lookup.get(rec["dest_city"].strip().casefold())
    if origin is None or destination is None:
        return "UNKNOWN_CITY"
    
    status = normalize_status(rec["status"])
    if status not in VALID_STATUSES:
        return "BAD_STATUS"

    return {
        "shipment_id": rec["sid"],
        "customer_phone": normalize_phone(rec["customer_phone"]),
        "carrier_code": carrier,
        "origin_city": origin,
        "dest_city": destination,
        "created_at": created_at,
        "promised_date": promised_date,
        "weight_kg": weight,
        "cost": cost,
        "currency": rec["currency"].strip().upper(),
        "status": status,
        "updated_at": rec["upd"],
    }

def clean_shipments(raw: pd.DataFrame, carriers: list[dict], cities: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """T4. Returns (clean, rejects). See TASKS.md for the exact rules, columns and order."""

    carrier_codes = {c["code"].strip().upper() for c in carriers}
    city_lookup = city_looking(cities)

    df = raw.copy()
    df["row"] = range(1, len(df) + 1)
    df["sid"] = df["shipment_id"].str.strip()

    rejects = []
    for row in df.loc[df["sid"]== "", "row"]:
        rejects.append({
            "row": row,
            "shipment_id": "",
            "reason": "MISSING_ID",
        })

    df = df.loc[df["sid"] != ""].copy()
    df["upd"] = df["updated_at"].map(parse_datetime)
    latest = df.sort_values(["sid", "upd", "row"]).drop_duplicates(subset="sid", keep="last")

    clean_rows = []
    for rec in latest.to_dict("records"):
        result = row_checker(rec, carrier_codes, city_lookup)
        if isinstance(result, str):
            rejects.append({
                "row": rec["row"],
                "shipment_id": rec["sid"],
                "reason": result,
            })
        else:
            clean_rows.append(result)
        
    clean = pd.DataFrame(clean_rows, columns=CLEAN_COLUMNS, dtype=object)
    clean = clean.sort_values("shipment_id").reset_index(drop=True)
    rejects = pd.DataFrame(rejects, columns=REJECT_COLUMNS)
    rejects = rejects.sort_values("row").reset_index(drop=True)

    return clean, rejects

