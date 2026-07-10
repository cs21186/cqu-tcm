"""用户 ORM 模型"""
from sqlalchemy import Column, BigInteger, String, Boolean, DateTime
from db.base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"comment": "系统用户"}

    username      = Column(String(64),  nullable=False, unique=True, comment="用户名")
    password_hash = Column(String(256), nullable=False, comment="密码哈希")
    email         = Column(String(128), nullable=True, unique=True, comment="邮箱")
    phone         = Column(String(20),  nullable=True, comment="手机号")
    real_name     = Column(String(64),  nullable=True, comment="真实姓名")
    avatar_url    = Column(String(512), nullable=True, comment="头像URL")
    role          = Column(String(32),  nullable=False, default="student", comment="角色")
    department    = Column(String(128), nullable=True, comment="院系/科室")
    status        = Column(String(16),  nullable=False, default="active", comment="状态")
    last_login_at = Column(DateTime,    nullable=True, comment="最后登录时间")
    last_login_ip = Column(String(64),  nullable=True, comment="最后登录IP")
    is_deleted    = Column(Boolean,     nullable=False, default=False, comment="逻辑删除")
