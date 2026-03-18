"""
Hypothesis 测试策略配置

定义用于属性测试的数据生成策略。
"""

from hypothesis import strategies as st

# 有效事件生成器
valid_event_strategy = st.fixed_dictionaries({
    'event_id': st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',))),
    'user_id': st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',))),
    'event_type': st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    'product_id': st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',)))
})

# 无效事件生成器（空字符串）
invalid_event_strategy = st.fixed_dictionaries({
    'event_id': st.just(''),
    'user_id': st.text(min_size=1),
    'event_type': st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    'product_id': st.text(min_size=1)
})

# 无效事件类型生成器
invalid_event_type_strategy = st.text(min_size=1).filter(
    lambda x: x not in ['product_view', 'add_to_cart', 'purchase']
)
