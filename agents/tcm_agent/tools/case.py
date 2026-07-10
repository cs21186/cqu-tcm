"""
工具: search_cases — 教学病例查询
"""

import json
import logging

from langchain_core.tools import tool
from pydantic import Field
from sqlalchemy import text as sa_text

from common.state import get_app_state

logger = logging.getLogger(__name__)


@tool
def search_cases(
    keyword: str = Field(description="搜索关键词，匹配病例标题、主诉、诊断、方剂等字段"),
    difficulty: str = Field(default="", description="难度等级过滤：beginner/intermediate/advanced"),
    tags: str = Field(default="", description="标签过滤，多个用逗号分隔，如'伤寒,太阳病,麻黄汤证'"),
    limit: int = Field(default=5, description="最多返回条数"),
) -> str:
    """查询中医药教学病例记录。可按关键词（病名、证候、方剂名）、
    难度等级、标签等条件筛选。返回病例摘要、辨证思路、用药方案。
    """
    keyword = keyword.strip()
    limit = min(limit, 20)

    if not keyword:
        return json.dumps({"error": "keyword 为必填参数"}, ensure_ascii=False)

    mysql = get_app_state().mysql_repo
    if not mysql:
        return json.dumps({"error": "MySQL 连接不可用"}, ensure_ascii=False)

    try:
        with mysql.get_session() as sess:
            conditions = ["mc.is_deleted = 0"]
            params = {"limit": limit}

            conditions.append("""
                (mc.title LIKE :kw
                 OR mc.chief_complaint LIKE :kw
                 OR mc.syndrome_diagnosis LIKE :kw
                 OR mc.disease_diagnosis LIKE :kw
                 OR mc.prescription_custom LIKE :kw)
            """)
            params["kw"] = f"%{keyword}%"

            if difficulty:
                conditions.append("mc.difficulty = :diff")
                params["diff"] = difficulty

            if tags:
                tag_list = [t.strip() for t in tags.split(",") if t.strip()]
                for i, tag in enumerate(tag_list):
                    conditions.append(f"mc.tags LIKE :tkw{i}")
                    params[f"tkw{i}"] = f"%{tag}%"

            where_clause = " AND ".join(conditions)

            sql = f"""
                SELECT mc.id, mc.title, mc.chief_complaint, mc.syndrome_diagnosis,
                       mc.disease_diagnosis, mc.treatment_principle,
                       mc.prescription_id, e_pres.name AS prescription_name,
                       mc.difficulty, mc.tags, mc.view_count,
                       mc.created_at
                FROM medical_cases mc
                LEFT JOIN entities e_pres ON mc.prescription_id = e_pres.id
                    AND e_pres.entity_type = 'prescription' AND e_pres.is_deleted = 0
                WHERE {where_clause}
                ORDER BY mc.view_count DESC, mc.created_at DESC
                LIMIT :limit
            """

            rows = sess.execute(sa_text(sql), params).mappings().all()

            if not rows:
                return json.dumps({
                    "found": False,
                    "message": f"未找到与'{keyword}'相关的教学病例",
                    "count": 0,
                    "cases": [],
                }, ensure_ascii=False)

            cases = []
            for r in rows:
                tags_parsed = r.get("tags")
                if isinstance(tags_parsed, str):
                    try:
                        tags_parsed = json.loads(tags_parsed)
                    except (json.JSONDecodeError, TypeError):
                        tags_parsed = [tags_parsed]

                cases.append({
                    "id": r["id"],
                    "title": r["title"],
                    "chief_complaint": r.get("chief_complaint", "")[:200],
                    "syndrome_diagnosis": r.get("syndrome_diagnosis"),
                    "disease_diagnosis": r.get("disease_diagnosis"),
                    "treatment_principle": r.get("treatment_principle", "")[:200],
                    "prescription_name": r.get("prescription_name"),
                    "difficulty": r.get("difficulty"),
                    "tags": tags_parsed,
                    "view_count": r.get("view_count", 0),
                })

            return json.dumps({
                "found": True,
                "message": f"找到 {len(cases)} 个相关病例",
                "count": len(cases),
                "cases": cases,
            }, ensure_ascii=False, default=str)

    except Exception as e:
        logger.error(f"search_cases 执行失败: {e}")
        return json.dumps({"error": f"查询失败: {str(e)}"}, ensure_ascii=False)
