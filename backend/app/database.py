"""数据库连接管理 - 异步 SQLAlchemy 引擎。"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.database_url, echo=False)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# 目标业务数据库引擎 (用于执行查询)
target_engine = create_async_engine(settings.target_db_url, echo=False)
target_session = async_sessionmaker(target_engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    """FastAPI 依赖注入: 获取应用数据库会话。"""
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_target_db() -> AsyncSession:
    """FastAPI 依赖注入: 获取目标业务数据库会话。"""
    async with target_session() as session:
        try:
            yield session
        finally:
            await session.close()
