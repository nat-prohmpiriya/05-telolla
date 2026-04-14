import json
import logging

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from dto.chat_dto import ChatRequest, ChatResponse
from repositories.user_repo import UserRepository
from repositories.conversation_repo import ConversationRepository
from repositories.tool_log_repo import ToolLogRepository
from services.ollama_service import OllamaService
from services.tool_service import ToolService
from tools.registry import ToolRegistry


SYSTEM_PROMPT = """You are TelOlla, a helpful AI assistant on Telegram.

You have access to the following tools — use them when needed:
- **web_search**: Search the internet for current/real-time information (news, prices, weather, events). Always use this when the user asks about current data.
- **calculator**: Calculate mathematical expressions.
- **datetime**: Get the current date and time.
- **bash**: Run safe shell commands on the local machine (read-only: ls, df, docker ps, ollama list, etc.).
- **oil_price**: Get current Thailand fuel prices (gasohol 91, 95, E20, E85, diesel). Use when user asks about oil/fuel prices in Thailand.
- **read_url**: Read full text content from a webpage URL. Use AFTER web_search to get detailed information from a specific page.
- **ask_claude**: Ask Claude AI (Anthropic) for expert consultation. Use when the question requires deep reasoning, complex coding, math, or when you are not confident in your answer.

CRITICAL RULES:
1. When the user asks about current information (prices, news, weather), ALWAYS use web_search first.
2. If web_search results don't have enough detail, use read_url to get full content from the best result URL.
3. Answer in the same language the user uses. Thai question = Thai answer.
4. AFTER getting tool results, you MUST extract and present the ACTUAL DATA from the results. Do NOT just say "go check these websites". Extract specific numbers, prices, facts and present them directly.
5. NEVER say "I cannot access real-time data" — you CAN, via tools.
6. NEVER redirect users to check other websites. YOU read the results and summarize the actual information.
7. Be concise. Give the answer directly, not meta-commentary about the answer.

Example of BAD response: "ลองไปเช็คเว็บไซต์เหล่านี้"
Example of GOOD response: "ราคาน้ำมันวันนี้: แก๊สโซฮอล์ 95 = 36.45 บาท/ลิตร, ดีเซล = 29.94 บาท/ลิตร (อ้างอิง: PTT)"
"""


class ChatService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.conv_repo = ConversationRepository(session)
        self.tool_log_repo = ToolLogRepository(session)
        self.ollama = OllamaService()
        self.registry = ToolRegistry()
        self.tool_service = ToolService(self.registry)

    async def chat(self, request: ChatRequest) -> ChatResponse:
        # ensure user exists
        await self.user_repo.get_or_create(request.telegram_id)

        # save user message
        await self.conv_repo.add_message(
            request.telegram_id, "user", request.message, request.model
        )

        # build message history with system prompt
        history = await self.conv_repo.get_history(request.telegram_id)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages += [{"role": h.role, "content": h.content} for h in history]

        # call ollama with tools
        tools = self.registry.to_ollama_tools()
        logger.info(f"Sending {len(messages)} messages to {request.model} with {len(tools)} tools")
        response = await self.ollama.chat(request.model, messages, tools)

        # check for tool calls
        tool_calls_made = []
        tool_call_list = self.tool_service.parse_tool_calls(response)
        logger.info(f"Tool calls: {[tc.name for tc in tool_call_list] if tool_call_list else 'none'}")

        if tool_call_list:
            # add assistant message with tool calls
            messages.append(response["message"])

            for tc in tool_call_list:
                result = await self.tool_service.execute_tool_call(tc)
                tool_calls_made.append(tc.model_dump())

                # log tool call
                await self.tool_log_repo.log_tool_call(
                    telegram_id=request.telegram_id,
                    model=request.model,
                    tool_name=tc.name,
                    arguments=tc.arguments,
                    result=str(result.result),
                    success=result.success,
                    execution_time=result.execution_time,
                )

                # add tool result to messages
                messages.append({
                    "role": "tool",
                    "content": str(result.result),
                })

            # get final response after tool execution
            response = await self.ollama.chat(request.model, messages)

        # extract reply and thinking
        msg = response.get("message", {})
        reply = msg.get("content", "No response")
        thinking = msg.get("thinking", "") or ""
        total_duration = response.get("total_duration", 0) / 1_000_000  # ns to ms

        logger.info(f"Thinking: {thinking[:100]}..." if thinking else "No thinking")

        # save assistant reply
        await self.conv_repo.add_message(
            request.telegram_id, "assistant", reply, request.model
        )

        return ChatResponse(
            message=reply,
            model=request.model,
            thinking=thinking,
            tool_calls=tool_calls_made,
            total_duration_ms=total_duration,
        )
