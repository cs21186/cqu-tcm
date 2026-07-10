"""对话日志 ORM 模型"""
from sqlalchemy import Column, BigInteger, String, Integer, Boolean, JSON, Text, DateTime
from db.base import Base


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    __table_args__ = {"comment": "对话会话"}

    user_id         = Column(BigInteger,  nullable=True,                comment="用户ID")
    session_title   = Column(String(256), nullable=True,                comment="会话标题")
    session_type    = Column(String(32),  nullable=False, default="qa", comment="会话类型")
    message_count   = Column(Integer,     nullable=False, default=0,    comment="消息总数")
    total_tokens    = Column(BigInteger,  nullable=False, default=0,    comment="Token总数")
    model_name      = Column(String(64),  nullable=True,                comment="LLM模型名称")
    status          = Column(String(16),  nullable=False, default="active", comment="状态")
    context_snapshot = Column(JSON,       nullable=True,                comment="上下文快照")
    is_deleted      = Column(Boolean,     nullable=False, default=False, comment="逻辑删除")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = {"comment": "对话消息明细"}

    session_id      = Column(BigInteger,  nullable=False, index=True, comment="会话ID")
    role            = Column(String(16),  nullable=False,             comment="消息角色")
    content         = Column(Text,        nullable=False,             comment="消息内容")
    content_type    = Column(String(16),  nullable=False, default="text", comment="内容类型")
    tool_calls      = Column(JSON,        nullable=True,              comment="工具调用记录")
    citations       = Column(JSON,        nullable=True,              comment="引用来源")
    followup_hints  = Column(JSON,        nullable=True,              comment="追问建议")
    tokens_used     = Column(Integer,     nullable=True,              comment="消耗Token数")
    latency_ms      = Column(Integer,     nullable=True,              comment="响应延迟(ms)")
    feedback        = Column(String(16),  nullable=True,              comment="用户反馈")
    is_deleted      = Column(Boolean,     nullable=False, default=False, comment="逻辑删除")


class OperationLog(Base):
    __tablename__ = "operation_logs"
    __table_args__ = {"comment": "操作审计日志"}

    user_id       = Column(BigInteger,  nullable=True,                comment="操作用户ID")
    username      = Column(String(64),  nullable=True,                comment="用户名快照")
    operation     = Column(String(64),  nullable=False,               comment="操作类型")
    target_type   = Column(String(64),  nullable=True,                comment="操作目标类型")
    target_id     = Column(BigInteger,  nullable=True,                comment="操作目标ID")
    target_name   = Column(String(256), nullable=True,                comment="操作目标名称")
    detail        = Column(JSON,        nullable=True,                comment="操作详情")
    ip_address    = Column(String(64),  nullable=True,                comment="操作IP")
    user_agent    = Column(String(512), nullable=True,                comment="浏览器UA")
    duration_ms   = Column(Integer,     nullable=True,                comment="操作耗时(ms)")
    status        = Column(String(16),  nullable=False, default="success", comment="操作结果")
    error_message = Column(Text,        nullable=True,                comment="错误信息")


class ImportLog(Base):
    __tablename__ = "import_logs"
    __table_args__ = {"comment": "批量导入日志"}

    import_type   = Column(String(32),   nullable=False,               comment="导入类型")
    file_name     = Column(String(256),  nullable=False,               comment="文件名")
    file_size     = Column(BigInteger,   nullable=True,                comment="文件大小")
    total_rows    = Column(Integer,      nullable=False, default=0,    comment="总行数")
    success_count = Column(Integer,      nullable=False, default=0,    comment="成功数")
    fail_count    = Column(Integer,      nullable=False, default=0,    comment="失败数")
    skip_count    = Column(Integer,      nullable=False, default=0,    comment="跳过数")
    error_details = Column(JSON,         nullable=True,                comment="错误详情")
    status        = Column(String(16),   nullable=False, default="processing", comment="状态")
    started_at    = Column(DateTime,     nullable=True,                comment="开始时间")
    finished_at   = Column(DateTime,     nullable=True,                comment="完成时间")
    is_deleted    = Column(Boolean,      nullable=False, default=False, comment="逻辑删除")
    created_by    = Column(BigInteger,   nullable=True,                comment="导入人ID")
