"""文献/文档 ORM 模型"""
from sqlalchemy import Column, BigInteger, String, Integer, Boolean, JSON, Text
from db.base import Base


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = {"comment": "文献资料元数据"}

    title        = Column(String(256),  nullable=False,               comment="文档标题")
    doc_type     = Column(String(32),   nullable=False,               comment="文档类型")
    author       = Column(String(128),  nullable=True,                comment="作者")
    publisher    = Column(String(128),  nullable=True,                comment="出版社")
    publish_year = Column(Integer,      nullable=True,                comment="出版年份")
    isbn         = Column(String(32),   nullable=True,                comment="ISBN")
    file_path    = Column(String(512),  nullable=True,                comment="文件路径")
    file_type    = Column(String(16),   nullable=True,                comment="文件格式")
    file_size    = Column(BigInteger,   nullable=True,                comment="文件大小")
    total_chunks = Column(Integer,      nullable=False, default=0,    comment="总切片数")
    cover_url    = Column(String(512),  nullable=True,                comment="封面URL")
    tags         = Column(JSON,         nullable=True,                comment="标签")
    status       = Column(String(16),   nullable=False, default="draft", comment="状态")
    is_deleted   = Column(Boolean,      nullable=False, default=False, comment="逻辑删除")
    created_by   = Column(BigInteger,   nullable=True,                comment="上传人ID")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = {"comment": "文档切片"}

    document_id    = Column(BigInteger,  nullable=False, index=True, comment="文档ID")
    chunk_index    = Column(Integer,     nullable=False,             comment="切片序号")
    chunk_text     = Column(Text,        nullable=False,             comment="切片文本")
    char_count     = Column(Integer,     nullable=False, default=0,  comment="字符数")
    entity_ids     = Column(JSON,        nullable=True,              comment="关联实体ID列表")
    milvus_id      = Column(BigInteger,  nullable=True,              comment="Milvus向量记录ID")
    embedding_model = Column(String(64), nullable=True,              comment="Embedding模型")
    page_start     = Column(Integer,     nullable=True,              comment="起始页码")
    page_end       = Column(Integer,     nullable=True,              comment="结束页码")
    chapter        = Column(String(256), nullable=True,              comment="所属章节")
    is_deleted     = Column(Boolean,     nullable=False, default=False, comment="逻辑删除")
