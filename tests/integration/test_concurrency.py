"""
并发测试

测试并发提交事件的正确性，验证统计数据的原子性更新。
"""

import pytest
import asyncio
from httpx import AsyncClient
from app.main import app
from datetime import datetime


@pytest.mark.asyncio
async def test_concurrent_event_submission():
    """
    测试并发提交事件的正确性
    
    使用 asyncio.gather 模拟多个并发请求，验证统计数据的原子性更新。
    
    Validates: Requirements 4.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        user_id = f"test_user_concurrent_{datetime.utcnow().timestamp()}"
        
        # 创建 10 个并发的 product_view 事件
        tasks = []
        for i in range(10):
            task = client.post("/events", json={
                "event_id": f"evt_concurrent_{user_id}_{i}",
                "user_id": user_id,
                "event_type": "product_view",
                "product_id": f"prod_{i}"
            })
            tasks.append(task)
        
        # 并发执行所有请求
        responses = await asyncio.gather(*tasks)
        
        # 验证所有请求都成功
        for response in responses:
            assert response.status_code in [200, 201], \
                f"并发请求应该成功，但返回了 {response.status_code}"
        
        # 查询统计数据
        response = await client.get(f"/users/{user_id}/summary")
        assert response.status_code == 200
        
        summary = response.json()
        # 验证统计数据正确（10 个不同的事件）
        assert summary["views"] == 10, \
            f"并发提交 10 个事件，统计应为 10，实际为 {summary['views']}"
        assert summary["adds_to_cart"] == 0
        assert summary["purchases"] == 0


@pytest.mark.asyncio
async def test_concurrent_same_user_different_types():
    """
    测试同一用户并发提交不同类型事件
    
    验证不同事件类型的计数器更新互不干扰。
    
    Validates: Requirements 4.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        user_id = f"test_user_mixed_{datetime.utcnow().timestamp()}"
        
        # 创建混合类型的并发事件
        tasks = []
        
        # 5 个 product_view
        for i in range(5):
            tasks.append(client.post("/events", json={
                "event_id": f"evt_view_{user_id}_{i}",
                "user_id": user_id,
                "event_type": "product_view",
                "product_id": f"prod_{i}"
            }))
        
        # 3 个 add_to_cart
        for i in range(3):
            tasks.append(client.post("/events", json={
                "event_id": f"evt_add_{user_id}_{i}",
                "user_id": user_id,
                "event_type": "add_to_cart",
                "product_id": f"prod_{i}"
            }))
        
        # 2 个 purchase
        for i in range(2):
            tasks.append(client.post("/events", json={
                "event_id": f"evt_purchase_{user_id}_{i}",
                "user_id": user_id,
                "event_type": "purchase",
                "product_id": f"prod_{i}"
            }))
        
        # 并发执行
        responses = await asyncio.gather(*tasks)
        
        # 验证所有请求成功
        for response in responses:
            assert response.status_code in [200, 201]
        
        # 查询统计
        response = await client.get(f"/users/{user_id}/summary")
        summary = response.json()
        
        # 验证统计正确
        assert summary["views"] == 5
        assert summary["adds_to_cart"] == 3
        assert summary["purchases"] == 2


@pytest.mark.asyncio
async def test_concurrent_duplicate_events():
    """
    测试并发提交重复事件的幂等性
    
    多个并发请求提交相同 event_id，统计应该仅增加一次。
    
    Validates: Requirements 3.1, 3.2, 3.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        user_id = f"test_user_dup_{datetime.utcnow().timestamp()}"
        event_id = f"evt_duplicate_{user_id}"
        
        # 创建 5 个相同 event_id 的并发请求
        tasks = []
        for i in range(5):
            tasks.append(client.post("/events", json={
                "event_id": event_id,
                "user_id": user_id,
                "event_type": "product_view",
                "product_id": "prod_001"
            }))
        
        # 并发执行
        responses = await asyncio.gather(*tasks)
        
        # 验证至少有一个 201（created），其他是 200（duplicate）
        status_codes = [r.status_code for r in responses]
        assert 201 in status_codes, "应该有一个请求返回 201"
        assert all(code in [200, 201] for code in status_codes), "所有请求都应该成功"
        
        # 查询统计
        response = await client.get(f"/users/{user_id}/summary")
        summary = response.json()
        
        # 验证统计仅增加一次
        assert summary["views"] == 1, \
            f"重复事件应该仅统计一次，但统计为 {summary['views']}"
