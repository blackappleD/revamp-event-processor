"""
存储层属性测试

验证存储层的正确性属性。
"""

import pytest
from hypothesis import given, settings, strategies as st
from datetime import datetime, timedelta
from app.models.schemas import EventCreateSchema
from app.storage.mysql import MySQLEventStore, MySQLUserSummaryStore
from app.storage.database import DatabaseManager
from app.config import load_config, get_database_config


@pytest.fixture
async def db_manager():
    """创建测试用数据库管理器"""
    config = load_config()
    db_config = get_database_config(config)
    manager = DatabaseManager(db_config)
    await manager.init_db()
    yield manager
    await manager.close()


@pytest.fixture
async def event_store(db_manager):
    """创建事件存储实例"""
    return MySQLEventStore(db_manager.get_session)


@pytest.fixture
async def summary_store(db_manager):
    """创建用户统计存储实例"""
    return MySQLUserSummaryStore(db_manager.get_session)


@settings(max_examples=100)
@given(
    event_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    event_type=st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    product_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',)))
)
@pytest.mark.asyncio
async def test_property_3_event_storage_roundtrip(event_id, user_id, event_type, product_id, event_store):
    """
    Feature: event-processing-service, Property 3: 事件存储 Round-Trip
    
    对于任意有效的 UserEvent 对象，提交到 Event_API 后，
    从 Event_Store 中读取该事件应该返回包含相同字段值的事件对象。
    
    Validates: Requirements 2.1, 2.2
    """
    # 创建事件
    event = EventCreateSchema(
        event_id=event_id,
        user_id=user_id,
        event_type=event_type,
        product_id=product_id
    )
    
    # 保存事件
    saved = await event_store.save_event(event)
    assert saved, "事件保存应该成功"
    
    # 读取事件
    events = await event_store.get_events_by_user(user_id)
    
    # 验证 Round-Trip
    found = False
    for e in events:
        if e.event_id == event_id:
            assert e.user_id == user_id
            assert e.event_type == event_type
            assert e.product_id == product_id
            found = True
            break
    
    assert found, f"应该能找到保存的事件: event_id={event_id}"


@settings(max_examples=100)
@given(
    event_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    event_type=st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    product_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',)))
)
@pytest.mark.asyncio
async def test_property_4_timestamp_recording(event_id, user_id, event_type, product_id, event_store):
    """
    Feature: event-processing-service, Property 4: 时间戳自动记录
    
    对于任意提交的事件，Event_Store 保存的事件对象应该包含一个合理的 timestamp 字段
    （在提交时间前后的合理范围内）。
    
    Validates: Requirements 2.3
    """
    # 记录提交前的时间
    before_time = datetime.utcnow()
    
    # 创建并保存事件
    event = EventCreateSchema(
        event_id=event_id,
        user_id=user_id,
        event_type=event_type,
        product_id=product_id
    )
    saved = await event_store.save_event(event)
    assert saved, "事件保存应该成功"
    
    # 记录提交后的时间
    after_time = datetime.utcnow()
    
    # 读取事件
    events = await event_store.get_events_by_user(user_id)
    
    # 验证时间戳在合理范围内（允许 10 秒误差）
    for e in events:
        if e.event_id == event_id:
            assert e.timestamp is not None, "时间戳不应为空"
            assert before_time - timedelta(seconds=10) <= e.timestamp <= after_time + timedelta(seconds=10), \
                f"时间戳应在合理范围内: {e.timestamp}"
            break


@settings(max_examples=100)
@given(
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',)))
)
@pytest.mark.asyncio
async def test_property_8_nonexistent_user_zero_values(user_id, summary_store):
    """
    Feature: event-processing-service, Property 8: 不存在用户返回零值
    
    对于任意从未提交过事件的 user_id，查询该用户的统计数据应该返回
    HTTP 200 状态码和零值统计（views=0, adds_to_cart=0, purchases=0）。
    
    Validates: Requirements 5.4
    """
    # 查询不存在的用户
    summary = await summary_store.get_summary(user_id)
    
    # 验证返回零值统计
    assert summary.user_id == user_id
    assert summary.views == 0, "浏览次数应为 0"
    assert summary.adds_to_cart == 0, "加购次数应为 0"
    assert summary.purchases == 0, "购买次数应为 0"
