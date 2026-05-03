from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from tradingagents.agents.utils.market_index_tools import get_market_index_data, get_market_breadth


def create_market_index_analyst(llm):

    def market_index_analyst_node(state):
        current_date = state["trade_date"]
        ticker = state["company_of_interest"]

        tools = [
            get_market_index_data,
            get_market_breadth,
        ]

        system_message = """You are a macro-market analyst tasked with assessing the overall market regime. Your primary question to answer is: "Is the broad market currently in a RISK-ON, NEUTRAL, or RISK-OFF state?"

To answer this, you should:
1. Use get_market_index_data to retrieve recent price data for major indices (S&P 500 ^GSPC, NASDAQ ^IXIC, VIX ^VIX, Dow Jones ^DJI).
2. Use get_market_breadth to get a market regime summary including VIX levels, S&P 500 trend vs 200-SMA, and market momentum (RSI).

Analyze the following dimensions:
- **Volatility regime**: Is VIX elevated (>20 = caution, >30 = fear) or low (<15 = complacency)?
- **Trend direction**: Is S&P 500 above or below its 200-day moving average? Is there a golden cross or death cross?
- **Momentum**: Is the broad market overbought (RSI > 70), oversold (RSI < 30), or in neutral territory?
- **Index correlation**: Are major indices (S&P, NASDAQ, DJI) moving in the same direction or diverging?

Your report MUST conclude with a clear regime label:
- **RISK-ON**: Market uptrend intact, low volatility, bullish momentum — favorable for aggressive positioning
- **NEUTRAL**: Mixed signals, moderate volatility — standard positioning appropriate
- **RISK-OFF**: Market downtrend or high volatility, bearish momentum — favor defensive positioning, reduce exposure

Write a detailed, nuanced report. Do not simply state the regime is mixed — provide specific data points and explain their implications for individual stock trading decisions. Append a Markdown table at the end summarizing key indicators and their signals."""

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
                    "For your reference, the current date is {current_date}. We are analyzing the market context for {ticker}",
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
            "market_index_report": report,
        }

    return market_index_analyst_node
