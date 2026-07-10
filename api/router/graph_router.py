"""
图谱查询 API 路由

  GET  /api/v1/graph/overview               全量图谱概览
  GET  /api/v1/graph/neighbors/{id}         实体邻居查询
  GET  /api/v1/graph/search                 模糊搜索节点
  GET  /api/v1/graph/prescription/{id}/herbs 方剂-药材明细
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional

from common.state import get_app_state
from service.graph_service import GraphService
from api.response import success, not_found, error

router = APIRouter(prefix="/api/v1/graph", tags=["图谱查询"])


def get_graph_service() -> GraphService:
    return get_app_state().graph_service


@router.get("/overview", summary="全量图谱概览")
async def get_overview(limit: int = Query(500, ge=1, le=2000), service: GraphService = Depends(get_graph_service)):
    try:
        return success(service.get_graph_overview(limit=limit))
    except Exception as e:
        return error(str(e), code=500)


@router.get("/search", summary="模糊搜索节点")
async def search_nodes(
    keyword: str = Query("", min_length=0),
    entity_type: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    service: GraphService = Depends(get_graph_service),
):
    if not keyword.strip():
        return success([])
    try:
        return success(service.search_nodes(keyword=keyword, entity_type=entity_type, limit=limit))
    except Exception as e:
        return error(str(e), code=500)


# 邻居查询

@router.get("/neighbors/{entity_id}", summary="实体邻居查询")
async def get_neighbors(
    entity_id: int,
    max_depth: int = Query(1, ge=1, le=3, description="扩展深度"),
    relation_types: Optional[str] = Query(None, description="关系类型过滤，逗号分隔"),
    direction: str = Query("both", description="方向: out/in/both"),
    limit: int = Query(50, ge=1, le=500),
    with_properties: bool = Query(True, description="是否携带 MySQL 完整属性"),
    service: GraphService = Depends(get_graph_service),
):
    """查询实体的邻居网络，返回 nodes + edges 适配 ECharts 力导向图"""
    rel_types = relation_types.split(",") if relation_types else None

    try:
        result = service.get_neighbors(
            entity_id=entity_id,
            max_depth=max_depth,
            relation_types=rel_types,
            direction=direction,
            limit=limit,
            with_properties=with_properties,
        )
        return success(result)
    except ValueError as e:
        return not_found(str(e))
    except Exception as e:
        return error(str(e), code=500)


@router.get("/prescription/{prescription_id}/herbs", summary="方剂-药材组成")
async def get_prescription_herbs(
    prescription_id: int,
    service: GraphService = Depends(get_graph_service),
):
    try:
        herbs = service.get_prescription_herbs(prescription_id)
        return success(herbs, msg=f"共 {len(herbs)} 味药材")
    except Exception as e:
        return error(str(e), code=500)
