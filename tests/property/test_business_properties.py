"""
业务逻辑层属性测试

验证幂等性保证、事件类型映射和统计查询的正确性。
"""

import pytest
from hypothesis import given, settings, strategies as st
from app.models.schemas import EventCreateSchema
from app.storage.mysql import MySQLEventStore, MySQLUserSummaryStore
from app.services.idempotency import IdempotencyGuard
from app.services.processor import EventProcessor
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
async def event_processor(db_manager):
    """创建事件处理器实例"""
    event_store = MySQLEventStore(db_manager.get_session)
    summary_store = MySQLUserSummaryStore(db_manager.get_session)
    idempotency_guard = IdempotencyGuard(event_store)
    return EventProcessor(event_store, summary_store, idempotency_guard)


@settings(max_examples=100)
@given(
    event_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    event_type=st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    product_id=st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    n=st.integers(min_value=2, max_value=5)
)
@pytest.mark.asyncio
async def test_property_5_idempotency_guarantee(event_id, user_id, event_type, product_id, n, event_processor, db_manager):
    """
    Feature: event-processing-service, Property 5: 幂等性保证
    
    对于任意事件和任意正整数 n（n ≥ 1），使用相同 event_id 提交该事件 n 次，
    用户的统计数据应该仅增加一次，且第一次提交返回 201，后续提交返回 200。
    
    Validates: Requirements 3.1, 3.2, 3.3, 3.5
    """
    # 创建事件
    event = EventCreateSchema(
        event_id=event_id,
        user_id=user_id,
        event_type=event_type,
        product_id=product_id
    )
    
    # 获取初始统计
    summary_store = MySQLUserSummaryStore(db_manager.get_session)
    initial_summary = await summary_store.get_summary(user_id)
    
    # 提交事件 n 次
    results = []
    for i in range(n):
        result = await event_processor.process_event(event)
        results.append(result)
    
    # 验证第一次不是重复，后续都是重复
    assert not results[0].is_duplicate, "第一次提交不应是重复"
    for i in range(1, n):
        assert results[i].is_duplicate, f"第 {i+1} 次提交应该是重复"
    
    # 验证统计数据仅增加一次
    final_summary = await summary_store.get_summary(user_id)
    
    if event_type == 'product_view':
        assert final_summary.views == initial_summary.views + 1
        assert final_summary.adds_to_cart == initial_summary.adds_to_cart
        assert final_summary.purchases == initial_summary.purchases
    elif event_type == 'add_to_cart':
        assert final_summary.views == initial_summary.views
        assert final_summary.adds_to_cart == initial_summary.adds_to_cart + 1
        assert final_summary.purchases == initial_summary.purchases
    elif event_type == 'purchase':
        assert final_summary.views == initial_summary.views
        assert final_summary.adds_to_cart == initial_summary.adds_to_cart
        assert final_summary.purchases == initial_summary.purchases + 1


@settings(max_examples=100)
@given(
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    event_type=st.sampled_from(['product_view', 'add_to_cart', 'purchase'])
)
@pytest.mark.asyncio
async def test_property_6_event_type_counter_mapping(user_id, event_type, event_processor, db_manager):
    """
    Feature: event-processing-service, Property 6: 事件类型与计数器映射
    
    对于任意用户和任意事件类型，提交该类型的事件应该使对应的计数器增加 1，
    而其他计数器保持不变。
    
    Validates: Requirements 4.1, 4.2, 4.3, 4.4
    """
    # 获取初始统计
    summary_store = MySQLUserSummaryStore(db_manager.get_session)
    initial_summary = await summary_store.get_summary(user_id)
    
    # 创建并提交事件
    event = EventCreateSchema(
        event_id=f"evt_{user_id}_{event_type}_{datetime.utcnow().timestamp()}",
        user_id=user_id,
        event_type=event_type,
        product_id="prod_test"
    )
    result = await event_processor.process_event(event)
    assert result.success, "事件处理应该成功"
    
    # 获取最终统计
    final_summary = await summary_store.get_summary(user_id)
    
    # 验证对应计数器增加 1，其他计数器不变
    if event_type == 'product_view':
        assert final_summary.views == initial_summary.views + 1
        assert final_summary.adds_to_cart == initial_summary.adds_to_cart
        assert final_summary.purchases == initial_summary.purchases
    elif event_type == 'add_to_cart':
        assert final_summary.views == initial_summary.views
        assert final_summary.adds_to_cart == initial_summary.adds_to_cart + 1
        assert final_summary.purchases == initial_summary.purchases
    elif event_type == 'purchase':
        assert final_summary.views == initial_summary.views
        assert final_summary.adds_to_cart == initial_summary.adds_to_cart
        assert final_summary.purchases == initial_summary.purchases + 1


@settings(max_examples=50)
@given(
    user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    n_views=st.integers(min_value=0, max_value=5),
    n_adds=st.integers(min_value=0, max_value=5),
    n_purchases=st.integers(min_value=0, max_value=5)
)
@pytest.mark.asyncio
async def test_property_7_summary_query_roundtrip(user_id, n_views, n_adds, n_purchases, event_processor, db_manager):
    """
    Feature: event-processing-service, Property 7: 统计查询 Round-Trip
    
    对于任意用户，提交 n 个 product_view 事件、m 个 add_to_cart 事件和 k 个 purchase 事件后，
    查询该用户的统计数据应该返回 views=n、adds_to_cart=m、purchases=k。
    
    Validates: Requirements 5.2, 5.3
    """
    # 获取初始统计
    summary_store = MySQLUserSummaryStore(db_manager.get_session)
    initial_summary = await summary_store.get_summary(user_id)
    
    # 提交 n_views 个 product_view 事件
    for i in range(n_views):
        event = EventCreateSchema(
            event_id=f"evt_{user_id}_view_{i}_{datetime.utcnow().timestamp()}",
            user_id=user_id,
            event_type='product_view',
            product_id=f"prod_{i}"
        )
        await event_processor.process_event(event)
    
    # 提交 n_adds 个 add_to_cart 事件
    for i in range(n_adds):
        event = EventCreateSchema(
            event_id=f"evt_{user_id}_add_{i}_{datetime.utcnow().timestamp()}",
            user_id=user_id,
            event_type='add_to_cart',
            product_id=f"prod_{i}"
        )
        await event_processor.process_event(event)
    
    # 提交 n_purchases 个 purchase 事件
    for i in range(n_purchases):
        event = EventCreateSchema(
            event_id=f"evt_{user_id}_purchase_{i}_{datetime.utcnow().timestamp()}",
            user_id=user_id,
            event_type='purchase',
            product_id=f"prod_{i}"
        )
        await event_processor.process_event(event)
    
    # 查询统计数据
    final_summary = await summary_store.get_summary(user_id)
    
    # 验证统计数据正确
    assert final_summary.views == initial_summary.views + n_views
    assert final_summary.adds_to_cart == initial_summary.adds_to_cart + n_adds
    assert final_summary.purchases == initial_summary.purchases + n_purchases
