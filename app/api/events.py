"""
事件接收 API

提供 POST /events 端点用于接收用户行为事件。
"""

from fastapi import APIRouter, HTTPException, Depends
from app.models.schemas import EventCreateSchema, EventResponseSchema
from app.services.processor import EventProcessor
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


async def get_event_processor() -> EventProcessor:
    """
    依赖注入：获取事件处理器实例
    
    Note:
        实际实现在 app/main.py 中覆盖此函数
    """
    raise NotImplementedError("事件处理器未初始化")


@router.post("", response_model=EventResponseSchema, status_code=201)
async def create_event(
    event: EventCreateSchema,
    processor: EventProcessor = Depends(get_event_processor)
):
    """
    接收用户行为事件
    
    Args:
        event: 事件数据（FastAPI 自动验证）
        processor: 事件处理器（依赖注入）
    
    Returns:
        EventResponseSchema: 事件响应
    
    Raises:
        HTTPException: 处理失败时抛出 500 或 503 错误
    """
    try:
        result = await processor.process_event(event)
        
        if not result.success:
            # 存储失败，返回 500 错误
            logger.error(f"事件处理失败: {result.error}")
            raise HTTPException(status_code=500, detail=result.error or "事件处理失败")
        
        # 根据是否重复返回不同状态码
        if result.is_duplicate:
            return EventResponseSchema(status="duplicate", event_id=event.event_id)
        else:
            return EventResponseSchema(status="created", event_id=event.event_id)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"未预期的错误: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="内部服务器错误")
