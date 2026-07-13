"""
Indian stock price helper.

This keeps the existing module name for compatibility while replacing token
pricing with NSE/BSE equity price lookup.
"""

import json
from typing import Any, List, Union

import yfinance as yf
from loguru import logger


def _to_symbols(ids: Union[str, List[str]]) -> list[str]:
    if isinstance(ids, list):
        items = ids
    else:
        items = [part.strip() for part in ids.split(",")]
    return [item.strip().upper() for item in items if item and item.strip()]


def _price_payload(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(symbol)
    fast_info = getattr(ticker, "fast_info", {}) or {}

    def _extract(mapping: Any, *keys: str) -> Any:
        if isinstance(mapping, dict):
            for key in keys:
                if key in mapping and mapping[key] is not None:
                    return mapping[key]
        return None

    price = _extract(fast_info, "lastPrice", "last_price")
    if price is None:
        try:
            history = ticker.history(period="1d", interval="1m")
            if history is not None and not history.empty:
                price = float(history["Close"].dropna().iloc[-1])
        except Exception:
            price = None

    info = {}
    try:
        info = ticker.info or {}
    except Exception:
        info = {}

    day_high = _extract(fast_info, "dayHigh", "day_high")
    day_low = _extract(fast_info, "dayLow", "day_low")
    previous_close = _extract(
        fast_info, "previousClose", "previous_close"
    )
    volume = _extract(fast_info, "volume")

    change = None
    change_percent = None
    if price is not None and previous_close:
        change = float(price) - float(previous_close)
        if float(previous_close):
            change_percent = (change / float(previous_close)) * 100

    return {
        "symbol": symbol,
        "ltp": price,
        "currency": info.get("currency", "INR"),
        "previous_close": previous_close,
        "day_high": day_high,
        "day_low": day_low,
        "volume": volume,
        "change": change,
        "change_percent": change_percent,
        "market_cap": info.get("marketCap"),
        "exchange": info.get("exchange"),
    }


def get_stock_price(ids: Union[str, List[str]]) -> str:
    """Get live or latest available Indian equity prices for one or more symbols."""
    symbols = _to_symbols(ids)
    if not symbols:
        logger.warning("get_stock_price: ids is empty")
        return "{}"

    out: dict[str, Any] = {}
    for symbol in symbols:
        try:
            out[symbol] = _price_payload(symbol)
        except Exception as exc:
            logger.error("get_stock_price failed for {}: {}", symbol, exc)
            out[symbol] = {"symbol": symbol, "error": str(exc)}

    return json.dumps(out, default=str)


def get_token_price(ids: Union[str, List[str]]) -> str:
    """Compatibility alias for get_stock_price."""
    return get_stock_price(ids)
