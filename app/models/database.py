"""
数据库模型定义

本模块定义 SQLModel 数据库模型，用于映射 MySQL 表结构。
遵循最佳实践，数据库模型不直接暴露给 API 接口。
"""

from sqlmodel import SQLModel, Field
from datetime import datetime
from enum import Enum
from typing import Optional


class EventType(str, Enum):
    """事件类型枚举"""
    PRODUCT_VIEW = "product_view"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"


class Event(SQLModel, table=True):
    """
    事件数据库模型 - 映射到 events 表
    
    存储用户行为事件的完整信息，包括事件标识、用户标识、事件类型、商品标识和时间戳。
    event_id 字段具有唯一索引，用于实现幂等性保证。
    """
    __tablename__ = "events"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: str = Field(max_length=255, unique=True, index=True, nullable=False)
    user_id: str = Field(max_length=100, index=True, nullable=False)
    event_type: EventType = Field(nullable=False)
    product_id: str = Field(max_length=100, nullable=False)
    timestamp: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class UserSummaryDB(SQLModel, table=True):
    """
    用户统计数据库模型 - 映射到 user_summaries 表
    
    存储用户的行为统计数据，包括浏览次数、加购次数和购买次数。
    使用 user_id 作为主键，支持高效的用户统计查询。
    """
    __tablename__ = "user_summaries"
    
    user_id: str = Field(max_length=100, primary_key=True)
    views: int = Field(default=0, ge=0, nullable=False)
    adds_to_cart: int = Field(default=0, ge=0, nullable=False)
    purchases: int = Field(default=0, ge=0, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
