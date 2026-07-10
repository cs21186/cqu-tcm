"""
对话日志 / 操作日志 业务逻辑层
"""

import logging
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from service.base import BaseService
from db.models.chat_log_model import ChatSession, ChatMessage, OperationLog, ImportLog

logger = logging.getLogger(__name__)


class ChatSessionService(BaseService):
    """对话会话 Service"""

    model = ChatSession
    search_fields = ["session_title"]

    def __init__(self, db: Session):
        super().__init__(db, ChatSession)

    def get_session_with_messages(self, session_id: int, page: int = 1, page_size: int = 50) -> dict:
        """获取会话 + 消息列表"""
        session = self.get_by_id(session_id)
        if not session:
            return None

        messages_q = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id,
            ChatMessage.is_deleted == False,
        ).order_by(ChatMessage.created_at)

        total = messages_q.count()
        offset = (page - 1) * page_size
        messages = messages_q.offset(offset).limit(page_size).all()

        return {
            "session": session.to_dict(),
            "messages": [m.to_dict() for m in messages],
            "total_messages": total,
        }

    def batch_delete_sessions(self, session_ids: list[int]) -> int:
        """批量删除会话"""
        return self.soft_delete_batch(session_ids)

    def get_stats_by_type(self) -> dict:
        """按会话类型统计"""
        rows = self.db.query(
            ChatSession.session_type, func.count(ChatSession.id)
        ).filter(
            ChatSession.is_deleted == False
        ).group_by(ChatSession.session_type).all()

        return {r[0]: r[1] for r in rows}


class ChatMessageService(BaseService):
    """对话消息 Service"""

    model = ChatMessage

    def __init__(self, db: Session):
        super().__init__(db, ChatMessage)

    def get_session_messages(self, session_id: int, role: str = None,
                             page: int = 1, page_size: int = 50) -> tuple:
        """获取会话的消息列表"""
        filters = {"session_id": session_id}
        if role:
            filters["role"] = role
        return self.paginate(
            page=page, page_size=page_size,
            filters=filters,
            order_by="created_at",
        )

class OperationLogService(BaseService):
    """操作日志 Service（仅查询，不提供增删改）"""

    model = OperationLog
    search_fields = ["username", "target_name"]
    allow_write = False

    def __init__(self, db: Session):
        super().__init__(db, OperationLog)

    def list_logs(
        self,
        user_id: int = None,
        operation: str = None,
        target_type: str = None,
        status: str = None,
        keyword: str = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple:
        """多条件查询日志"""
        filters = {}
        if user_id:      filters["user_id"] = user_id
        if operation:    filters["operation"] = operation
        if target_type:  filters["target_type"] = target_type
        if status:       filters["status"] = status

        return self.paginate(
            page=page, page_size=page_size,
            filters=filters, keyword=keyword,
            order_by="created_at", order_desc=True,
        )

    def create(self, data: dict):
        """禁止通过 Service 创建"""
        raise NotImplementedError("操作日志只能通过系统自动记录")


class ImportLogService(BaseService):
    """导入日志 Service（仅查询）"""

    model = ImportLog

    def __init__(self, db: Session):
        super().__init__(db, ImportLog)

    def get_import_history(self, page: int = 1, page_size: int = 20) -> tuple:
        return self.paginate(
            page=page, page_size=page_size,
            order_by="created_at", order_desc=True,
        )
