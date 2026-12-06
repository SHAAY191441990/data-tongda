"""查询 API 路由 - 包含 SSE 进度流。"""

import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sse_starlette.sse import EventSourceResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session, get_db, get_target_db, target_session
from app.middleware.auth_middleware import get_current_user
from app.middleware.rate_limit import check_rate_limit
from app.models.query_history import QueryHistory
from app.models.user import User
from app.schemas.query import QueryRequest, QueryResponse
from app.services.query_service import execute_query_pipeline
from app.utils.sse_manager import sse_manager

router = APIRouter(prefix="/api/query", tags=["查询"])


@router.post("/ask", response_model=QueryResponse)
async def ask_question(
    request: QueryRequest,
    req: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """提交自然语言查询，返回 query_id 用于连接 SSE。"""
    await check_rate_limit(req)

    query_id = str(uuid.uuid4())

    # 先创建查询历史记录，避免 SSE 流端点竞态 (后台任务可能还未创建)
    history = QueryHistory(
        id=uuid.UUID(query_id),
        user_id=user.id,
        natural_query=request.question,
        status="processing",
    )
    db.add(history)
    await db.commit()

    # 后台任务使用独立数据库 session，避免与请求 session 冲突
    asyncio.create_task(
        _background_query(query_id, request.question, user.id)
    )

    return QueryResponse(query_id=query_id, message="查询已提交")


async def _background_query(query_id: str, question: str, user_id: uuid.UUID):
    """在独立 session 中执行查询流水线。"""
    app_db = async_session()
    target_db = target_session()
    try:
        await execute_query_pipeline(
            question=question,
            user_id=user_id,
            target_db=target_db,
            app_db=app_db,
            query_id_override=query_id,
        )
    finally:
        await app_db.close()
        await target_db.close()


@router.get("/{query_id}/stream")
async def stream_query_progress(
    query_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """SSE 端点: 订阅查询流水线的进度事件。"""
    try:
        qid = uuid.UUID(query_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的查询 ID")

    result = await db.execute(
        select(QueryHistory).where(
            QueryHistory.id == qid,
            QueryHistory.user_id == user.id,
        )
    )
    history = result.scalar_one_or_none()
    if history is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查询记录不存在")

    queue = sse_manager._queues.get(query_id)
    if queue is None:
        async def send_cached_result():
            if history.status == "success":
                yield {
                    "event": "result",
                    "data": json.dumps({
                        "status": "success",
                        "query_id": query_id,
                        "columns": [],
                        "rows": history.result_preview or [],
                        "row_count": history.result_row_count or 0,
                        "generated_sql": history.generated_sql,
                        "duration_ms": history.duration_ms,
                    }, ensure_ascii=False),
                }
            else:
                yield {
                    "event": "error",
                    "data": json.dumps({
                        "status": history.status,
                        "message": history.error_message or "查询已完成",
                        "query_id": query_id,
                    }, ensure_ascii=False),
                }
        return EventSourceResponse(send_cached_result())

    async def event_generator():
        while True:
            event = await queue.get()
            if event is None:
                break
            event_type = event["event"]
            data = json.dumps(event["data"], ensure_ascii=False)
            yield {"event": event_type, "data": data}

    return EventSourceResponse(event_generator())


@router.get("/{query_id}/result")
async def get_query_result(
    query_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取查询完整结果（非 SSE）。"""
    try:
        qid = uuid.UUID(query_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的查询 ID")

    result = await db.execute(
        select(QueryHistory).where(
            QueryHistory.id == qid,
            QueryHistory.user_id == user.id,
        )
    )
    history = result.scalar_one_or_none()
    if history is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查询记录不存在")

    return {
        "query_id": str(history.id),
        "status": history.status,
        "natural_query": history.natural_query,
        "generated_sql": history.generated_sql,
        "result_preview": history.result_preview,
        "result_row_count": history.result_row_count,
        "error_message": history.error_message,
        "duration_ms": history.duration_ms,
        "created_at": history.created_at.isoformat() if history.created_at else None,
    }


@router.get("/{query_id}/export")
async def export_csv(
    query_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """导出查询结果为 CSV。"""
    from fastapi.responses import StreamingResponse
    import csv
    import io

    try:
        qid = uuid.UUID(query_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的查询 ID")

    result = await db.execute(
        select(QueryHistory).where(
            QueryHistory.id == qid,
            QueryHistory.user_id == user.id,
        )
    )
    history = result.scalar_one_or_none()
    if history is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="查询记录不存在")

    if history.status != "success":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="查询未成功，无法导出")

    target_db = None
    try:
        target_gen = get_target_db()
        target_db = await anext(target_gen)
        from sqlalchemy import text
        exec_result = await target_db.execute(text(history.generated_sql))
        rows = exec_result.fetchall()
        columns = list(exec_result.keys())
    finally:
        if target_db:
            try:
                await target_db.close()
            except Exception:
                pass

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns)
    for row in rows:
        writer.writerow(row)
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=query_{query_id[:8]}.csv"},
    )
