"""
用户统计查询 API

提供 GET /users/{user_id}/summary 端点用于查询用户行为统计。
"""

from fastapi import APIRouter, HTTPException, Depends, Path
from app.models.schemas import UserSummaryResponseSchema
from app.storage.base import UserSummaryStore
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"])


async def get_summary_store() -> UserSummaryStore:
    """
    依赖注入：获取用户统计存储实例
    
    Note:
        实际实现在 app/main.py 中覆盖此函数
    """
    raise NotImplementedError("用户统计存储未初始化")


@router.get("/{user_id}/summary", response_model=UserSummaryResponseSchema)
async def get_user_summary(
    user_id: str = Path(..., min_length=1, description="用户标识"),
    store: UserSummaryStore = Depends(get_summary_store)
):
    """
    查询用户行为统计
    
    Args:
        user_id: 用户标识（FastAPI 自动验证 min_length=1）
        store: 用户统计存储（依赖注入）
    
    Returns:
        UserSummaryResponseSchema: 用户统计数据
        
    Note:
        如果用户不存在，返回零值统计（views=0, adds_to_cart=0, purchases=0）
    """
    try:
        summary = await store.get_summary(user_id)
        return summary
    except Exception as e:
        logger.error(f"查询用户统计失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="查询用户统计失败")
