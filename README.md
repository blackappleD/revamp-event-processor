# Event Processing Service

事件处理服务是 Revamp 电商平台的用户行为分析和个性化营销系统的核心组件。该服务负责接收、存储和统计用户在平台上的行为事件，为后续的数据分析和营销决策提供基础数据支持。

## 核心功能

- 接收用户行为事件（浏览商品、加入购物车、购买）
- 幂等性保证（防止重复事件统计）
- 实时更新用户行为统计
- 查询用户行为汇总数据

## 技术栈

- **Web 框架**: FastAPI - 高性能异步框架，自动生成 OpenAPI 文档
- **数据存储**: MySQL - 可靠的关系型数据库，支持 ACID 事务
- **ORM 框架**: SQLModel - 结合 SQLAlchemy 和 Pydantic 的优势
- **数据库驱动**: aiomysql - 异步 MySQL 驱动
- **配置管理**: PyYAML - YAML 配置文件支持

## 数据模型设计

### 分层架构

本项目遵循 FastAPI 最佳实践，将数据模型分为两层：

1. **Database Models (SQLModel)**: 定义数据库表结构，仅用于数据库操作
2. **API Schemas (Pydantic)**: 定义 API 请求验证和响应序列化，用于接口层

这种分离设计避免直接暴露数据库结构，提高系统的安全性和可维护性。

### 数据库表结构

#### events 表

存储用户行为事件的完整信息。

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | BIGINT | 自增主键 | PRIMARY KEY |
| event_id | VARCHAR(255) | 事件唯一标识 | UNIQUE, INDEX |
| user_id | VARCHAR(100) | 用户标识 | INDEX |
| event_type | ENUM | 事件类型 | product_view, add_to_cart, purchase |
| product_id | VARCHAR(100) | 商品标识 | NOT NULL |
| timestamp | DATETIME(6) | 事件时间戳 | DEFAULT CURRENT_TIMESTAMP |

#### user_summaries 表

存储用户的行为统计数据。

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| user_id | VARCHAR(100) | 用户标识 | PRIMARY KEY |
| views | INT UNSIGNED | 浏览次数 | DEFAULT 0 |
| adds_to_cart | INT UNSIGNED | 加购次数 | DEFAULT 0 |
| purchases | INT UNSIGNED | 购买次数 | DEFAULT 0 |
| updated_at | DATETIME(6) | 更新时间 | ON UPDATE CURRENT_TIMESTAMP |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置数据库

创建 MySQL 数据库：

```sql
CREATE DATABASE event_processing CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'event_service'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON event_processing.* TO 'event_service'@'localhost';
FLUSH PRIVILEGES;
```

### 3. 配置文件

在项目根目录创建 `config.yml` 文件（已提供模板）：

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
  echo: false

server:
  host: 0.0.0.0
  port: 8000
  reload: false
```

### 4. 初始化数据库表

应用启动时会自动创建数据库表，无需手动执行 SQL 脚本。

### 5. 运行服务

```bash
uvicorn app.main:app --reload
```

服务将在 `http://localhost:8000` 启动。

### 6. 访问 API 文档

FastAPI 自动生成交互式 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 端点使用示例

### 提交事件

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_id": "evt_001",
    "user_id": "user_123",
    "event_type": "product_view",
    "product_id": "prod_456"
  }'
```

响应（新事件）：
```json
{
  "status": "created",
  "event_id": "evt_001"
}
```

响应（重复事件）：
```json
{
  "status": "duplicate",
  "event_id": "evt_001"
}
```

### 查询用户统计

```bash
curl http://localhost:8000/users/user_123/summary
```

响应：
```json
{
  "user_id": "user_123",
  "views": 5,
  "adds_to_cart": 2,
  "purchases": 1
}
```

## 运行测试

```bash
# 运行所有测试
pytest tests/

# 运行单元测试
pytest tests/unit/

# 运行属性测试
pytest tests/property/

# 运行集成测试
pytest tests/integration/

# 查看测试覆盖率
pytest --cov=app tests/
```

## 项目结构

```
.
├── app/
│   ├── api/              # API 路由层
│   │   ├── events.py     # 事件接收端点
│   │   └── users.py      # 用户统计查询端点
│   ├── models/           # 数据模型
│   │   ├── database.py   # SQLModel 数据库模型
│   │   └── schemas.py    # Pydantic API Schemas
│   ├── services/         # 业务逻辑层
│   │   ├── idempotency.py  # 幂等性保护
│   │   └── processor.py    # 事件处理器
│   ├── storage/          # 数据访问层
│   │   ├── base.py       # 存储抽象接口
│   │   ├── database.py   # 数据库连接管理
│   │   └── mysql.py      # MySQL 存储实现
│   ├── config.py         # 配置加载
│   └── main.py           # FastAPI 应用入口
├── tests/                # 测试目录
│   ├── unit/             # 单元测试
│   ├── property/         # 属性测试
│   └── integration/      # 集成测试
├── config.yml            # 配置文件（需自行创建）
└── requirements.txt      # Python 依赖
```

## 架构设计

### 分层架构

系统采用经典的三层架构设计：

1. **API Layer**: 处理 HTTP 请求和响应，使用 FastAPI 路由
2. **Business Logic Layer**: 实现核心业务逻辑（幂等性检查、事件处理）
3. **Data Access Layer**: 抽象存储接口，支持替换不同的存储后端

### 数据模型分离

- **Database Models**: 使用 SQLModel 定义，映射数据库表结构
- **API Schemas**: 使用 Pydantic 定义，用于请求验证和响应序列化
- **转换函数**: 在两层之间进行数据转换，保持关注点分离

### 并发安全

使用 MySQL 事务和行锁（SELECT FOR UPDATE）保证统计更新的原子性：

- 多个并发请求更新同一用户的统计时，通过行锁串行化执行
- 避免数据竞争和统计不一致问题

## 幂等性保证

系统通过 `event_id` 的唯一性索引实现幂等性：

- 首次提交事件：返回 201 Created，更新用户统计
- 重复提交相同 event_id：返回 200 OK，跳过统计更新

这确保了即使客户端重试请求，用户统计数据也不会被重复计算。



## 架构扩展思路

### 当前架构限制

当前实现采用 MySQL 单机部署，适合中小规模场景。主要限制包括：

- **单点故障**: 数据库宕机导致服务不可用
- **性能瓶颈**: 单机数据库的 QPS 和存储容量有限
- **扩展性**: 垂直扩展（升级硬件）成本高且有上限

### 扩展到分布式架构

#### 1. 数据库层扩展

**读写分离**
- 主库处理写操作（事件存储、统计更新）
- 从库处理读操作（统计查询）
- 使用 MySQL 主从复制实现数据同步

**主从复制**
- 配置 MySQL Master-Slave 复制
- 写操作路由到主库，读操作路由到从库
- 注意主从延迟对数据一致性的影响

**分库分表**
- 按 user_id 哈希分片，将数据分散到多个数据库
- 事件表按时间分表，提高查询效率
- 使用分布式事务或最终一致性保证数据正确性

#### 2. 存储后端替换

系统采用抽象接口设计，支持替换不同的存储后端：

**实现步骤**:
1. 实现 `EventStore` 和 `UserSummaryStore` 接口
2. 在 `app/main.py` 中替换存储实例
3. 无需修改业务逻辑层和 API 层代码

**可选存储后端**:
- **PostgreSQL**: 更强大的 SQL 功能和扩展性
- **MongoDB**: NoSQL 数据库，适合高写入场景
- **Redis**: 内存数据库，适合高性能统计查询
- **Cassandra**: 分布式 NoSQL，适合海量数据存储

#### 3. 引入消息队列实现异步处理

**架构改进**:
```
客户端 → API → 消息队列 → 事件处理器 → 数据库
```

**优势**:
- 解耦事件接收和处理，提高 API 响应速度
- 支持削峰填谷，应对流量突发
- 提高系统容错能力（消息持久化）

**技术选型**:
- **Kafka**: 高吞吐量，适合大规模事件流处理
- **RabbitMQ**: 功能丰富，支持多种消息模式
- **Redis Streams**: 轻量级，适合中小规模场景

**实现思路**:
1. API 接收事件后立即返回，将事件发送到消息队列
2. 后台 Worker 从队列消费事件，执行存储和统计更新
3. 使用消息确认机制保证至少一次处理

#### 4. 缓存层优化

**统计数据缓存**:
- 使用 Redis 缓存用户统计数据
- 写入时更新缓存（Write-Through）
- 查询时优先从缓存读取，缓存未命中时查询数据库

**幂等性检查缓存**:
- 使用 Redis Set 缓存最近的 event_id
- 减少数据库查询压力
- 设置合理的过期时间（如 24 小时）

#### 5. 水平扩展策略

**API 层扩展**:
- 部署多个 FastAPI 实例
- 使用 Nginx 或云负载均衡器分发请求
- 无状态设计，支持任意扩展

**数据库层扩展**:
- 使用数据库中间件（如 ProxySQL、Vitess）
- 实现自动分片和路由
- 支持在线扩容和缩容

**监控和告警**:
- 使用 Prometheus + Grafana 监控系统指标
- 设置关键指标告警（QPS、延迟、错误率）
- 日志聚合和分析（ELK Stack）

## 开发指南

### 代码规范

- 所有代码注释使用中文
- 变量和函数命名使用英文，遵循 camelCase 或 snake_case
- 严格的类型提示（Type Hints）
- 完善的错误处理和日志记录

### 测试策略

本项目采用双轨测试策略：

- **单元测试**: 验证特定示例和边界条件
- **属性测试**: 使用 Hypothesis 验证通用属性（每个测试运行 100+ 次）

### Git 提交规范

格式：`<type>(<scope>): <subject>`

示例：
- `feat(api): 新增事件接收端点`
- `fix(storage): 修复并发更新bug`
- `docs(readme): 更新部署文档`

## 许可证

MIT License
