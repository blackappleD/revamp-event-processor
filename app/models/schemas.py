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



# 模型转换函数

def create_event_from_schema(schema: EventCreateSchema) -> 'Event':
    """
    将 API Schema 转换为数据库模型
    
    Args:
        schema: EventCreateSchema 对象（来自 API 请求）
    
    Returns:
        Event: 数据库模型对象，可直接用于持久化
    
    Note:
        timestamp 字段由数据库模型的 default_factory 自动生成
    """
    from app.models.database import Event
    
    return Event(
        event_id=schema.event_id,
        user_id=schema.user_id,
        event_type=schema.event_type,
        product_id=schema.product_id
    )


def create_summary_response(db_model: 'UserSummaryDB') -> UserSummaryResponseSchema:
    """
    将数据库模型转换为 API 响应 Schema
    
    Args:
        db_model: UserSummaryDB 对象（来自数据库查询）
    
    Returns:
        UserSummaryResponseSchema: API 响应对象，用于序列化返回给客户端
    """
    return UserSummaryResponseSchema(
        user_id=db_model.user_id,
        views=db_model.views,
        adds_to_cart=db_model.adds_to_cart,
        purchases=db_model.purchases
    )
