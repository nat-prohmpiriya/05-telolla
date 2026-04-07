import logging
import os
from typing import Any

import httpx
from duckduckgo_search import DDGS

from tools.base import BaseTool

logger = logging.getLogger(__name__)

SEARXNG_URL = os.getenv("SEARXNG_URL", "http://100.84.22.39:8888")
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY", "")


class WebSearchTool(BaseTool):
    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "Search the internet for current information. Returns top results with title, URL, and snippet. Works well with both Thai and English queries."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query string",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Number of results to return (default 5, max 10)",
                },
            },
            "required": ["query"],
        }

    async def execute(self, **kwargs: Any) -> str:
        query = kwargs.get("query", "")
        max_results = min(kwargs.get("max_results", 5), 10)

        # Priority: SearXNG → Brave → DuckDuckGo
        result = await self._searxng_search(query, max_results)
        if result:
            return result

        if BRAVE_API_KEY:
            result = await self._brave_search(query, max_results)
            if result:
                return result

        return self._ddg_search(query, max_results)

    async def _searxng_search(self, query: str, max_results: int) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    f"{SEARXNG_URL}/search",
                    params={
                        "q": query,
                        "format": "json",
                        "language": "th",
                    },
                )
                if resp.status_code != 200:
                    logger.error(f"SearXNG HTTP {resp.status_code}")
                    return None

                data = resp.json()
                results = data.get("results", [])[:max_results]
                if not results:
                    return None

                output = []
                for i, r in enumerate(results, 1):
                    title = r.get("title", "")
                    url = r.get("url", "")
                    content = r.get("content", "")
                    engines = ", ".join(r.get("engines", []))
                    output.append(
                        f"{i}. {title}\n   {url}\n   {content}\n   [sources: {engines}]"
                    )
                logger.info(f"SearXNG returned {len(results)} results for: {query}")
                return "\n\n".join(output)
        except Exception as e:
            logger.error(f"SearXNG error: {e}")
            return None

    async def _brave_search(self, query: str, max_results: int) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    params={"q": query, "count": max_results, "search_lang": "th"},
                    headers={
                        "Accept": "application/json",
                        "Accept-Encoding": "gzip",
                        "X-Subscription-Token": BRAVE_API_KEY,
                    },
                )
                if resp.status_code != 200:
                    return None

                data = resp.json()
                results = data.get("web", {}).get("results", [])
                if not results:
                    return None

                output = []
                for i, r in enumerate(results, 1):
                    desc = r.get("description", "")
                    output.append(
                        f"{i}. {r['title']}\n   {r['url']}\n   {desc}"
                    )
                return "\n\n".join(output)
        except Exception as e:
            logger.error(f"Brave search error: {e}")
            return None

    def _ddg_search(self, query: str, max_results: int) -> str:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, region="th-th", max_results=max_results))

            if not results:
                with DDGS() as ddgs:
                    results = list(ddgs.text(query, max_results=max_results))

            if not results:
                return "No results found."

            output = []
            for i, r in enumerate(results, 1):
                output.append(
                    f"{i}. {r['title']}\n   {r['href']}\n   {r['body']}"
                )
            return "\n\n".join(output)
        except Exception as e:
            return f"Error: {e}"
