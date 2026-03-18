"""
数据模型定义

包含事件类型枚举和用户事件模型的定义。
"""

from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime


class EventType(str, Enum):
    """事件类型枚举"""
    PRODUCT_VIEW = "product_view"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"


class UserEvent(BaseModel):
    """用户行为事件模型"""
    event_id: str = Field(..., min_length=1, description="唯一事件标识")
    user_id: str = Field(..., min_length=1, description="用户标识")
    event_type: EventType = Field(..., description="事件类型")
    product_id: str = Field(..., min_length=1, description="商品标识")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="事件接收时间")
    
    class Config:
        use_enum_values = True  # 序列化时使用枚举值


class UserSummary(BaseModel):
    """用户行为统计模型"""
    user_id: str
    views: int = Field(default=0, ge=0, description="浏览次数")
    adds_to_cart: int = Field(default=0, ge=0, description="加购次数")
    purchases: int = Field(default=0, ge=0, description="购买次数")
