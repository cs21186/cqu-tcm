"""
实体 (药材/方剂/症状/证候等) 业务逻辑层
"""

import logging
from typing import Optional
from sqlalchemy.orm import Session

from service.base import BaseService
from db.models.entity_model import Entity
from schemas.entity import ENTITY_TYPES

logger = logging.getLogger(__name__)


class EntityService(BaseService):
    """实体 Service"""

    model = Entity
    search_fields = ["name", "pinyin"]

    def __init__(self, db: Session):
        super().__init__(db, Entity)

    # ── 业务方法 ──

    def list_by_type(
        self,
        entity_type: str,
        keyword: str = None,
        status: str = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Entity], int]:
        """按类型分页查询"""
        filters = {"entity_type": entity_type}
        if status:
            filters["status"] = status
        return self.paginate(
            page=page, page_size=page_size,
            filters=filters, keyword=keyword,
            order_by="sort_order",
        )

    def check_duplicate(self, name: str, entity_type: str, exclude_id: int = None) -> bool:
        """检查名称是否重复（仅检查未删除的记录）"""
        q = self.db.query(Entity).filter(
            Entity.name == name,
            Entity.entity_type == entity_type,
            Entity.is_deleted == False,
        )
        if exclude_id:
            q = q.filter(Entity.id != exclude_id)
        return q.count() > 0

    def find_deleted_duplicate(self, name: str, entity_type: str) -> Optional[Entity]:
        """查找同名的软删除记录（用于恢复）"""
        return self.db.query(Entity).filter(
            Entity.name == name,
            Entity.entity_type == entity_type,
            Entity.is_deleted == True,
        ).first()

    def create_or_restore(self, data: dict) -> Entity:
        """创建实体，如果同名软删除记录存在则恢复并更新"""
        name = data.get("name", "").strip()
        etype = data.get("entity_type", "").strip()

        # 如果未删除的同名记录存在 → 报错
        if self.check_duplicate(name, etype):
            raise ValueError(f"实体已存在: {name}")

        # 如果软删除的同名记录存在 → 恢复并更新
        deleted = self.find_deleted_duplicate(name, etype)
        if deleted:
            deleted.is_deleted = False
            for k, v in data.items():
                if v is not None and hasattr(deleted, k):
                    setattr(deleted, k, v)
            self.db.flush()
            self.db.refresh(deleted)
            return deleted

        # 新建
        return self.create(data)

    def export_entities(self, entity_type: str = None, limit: int = 1000) -> list[dict]:
        """导出实体数据"""
        filters = {}
        if entity_type:
            filters["entity_type"] = entity_type
        items, _ = self.paginate(page=1, page_size=limit, filters=filters)
        return [item.to_dict() for item in items]

    def batch_import(self, records: list[dict]) -> dict:
        """批量导入实体（含去重校验）"""
        result = {"total": len(records), "success": 0, "fail": 0, "skip": 0, "details": []}

        for i, rec in enumerate(records):
            name = rec.get("name", "").strip()
            etype = rec.get("entity_type", "").strip()

            if not name or not etype:
                result["fail"] += 1
                result["details"].append({"row": i + 1, "error": "name 或 entity_type 为空"})
                continue

            if etype not in ENTITY_TYPES:
                result["fail"] += 1
                result["details"].append({"row": i + 1, "error": f"无效类型: {etype}"})
                continue

            if self.check_duplicate(name, etype):
                result["skip"] += 1
                result["details"].append({"row": i + 1, "status": "skip", "name": name, "reason": "已存在"})
                continue

            try:
                obj = self.create(rec)
                result["success"] += 1
                result["details"].append({
                    "row": i + 1, "status": "success",
                    "id": obj.id, "name": obj.name,
                })
            except Exception as e:
                result["fail"] += 1
                result["details"].append({"row": i + 1, "error": str(e)})

        return result
