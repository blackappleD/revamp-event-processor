"""
API Schema 定义

本模块定义 Pydantic Schema，用于 API 请求验证和响应序列化。
遵循最佳实践，API Schema 与数据库模型分离，避免直接暴露数据库结构。
"""

from pydantic import BaseModel, Field
from app.models.database import EventType


class EventCreateSchema(BaseModel):
    """
    事件创建请求 Schema - API 输入
    
    用于验证 POST /events 端点的请求体。
    FastAPI 会自动使用此 Schema 进行请求验证，验证失败时返回 422 状态码。
    """
    event_id: str = Field(..., min_length=1, description="唯一事件标识")
    user_id: str = Field(..., min_length=1, description="用户标识")
    event_type: EventType = Field(..., description="事件类型")
    product_id: str = Field(..., min_length=1, description="商品标识")
    
    class Config:
        use_enum_values = True


class EventResponseSchema(BaseModel):
    """
    事件响应 Schema - API 输出
    
    用于 POST /events 端点的响应。
    status 字段表示事件是新创建（created）还是重复提交（duplicate）。
    """
    status: str = Field(..., description="created 或 duplicate")
    event_id: str = Field(..., description="事件标识")


class UserSummaryResponseSchema(BaseModel):
    """
    用户统计响应 Schema - API 输出
    
    用于 GET /users/{user_id}/summary 端点的响应。
    包含用户的浏览、加购和购买次数统计。
    """
    user_id: str
    views: int = Field(ge=0, description="浏览次数")
    adds_to_cart: int = Field(ge=0, description="加购次数")
    purchases: int = Field(ge=0, description="购买次数")
