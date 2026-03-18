"""
端到端集成测试

测试完整的事件处理流程：提交事件 → 查询统计 → 验证结果。
"""

import pytest
from httpx import AsyncClient
from app.main import app
from datetime import datetime


@pytest.mark.asyncio
async def test_complete_event_flow():
    """
    测试完整流程：提交事件 → 查询统计 → 验证结果
    
    Validates: Requirements 1.1, 2.1, 3.5, 4.1, 5.1
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        user_id = f"test_user_{datetime.utcnow().timestamp()}"
        
        # 1. 提交 product_view 事件
        response = await client.post("/events", json={
            "event_id": f"evt_view_{user_id}",
            "user_id": user_id,
            "event_type": "product_view",
            "product_id": "prod_001"
        })
        assert response.status_code == 201
        assert response.json()["status"] == "created"
        
        # 2. 提交 add_to_cart 事件
        response = await client.post("/events", json={
            "event_id": f"evt_add_{user_id}",
            "user_id": user_id,
            "event_type": "add_to_cart",
            "product_id": "prod_001"
        })
        assert response.status_code == 201
        
        # 3. 提交 purchase 事件
        response = await client.post("/events", json={
            "event_id": f"evt_purchase_{user_id}",
            "user_id": user_id,
            "event_type": "purchase",
            "product_id": "prod_001"
        })
        assert response.status_code == 201
        
        # 4. 查询用户统计
        response = await client.get(f"/users/{user_id}/summary")
        assert response.status_code == 200
        
        summary = response.json()
        assert summary["user_id"] == user_id
        assert summary["views"] == 1
        assert summary["adds_to_cart"] == 1
        assert summary["purchases"] == 1


@pytest.mark.asyncio
async def test_idempotency_end_to_end():
    """
    测试幂等性端到端场景：重复提交相同 event_id
    
    Validates: Requirements 3.1, 3.2, 3.3, 3.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        user_id = f"test_user_idem_{datetime.utcnow().timestamp()}"
        event_id = f"evt_idem_{user_id}"
        
        # 1. 首次提交事件
        response = await client.post("/events", json={
            "event_id": event_id,
            "user_id": user_id,
            "event_type": "product_view",
            "product_id": "prod_001"
        })
        assert response.status_code == 201
        assert response.json()["status"] == "created"
        
        # 2. 查询统计（应该是 1）
        response = await client.get(f"/users/{user_id}/summary")
        summary1 = response.json()
        assert summary1["views"] == 1
        
        # 3. 重复提交相同事件
        response = await client.post("/events", json={
            "event_id": event_id,
            "user_id": user_id,
            "event_type": "product_view",
            "product_id": "prod_001"
        })
        assert response.status_code == 200
        assert response.json()["status"] == "duplicate"
        
        # 4. 再次查询统计（应该仍然是 1）
        response = await client.get(f"/users/{user_id}/summary")
        summary2 = response.json()
        assert summary2["views"] == 1, "重复事件不应增加统计"


@pytest.mark.asyncio
async def test_nonexistent_user_returns_zero():
    """
    测试查询不存在的用户返回零值统计
    
    Validates: Requirements 5.4
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        user_id = f"nonexistent_user_{datetime.utcnow().timestamp()}"
        
        response = await client.get(f"/users/{user_id}/summary")
        assert response.status_code == 200
        
        summary = response.json()
        assert summary["user_id"] == user_id
        assert summary["views"] == 0
        assert summary["adds_to_cart"] == 0
        assert summary["purchases"] == 0
