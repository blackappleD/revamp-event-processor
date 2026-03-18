"""
配置加载模块

从根目录的 config.yml 文件加载数据库和服务器配置。
提供配置验证，确保必需字段存在。
"""

import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any


@dataclass
class DatabaseConfig:
    """数据库配置"""
    host: str
    port: int
    user: str
    password: str
    database: str
    pool_size: int = 10
    max_overflow: int = 20
    pool_recycle: int = 3600
    echo: bool = False


@dataclass
class ServerConfig:
    """服务器配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False


def load_config(config_path: str = "config.yml") -> Dict[str, Any]:
    """
    从 YAML 文件加载配置
    
    Args:
        config_path: 配置文件路径，默认为根目录的 config.yml
    
    Returns:
        Dict[str, Any]: 配置字典，包含 database 和 server 配置
    
    Raises:
        FileNotFoundError: 配置文件不存在
        ValueError: 配置文件格式错误或缺少必需字段
    """
    config_file = Path(config_path)
    
    if not config_file.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 验证必需字段
    if 'database' not in config:
        raise ValueError("配置文件缺少 'database' 配置项")
    
    db_config = config['database']
    required_db_fields = ['host', 'port', 'user', 'password', 'database']
    for field in required_db_fields:
        if field not in db_config:
            raise ValueError(f"数据库配置缺少必需字段: {field}")
    
    return config


def get_database_config(config: Dict[str, Any]) -> DatabaseConfig:
    """
    从配置字典中提取数据库配置
    
    Args:
        config: 配置字典
    
    Returns:
        DatabaseConfig: 数据库配置对象
    """
    db = config['database']
    return DatabaseConfig(
        host=db['host'],
        port=db['port'],
        user=db['user'],
        password=db['password'],
        database=db['database'],
        pool_size=db.get('pool_size', 10),
        max_overflow=db.get('max_overflow', 20),
        pool_recycle=db.get('pool_recycle', 3600),
        echo=db.get('echo', False)
    )


def get_server_config(config: Dict[str, Any]) -> ServerConfig:
    """
    从配置字典中提取服务器配置
    
    Args:
        config: 配置字典
    
    Returns:
        ServerConfig: 服务器配置对象
    """
    server = config.get('server', {})
    return ServerConfig(
        host=server.get('host', '0.0.0.0'),
        port=server.get('port', 8000),
        reload=server.get('reload', False)
    )
