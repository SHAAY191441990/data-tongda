"""应用配置管理 - 统一从环境变量读取，避免配置方式混用。"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 数据库 (SQLite 用于本地开发)
    database_url: str = "sqlite+aiosqlite:///./data_tongda.db"
    target_db_url: str = "sqlite+aiosqlite:///./business_db.db"

    # JWT
    jwt_secret_key: str = "dev-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 小时

    # DeepSeek API
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # 应用
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    # 查询限制
    query_timeout_seconds: int = 30
    max_result_rows: int = 10000
    rate_limit_per_minute: int = 10

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
