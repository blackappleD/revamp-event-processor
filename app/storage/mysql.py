"""
MySQL 存储实现

实现 EventStore 和 UserSummaryStore 接口的 MySQL 版本。
使用 SQLModel 进行数据库操作，支持事务和行锁保证并发安全。
"""

from typing import List
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.storage.base import EventStore, UserSummaryStore
from app.models.schemas import EventCreateSchema, UserSummaryResponseSchema, create_event_from_schema, create_summary_response
from app.models.database import Event, UserSummaryDB
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MySQLEventStore(EventStore):
    """
    MySQL 事件存储实现
    
    使用 SQLModel 将事件数据持久化到 MySQL events 表。
    """
    
    def __init__(self, session_factory):
        """
        初始化 MySQL 事件存储
        
        Args:
            session_factory: 数据库会话工厂（DatabaseManager.get_session）
        """
        self.session_factory = session_factory
    
    async def save_event(self, event: EventCreateSchema) -> bool:
        """
        保存事件到 MySQL
        
        Args:
            event: API Schema 对象
        
        Returns:
            bool: 保存成功返回 True，失败返回 False
        """
        try:
            async for session in self.session_factory():
                # 转换为数据库模型
                db_event = create_event_from_schema(event)
                session.add(db_event)
                await session.commit()
                logger.info(f"事件已保存: event_id={event.event_id}")
                return True
        except Exception as e:
            logger.error(f"保存事件失败: {e}", exc_info=True)
            return False
    
    async def event_exists(self, event_id: str) -> bool:
        """
        检查事件是否存在
        
        Args:
            event_id: 事件唯一标识
        
        Returns:
            bool: 存在返回 True，不存在返回 False
        """
        try:
            async for session in self.session_factory():
                statement = select(Event.event_id).where(Event.event_id == event_id)
                result = await session.execute(statement)
                return result.scalar_one_or_none() is not None
        except Exception as e:
            logger.error(f"检查事件存在性失败: {e}", exc_info=True)
            return False
    
    async def get_events_by_user(self, user_id: str) -> List[Event]:
        """
        获取用户的所有事件
        
        Args:
            user_id: 用户标识
        
        Returns:
            List[Event]: 事件列表
        """
        try:
            async for session in self.session_factory():
                statement = select(Event).where(Event.user_id == user_id)
                result = await session.execute(statement)
                return result.scalars().all()
        except Exception as e:
            logger.error(f"查询用户事件失败: {e}", exc_info=True)
            return []


class MySQLUserSummaryStore(UserSummaryStore):
    """
    MySQL 用户统计存储实现
    
    使用 SELECT FOR UPDATE + UPDATE 保证统计更新的原子性。
    """
    
    def __init__(self, session_factory):
        """
        初始化 MySQL 用户统计存储
        
        Args:
            session_factory: 数据库会话工厂（DatabaseManager.get_session）
        """
        self.session_factory = session_factory
    
    async def increment_counter(self, user_id: str, counter_type: str) -> None:
        """
        增加用户的指定计数器
        
        Args:
            user_id: 用户标识
            counter_type: 计数器类型（views、adds_to_cart、purchases）
        
        Note:
            使用 SELECT FOR UPDATE 获取行锁，保证并发安全
        """
        try:
            async for session in self.session_factory():
                async with session.begin():
                    # 使用 SELECT FOR UPDATE 获取行锁
                    statement = select(UserSummaryDB).where(
                        UserSummaryDB.user_id == user_id
                    ).with_for_update()
                    result = await session.execute(statement)
                    summary = result.scalar_one_or_none()
                    
                    # 如果用户不存在，创建新记录
                    if summary is None:
                        summary = UserSummaryDB(user_id=user_id)
                        session.add(summary)
                    
                    # 更新对应的计数器
                    if counter_type == "views":
                        summary.views += 1
                    elif counter_type == "adds_to_cart":
                        summary.adds_to_cart += 1
                    elif counter_type == "purchases":
                        summary.purchases += 1
                    else:
                        raise ValueError(f"无效的计数器类型: {counter_type}")
                    
                    # 更新时间戳
                    summary.updated_at = datetime.utcnow()
                    
                    await session.commit()
                    logger.info(f"用户统计已更新: user_id={user_id}, counter={counter_type}")
        except Exception as e:
            logger.error(f"更新用户统计失败: {e}", exc_info=True)
            raise
    
    async def get_summary(self, user_id: str) -> UserSummaryResponseSchema:
        """
        获取用户统计数据
        
        Args:
            user_id: 用户标识
        
        Returns:
            UserSummaryResponseSchema: 用户统计响应对象
            
        Note:
            如果用户不存在，返回零值统计
        """
        try:
            async for session in self.session_factory():
                statement = select(UserSummaryDB).where(UserSummaryDB.user_id == user_id)
                result = await session.execute(statement)
                summary = result.scalar_one_or_none()
                
                # 用户不存在时返回零值统计
                if summary is None:
                    return UserSummaryResponseSchema(
                        user_id=user_id,
                        views=0,
                        adds_to_cart=0,
                        purchases=0
                    )
                
                # 转换为 API 响应 Schema
                return create_summary_response(summary)
        except Exception as e:
            logger.error(f"查询用户统计失败: {e}", exc_info=True)
            raise
