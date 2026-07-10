"""教学病例 ORM 模型"""
from sqlalchemy import Column, BigInteger, String, Boolean, Integer, JSON, Text
from db.base import Base


class MedicalCase(Base):
    __tablename__ = "medical_cases"
    __table_args__ = {"comment": "教学病例"}

    title               = Column(String(256),  nullable=False,              comment="病例标题")
    chief_complaint     = Column(Text,         nullable=True,               comment="主诉")
    present_illness     = Column(Text,         nullable=True,               comment="现病史")
    past_history        = Column(Text,         nullable=True,               comment="既往史")
    physical_exam       = Column(Text,         nullable=True,               comment="体格检查")
    tongue_pulse        = Column(String(512),  nullable=True,               comment="舌脉象")
    auxiliary_exam      = Column(Text,         nullable=True,               comment="辅助检查")
    syndrome_diagnosis  = Column(String(256),  nullable=True,               comment="证候诊断")
    disease_diagnosis   = Column(String(256),  nullable=True,               comment="疾病诊断")
    treatment_principle = Column(String(512),  nullable=True,               comment="治则治法")
    prescription_id     = Column(BigInteger,   nullable=True,               comment="选用方剂ID")
    prescription_custom = Column(Text,         nullable=True,               comment="自拟方剂")
    herbs_detail        = Column(JSON,         nullable=True,               comment="用药明细")
    follow_up           = Column(Text,         nullable=True,               comment="复诊记录")
    case_discussion     = Column(Text,         nullable=True,               comment="按语/讨论")
    tags                = Column(JSON,         nullable=True,               comment="标签")
    difficulty          = Column(String(16),   nullable=True, default="medium", comment="难度")
    is_published        = Column(Boolean,      nullable=False, default=False, comment="是否发布")
    view_count          = Column(Integer,      nullable=False, default=0,    comment="浏览次数")
    is_deleted          = Column(Boolean,      nullable=False, default=False, comment="逻辑删除")
    created_by          = Column(BigInteger,   nullable=True,               comment="创建人ID")
