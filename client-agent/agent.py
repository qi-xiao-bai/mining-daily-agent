"""
Client Agent — LangGraph StateGraph 统筹大脑
节点: parse_prompt → fetch_all_data → assemble → END
"""

import asyncio
import json
import os
from datetime import date
from typing import Annotated, Any

import operator
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from mcp.client.sse import sse_client
from mcp.client.session import ClientSession
from typing_extensions import TypedDict

load_dotenv()

LLM = ChatOpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
    model=os.getenv("LLM_MODEL", "my-codel"),
    temperature=0,
)

NEWS_PORT = int(os.getenv("NEWS_SERVER_PORT", "8091"))
PDF_PORT = int(os.getenv("PDF_SERVER_PORT", "8092"))
PRICE_PORT = int(os.getenv("PRICE_SERVER_PORT", "8093"))


# ── State ──────────────────────────────────────────────────────

class AgentState(TypedDict):
    user_prompt: str
    target_date: str
    keywords: list[str]
    symbols: list[dict[str, str]]          # [{"symbol": "GC=F", "commodity": "Gold"}]
    pdf_paths: list[str]
    news_data: list[dict[str, Any]]
    price_data: list[dict[str, Any]]
    pdf_reports: list[dict[str, Any]]
    markdown_final: str
    errors: Annotated[list[dict[str, Any]], operator.add]


# ── MCP 客户端 ──────────────────────────────────────────────────

async def _call_mcp_tool(
    port: int, tool_name: str, arguments: dict[str, Any]
) -> tuple[Any, dict[str, Any] | None]:
    """通用 MCP SSE 调用，返回 (data, error_or_none)。"""
    try:
        async with sse_client(f"http://127.0.0.1:{port}/sse") as (read, write):
            async with ClientSession(read, write) as session:
                await asyncio.wait_for(session.initialize(), timeout=10)
                result = await asyncio.wait_for(
                    session.call_tool(tool_name, arguments), timeout=30
                )
                text = ""
                for block in result.content:
                    if hasattr(block, "text"):
                        text = block.text
                    else:
                        text = str(block)
                return json.loads(text), None
    except Exception as exc:
        return None, {
            "server": tool_name,
            "port": port,
            "error": f"{type(exc).__name__}: {exc}",
        }


# ── 节点 1: 解析 ────────────────────────────────────────────────

async def parse_user_prompt(state: AgentState) -> dict[str, Any]:
    """LLM 解析用户自然语言，提取日期/关键词/价格代码/PDF 路径。"""
    prompt = state["user_prompt"]

    today_str = date.today().isoformat()
    system_msg = (
        "你是一个指令解析器。从用户输入中提取以下字段，返回纯 JSON，不要包含任何其他文字：\n"
        f"今天的日期是 {today_str}。\n"
        "{\n"
        '  "target_date": "ISO 日期 (YYYY-MM-DD)，未指定则用 null",\n'
        '  "keywords": ["关键词"],\n'
        '  "symbols": [{"symbol": "GC=F", "commodity": "Gold"}],\n'
        '  "pdf_paths": ["如果有PDF路径则填入"]\n'
        "}\n"
        "规则：\n"
        f"- 日期：今天是 {today_str}，「今天/昨天/明天」据此推算；用户给出了具体日期则保持原样；未提则 null\n"
        "- keywords: 提取所有矿业/矿产相关关键词\n"
        "- symbols: 金=GC=F/黄金=GC=F, 银=SI=F, 铜=HG=F, 碳酸锂=lc2407, 锂=lc2407, 铁矿石=SCO=F, 原油=CL=F\n"
        "- pdf_paths: 用户提到了绝对路径则提取，否则空列表\n"
    )

    resp = await LLM.ainvoke([("system", system_msg), ("user", prompt)])

    try:
        text = resp.content.strip()
        # strip potential markdown fences
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = {"target_date": None, "keywords": [], "symbols": [], "pdf_paths": []}

    target_date = parsed.get("target_date") or date.today().isoformat()

    return {
        "target_date": target_date,
        "keywords": parsed.get("keywords", []),
        "symbols": parsed.get("symbols", []),
        "pdf_paths": parsed.get("pdf_paths", []),
    }


# ── 节点 2: 并行数据获取 ────────────────────────────────────────

async def fetch_all_data(state: AgentState) -> dict[str, Any]:
    """并行调用 news / price / pdf 三个 MCP Server，优雅降级。"""
    keywords = state.get("keywords", []) or ["mining"]
    symbols = state.get("symbols", [])
    pdf_paths = state.get("pdf_paths", [])

    kw_str = ",".join(keywords) if keywords else "mining"
    news_future = _call_mcp_tool(
        NEWS_PORT, "news_search", {"keywords": kw_str, "limit": 10}
    )

    price_futures = [
        _call_mcp_tool(
            PRICE_PORT,
            "price_latest",
            {"symbol": s["symbol"], "commodity": s["commodity"]},
        )
        for s in symbols
    ]

    pdf_futures = [
        _call_mcp_tool(
            PDF_PORT,
            "pdf_parse",
            {"file_path": p, "query": "提取储量表格 资源量"},
        )
        for p in pdf_paths
    ]

    # 所有任务并发
    all_tasks = [news_future] + price_futures + pdf_futures
    results = await asyncio.gather(*all_tasks)

    errors: list[dict[str, Any]] = []
    news_data: list[dict[str, Any]] = []
    price_data: list[dict[str, Any]] = []
    pdf_reports: list[dict[str, Any]] = []

    idx = 0

    # news
    data, err = results[idx]
    idx += 1
    if err:
        errors.append({**err, "label": "news"})
    elif isinstance(data, list):
        news_data = data
    elif isinstance(data, dict):
        news_data = [data]

    # prices
    for s in symbols:
        data, err = results[idx]
        idx += 1
        if err:
            errors.append({**err, "symbol": s["symbol"], "label": "price"})
        elif data:
            price_data.append(data)

    # pdfs
    for p in pdf_paths:
        data, err = results[idx]
        idx += 1
        if err:
            errors.append({**err, "file_path": p, "label": "pdf"})
        elif data:
            pdf_reports.append(data)

    return {
        "news_data": news_data,
        "price_data": price_data,
        "pdf_reports": pdf_reports,
        "errors": errors,
    }


# ── 节点 3: 组装 ────────────────────────────────────────────────

async def assemble_markdown(state: AgentState) -> dict[str, Any]:
    """将新闻/价格/PDF 数据填入 Jinja2 模板。"""
    from pathlib import Path

    from jinja2 import Environment, FileSystemLoader, select_autoescape

    template_dir = Path(__file__).parent
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(),
    )
    template = env.get_template("template.md")

    now_str = date.today().isoformat()

    markdown = template.render(
        date=state.get("target_date", now_str),
        generated_at=now_str,
        news=state.get("news_data", []),
        prices=state.get("price_data", []),
        pdf_reports=state.get("pdf_reports", []),
        errors=state.get("errors", []),
        keywords=state.get("keywords", []),
    )

    return {"markdown_final": markdown}


# ── 构建图 ──────────────────────────────────────────────────────

def build_agent() -> StateGraph:
    workflow = StateGraph(AgentState)

    workflow.add_node("parse_prompt", parse_user_prompt)
    workflow.add_node("fetch_all_data", fetch_all_data)
    workflow.add_node("assemble", assemble_markdown)

    workflow.set_entry_point("parse_prompt")
    workflow.add_edge("parse_prompt", "fetch_all_data")
    workflow.add_edge("fetch_all_data", "assemble")
    workflow.add_edge("assemble", END)

    return workflow.compile()


agent = build_agent()