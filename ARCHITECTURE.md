# TradingAgents Workflow Analysis

## Architecture Overview

TradingAgents is a **multi-agent LLM framework** built on [LangGraph](https://github.com/langchain-ai/langgraph) that simulates a full investment firm workflow to produce a BUY/SELL/HOLD decision for a given stock ticker and date. It uses two LLM tiers (`deep_think_llm` for managers/judges, `quick_think_llm` for analysts/researchers) and a BM25-based memory system for learning from past decisions.

Every individual stock recommendation is grounded in a **market coordinate system**: a Market Index Analyst first determines whether the broad market is risk-on or risk-off, and a Sector Analyst assesses where the stock's industry sits in the business cycle. These macro context reports flow through every downstream agent, ensuring that recommendations have "position awareness" rather than relying solely on static indicators.

Key entry point: `main.py` -> `TradingAgentsGraph.propagate(ticker, date)`

---

## End-to-End Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                Phase 1: Data Collection (6 Analysts, Sequential)            │
│                                                                             │
│  START                                                                      │
│    │                                                                        │
│    ▼                                                                        │
│  Market Index Analyst ─── tools: get_market_index_data, ─── loop ──┐       │
│    │ (market_index_report)       get_market_breadth        ◄───────┘       │
│    │  "Is the market risk-on or risk-off?"                                 │
│    ▼                                                                        │
│  Sector Analyst ─── tools: get_sector_data, ─── loop ──┐                   │
│    │ (sector_report)     get_sector_comparison   ◄──────┘                   │
│    │  "Where is this sector in its cycle?"                                 │
│    ▼                                                                        │
│  Market Analyst ──── tools: get_stock_data, get_indicators ──── loop ──┐   │
│    │ (market_report)                                        ◄──────────┘   │
│    ▼                                                                        │
│  Social Media Analyst ──── tools: get_news ──── loop ──┐                   │
│    │ (sentiment_report)                        ◄───────┘                   │
│    ▼                                                                        │
│  News Analyst ──── tools: get_news, get_global_news, ──── loop ──┐         │
│    │ (news_report)   get_insider_transactions          ◄─────────┘         │
│    ▼                                                                        │
│  Fundamentals Analyst ──── tools: get_fundamentals, ──── loop ──┐          │
│    │ (fundamentals_report)  get_balance_sheet,          ◄───────┘          │
│    │                        get_cashflow,                                  │
│    │                        get_income_statement                           │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │  All 6 reports available to downstream agents
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 2: Investment Debate                               │
│    ▼                                                                        │
│  Bull Researcher ◄────────────────────────────┐                             │
│    │ (argues FOR investing)                    │                             │
│    │  sees: 6 reports + macro context          │                            │
│    │                                    debate rounds                       │
│    ▼                                    (max_debate_rounds)                  │
│  Bear Researcher ─────────────────────────────┘                             │
│    │ (argues AGAINST investing)                                             │
│    │  sees: 6 reports + macro context                                      │
│    │                                                                        │
│    ▼  (when rounds exhausted)                                               │
│  Research Manager / Judge ──── deep_think_llm                               │
│    │ (evaluates debate, calibrates by market regime + sector cycle)         │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 3: Trading Decision                                │
│    ▼                                                                        │
│  Trader                                                                     │
│    │ (factors regime + cycle into position sizing and conviction)           │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 4: Risk Assessment Debate                          │
│    ▼                                                                        │
│  Aggressive Analyst ◄─────────────────────────┐                             │
│    │ (must justify aggression in risk-off)     │                            │
│    ▼                                    debate rounds                       │
│  Conservative Analyst                   (max_risk_discuss_rounds)           │
│    │ (cites macro headwinds for caution)       │                            │
│    ▼                                           │                            │
│  Neutral Analyst ─────────────────────────────┘                             │
│    │ (calibrates balance by regime + cycle)                                 │
│    │                                                                        │
│    ▼  (when rounds exhausted)                                               │
│  Risk Judge / Manager ──── deep_think_llm                                   │
│    │ (factors regime + cycle into sizing, targets, stop-losses)             │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 5: Signal Extraction                               │
│    ▼                                                                        │
│  Signal Processor                                                           │
│    │ (extracts clean BUY / SELL / HOLD)                                    │
│    ▼                                                                        │
│   END ──── returns decision                                                │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Phase-by-Phase Breakdown

### Phase 1: Data Collection (6 Analysts, Sequential)

Each analyst is a LangGraph **tool-calling agent** using the `quick_think_llm`. They loop calling tools until they have enough data, then produce a report stored in the shared `AgentState`.

| Analyst | State Field | Tools Used | Purpose |
|---|---|---|---|
| **Market Index Analyst** | `market_index_report` | `get_market_index_data`, `get_market_breadth` | Broad market regime: VIX, S&P 500 vs 200-SMA, market RSI, golden/death cross |
| **Sector Analyst** | `sector_report` | `get_sector_data`, `get_sector_comparison` | Sector cycle stage, stock vs sector relative strength, sector ETF trend |
| Market Analyst | `market_report` | `get_stock_data`, `get_indicators` | Technical analysis: SMA, EMA, MACD, RSI, Bollinger, ATR, VWMA |
| Social Media Analyst | `sentiment_report` | `get_news` | Company-specific social sentiment and chatter |
| News Analyst | `news_report` | `get_news`, `get_global_news`, `get_insider_transactions` | Macro news, world affairs, insider activity |
| Fundamentals Analyst | `fundamentals_report` | `get_fundamentals`, `get_balance_sheet`, `get_cashflow`, `get_income_statement` | Financial statements and company profile |

Data comes from either **yfinance** or **Alpha Vantage** (configurable via `data_vendors` in config). Defined in `tradingagents/dataflows/`.

#### Macro Context Effect on Downstream Agents

The Market Index and Sector reports create a **market coordinate system** that influences all subsequent decisions:

| Market Regime | Sector Cycle | Effect on Recommendations |
|---|---|---|
| Risk-On | Expansion | Full conviction, aggressive positioning supported |
| Risk-On | Contraction | Moderate — sector headwind despite favorable market |
| Risk-Off | Expansion | Moderate — sector strength buffers market weakness |
| Risk-Off | Contraction | Maximum caution, reduced position sizes, tight stops |

### Phase 2: Investment Debate (Bull vs Bear)

- **Bull Researcher** (`tradingagents/agents/researchers/bull_researcher.py`): Argues *for* investing, must acknowledge macro headwinds in risk-off/contraction
- **Bear Researcher** (`tradingagents/agents/researchers/bear_researcher.py`): Argues *against* investing, leverages macro headwinds to strengthen bear case
- They alternate for `max_debate_rounds` rounds (default: 1 round = 2 turns)
- Both pull from **BM25 memory** of past similar situations for learned lessons
- **Research Manager** (`tradingagents/agents/managers/research_manager.py`): Uses `deep_think_llm` to judge the debate. Calibrates recommendations by market regime and sector cycle. Produces an `investment_plan` with a BUY/SELL/HOLD recommendation plus strategic actions

### Phase 3: Trading Decision

- **Trader** (`tradingagents/agents/trader/trader.py`): Receives the investment plan plus macro context. Factors market regime and sector cycle into position sizing and conviction level. Produces a concrete `trader_investment_plan` with a FINAL TRANSACTION PROPOSAL

### Phase 4: Risk Assessment Debate (3-way)

- **Aggressive Analyst** (`tradingagents/agents/risk_mgmt/aggressive_debator.py`): Champions bold strategies — must justify aggression with data when market is risk-off
- **Conservative Analyst** (`tradingagents/agents/risk_mgmt/conservative_debator.py`): Emphasizes caution — uses macro headwinds as evidence for reduced exposure
- **Neutral Analyst** (`tradingagents/agents/risk_mgmt/neutral_debator.py`): Balanced perspective — calibrates lean (slightly aggressive vs slightly conservative) based on regime and cycle
- They rotate (Aggressive -> Conservative -> Neutral -> Aggressive...) for `max_risk_discuss_rounds` rounds (default: 1 round = 3 turns)
- **Risk Judge** (`tradingagents/agents/managers/risk_manager.py`): Uses `deep_think_llm` to evaluate the 3-way debate. Must explicitly factor market regime and sector cycle into position sizing, target price, and stop-loss recommendations. Produces the `final_trade_decision`

### Phase 5: Signal Processing

- **Signal Processor** (`tradingagents/graph/signal_processing.py`): Extracts the clean BUY/SELL/HOLD signal from the Risk Judge's verbose output

---

## Memory and Reflection System

After trading results are known, `reflect_and_remember()` can be called (see `tradingagents/graph/reflection.py`):

```
  Actual Returns/Losses
         │
         ▼
     Reflector (LLM reviews decisions vs. outcomes)
         │  (now includes market regime + sector cycle in situation context)
         │
         ├──▶ Bull Memory
         ├──▶ Bear Memory
         ├──▶ Trader Memory
         ├──▶ Invest Judge Memory
         └──▶ Risk Manager Memory
```

Each agent's decisions are reviewed against actual returns. The LLM generates lessons learned, which are stored in **BM25-indexed memory** (`tradingagents/agents/utils/memory.py`). On future runs, agents retrieve similar past situations (including macro context) to avoid repeating mistakes.

---

## Shared State (`AgentState`)

All agents communicate through a shared LangGraph state defined in `tradingagents/agents/utils/agent_states.py`:

- **Input**: `company_of_interest`, `trade_date`, `messages`
- **Macro context reports**: `market_index_report`, `sector_report`
- **Analyst reports**: `market_report`, `sentiment_report`, `news_report`, `fundamentals_report`
- **Investment debate**: `investment_debate_state` (InvestDebateState with bull/bear history, count, judge decision)
- **Trader output**: `trader_investment_plan`, `investment_plan`
- **Risk debate**: `risk_debate_state` (RiskDebateState with aggressive/conservative/neutral history, count, judge decision)
- **Final output**: `final_trade_decision`

---

## Key Configuration (`tradingagents/default_config.py`)

| Setting | Description | Default |
|---|---|---|
| `llm_provider` | LLM backend | `ollama` |
| `deep_think_llm` | Model for managers/judges | `deepseek-r1:8b` |
| `quick_think_llm` | Model for analysts/researchers | `deepseek-r1:1.5b` |
| `max_debate_rounds` | Investment debate length | `1` |
| `max_risk_discuss_rounds` | Risk debate length | `1` |
| `data_vendors` | Per-category data source | `yfinance` for all (6 categories) |

---

## Project Structure

```
tradingagents/
├── graph/
│   ├── trading_graph.py       # Main orchestrator (TradingAgentsGraph)
│   ├── setup.py               # LangGraph workflow construction
│   ├── propagation.py         # State initialization and graph invocation
│   ├── conditional_logic.py   # Routing decisions (tool loops, debate rounds)
│   ├── reflection.py          # Post-trade reflection and memory updates
│   └── signal_processing.py   # BUY/SELL/HOLD extraction
├── agents/
│   ├── analysts/
│   │   ├── market_index_analyst.py  # NEW: Broad market regime assessment
│   │   ├── sector_analyst.py        # NEW: Sector cycle positioning
│   │   ├── market_analyst.py
│   │   ├── social_media_analyst.py
│   │   ├── news_analyst.py
│   │   └── fundamentals_analyst.py
│   ├── researchers/
│   │   ├── bull_researcher.py
│   │   └── bear_researcher.py
│   ├── trader/
│   │   └── trader.py
│   ├── risk_mgmt/
│   │   ├── aggressive_debator.py
│   │   ├── conservative_debator.py
│   │   └── neutral_debator.py
│   ├── managers/
│   │   ├── research_manager.py
│   │   └── risk_manager.py
│   └── utils/
│       ├── agent_states.py
│       ├── agent_utils.py
│       ├── market_index_tools.py    # NEW: Market index data tool wrappers
│       ├── sector_tools.py          # NEW: Sector data tool wrappers
│       └── memory.py
├── dataflows/
│   ├── y_finance_market_index.py    # NEW: Market index data fetching
│   ├── y_finance_sector.py          # NEW: Sector ETF data fetching
│   ├── y_finance.py
│   ├── yfinance_news.py
│   ├── interface.py                 # Data routing (now 6 categories)
│   └── ...                          # Alpha Vantage implementations
├── llm_clients/               # LLM provider abstraction (OpenAI, Ollama, Google, Anthropic)
└── default_config.py
```
