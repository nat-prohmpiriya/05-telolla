from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from models.conversation import Conversation


class ConversationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_message(
        self, telegram_id: int, role: str, content: str, model: str
    ) -> Conversation:
        msg = Conversation(
            telegram_id=telegram_id, role=role, content=content, model=model
        )
        self.session.add(msg)
        await self.session.commit()
        return msg

    async def get_history(
        self, telegram_id: int, limit: int = 20
    ) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.telegram_id == telegram_id)
            .order_by(Conversation.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        rows = list(result.scalars().all())
        rows.reverse()
        return rows

    async def clear_history(self, telegram_id: int) -> int:
        stmt = delete(Conversation).where(Conversation.telegram_id == telegram_id)
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount
