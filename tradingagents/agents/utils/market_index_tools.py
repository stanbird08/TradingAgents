from langchain_core.tools import tool
from typing import Annotated
from tradingagents.dataflows.interface import route_to_vendor


@tool
def get_market_index_data(
    indices: Annotated[str, "Comma-separated index symbols, e.g. '^GSPC,^IXIC,^VIX,^DJI'"],
    start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
    end_date: Annotated[str, "End date in yyyy-mm-dd format"],
) -> str:
    """
    Retrieve OHLCV price data for major market indices (S&P 500, NASDAQ, VIX, Dow Jones).
    Args:
        indices (str): Comma-separated index symbols (e.g. '^GSPC,^IXIC,^VIX,^DJI')
        start_date (str): Start date in yyyy-mm-dd format
        end_date (str): End date in yyyy-mm-dd format
    Returns:
        str: CSV-formatted price data for each requested index
    """
    return route_to_vendor("get_market_index_data", indices, start_date, end_date)


@tool
def get_market_breadth(
    curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    look_back_days: Annotated[int, "Number of days to look back"] = 30,
) -> str:
    """
    Retrieve market breadth indicators: VIX level, S&P 500 vs 200-SMA, market RSI.
    Provides an overall market regime assessment (risk-on / neutral / risk-off).
    Args:
        curr_date (str): Current date in yyyy-mm-dd format
        look_back_days (int): Number of days to look back (default 30)
    Returns:
        str: Formatted market breadth and regime report
    """
    return route_to_vendor("get_market_breadth", curr_date, look_back_days)
