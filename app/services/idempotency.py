"""
幂等性保护组件

检测和防止重复事件，确保相同 event_id 的事件不会被重复统计。
"""

from app.storage.base import EventStore
import logging

logger = logging.getLogger(__name__)


class IdempotencyGuard:
    """
    幂等性保护组件
    
    使用 EventStore 检查 event_id 是否已存在，防止重复事件统计。
    """
    
    def __init__(self, event_store: EventStore):
        """
        初始化幂等性保护组件
        
        Args:
            event_store: 事件存储实例
        """
        self.event_store = event_store
    
    async def is_duplicate(self, event_id: str) -> bool:
        """
        检查 event_id 是否已存在
        
        Args:
            event_id: 事件唯一标识
        
        Returns:
            bool: 已存在返回 True，不存在返回 False
        """
        exists = await self.event_store.event_exists(event_id)
        if exists:
            logger.warning(f"检测到重复事件: event_id={event_id}")
        return exists
    
    async def register(self, event_id: str) -> None:
        """
        注册新的 event_id
        
        Args:
            event_id: 事件唯一标识
        
        Note:
            实际的注册操作由 EventStore.save_event 完成，
            此方法仅用于语义上的明确性，实际实现可以为空。
        """
        # 注册操作由 save_event 完成，此处无需额外操作
        pass
