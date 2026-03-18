"""
API 层属性测试

验证 API 字段验证、事件类型枚举和 user_id 验证的正确性。
"""

import pytest
from hypothesis import given, settings, strategies as st
from httpx import AsyncClient
from app.main import app


@settings(max_examples=100)
@given(
    event_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    event_type=st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    product_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',)))
)
@pytest.mark.asyncio
async def test_property_1_event_field_validation_completeness(event_id, user_id, event_type, product_id):
    """
    Feature: event-processing-service, Property 1: 事件字段验证完整性
    
    对于任意事件数据，当且仅当它包含非空的 event_id、user_id、event_type（有效枚举值）
    和 product_id 字段时，Event_API 应该接受该事件并返回 201 或 200 状态码；
    否则应该返回 422 状态码。
    
    Validates: Requirements 1.2, 1.4, 1.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        # 提交完整的有效事件
        response = await client.post("/events", json={
            "event_id": event_id,
            "user_id": user_id,
            "event_type": event_type,
            "product_id": product_id
        })
        
        # 应该返回 201 或 200
        assert response.status_code in [200, 201], \
            f"有效事件应该被接受，但返回了 {response.status_code}"


@settings(max_examples=100)
@given(
    event_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    product_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',)))
)
@pytest.mark.asyncio
async def test_property_1_missing_fields_rejected(event_id, user_id, product_id):
    """
    Feature: event-processing-service, Property 1: 事件字段验证完整性（缺失字段）
    
    缺少必需字段的事件应该被拒绝并返回 422 状态码。
    
    Validates: Requirements 1.2, 1.4
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        # 提交缺少 event_type 字段的事件
        response = await client.post("/events", json={
            "event_id": event_id,
            "user_id": user_id,
            "product_id": product_id
        })
        
        # 应该返回 422
        assert response.status_code == 422, \
            f"缺少字段的事件应该被拒绝，但返回了 {response.status_code}"


@settings(max_examples=100)
@given(
    event_type=st.sampled_from(['product_view', 'add_to_cart', 'purchase'])
)
@pytest.mark.asyncio
async def test_property_2_valid_event_type_accepted(event_type):
    """
    Feature: event-processing-service, Property 2: 有效事件类型枚举
    
    当 event_type 为 "product_view"、"add_to_cart" 或 "purchase" 之一时应该被接受。
    
    Validates: Requirements 1.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/events", json={
            "event_id": f"evt_{event_type}_{datetime.utcnow().timestamp()}",
            "user_id": "test_user",
            "event_type": event_type,
            "product_id": "test_product"
        })
        
        # 应该返回 201 或 200
        assert response.status_code in [200, 201], \
            f"有效事件类型应该被接受，但返回了 {response.status_code}"


@settings(max_examples=100)
@given(
    invalid_event_type=st.text(min_size=1).filter(
        lambda x: x not in ['product_view', 'add_to_cart', 'purchase']
    )
)
@pytest.mark.asyncio
async def test_property_2_invalid_event_type_rejected(invalid_event_type):
    """
    Feature: event-processing-service, Property 2: 有效事件类型枚举（无效类型）
    
    当 event_type 为其他任意值时应该被拒绝并返回 422 状态码。
    
    Validates: Requirements 1.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/events", json={
            "event_id": f"evt_invalid_{datetime.utcnow().timestamp()}",
            "user_id": "test_user",
            "event_type": invalid_event_type,
            "product_id": "test_product"
        })
        
        # 应该返回 422
        assert response.status_code == 422, \
            f"无效事件类型应该被拒绝，但返回了 {response.status_code}"


@settings(max_examples=100)
@given(
    user_id=st.just('')  # 空字符串
)
@pytest.mark.asyncio
async def test_property_9_invalid_user_id_rejected(user_id):
    """
    Feature: event-processing-service, Property 9: 无效 user_id 查询拒绝
    
    对于任意空字符串或格式无效的 user_id，查询统计数据应该返回 HTTP 422 状态码。
    
    Validates: Requirements 5.5
    """
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(f"/users/{user_id}/summary")
        
        # 应该返回 422 或 404（空字符串可能导致路由不匹配）
        assert response.status_code in [404, 422], \
            f"无效 user_id 应该被拒绝，但返回了 {response.status_code}"
