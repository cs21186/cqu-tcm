"""RAG 模块 — Pydantic Schema"""

from pydantic import BaseModel, Field


class EntityLinkRequest(BaseModel):
    """实体链接请求"""
    text: str = Field(..., min_length=1, max_length=5000)
