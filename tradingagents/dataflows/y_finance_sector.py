from typing import Annotated
from datetime import datetime, timedelta
import yfinance as yf
import pandas as pd

SECTOR_ETF_MAP = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Financial Services": "XLF",
    "Consumer Cyclical": "XLY",
    "Consumer Defensive": "XLP",
    "Energy": "XLE",
    "Industrials": "XLI",
    "Basic Materials": "XLB",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Communication Services": "XLC",
}


def _detect_sector(ticker: str) -> tuple:
    """Return (sector_name, sector_etf) for a given stock ticker."""
    try:
        info = yf.Ticker(ticker.upper()).info
        sector = info.get("sector", "")
        etf = SECTOR_ETF_MAP.get(sector, "XLK")
        return sector, etf
    except Exception:
        return "Unknown", "XLK"


def get_sector_data_yfinance(
    ticker: Annotated[str, "Stock ticker symbol to detect sector from"],
    start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
    end_date: Annotated[str, "End date in yyyy-mm-dd format"],
) -> str:
    """Auto-detect the stock's sector and fetch the corresponding sector ETF OHLCV data."""
    datetime.strptime(start_date, "%Y-%m-%d")
    datetime.strptime(end_date, "%Y-%m-%d")

    sector_name, sector_etf = _detect_sector(ticker)

    lines = [
        f"# Sector Data for {ticker.upper()}",
        f"# Detected Sector: {sector_name}",
        f"# Sector ETF: {sector_etf}",
        f"# Period: {start_date} to {end_date}",
        "",
    ]

    try:
        data = yf.download(
            sector_etf,
            start=start_date,
            end=end_date,
            multi_level_index=False,
            progress=False,
            auto_adjust=True,
        )
        if data.empty:
            lines.append(f"No data found for {sector_etf} in the given range.")
            return "\n".join(lines)

        if data.index.tz is not None:
            data.index = data.index.tz_localize(None)

        for col in ["Open", "High", "Low", "Close"]:
            if col in data.columns:
                data[col] = data[col].round(2)

        lines.append(f"## {sector_etf} ({sector_name}) - {len(data)} records")
        lines.append(data.to_csv())
    except Exception as e:
        lines.append(f"Error fetching sector ETF data: {e}")

    return "\n".join(lines)


def get_sector_comparison_yfinance(
    ticker: Annotated[str, "Stock ticker symbol"],
    curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    look_back_days: Annotated[int, "Number of days to look back"] = 60,
) -> str:
    """Compare stock vs sector ETF performance and assess sector cycle stage."""
    curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")
    # Extra history for 200-day SMA
    start_dt = curr_dt - timedelta(days=look_back_days + 250)
    start_str = start_dt.strftime("%Y-%m-%d")

    sector_name, sector_etf = _detect_sector(ticker)
    report = [
        f"# Sector Comparison Report for {ticker.upper()}",
        f"# Sector: {sector_name} | ETF: {sector_etf}",
        f"# As of {curr_date}, looking back {look_back_days} days",
        "",
    ]

    try:
        stock_data = yf.download(
            ticker.upper(), start=start_str, end=curr_date,
            multi_level_index=False, progress=False, auto_adjust=True,
        )
        etf_data = yf.download(
            sector_etf, start=start_str, end=curr_date,
            multi_level_index=False, progress=False, auto_adjust=True,
        )

        if stock_data.empty or etf_data.empty:
            report.append("Insufficient data for comparison.")
            return "\n".join(report)

        # --- Relative Performance ---
        stock_recent = stock_data["Close"].tail(look_back_days)
        etf_recent = etf_data["Close"].tail(look_back_days)

        if len(stock_recent) > 1 and len(etf_recent) > 1:
            stock_return = ((stock_recent.iloc[-1] - stock_recent.iloc[0]) / stock_recent.iloc[0]) * 100
            etf_return = ((etf_recent.iloc[-1] - etf_recent.iloc[0]) / etf_recent.iloc[0]) * 100
            relative_strength = stock_return - etf_return

            report.append("## Relative Performance")
            report.append(f"- {ticker.upper()} {look_back_days}-day return: {stock_return:+.2f}%")
            report.append(f"- {sector_etf} {look_back_days}-day return: {etf_return:+.2f}%")
            report.append(f"- Relative strength (stock - sector): {relative_strength:+.2f}%")
            if relative_strength > 5:
                report.append("- Assessment: Stock OUTPERFORMING sector significantly")
            elif relative_strength > 0:
                report.append("- Assessment: Stock slightly outperforming sector")
            elif relative_strength > -5:
                report.append("- Assessment: Stock slightly underperforming sector")
            else:
                report.append("- Assessment: Stock UNDERPERFORMING sector significantly")
            report.append("")

        # --- Sector ETF Trend (SMA analysis) ---
        if len(etf_data) >= 200:
            etf_data["SMA50"] = etf_data["Close"].rolling(50).mean()
            etf_data["SMA200"] = etf_data["Close"].rolling(200).mean()
            latest_close = etf_data["Close"].iloc[-1]
            sma50 = etf_data["SMA50"].iloc[-1]
            sma200 = etf_data["SMA200"].iloc[-1]

            report.append("## Sector ETF Trend")
            report.append(f"- {sector_etf} Close: {latest_close:.2f}")
            report.append(f"- 50-day SMA: {sma50:.2f}")
            report.append(f"- 200-day SMA: {sma200:.2f}")

            above_sma50 = latest_close > sma50
            above_sma200 = latest_close > sma200
            golden_cross = sma50 > sma200

            if above_sma50 and above_sma200 and golden_cross:
                report.append("- Cycle assessment: EXPANSION (price above both SMAs, golden cross)")
            elif above_sma200 and not above_sma50:
                report.append("- Cycle assessment: POSSIBLE PEAK (price below 50-SMA but above 200-SMA)")
            elif not above_sma200 and not golden_cross:
                report.append("- Cycle assessment: CONTRACTION (price below both SMAs, death cross)")
            elif not above_sma50 and not above_sma200 and not golden_cross:
                report.append("- Cycle assessment: TROUGH (deep below trend, potential bottom)")
            else:
                report.append("- Cycle assessment: TRANSITIONAL")
            report.append("")

        # --- Sector RSI ---
        if len(etf_data) >= 20:
            delta = etf_data["Close"].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            latest_rsi = rsi.iloc[-1]

            report.append(f"## Sector Momentum (RSI-14)")
            report.append(f"- {sector_etf} RSI: {latest_rsi:.2f}")
            if latest_rsi > 70:
                report.append("- Signal: Sector OVERBOUGHT")
            elif latest_rsi < 30:
                report.append("- Signal: Sector OVERSOLD")
            else:
                report.append("- Signal: Sector in NEUTRAL momentum range")
            report.append("")

    except Exception as e:
        report.append(f"Error during sector comparison: {e}")

    return "\n".join(report)
