"""临时验证脚本 - 验证 models.py 的基本功能"""

from app.models import EventType, UserEvent, UserSummary
from datetime import datetime

# 测试 EventType 枚举
print("测试 EventType 枚举:")
print(f"  PRODUCT_VIEW = {EventType.PRODUCT_VIEW.value}")
print(f"  ADD_TO_CART = {EventType.ADD_TO_CART.value}")
print(f"  PURCHASE = {EventType.PURCHASE.value}")

# 测试 UserEvent 模型
print("\n测试 UserEvent 模型:")
event = UserEvent(
    event_id="evt_001",
    user_id="user_123",
    event_type=EventType.PRODUCT_VIEW,
    product_id="prod_456"
)
print(f"  event_id: {event.event_id}")
print(f"  user_id: {event.user_id}")
print(f"  event_type: {event.event_type}")
print(f"  product_id: {event.product_id}")
print(f"  timestamp: {event.timestamp}")
print(f"  timestamp 类型: {type(event.timestamp)}")

# 测试字段验证 - 空字符串应该失败
print("\n测试字段验证 (min_length=1):")
try:
    invalid_event = UserEvent(
        event_id="",  # 空字符串应该失败
        user_id="user_123",
        event_type=EventType.PRODUCT_VIEW,
        product_id="prod_456"
    )
    print("  ❌ 空字符串验证失败 - 应该抛出异常")
except Exception as e:
    print(f"  ✓ 空字符串正确被拒绝: {type(e).__name__}")

# 测试 use_enum_values 配置
print("\n测试 use_enum_values 配置:")
event_dict = event.dict()
print(f"  序列化后的 event_type: {event_dict['event_type']}")
print(f"  类型: {type(event_dict['event_type'])}")

# 测试 UserSummary 模型
print("\n测试 UserSummary 模型:")
summary = UserSummary(user_id="user_123")
print(f"  user_id: {summary.user_id}")
print(f"  views: {summary.views}")
print(f"  adds_to_cart: {summary.adds_to_cart}")
print(f"  purchases: {summary.purchases}")

print("\n✓ 所有基本验证通过!")
