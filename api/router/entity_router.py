"""
通用实体路由 — 覆盖 symptom / syndrome / effect / contraindication / literature

前端 entityApi 调用 GET /api/v1/symptoms/{id} 等路径，
此路由统一处理所有实体类型的 CRUD。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from db.session import get_db
from config.security import require_admin
from service.entity_service import EntityService
from schemas.entity import EntityCreate, EntityUpdate, EntityBatchDelete, EntityBrief, EntityDetail
from api.response import success, fail, paginated, created, updated, deleted, not_found

router = APIRouter(prefix="/api/v1", tags=["通用实体"])


def get_service(db: Session = Depends(get_db)) -> EntityService:
    return EntityService(db)


# 动态路径：/{entity_type}s 和 /{entity_type}s/{id}
# FastAPI 路由参数化不支持前缀变量，用多个 router 覆盖每种类型

ENTITY_ROUTES = ["symptoms", "syndromes", "effects", "contraindications", "literatures"]


def _type_from_path(path: str) -> str:
    """从路径提取 entity_type: 'symptoms' -> 'symptom', 'literatures' -> 'literature'"""
    singular = {"symptoms": "symptom", "syndromes": "syndrome", "effects": "effect",
                "contraindications": "contraindication", "literatures": "literature"}
    return singular.get(path, path)


# 为每种类型注册路由
for prefix in ENTITY_ROUTES:
    etype = _type_from_path(prefix)

    @router.get(f"/{prefix}", summary=f"{etype}列表")
    async def list_entities(
        keyword: Optional[str] = Query(None),
        status: Optional[str] = Query(None),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        service: EntityService = Depends(get_service),
        _etype=etype,
    ):
        items, total = service.list_by_type(_etype, keyword, status, page, page_size)
        return paginated([EntityBrief.from_orm_obj(it).model_dump() for it in items], total, page, page_size)

    @router.get(f"/{prefix}/{{entity_id}}", summary=f"{etype}详情")
    async def get_entity(
        entity_id: int,
        service: EntityService = Depends(get_service),
        _etype=etype,
    ):
        entity = service.get_by_id(entity_id)
        if not entity or entity.entity_type != _etype:
            return not_found(f"{_etype}不存在: id={entity_id}")
        return success(EntityDetail.from_orm_obj(entity).model_dump())

    @router.post(f"/{prefix}", summary=f"新增{etype}")
    async def create_entity(
        data: EntityCreate,
        service: EntityService = Depends(get_service),
        _etype=etype,
    ):
        data.entity_type = _etype
        try:
            obj = service.create_or_restore(data.model_dump(exclude_none=True))
            return created(EntityDetail.from_orm_obj(obj).model_dump())
        except ValueError as e:
            return fail(409, str(e))

    @router.put(f"/{prefix}/{{entity_id}}", summary=f"更新{etype}")
    async def update_entity(
        entity_id: int,
        data: EntityUpdate,
        service: EntityService = Depends(get_service),
        _etype=etype,
    ):
        if data.name and service.check_duplicate(data.name, _etype, exclude_id=entity_id):
            return fail(409, f"{_etype}名称已存在: {data.name}")
        obj = service.update(entity_id, data.model_dump(exclude_none=True))
        if not obj:
            return not_found(f"{_etype}不存在: id={entity_id}")
        return updated(EntityDetail.from_orm_obj(obj).model_dump())

    @router.delete(f"/{prefix}/{{entity_id}}", summary=f"删除{etype}")
    async def delete_entity(
        entity_id: int,
        service: EntityService = Depends(get_service),
    ):
        if not service.soft_delete(entity_id):
            return not_found(f"实体不存在: id={entity_id}")
        return deleted("已删除")

    @router.post(f"/{prefix}/batch-delete", summary=f"批量删除{etype}")
    async def batch_delete(
        data: EntityBatchDelete,
        service: EntityService = Depends(get_service),
    ):
        count = service.soft_delete_batch(data.ids)
        return success({"deleted": count}, msg=f"成功删除 {count} 条")
