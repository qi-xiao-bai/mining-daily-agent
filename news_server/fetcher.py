"""RSS feed fetcher — crawl, deduplicate, and search."""

import asyncio
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import feedparser
import httpx
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from sources import load_sources

_CACHE_PATH = Path(__file__).parent / ".feed_cache.json"


def _hash_url(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()[:12]


@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=5))
async def _fetch_feed(feed_url: str) -> feedparser.FeedParserDict:
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(feed_url)
        resp.raise_for_status()
        return feedparser.parse(resp.text)


async def _fetch_rss_feeds() -> list[dict]:
    sources = load_sources()
    results = await asyncio.gather(
        *[_fetch_feed(s["url"]) for s in sources], return_exceptions=True
    )

    articles: list[dict] = []
    seen_hashes: set[str] = set()

    for source_cfg, feed in zip(sources, results):
        if isinstance(feed, Exception):
            logger.warning("Feed {} failed: {}", source_cfg["name"], feed)
            continue

        for entry in feed.entries:
            url = entry.get("link", "")
            if not url:
                continue
            h = _hash_url(url)
            if h in seen_hashes:
                continue
            seen_hashes.add(h)

            published = ""
            if getattr(entry, "published_parsed", None):
                published = datetime.fromtimestamp(
                    time.mktime(entry.published_parsed), tz=UTC
                ).isoformat()

            articles.append({
                "title": entry.get("title", ""),
                "summary": entry.get("summary", entry.get("description", "")),
                "url": url,
                "source": source_cfg["name"],
                "published_at": published,
                "tags": source_cfg["tags"],
                "dedup_hash": h,
            })

    articles.sort(key=lambda a: a["published_at"], reverse=True)
    return articles


def _load_cache() -> list[dict]:
    """加载缓存文章，返回空列表而非抛异常。"""
    if not _CACHE_PATH.exists():
        return []
    try:
        with open(_CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        logger.warning("Failed to load cache from {}", _CACHE_PATH)
        return []


async def fetch_all_feeds() -> list[dict]:
    articles = await _fetch_rss_feeds()

    # 缓存始终作为补充源：RSS 返回 0 篇时兜底，有文章时去重合并
    cached = _load_cache()
    if cached:
        seen = {a.get("dedup_hash") for a in articles}
        for art in cached:
            if art.get("dedup_hash") not in seen:
                articles.append(art)
        articles.sort(key=lambda a: a.get("published_at", ""), reverse=True)
        logger.info("Merged {} cache articles, total {}", len(cached), len(articles))

    return articles


def search_articles(
    articles: list[dict], keywords: list[str], limit: int = 10
) -> list[dict]:
    kw_lower = [k.lower() for k in keywords]
    results: list[tuple[int, dict]] = []

    for art in articles:
        text = (art["title"] + " " + art["summary"]).lower()
        score = sum(1 for kw in kw_lower if kw in text)
        if score > 0:
            results.append((score, art))

    results.sort(key=lambda x: (x[0], x[1]["published_at"]), reverse=True)
    return [a for _, a in results[:limit]]
