"""
药材管理 API — 完整 CRUD + 批量操作

接口：
  GET    /api/v1/herbs               药材列表（分页+搜索）
  GET    /api/v1/herbs/stats         药材统计
  GET    /api/v1/herbs/{id}          药材详情
  POST   /api/v1/herbs               新增药材
  PUT    /api/v1/herbs/{id}          更新药材
  DELETE /api/v1/herbs/{id}          删除药材
  POST   /api/v1/herbs/batch-delete  批量删除
  POST   /api/v1/herbs/batch-import  批量导入
  GET    /api/v1/herbs/export        导出数据
"""

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from db.session import get_db
from config.security import require_admin
from service.entity_service import EntityService
from schemas.entity import (
    EntityCreate, EntityUpdate, EntityQuery, EntityBatchDelete,
    EntityBrief, EntityDetail, EntityStats,
)
from api.response import success, fail, paginated, created, updated, deleted, not_found, bad_request

router = APIRouter(prefix="/api/v1/herbs", tags=["药材管理"])


def get_service(db: Session = Depends(get_db)) -> EntityService:
    return EntityService(db)


@router.get("", summary="药材列表")
async def list_herbs(
    keyword: Optional[str] = Query(None, description="名称/拼音搜索"),
    status: Optional[str] = Query(None, description="状态: draft/published/deprecated"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: EntityService = Depends(get_service),
):
    """分页查询药材列表，支持关键词模糊搜索"""
    items, total = service.list_by_type(
        entity_type="herb", keyword=keyword, status=status,
        page=page, page_size=page_size,
    )
    data = [EntityBrief.from_orm_obj(it).model_dump() for it in items]
    return paginated(data, total, page, page_size)


@router.get("/stats", summary="药材统计")
async def get_herb_stats(service: EntityService = Depends(get_service)):
    """获取药材的性味归经等统计信息"""
    # 总数量
    total = service.count({"entity_type": "herb"})
    # 按状态统计
    items, _ = service.paginate(page=1, page_size=100000, filters={"entity_type": "herb"})
    nature_count = {}
    taste_count = {}
    for item in items:
        props = item.properties or {}
        if isinstance(props, str):
            try: props = json.loads(props)
            except: props = {}
        nat = props.get("nature", "未知")
        nature_count[nat] = nature_count.get(nat, 0) + 1
        for t in props.get("taste", []):
            taste_count[t] = taste_count.get(t, 0) + 1

    return success({
        "total": total,
        "by_nature": nature_count,
        "by_taste": taste_count,
    })


@router.get("/{herb_id}", summary="药材详情")
async def get_herb(herb_id: int, service: EntityService = Depends(get_service)):
    """获取药材完整属性（性味归经、用量、产地等）"""
    entity = service.get_by_id(herb_id)
    if not entity or entity.entity_type != "herb":
        return not_found(f"药材不存在: id={herb_id}")
    return success(EntityDetail.from_orm_obj(entity).model_dump())


@router.post("", summary="新增药材")
async def create_herb(data: EntityCreate, service: EntityService = Depends(get_service),
                       user: dict = Depends(require_admin)):
    """新增药材，如遇软删除同名记录则自动恢复"""
    data.entity_type = "herb"
    try:
        obj = service.create_or_restore(data.model_dump(exclude_none=True))
        return created(EntityDetail.from_orm_obj(obj).model_dump())
    except Exception as e:
        return fail(500, f"创建失败: {e}")


@router.put("/{herb_id}", summary="更新药材")
async def update_herb(herb_id: int, data: EntityUpdate, service: EntityService = Depends(get_service),
                       user: dict = Depends(require_admin)):
    """更新药材属性（仅更新传入的字段）"""
    if data.name and service.check_duplicate(data.name, "herb", exclude_id=herb_id):
        return fail(409, f"药材名称已存在: {data.name}")
    obj = service.update(herb_id, data.model_dump(exclude_none=True))
    if not obj:
        return not_found(f"药材不存在: id={herb_id}")
    return updated(EntityDetail.from_orm_obj(obj).model_dump())


@router.delete("/{herb_id}", summary="删除药材")
async def delete_herb(herb_id: int, service: EntityService = Depends(get_service),
                       user: dict = Depends(require_admin)):
    """软删除药材（is_deleted=1）"""
    if not service.soft_delete(herb_id):
        return not_found(f"药材不存在: id={herb_id}")
    return deleted(f"药材已删除: id={herb_id}")


@router.post("/batch-delete", summary="批量删除")
async def batch_delete(data: EntityBatchDelete, service: EntityService = Depends(get_service),
                        user: dict = Depends(require_admin)):
    """批量软删除药材"""
    count = service.soft_delete_batch(data.ids)
    return success({"deleted": count, "total": len(data.ids)}, msg=f"成功删除 {count} 条")


@router.post("/batch-import", summary="批量导入")
async def batch_import(records: list[dict], service: EntityService = Depends(get_service),
                        user: dict = Depends(require_admin)):
    """批量导入药材（自动去重）"""
    for r in records:
        r["entity_type"] = "herb"
    result = service.batch_import(records)
    return success(result, msg=f"导入完成: 成功 {result['success']}, 跳过 {result['skip']}, 失败 {result['fail']}")


@router.get("/export", summary="导出药材")
async def export_herbs(limit: int = Query(1000, ge=1, le=5000), service: EntityService = Depends(get_service)):
    """导出药材数据（JSON 格式）"""
    data = service.export_entities("herb", limit)
    return success(data, msg=f"导出 {len(data)} 条")
