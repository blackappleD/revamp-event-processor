# Implementation Plan: Event Processing Service

## Overview

基于 FastAPI 和 Pydantic 实现事件处理服务，使用内存数据库（Python 字典 + asyncio.Lock）存储事件和用户统计数据。系统采用分层架构设计，确保模块化和可扩展性。

## Tasks

- [x] 1. 项目初始化和依赖配置
  - 创建项目目录结构（app/、tests/、docs/）
  - 创建 requirements.txt 文件，包含 FastAPI、Uvicorn、Pydantic、Hypothesis、pytest、httpx
  - 创建 .gitignore 文件
  - _Requirements: 7.1_

- [ ] 2. 实现数据模型层（Pydantic Models）
  - [ ] 2.1 创建 app/models.py 文件，实现 EventType 枚举和 UserEvent 模型
    - 定义 EventType 枚举（product_view、add_to_cart、purchase）
    - 定义 UserEvent 模型，包含字段验证规则（min_length=1）
    - 添加 timestamp 字段，默认值为 datetime.utcnow
    - _Requirements: 1.2, 1.5, 2.2, 2.3_
  
  - [ ] 2.2 在 app/models.py 中实现 UserSummary 模型
    - 定义 UserSummary 模型，包含 user_id、views、adds_to_cart、purchases 字段
    - 添加字段验证（ge=0 确保非负）
    - _Requirements: 5.2_
  
  - [ ] 2.3 创建 app/models.py 中的响应模型
    - 定义 EventResponse 模型（status、event_id）
    - 定义 ErrorResponse 模型（error、message）
    - _Requirements: 1.3, 1.4_

- [ ] 3. 实现数据访问层（Storage Layer）
  - [ ] 3.1 创建 app/storage/base.py，定义存储抽象接口
    - 定义 EventStore 抽象基类（ABC）
    - 定义 UserSummaryStore 抽象基类（ABC）
    - _Requirements: 7.1, 7.2_
  
  - [ ] 3.2 创建 app/storage/memory.py，实现内存存储
    - 实现 InMemoryEventStore 类，使用字典存储事件（event_id -> UserEvent）
    - 实现 InMemoryUserSummaryStore 类，使用字典存储统计（user_id -> dict）
    - 为每个存储类添加 asyncio.Lock 保护并发访问
    - 实现 save_event、event_exists、get_events_by_user 方法
    - 实现 increment_counter、get_summary 方法
    - _Requirements: 2.1, 4.5, 7.2_
  
  - [ ]* 3.3 编写属性测试验证存储层正确性
    - **Property 3: 事件存储 Round-Trip**
    - **Validates: Requirements 2.1, 2.2**
  
  - [ ]* 3.4 编写属性测试验证时间戳记录
    - **Property 4: 时间戳自动记录**
    - **Validates: Requirements 2.3**
  
  - [ ]* 3.5 编写属性测试验证零值返回
    - **Property 8: 不存在用户返回零值**
    - **Validates: Requirements 5.4**

- [ ] 4. 实现业务逻辑层（Business Logic Layer）
  - [ ] 4.1 创建 app/services/idempotency.py，实现幂等性保护
    - 实现 IdempotencyGuard 类
    - 实现 is_duplicate 方法（检查 event_id 是否存在）
    - 实现 register 方法（注册新 event_id）
    - 使用 EventStore 的 event_exists 方法
    - _Requirements: 3.1, 3.2, 3.4_
  
  - [ ] 4.2 创建 app/services/processor.py，实现事件处理器
    - 实现 EventProcessor 类
    - 实现 process_event 方法，协调幂等性检查、事件存储和统计更新
    - 根据 event_type 映射到对应的计数器（views、adds_to_cart、purchases）
    - 返回 ProcessResult（is_duplicate、success、error）
    - _Requirements: 3.2, 3.5, 4.1, 4.2, 4.3, 4.4_
  
  - [ ]* 4.3 编写属性测试验证幂等性保证
    - **Property 5: 幂等性保证**
    - **Validates: Requirements 3.1, 3.2, 3.3, 3.5**
  
  - [ ]* 4.4 编写属性测试验证事件类型与计数器映射
    - **Property 6: 事件类型与计数器映射**
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
  
  - [ ]* 4.5 编写属性测试验证统计查询 Round-Trip
    - **Property 7: 统计查询 Round-Trip**
    - **Validates: Requirements 5.2, 5.3**

- [ ] 5. Checkpoint - 确保存储层和业务逻辑层测试通过
  - 运行所有单元测试和属性测试，确保无错误
  - 如有问题请询问用户

- [ ] 6. 实现 API 层（FastAPI Routes）
  - [ ] 6.1 创建 app/api/events.py，实现事件接收端点
    - 实现 POST /events 路由
    - 使用 Pydantic 自动验证请求体（UserEvent 模型）
    - 调用 EventProcessor.process_event 处理事件
    - 根据 is_duplicate 返回 201 或 200 状态码
    - 添加全局异常处理器，捕获存储失败返回 500
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.4, 3.3_
  
  - [ ] 6.2 创建 app/api/users.py，实现用户统计查询端点
    - 实现 GET /users/{user_id}/summary 路由
    - 使用 Path 参数验证 user_id（min_length=1）
    - 调用 UserSummaryStore.get_summary 获取统计数据
    - 返回 UserSummary 模型（不存在用户返回零值）
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_
  
  - [ ] 6.3 创建 app/main.py，配置 FastAPI 应用
    - 创建 FastAPI 应用实例
    - 注册事件路由和用户路由
    - 配置全局异常处理器（ValidationError、通用 Exception）
    - 添加日志配置（logging 模块）
    - 创建存储实例并注入到路由中（依赖注入）
    - _Requirements: 7.1_
  
  - [ ]* 6.4 编写属性测试验证 API 字段验证
    - **Property 1: 事件字段验证完整性**
    - **Validates: Requirements 1.2, 1.4, 1.5**
  
  - [ ]* 6.5 编写属性测试验证事件类型枚举
    - **Property 2: 有效事件类型枚举**
    - **Validates: Requirements 1.5**
  
  - [ ]* 6.6 编写属性测试验证无效 user_id 拒绝
    - **Property 9: 无效 user_id 查询拒绝**
    - **Validates: Requirements 5.5**

- [ ] 7. 实现集成测试
  - [ ]* 7.1 创建 tests/integration/test_end_to_end.py
    - 测试完整流程：提交事件 → 查询统计 → 验证结果
    - 测试幂等性端到端场景（重复提交相同 event_id）
    - 使用 httpx.AsyncClient 测试异步端点
    - _Requirements: 1.1, 2.1, 3.5, 4.1, 5.1_
  
  - [ ]* 7.2 创建 tests/integration/test_concurrency.py
    - 测试并发提交事件的正确性
    - 使用 asyncio.gather 模拟多个并发请求
    - 验证统计数据的原子性更新
    - _Requirements: 4.5_

- [ ] 8. Checkpoint - 确保所有测试通过
  - 运行完整测试套件（pytest tests/）
  - 检查代码覆盖率（目标 ≥ 90%）
  - 如有问题请询问用户

- [ ] 9. 编写项目文档
  - [ ] 9.1 创建 README.md 文件
    - 添加项目简介和核心功能说明
    - 说明数据模型结构（UserEvent、UserSummary 字段定义）
    - 提供 API 端点使用示例（curl 命令）
    - 说明如何运行项目（uvicorn app.main:app --reload）
    - 说明如何运行测试（pytest tests/）
    - _Requirements: 6.1, 6.2, 6.3, 6.5_
  
  - [ ] 9.2 在 README.md 中添加架构扩展说明
    - 说明当前内存存储的限制
    - 提供扩展到分布式架构的思路（消息队列、Redis、数据库分片）
    - 说明如何替换存储后端（实现 EventStore 和 UserSummaryStore 接口）
    - _Requirements: 6.4, 7.2, 7.3, 7.4, 7.5_

- [ ] 10. 最终检查和优化
  - 检查所有代码的类型提示（Type Hints）
  - 确保所有函数和类都有中文文档字符串
  - 运行 FastAPI 应用，手动测试 API 端点
  - 验证 OpenAPI 文档自动生成（访问 /docs）
  - _Requirements: 7.1, 7.5_

## Notes

- 任务标记 `*` 为可选任务，可跳过以加快 MVP 开发
- 每个任务都引用了具体的需求编号，确保可追溯性
- Checkpoint 任务确保增量验证，及早发现问题
- 属性测试使用 Hypothesis 库，每个测试至少运行 100 次迭代
- 单元测试和属性测试互补，共同保证系统正确性
- 所有代码注释和文档使用中文编写
