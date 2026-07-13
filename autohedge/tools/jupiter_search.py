"""
Indian stock symbol search helper.

This keeps the existing module name for compatibility while replacing the
crypto token search behavior with NSE/BSE symbol discovery.
"""

import json
from typing import Any

import yfinance as yf
from loguru import logger


def _normalize_result(result: dict[str, Any]) -> dict[str, Any]:
    symbol = result.get("symbol") or result.get("ticker") or ""
    return {
        "symbol": symbol,
        "name": result.get("shortname")
        or result.get("longname")
        or result.get("name")
        or "",
        "exchange": result.get("exchange")
        or result.get("exchangeName")
        or result.get("exchangeTimezoneName")
        or "",
        "type": result.get("quoteType") or result.get("type") or "",
        "currency": result.get("currency") or "",
    }


def _search_yfinance(query: str) -> list[dict[str, Any]]:
    search_cls = getattr(yf, "Search", None)
    if search_cls is None:
        return []

    try:
        search = search_cls(query, max_results=10)
        quotes = getattr(search, "quotes", None)
        if quotes is None and isinstance(search, dict):
            quotes = search.get("quotes", [])
        return [
            _normalize_result(quote)
            for quote in (quotes or [])
            if isinstance(quote, dict) and quote.get("symbol")
        ]
    except Exception as exc:
        logger.debug("yfinance search failed for {}: {}", query, exc)
        return []


def _heuristic_indian_symbols(query: str) -> list[dict[str, Any]]:
    base = query.strip().upper().replace(" ", "")
    candidates: list[dict[str, Any]] = []
    for suffix, exchange in ((".NS", "NSE"), (".BO", "BSE")):
        candidates.append(
            {
                "symbol": f"{base}{suffix}",
                "name": query.strip(),
                "exchange": exchange,
                "type": "EQUITY",
                "currency": "INR",
            }
        )
    return candidates


def search_symbols(query: str) -> str:
    """Search for Indian stock symbols by company name or ticker fragment."""
    if not query or not query.strip():
        logger.warning("search_symbols: query is empty")
        return "[]"

    normalized_query = query.strip()
    results = _search_yfinance(normalized_query)
    if not results:
        results = _heuristic_indian_symbols(normalized_query)

    return json.dumps(results, default=str)


def search_tokens(query: str) -> str:
    """Compatibility alias for search_symbols."""
    return search_symbols(query)
