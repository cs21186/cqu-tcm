"""
MySQL 数据库连接与会话管理

提供：
- engine 全局单例
- SessionLocal 会话工厂
- get_db 依赖注入（FastAPI Depends）
"""

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, Engine, event
from sqlalchemy.orm import sessionmaker, Session

from config.settings import get_settings

logger = logging.getLogger(__name__)

# ── 全局单例 ──
_engine: Engine = None
_SessionLocal: sessionmaker = None


def init_engine(database_url: str = None, echo: bool = None) -> Engine:
    """
    初始化数据库引擎（应用启动时调用一次）。

    Args:
        database_url: 连接串（默认从配置读取）
        echo: 是否打印 SQL

    Returns:
        Engine
    """
    global _engine, _SessionLocal

    settings = get_settings()

    url = database_url or settings.DATABASE_URL
    echo_sql = echo if echo is not None else settings.DB_ECHO

    _engine = create_engine(
        url,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=True,        # 连接前检测可用性
        echo=echo_sql,
        future=True,
    )

    # 连接池事件监听
    @event.listens_for(_engine, "connect")
    def _on_connect(dbapi_conn, connection_record):
        """连接建立时设置字符集"""
        cursor = dbapi_conn.cursor()
        cursor.execute("SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.close()

    _SessionLocal = sessionmaker(
        bind=_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )

    logger.info(f" MySQL 连接池已建立: {url.split('@')[1].split('/')[0]}")
    return _engine


def get_engine() -> Engine:
    """获取全局 Engine"""
    if _engine is None:
        raise RuntimeError("数据库引擎未初始化，请先调用 init_engine()")
    return _engine


def get_session_factory() -> sessionmaker:
    """获取会话工厂"""
    if _SessionLocal is None:
        raise RuntimeError("会话工厂未初始化")
    return _SessionLocal


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """
    手动管理会话（用于脚本/非 Web 场景）。

    用法：
        with session_scope() as sess:
            result = sess.execute(...)
    """
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI 依赖注入：自动获取 + 释放会话，请求成功自动提交。

    用法：
        @router.get("/items")
        def list_items(db: Session = Depends(get_db)):
            ...
    """
    session = get_session_factory()()
    try:
        yield session
        session.commit()       # 请求成功 → 提交事务
    except Exception:
        session.rollback()      # 请求异常 → 回滚
        raise
    finally:
        session.close()
