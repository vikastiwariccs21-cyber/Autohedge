"""
Angel One SmartAPI broker helpers for Indian equities.

The module name is kept for compatibility with the existing package layout,
but the implementation is now stock-market focused.
"""

import json
import os
from typing import Any

from loguru import logger

try:
    from SmartApi import SmartConnect
except Exception:  # pragma: no cover - optional dependency during startup
    SmartConnect = None

try:
    import pyotp
except Exception:  # pragma: no cover - optional dependency during startup
    pyotp = None


def _get_env_value(*names: str, required: bool = False) -> str | None:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    if required:
        raise ValueError(f"Missing required environment variable: {names[0]}")
    return None


def _build_client(access_token: str | None = None) -> Any:
    if SmartConnect is None:
        raise ImportError(
            "smartapi-python is required for Angel One broker support"
        )

    api_key = _get_env_value("ANGEL_ONE_API_KEY", required=True)
    client = SmartConnect(api_key=api_key)

    token = access_token or _get_env_value(
        "ANGEL_ONE_ACCESS_TOKEN", "ANGEL_ONE_JWT_TOKEN"
    )
    if token:
        setter = getattr(client, "setAccessToken", None)
        if callable(setter):
            setter(token)

    refresh_token_value = _get_env_value("ANGEL_ONE_REFRESH_TOKEN")
    if refresh_token_value:
        setter = getattr(client, "setRefreshToken", None)
        if callable(setter):
            setter(refresh_token_value)

    feed_token = _get_env_value("ANGEL_ONE_FEED_TOKEN")
    if feed_token:
        setter = getattr(client, "setFeedToken", None)
        if callable(setter):
            setter(feed_token)

    return client


def _totp_value() -> str:
    configured = _get_env_value("ANGEL_ONE_TOTP")
    if configured:
        return configured

    secret = _get_env_value("ANGEL_ONE_TOTP_SECRET")
    if not secret:
        raise ValueError(
            "ANGEL_ONE_TOTP or ANGEL_ONE_TOTP_SECRET is required for login"
        )
    if pyotp is None:
        raise ImportError("pyotp is required to generate Angel One TOTP codes")
    return pyotp.TOTP(secret).now()


def _call_client(client: Any, *method_names: str, **kwargs: Any) -> Any:
    for method_name in method_names:
        method = getattr(client, method_name, None)
        if callable(method):
            return method(**kwargs) if kwargs else method()
    raise AttributeError(
        f"None of the broker methods exist: {', '.join(method_names)}"
    )


def _order_payload(
    *,
    transaction_type: str,
    trading_symbol: str,
    symbol_token: str,
    quantity: int,
    exchange: str,
    variety: str,
    product_type: str,
    order_type: str,
    duration: str,
    price: float | None = None,
    trigger_price: float | None = None,
    squareoff: float | None = None,
    stoploss: float | None = None,
    trailing_stop_loss: float | None = None,
) -> dict[str, Any]:
    if not trading_symbol or not trading_symbol.strip():
        raise ValueError("trading_symbol is required")
    if not symbol_token or not symbol_token.strip():
        raise ValueError("symbol_token is required")
    if quantity <= 0:
        raise ValueError("quantity must be greater than zero")

    payload: dict[str, Any] = {
        "variety": variety,
        "tradingsymbol": trading_symbol.strip(),
        "symboltoken": symbol_token.strip(),
        "transactiontype": transaction_type.upper(),
        "exchange": exchange.strip(),
        "ordertype": order_type.upper(),
        "producttype": product_type.upper(),
        "duration": duration.upper(),
        "price": price if price is not None else 0,
        "squareoff": squareoff if squareoff is not None else 0,
        "stoploss": stoploss if stoploss is not None else 0,
        "quantity": int(quantity),
    }
    if trigger_price is not None:
        payload["triggerprice"] = trigger_price
    if trailing_stop_loss is not None:
        payload["trailingStopLoss"] = trailing_stop_loss
    return payload


def login() -> str:
    """Create an Angel One session and return broker tokens as JSON."""
    client_code = _get_env_value("ANGEL_ONE_CLIENT_CODE", required=True)
    password = _get_env_value("ANGEL_ONE_PASSWORD", required=True)
    client = _build_client()

    response = _call_client(
        client,
        "generateSession",
        clientcode=client_code,
        password=password,
        totp=_totp_value(),
    )
    return json.dumps(response, default=str)


def refresh_token(refresh_token: str | None = None) -> str:
    """Refresh the Angel One session token."""
    client = _build_client()
    token = refresh_token or _get_env_value("ANGEL_ONE_REFRESH_TOKEN")
    if not token:
        raise ValueError("refresh_token is required")
    response = _call_client(
        client,
        "generateToken",
        "refreshToken",
        refreshToken=token,
    )
    return json.dumps(response, default=str)


def buy(
    trading_symbol: str,
    symbol_token: str,
    quantity: int,
    *,
    exchange: str = "NSE",
    variety: str = "NORMAL",
    product_type: str = "INTRADAY",
    order_type: str = "MARKET",
    duration: str = "DAY",
    price: float | None = None,
    trigger_price: float | None = None,
    squareoff: float | None = None,
    stoploss: float | None = None,
    trailing_stop_loss: float | None = None,
    access_token: str | None = None,
) -> str:
    """Place a buy order for an Indian equity instrument."""
    client = _build_client(access_token)
    payload = _order_payload(
        transaction_type="BUY",
        trading_symbol=trading_symbol,
        symbol_token=symbol_token,
        quantity=quantity,
        exchange=exchange,
        variety=variety,
        product_type=product_type,
        order_type=order_type,
        duration=duration,
        price=price,
        trigger_price=trigger_price,
        squareoff=squareoff,
        stoploss=stoploss,
        trailing_stop_loss=trailing_stop_loss,
    )
    response = _call_client(client, "placeOrder", **payload)
    return json.dumps(response, default=str)


def sell(
    trading_symbol: str,
    symbol_token: str,
    quantity: int,
    *,
    exchange: str = "NSE",
    variety: str = "NORMAL",
    product_type: str = "INTRADAY",
    order_type: str = "MARKET",
    duration: str = "DAY",
    price: float | None = None,
    trigger_price: float | None = None,
    squareoff: float | None = None,
    stoploss: float | None = None,
    trailing_stop_loss: float | None = None,
    access_token: str | None = None,
) -> str:
    """Place a sell order for an Indian equity instrument."""
    client = _build_client(access_token)
    payload = _order_payload(
        transaction_type="SELL",
        trading_symbol=trading_symbol,
        symbol_token=symbol_token,
        quantity=quantity,
        exchange=exchange,
        variety=variety,
        product_type=product_type,
        order_type=order_type,
        duration=duration,
        price=price,
        trigger_price=trigger_price,
        squareoff=squareoff,
        stoploss=stoploss,
        trailing_stop_loss=trailing_stop_loss,
    )
    response = _call_client(client, "placeOrder", **payload)
    return json.dumps(response, default=str)


def modify(
    order_id: str,
    *,
    variety: str = "NORMAL",
    quantity: int | None = None,
    price: float | None = None,
    order_type: str | None = None,
    product_type: str | None = None,
    trigger_price: float | None = None,
    access_token: str | None = None,
) -> str:
    """Modify an existing Angel One order."""
    if not order_id or not order_id.strip():
        raise ValueError("order_id is required")

    client = _build_client(access_token)
    payload: dict[str, Any] = {
        "variety": variety,
        "orderid": order_id.strip(),
    }
    if quantity is not None:
        payload["quantity"] = quantity
    if price is not None:
        payload["price"] = price
    if order_type is not None:
        payload["ordertype"] = order_type.upper()
    if product_type is not None:
        payload["producttype"] = product_type.upper()
    if trigger_price is not None:
        payload["triggerprice"] = trigger_price

    response = _call_client(client, "modifyOrder", **payload)
    return json.dumps(response, default=str)


def cancel(
    order_id: str,
    *,
    variety: str = "NORMAL",
    access_token: str | None = None,
) -> str:
    """Cancel an existing Angel One order."""
    if not order_id or not order_id.strip():
        raise ValueError("order_id is required")

    client = _build_client(access_token)
    response = _call_client(
        client,
        "cancelOrder",
        variety=variety,
        orderid=order_id.strip(),
    )
    return json.dumps(response, default=str)


def positions(access_token: str | None = None) -> str:
    """Return current open positions."""
    client = _build_client(access_token)
    response = _call_client(client, "position", "positions")
    return json.dumps(response, default=str)


def holdings(access_token: str | None = None) -> str:
    """Return account holdings."""
    client = _build_client(access_token)
    response = _call_client(client, "holding", "holdings")
    return json.dumps(response, default=str)


def order_book(access_token: str | None = None) -> str:
    """Return the current order book."""
    client = _build_client(access_token)
    response = _call_client(client, "orderBook", "order_book")
    return json.dumps(response, default=str)


def funds(access_token: str | None = None) -> str:
    """Return account margin and available funds."""
    client = _build_client(access_token)
    response = _call_client(client, "rmsLimit", "funds")
    return json.dumps(response, default=str)


def trade_history(access_token: str | None = None) -> str:
    """Return completed trade history."""
    client = _build_client(access_token)
    response = _call_client(client, "tradeBook", "trade_history")
    return json.dumps(response, default=str)


def get_order(*args: Any, **kwargs: Any) -> str:
    """Compatibility wrapper for buy or sell based on transaction_type."""
    transaction_type = kwargs.pop("transaction_type", "BUY")
    if len(args) >= 3:
        trading_symbol, symbol_token, quantity = args[:3]
        remaining = args[3:]
        if remaining:
            raise TypeError("get_order accepts at most three positional arguments")
    else:
        trading_symbol = kwargs.pop("trading_symbol")
        symbol_token = kwargs.pop("symbol_token")
        quantity = kwargs.pop("quantity")

    if str(transaction_type).upper() == "SELL":
        return sell(trading_symbol, symbol_token, quantity, **kwargs)
    return buy(trading_symbol, symbol_token, quantity, **kwargs)


def execute_trade(*args: Any, **kwargs: Any) -> str:
    """Compatibility wrapper for buy or sell order placement."""
    return get_order(*args, **kwargs)


def get_holdings(*args: Any, **kwargs: Any) -> str:
    """Compatibility wrapper for holdings()."""
    return holdings(*args, **kwargs)