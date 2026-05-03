from langchain_core.tools import tool
from typing import Annotated
from tradingagents.dataflows.interface import route_to_vendor


@tool
def get_sector_data(
    ticker: Annotated[str, "Stock ticker symbol to detect sector from"],
    start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
    end_date: Annotated[str, "End date in yyyy-mm-dd format"],
) -> str:
    """
    Auto-detect the stock's sector and fetch the corresponding sector ETF OHLCV data.
    Args:
        ticker (str): Stock ticker symbol (e.g. AAPL, NVDA)
        start_date (str): Start date in yyyy-mm-dd format
        end_date (str): End date in yyyy-mm-dd format
    Returns:
        str: Sector ETF price data with detected sector info
    """
    return route_to_vendor("get_sector_data", ticker, start_date, end_date)


@tool
def get_sector_comparison(
    ticker: Annotated[str, "Stock ticker symbol"],
    curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    look_back_days: Annotated[int, "Number of days to look back"] = 60,
) -> str:
    """
    Compare stock vs sector ETF performance, assess sector cycle stage
    (expansion / peak / contraction / trough), and compute sector momentum.
    Args:
        ticker (str): Stock ticker symbol (e.g. AAPL, NVDA)
        curr_date (str): Current date in yyyy-mm-dd format
        look_back_days (int): Number of days to look back (default 60)
    Returns:
        str: Sector comparison report with relative strength and cycle assessment
    """
    return route_to_vendor("get_sector_comparison", ticker, curr_date, look_back_days)
