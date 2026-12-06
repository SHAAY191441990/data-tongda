"""Regression: normal tables must reach the model's schema context."""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.services.query_service import get_schema_context


def test_orders_schema_is_visible_and_internal_tables_are_excluded():
    async def scenario():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        try:
            async with engine.begin() as connection:
                await connection.execute(text(
                    "CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, amount REAL NOT NULL)"
                ))
                await connection.execute(text("CREATE TABLE _internal (secret TEXT)"))
            async with async_sessionmaker(engine)() as session:
                context = await get_schema_context(session)
            assert "表 orders:" in context
            assert "amount REAL NOT NULL" in context
            assert "_internal" not in context
            assert "sqlite_sequence" not in context
        finally:
            await engine.dispose()

    asyncio.run(scenario())
