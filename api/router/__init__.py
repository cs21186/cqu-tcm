"""
路由汇总注册

集中管理所有 API 路由，统一注册到 FastAPI 应用。

注意：各子路由已自带 /api/v1 前缀（如 /api/v1/herbs），
      api_router 不再追加前缀避免 double-prefix bug。
"""

from fastapi import APIRouter

from api.router.herb_router import router as herb_router
from api.router.prescription_router import router as prescription_router
from api.router.chat_log_router import router as chat_log_router
from api.router.entity_router import router as generic_router
from api.router.auth_router import router as auth_router

# 创建主路由（不加 prefix，子路由已自带 /api/v1）
api_router = APIRouter()

# ── 注册子路由 ──
api_router.include_router(auth_router)
api_router.include_router(herb_router)
api_router.include_router(prescription_router)
api_router.include_router(chat_log_router)
api_router.include_router(generic_router)  # symptom / syndrome / effect / contraindication / literature

# ── 知识图谱模块 ──
from api.router.graph_router import router as graph_router
from api.router.relation_router import router as relation_router
api_router.include_router(graph_router)
api_router.include_router(relation_router)

# ── 教学病例模块 ──
from api.router.medical_case_router import router as med_case_router
api_router.include_router(med_case_router)

