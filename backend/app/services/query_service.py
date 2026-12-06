"""NL→SQL 流水线编排服务 - 获取 Schema → 单次 AI 调用生成 SQL → 校验 → 执行。"""

import time
import uuid

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.query_history import QueryHistory
from app.services.nlp_service import generate_sql_direct
from app.services.sql_validator import SQLValidationError, sanitize_sql, validate_sql
from app.utils.sse_manager import sse_manager


async def get_schema_context(db: AsyncSession) -> str:
    """从目标数据库获取 schema 元数据作为上下文。"""
    try:
        result = await db.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT GLOB 'sqlite_*' AND name NOT GLOB '_*' ORDER BY name"
        ))
        table_names = [row[0] for row in result.fetchall()]

        if not table_names:
            return ""

        schema_parts = []
        for tname in table_names:
            cols_result = await db.execute(text(f"PRAGMA table_info('{tname}')"))
            columns = cols_result.fetchall()

            cols_desc = []
            for col in columns:
                col_name = col[1]
                col_type = col[2] or "TEXT"
                extras = []
                if col[5]:
                    extras.append("PRIMARY KEY")
                if col[3]:
                    extras.append("NOT NULL")
                extra_str = " " + " ".join(extras) if extras else ""
                cols_desc.append(f"    {col_name} {col_type}{extra_str}")

            schema_parts.append(f"表 {tname}:\n" + "\n".join(cols_desc))

        return "\n\n".join(schema_parts)
    except Exception as e:
        return ""


async def execute_query_pipeline(
    question: str,
    user_id: uuid.UUID,
    target_db: AsyncSession,
    app_db: AsyncSession,
    query_id_override: str | None = None,
) -> dict:
    """执行简化的 NL→SQL 流水线。

    流程: 获取Schema → 单次AI生成SQL → 安全校验 → 执行 → 记录历史
    """
    query_id = query_id_override or str(uuid.uuid4())
    start_time = time.time()

    # 查找已创建的查询记录（API 层已预创建），不存在则新建
    result = await app_db.execute(
        select(QueryHistory).where(QueryHistory.id == uuid.UUID(query_id))
    )
    history = result.scalar_one_or_none()
    if history is None:
        history = QueryHistory(
            id=uuid.UUID(query_id),
            user_id=user_id,
            natural_query=question,
            status="processing",
        )
        app_db.add(history)
        await app_db.commit()
    else:
        history.status = "processing"
        await app_db.commit()

    sse_manager.create_stream(query_id)

    try:
        # ---- 阶段1: 分析 Schema ----
        await sse_manager.send_progress(query_id, "term_extraction", "正在分析数据库结构...", "")
        schema_context = await get_schema_context(target_db)
        if schema_context:
            table_count = schema_context.count("表 ")
            await sse_manager.send_progress(query_id, "term_extraction", "数据库结构分析完成", f"发现 {table_count} 个数据表" if table_count > 0 else "已获取表结构")
        else:
            await sse_manager.send_progress(query_id, "term_extraction", "数据库结构分析完成", "使用默认结构推断")

        # ---- 阶段2: AI 生成 SQL ----
        await sse_manager.send_progress(query_id, "sql_generation", "AI 正在生成查询语句...", question[:60])
        sql = await generate_sql_direct(question, schema_context)
        sql = sanitize_sql(sql)
        history.generated_sql = sql
        await app_db.commit()
        await sse_manager.send_progress(query_id, "sql_generation", "查询语句生成完成", sql[:100])

        # ---- 阶段3: 安全校验 ----
        await sse_manager.send_progress(query_id, "sql_validation", "正在安全检查...", "")
        try:
            validate_sql(sql)
        except SQLValidationError as e:
            history.status = "failed"
            history.error_message = e.message
            history.duration_ms = int((time.time() - start_time) * 1000)
            await app_db.commit()
            await sse_manager.send_error(query_id, e.message)
            await sse_manager.send_done(query_id)
            return {"query_id": query_id, "status": "failed", "message": e.message}
        await sse_manager.send_progress(query_id, "sql_validation", "安全检查通过", "")

        # ---- 阶段4: 执行 ----
        await sse_manager.send_progress(query_id, "execution", "正在执行查询...", "")
        try:
            exec_result = await target_db.execute(text(sql))
            rows = exec_result.fetchall()
            columns = list(exec_result.keys())

            if len(rows) > settings.max_result_rows:
                rows = rows[:settings.max_result_rows]

            serializable_rows = []
            for row in rows[:100]:
                serializable_rows.append([str(v) if v is not None else None for v in row])

            history.status = "success"
            history.result_row_count = len(rows)
            history.result_preview = serializable_rows
            history.duration_ms = int((time.time() - start_time) * 1000)
            await app_db.commit()

            str_columns = [str(c) for c in columns]
            await sse_manager.send_result(query_id, {
                "status": "success",
                "query_id": query_id,
                "columns": str_columns,
                "rows": serializable_rows,
                "row_count": len(rows),
                "generated_sql": sql,
                "duration_ms": history.duration_ms,
            })

        except Exception as exec_err:
            error_msg = str(exec_err)
            if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
                history.status = "timeout"
                error_msg = "查询超时，请尝试缩小查询范围"
            else:
                history.status = "failed"
            history.error_message = error_msg
            history.duration_ms = int((time.time() - start_time) * 1000)
            await app_db.commit()
            await sse_manager.send_error(query_id, error_msg)

    except Exception as e:
        history.status = "failed"
        history.error_message = f"系统异常: {str(e)}"
        history.duration_ms = int((time.time() - start_time) * 1000)
        await app_db.commit()
        await sse_manager.send_error(query_id, f"查询处理异常: {str(e)}")

    finally:
        await sse_manager.send_done(query_id)

    return {"query_id": query_id, "status": history.status}
