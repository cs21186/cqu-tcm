"""RAG 编排服务 — 基于 LangChain LCEL 的文档入库 + 流式问答"""

import logging
import os
from typing import Optional, AsyncGenerator

from langchain_core.runnables import RunnableLambda

from core.llm.llm_client import LLMClient
from core.vector_store.milvus_store import milvus_manager
from service.document_service import DocumentService
from service.linker import EntityLinker
from service.retriever import HybridRetriever
from service.generator import AnswerGenerator

logger = logging.getLogger(__name__)


class RAGService:
    """RAG 编排服务 — 基于 LangChain LCEL 链式编排"""

    def __init__(self, llm_client: LLMClient, entity_linker: EntityLinker,
                 neo4j_repo=None, mysql_repo=None):
        self.llm = llm_client
        self.entity_linker = entity_linker
        self.neo4j = neo4j_repo
        self.mysql = mysql_repo
        self._document_service: Optional[DocumentService] = None
        self._retriever: Optional[HybridRetriever] = None
        self._generator: Optional[AnswerGenerator] = None

    def initialize(self) -> None:
        """初始化子服务并构建 LCEL 检索链"""
        if not self.entity_linker.is_loaded:
            if self.mysql:
                self.entity_linker.build_index()
        try:
            milvus_manager.init()
        except Exception as e:
            logger.warning(f"Milvus 初始化跳过: {e}")

        self._document_service = DocumentService(
            llm_client=self.llm, entity_linker=self.entity_linker, mysql_repo=self.mysql)

        self._retriever = HybridRetriever(
            llm_client=self.llm, entity_linker=self.entity_linker, neo4j_repo=self.neo4j)

        self._generator = AnswerGenerator(llm_client=self.llm)

        # LCEL 检索链：retriever 包装为 Runnable（lambda 解包 dict → kwargs）
        self._retrieve_chain = RunnableLambda(
            lambda d: self._retriever.retrieve(**d)
        )

        logger.info("RAG 服务初始化完成")

    # ── 流式问答 ──

    async def ask_stream(self, question: str, vector_top_k: int = 5,
                         graph_depth: int = 1) -> AsyncGenerator[dict, None]:
        """流式 RAG 问答 — LCEL 检索 + generator 生成"""
        if not self._retriever or not self._generator:
            self.initialize()

        # LCEL 链式检索
        retrieve_result = await self._retrieve_chain.ainvoke({
            "query": question,
            "vector_top_k": vector_top_k,
            "graph_depth": graph_depth,
        })

        yield {"type": "retrieval_info", "data": {
            "vector_results_count": len(retrieve_result["vector_results"]),
            "graph_entities_count": len(retrieve_result["graph_entities"]),
        }}

        # 流式生成（generator 内部已使用 LCEL 链 + astream）
        async for event in self._generator.generate_stream(
            query=question, merged_context=retrieve_result["merged_context"],
        ):
            yield event

    # ── 文档入库 ──

    def ingest_document(self, file_path: str, doc_type: str = "textbook",
                        doc_id: Optional[int] = None) -> dict:
        """文档入库"""
        if not self._document_service:
            self.initialize()
        if self.mysql and not doc_id:
            file_name = os.path.basename(file_path)
            try:
                with self.mysql.get_session() as sess:
                    from sqlalchemy import text as sa_text
                    doc_id = sess.execute(sa_text(
                        "INSERT INTO documents (title, doc_type, file_path, status) VALUES (:t,:d,:f,'processing')"
                    ), {"t": file_name, "d": doc_type, "f": file_path}).lastrowid
            except Exception as e:
                logger.warning(f"MySQL 文档记录创建失败: {e}")
        return self._document_service.process_file(
            file_path=file_path, doc_type=doc_type, doc_id=doc_id)
