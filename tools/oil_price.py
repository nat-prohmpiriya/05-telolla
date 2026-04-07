import json
from typing import Any

import httpx

from tools.base import BaseTool


class OilPriceTool(BaseTool):
    @property
    def name(self) -> str:
        return "oil_price"

    @property
    def description(self) -> str:
        return "Get current Thailand oil/fuel prices (gasohol 91, 95, E20, E85, diesel, etc.) from Bangchak API. Use when user asks about oil or fuel prices in Thailand."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
            "required": [],
        }

    async def execute(self, **kwargs: Any) -> str:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get("https://www.bangchak.co.th/api/oilprice")
                data = resp.json()

            items = data.get("data", {}).get("items", [])
            if not items:
                return "Error: no oil price data returned"

            remark = data.get("data", {}).get("remark_th", "")
            lines = ["ราคาน้ำมันวันนี้ (บางจาก):"]
            for item in items:
                name = item["OilName"]
                price = item["PriceToday"]
                diff = item["PriceToday"] - item["PriceYesterday"]
                sign = "+" if diff > 0 else ""
                change = f" ({sign}{diff:.2f})" if diff != 0 else ""
                lines.append(f"• {name}: {price:.2f} บาท/ลิตร{change}")

            lines.append(f"\n{remark}")
            return "\n".join(lines)
        except Exception as e:
            return f"Error: {e}"
