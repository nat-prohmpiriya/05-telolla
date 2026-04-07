from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from services.ollama_service import OllamaService
from database import get_session
from repositories.user_repo import UserRepository
from repositories.conversation_repo import ConversationRepository
from repositories.tool_log_repo import ToolLogRepository
from tools.registry import ToolRegistry


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "สวัสดี! ผมคือ TelOlla Bot\n\n"
        "คุยกับ AI ผ่าน Ollama ได้เลย!\n\n"
        "Commands:\n"
        "/model <name> — เปลี่ยน model\n"
        "/models — ดู model ที่มี\n"
        "/clear — ล้างประวัติแชท\n"
        "/tools — ดู tools ที่มี\n"
        "/stats — ดูสถิติ tool calling\n"
        "/help — วิธีใช้"
    )


async def list_models(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ollama = OllamaService()
    models = await ollama.list_models()
    text = "Models ที่มี:\n" + "\n".join(f"• {m}" for m in models)
    await update.message.reply_text(text)


async def set_model(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("ใช้: /model <name>\nเช่น /model gemma4:e4b")
        return

    model_name = context.args[0]
    async with get_session() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_or_create(
            update.effective_user.id, update.effective_user.username
        )
        await user_repo.update_model(update.effective_user.id, model_name)

    await update.message.reply_text(f"เปลี่ยน model เป็น: {model_name}")


async def clear_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    async with get_session() as session:
        conv_repo = ConversationRepository(session)
        count = await conv_repo.clear_history(update.effective_user.id)

    await update.message.reply_text(f"ล้างประวัติแชทแล้ว ({count} messages)")


async def list_tools(update: Update, context: ContextTypes.DEFAULT_TYPE):
    registry = ToolRegistry()
    tools = registry.list_tools()
    text = "Tools ที่มี:\n" + "\n".join(f"• {t}" for t in tools)
    await update.message.reply_text(text)


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    async with get_session() as session:
        tool_log_repo = ToolLogRepository(session)
        data = await tool_log_repo.get_stats()

    text = (
        f"Tool Calling Stats:\n"
        f"Total calls: {data['total']}\n"
        f"Success: {data['success']}\n"
        f"Fail: {data['fail']}\n"
        f"Accuracy: {data['accuracy']:.1f}%\n"
        f"Avg time: {data['avg_time_ms']:.1f}ms"
    )
    await update.message.reply_text(text)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "TelOlla — Telegram + Ollama Bot\n\n"
        "พิมพ์ข้อความเพื่อคุยกับ AI\n"
        "AI สามารถใช้ tools ได้อัตโนมัติ\n\n"
        "/model <name> — เปลี่ยน model\n"
        "/models — ดู model ที่มี\n"
        "/clear — ล้างประวัติแชท\n"
        "/tools — ดู tools ที่มี\n"
        "/stats — ดูสถิติ tool calling"
    )


def register_command_handlers(app: Application):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("models", list_models))
    app.add_handler(CommandHandler("model", set_model))
    app.add_handler(CommandHandler("clear", clear_history))
    app.add_handler(CommandHandler("tools", list_tools))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("help", help_cmd))
