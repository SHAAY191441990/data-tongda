"""历史记录相关 Pydantic 模型。"""

from datetime import datetime

from pydantic import BaseModel


class HistoryListItem(BaseModel):
    id: str
    natural_query: str
    status: str
    created_at: datetime
    result_row_count: int | None = None
    duration_ms: int | None = None

    model_config = {"from_attributes": True}


class HistoryListResponse(BaseModel):
    items: list[HistoryListItem]
    total: int
    page: int
    page_size: int


class HistoryDetailResponse(BaseModel):
    id: str
    natural_query: str
    generated_sql: str | None = None
    status: str
    error_message: str | None = None
    duration_ms: int | None = None
    result_row_count: int | None = None
    result_preview: list | None = None
    extracted_terms: dict | None = None
    recalled_fields: list | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
