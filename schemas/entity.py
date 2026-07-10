"""实体 (药材/方剂/症状/证候/功效/禁忌/文献) Pydantic Schema"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional

ENTITY_TYPES = {"herb", "prescription", "symptom", "syndrome", "effect", "contraindication", "literature"}
STATUS_TYPES = {"draft", "published", "deprecated"}
TYPE_LABELS = {
    "herb": "药材", "prescription": "方剂", "symptom": "症状",
    "syndrome": "证候", "effect": "功效", "contraindication": "禁忌", "literature": "文献",
}


# 请求 Schema

class EntityCreate(BaseModel):
    """创建实体"""
    entity_type: str = Field(..., description="实体类型")
    name: str = Field(..., min_length=1, max_length=128, description="实体名称")
    pinyin: Optional[str] = Field(default=None, max_length=256, description="拼音")
    latin_name: Optional[str] = Field(default=None, max_length=256, description="拉丁学名")
    alias_list: Optional[list[str]] = Field(default=None, description="别名列表")
    description: Optional[str] = Field(default=None, description="描述")
    detail_text: Optional[str] = Field(default=None, description="详细说明")
    properties: Optional[dict] = Field(default=None, description="类型特有属性")
    source: Optional[str] = Field(default=None, max_length=256, description="出处")
    status: Optional[str] = Field(default="draft", description="状态")

    @field_validator("entity_type")
    @classmethod
    def check_type(cls, v):
        if v not in ENTITY_TYPES:
            raise ValueError(f"无效实体类型: {v}，有效值: {ENTITY_TYPES}")
        return v

    @field_validator("status")
    @classmethod
    def check_status(cls, v):
        if v and v not in STATUS_TYPES:
            raise ValueError(f"无效状态: {v}")
        return v


class EntityUpdate(BaseModel):
    """更新实体（所有字段可选）"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    pinyin: Optional[str] = Field(default=None, max_length=256)
    latin_name: Optional[str] = Field(default=None, max_length=256)
    alias_list: Optional[list[str]] = Field(default=None)
    description: Optional[str] = Field(default=None)
    detail_text: Optional[str] = Field(default=None)
    properties: Optional[dict] = Field(default=None)
    source: Optional[str] = Field(default=None, max_length=256)
    status: Optional[str] = Field(default=None)

    @field_validator("status")
    @classmethod
    def check_status(cls, v):
        if v and v not in STATUS_TYPES:
            raise ValueError(f"无效状态: {v}")
        return v


class EntityQuery(BaseModel):
    """实体列表查询参数"""
    entity_type: Optional[str] = Field(default=None, description="类型过滤")
    keyword: Optional[str] = Field(default=None, description="关键词搜索(名称/拼音)")
    status: Optional[str] = Field(default=None, description="状态过滤")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class EntityBatchDelete(BaseModel):
    """批量删除"""
    ids: list[int] = Field(..., min_length=1, max_length=500, description="实体ID列表")


# 响应 Schema

class EntityBrief(BaseModel):
    """实体简要信息"""
    id: int
    entity_type: str
    name: str
    pinyin: Optional[str] = None
    description: Optional[str] = None
    properties: Optional[dict] = None
    source: Optional[str] = None
    status: str
    type_label: str = ""

    @classmethod
    def from_orm_obj(cls, entity) -> "EntityBrief":
        return cls(
            id=entity.id,
            entity_type=entity.entity_type,
            name=entity.name,
            pinyin=entity.pinyin,
            description=(entity.description or "")[:120],
            properties=entity.properties,
            source=entity.source,
            status=entity.status,
            type_label=TYPE_LABELS.get(entity.entity_type, entity.entity_type),
        )


class EntityDetail(BaseModel):
    """实体详情"""
    id: int
    entity_type: str
    name: str
    pinyin: Optional[str] = None
    latin_name: Optional[str] = None
    alias_list: Optional[list] = None
    description: Optional[str] = None
    detail_text: Optional[str] = None
    properties: Optional[dict] = None
    source: Optional[str] = None
    status: str
    sort_order: int = 0
    type_label: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_orm_obj(cls, entity) -> "EntityDetail":
        return cls(
            id=entity.id,
            entity_type=entity.entity_type,
            name=entity.name,
            pinyin=entity.pinyin,
            latin_name=entity.latin_name,
            alias_list=entity.alias_list,
            description=entity.description,
            detail_text=entity.detail_text,
            properties=entity.properties,
            source=entity.source,
            status=entity.status,
            sort_order=getattr(entity, "sort_order", 0),
            type_label=TYPE_LABELS.get(entity.entity_type, entity.entity_type),
            created_at=str(entity.created_at) if entity.created_at else None,
            updated_at=str(entity.updated_at) if entity.updated_at else None,
        )


class EntityTypeInfo(BaseModel):
    """实体类型信息"""
    value: str
    label: str
    count: int = 0


class EntityStats(BaseModel):
    """实体统计"""
    total: int
    by_type: dict[str, int]
    types: list[EntityTypeInfo] = []
