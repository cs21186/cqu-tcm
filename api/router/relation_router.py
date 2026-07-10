"""
关系管理 API 路由

  GET /api/v1/relations/{entity_id}  实体邻居关系查询
"""

from fastapi import APIRouter, Depends, Query
from typing import Optional

from common.state import get_app_state
from service.relation_service import RelationService
from api.response import success, error

router = APIRouter(prefix="/api/v1/relations", tags=["关系管理"])


def get_relation_service() -> RelationService:
    return get_app_state().relation_service


@router.get("/{entity_id}", summary="查询实体邻居关系")
async def get_entity_relations(
    entity_id: int,
    relation_type: Optional[str] = Query(None),
    direction: str = Query("both"),
    limit: int = Query(50, ge=1, le=500),
    service: RelationService = Depends(get_relation_service),
):
    relation_types = relation_type.split(",") if relation_type else None
    try:
        neighbors = service.get_entity_neighbors(
            entity_id=entity_id, relation_types=relation_types,
            direction=direction, limit=limit,
        )
        return success(neighbors, msg=f"共 {len(neighbors)} 条关系")
    except Exception as e:
        return error(str(e), code=500)
