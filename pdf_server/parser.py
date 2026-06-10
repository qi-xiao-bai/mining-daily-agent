"""
pdf-server 双引擎 PDF 解析器
- pymupdf: 快速文本提取
- pdfplumber: 表格识别与结构化提取
"""

import fitz  # pymupdf
import pdfplumber
from typing import Any

# ── 引擎选择关键字 ─────────────────────────────────────────────
# 请求中包含以下任一关键词时，自动路由到 pdfplumber 表格模式
_TABLE_KEYWORDS = [
    "table", "表格", "reserves", "储量", "resource", "资源量",
    "43-101", "ni 43-101", "jorc", "estimate", "估算",
    "grade", "品位", "tonnage", "吨位", "measured", "indicated", "inferred",
]


def _needs_table_extraction(query: str) -> bool:
    """根据用户查询内容判断是否需要表格提取"""
    q = query.lower()
    return any(kw in q for kw in _TABLE_KEYWORDS)


# ── 引擎一: pymupdf 纯文本提取 ──────────────────────────────────

def extract_text_mupdf(file_path: str) -> dict[str, Any]:
    """
    使用 pymupdf 从 PDF 中提取纯文本。
    返回: {"success": bool, "text": str, "pages": int, "error": str|None}
    """
    result: dict[str, Any] = {
        "success": False,
        "text": "",
        "pages": 0,
        "error": None,
    }

    try:
        doc = fitz.open(file_path)
        result["pages"] = len(doc)

        parts: list[str] = []
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text()
            if text.strip():
                parts.append(f"--- Page {page_num} ---\n{text.strip()}")

        doc.close()
        result["text"] = "\n\n".join(parts)
        result["success"] = True
        return result

    except FileNotFoundError:
        result["error"] = f"文件不存在: {file_path}"
        return result
    except Exception as e:
        result["error"] = f"pymupdf 解析失败: {type(e).__name__}: {e}"
        return result


# ── 引擎二: pdfplumber 表格提取 ─────────────────────────────────

def extract_tables_plumber(file_path: str) -> dict[str, Any]:
    """
    使用 pdfplumber 从 PDF 中识别并提取表格。
    返回: {"success": bool, "tables": list[dict], "total_tables": int, "pages": int, "error": str|None}
    每张表格格式: {"page": int, "table_index": int, "headers": list[str], "rows": list[dict]}
    """
    result: dict[str, Any] = {
        "success": False,
        "tables": [],
        "total_tables": 0,
        "pages": 0,
        "error": None,
    }

    try:
        tables: list[dict[str, Any]] = []

        with pdfplumber.open(file_path) as pdf:
            result["pages"] = len(pdf.pages)

            for page_num, page in enumerate(pdf.pages, start=1):
                raw_tables = page.extract_tables()

                for ti, raw in enumerate(raw_tables):
                    if not raw or len(raw) < 2:
                        continue  # skip empty / header-only tables

                    # 第一行为表头
                    headers = [str(h).strip() if h else f"col_{i}" for i, h in enumerate(raw[0])]
                    rows: list[dict[str, str]] = []

                    for row_data in raw[1:]:
                        if not row_data or all(c is None or str(c).strip() == "" for c in row_data):
                            continue  # skip entirely empty rows
                        row: dict[str, str] = {}
                        for ci, cell in enumerate(row_data):
                            key = headers[ci] if ci < len(headers) else f"col_{ci}"
                            row[key] = str(cell).strip() if cell is not None else ""
                        rows.append(row)

                    if rows:
                        tables.append({
                            "page": page_num,
                            "table_index": ti,
                            "headers": headers,
                            "rows": rows,
                        })

        result["tables"] = tables
        result["total_tables"] = len(tables)
        result["success"] = True
        return result

    except FileNotFoundError:
        result["error"] = f"文件不存在: {file_path}"
        return result
    except Exception as e:
        result["error"] = f"pdfplumber 解析失败: {type(e).__name__}: {e}"
        return result


# ── 融合入口 ────────────────────────────────────────────────────

def parse_pdf(file_path: str, query: str = "") -> dict[str, Any]:
    """
    智能解析入口：根据 query 自动选择引擎。

    - query 含表格关键词 → 调用 extract_tables_plumber
    - query 为空或仅需正文   → 调用 extract_text_mupdf

    当 pdfplumber 模式下同时需要正文背景时，融合两个引擎的结果。

    返回: dict，结构取决于路由：
      文本模式: {"engine": "pymupdf", "text": str, "pages": int, ...}
      表格模式: {"engine": "pdfplumber", "tables": list[dict], "text": str, ...}
    """
    needs_tables = _needs_table_extraction(query) if query else False

    if not needs_tables:
        text_result = extract_text_mupdf(file_path)
        text_result["engine"] = "pymupdf"
        return text_result

    # 表格模式: 为主引擎，同时附带正文
    table_result = extract_tables_plumber(file_path)
    table_result["engine"] = "pdfplumber"

    # 融合: 同时提取正文作为背景
    text_result = extract_text_mupdf(file_path)
    if text_result["success"]:
        table_result["text"] = text_result["text"]
    else:
        table_result["text"] = ""

    return table_result