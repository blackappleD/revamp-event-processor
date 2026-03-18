"""
FastAPI 应用主文件

配置 FastAPI 应用，注册路由，初始化数据库连接和存储实例。
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging

from app.config import load_config, get_database_config, get_server_config
from app.storage.database import DatabaseManager
from app.storage.mysql import MySQLEventStore, MySQLUserSummaryStore
from app.services.idempotency import IdempotencyGuard
from app.services.processor import EventProcessor
from app.api import events, users

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局变量存储实例
db_manager: DatabaseManager = None
event_processor: EventProcessor = None
summary_store: MySQLUserSummaryStore = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    
    启动时初始化数据库连接和存储实例，关闭时清理资源。
    """
    global db_manager, event_processor, summary_store
    
    try:
        # 加载配置
        config = load_config()
        db_config = get_database_config(config)
        
        # 初始化数据库管理器
        db_manager = DatabaseManager(db_config)
        await db_manager.init_db()
        
        # 初始化存储实例
        event_store = MySQLEventStore(db_manager.get_session)
        summary_store = MySQLUserSummaryStore(db_manager.get_session)
        
        # 初始化业务逻辑组件
        idempotency_guard = IdempotencyGuard(event_store)
        event_processor = EventProcessor(event_store, summary_store, idempotency_guard)
        
        logger.info("应用启动完成")
        
        yield
        
    finally:
        # 关闭数据库连接
        if db_manager:
            await db_manager.close()
        logger.info("应用已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="Event Processing Service",
    description="用户行为事件处理服务",
    version="1.0.0",
    lifespan=lifespan
)


# 依赖注入覆盖
async def get_event_processor_override():
    """获取事件处理器实例"""
    return event_processor


async def get_summary_store_override():
    """获取用户统计存储实例"""
    return summary_store


# 覆盖依赖注入
app.dependency_overrides[events.get_event_processor] = get_event_processor_override
app.dependency_overrides[users.get_summary_store] = get_summary_store_override


# 注册路由
app.include_router(events.router)
app.include_router(users.router)


# 全局异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    全局异常处理器
    
    捕获所有未处理的异常，返回统一的错误响应。
    """
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "内部服务器错误", "message": str(exc)}
    )


@app.get("/")
async def root():
    """健康检查端点"""
    return {"status": "ok", "service": "Event Processing Service"}
