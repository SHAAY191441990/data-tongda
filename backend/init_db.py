"""初始化数据库：创建表、种子数据。"""

import asyncio
import os
import sys

# 确保 backend 目录在 Python path 中
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import text
from app.database import Base, engine, async_session, target_engine, target_session
from app.models import User, QueryHistory  # noqa: F401 - 确保模型注册
from app.services.auth_service import hash_password


async def init_app_db():
    """初始化应用数据库（用户表 + 历史表）。"""
    print("📦 创建应用数据库表...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 应用数据库表创建完成")

    # 创建默认管理员
    async with async_session() as session:
        from sqlalchemy import select
        result = await session.execute(select(User).where(User.username == "admin"))
        existing = result.scalar_one_or_none()

        if existing is None:
            admin = User(
                username="admin",
                password_hash=hash_password("admin123"),
                role="admin",
                is_active=True,
            )
            session.add(admin)
            print("👤 创建默认管理员: admin / admin123")

            # 创建测试用户
            analyst = User(
                username="analyst",
                password_hash=hash_password("analyst123"),
                role="analyst",
                is_active=True,
            )
            session.add(analyst)
            print("👤 创建测试分析师: analyst / analyst123")

            normal = User(
                username="user",
                password_hash=hash_password("user123"),
                role="user",
                is_active=True,
            )
            session.add(normal)
            print("👤 创建测试用户: user / user123")

            await session.commit()
        else:
            print("ℹ️  管理员账号已存在，跳过")


async def init_business_db():
    """初始化目标业务数据库（示例订单数据）。"""
    print("\n📦 创建业务数据库表...")
    async with target_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # 创建示例订单表
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_date TEXT NOT NULL,
                region TEXT NOT NULL,
                province TEXT NOT NULL,
                city TEXT,
                product_category TEXT,
                product_name TEXT,
                amount REAL NOT NULL,
                quantity INTEGER NOT NULL,
                customer_type TEXT,
                channel TEXT
            )
        """))

    print("✅ 业务数据库表创建完成")

    # 插入示例数据
    async with target_session() as session:
        result = await session.execute(text("SELECT COUNT(*) FROM orders"))
        count = result.scalar()
        if count > 0:
            print(f"ℹ️  业务数据库已有 {count} 条数据，跳过种子数据")
            return

        sample_data = [
            ("2025-01-15", "华东", "浙江", "杭州", "电子产品", "笔记本电脑", 15000.00, 2, "企业", "线上"),
            ("2025-02-20", "华东", "江苏", "南京", "办公用品", "打印纸", 500.00, 10, "个人", "线下"),
            ("2025-03-10", "华东", "上海", "上海", "电子产品", "手机", 8000.00, 1, "个人", "线上"),
            ("2025-03-15", "华东", "浙江", "宁波", "家具", "办公桌", 3000.00, 3, "企业", "线下"),
            ("2025-04-05", "华东", "江苏", "苏州", "电子产品", "平板电脑", 6000.00, 1, "个人", "线上"),
            ("2025-05-12", "华南", "广东", "深圳", "电子产品", "手机", 9000.00, 2, "企业", "线上"),
            ("2025-06-18", "华南", "广东", "广州", "办公用品", "文具套装", 200.00, 20, "个人", "线下"),
            ("2025-07-22", "华北", "北京", "北京", "电子产品", "服务器", 50000.00, 1, "企业", "线上"),
            ("2025-08-01", "华北", "天津", "天津", "家具", "办公椅", 800.00, 5, "企业", "线下"),
            ("2025-08-15", "华东", "山东", "青岛", "电子产品", "显示器", 2500.00, 4, "个人", "线上"),
            ("2025-09-10", "西南", "四川", "成都", "电子产品", "笔记本电脑", 12000.00, 1, "个人", "线上"),
            ("2025-10-05", "华中", "湖北", "武汉", "办公用品", "打印纸", 450.00, 8, "企业", "线下"),
            ("2025-10-20", "华东", "浙江", "杭州", "电子产品", "手机", 7500.00, 1, "个人", "线上"),
            ("2025-11-12", "华南", "广东", "东莞", "家具", "文件柜", 1800.00, 2, "企业", "线下"),
            ("2025-12-01", "华东", "上海", "上海", "电子产品", "平板电脑", 5500.00, 2, "个人", "线上"),
            ("2025-12-20", "华北", "河北", "石家庄", "办公用品", "文具套装", 180.00, 15, "个人", "线下"),
            ("2026-01-08", "华东", "江苏", "南京", "电子产品", "笔记本电脑", 14000.00, 1, "企业", "线上"),
            ("2026-02-14", "华南", "福建", "厦门", "电子产品", "手机", 8200.00, 1, "个人", "线上"),
            ("2026-03-06", "华东", "浙江", "温州", "家具", "办公桌", 2800.00, 2, "企业", "线下"),
            ("2026-04-18", "西南", "重庆", "重庆", "电子产品", "服务器", 45000.00, 1, "企业", "线上"),
        ]

        for row in sample_data:
            await session.execute(text(
                "INSERT INTO orders (order_date, region, province, city, product_category, product_name, amount, quantity, customer_type, channel) "
                "VALUES (:d, :r, :p, :c, :pc, :pn, :a, :q, :ct, :ch)"
            ), {
                "d": row[0], "r": row[1], "p": row[2], "c": row[3],
                "pc": row[4], "pn": row[5], "a": row[6], "q": row[7],
                "ct": row[8], "ch": row[9],
            })

        await session.commit()
        print(f"✅ 已插入 {len(sample_data)} 条示例订单数据")


async def main():
    print("=" * 50)
    print("🚀 数据通达 - 数据库初始化")
    print("=" * 50)
    await init_app_db()
    await init_business_db()
    print("\n🎉 初始化完成！")

    # 清理
    await engine.dispose()
    await target_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
