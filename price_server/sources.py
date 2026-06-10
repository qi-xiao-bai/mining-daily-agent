"""
price-server 双数据源价格获取器
- Plan A: yfinance (国际期货)
- Plan B: akshare 降级 (国内 + 国际)
"""

import datetime as _dt
from typing import Any


def get_latest_price(symbol: str, commodity: str) -> dict[str, Any]:
    """
    获取商品最新价格，yfinance 优先，失败自动降级到 akshare。

    Args:
        symbol: 交易代码，如 "GC=F" (黄金) / "lc2407" (碳酸锂)
        commodity: 商品名称，如 "Gold" / "Lithium"

    Returns:
        {"symbol": str, "price": float|None, "date": str, "source": str, "error": str|None}
    """
    # ── Plan A: yfinance ──
    try:
        result = _fetch_yfinance(symbol, commodity)
        if result["price"] is not None:
            return result
    except Exception as exc:
        pass  # fall through to Plan B

    # ── Plan B: akshare ──
    try:
        result = _fetch_akshare(symbol, commodity)
        if result["price"] is not None:
            return result
    except Exception as exc:
        return {
            "symbol": symbol,
            "commodity": commodity,
            "price": None,
            "date": "",
            "source": "failed",
            "error": f"yfinance + akshare 均失败: {type(exc).__name__}: {exc}",
        }

    # Both returned None price
    return {
        "symbol": symbol,
        "commodity": commodity,
        "price": None,
        "date": "",
        "source": "failed",
        "error": "双数据源均未获取到有效价格",
    }


def _fetch_yfinance(symbol: str, commodity: str) -> dict[str, Any]:
    """Plan A: yfinance.Ticker().history()"""
    import yfinance as yf

    ticker = yf.Ticker(symbol)
    df = ticker.history(period="5d")

    if df.empty:
        return {
            "symbol": symbol,
            "commodity": commodity,
            "price": None,
            "date": "",
            "source": "yfinance",
            "error": "yfinance 返回空数据",
        }

    latest = df.iloc[-1]
    price = float(latest["Close"])
    date_str = str(latest.name.date()) if hasattr(latest.name, "date") else str(latest.name)

    return {
        "symbol": symbol,
        "commodity": commodity,
        "price": price,
        "date": date_str,
        "source": "yfinance",
        "error": None,
    }


def _fetch_akshare(symbol: str, commodity: str) -> dict[str, Any]:
    """Plan B: akshare 降级，自动判断国际/国内期货"""
    import akshare as ak

    clean_sym = symbol.upper().replace("=F", "").strip()

    # 尝试国际期货 (COMEX / NYMEX)
    try:
        df = ak.futures_foreign_commodity_realtime(symbol=clean_sym)
        if not df.empty:
            row = df.iloc[0]
            price = float(row["最新价"])
            date_str = str(row["日期"])
            return {
                "symbol": symbol,
                "commodity": commodity,
                "price": price,
                "date": date_str,
                "source": "akshare",
                "error": None,
            }
    except Exception:
        pass

    # 尝试国内期货 (sina)
    try:
        df = ak.futures_main_sina(symbol=symbol.lower())
        if not df.empty:
            row = df.iloc[-1]
            price = float(row["收盘价"])
            date_str = str(row["日期"])
            return {
                "symbol": symbol,
                "commodity": commodity,
                "price": price,
                "date": date_str,
                "source": "akshare",
                "error": None,
            }
    except Exception:
        pass

    return {
        "symbol": symbol,
        "commodity": commodity,
        "price": None,
        "date": "",
        "source": "akshare",
        "error": "akshare 未找到该品种",
    }