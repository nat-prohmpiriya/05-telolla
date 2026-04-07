import logging
from typing import Any

import httpx
from bs4 import BeautifulSoup

from tools.base import BaseTool

logger = logging.getLogger(__name__)


class URLReaderTool(BaseTool):
    @property
    def name(self) -> str:
        return "read_url"

    @property
    def description(self) -> str:
        return "Read and extract text content from a URL/webpage. Use this after web_search to get full article content. Returns the main text from the page."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to read content from",
                },
            },
            "required": ["url"],
        }

    async def execute(self, **kwargs: Any) -> str:
        url = kwargs.get("url", "")
        if not url:
            return "Error: no URL provided"

        try:
            async with httpx.AsyncClient(
                timeout=15,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                },
            ) as client:
                resp = await client.get(url)

            if resp.status_code != 200:
                return f"Error: HTTP {resp.status_code}"

            soup = BeautifulSoup(resp.text, "html.parser")

            # remove script, style, nav, footer, header
            for tag in soup(["script", "style", "nav", "footer", "header", "aside", "iframe"]):
                tag.decompose()

            # try to find main content
            main = (
                soup.find("article")
                or soup.find("main")
                or soup.find("div", class_="content")
                or soup.find("div", id="content")
                or soup.body
            )

            if not main:
                return "Error: could not extract content from page"

            text = main.get_text(separator="\n", strip=True)

            # clean up excessive blank lines
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            text = "\n".join(lines)

            # limit to ~3000 chars for model context
            if len(text) > 3000:
                text = text[:3000] + "\n... (truncated)"

            return text if text else "Error: page has no readable text content"
        except Exception as e:
            return f"Error: {e}"
