"""Small, testable client for the CoinGecko Demo API."""
from __future__ import annotations

import time
from typing import Any

import requests

from config import API_BASE_URL, API_KEY, CACHE_SECONDS, REQUEST_TIMEOUT


class CryptoAPIError(Exception):
    """Safe, user-facing API error (never includes credentials)."""


class CryptoService:
    def __init__(self, api_key: str | None = API_KEY, session: Any = None):
        self.api_key = api_key
        self.session = session or requests.Session()
        self._cache: dict[tuple, tuple[float, Any]] = {}

    def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> Any:
        if not self.api_key:
            raise CryptoAPIError("API key is missing. Add COINGECKO_API_KEY to your .env file.")
        key = (endpoint, tuple(sorted((params or {}).items())))
        cached = self._cache.get(key)
        if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
            return cached[1]
        try:
            response = self.session.get(
                f"{API_BASE_URL}{endpoint}", params=params,
                headers={"x-cg-demo-api-key": self.api_key}, timeout=REQUEST_TIMEOUT,
            )
        except requests.Timeout as exc:
            raise CryptoAPIError("The CoinGecko request timed out. Please try again.") from exc
        except requests.ConnectionError as exc:
            raise CryptoAPIError("Could not connect to CoinGecko. Check your internet connection.") from exc
        except requests.RequestException as exc:
            raise CryptoAPIError("Could not complete the CoinGecko request.") from exc

        if response.status_code == 401 or response.status_code == 403:
            raise CryptoAPIError("CoinGecko rejected the API key. Check your Demo API key.")
        if response.status_code == 429:
            raise CryptoAPIError("CoinGecko rate limit reached. Please wait a moment and try again.")
        if response.status_code >= 500:
            raise CryptoAPIError("CoinGecko is temporarily unavailable. Please try again later.")
        if not response.ok:
            raise CryptoAPIError(f"CoinGecko returned an unexpected error (HTTP {response.status_code}).")
        try:
            data = response.json()
        except (ValueError, requests.JSONDecodeError) as exc:
            raise CryptoAPIError("CoinGecko returned an unreadable response.") from exc
        self._cache[key] = (time.monotonic(), data)
        return data

    def get_markets(self, coin_ids: list[str], currency: str = "usd") -> list[dict[str, Any]]:
        if not coin_ids:
            return []
        data = self._get("/coins/markets", {
            "vs_currency": currency.lower(), "ids": ",".join(coin_ids),
            "order": "market_cap_desc", "per_page": len(coin_ids), "page": 1,
            "price_change_percentage": "24h",
        })
        if not isinstance(data, list):
            raise CryptoAPIError("CoinGecko returned unexpected market data.")
        return data

    def search_coins(self, query: str) -> list[dict[str, Any]]:
        query = query.strip()
        if not query:
            return []
        data = self._get("/search", {"query": query})
        if not isinstance(data, dict) or not isinstance(data.get("coins"), list):
            raise CryptoAPIError("CoinGecko returned unexpected search data.")
        return data["coins"]

    def get_prices(self, coin_ids: list[str]) -> dict[str, dict[str, Any]]:
        """Return actual USD and INR quotes from the simple price endpoint."""
        if not coin_ids:
            return {}
        data = self._get("/simple/price", {
            "ids": ",".join(coin_ids), "vs_currencies": "usd,inr",
            "include_market_cap": "true", "include_24hr_vol": "true",
            "include_24hr_change": "true",
        })
        if not isinstance(data, dict):
            raise CryptoAPIError("CoinGecko returned unexpected price data.")
        return data
