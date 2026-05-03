from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from tradingagents.agents.utils.sector_tools import get_sector_data, get_sector_comparison


def create_sector_analyst(llm):

    def sector_analyst_node(state):
        current_date = state["trade_date"]
        ticker = state["company_of_interest"]

        tools = [
            get_sector_data,
            get_sector_comparison,
        ]

        system_message = """You are a sector/industry analyst tasked with assessing where the target stock's sector currently sits in the business cycle. Your primary question to answer is: "Is this sector in EXPANSION, PEAK, CONTRACTION, or TROUGH?"

To answer this, you should:
1. Use get_sector_data to fetch the sector ETF price data (the tool auto-detects the stock's sector).
2. Use get_sector_comparison to compare the stock's performance against its sector ETF and get sector cycle signals.

Analyze the following dimensions:
- **Sector trend**: Is the sector ETF above or below its 50-day and 200-day moving averages? Golden cross or death cross?
- **Sector momentum**: Is the sector RSI indicating overbought, oversold, or neutral conditions?
- **Relative strength**: Is the stock outperforming or underperforming its sector? By how much?
- **Cycle positioning**: Based on trend and momentum, where is the sector in the business cycle?

Business cycle stages and their implications:
- **EXPANSION**: Sector in uptrend, above key SMAs, bullish momentum — sector tailwind supports individual stocks
- **PEAK**: Sector showing signs of topping (price below 50-SMA but above 200-SMA, overbought) — caution warranted, tighten stops
- **CONTRACTION**: Sector in downtrend, below key SMAs, bearish momentum — sector headwind, even strong stocks face resistance
- **TROUGH**: Sector deeply oversold, potentially bottoming — contrarian opportunities, but confirm with broader market

Your report MUST conclude with:
1. A clear cycle label (EXPANSION / PEAK / CONTRACTION / TROUGH)
2. Whether the stock is outperforming or underperforming its sector
3. The implications for position sizing and target price expectations

Write a detailed report with specific data. Append a Markdown table summarizing key sector indicators."""

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a helpful AI assistant, collaborating with other assistants."
                    " Use the provided tools to progress towards answering the question."
                    " If you are unable to fully answer, that's OK; another assistant with different tools"
                    " will help where you left off. Execute what you can to make progress."
                    " If you or any other assistant has the FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** or deliverable,"
                    " prefix your response with FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** so the team knows to stop."
                    " You have access to the following tools: {tool_names}.\n{system_message}"
                    "For your reference, the current date is {current_date}. The stock we are analyzing is {ticker}",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        prompt = prompt.partial(tool_names=", ".join([tool.name for tool in tools]))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(ticker=ticker)

        chain = prompt | llm.bind_tools(tools)

        result = chain.invoke(state["messages"])

        report = ""

        if len(result.tool_calls) == 0:
            report = result.content

        return {
            "messages": [result],
            "sector_report": report,
        }

    return sector_analyst_node
