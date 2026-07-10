"""对话日志持久化到 MySQL"""
import logging
from sqlalchemy import text

logger = logging.getLogger(__name__)


class ChatLogger:
    """对话日志器 — 写 chat_sessions + chat_messages 到 MySQL"""

    def __init__(self, engine):
        self.engine = engine

    def create_session(self, session_type: str = "qa", title: str = None, user_id: int = None) -> int:
        """创建会话，返回 session_id"""
        with self.engine.connect() as conn:
            result = conn.execute(text("""
                INSERT INTO chat_sessions (user_id, session_type, session_title, message_count, status, created_at, updated_at)
                VALUES (:uid, :stype, :title, 0, 'active', NOW(), NOW())
            """), {"uid": user_id, "stype": session_type, "title": (title or "新对话")[:200]})
            conn.commit()
            sid = result.lastrowid
            logger.info(f"会话已创建: id={sid}")
            return sid

    def log_message(self, session_id: int, role: str, content: str,
                    content_type: str = "text", tool_calls: str = None,
                    tokens_used: int = None, latency_ms: int = None):
        """记录一条消息"""
        if not session_id:
            return
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO chat_messages (session_id, role, content, content_type, tool_calls, tokens_used, latency_ms, created_at)
                    VALUES (:sid, :role, :content, :ctype, :tc, :tokens, :latency, NOW())
                """), {
                    "sid": session_id, "role": role, "content": content[:8000],
                    "ctype": content_type, "tc": tool_calls,
                    "tokens": tokens_used, "latency": latency_ms,
                })
                # 更新消息计数
                conn.execute(text("""
                    UPDATE chat_sessions SET message_count = message_count + 1, updated_at = NOW()
                    WHERE id = :sid
                """), {"sid": session_id})
                conn.commit()
        except Exception as e:
            logger.warning(f"消息记录失败: {e}")

