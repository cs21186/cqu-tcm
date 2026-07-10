"""
实体 ORM 模型 — 统一实体主表（7 类基础资源）
"""

from sqlalchemy import (
    Column, BigInteger, String, Text, JSON, Boolean, Integer, DateTime, func
)
from db.base import Base


class Entity(Base):
    """统一实体表（药材/方剂/症状/证候/功效/禁忌/文献）"""

    __tablename__ = "entities"
    __table_args__ = (
        {"comment": "统一实体主表"}
    )

    entity_type   = Column(String(32),     nullable=False, index=True, comment="实体类型")
    name          = Column(String(128),    nullable=False, index=True, comment="实体名称")
    pinyin        = Column(String(256),    nullable=True,  comment="汉语拼音")
    latin_name    = Column(String(256),    nullable=True,  comment="拉丁学名")
    alias_list    = Column(JSON,           nullable=True,  comment="别名列表")
    description   = Column(Text,           nullable=True,  comment="简要描述")
    detail_text   = Column(Text,           nullable=True,  comment="详细说明")
    properties    = Column(JSON,           nullable=True,  comment="类型特有属性")
    source        = Column(String(256),    nullable=True,  comment="数据来源")
    status        = Column(String(16),     nullable=False, default="draft", comment="状态")
    sort_order    = Column(Integer,        nullable=False, default=0, comment="排序")
    is_deleted    = Column(Boolean,        nullable=False, default=False, index=True, comment="逻辑删除")
    created_by    = Column(BigInteger,     nullable=True,  comment="创建人ID")
