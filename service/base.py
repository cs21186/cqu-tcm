"""
通用 CRUD Service 基类

提供：
- 按 ID 查/增/改/删
- 分页查询 + 关键词模糊搜索
- 批量软删除
"""

import logging
from typing import Optional, Type
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from db.base import Base

logger = logging.getLogger(__name__)


class BaseService:
    """
    通用 CRUD Service

    用法：
        class EntityService(BaseService):
            def __init__(self, db: Session):
                super().__init__(db, Entity)
    """

    model: Type[Base] = None
    search_fields: list[str] = ["name"]  # 模糊搜索字段

    def __init__(self, db: Session, model_class: Type[Base] = None):
        self.db = db
        if model_class:
            self.model = model_class

    # ── 查询 ──

    def get_by_id(self, entity_id: int) -> Optional[Base]:
        """按 ID 查询（排除已删除）"""
        return self.db.query(self.model).filter(
            self.model.id == entity_id,
            self.model.is_deleted == False,
        ).first()

    def get_by_ids(self, ids: list[int]) -> list[Base]:
        """批量按 ID 查询"""
        if not ids:
            return []
        return self.db.query(self.model).filter(
            self.model.id.in_(ids),
            self.model.is_deleted == False,
        ).all()

    def paginate(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: dict = None,
        keyword: str = None,
        order_by: str = "id",
        order_desc: bool = False,
    ) -> tuple[list[Base], int]:
        """
        分页查询。

        Args:
            page: 页码
            page_size: 每页数量
            filters: 等值过滤 {field: value}
            keyword: 关键词（模糊搜索 search_fields）
            order_by: 排序字段
            order_desc: 是否降序

        Returns:
            (列表, 总数)
        """
        q = self.db.query(self.model).filter(self.model.is_deleted == False)

        # 等值过滤
        if filters:
            for k, v in filters.items():
                if hasattr(self.model, k) and v is not None and v != "":
                    q = q.filter(getattr(self.model, k) == v)

        # 关键词模糊搜索
        if keyword and self.search_fields:
            conditions = []
            for field in self.search_fields:
                if hasattr(self.model, field):
                    conditions.append(getattr(self.model, field).like(f"%{keyword}%"))
            if conditions:
                q = q.filter(or_(*conditions))

        # 总数
        total = q.count()

        # 排序
        order_col = getattr(self.model, order_by, self.model.id)
        if order_desc:
            q = q.order_by(order_col.desc())
        else:
            q = q.order_by(order_col.asc())

        # 分页
        offset = (page - 1) * page_size
        items = q.offset(offset).limit(page_size).all()

        return items, total

    def count(self, filters: dict = None) -> int:
        """计数"""
        q = self.db.query(func.count(self.model.id)).filter(self.model.is_deleted == False)
        if filters:
            for k, v in filters.items():
                if hasattr(self.model, k) and v is not None:
                    q = q.filter(getattr(self.model, k) == v)
        return q.scalar()

    # ── 增删改 ──

    def create(self, data: dict) -> Base:
        """创建"""
        obj = self.model(**data)
        self.db.add(obj)
        self.db.flush()  # 获取 ID
        self.db.refresh(obj)
        return obj

    def update(self, entity_id: int, data: dict) -> Optional[Base]:
        """更新（仅更新提供的字段）"""
        obj = self.get_by_id(entity_id)
        if not obj:
            return None
        for k, v in data.items():
            if v is not None and hasattr(obj, k):
                setattr(obj, k, v)
        self.db.flush()
        self.db.refresh(obj)
        return obj

    def soft_delete(self, entity_id: int) -> bool:
        """软删除单个"""
        obj = self.get_by_id(entity_id)
        if not obj:
            return False
        obj.is_deleted = True
        self.db.flush()
        return True

    def soft_delete_batch(self, ids: list[int]) -> int:
        """批量软删除，返回成功数量"""
        count = 0
        for eid in ids:
            if self.soft_delete(eid):
                count += 1
        return count

    def exists(self, entity_id: int) -> bool:
        """检查是否存在"""
        return self.db.query(self.model).filter(
            self.model.id == entity_id,
            self.model.is_deleted == False,
        ).count() > 0
