from datetime import datetime, timezone, timedelta
from typing import Any

from tools.base import BaseTool


class DateTimeTool(BaseTool):
    @property
    def name(self) -> str:
        return "datetime"

    @property
    def description(self) -> str:
        return "Get current date and time. Can specify timezone offset from UTC."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "utc_offset": {
                    "type": "number",
                    "description": "UTC offset in hours, e.g. 7 for Bangkok (UTC+7). Default is 7.",
                }
            },
            "required": [],
        }

    async def execute(self, **kwargs: Any) -> str:
        offset = kwargs.get("utc_offset", 7)
        tz = timezone(timedelta(hours=offset))
        now = datetime.now(tz)
        return now.strftime("%Y-%m-%d %H:%M:%S (UTC%+d)" % offset)
