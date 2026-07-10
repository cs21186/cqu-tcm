"""
方剂管理 API

  GET    /api/v1/prescriptions            方剂列表
  POST   /api/v1/prescriptions            新增方剂
  PUT    /api/v1/prescriptions/{id}       更新方剂
  DELETE /api/v1/prescriptions/{id}       删除方剂
  POST   /api/v1/prescriptions/batch-delete 批量删除
  POST   /api/v1/prescriptions/{id}/herbs 添加组成药材
  DELETE /api/v1/prescriptions/herbs/{cid} 移除药材
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from db.session import get_db
from config.security import require_admin
from service.entity_service import EntityService
from service.prescription_service import PrescriptionCompositionService
from schemas.entity import (
    EntityCreate, EntityUpdate, EntityBatchDelete, EntityBrief, EntityDetail,
)
from schemas.prescription import HerbCompositionCreate
from api.response import success, fail, paginated, created, updated, deleted, not_found

router = APIRouter(prefix="/api/v1/prescriptions", tags=["方剂管理"])


def get_entity_service(db: Session = Depends(get_db)) -> EntityService:
    return EntityService(db)


def get_comp_service(db: Session = Depends(get_db)) -> PrescriptionCompositionService:
    return PrescriptionCompositionService(db)


# ── 方剂 CRUD ──

@router.get("", summary="方剂列表")
async def list_prescriptions(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    svc: EntityService = Depends(get_entity_service),
):
    items, total = svc.list_by_type("prescription", keyword, status, page, page_size)
    return paginated([EntityBrief.from_orm_obj(it).model_dump() for it in items], total, page, page_size)


@router.post("", summary="新增方剂")
async def create_prescription(data: EntityCreate, user: dict = Depends(require_admin), svc: EntityService = Depends(get_entity_service)):
    """新增方剂，如遇软删除同名记录则自动恢复"""
    data.entity_type = "prescription"
    try:
        obj = svc.create_or_restore(data.model_dump(exclude_none=True))
        return created(EntityDetail.from_orm_obj(obj).model_dump())
    except Exception as e:
        return fail(500, f"创建失败: {e}")


@router.put("/{prescription_id}", summary="更新方剂")
async def update_prescription(
    prescription_id: int, data: EntityUpdate,
    svc: EntityService = Depends(get_entity_service),
):
    if data.name and svc.check_duplicate(data.name, "prescription", prescription_id):
        return fail(409, f"方剂名称已存在: {data.name}")
    obj = svc.update(prescription_id, data.model_dump(exclude_none=True))
    if not obj: return not_found(f"方剂不存在: id={prescription_id}")
    return updated(EntityDetail.from_orm_obj(obj).model_dump())


@router.delete("/{prescription_id}", summary="删除方剂")
async def delete_prescription(prescription_id: int, user: dict = Depends(require_admin), svc: EntityService = Depends(get_entity_service)):
    if not svc.soft_delete(prescription_id):
        return not_found(f"方剂不存在: id={prescription_id}")
    return deleted(f"方剂已删除: id={prescription_id}")


@router.post("/batch-delete", summary="批量删除方剂")
async def batch_delete_prescriptions(data: EntityBatchDelete, user: dict = Depends(require_admin), svc: EntityService = Depends(get_entity_service)):
    count = svc.soft_delete_batch(data.ids)
    return success({"deleted": count, "total": len(data.ids)}, msg=f"成功删除 {count} 条")


# ── 方剂组成药材管理 ──

@router.post("/{prescription_id}/herbs", summary="添加组成药材")
async def add_herb(
    prescription_id: int, data: HerbCompositionCreate,
    comp_svc: PrescriptionCompositionService = Depends(get_comp_service),
):
    data.prescription_id = prescription_id
    try:
        obj = comp_svc.add_herb(data.model_dump(exclude_none=True))
        return created(obj.to_dict(), msg="药材已添加到方剂")
    except ValueError as e:
        return fail(409, str(e))
    except Exception as e:
        return fail(500, f"添加失败: {e}")


@router.delete("/herbs/{composition_id}", summary="移除药材")
async def remove_herb(
    composition_id: int,
    comp_svc: PrescriptionCompositionService = Depends(get_comp_service),
):
    if not comp_svc.remove_herb(composition_id):
        return not_found(f"组成记录不存在: id={composition_id}")
    return deleted("药材已从方剂中移除")


