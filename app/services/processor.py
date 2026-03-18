"""
事件处理器

协调幂等性检查、事件存储和统计更新的核心业务逻辑。
"""

from dataclasses import dataclass
from typing import Optional
from app.models.schemas import EventCreateSchema
from app.storage.base import EventStore, UserSummaryStore
from app.services.idempotency import IdempotencyGuard
import logging

logger = logging.getLogger(__name__)


@dataclass
class ProcessResult:
    """
    事件处理结果
    
    Attributes:
        is_duplicate: 是否为重复事件
        success: 处理是否成功
        error: 错误信息（如果有）
    """
    is_duplicate: bool
    success: bool
    error: Optional[str] = None


class EventProcessor:
    """
    事件处理器
    
    协调事件处理的完整流程：
    1. 幂等性检查
    2. 事件存储
    3. 用户统计更新
    """
    
    def __init__(
        self,
        event_store: EventStore,
        summary_store: UserSummaryStore,
        idempotency_guard: IdempotencyGuard
    ):
        """
        初始化事件处理器
        
        Args:
            event_store: 事件存储实例
            summary_store: 用户统计存储实例
            idempotency_guard: 幂等性保护实例
        """
        self.event_store = event_store
        self.summary_store = summary_store
        self.idempotency_guard = idempotency_guard
    
    async def process_event(self, event: EventCreateSchema) -> ProcessResult:
        """
        处理事件
        
        Args:
            event: API Schema 对象
        
        Returns:
            ProcessResult: 处理结果
        """
        try:
            # 1. 幂等性检查
            if await self.idempotency_guard.is_duplicate(event.event_id):
                logger.info(f"跳过重复事件: event_id={event.event_id}")
                return ProcessResult(is_duplicate=True, success=True)
            
            # 2. 存储事件
            saved = await self.event_store.save_event(event)
            if not saved:
                return ProcessResult(
                    is_duplicate=False,
                    success=False,
                    error="事件存储失败"
                )
            
            # 3. 更新用户统计
            counter_type = self._map_event_type_to_counter(event.event_type)
            await self.summary_store.increment_counter(event.user_id, counter_type)
            
            logger.info(f"事件处理成功: event_id={event.event_id}, user_id={event.user_id}")
            return ProcessResult(is_duplicate=False, success=True)
            
        except Exception as e:
            logger.error(f"事件处理失败: {e}", exc_info=True)
            return ProcessResult(
                is_duplicate=False,
                success=False,
                error=str(e)
            )
    
    def _map_event_type_to_counter(self, event_type: str) -> str:
        """
        将事件类型映射到对应的计数器
        
        Args:
            event_type: 事件类型（product_view、add_to_cart、purchase）
        
        Returns:
            str: 计数器类型（views、adds_to_cart、purchases）
        """
        mapping = {
            "product_view": "views",
            "add_to_cart": "adds_to_cart",
            "purchase": "purchases"
        }
        return mapping.get(event_type, "views")
