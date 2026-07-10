"""
Agent 模块 — Pydantic 请求/响应 Schema
"""

from pydantic import BaseModel, Field
from typing import Optional


class ToolTestRequest(BaseModel):
    """工具测试请求"""
    tool_name: str = Field(..., description="工具名称")
    arguments: dict = Field(default_factory=dict, description="工具参数")
    session_id: Optional[str] = Field(default=None)
