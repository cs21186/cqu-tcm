"""混合检索器 — Milvus 向量检索 + Neo4j 图谱检索（LangChain BaseRetriever 接口）"""

import logging
from typing import ClassVar, Optional

from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document

from core.llm.llm_client import LLMClient
from core.vector_store.milvus_store import milvus_manager
from service.linker import EntityLinker

logger = logging.getLogger(__name__)


class HybridRetriever(BaseRetriever):
    """双路混合检索：向量（Milvus）+ 图谱（Neo4j）

    继承 LangChain BaseRetriever，可通过 get_relevant_documents() 标准接口调用。
    """

    DEFAULT_VECTOR_TOP_K: ClassVar[int] = 5
    DEFAULT_GRAPH_DEPTH: ClassVar[int] = 1
    DEFAULT_GRAPH_MAX_NODES: ClassVar[int] = 30
    MAX_CONTEXT_TOKENS: ClassVar[int] = 4000

    # Pydantic 字段（BaseRetriever 继承自 BaseModel）
    llm: object = None
    entity_linker: object = None
    neo4j: object = None

    model_config = {"arbitrary_types_allowed": True}

    def __init__(self, llm_client: LLMClient, entity_linker: EntityLinker, neo4j_repo=None):
        super().__init__(llm=llm_client, entity_linker=entity_linker, neo4j=neo4j_repo)

    def retrieve(self, query: str, vector_top_k: int = None, graph_depth: int = None,
                 filter_doc_types: Optional[list[str]] = None) -> dict:
        """双路混合检索，返回融合后的上下文"""
        vk = vector_top_k or self.DEFAULT_VECTOR_TOP_K
        gd = graph_depth or self.DEFAULT_GRAPH_DEPTH
        vector_results = self._vector_search(query, vk, filter_doc_types)
        graph_results = self._graph_search(query, gd)
        merged = self._merge_results(vector_results, graph_results)
        return {
            "query": query,
            "vector_results": vector_results,
            "graph_entities": graph_results["entities"],
            "graph_relations": graph_results["relations"],
            "graph_paths": graph_results["paths"],
            "merged_context": merged,
        }

    def _get_relevant_documents(
        self, query: str, *, run_manager=None, **kwargs
    ) -> list[Document]:
        """LangChain 标准检索接口 — 返回 Document 列表"""
        result = self.retrieve(query)
        docs = []
        for c in result.get("vector_results", []):
            docs.append(Document(
                page_content=c.get("chunk_text", ""),
                metadata={
                    "source": c.get("source", ""),
                    "doc_type": c.get("doc_type", ""),
                    "similarity": round(c.get("similarity", 0), 4),
                    "chunk_id": c.get("id"),
                    "page": c.get("page", ""),
                    "entity_ids": c.get("entity_ids", []),
                    "graph_entities": result.get("merged_context", {}).get("entities", []),
                    "graph_relations": result.get("merged_context", {}).get("relations", []),
                },
            ))
        return docs

    def _vector_search(self, query: str, top_k: int = 5,
                       filter_doc_types: Optional[list[str]] = None) -> list[dict]:
        """Milvus 向量相似度检索"""
        filter_expr = None
        if filter_doc_types:
            conditions = [f'doc_type == "{t}"' for t in filter_doc_types]
            filter_expr = " || ".join(conditions)
        try:
            query_vector = self.llm.embed(query)
            try:
                results = milvus_manager.search(query_vector=query_vector, top_k=top_k, filter_expr=filter_expr)
            except Exception:
                logger.warning("Milvus search failed, using keyword fallback")
                all_rows = milvus_manager.client.query(
                    collection_name=milvus_manager.collection_name, filter="", limit=5000,
                    output_fields=["id","doc_id","chunk_index","chunk_text","entity_ids","source","page","doc_type"],
                )
                keywords = set(query)
                for r in all_rows:
                    text = r.get("chunk_text", "")
                    r["similarity"] = min(sum(1 for kw in keywords if kw in text) / max(len(keywords), 1), 0.99)
                all_rows.sort(key=lambda x: x["similarity"], reverse=True)
                results = all_rows[:top_k]
            logger.info(f"向量检索: Top-{top_k}, 返回 {len(results)} 条")
            return results
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            return []

    def _graph_search(self, query: str, depth: int = 1) -> dict:
        """基于实体识别的图谱检索"""
        entities, relations, paths = [], [], []
        if not self.entity_linker.is_loaded:
            return {"entities": [], "relations": [], "paths": []}
        link_result = self.entity_linker.link(query, max_results=10)
        recognized = link_result.get("entities", [])
        if not recognized:
            return {"entities": [], "relations": [], "paths": []}

        seen_entities, seen_relations = set(), set()
        for entity in recognized[:5]:
            eid, ename, etype = entity["id"], entity["name"], entity["type"]
            if eid not in seen_entities:
                seen_entities.add(eid)
                entities.append({"id": eid, "name": ename, "type": etype, "is_center": True})
            try:
                for nb in self.neo4j.get_neighbors_detailed(entity_id=eid, max_depth=1, limit=self.DEFAULT_GRAPH_MAX_NODES):
                    tid = nb["target_id"]
                    if tid not in seen_entities:
                        seen_entities.add(tid)
                        entities.append({"id": tid, "name": nb["target_name"], "type": nb["target_type"], "is_center": False})
                    rk = (nb["source_id"], nb["target_id"], nb["relation_type"])
                    if rk not in seen_relations:
                        seen_relations.add(rk)
                        relations.append({"source": nb["source_name"], "target": nb["target_name"],
                                          "type": nb["relation_type"], "label": nb["relation_label"]})
                        paths.append(f"{nb['source_name']} ─[{nb['relation_label']}]→ {nb['target_name']}")
            except Exception as e:
                logger.warning(f"Neo4j 邻居查询失败 (entity_id={eid}): {e}")
        logger.info(f"图谱检索: {len(recognized)} 实体 → {len(entities)} 节点, {len(relations)} 边")
        return {"entities": list({e["id"]: e for e in entities}.values()), "relations": relations, "paths": paths[:20]}

    def _merge_results(self, vector_results: list[dict], graph_results: dict) -> dict:
        """融合向量和图谱检索结果，去重排序截断"""
        sorted_chunks = sorted(vector_results, key=lambda x: x.get("similarity", 0), reverse=True)
        text_eids = {eid for c in sorted_chunks for eid in c.get("entity_ids", [])}
        graph_eids = {e["id"] for e in graph_results["entities"]}
        cross_refs = []
        for eid in list(text_eids - graph_eids)[:10]:
            try:
                for nb in self.neo4j.get_neighbors_detailed(entity_id=eid, max_depth=1, limit=10):
                    cross_refs.append(f"{nb['source_name']} ─[{nb['relation_label']}]→ {nb['target_name']}")
            except Exception:
                pass
        all_entities = {e["id"]: e for e in graph_results["entities"]}
        for c in sorted_chunks:
            for eid in c.get("entity_ids", []):
                all_entities.setdefault(eid, {"id": eid, "name": f"实体#{eid}", "type": ""})
        sorted_entities = sorted(all_entities.values(), key=lambda e: (not e.get("is_center", False), e.get("id", 0)))
        total_tokens, truncated = 0, []
        for c in sorted_chunks:
            ct = len(c.get("chunk_text", ""))
            if total_tokens + ct > self.MAX_CONTEXT_TOKENS:
                break
            truncated.append(c)
            total_tokens += ct
        return {"chunks": truncated, "entities": sorted_entities[:20],
                "relations": graph_results["relations"][:20], "paths": graph_results["paths"][:20],
                "cross_references": cross_refs[:10], "total_tokens_estimate": total_tokens}
