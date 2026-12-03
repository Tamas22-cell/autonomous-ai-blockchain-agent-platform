"""Twelve Data REST adapter for US equities and major crypto pairs."""

import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from backend.app.market.assets import resolve_asset
from backend.app.market.schemas import MarketSnapshot


class MarketDataProviderError(RuntimeError):
    """Raised when a market data provider cannot return a valid quote."""


class TwelveDataProvider:
    name = "Twelve Data"
    base_url = "https://api.twelvedata.com"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 10.0):
        self.api_key = api_key or os.getenv("TWELVE_DATA_API_KEY")
        if not self.api_key:
            raise ValueError("TWELVE_DATA_API_KEY is required")
        self.timeout_seconds = timeout_seconds

    async def get_snapshot(self, symbol: str) -> MarketSnapshot:
        asset = resolve_asset(symbol)
        provider_symbol = asset.symbol.replace("-", "/")
        params = {
            "symbol": provider_symbol,
            "interval": "1min",
            "outputsize": 1,
            "timezone": "UTC",
        }
        headers = {"Authorization": f"apikey {self.api_key}"}

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.get(
                    f"{self.base_url}/time_series", params=params, headers=headers
                )
                response.raise_for_status()
                payload: dict[str, Any] = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise MarketDataProviderError("Twelve Data request failed") from exc

        if payload.get("status") == "error" or not payload.get("values"):
            provider_message = payload.get("message", "No quote returned")
            raise MarketDataProviderError(f"Twelve Data: {provider_message}")

        try:
            latest = payload["values"][0]
            # timezone=UTC is requested above; the provider returns a naive
            # timestamp string for this timezone parameter.
            as_of = datetime.fromisoformat(latest["datetime"])
            if as_of.tzinfo is None:
                as_of = as_of.replace(tzinfo=timezone.utc)
            price = Decimal(str(latest["close"]))
            currency = payload["meta"]["currency"]
        except (KeyError, TypeError, InvalidOperation, ValueError) as exc:
            raise MarketDataProviderError("Twelve Data returned an invalid quote") from exc

        return MarketSnapshot(
            symbol=asset.symbol,
            asset_class=asset.asset_class,
            price=price,
            currency=currency,
            as_of=as_of,
            fetched_at=datetime.now(timezone.utc),
            source=self.name,
            delayed=False,
            stale_after_seconds=300,
        )
