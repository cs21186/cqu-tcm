"""
工具: search_literature — 文献资料检索
"""

import json
import logging

from langchain_core.tools import tool
from pydantic import Field
from sqlalchemy import text as sa_text

from common.state import get_app_state

logger = logging.getLogger(__name__)


@tool
def search_literature(
    keyword: str = Field(description="检索关键词，匹配标题、作者、标签等"),
    doc_type: str = Field(
        default="",
        description="文献类型过滤：textbook/pharmacopoeia/paper/medical_case/classic/guideline",
    ),
    limit: int = Field(default=10, description="最多返回条数"),
) -> str:
    """模糊搜索中医药文献资料元数据。按标题、作者、关键词检索，
    返回文献的类型、出处、年代等信息。适用于查找经典医籍、现代教材、学术论文。
    """
    keyword = keyword.strip()
    limit = min(limit, 30)

    if not keyword:
        return json.dumps({"error": "keyword 为必填参数"}, ensure_ascii=False)

    mysql = get_app_state().mysql_repo
    if not mysql:
        return json.dumps({"error": "MySQL 连接不可用"}, ensure_ascii=False)

    try:
        with mysql.get_session() as sess:
            conditions = ["is_deleted = 0"]
            params = {"limit": limit}

            conditions.append("""
                (title LIKE :kw
                 OR author LIKE :kw
                 OR JSON_SEARCH(tags, 'one', :tagkw) IS NOT NULL
                 OR publisher LIKE :kw)
            """)
            params["kw"] = f"%{keyword}%"
            params["tagkw"] = f"%{keyword}%"

            if doc_type:
                conditions.append("doc_type = :dtype")
                params["dtype"] = doc_type

            where_clause = " AND ".join(conditions)

            sql = f"""
                SELECT id, title, doc_type, author, publisher,
                       publish_year, total_chunks, tags, status,
                       file_path, created_at
                FROM documents
                WHERE {where_clause}
                ORDER BY publish_year DESC, created_at DESC
                LIMIT :limit
            """

            rows = sess.execute(sa_text(sql), params).mappings().all()

            if not rows:
                return json.dumps({
                    "found": False,
                    "message": f"未找到与'{keyword}'相关的文献资料",
                    "count": 0,
                    "documents": [],
                }, ensure_ascii=False)

            docs = []
            for r in rows:
                tags_parsed = r.get("tags")
                if isinstance(tags_parsed, str):
                    try:
                        tags_parsed = json.loads(tags_parsed)
                    except (json.JSONDecodeError, TypeError):
                        tags_parsed = None

                docs.append({
                    "id": r["id"],
                    "title": r["title"],
                    "doc_type": r["doc_type"],
                    "type_label": _doc_type_label(r["doc_type"]),
                    "author": r.get("author"),
                    "publisher": r.get("publisher"),
                    "publish_year": r.get("publish_year"),
                    "total_chunks": r.get("total_chunks", 0),
                    "tags": tags_parsed,
                    "status": r.get("status"),
                })

            type_stats = {}
            for d in docs:
                t = d["doc_type"]
                type_stats[t] = type_stats.get(t, 0) + 1

            return json.dumps({
                "found": True,
                "message": f"找到 {len(docs)} 份相关文献",
                "count": len(docs),
                "type_stats": type_stats,
                "documents": docs,
            }, ensure_ascii=False, default=str)

    except Exception as e:
        logger.error(f"search_literature 执行失败: {e}")
        return json.dumps({"error": f"检索失败: {str(e)}"}, ensure_ascii=False)


def _doc_type_label(doc_type: str) -> str:
    return {
        "textbook": "教材", "pharmacopoeia": "药典", "paper": "论文",
        "medical_case": "医案", "classic": "古籍", "guideline": "指南",
    }.get(doc_type, doc_type)
