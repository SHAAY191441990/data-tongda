"""数据通达 — FastAPI 应用入口。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin, auth, history, query
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理。"""
    # 启动时
    yield
    # 关闭时：清理 SSE 队列等资源
    from app.utils.sse_manager import sse_manager
    for qid in list(sse_manager._queues.keys()):
        sse_manager.remove_stream(qid)


app = FastAPI(
    title="数据通达 API",
    description="面向业务自助查询的 NL→SQL 工作流引擎",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(query.router)
app.include_router(history.router)
app.include_router(admin.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理 - 不暴露内部错误栈。"""
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请联系管理员"},
    )


@app.get("/api/health")
async def health_check():
    """健康检查端点。"""
    return {"status": "ok", "service": "数据通达"}
