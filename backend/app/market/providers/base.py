"""Provider interface shared by crypto and equity data adapters."""

from typing import Protocol

from backend.app.market.schemas import MarketSnapshot


class MarketDataProvider(Protocol):
    name: str

    async def get_snapshot(self, symbol: str) -> MarketSnapshot:
        """Return one normalized quote or raise a provider-specific exception."""
        ...
