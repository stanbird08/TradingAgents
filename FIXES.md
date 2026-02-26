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

**Shortcut**
- A quick fix without changing anything, set this environment variable before running the app to force Python to use UTF-8 everywhere
- $env:PYTHONUTF8 = "1"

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

---

## Fix 4: `get_indicators` tool rejects list input from LLM

**Error:**
```
Error invoking tool 'get_indicators' with kwargs {'indicator': ['close_50_sma', ...]}:
 indicator: Input should be a valid string
```

**Root cause:** Some LLMs pass the `indicator` parameter as a Python list instead of a string. LangChain's tool input validation enforces the `str` type annotation and rejects the call before the function body runs.

**Files changed:**
- `tradingagents/agents/utils/technical_indicators_tools.py` — Changed the `indicator` parameter type from `str` to `Union[str, list]` and added a normalizer that joins list input into a comma-separated string before forwarding to the vendor. Combined with Fix 2 (comma-split handling in `y_finance.py`), this handles all three LLM behaviors:
  - Single string: `"rsi"` (works as-is)
  - Comma-separated string: `"rsi,macd,boll"` (handled by Fix 2)
  - List: `["rsi", "macd", "boll"]` (converted to comma-separated string by Fix 4, then handled by Fix 2)

---

## Feature 1: Non-interactive CLI parameters

**Problem:** The CLI only supported interactive mode with questionary prompts, making it impossible to script or automate analysis runs.

**Usage:**
```
python -m cli.main --ticker SPY --date today --analysts all --depth shallow --provider ollama --quick-model qwen3:1.7b --deep-model qwen3:latest
```

**All parameters:**

| Flag | Short | Description | Example values |
|------|-------|-------------|----------------|
| `--ticker` | `-t` | Ticker symbol | `SPY`, `NVDA`, `CAT` |
| `--date` | `-d` | Analysis date | `2024-05-10`, `today` |
| `--analysts` | `-a` | Comma-separated analysts | `market,news`, `all` |
| `--depth` | | Research depth | `shallow`, `medium`, `deep` |
| `--provider` | `-p` | LLM provider | `ollama`, `openai`, `google`, `anthropic`, `xai`, `openrouter` |
| `--quick-model` | `-q` | Quick-thinking model | `qwen3:1.7b`, `gpt-5-mini` |
| `--deep-model` | `-D` | Deep-thinking model | `qwen3:latest`, `gpt-5.2` |
| `--thinking-level` | | Gemini thinking mode | `high`, `minimal` |
| `--reasoning-effort` | | OpenAI reasoning effort | `low`, `medium`, `high` |
| `--save-report` / `--no-save-report` | | Save report to disk | flag (no value needed) |
| `--show-report` / `--no-show-report` | | Display full report on screen | flag (no value needed) |

If all required params are provided, runs non-interactively. If any are missing, falls back to the interactive prompt flow.

The `--save-report` / `--show-report` flags work in both interactive and non-interactive modes. When omitted, the user is prompted. When provided, the prompt is skipped. When saving in non-interactive mode, reports go to the default path `./reports/<TICKER>_<timestamp>/`.

**File changed:**
- `cli/main.py` — Added `build_selections_from_params()` function and typer `Option` parameters to `analyze()` command

**Quick commands:**
analyze ticker SNDK today with all AI analysers with shallow discussion with qwen3:1.7b in quick mode and qwen3:1.7b in deep mode, save report and don't display report on screen.
`python -m cli.main -t SNDK -d today -a all --depth shallow -p ollama -q qwen3:1.7b -D qwen3:1.7b --save-report --no-show-report`

---

## Note: GPU VRAM Exhaustion (`memory layout cannot be allocated`)

**Error:**
```
InternalServerError: Error code: 500 - {'error': {'message': 'memory layout cannot be allocated', 'type': 'api_error', 'param': None, 'code': None}}
```

**Root cause:** Ollama attempts to load the entire model into GPU VRAM. When the GPU does not have enough memory (e.g. a GTX 1650 with 4 GB VRAM trying to load an 8B-parameter model while other processes also consume VRAM), the allocation fails and Ollama returns a 500 error.

**Suggestions:**

1. **Use smaller models** — Switch to models that fit in your GPU's VRAM (e.g. `qwen3:1.7b` instead of `qwen3:latest` on a 4 GB card).

2. **Force CPU-only mode** — Set the `CUDA_VISIBLE_DEVICES` environment variable to disable GPU offloading entirely. This is slower but avoids VRAM limits:
   ```powershell
   # PowerShell (Windows) — set and restart Ollama later
   setx CUDA_VISIBLE_DEVICES -1
   Get-Process | Where-Object {$_.Name -like "*ollama*"} | Stop-Process -Force
   Get-Process | findstr -i ollama
   ollama run qwen3:1.7b --verbose
   ollama ps

   # Go back to GPU
   Remove-ItemProperty -Path HKCU:\Environment -Name CUDA_VISIBLE_DEVICES
   Get-Process | Where-Object {$_.Name -like "*ollama*"} | Stop-Process -Force
   Get-Process | findstr -i ollama
   ollama run qwen3:1.7b --verbose
   ollama ps

   ```
   ```bash
   # Linux / macOS
   export CUDA_VISIBLE_DEVICES=-1
   ollama serve
   ```
   > **Note:** Some Ollama versions have reported crashes with `CUDA_VISIBLE_DEVICES=-1`. If that happens, try using Ollama's own `OLLAMA_NUM_GPU=0` variable instead, which tells Ollama to offload zero layers to the GPU:
   ```powershell
   $env:CUDA_VISIBLE_DEVICES  = "-1"
   ollama serve
   ```

3. **Free VRAM** — Close other GPU-consuming applications (browsers with hardware acceleration, games, other model instances) before running.

4. **Check available VRAM** — Use `nvidia-smi` to see current GPU memory usage:
   ```
   nvidia-smi
   ```

**No code changes required** — this is a runtime environment / hardware limitation.
