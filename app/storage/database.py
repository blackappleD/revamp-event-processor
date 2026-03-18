"""
数据库连接管理

管理 MySQL 连接池和会话生命周期。
使用 SQLModel 的异步引擎，支持连接池配置。
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import sessionmaker
from app.config import DatabaseConfig
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    数据库连接管理器
    
    负责创建和管理 MySQL 异步引擎和连接池。
    提供会话获取和数据库初始化功能。
    """
    
    def __init__(self, config: DatabaseConfig):
        """
        初始化数据库管理器
        
        Args:
            config: 数据库配置对象
        """
        self.config = config
        self.engine: AsyncEngine = None
        self._session_maker = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """
        创建异步数据库引擎
        
        使用 aiomysql 驱动，配置连接池参数。
        """
        # 构建数据库连接 URL
        database_url = (
            f"mysql+aiomysql://{self.config.user}:{self.config.password}"
            f"@{self.config.host}:{self.config.port}/{self.config.database}"
        )
        
        # 创建异步引擎
        self.engine = create_async_engine(
            database_url,
            echo=self.config.echo,
            pool_size=self.config.pool_size,
            max_overflow=self.config.max_overflow,
            pool_recycle=self.config.pool_recycle,
            pool_pre_ping=True  # 连接前检查连接有效性
        )
        
        # 创建会话工厂
        self._session_maker = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
        
        logger.info(f"数据库引擎已初始化: {self.config.host}:{self.config.port}/{self.config.database}")
    
    async def get_session(self) -> AsyncSession:
        """
        获取数据库会话
        
        Returns:
            AsyncSession: 异步数据库会话对象
        
        Note:
            调用方需要负责关闭会话（使用 async with 语法）
        """
        async with self._session_maker() as session:
            yield session
    
    async def init_db(self):
        """
        初始化数据库表
        
        使用 SQLModel.metadata.create_all() 创建所有表。
        如果表已存在则跳过，不会覆盖现有数据。
        """
        try:
            async with self.engine.begin() as conn:
                await conn.run_sync(SQLModel.metadata.create_all)
            logger.info("数据库表初始化完成")
        except Exception as e:
            logger.error(f"数据库表初始化失败: {e}", exc_info=True)
            raise
    
    async def close(self):
        """
        关闭数据库连接池
        
        释放所有数据库连接资源。
        应在应用关闭时调用。
        """
        if self.engine:
            await self.engine.dispose()
            logger.info("数据库连接池已关闭")
