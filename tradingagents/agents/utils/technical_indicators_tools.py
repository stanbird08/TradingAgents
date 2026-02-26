from langchain_core.tools import tool
from typing import Annotated, Union
from tradingagents.dataflows.interface import route_to_vendor

@tool
def get_indicators(
    symbol: Annotated[str, "ticker symbol of the company"],
    indicator: Annotated[Union[str, list], "technical indicator name(s) — a single string, comma-separated string, or list of strings"],
    curr_date: Annotated[str, "The current trading date you are trading on, YYYY-mm-dd"],
    look_back_days: Annotated[int, "how many days to look back"] = 30,
) -> str:
    """
    Retrieve technical indicators for a given ticker symbol.
    Uses the configured technical_indicators vendor.
    Args:
        symbol (str): Ticker symbol of the company, e.g. AAPL, TSM
        indicator (str | list): Technical indicator(s) — single name, comma-separated string, or list
        curr_date (str): The current trading date you are trading on, YYYY-mm-dd
        look_back_days (int): How many days to look back, default is 30
    Returns:
        str: A formatted dataframe containing the technical indicators for the specified ticker symbol and indicator.
    """
    if isinstance(indicator, list):
        indicator = ",".join(str(i) for i in indicator)
    return route_to_vendor("get_indicators", symbol, indicator, curr_date, look_back_days)