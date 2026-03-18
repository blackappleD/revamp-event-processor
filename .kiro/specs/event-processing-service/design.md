# Design Document: Event Processing Service

## Overview

事件处理服务是一个基于 Python 的 RESTful API 服务，负责接收、存储和统计用户行为事件。系统采用内存数据库实现快速的事件处理和查询，同时通过模块化设计保证未来可扩展到分布式架构。

### 核心功能

- 接收用户行为事件（浏览、加购、购买）
- 幂等性保证（防止重复事件统计）
- 实时更新用户行为统计
- 查询用户行为汇总数据

### 技术选型理由

- **Web 框架**: FastAPI - 原生支持 Pydantic、自动生成 OpenAPI 文档、异步支持、类型提示友好
- **数据存储**: Python 字典 + asyncio.Lock - 满足内存存储需求，简单高效
- **数据验证**: Pydantic - FastAPI 原生集成，提供强类型验证和自动文档生成
- **并发控制**: asyncio.Lock - 保证统计更新的原子性，支持异步操作

## Architecture

### 系统架构图

```mermaid
graph TB
    Client[客户端] -->|POST /events| EventAPI[Event API]
    Client -->|GET /users/:id/summary| SummaryAPI[User Summary API]
    
    EventAPI --> Validator[Event Validator]
    Validator --> IdempotencyGuard[Idempotency Guard]
    IdempotencyGuard -->|检查 event_id| EventStore[(Event Store)]
    IdempotencyGuard --> EventProcessor[Event Processor]
    EventProcessor -->|存储事件| EventStore
    EventProcessor -->|更新统计| UserSummaryStore[(User Summary Store)]
    
    SummaryAPI --> UserSummaryStore
    
    style EventStore fill:#e1f5ff
    style UserSummaryStore fill:#e1f5ff
```

### 分层架构

```
┌─────────────────────────────────────┐
│      API Layer (FastAPI Routes)    │  ← HTTP 请求处理
├─────────────────────────────────────┤
│    Business Logic Layer             │
│  - Event Validator                  │  ← 数据验证（Pydantic 自动）
│  - Idempotency Guard                │  ← 幂等性检查
│  - Event Processor                  │  ← 事件处理逻辑
├─────────────────────────────────────┤
│      Data Access Layer              │
│  - Event Store Interface            │  ← 存储抽象层
│  - User Summary Store Interface     │
├─────────────────────────────────────┤
│    Storage Implementation           │
│  - In-Memory Event Store            │  ← 内存存储实现
│  - In-Memory Summary Store          │
└─────────────────────────────────────┘
```

### 模块职责

1. **API Layer**: 处理 HTTP 请求和响应，路由分发
2. **Event Validator**: FastAPI + Pydantic 自动验证（无需单独实现）
3. **Idempotency Guard**: 检测重复 event_id，保证幂等性
4. **Event Processor**: 协调事件存储和统计更新
5. **Event Store**: 持久化事件数据（内存实现）
6. **User Summary Store**: 维护用户统计数据（内存实现）

## Components and Interfaces

### 1. Event API (FastAPI Router)

```python
# 事件接收端点
POST /events
Content-Type: application/json

Request Body (Pydantic Model):
{
    "event_id": "string",      # 唯一事件标识
    "user_id": "string",       # 用户标识
    "event_type": "string",    # product_view | add_to_cart | purchase
    "product_id": "string"     # 商品标识
}

Response (201 Created - 新事件):
{
    "status": "created",
    "event_id": "string"
}

Response (200 OK - 重复事件):
{
    "status": "duplicate",
    "event_id": "string"
}

Response (422 Unprocessable Entity - FastAPI 自动验证失败):
{
    "detail": [
        {
            "loc": ["body", "field_name"],
            "msg": "error message",
            "type": "error_type"
        }
    ]
}

Response (500 Internal Server Error):
{
    "error": "string"
}
```

### 2. User Summary API (FastAPI Router)

```python
# 用户统计查询端点
GET /users/{user_id}/summary

Response (200 OK):
{
    "user_id": "string",
    "views": int,              # 浏览次数
    "adds_to_cart": int,       # 加购次数
    "purchases": int           # 购买次数
}

Response (422 Unprocessable Entity):
{
    "detail": [
        {
            "loc": ["path", "user_id"],
            "msg": "error message",
            "type": "error_type"
        }
    ]
}
```

### 3. Event Validator

```python
# FastAPI 通过 Pydantic 模型自动完成验证
# 无需单独的 EventValidator 类
# 验证失败时 FastAPI 自动返回 422 Unprocessable Entity
```

### 4. Idempotency Guard

```python
class IdempotencyGuard:
    """幂等性保护组件"""
    
    def is_duplicate(self, event_id: str) -> bool:
        """检查 event_id 是否已存在"""
        pass
    
    def register(self, event_id: str) -> None:
        """注册新的 event_id"""
        pass
```

### 5. Event Processor

```python
class EventProcessor:
    """事件处理器 - 协调事件存储和统计更新"""
    
    async def process_event(self, event: UserEvent) -> ProcessResult:
        """
        处理事件：存储事件并更新用户统计
        
        Returns:
            ProcessResult(is_duplicate, success, error)
        """
        pass
```

### 6. Event Store Interface

```python
class EventStore(ABC):
    """事件存储抽象接口 - 支持未来替换存储后端"""
    
    @abstractmethod
    async def save_event(self, event: UserEvent) -> bool:
        """保存事件数据"""
        pass
    
    @abstractmethod
    async def event_exists(self, event_id: str) -> bool:
        """检查事件是否存在"""
        pass
    
    @abstractmethod
    async def get_events_by_user(self, user_id: str) -> List[UserEvent]:
        """获取用户的所有事件（用于调试和审计）"""
        pass
```

### 7. User Summary Store Interface

```python
class UserSummaryStore(ABC):
    """用户统计存储抽象接口"""
    
    @abstractmethod
    async def increment_counter(self, user_id: str, counter_type: str) -> None:
        """增加用户的指定计数器"""
        pass
    
    @abstractmethod
    async def get_summary(self, user_id: str) -> UserSummary:
        """获取用户统计数据"""
        pass
```

## Data Models

### UserEvent (Pydantic Model)

```python
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime

class EventType(str, Enum):
    """事件类型枚举"""
    PRODUCT_VIEW = "product_view"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"

class UserEvent(BaseModel):
    """用户行为事件模型"""
    event_id: str = Field(..., min_length=1, description="唯一事件标识")
    user_id: str = Field(..., min_length=1, description="用户标识")
    event_type: EventType = Field(..., description="事件类型")
    product_id: str = Field(..., min_length=1, description="商品标识")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="事件接收时间")
    
    class Config:
        use_enum_values = True  # 序列化时使用枚举值
```

### UserSummary (Pydantic Model)

```python
class UserSummary(BaseModel):
    """用户行为统计模型"""
    user_id: str
    views: int = Field(default=0, ge=0, description="浏览次数")
    adds_to_cart: int = Field(default=0, ge=0, description="加购次数")
    purchases: int = Field(default=0, ge=0, description="购买次数")
```

### 内存存储结构

```python
# Event Store 内存结构
events_db: Dict[str, UserEvent] = {}
# Key: event_id, Value: UserEvent 对象

# User Summary Store 内存结构
user_summaries: Dict[str, Dict[str, int]] = {}
# Key: user_id, Value: {"views": int, "adds_to_cart": int, "purchases": int}

# 异步锁保护
events_lock = asyncio.Lock()
summaries_lock = asyncio.Lock()
```

### 存储操作的并发安全

所有对共享数据结构的读写操作都需要通过异步锁保护：

```python
# 示例：原子性更新用户统计
async with summaries_lock:
    if user_id not in user_summaries:
        user_summaries[user_id] = {"views": 0, "adds_to_cart": 0, "purchases": 0}
    user_summaries[user_id][counter_type] += 1
```


## Correctness Properties

*属性（Property）是系统在所有有效执行中都应该保持为真的特征或行为——本质上是关于系统应该做什么的形式化陈述。属性是人类可读规范和机器可验证正确性保证之间的桥梁。*

### Property 1: 事件字段验证完整性

*对于任意*事件数据，当且仅当它包含非空的 event_id、user_id、event_type（有效枚举值）和 product_id 字段时，Event_API 应该接受该事件并返回 201 或 200 状态码；否则应该返回 422 状态码（FastAPI 自动验证）。

**Validates: Requirements 1.2, 1.4, 1.5**

### Property 2: 有效事件类型枚举

*对于任意*事件，当 event_type 为 "product_view"、"add_to_cart" 或 "purchase" 之一时应该被接受，当 event_type 为其他任意值时应该被拒绝并返回 422 状态码（FastAPI 自动验证）。

**Validates: Requirements 1.5**

### Property 3: 事件存储 Round-Trip

*对于任意*有效的 UserEvent 对象，提交到 Event_API 后，从 Event_Store 中读取该事件应该返回包含相同 event_id、user_id、event_type 和 product_id 的事件对象。

**Validates: Requirements 2.1, 2.2**

### Property 4: 时间戳自动记录

*对于任意*提交的事件，Event_Store 保存的事件对象应该包含一个合理的 timestamp 字段（在提交时间前后的合理范围内）。

**Validates: Requirements 2.3**

### Property 5: 幂等性保证

*对于任意*事件和任意正整数 n（n ≥ 1），使用相同 event_id 提交该事件 n 次，用户的统计数据应该仅增加一次，且第一次提交返回 201，后续提交返回 200。

**Validates: Requirements 3.1, 3.2, 3.3, 3.5**

### Property 6: 事件类型与计数器映射

*对于任意*用户和任意事件类型（product_view、add_to_cart、purchase），提交该类型的事件应该使对应的计数器（views、adds_to_cart、purchases）增加 1，而其他计数器保持不变。

**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 7: 统计查询 Round-Trip

*对于任意*用户，提交 n 个 product_view 事件、m 个 add_to_cart 事件和 k 个 purchase 事件后，查询该用户的统计数据应该返回 views=n、adds_to_cart=m、purchases=k。

**Validates: Requirements 5.2, 5.3**

### Property 8: 不存在用户返回零值

*对于任意*从未提交过事件的 user_id，查询该用户的统计数据应该返回 HTTP 200 状态码和零值统计（views=0, adds_to_cart=0, purchases=0）。

**Validates: Requirements 5.4**

### Property 9: 无效 user_id 查询拒绝

*对于任意*空字符串或格式无效的 user_id，查询统计数据应该返回 HTTP 422 状态码和错误描述（FastAPI 自动验证）。

**Validates: Requirements 5.5**

## Error Handling

### 错误分类和处理策略

#### 1. 客户端错误（4xx）

**400 Bad Request - 请求数据验证失败**

触发条件：
- 缺少必需字段（event_id、user_id、event_type、product_id）
- 字段值为空字符串
- event_type 不在允许的枚举值中
- user_id 格式无效（查询接口）

处理策略：
- 使用 Pydantic 的 ValidationError 自动捕获
- 返回结构化错误信息，包含具体的验证失败原因
- 记录 warning 级别日志

错误响应格式：
```json
{
    "error": "Validation failed",
    "details": {
        "field": "event_type",
        "message": "value is not a valid enumeration member"
    }
}
```

**404 Not Found - 资源不存在**

触发条件：
- 访问不存在的 API 端点

处理策略：
- FastAPI 默认处理
- 返回标准 404 响应

**422 Unprocessable Entity - Pydantic 验证失败**

触发条件：
- FastAPI 自动验证请求体或路径参数失败

处理策略：
- FastAPI 自动返回详细的验证错误信息
- 无需手动处理，框架自动完成

#### 2. 服务器错误（5xx）

**500 Internal Server Error - 存储操作失败**

触发条件：
- Event_Store 保存事件失败（如内存不足）
- User_Summary_Store 更新统计失败
- 未预期的运行时异常

处理策略：
- 捕获所有未处理的异常
- 记录 error 级别日志，包含完整堆栈信息
- 返回通用错误信息（不暴露内部实现细节）
- 保持数据一致性（事务性操作）

错误响应格式：
```json
{
    "error": "Internal server error",
    "message": "Failed to process event"
}
```

### 并发安全错误处理

**异步锁超时**

虽然当前内存实现使用简单的 asyncio.Lock，但在高并发场景下需要考虑：
- 使用 asyncio.wait_for 配合 timeout 参数避免死锁
- 超时后返回 503 Service Unavailable
- 记录并发冲突的监控指标

### 日志记录策略

```python
# 使用 Python logging 模块
import logging

# 不同级别的日志
logging.info(f"Event received: event_id={event_id}")           # 正常流程
logging.warning(f"Duplicate event: event_id={event_id}")       # 幂等性触发
logging.error(f"Storage failed: {error}", exc_info=True)       # 存储失败
```

### 错误恢复机制

由于使用内存存储，当前版本不支持持久化错误恢复。未来扩展方向：
- 使用 Redis 等持久化内存数据库
- 实现 Write-Ahead Log (WAL)
- 定期快照备份

## Testing Strategy

### 测试方法论

本系统采用**双轨测试策略**，结合单元测试和基于属性的测试（Property-Based Testing, PBT）：

- **单元测试**：验证特定示例、边界条件和错误场景
- **属性测试**：验证通用属性在大量随机输入下的正确性

两者互补，共同保证系统的全面正确性：单元测试捕获具体的 bug，属性测试验证通用的正确性保证。

### 属性测试配置

**测试库选择**: Hypothesis（Python 的主流 PBT 库）

**配置要求**:
- 每个属性测试最少运行 100 次迭代（通过 `@settings(max_examples=100)` 配置）
- 每个测试必须通过注释引用设计文档中的属性编号
- 标签格式: `# Feature: event-processing-service, Property {N}: {property_text}`

**示例配置**:
```python
from hypothesis import given, settings, strategies as st

@settings(max_examples=100)
@given(
    event_id=st.text(min_size=1),
    user_id=st.text(min_size=1),
    event_type=st.sampled_from(["product_view", "add_to_cart", "purchase"]),
    product_id=st.text(min_size=1)
)
def test_property_3_event_storage_roundtrip(event_id, user_id, event_type, product_id):
    """
    Feature: event-processing-service, Property 3: 事件存储 Round-Trip
    对于任意有效的 UserEvent 对象，提交后读取应该返回相同的字段值
    """
    # 测试实现
    pass
```

### 测试覆盖范围

#### 1. API 层测试（FastAPI TestClient + httpx.AsyncClient）

**单元测试**:
- 测试 POST /events 端点存在性
- 测试 GET /users/{user_id}/summary 端点存在性
- 测试 404 错误处理
- 测试 FastAPI 自动生成的 OpenAPI 文档

**属性测试**:
- Property 1: 字段验证完整性
- Property 2: 事件类型枚举验证
- Property 5: 幂等性保证（HTTP 状态码）
- Property 9: 无效 user_id 查询拒绝

#### 2. 业务逻辑层测试

**Idempotency Guard 属性测试**:
- Property 5: 重复 event_id 检测

**Event Processor 属性测试**:
- Property 6: 事件类型与计数器映射
- Property 7: 统计查询 Round-Trip

#### 3. 数据访问层测试

**Event Store 属性测试**:
- Property 3: 事件存储 Round-Trip
- Property 4: 时间戳自动记录

**User Summary Store 属性测试**:
- Property 8: 不存在用户返回零值

#### 4. 集成测试

**端到端流程测试**:
- 完整的事件提交 → 存储 → 统计更新 → 查询流程
- 并发场景测试（多线程提交事件）
- 幂等性端到端验证

#### 5. 错误场景测试

**单元测试**:
- 存储失败时返回 500（通过 mock 模拟）
- 并发锁超时处理
- 未预期异常的全局捕获

### 测试数据生成策略（Hypothesis Strategies）

```python
from hypothesis import strategies as st

# 有效事件生成器
valid_event_strategy = st.fixed_dictionaries({
    'event_id': st.text(min_size=1, max_size=100),
    'user_id': st.text(min_size=1, max_size=50),
    'event_type': st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    'product_id': st.text(min_size=1, max_size=100)
})

# 无效事件生成器（缺少字段）
invalid_event_strategy = st.fixed_dictionaries({
    'event_id': st.one_of(st.none(), st.just('')),
    'user_id': st.text(min_size=1),
    'event_type': st.sampled_from(['product_view', 'add_to_cart', 'purchase']),
    'product_id': st.text(min_size=1)
})

# 无效事件类型生成器
invalid_event_type_strategy = st.text().filter(
    lambda x: x not in ['product_view', 'add_to_cart', 'purchase']
)
```

### 性能测试

虽然不是核心功能测试，但应该包含基准测试：
- 单线程下每秒处理事件数
- 多线程并发下的吞吐量
- 内存使用情况监控

### 测试组织结构

```
tests/
├── unit/
│   ├── test_idempotency_guard.py
│   ├── test_event_store.py
│   └── test_user_summary_store.py
├── property/
│   ├── test_api_properties.py          # Property 1, 2, 5, 9
│   ├── test_storage_properties.py      # Property 3, 4
│   ├── test_business_properties.py     # Property 6, 7, 8
│   └── conftest.py                     # Hypothesis strategies
├── integration/
│   ├── test_end_to_end.py
│   └── test_concurrency.py
└── conftest.py                         # Pytest fixtures
```

### 持续集成要求

- 所有测试必须在 CI 流程中自动运行
- 代码覆盖率目标：≥ 90%
- 属性测试失败时，Hypothesis 会自动缩小失败案例（shrinking），必须记录并修复
