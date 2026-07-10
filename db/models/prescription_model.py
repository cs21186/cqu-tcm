"""
方剂-药材组成与实体关系 ORM 模型
"""

from sqlalchemy import (
    Column, BigInteger, String, Float, Boolean, Integer, JSON, Text
)
from db.base import Base


class PrescriptionComposition(Base):
    """方剂-药材组成明细表"""

    __tablename__ = "prescription_compositions"
    __table_args__ = {"comment": "方剂-药材组成明细"}

    prescription_id = Column(BigInteger,    nullable=False, index=True, comment="方剂实体ID")
    herb_id         = Column(BigInteger,    nullable=False, index=True, comment="药材实体ID")
    dosage          = Column(Float,         nullable=False, comment="用量数值")
    dosage_unit     = Column(String(16),    nullable=False, default="g", comment="用量单位")
    role            = Column(String(16),    nullable=False, default="佐", comment="配伍角色(君/臣/佐/使)")
    preparation     = Column(String(128),   nullable=True,  comment="炮制要求")
    is_optional     = Column(Boolean,       nullable=False, default=False, comment="是否可加减")
    alternative_herbs = Column(JSON,        nullable=True,  comment="替代药材选项")
    sort_order      = Column(Integer,       nullable=False, default=0, comment="排列序号")
    notes           = Column(String(512),   nullable=True,  comment="备注")
    is_deleted      = Column(Boolean,       nullable=False, default=False, comment="逻辑删除")


class EntityRelation(Base):
    """实体关系快照表（MySQL 冗余，Neo4j 为主存储）"""

    __tablename__ = "entity_relations"
    __table_args__ = {"comment": "实体关系快照"}

    source_entity_id      = Column(BigInteger,     nullable=False, index=True, comment="源实体ID")
    target_entity_id      = Column(BigInteger,     nullable=False, index=True, comment="目标实体ID")
    relation_type         = Column(String(64),     nullable=False, index=True, comment="关系类型")
    relation_label        = Column(String(128),    nullable=True,  comment="关系中文标签")
    weight                = Column(Float,          nullable=False, default=1.0, comment="权重")
    evidence_level        = Column(String(32),     nullable=True,  comment="证据等级")
    source_literature_id  = Column(BigInteger,     nullable=True,  comment="出处文献ID")
    relation_attrs        = Column(JSON,           nullable=True,  comment="关系附加属性")
    is_deleted            = Column(Boolean,        nullable=False, default=False, comment="逻辑删除")
    created_by            = Column(BigInteger,     nullable=True,  comment="创建人ID")
