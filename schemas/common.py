"""公共 Pydantic Schema"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any
from datetime import datetime


class PaginationParams(BaseModel):
    """分页参数"""
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")


class PaginatedData(BaseModel):
    """分页数据"""
    items: list = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    pages: int = 0


class ResponseModel(BaseModel):
    """统一响应格式"""
    code: int = 200
    msg: str = "success"
    data: Any = None
