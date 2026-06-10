"""PDF MCP Server -- MCP over HTTP SSE via FastMCP."""

from mcp.server.fastmcp import FastMCP

from parser import parse_pdf

mcp = FastMCP("PDF MCP Server", host="0.0.0.0", port=8092)


@mcp.tool()
async def pdf_parse(file_path: str, query: str = "") -> str:
    """Parse a PDF document and extract text or tables.

    Automatically routes to the appropriate engine based on query content:
    - Queries containing table/reserves/grade/43-101 keywords → pdfplumber table extraction
    - Otherwise → pymupdf fast text extraction

    Args:
        file_path: Absolute path to the PDF file.
        query: What to extract. E.g. "提取储量表格", "正文内容", "extract mineral resource table".

    Returns:
        JSON string with parsed content. Structure varies by engine:
        - pymupdf mode: {"engine": "pymupdf", "success": bool, "text": str, "pages": int, "error": str|null}
        - pdfplumber mode: {"engine": "pdfplumber", "success": bool, "tables": list, "total_tables": int, "text": str, "pages": int, "error": str|null}
    """
    import orjson

    result = parse_pdf(file_path, query)
    return orjson.dumps(
        result, option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS
    ).decode()


if __name__ == "__main__":
    mcp.run(transport="sse")