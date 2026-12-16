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
        raise ValueError("value is boolean")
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



TASHKENT = dt.timezone(dt.timedelta(hours=5))

_DATETIME_FORMATS = [
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",

    "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d %H:%M%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M%z",

    "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M",

    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M",
]
_DATE_FORMATS = ["%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y"]


def parse_datetime(value) -> dt.datetime | None:
    """T2. Any supported timestamp 
    -> NAIVE datetime in Tashkent local time (UTC+5). 
    None if empty."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("unsupported value")
    s = value.strip()
    if s == "":
        return None
    
    if re.fullmatch(r"[0-9]{9,11}", s):
        return dt.datetime.fromtimestamp(int(s), tz=TASHKENT).replace(tzinfo=None)

    for fmt in _DATETIME_FORMATS:
        try:
            result = dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
        if result.tzinfo is not None:
            result = result.astimezone(TASHKENT).replace(tzinfo=None)
        return result

    raise ValueError(f"bad datetime: {value!r}")


def parse_date(value) -> dt.date | None:
    """T2. YYYY-MM-DD, DD.MM.YYYY or MM/DD/YYYY 
    -> date. None if empty."""

    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"unsupported type: {type(value).__name__}")
    s = value.strip()

    if s == "":
        return None
    for fmt in _DATE_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"bad date: {value!r}")


_WEIGHT = re.compile(r"(-?[0-9]+(?:[.,][0-9]+)?)\s*(kg|g)?", re.IGNORECASE)

def parse_weight(value) -> float | None:
    """T3. '1.5', '1,5', '2.25 kg', '1500g' 
    -> kilograms rounded to 3 decimals. None if empty."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"unsupported type: {type(value).__name__}")
    s = value.strip()
    if s == "":
        return None

    m = _WEIGHT.fullmatch(s)
    if m is None:
        raise ValueError(f"bad weight: {value!r}")
    
    number = float(m.group(1).replace(",", "."))
    unit = (m.group(2) or "kg").lower()

    if unit == "g":
        number = number/1000
    return round(number, 3)


def normalize_phone(value) -> str | None:
    """T3. Any Uzbek phone spelling 
    -> '+998XXXXXXXXX', or None if it isn't a valid Uzbek number."""

    if value is None:
        return None
    
    digits = re.sub(r"[^0-9]", "", str(value))

    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    if len(digits) == 9:
        return "+998" + digits
    if len(digits) == 10 and digits.startswith("8"):
        return "+998" + digits[-9:]
    return None