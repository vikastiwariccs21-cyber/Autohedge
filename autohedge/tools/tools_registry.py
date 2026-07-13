from autohedge.tools.jupiter_search import search_symbols
from autohedge.tools.jupiter_price import get_stock_price
from autohedge.tools.ultra_tools import (
    buy,
    cancel,
    funds,
    get_holdings,
    get_order,
    holdings,
    login,
    modify,
    order_book,
    positions,
    refresh_token,
    sell,
    trade_history,
)
from autohedge.tools.yahoo_api import (
    get_all_stock_data,
    get_corporate_actions,
    get_fundamentals,
    get_historical_prices,
    get_index_data,
    get_market_status,
    get_quote_summary,
    get_sector_data,
    get_stock_quote,
)


def get_tools():
    return [
        search_symbols,
        get_stock_price,
        get_stock_quote,
        get_historical_prices,
        get_quote_summary,
        get_all_stock_data,
        get_market_status,
        get_corporate_actions,
        get_fundamentals,
        get_sector_data,
        get_index_data,
        login,
        refresh_token,
        buy,
        sell,
        modify,
        cancel,
        positions,
        get_holdings,
        get_order,
        holdings,
        order_book,
        funds,
        trade_history,
    ]
