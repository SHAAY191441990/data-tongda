"""查询相关 Pydantic 模型。"""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="用户自然语言问题")


class QueryResponse(BaseModel):
    query_id: str
    message: str = "查询已提交"


class SSEProgressEvent(BaseModel):
    step: str  # term_extraction | field_recall | sql_generation | sql_validation | execution
    label: str
    detail: str = ""


class SSEResultEvent(BaseModel):
    status: str  # success | failed | timeout
    query_id: str
    columns: list[str] | None = None
    rows: list[list] | None = None
    row_count: int = 0
    generated_sql: str | None = None
    duration_ms: int | None = None


class SSEErrorEvent(BaseModel):
    status: str = "failed"
    message: str
    query_id: str
