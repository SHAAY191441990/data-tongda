"""历史记录 API 路由。"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.history import HistoryDetailResponse, HistoryListItem, HistoryListResponse
from app.services.history_service import get_history_detail, get_user_history

router = APIRouter(prefix="/api/history", tags=["历史记录"])


@router.get("", response_model=HistoryListResponse)
async def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    keyword: str = Query(default=""),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户的历史查询记录列表（分页 + 搜索）。"""
    items, total = await get_user_history(
        db, user_id=user.id, page=page, page_size=page_size, keyword=keyword
    )

    return HistoryListResponse(
        items=[
            HistoryListItem(
                id=str(item.id),
                natural_query=item.natural_query,
                status=item.status,
                created_at=item.created_at,
                result_row_count=item.result_row_count,
                duration_ms=item.duration_ms,
            )
            for item in items
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{history_id}", response_model=HistoryDetailResponse)
async def get_detail(
    history_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取历史记录详情。"""
    from uuid import UUID

    try:
        hid = UUID(history_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的 ID 格式")

    # 管理员可以查看所有记录
    if user.role == "admin":
        from sqlalchemy import select
        from app.models.query_history import QueryHistory
        result = await db.execute(select(QueryHistory).where(QueryHistory.id == hid))
        history = result.scalar_one_or_none()
    else:
        history = await get_history_detail(db, history_id=hid, user_id=user.id)

    if history is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")

    return HistoryDetailResponse(
        id=str(history.id),
        natural_query=history.natural_query,
        generated_sql=history.generated_sql,
        status=history.status,
        error_message=history.error_message,
        duration_ms=history.duration_ms,
        result_row_count=history.result_row_count,
        result_preview=history.result_preview,
        extracted_terms=history.extracted_terms,
        recalled_fields=history.recalled_fields,
        created_at=history.created_at,
    )
