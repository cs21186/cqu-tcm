"""方剂组成 Pydantic Schema"""

from pydantic import BaseModel, Field


class HerbCompositionCreate(BaseModel):
    """添加方剂-药材组成"""
    prescription_id: int = Field(..., description="方剂实体ID")
    herb_id: int = Field(..., description="药材实体ID")
    dosage: float = Field(..., gt=0, description="用量")
    dosage_unit: str = Field(default="g")
    role: str = Field(default="佐")
    preparation: str | None = Field(default=None)
    is_optional: bool = Field(default=False)
    sort_order: int = Field(default=0)
    notes: str | None = Field(default=None)
