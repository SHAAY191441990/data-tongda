"""用户管理相关 Pydantic 模型。"""

from pydantic import BaseModel, Field


class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    role: str = Field(default="user", pattern="^(admin|analyst|user)$")


class UpdateRoleRequest(BaseModel):
    role: str = Field(..., pattern="^(admin|analyst|user)$")


class UpdateStatusRequest(BaseModel):
    is_active: bool


class UserListItem(BaseModel):
    id: str
    username: str
    role: str
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    items: list[UserListItem]
    total: int
