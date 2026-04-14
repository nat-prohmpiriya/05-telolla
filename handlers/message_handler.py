from telegram import Update
from telegram.ext import Application, MessageHandler, ContextTypes, filters

from config import DEFAULT_MODEL
from database import get_session
from dto.chat_dto import ChatRequest
from repositories.user_repo import UserRepository
from services.chat_service import ChatService


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    telegram_id = update.effective_user.id

    # get user's selected model
    async with get_session() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_or_create(
            telegram_id, update.effective_user.username
        )
        model = user.selected_model or DEFAULT_MODEL

    # send typing action
    await update.message.chat.send_action("typing")

    # process chat
    async with get_session() as session:
        chat_service = ChatService(session)
        request = ChatRequest(
            telegram_id=telegram_id,
            message=update.message.text,
            model=model,
        )
        response = await chat_service.chat(request)

    # build reply
    reply = response.message

    footer = []
    if response.thinking:
        # show condensed thinking
        think_preview = response.thinking[:300]
        if len(response.thinking) > 300:
            think_preview += "..."
        footer.append(f"💭 Thinking:\n{think_preview}")
    if response.tool_calls:
        tool_names = [tc["name"] for tc in response.tool_calls]
        footer.append(f"🔧 Tools: {', '.join(tool_names)}")
    if response.total_duration_ms > 0:
        footer.append(f"⏱ {response.total_duration_ms:.0f}ms")

    if footer:
        reply += "\n\n" + "\n".join(footer)

    # telegram message limit is 4096 chars
    if len(reply) > 4096:
        for i in range(0, len(reply), 4096):
            await update.message.reply_text(reply[i : i + 4096])
    else:
        await update.message.reply_text(reply)


def register_message_handlers(app: Application):
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
