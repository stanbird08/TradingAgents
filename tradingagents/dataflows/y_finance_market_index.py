from typing import Annotated
from datetime import datetime, timedelta
import yfinance as yf
import pandas as pd

DEFAULT_INDICES = ["^GSPC", "^IXIC", "^DJI", "^VIX"]


def get_market_index_data_yfinance(
    indices: Annotated[str, "Comma-separated index symbols, e.g. '^GSPC,^IXIC,^VIX'"],
    start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
    end_date: Annotated[str, "End date in yyyy-mm-dd format"],
) -> str:
    """Fetch OHLCV data for major market indices."""
    datetime.strptime(start_date, "%Y-%m-%d")
    datetime.strptime(end_date, "%Y-%m-%d")

    symbols = [s.strip() for s in indices.split(",")]
    if not symbols or symbols == [""]:
        symbols = DEFAULT_INDICES

    sections = []
    for symbol in symbols:
        try:
            data = yf.download(
                symbol,
                start=start_date,
                end=end_date,
                multi_level_index=False,
                progress=False,
                auto_adjust=True,
            )
            if data.empty:
                sections.append(f"## {symbol}\nNo data found for {start_date} to {end_date}\n")
                continue

            if data.index.tz is not None:
                data.index = data.index.tz_localize(None)

            for col in ["Open", "High", "Low", "Close"]:
                if col in data.columns:
                    data[col] = data[col].round(2)

            header = f"## {symbol} from {start_date} to {end_date} ({len(data)} records)\n"
            sections.append(header + data.to_csv())
        except Exception as e:
            sections.append(f"## {symbol}\nError: {str(e)}\n")

    return "\n---\n".join(sections)


def get_market_breadth_yfinance(
    curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    look_back_days: Annotated[int, "Number of days to look back"] = 30,
) -> str:
    """Fetch market regime indicators: VIX, S&P 500 vs 200-SMA, RSI proxy."""
    curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")
    # Need extra history for 200-day SMA calculation
    start_dt = curr_dt - timedelta(days=look_back_days + 250)
    start_str = start_dt.strftime("%Y-%m-%d")

    report_lines = [f"# Market Breadth Report as of {curr_date}\n"]

    # --- VIX ---
    try:
        vix = yf.download(
            "^VIX", start=start_str, end=curr_date,
            multi_level_index=False, progress=False, auto_adjust=True,
        )
        if not vix.empty:
            latest_vix = vix["Close"].iloc[-1]
            vix_mean = vix["Close"].tail(look_back_days).mean()
            report_lines.append(f"## VIX (Volatility Index)")
            report_lines.append(f"- Current VIX: {latest_vix:.2f}")
            report_lines.append(f"- {look_back_days}-day average VIX: {vix_mean:.2f}")
            if latest_vix > 30:
                report_lines.append("- Regime signal: HIGH FEAR (VIX > 30)")
            elif latest_vix > 20:
                report_lines.append("- Regime signal: ELEVATED CAUTION (VIX 20-30)")
            else:
                report_lines.append("- Regime signal: LOW VOLATILITY / COMPLACENCY (VIX < 20)")
            report_lines.append("")
    except Exception as e:
        report_lines.append(f"## VIX\nError fetching VIX: {e}\n")

    # --- S&P 500 vs 200-SMA ---
    try:
        sp500 = yf.download(
            "^GSPC", start=start_str, end=curr_date,
            multi_level_index=False, progress=False, auto_adjust=True,
        )
        if not sp500.empty and len(sp500) >= 200:
            sp500["SMA200"] = sp500["Close"].rolling(200).mean()
            latest_close = sp500["Close"].iloc[-1]
            latest_sma200 = sp500["SMA200"].iloc[-1]
            pct_above = ((latest_close - latest_sma200) / latest_sma200) * 100

            sp500["SMA50"] = sp500["Close"].rolling(50).mean()
            latest_sma50 = sp500["SMA50"].iloc[-1]

            report_lines.append("## S&P 500 Trend Analysis")
            report_lines.append(f"- Latest Close: {latest_close:.2f}")
            report_lines.append(f"- 200-day SMA: {latest_sma200:.2f}")
            report_lines.append(f"- 50-day SMA: {latest_sma50:.2f}")
            report_lines.append(f"- Distance from 200-SMA: {pct_above:+.2f}%")

            if latest_sma50 > latest_sma200:
                report_lines.append("- Golden Cross status: 50-SMA ABOVE 200-SMA (bullish)")
            else:
                report_lines.append("- Death Cross status: 50-SMA BELOW 200-SMA (bearish)")

            if pct_above > 10:
                report_lines.append("- Trend signal: EXTENDED ABOVE trend (potentially overbought)")
            elif pct_above > 0:
                report_lines.append("- Trend signal: ABOVE trend (bullish)")
            elif pct_above > -5:
                report_lines.append("- Trend signal: NEAR/SLIGHTLY BELOW trend (caution)")
            else:
                report_lines.append("- Trend signal: WELL BELOW trend (bearish)")
            report_lines.append("")
    except Exception as e:
        report_lines.append(f"## S&P 500 Trend\nError: {e}\n")

    # --- Market momentum (S&P 500 RSI-14 proxy) ---
    try:
        if not sp500.empty and len(sp500) >= 20:
            delta = sp500["Close"].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            latest_rsi = rsi.iloc[-1]

            report_lines.append("## S&P 500 Momentum (RSI-14)")
            report_lines.append(f"- Current RSI: {latest_rsi:.2f}")
            if latest_rsi > 70:
                report_lines.append("- Signal: OVERBOUGHT (>70)")
            elif latest_rsi < 30:
                report_lines.append("- Signal: OVERSOLD (<30)")
            else:
                report_lines.append("- Signal: NEUTRAL range")
            report_lines.append("")
    except Exception as e:
        report_lines.append(f"## S&P 500 RSI\nError: {e}\n")

    return "\n".join(report_lines)
