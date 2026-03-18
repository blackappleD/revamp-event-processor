# Design Document: Event Processing Service

## Overview

事件处理服务是一个基于 Python 的 RESTful API 服务，负责接收、存储和统计用户行为事件。系统采用 MySQL 数据库实现可靠的数据持久化和查询，同时通过模块化设计保证未来可扩展到分布式架构。

### 核心功能

- 接收用户行为事件（浏览、加购、购买）
- 幂等性保证（防止重复事件统计）
- 实时更新用户行为统计
- 查询用户行为汇总数据

### 技术选型理由

- **Web 框架**: FastAPI - 原生支持 Pydantic、自动生成 OpenAPI 文档、异步支持、类型提示友好
- **数据存储**: MySQL - 提供可靠的数据持久化、ACID 事务保证、成熟的生态系统和运维工具
- **ORM 框架**: SQLModel - 结合 SQLAlchemy 和 Pydantic,提供统一的数据模型定义、类型验证和数据库映射
- **数据库驱动**: aiomysql (异步驱动) - 提供异步数据库操作和连接池管理
- **配置管理**: PyYAML - 使用 config.yml 文件管理数据库连接、服务端口等配置项
- **并发控制**: MySQL 事务 + 行锁 - 保证统计更新的原子性和数据一致性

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
    
    EventStore --> MySQL[(MySQL Database)]
    UserSummaryStore --> MySQL
    
    style EventStore fill:#e1f5ff
    style UserSummaryStore fill:#e1f5ff
    style MySQL fill:#ffe1e1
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
│  - MySQL Event Store                │  ← MySQL 存储实现
│  - MySQL Summary Store              │
│  - Database Connection Manager      │  ← 连接池管理
└─────────────────────────────────────┘
```

### 模块职责

1. **API Layer**: 处理 HTTP 请求和响应，路由分发
2. **Event Validator**: FastAPI + Pydantic 自动验证（无需单独实现）
3. **Idempotency Guard**: 检测重复 event_id，保证幂等性
4. **Event Processor**: 协调事件存储和统计更新
5. **Event Store**: 持久化事件数据到 MySQL
6. **User Summary Store**: 维护用户统计数据（MySQL 实现）
7. **Database Connection Manager**: 管理 MySQL 连接池和会话生命周期

## Components and Interfaces

### 1. Event API (FastAPI Router)

```python
# 事件接收端点
POST /events
Content-Type: application/json

Request Body (EventCreateSchema):
{
    "event_id": "string",      # 唯一事件标识
    "user_id": "string",       # 用户标识
    "event_type": "string",    # product_view | add_to_cart | purchase
    "product_id": "string"     # 商品标识
}

Response (201 Created - 新事件) (EventResponseSchema):
{
    "status": "created",
    "event_id": "string"
}

Response (200 OK - 重复事件) (EventResponseSchema):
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

Response (500 Internal Server Error - 数据库错误):
{
    "error": "string"
}

Response (503 Service Unavailable - 数据库连接失败):
{
    "error": "Database connection unavailable"
}
```

### 2. User Summary API (FastAPI Router)

```python
# 用户统计查询端点
GET /users/{user_id}/summary

Response (200 OK) (UserSummaryResponseSchema):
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
# FastAPI 通过 Pydantic Schema (EventCreateSchema) 自动完成验证
# 数据库模型 (Event) 与 API Schema 分离,避免直接暴露数据库结构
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
    
    async def process_event(self, event: EventCreateSchema) -> ProcessResult:
        """
        处理事件：存储事件并更新用户统计
        
        Args:
            event: API Schema 对象,不是数据库模型
        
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
    async def save_event(self, event: EventCreateSchema) -> bool:
        """
        保存事件数据到 MySQL
        
        Args:
            event: API Schema 对象,内部转换为数据库模型
        """
        pass
    
    @abstractmethod
    async def event_exists(self, event_id: str) -> bool:
        """检查事件是否存在于 MySQL"""
        pass
    
    @abstractmethod
    async def get_events_by_user(self, user_id: str) -> List[Event]:
        """从 MySQL 获取用户的所有事件（返回数据库模型）"""
        pass
```

### 7. User Summary Store Interface

```python
class UserSummaryStore(ABC):
    """用户统计存储抽象接口"""
    
    @abstractmethod
    async def increment_counter(self, user_id: str, counter_type: str) -> None:
        """在 MySQL 中增加用户的指定计数器（使用事务和行锁）"""
        pass
    
    @abstractmethod
    async def get_summary(self, user_id: str) -> UserSummaryResponseSchema:
        """
        从 MySQL 获取用户统计数据
        
        Returns:
            UserSummaryResponseSchema: API 响应 Schema,从数据库模型转换而来
        """
        pass
```

### 8. Database Connection Manager

```python
class DatabaseManager:
    """数据库连接管理器 - 管理 MySQL 连接池和会话"""
    
    def __init__(self, config: dict):
        """从 config.yml 加载数据库配置"""
        pass
    
    async def get_session(self) -> AsyncSession:
        """获取数据库会话"""
        pass
    
    async def close(self):
        """关闭数据库连接池"""
        pass
```

## Data Models

### 数据模型分层设计

遵循 FastAPI 最佳实践,将数据模型分为三层:

1. **Database Models (SQLModel)**: 定义数据库表结构、索引和关系,仅用于数据库操作
2. **API Schemas (Pydantic)**: 定义请求验证和响应序列化规则,用于 API 接口
3. **Domain Models (可选)**: 在复杂业务逻辑中使用的纯 Python 对象

**关键原则**: 不要直接将数据库模型暴露给 API 接口,使用独立的 Schema 层进行数据传输。

### 1. Database Models (SQLModel)

```python
from sqlmodel import SQLModel, Field
from datetime import datetime
from enum import Enum
from typing import Optional

class EventType(str, Enum):
    """事件类型枚举"""
    PRODUCT_VIEW = "product_view"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"

class Event(SQLModel, table=True):
    """事件数据库模型 - 映射到 events 表"""
    __tablename__ = "events"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: str = Field(max_length=255, unique=True, index=True, nullable=False)
    user_id: str = Field(max_length=100, index=True, nullable=False)
    event_type: EventType = Field(nullable=False)
    product_id: str = Field(max_length=100, nullable=False)
    timestamp: datetime = Field(default_factory=datetime.utcnow, nullable=False)

class UserSummaryDB(SQLModel, table=True):
    """用户统计数据库模型 - 映射到 user_summaries 表"""
    __tablename__ = "user_summaries"
    
    user_id: str = Field(max_length=100, primary_key=True)
    views: int = Field(default=0, ge=0, nullable=False)
    adds_to_cart: int = Field(default=0, ge=0, nullable=False)
    purchases: int = Field(default=0, ge=0, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
```

### 2. API Schemas (Pydantic)

```python
from pydantic import BaseModel, Field

class EventCreateSchema(BaseModel):
    """事件创建请求 Schema - API 输入"""
    event_id: str = Field(..., min_length=1, description="唯一事件标识")
    user_id: str = Field(..., min_length=1, description="用户标识")
    event_type: EventType = Field(..., description="事件类型")
    product_id: str = Field(..., min_length=1, description="商品标识")
    
    class Config:
        use_enum_values = True

class EventResponseSchema(BaseModel):
    """事件响应 Schema - API 输出"""
    status: str = Field(..., description="created 或 duplicate")
    event_id: str = Field(..., description="事件标识")

class UserSummaryResponseSchema(BaseModel):
    """用户统计响应 Schema - API 输出"""
    user_id: str
    views: int = Field(ge=0, description="浏览次数")
    adds_to_cart: int = Field(ge=0, description="加购次数")
    purchases: int = Field(ge=0, description="购买次数")
```

**模型转换示例**:
```python
# API Schema → Database Model
def create_event_from_schema(schema: EventCreateSchema) -> Event:
    return Event(
        event_id=schema.event_id,
        user_id=schema.user_id,
        event_type=schema.event_type,
        product_id=schema.product_id
    )

# Database Model → API Schema
def create_summary_response(db_model: UserSummaryDB) -> UserSummaryResponseSchema:
    return UserSummaryResponseSchema(
        user_id=db_model.user_id,
        views=db_model.views,
        adds_to_cart=db_model.adds_to_cart,
        purchases=db_model.purchases
    )
```

### MySQL 数据库结构

#### 配置管理

项目配置使用 YAML 文件保存在根目录的 `config.yml` 中：

```yaml
database:
  host: localhost
  port: 3306
  user: event_service
  password: your_password
  database: event_processing
  pool_size: 10
  max_overflow: 20
  pool_recycle: 3600
  echo: false  # SQLModel 引擎日志输出

server:
  host: 0.0.0.0
  port: 8000
  reload: false
```

#### 表结构设计

**events 表**:
```sql
CREATE TABLE events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    event_id VARCHAR(255) NOT NULL UNIQUE,
    user_id VARCHAR(100) NOT NULL,
    event_type ENUM('product_view', 'add_to_cart', 'purchase') NOT NULL,
    product_id VARCHAR(100) NOT NULL,
    timestamp DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_user_id (user_id),
    INDEX idx_event_type (event_type),
    INDEX idx_timestamp (timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

**user_summaries 表**:
```sql
CREATE TABLE user_summaries (
    user_id VARCHAR(100) PRIMARY KEY,
    views INT UNSIGNED NOT NULL DEFAULT 0,
    adds_to_cart INT UNSIGNED NOT NULL DEFAULT 0,
    purchases INT UNSIGNED NOT NULL DEFAULT 0,
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    INDEX idx_updated_at (updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### SQLModel 数据库模型

SQLModel 已在上面的 "Database Models (SQLModel)" 部分定义。

**SQLModel 优势**:
- 结合 SQLAlchemy 和 Pydantic 的优势
- 类型安全的数据库模型定义
- 自动类型验证和序列化
- 与 FastAPI 无缝集成
- 但遵循最佳实践,数据库模型不直接暴露给 API,使用独立的 Pydantic Schema

### 存储操作的并发安全

使用 MySQL 事务和行锁保证并发安全：

```python
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

# 示例：原子性更新用户统计（使用 SQLModel 和数据库事务）
async with AsyncSession(engine) as session:
    async with session.begin():
        # 使用 SELECT ... FOR UPDATE 获取行锁
        statement = select(UserSummaryDB).where(
            UserSummaryDB.user_id == user_id
        ).with_for_update()
        result = await session.execute(statement)
        summary = result.scalar_one_or_none()
        
        if summary is None:
            summary = UserSummaryDB(user_id=user_id)
            session.add(summary)
        
        # 更新计数器
        if counter_type == "views":
            summary.views += 1
        elif counter_type == "adds_to_cart":
            summary.adds_to_cart += 1
        elif counter_type == "purchases":
            summary.purchases += 1
        
        await session.commit()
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

### 数据库错误处理

**连接失败**:
- 启动时检查数据库连接，失败则拒绝启动
- 运行时连接断开，自动重连（连接池机制）
- 重连失败返回 503 Service Unavailable

**查询超时**:
- 设置查询超时时间（默认 5 秒）
- 超时返回 504 Gateway Timeout
- 记录慢查询日志

**事务冲突**:
- 使用乐观锁或悲观锁处理并发更新
- 死锁检测和自动重试（最多 3 次）
- 重试失败返回 500 Internal Server Error

**数据库初始化**:
- 使用 SQLModel.metadata.create_all() 在应用启动时自动创建表
- 简化部署流程,无需额外的迁移步骤
- 适合快速开发和小型项目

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
