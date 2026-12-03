"""Canonical asset identifiers accepted by the market research workflow."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AssetDefinition(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    asset_class: Literal["crypto", "equity"]
    display_name: str
    aliases: tuple[str, ...] = ()


SUPPORTED_ASSETS: tuple[AssetDefinition, ...] = (
    AssetDefinition(symbol="BTC-USD", asset_class="crypto", display_name="Bitcoin", aliases=("BTC", "BITCOIN")),
    AssetDefinition(symbol="ETH-USD", asset_class="crypto", display_name="Ethereum", aliases=("ETH", "ETHER", "ETHEREUM")),
    AssetDefinition(symbol="GOOGL", asset_class="equity", display_name="Alphabet Class A", aliases=("GOOGLE", "ALPHABET", "GOOGL")),
    AssetDefinition(symbol="NVDA", asset_class="equity", display_name="NVIDIA", aliases=("NVIDIA",)),
    AssetDefinition(symbol="AAPL", asset_class="equity", display_name="Apple", aliases=("APPLE",)),
)

_ALIAS_MAP = {
    alias: asset
    for asset in SUPPORTED_ASSETS
    for alias in (asset.symbol, *asset.aliases)
}


def resolve_asset(value: str) -> AssetDefinition:
    normalized = value.strip().upper()
    try:
        return _ALIAS_MAP[normalized]
    except KeyError as exc:
        supported = ", ".join(asset.symbol for asset in SUPPORTED_ASSETS)
        raise ValueError(f"Unsupported asset '{value}'. Supported symbols: {supported}") from exc
