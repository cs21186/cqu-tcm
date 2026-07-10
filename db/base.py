"""
SQLAlchemy ORM 基类

所有数据模型继承自 Base，统一提供：
- id 主键（自增 BIGINT）
- created_at / updated_at 审计字段
- is_deleted 逻辑删除标记
- to_dict() 序列化方法
"""

import json
from datetime import datetime
from sqlalchemy import Column, BigInteger, DateTime, Boolean, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """ORM 基类"""

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间"
    )

    def to_dict(self, exclude: set = None) -> dict:
        """
        将 ORM 对象转为字典。

        Args:
            exclude: 排除的字段集合，如 {"is_deleted", "updated_at"}

        Returns:
            dict
        """
        exclude = exclude or set()
        result = {}
        for col in self.__table__.columns:
            if col.name in exclude:
                continue
            value = getattr(self, col.name)

            # 时间字段转字符串
            if isinstance(value, datetime):
                value = value.strftime("%Y-%m-%d %H:%M:%S")

            # JSON 字段转 Python 对象
            elif col.name in ("properties", "alias_list", "tags", "error_details",
                              "relation_attrs", "entity_ids", "metadata", "context_snapshot",
                              "tool_calls", "citations", "followup_hints", "herbs_detail"):
                if isinstance(value, str):
                    try:
                        value = json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        pass

            result[col.name] = value
        return result
