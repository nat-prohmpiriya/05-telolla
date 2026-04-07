import json

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.tool_log import ToolLog


class ToolLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log_tool_call(
        self,
        telegram_id: int,
        model: str,
        tool_name: str,
        arguments: dict,
        result: str,
        success: bool,
        execution_time: float,
    ) -> ToolLog:
        log = ToolLog(
            telegram_id=telegram_id,
            model=model,
            tool_name=tool_name,
            arguments=json.dumps(arguments),
            result=result,
            success=success,
            execution_time=execution_time,
        )
        self.session.add(log)
        await self.session.commit()
        return log

    async def get_stats(self, model: str | None = None) -> dict:
        stmt = select(
            func.count(ToolLog.id).label("total"),
            func.sum(ToolLog.success.cast(int)).label("success_count"),
            func.avg(ToolLog.execution_time).label("avg_time"),
        )
        if model:
            stmt = stmt.where(ToolLog.model == model)
        result = await self.session.execute(stmt)
        row = result.one()
        total = row.total or 0
        success_count = row.success_count or 0
        return {
            "total": total,
            "success": success_count,
            "fail": total - success_count,
            "accuracy": (success_count / total * 100) if total > 0 else 0,
            "avg_time_ms": round(row.avg_time or 0, 2),
        }
