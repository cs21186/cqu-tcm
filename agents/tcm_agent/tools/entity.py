"""
工具: query_entity — 实体属性查询

从 MySQL entities 表查询实体的完整属性信息。
支持模糊匹配（LIKE %name%）+ 精确匹配降级策略。
"""

import json
import logging

from langchain_core.tools import tool
from pydantic import Field
from sqlalchemy import text as sa_text

from common.state import get_app_state

logger = logging.getLogger(__name__)


@tool
def query_entity(
    entity_name: str = Field(description="实体名称，如'麻黄'、'麻黄汤'、'风寒表实证'、'发热'"),
    entity_type: str = Field(
        default="",
        description="实体类型，可选项。传入可缩小查找范围、提高精确度",
    ),
) -> str:
    """根据实体名称查询中医药实体的完整属性信息。
    可查询药材的性味归经、毒性、用量范围、产地、炮制方法；
    查询方剂的出处、组成、用法、注意事项、分类；
    查询症状的部位、性质、程度；
    查询证候的编码、病机、舌脉象等。
    """
    entity_name = entity_name.strip()

    if not entity_name:
        return json.dumps({"error": "entity_name 为必填参数"}, ensure_ascii=False)

    mysql = get_app_state().mysql_repo
    if not mysql:
        return json.dumps({"error": "MySQL 连接不可用"}, ensure_ascii=False)

    try:
        with mysql.get_session() as sess:
            # 策略1: 精确匹配
            params = {"name": entity_name}
            if entity_type:
                sql = """
                    SELECT * FROM entities
                    WHERE name = :name AND entity_type = :etype AND is_deleted = 0
                """
                params["etype"] = entity_type
            else:
                sql = """
                    SELECT * FROM entities
                    WHERE name = :name AND is_deleted = 0
                """

            result = sess.execute(sa_text(sql), params).mappings().first()

            # 策略2: 模糊匹配（精确匹配失败时）
            if not result:
                if entity_type:
                    sql = """
                        SELECT * FROM entities
                        WHERE (name LIKE :kw OR pinyin LIKE :kw)
                          AND entity_type = :etype AND is_deleted = 0
                        LIMIT 5
                    """
                    params = {"kw": f"%{entity_name}%", "etype": entity_type}
                else:
                    sql = """
                        SELECT * FROM entities
                        WHERE (name LIKE :kw OR pinyin LIKE :kw) AND is_deleted = 0
                        LIMIT 5
                    """
                    params = {"kw": f"%{entity_name}%"}

                matches = sess.execute(sa_text(sql), params).mappings().all()

                if not matches:
                    return json.dumps({
                        "found": False,
                        "message": f"未找到与'{entity_name}'匹配的实体",
                    }, ensure_ascii=False)

                if len(matches) == 1:
                    result = matches[0]
                else:
                    candidates = [_format_entity_brief(m) for m in matches]
                    return json.dumps({
                        "found": True,
                        "exact_match": False,
                        "message": f"找到 {len(matches)} 个模糊匹配结果",
                        "candidates": candidates,
                    }, ensure_ascii=False)

            # 格式化完整结果
            entity = _format_entity_full(result)

            # 如果是方剂，附加组成信息
            if entity["entity_type"] == "prescription":
                herbs = _get_prescription_herbs(sess, result["id"])
                entity["composition"] = herbs

            return json.dumps({
                "found": True,
                "exact_match": True,
                "message": f"已找到: {entity['name']} ({_type_label(entity['entity_type'])})",
                "entity": entity,
            }, ensure_ascii=False)

    except Exception as e:
        logger.error(f"query_entity 执行失败: {e}")
        return json.dumps({"error": f"查询失败: {str(e)}"}, ensure_ascii=False)


# ── 辅助函数 ──

def _format_entity_full(row: dict) -> dict:
    """格式化实体完整信息"""

    def parse_json(val):
        if val is None:
            return None
        if isinstance(val, str):
            try:
                return json.loads(val)
            except (json.JSONDecodeError, TypeError):
                return val
        return val

    return {
        "id": row["id"],
        "entity_type": row["entity_type"],
        "name": row["name"],
        "pinyin": row.get("pinyin"),
        "latin_name": row.get("latin_name"),
        "description": row.get("description"),
        "detail_text": row.get("detail_text"),
        "properties": parse_json(row.get("properties")),
        "source": row.get("source"),
        "status": row.get("status"),
        "created_at": str(row.get("created_at", "")),
    }


def _format_entity_brief(row: dict) -> dict:
    """格式化实体简要信息"""
    return {
        "id": row["id"],
        "name": row["name"],
        "entity_type": row["entity_type"],
        "description": row.get("description", "")[:100] if row.get("description") else "",
        "source": row.get("source", ""),
    }


def _get_prescription_herbs(sess, prescription_id: int) -> list[dict]:
    """获取方剂的组成药材"""
    result = sess.execute(sa_text("""
        SELECT pc.*, e.name AS herb_name
        FROM prescription_compositions pc
        JOIN entities e ON pc.herb_id = e.id AND e.is_deleted = 0
        WHERE pc.prescription_id = :pid AND pc.is_deleted = 0
        ORDER BY pc.sort_order
    """), {"pid": prescription_id}).mappings().all()

    return [
        {
            "herb_name": r["herb_name"],
            "dosage": float(r["dosage"]),
            "dosage_unit": r["dosage_unit"],
            "role": r["role"],
            "preparation": r.get("preparation"),
            "notes": r.get("notes"),
        }
        for r in result
    ]


def _type_label(entity_type: str) -> str:
    """实体类型 → 中文标签"""
    return {
        "herb": "药材", "prescription": "方剂", "symptom": "症状",
        "syndrome": "证候", "effect": "功效",
        "contraindication": "禁忌", "literature": "文献",
    }.get(entity_type, entity_type)
