import ollama

from config import OLLAMA_BASE_URL


class OllamaService:
    def __init__(self):
        self.client = ollama.AsyncClient(host=OLLAMA_BASE_URL)

    async def chat(
        self,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        think: bool = True,
    ) -> dict:
        response = await self.client.chat(
            model=model,
            messages=messages,
            tools=tools or [],
            think=think,
        )
        return response

    async def list_models(self) -> list[str]:
        response = await self.client.list()
        return [m.model for m in response.models]

    async def check_health(self) -> bool:
        try:
            await self.client.list()
            return True
        except Exception:
            return False
