"""T1–T3: parsing helpers. Rules: TASKS.md and DATASET.md."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
import re

_EMPTY = {"", "-", "n/a", "na", "null", "none"}
_NOISE = re.compile(r"so'm|som|uzs|usd|kzt|\$|\s", re.IGNORECASE)
_CENT = Decimal("0.01")

def parse_amount(value) -> Decimal | None:
    """T1. A money string (or int/Decimal) -> Decimal with exactly 2 decimals, None if empty, ValueError if invalid."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("value is boolian")
    if isinstance(value, int):
        return Decimal(value).quantize(_CENT)
    if isinstance(value, Decimal):
        if not value.is_finite() or value != value.quantize(_CENT):
            raise ValueError(f"bad input amount:  {value}")
        return value.quantize(_CENT)
    if not isinstance(value, str):
        raise ValueError(f"unsupported type: {type(value).__name__}")

    if value.strip().lower() in _EMPTY:
        return None
    s = _NOISE.sub("", value)
    negative = s.startswith("-")
    if negative:
        s = s[1:]


    has_dot = "." in s
    has_comma = "," in s

    if has_dot and has_comma:
        dec = "." if s.rfind(".") > s.rfind(",") else ","
        thou = "," if dec == "." else "."
        int_part, frac = s.rsplit(dec, 1)
    elif has_dot or has_comma:
        sep = "." if has_dot else ","
        after = s.rsplit(sep, 1)[1]
        if s.count(sep) == 1 and re.fullmatch(r"[0-9]{1,2}", after):
            thou = None
            int_part, frac = s.split(sep)
        else:
            thou, int_part, frac = sep, s, ""
    else:
        thou, int_part, frac = None, s, ""


    if thou:
        pattern = r"[0-9]{1,3}(?:" + re.escape(thou) + r"[0-9]{3})*"
    else:
        pattern = r"[0-9]+"
    if not re.fullmatch(pattern, int_part) or (frac and not re.fullmatch(r"[0-9]{1,2}", frac)):
        raise ValueError(f"bad amount: {value!r}")
    if thou:
        int_part = int_part.replace(thou, "")
    result = Decimal(f"{int_part}.{frac or '0'}").quantize(_CENT)
    return -result if negative else result    


def parse_datetime(value) -> dt.datetime | None:
    """T2. Any supported timestamp 
    -> NAIVE datetime in Tashkent local time (UTC+5). 
    None if empty."""
    raise NotImplementedError


def parse_date(value) -> dt.date | None:
    """T2. YYYY-MM-DD, DD.MM.YYYY or MM/DD/YYYY 
    -> date. None if empty."""
    raise NotImplementedError


def parse_weight(value) -> float | None:
    """T3. '1.5', '1,5', '2.25 kg', '1500g' 
    -> kilograms rounded to 3 decimals. None if empty."""
    raise NotImplementedError


def normalize_phone(value) -> str | None:
    """T3. Any Uzbek phone spelling 
    -> '+998XXXXXXXXX', or None if it isn't a valid Uzbek number."""
    raise NotImplementedError
