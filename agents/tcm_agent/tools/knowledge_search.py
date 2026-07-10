"""工具: search_knowledge — RAG 知识库检索"""

import json
import logging

from langchain_core.tools import tool
from pydantic import Field

from common.state import get_app_state

logger = logging.getLogger(__name__)


@tool
def search_knowledge(
    query: str = Field(description="检索关键词或问题，例如'泄泻辨证'、'风寒感冒方剂'"),
    top_k: int = Field(default=3, description="返回结果数量，最多 10"),
) -> str:
    """从中医药知识库中检索相关内容。知识库包含中医问诊对话、辨证案例、
    方剂推荐、疾病诊断等数据。适合查询具体的中医辨证方法、方药推荐、症状分析等问题。
    """
    query = query.strip()
    top_k = min(top_k, 10)

    if not query:
        return json.dumps({"error": "query 为必填参数"}, ensure_ascii=False)

    try:
        rag = get_app_state().rag_service
        if not rag or not rag._retriever:
            return json.dumps({"error": "RAG 服务未初始化"}, ensure_ascii=False)
        result = rag._retriever.retrieve(query=query, vector_top_k=top_k)
        chunks = result.get("vector_results", [])[:top_k]
        if not chunks:
            return json.dumps(
                {"found": False, "message": "未找到相关内容", "results": []},
                ensure_ascii=False,
            )
        items = [
            {
                "text": c.get("chunk_text", "")[:500],
                "source": c.get("source", "未知"),
                "score": round(c.get("similarity", 0), 3),
            }
            for c in chunks
        ]
        return json.dumps(
            {"found": True, "message": f"找到 {len(items)} 条", "results": items},
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
