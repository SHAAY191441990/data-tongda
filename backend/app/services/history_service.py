"""历史记录业务逻辑。"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.query_history import QueryHistory


async def get_user_history(
    db: AsyncSession,
    user_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    keyword: str = "",
) -> tuple[list[QueryHistory], int]:
    """获取用户的历史查询记录（分页 + 搜索）。"""
    query = select(QueryHistory).where(QueryHistory.user_id == user_id)

    # 关键字搜索（匹配自然语言查询）
    if keyword:
        query = query.where(QueryHistory.natural_query.contains(keyword))

    # 计数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    query = query.order_by(QueryHistory.created_at.desc()).offset(offset).limit(page_size)

    result = await db.execute(query)
    items = result.scalars().all()

    return list(items), total


async def get_history_detail(
    db: AsyncSession,
    history_id: uuid.UUID,
    user_id: uuid.UUID,
) -> QueryHistory | None:
    """获取历史详情（仅限自己的记录或管理员）。"""
    result = await db.execute(
        select(QueryHistory).where(
            QueryHistory.id == history_id,
            QueryHistory.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()
