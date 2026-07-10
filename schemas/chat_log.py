"""对话日志 Pydantic Schema"""

from pydantic import BaseModel, Field
from typing import Any, Optional


class ChatSessionQuery(BaseModel):
    """对话会话查询"""
    session_type: Optional[str] = Field(default=None)
    user_id: Optional[int] = Field(default=None)
    keyword: Optional[str] = Field(default=None)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class ChatSessionItem(BaseModel):
    """会话列表项"""
    id: int
    session_title: Optional[str] = None
    session_type: str = "qa"
    message_count: int = 0
    total_tokens: int = 0
    model_name: Optional[str] = None
    status: str = "active"
    user_id: Optional[int] = None
    username: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_orm_obj(cls, s) -> "ChatSessionItem":
        return cls(
            id=s.id,
            session_title=s.session_title,
            session_type=s.session_type,
            message_count=s.message_count,
            total_tokens=s.total_tokens,
            model_name=s.model_name,
            status=s.status,
            user_id=getattr(s, 'user_id', None),
            username=getattr(s, 'username', None),
            created_at=str(s.created_at) if s.created_at else None,
            updated_at=str(s.updated_at) if s.updated_at else None,
        )


class ChatMessageItem(BaseModel):
    """对话消息项"""
    id: int
    session_id: int
    role: str
    content: str
    content_type: str = "text"
    tool_calls: Optional[Any] = None
    citations: Optional[Any] = None
    followup_hints: Optional[Any] = None
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None
    feedback: Optional[str] = None
    created_at: Optional[str] = None

    @classmethod
    def from_orm_obj(cls, m) -> "ChatMessageItem":
        return cls(
            id=m.id,
            session_id=m.session_id,
            role=m.role,
            content=m.content,
            content_type=m.content_type,
            tool_calls=m.tool_calls,
            citations=m.citations,
            followup_hints=m.followup_hints,
            tokens_used=m.tokens_used,
            latency_ms=m.latency_ms,
            feedback=m.feedback,
            created_at=str(m.created_at) if m.created_at else None,
        )


class ChatSessionDetail(BaseModel):
    """会话详情（含消息列表）"""
    session: ChatSessionItem
    messages: list[ChatMessageItem] = Field(default_factory=list)
    total_messages: int = 0


class OperationLogItem(BaseModel):
    """操作日志项"""
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    operation: str = ""
    target_type: Optional[str] = None
    target_name: Optional[str] = None
    ip_address: Optional[str] = None
    duration_ms: Optional[int] = None
    status: str = "success"
    created_at: Optional[str] = None

    @classmethod
    def from_orm_obj(cls, log) -> "OperationLogItem":
        return cls(
            id=log.id,
            user_id=log.user_id,
            username=log.username,
            operation=log.operation,
            target_type=log.target_type,
            target_name=log.target_name,
            ip_address=log.ip_address,
            duration_ms=log.duration_ms,
            status=log.status,
            created_at=str(log.created_at) if log.created_at else None,
        )


class DeleteSession(BaseModel):
    """删除会话"""
    session_ids: list[int] = Field(..., min_length=1, max_length=100, description="会话ID列表")
