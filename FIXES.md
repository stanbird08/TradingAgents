# Fixes & Changes Log

## Fix 1: UnicodeEncodeError on Windows (GBK codec)

**Error:**
```
UnicodeEncodeError: 'gbk' codec can't encode character '\xa0' in position 9113: illegal multibyte sequence
```

**Root cause:** Windows console code page 936 (GBK) is the default encoding. Python uses the system encoding when opening files without an explicit `encoding` parameter. LLM responses often contain `\xa0` (non-breaking space) which GBK cannot encode.

**Also triggered by:** LLM-generated emojis (e.g. `\U0001f4b0` 💰) when saving the final report to disk.

**Files changed:**
- `cli/main.py` — Added `encoding="utf-8"` to:
  - 4 `open()` calls: reading `welcome.txt`, writing message logs, tool call logs, and report section `.md` files
  - 13 `Path.write_text()` calls in `save_report_to_disk()`: all analyst, research, trading, risk, portfolio, and consolidated report files
- `tradingagents/graph/trading_graph.py` — Added `encoding="utf-8"` to the JSON state log writer

---

## Fix 2: Comma-separated indicator string rejected by tool

**Error:**
```
ValueError: Indicator close_50_sma,close_200_sma,close_10_ema,macd,macds,macdh,rsi,boll,boll_ub,boll_lb,atr,vwma
is not supported. Please choose from: ['close_50_sma', 'close_200_sma', ...]
```

**Root cause:** Small LLMs (e.g. `qwen3:1.7b`) pass all selected indicators as a single comma-separated string in one tool call, rather than making separate calls per indicator. The `get_stock_stats_indicators_window` function in `y_finance.py` only accepted a single indicator name.

**File changed:**
- `tradingagents/dataflows/y_finance.py` — Updated `get_stock_stats_indicators_window` to:
  - Split the `indicator` parameter on commas
  - Validate each indicator individually
  - Process each in a loop
  - Join results with `---` separators
  - Works transparently with both single (`"rsi"`) and multi-indicator (`"rsi,macd,boll"`) input

---

## Fix 3: Missing `setuptools` in Pipfile

**Problem:** `setuptools` is listed as a runtime dependency in `pyproject.toml` (`setuptools>=80.9.0`) and in `requirements.txt`, but was missing from the `Pipfile`. Developers using `pipenv install` would not get it.

**File changed:**
- `Pipfile` — Added `setuptools = "*"` to `[packages]`
