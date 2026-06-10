"""News MCP Server -- MCP over HTTP SSE via FastMCP."""

from mcp.server.fastmcp import FastMCP

from fetcher import fetch_all_feeds, search_articles

with open("/tmp/debug_mcp.log", "w") as f:
    f.write("[DEBUG mcp_server] Module loaded\n")

mcp = FastMCP("News MCP Server", host="0.0.0.0", port=8091)


@mcp.tool()
async def news_search(keywords: str, limit: int = 10) -> str:
    """Search mining news articles by comma-separated keywords.

    Args:
        keywords: Comma-separated search keywords (e.g. "Pilbara,lithium,gold").
        limit: Maximum number of articles to return (default 10).

    Returns:
        JSON string of matching articles with fields: title, summary, url,
        source, published_at, tags.
    """
    kw_list = [k.strip() for k in keywords.split(",") if k.strip()]

    articles = await fetch_all_feeds()
    results = search_articles(articles, kw_list, limit)

    clean = [{k: v for k, v in r.items() if k != "dedup_hash"} for r in results]
    return _to_json(clean)


@mcp.tool()
async def news_fetch(date: str) -> str:
    """Fetch news articles for a specific date (ISO format, e.g. '2026-06-09').

    Args:
        date: Target date in ISO format.

    Returns:
        JSON string of matching articles.
    """
    articles = await fetch_all_feeds()
    filtered = [a for a in articles if a["published_at"].startswith(date)]
    clean = [{k: v for k, v in a.items() if k != "dedup_hash"} for a in filtered]
    return _to_json(clean)


@mcp.tool()
async def news_summary(article_text: str) -> dict:
    """Summarize a news article text.

    The MCP server returns a shortened text (no LLM available in this phase).
    Client Agent should inject an LLM call for summarization.
    """
    from textwrap import shorten
    with open("/tmp/debug_mcp.log", "a") as f:
        f.write(f"[DEBUG news_summary] CALLED text_len={len(article_text)}\n")
    return {
        "summary": shorten(article_text, 500),
        "note": "LLM summarization to be handled by Client Agent",
    }


def _to_json(data: list[dict]) -> str:
    """Serialize a list of dicts to a JSON string."""
    import orjson
    return orjson.dumps(
        data, option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS
    ).decode()


if __name__ == "__main__":
    mcp.run(transport="sse")
