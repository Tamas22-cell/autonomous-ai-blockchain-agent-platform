"""Validated, provider-neutral market data schemas."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

AssetClass = Literal["crypto", "equity"]


class OHLCV(BaseModel):
    model_config = ConfigDict(frozen=True)

    timestamp: datetime
    open: Decimal = Field(gt=0)
    high: Decimal = Field(gt=0)
    low: Decimal = Field(gt=0)
    close: Decimal = Field(gt=0)
    volume: Decimal = Field(ge=0)

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(timezone.utc)


class MarketSnapshot(BaseModel):
    """A single provider quote with explicit provenance and freshness metadata."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(min_length=1, max_length=24)
    asset_class: AssetClass
    price: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=8)
    as_of: datetime
    fetched_at: datetime
    source: str = Field(min_length=1, max_length=80)
    delayed: bool = False
    stale_after_seconds: int = Field(default=300, ge=1, le=86_400)
    candles: tuple[OHLCV, ...] = ()

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("as_of", "fetched_at")
    @classmethod
    def timestamps_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("market timestamps must include a timezone")
        return value.astimezone(timezone.utc)

    def is_stale(self, *, now: datetime | None = None) -> bool:
        checked_at = now or datetime.now(timezone.utc)
        if checked_at.tzinfo is None or checked_at.utcoffset() is None:
            raise ValueError("now must include a timezone")
        age = (checked_at.astimezone(timezone.utc) - self.as_of).total_seconds()
        return age > self.stale_after_seconds
