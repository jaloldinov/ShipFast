"""T7: client for the ShipFast partner API (mock_api/server.py)."""
from __future__ import annotations

import datetime as dt
import re
import time

from numpy import base_repr, heaviside
from pandas.core import base
import requests  # noqa: F401

RETRY_STATUSES = {429, 500, 502, 503, 504}

class ApiError(Exception):
    """Raised for API failures. `status` is the HTTP status code, or None for a timeout/connection error."""

    def __init__(self, status, message=""):
        super().__init__(f"API error {status}: {message}")
        self.status = status


class ApiClient:
    def __init__(self, base_url, api_key, timeout=2.0, max_retries=4, backoff=0.5, sleep=time.sleep):
        """Keep every argument. Always wait with self.sleep (never time.sleep directly): tests replace it."""

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff
        self.sleep = sleep
        self._rate_cache = {}

    def get_json(self, path, params=None):
        """GET base_url + path with retries. Returns the parsed JSON body."""
        url = self.base_url + path
        headers = {"X-API-Key": self.api_key}
        status = None

        for attemp in range(self.max_retries + 1):
            wait = self.backoff * 2 ** attemp
            try:
                response = requests.get(url, params=params, headers=headers, timeout=self.timeout)
            except (requests.Timeout, requests.ConnectionError):
                status = None
            else:
                status = response.status_code
                if status == 200:
                    return response.json()
                if status not in RETRY_STATUSES:
                    raise ApiError(status, response.text)
                retry_after = response.headers.get("Retry-After")
                if retry_after is not None:
                    wait = float(retry_after)

            if attemp < self.max_retries:
                self.sleep(wait)

        raise ApiError(status, f"failed after {self.max_retries} retries")


    def get_rates(self, day: dt.date) -> dict:
        """Rates for `day` (or the closest earlier day that has rates, at most 7 days back). Cached."""
        for days_back in range(8):
            d = day - dt.timedelta(days=days_back)
            if d not in self._rate_cache:
                try:
                    self._rate_cache[d] = self.get_json("rates", {"date": d.isoformat()})["rates"]
                except ApiError as er:
                    if er.status != 404:
                        raise
                    self._rate_cache[d] = None
            if self._rate_cache[d] is not None:
                return self._rate_cache[d]
        raise ApiError(404, f"no rate found for {day} or 7 days before")
        # raise NotImplementedError

    def get_rate(self, day: dt.date, currency: str) -> float:
        """Units of `currency` per 1 USD on `day`. USD is always 1.0 (no request)."""
        if currency == "USD":
            return 1.0
        return float(self.get_rates(day)[currency])

    def get_all_customers(self) -> list:
        """Every customer, following next_page until it is null."""
        customers = []
        page = 1

        while page is not None:
            body = self.get_json("/customers", {"page": page})
            customers.extend(body["items"])
            page = body["next_page"]
        return customers

