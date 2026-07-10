"""
应用配置管理（python-dotenv + pydantic-settings）
"""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """全局配置"""

    # ── 应用 ──
    APP_NAME: str = "中医药诊疗智能体"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SECRET_KEY: str = ""

    # ── MySQL 业务主库 ──
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "tcm_knowledge"
    DB_CHARSET: str = "utf8mb4"

    # ── 连接池 ──
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 3600
    DB_ECHO: bool = False

    # ── Neo4j 图谱库 ──
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USERNAME: str = "neo4j"
    NEO4J_PASSWORD: str = ""
    NEO4J_DATABASE: str = "neo4j"

    # ── Milvus 向量库（Docker Standalone）──
    MILVUS_URI: str = "http://localhost:19530"

    # ── LLM ──
    LLM_API_BASE: str = "https://api.deepseek.com/v1"
    LLM_API_KEY: str = ""
    LLM_CHAT_MODEL: str = "deepseek-chat"

    # ── Embedding（本地 BGE 模型）──
    EMBED_API_BASE: str = ""
    EMBED_API_KEY: str = ""
    LLM_EMBED_MODEL: str = "local:bge-large-zh-v1.5"

    # ── CORS ──
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    # ── 日志 ──
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "./logs"

    # ── 文件上传 ──
    UPLOAD_DIR: str = "./data/uploads"
    MAX_UPLOAD_SIZE_MB: int = 50

    @property
    def DATABASE_URL(self) -> str:
        """构建 MySQL 同步连接串（pymysql）"""
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            f"?charset={self.DB_CHARSET}"
        )

    @property
    def DATABASE_URL_ASYNC(self) -> str:
        """构建 MySQL 异步连接串（aiomysql）"""
        return (
            f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            f"?charset={self.DB_CHARSET}"
        )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
