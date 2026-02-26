# TradingAgents Workflow Analysis

## Architecture Overview

TradingAgents is a **multi-agent LLM framework** built on [LangGraph](https://github.com/langchain-ai/langgraph) that simulates a full investment firm workflow to produce a BUY/SELL/HOLD decision for a given stock ticker and date. It uses two LLM tiers (`deep_think_llm` for managers/judges, `quick_think_llm` for analysts/researchers) and a BM25-based memory system for learning from past decisions.

Key entry point: `main.py` → `TradingAgentsGraph.propagate(ticker, date)`

---

## End-to-End Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Phase 1: Data Collection                             │
│                                                                             │
│  START                                                                      │
│    │                                                                        │
│    ▼                                                                        │
│  Market Analyst ──── tools: get_stock_data, get_indicators ──── loop ──┐    │
│    │ (market_report)                                        ◄──────────┘    │
│    ▼                                                                        │
│  Social Media Analyst ──── tools: get_news ──── loop ──┐                    │
│    │ (sentiment_report)                        ◄───────┘                    │
│    ▼                                                                        │
│  News Analyst ──── tools: get_news, get_global_news, ──── loop ──┐          │
│    │ (news_report)   get_insider_transactions          ◄─────────┘          │
│    ▼                                                                        │
│  Fundamentals Analyst ──── tools: get_fundamentals, ──── loop ──┐           │
│    │ (fundamentals_report)  get_balance_sheet,          ◄───────┘           │
│    │                        get_cashflow,                                   │
│    │                        get_income_statement                            │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 2: Investment Debate                               │
│    ▼                                                                        │
│  Bull Researcher ◄────────────────────────────┐                             │
│    │ (argues FOR investing)                    │                             │
│    │                                    debate rounds                       │
│    ▼                                    (max_debate_rounds)                  │
│  Bear Researcher ─────────────────────────────┘                             │
│    │ (argues AGAINST investing)                                             │
│    │                                                                        │
│    ▼  (when rounds exhausted)                                               │
│  Research Manager / Judge ──── deep_think_llm                               │
│    │ (evaluates debate, produces investment_plan)                           │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 3: Trading Decision                                │
│    ▼                                                                        │
│  Trader                                                                     │
│    │ (generates trader_investment_plan with FINAL TRANSACTION PROPOSAL)     │
│    ▼                                                                        │
└────┼────────────────────────────────────────────────────────────────────────┘
     │
┌────┼────────────────────────────────────────────────────────────────────────┐
│    │               Phase 4: Risk Assessment Debate                          │
│    ▼                                                                        │
│  Aggressive Analyst ◄─────────────────────────┐                             │
│    │ (champions high-risk/high-reward)         │                            │
│    ▼                                    debate rounds                       │
│  Conservative Analyst                   (max_risk_discuss_rounds)           │
│    │ (emphasizes caution/downside)             │                            │
│    ▼                                           │                            │
│  Neutral Analyst ─────────────────────────────┘                             │
│    │ (balanced perspective)                                                 │
│    │                                                                        │
│    ▼  (when rounds exhausted)                                               │
│  Risk Judge / Manager ──── deep_think_llm                                   │
│    │ (final_trade_decision)                                                 │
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

### Phase 1: Data Collection (4 Analysts, Sequential)

Each analyst is a LangGraph **tool-calling agent** using the `quick_think_llm`. They loop calling tools until they have enough data, then produce a report stored in the shared `AgentState`.

| Analyst | State Field | Tools Used | Purpose |
|---|---|---|---|
| Market Analyst | `market_report` | `get_stock_data`, `get_indicators` | Technical analysis: SMA, EMA, MACD, RSI, Bollinger, ATR, VWMA |
| Social Media Analyst | `sentiment_report` | `get_news` | Company-specific social sentiment and chatter |
| News Analyst | `news_report` | `get_news`, `get_global_news`, `get_insider_transactions` | Macro news, world affairs, insider activity |
| Fundamentals Analyst | `fundamentals_report` | `get_fundamentals`, `get_balance_sheet`, `get_cashflow`, `get_income_statement` | Financial statements and company profile |

Data comes from either **yfinance** or **Alpha Vantage** (configurable via `data_vendors` in config). Defined in `tradingagents/dataflows/`.

### Phase 2: Investment Debate (Bull vs Bear)

- **Bull Researcher** (`tradingagents/agents/researchers/bull_researcher.py`): Argues *for* investing, citing growth potential, competitive advantages, positive indicators
- **Bear Researcher** (`tradingagents/agents/researchers/bear_researcher.py`): Argues *against* investing, citing risks, weaknesses, negative indicators
- They alternate for `max_debate_rounds` rounds (default: 1 round = 2 turns)
- Both pull from **BM25 memory** of past similar situations for learned lessons
- **Research Manager** (`tradingagents/agents/managers/research_manager.py`): Uses `deep_think_llm` to judge the debate. Produces an `investment_plan` with a BUY/SELL/HOLD recommendation plus strategic actions

### Phase 3: Trading Decision

- **Trader** (`tradingagents/agents/trader/trader.py`): Receives the investment plan, incorporates past memory reflections, and produces a concrete `trader_investment_plan` with a FINAL TRANSACTION PROPOSAL

### Phase 4: Risk Assessment Debate (3-way)

- **Aggressive Analyst** (`tradingagents/agents/risk_mgmt/aggressive_debator.py`): Champions bold, high-reward strategies
- **Conservative Analyst** (`tradingagents/agents/risk_mgmt/conservative_debator.py`): Emphasizes caution and downside protection
- **Neutral Analyst** (`tradingagents/agents/risk_mgmt/neutral_debator.py`): Provides balanced perspective
- They rotate (Aggressive → Conservative → Neutral → Aggressive...) for `max_risk_discuss_rounds` rounds (default: 1 round = 3 turns)
- **Risk Judge** (`tradingagents/agents/managers/risk_manager.py`): Uses `deep_think_llm` to evaluate the 3-way debate and produce the `final_trade_decision`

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
         │
         ├──▶ Bull Memory
         ├──▶ Bear Memory
         ├──▶ Trader Memory
         ├──▶ Invest Judge Memory
         └──▶ Risk Manager Memory
```

Each agent's decisions are reviewed against actual returns. The LLM generates lessons learned, which are stored in **BM25-indexed memory** (`tradingagents/agents/utils/memory.py`). On future runs, agents retrieve similar past situations to avoid repeating mistakes.

---

## Shared State (`AgentState`)

All agents communicate through a shared LangGraph state defined in `tradingagents/agents/utils/agent_states.py`:

- **Input**: `company_of_interest`, `trade_date`, `messages`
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
| `data_vendors` | Per-category data source | `yfinance` for all |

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
│       └── memory.py
├── dataflows/                 # Data fetching (yfinance, Alpha Vantage)
├── llm_clients/               # LLM provider abstraction (OpenAI, Ollama, Google, Anthropic)
└── default_config.py
```
