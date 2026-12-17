"""A few public examples. The hidden tests are many more, on a different dataset. Run:  pytest -q"""
import datetime as dt
from decimal import Decimal

import pytest
from shipfast.cleaning import clean_shipments
import pandas as pd

from shipfast.parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight
import datetime as dt

from shipfast.events import read_events

def test_amount():
    assert parse_amount("1 250,50") == Decimal("1250.50")
    assert parse_amount("$12.50") == Decimal("12.50")
    assert parse_amount("N/A") is None


def test_amount_formats():
    assert parse_amount("125 000") == Decimal("125000.00")
    assert parse_amount("1,250.50") == Decimal("1250.50")
    assert parse_amount("1.250,50") == Decimal("1250.50")
    assert parse_amount("98 000 so'm") == Decimal("98000.00")
    assert parse_amount("12,5") == Decimal("12.50")
    assert parse_amount("125,000") == Decimal("125000.00")
    assert parse_amount("1.250.000") == Decimal("1250000.00")
    assert parse_amount("-5") == Decimal("-5.00")

def test_amount_numbers():
    assert parse_amount(5) == Decimal("5.00")
    assert parse_amount(Decimal("1.5")) == Decimal("1.50")

def test_amount_empty():
    assert parse_amount(None) is None
    assert parse_amount("") is None
    assert parse_amount("   ") is None
    assert parse_amount("-") is None
    assert parse_amount("null") is None

def test_amount_invalid():
    with pytest.raises(ValueError):
        parse_amount("abc")
    with pytest.raises(ValueError):
        parse_amount("1,2345")
    with pytest.raises(ValueError):
        parse_amount("12.345,678")
    with pytest.raises(ValueError):
        parse_amount(True)


def test_datetime():
    assert parse_datetime("03.11.2026 14:22") == dt.datetime(2026, 11, 3, 14, 22)
    assert parse_datetime("2026-11-03T09:22:05Z") == dt.datetime(2026, 11, 3, 14, 22, 5)
    assert parse_date("11/05/2026") == dt.date(2026, 11, 5)

def test_datetime_formats():
    assert parse_datetime("2026-11-03 09:22") == dt.datetime(2026, 11, 3, 9, 22)
    assert parse_datetime("2026-11-03T09:22:05") == dt.datetime(2026, 11, 3, 9, 22, 5)
    assert parse_datetime("11/05/2026 08:00:01") == dt.datetime(2026, 11, 5, 8, 0, 1)
    assert parse_datetime("  03.11.2026 14:22  ") == dt.datetime(2026, 11, 3, 14, 22)


def test_datetime_timezones():
    assert parse_datetime("2026-11-03T09:22:05+03:00") == dt.datetime(2026, 11, 3, 11, 22, 5)
    assert parse_datetime("2026-11-03T09:22:05+05:00") == dt.datetime(2026, 11, 3, 9, 22, 5)
    assert parse_datetime("2026-11-03T23:30:00Z") == dt.datetime(2026, 11, 4, 4, 30)
    assert parse_datetime("1795879181") == dt.datetime(2026, 11, 28, 20, 19, 41)


def test_datetime_empty_and_invalid():
    assert parse_datetime(None) is None
    assert parse_datetime("  ") is None
    with pytest.raises(ValueError):
        parse_datetime("31.11.2026 10:00")
    with pytest.raises(ValueError):
        parse_datetime("2026-11-03")
    with pytest.raises(ValueError):
        parse_datetime("yesterday")
    with pytest.raises(ValueError):
        parse_datetime("12345678")


def test_date():
    assert parse_date("2026-12-02") == dt.date(2026, 12, 2)
    assert parse_date("05.11.2026") == dt.date(2026, 11, 5)
    assert parse_date("") is None
    with pytest.raises(ValueError):
        parse_date("32.11.2026")
    with pytest.raises(ValueError):
        parse_date("soon")

def test_phone_and_weight():
    assert normalize_phone("90-123-45-67") == "+998901234567"
    assert parse_weight("1500g") == 1.5
    assert parse_weight("1.5") == 1.5
    assert parse_weight("1,5") == 1.5
    assert parse_weight("2.25 kg") == 2.25
    assert parse_weight("0.7KG") == 0.7
    assert parse_weight("11361g") == 11.361
    assert parse_weight("-2") == -2.0
    assert parse_weight("") is None
    assert parse_weight(None) is None
    with pytest.raises(ValueError):
        parse_weight("heavy")
    with pytest.raises(ValueError):
        parse_weight("1.5 kilo")

    assert normalize_phone("+998 90 123 45 67") == "+998901234567"
    assert normalize_phone("8 90 123-45-67") == "+998901234567"
    assert normalize_phone("(90) 123 4567") == "+998901234567"
    assert normalize_phone("n/a") is None
    assert normalize_phone("") is None
    assert normalize_phone("12345") is None
    assert normalize_phone("+7 701 123 4567") is None 


#  clean shipment tests
CARRIERS = [{"code": "SWF", "name": "Swift"}]
CITIES = {"Tashkent": ["toshkent"], "Bukhara": ["buxoro"]}


def make_row(**changes):
    row = {"shipment_id": "SF-1", "customer_phone": "90 123 45 67", "carrier_code": " swf ",
           "origin_city": "Toshkent", "dest_city": "BUXORO", "created_at": "2026-11-03 10:00",
           "promised_date": "", "weight_kg": "1,5", "cost": "100", "currency": " uzs ",
           "status": " Delivered ", "updated_at": "2026-11-03 10:00:00"}
    row.update(changes)
    return row


def run(rows):
    return clean_shipments(pd.DataFrame(rows, dtype=str), CARRIERS, CITIES)


def test_clean_row():
    clean, rejects = run([make_row()])
    assert len(clean) == 1
    assert len(rejects) == 0
    assert clean.iloc[0]["carrier_code"] == "SWF"
    assert clean.iloc[0]["origin_city"] == "Tashkent"
    assert clean.iloc[0]["status"] == "delivered"


def test_missing_id():
    clean, rejects = run([make_row(shipment_id="  ")])
    assert len(clean) == 0
    assert rejects.iloc[0]["reason"] == "MISSING_ID"


def test_latest_version_wins():
    clean, rejects = run([make_row(status="created", updated_at="2026-11-05 10:00:00"),
                          make_row(status="delivered", updated_at="2026-11-04 10:00:00")])
    assert len(clean) == 1
    assert clean.iloc[0]["status"] == "created"


def test_reject_reasons():
    _, rejects = run([make_row(shipment_id="A", created_at=""),
                      make_row(shipment_id="B", weight_kg="0"),
                      make_row(shipment_id="C", cost="-5"),
                      make_row(shipment_id="D", carrier_code="XXX")])
    assert list(rejects["reason"]) == ["BAD_DATE", "BAD_WEIGHT", "BAD_COST", "UNKNOWN_CARRIER"]


# events

def write(folder, name, lines):
    (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_read_events(tmp_path):
    write(tmp_path, "2026-11-01.jsonl", [
        '{"event_id": "E1", "shipment_id": "SF-1", "type": "picked_up", "ts": "2026-11-01T10:00:00+03:00"}',
        '',
        '{"event_id": "E2", "shipment_id": "SF-1", "type": "deliv',
        '[1, 2, 3]',
        '{"event_id": "E3", "shipment_id": "SF-1", "type": "delivered"}',
        '{"event_id": "E4", "shipment_id": "", "type": "delivered", "ts": "2026-11-01T10:00:00Z"}',
        '{"event_id": "E5", "shipment_id": "SF-1", "type": "delivered", "ts": "yesterday"}',
    ])
    write(tmp_path, "2026-11-02.jsonl", [
        '{"event_id": "E1", "shipment_id": "SF-1", "type": "picked_up", "ts": "2026-11-02T10:00:00Z"}',
        '{"event_id": "E6", "shipment_id": "SF-2", "type": "delivered", "ts": "2026-11-01T05:00:00Z"}',
    ])
    write(tmp_path, "notes.txt", ["not an event file"])

    events, stats = read_events(tmp_path)

    assert stats == {"files": 2, "lines": 8, "bad_lines": 5, "duplicates": 1, "events": 2}
    assert list(events["event_id"]) == ["E6", "E1"]
    assert events.iloc[0]["ts"] == dt.datetime(2026, 11, 1, 10, 0)
    assert events.iloc[1]["ts"] == dt.datetime(2026, 11, 1, 12, 0)


#  metrics

import datetime as dt

import pandas as pd

from shipfast.events import delivery_metrics


def test_delivery_metrics():
    created = dt.datetime(2026, 11, 1, 10, 0)
    clean = pd.DataFrame([
        {"shipment_id": "SF-2", "created_at": created, "promised_date": dt.date(2026, 11, 2), "status": "in_transit"},
        {"shipment_id": "SF-1", "created_at": created, "promised_date": dt.date(2026, 11, 1), "status": "delivered"},
        {"shipment_id": "SF-3", "created_at": created, "promised_date": dt.date(2026, 11, 5), "status": "cancelled"},
        {"shipment_id": "SF-4", "created_at": created, "promised_date": None, "status": "delivered"},
    ])
    events = pd.DataFrame([
        {"event_id": "E1", "shipment_id": "SF-1", "type": "delivered", "ts": dt.datetime(2026, 11, 1, 9, 0)},
        {"event_id": "E2", "shipment_id": "SF-1", "type": "delivered", "ts": dt.datetime(2026, 11, 2, 11, 20)},
        {"event_id": "E3", "shipment_id": "SF-1", "type": "delivered", "ts": dt.datetime(2026, 11, 3, 8, 0)},
        {"event_id": "E4", "shipment_id": "SF-2", "type": "delivered", "ts": dt.datetime(2026, 11, 1, 22, 0)},
        {"event_id": "E5", "shipment_id": "SF-3", "type": "delivered", "ts": dt.datetime(2026, 11, 2, 10, 0)},
        {"event_id": "E6", "shipment_id": "SF-4", "type": "delivered", "ts": dt.datetime(2026, 11, 1, 12, 0)},
    ])

    m = delivery_metrics(clean, events)
    assert list(m["shipment_id"]) == ["SF-1", "SF-2", "SF-3", "SF-4"]

    sf1, sf2, sf3, sf4 = m.iloc[0], m.iloc[1], m.iloc[2], m.iloc[3]
    assert sf1["delivered_at"] == dt.datetime(2026, 11, 2, 11, 20)
    assert sf1["transit_hours"] == 25.33
    assert sf1["on_time"] is False
    assert sf2["on_time"] is True
    assert sf3["delivered_at"] is None
    assert sf4["on_time"] is None