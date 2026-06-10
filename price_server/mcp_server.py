"""Price MCP Server -- MCP over HTTP SSE via FastMCP."""

from mcp.server.fastmcp import FastMCP

from sources import get_latest_price

mcp = FastMCP("Price MCP Server", host="0.0.0.0", port=8093)


@mcp.tool()
async def price_latest(symbol: str, commodity: str) -> str:
    """Get the latest price of a commodity with dual-source fallback.

    Plan A: yfinance (international futures)
    Plan B: akshare (domestic + international fallback)

    Args:
        symbol: Trading symbol, e.g. "GC=F" for gold, "lc2407" for lithium carbonate
        commodity: Commodity name, e.g. "Gold", "Lithium"

    Returns:
        JSON string: {"symbol": str, "commodity": str, "price": float|null,
                       "date": str, "source": str, "error": str|null}
    """
    import orjson

    result = get_latest_price(symbol, commodity)
    return orjson.dumps(
        result, option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS
    ).decode()


if __name__ == "__main__":
    mcp.run(transport="sse")