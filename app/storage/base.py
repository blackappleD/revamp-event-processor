"""
存储抽象接口定义

本模块定义存储层的抽象基类，支持未来替换不同的存储后端。
遵循依赖倒置原则，业务逻辑层依赖抽象接口而非具体实现。
"""

from abc import ABC, abstractmethod
from typing import List
from app.models.schemas import EventCreateSchema, UserSummaryResponseSchema
from app.models.database import Event


class EventStore(ABC):
    """
    事件存储抽象接口
    
    定义事件存储的核心操作，支持未来替换为不同的存储后端
    （如 MySQL、PostgreSQL、MongoDB 等）。
    """
    
    @abstractmethod
    async def save_event(self, event: EventCreateSchema) -> bool:
        """
        保存事件数据
        
        Args:
            event: API Schema 对象，内部会转换为数据库模型
        
        Returns:
            bool: 保存成功返回 True，失败返回 False
        """
        pass
    
    @abstractmethod
    async def event_exists(self, event_id: str) -> bool:
        """
        检查事件是否已存在
        
        Args:
            event_id: 事件唯一标识
        
        Returns:
            bool: 存在返回 True，不存在返回 False
        """
        pass
    
    @abstractmethod
    async def get_events_by_user(self, user_id: str) -> List[Event]:
        """
        获取用户的所有事件
        
        Args:
            user_id: 用户标识
        
        Returns:
            List[Event]: 事件数据库模型列表
        """
        pass


class UserSummaryStore(ABC):
    """
    用户统计存储抽象接口
    
    定义用户统计数据的核心操作。
    """
    
    @abstractmethod
    async def increment_counter(self, user_id: str, counter_type: str) -> None:
        """
        增加用户的指定计数器
        
        Args:
            user_id: 用户标识
            counter_type: 计数器类型（views、adds_to_cart、purchases）
        
        Note:
            实现必须保证原子性，避免并发更新导致的数据不一致
        """
        pass
    
    @abstractmethod
    async def get_summary(self, user_id: str) -> UserSummaryResponseSchema:
        """
        获取用户统计数据
        
        Args:
            user_id: 用户标识
        
        Returns:
            UserSummaryResponseSchema: API 响应 Schema，从数据库模型转换而来
            
        Note:
            如果用户不存在，应返回零值统计（views=0, adds_to_cart=0, purchases=0）
        """
        pass
