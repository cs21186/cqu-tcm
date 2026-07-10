"""
中医药诊疗智能体 — FastAPI 主入口

启动命令：
    python main.py
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""

import os
import sys
import logging
from contextlib import asynccontextmanager

import uvicorn
from sqlalchemy import text

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 确保项目根目录在 sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from config.settings import get_settings
from db.session import init_engine, get_engine
from api.router import api_router
from common.exceptions import global_exception_handler
from db.repositories.mysql_repo import MySQLRepository

# ── 日志 ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


from common.state import _app_state  # noqa: E402


# 应用生命周期

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭"""
    logger.info(f"{settings.APP_NAME} v{settings.APP_VERSION} 启动中...")

    # 1. MySQL
    try:
        engine = init_engine()
        logger.info("MySQL 已连接")
    except Exception as e:
        logger.error(f"MySQL 初始化失败: {e}")
        raise

    try:
        with engine.connect() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM entities WHERE is_deleted = 0")).scalar()
            logger.info(f"entities 表: {count} 条记录")
    except Exception:
        pass

    # 2. Neo4j
    try:
        from core.graph.neo4j import neo4j_manager
        from db.repositories.neo4j_repo import Neo4jRepository
        from service.graph_service import GraphService
        from service.relation_service import RelationService

        neo4j_manager.init(uri=settings.NEO4J_URI, username=settings.NEO4J_USERNAME,
                           password=settings.NEO4J_PASSWORD, database=settings.NEO4J_DATABASE)
        _app_state.neo4j_manager = neo4j_manager
        _app_state.kmap_mysql_repo = MySQLRepository(engine=engine)
        _app_state.neo4j_repo = Neo4jRepository()
        _app_state.graph_service = GraphService(_app_state.kmap_mysql_repo, _app_state.neo4j_repo)
        _app_state.relation_service = RelationService(_app_state.kmap_mysql_repo, _app_state.neo4j_repo)
        logger.info(f"Neo4j 已连接: {settings.NEO4J_URI}")
    except Exception as e:
        logger.warning(f"Neo4j 初始化失败: {e}")

    # 3. RAG
    try:
        from core.vector_store.milvus_store import milvus_manager
        from core.llm.llm_client import LLMClient
        from service.linker import EntityLinker
        from service.rag_service import RAGService

        llm_client = LLMClient(
            api_base=settings.LLM_API_BASE, api_key=settings.LLM_API_KEY,
            chat_model=settings.LLM_CHAT_MODEL, embed_model=settings.LLM_EMBED_MODEL,
            embed_api_base=settings.EMBED_API_BASE, embed_api_key=settings.EMBED_API_KEY)
        _app_state.llm_client = llm_client
        logger.info(f"LLM: {settings.LLM_CHAT_MODEL}")

        entity_linker = EntityLinker()
        try:
            with engine.connect() as conn:
                rows = conn.execute(text(
                    "SELECT id, name, entity_type FROM entities WHERE is_deleted = 0"
                )).mappings().all()
                entity_linker.build_index_from_data([
                    {"id": r["id"], "name": r["name"], "entity_type": r["entity_type"], "aliases": []}
                    for r in rows])
                logger.info(f"Entity Linker: {len(rows)} 实体")
        except Exception as e:
            logger.warning(f"实体索引失败: {e}")
        _app_state.entity_linker = entity_linker

        from service.chat_logger import ChatLogger
        _app_state.chat_logger = ChatLogger(engine)

        milvus_manager.init(settings.MILVUS_URI)
        rag = RAGService(llm_client, entity_linker, neo4j_repo=_app_state.neo4j_repo)
        rag.initialize()
        _app_state.rag_service = rag
        logger.info("RAG 服务已就绪")
    except ImportError as e:
        logger.warning(f"RAG 未集成: {e}")
    except Exception as e:
        logger.error(f"RAG 初始化失败: {e}")

    # 4. Agent
    try:
        from agents.tcm_agent.tools.registry import ToolDispatcher
        from agents.tcm_agent.engine import AgentEngine, AgentConfig

        # 确保 mysql_repo 可用（工具通过 get_app_state() 获取）
        _app_state.mysql_repo = MySQLRepository(engine=engine)

        dispatcher = ToolDispatcher()
        dispatcher.register_all()
        _app_state.agent_engine = AgentEngine(
            llm_client, dispatcher,
            config=AgentConfig(max_tool_rounds=2, temperature=0.3, stream=True))
        logger.info(f"Agent 已就绪: {dispatcher.get_tool_names()}")
    except ImportError as e:
        logger.warning(f"Agent 未集成: {e}")
    except Exception as e:
        logger.error(f"Agent 初始化失败: {e}")

    logger.info(f"启动完成: http://{settings.HOST}:{settings.PORT}")
    yield
    logger.info("应用关闭")


app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.add_exception_handler(Exception, global_exception_handler)
app.include_router(api_router)

from api.router.rag_router import router as rag_router
from api.router.agent_router import router as agent_router
app.include_router(rag_router)
app.include_router(agent_router)


@app.get("/api/health")
def health_check():
    try:
        get_engine().connect().execute(text("SELECT 1"))
        return {"status": "ok", "mysql": "connected"}
    except Exception:
        return {"status": "degraded", "mysql": "disconnected"}


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=False)
