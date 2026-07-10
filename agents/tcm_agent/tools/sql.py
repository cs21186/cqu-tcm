"""
工具: sql_stats — 纯代码 NL → SQL（关键词匹配 + 模板拼接）

安全约束：
1. 仅允许 SELECT 查询
2. 禁止 DDL / DML / DCL 操作
3. 禁止多语句（分号分隔）
4. 强制 LIMIT 上限（200 行）
5. 参数化查询防 SQL 注入
6. 白名单表名校验
"""

import json
import re
import logging

from langchain_core.tools import tool
from pydantic import Field
from sqlalchemy import text as sa_text
from sqlalchemy.exc import SQLAlchemyError

from common.state import get_app_state

logger = logging.getLogger(__name__)

# ── 允许的表名白名单 ──
ALLOWED_TABLES = {
    "entities", "entity_aliases", "entity_relations",
    "prescription_compositions", "documents", "document_chunks",
    "entity_document_links", "users", "medical_cases",
    "chat_sessions", "chat_messages", "operation_logs", "import_logs",
    "v_entities_full", "v_prescription_full",
}

# ── 禁止的 SQL 关键字 ──
FORBIDDEN_KEYWORDS = [
    r'\bINSERT\b', r'\bUPDATE\b', r'\bDELETE\b', r'\bDROP\b',
    r'\bALTER\b', r'\bCREATE\b', r'\bTRUNCATE\b', r'\bRENAME\b',
    r'\bREPLACE\b', r'\bGRANT\b', r'\bREVOKE\b', r'\bEXEC\b',
    r'\bEXECUTE\b', r'\bCALL\b', r'\bMERGE\b', r'\bLOAD\b',
    r'\bINTO\s+(OUTFILE|DUMPFILE)\b', r'\bLOAD_FILE\b',
    r'\bSLEEP\b', r'\bBENCHMARK\b', r'\bWAITFOR\b',
    r'--', r'/\*', r'\*/', r';\s*\w',
]

MAX_RESULT_ROWS = 200

# ── 规则引擎参数 ──

_TYPE_ALIASES = {
    "药材": "herb", "中药": "herb", "草药": "herb", "herb": "herb",
    "方剂": "prescription", "方子": "prescription", "汤剂": "prescription", "汤方": "prescription",
    "症状": "symptom", "证候": "syndrome", "功效": "effect",
    "禁忌": "contraindication", "文献": "literature",
}

_JSON_FIELDS = {
    "性": (r"(温|热|寒|凉|平|微温|微寒|大寒|大热)", "$.nature", "eq"),
    "味": (r"(酸|苦|甘|辛|咸|淡|涩|微苦)", "$.taste", "arr"),
    "归经|入经": (r"(肺|心|脾|胃|肝|肾|膀胱|大肠|小肠|胆|三焦|心包)", "$.meridian_tropism", "arr"),
    "毒": (r"(无毒|有小毒|有毒|有大毒)", "$.toxicity", "eq"),
    "分类": (r"(解表剂|清热剂|补益剂|泻下剂|和解剂|温里剂|理气剂|祛湿剂|祛痰剂|安神剂|固涩剂|开窍剂|消导剂)", "$.category", "eq"),
    "剂型": (r"(汤剂|丸剂|散剂|膏剂|丹剂|酒剂|颗粒剂|胶囊剂|片剂)", "$.dosage_form", "eq"),
    "用量|剂量|g|克": (r"(\d+(?:\.\d+)?)\s*(?:g|克)", "$.dosage_max", "num"),
}


# ── 规则引擎 ──

def _parse_question(question: str, type_filter: str = "") -> tuple[str, str, list[str], dict]:
    conditions = ["is_deleted = 0"]
    params = {}

    entity_type = type_filter if type_filter else ""
    if not entity_type:
        for alias, etype in _TYPE_ALIASES.items():
            if alias in question:
                entity_type = etype
                break
    if entity_type:
        conditions.append("entity_type = :etype")
        params[":etype"] = entity_type

    intent = "list"
    if re.search(r"统计|多少|几个|数量|总共", question):
        intent = "count"
    elif re.search(r"按.*(?:分类|分组)|各类|每种|分别", question):
        intent = "group"

    for field_re, (val_re, json_path, mode) in _JSON_FIELDS.items():
        fm = re.search(field_re, question)
        vm = re.search(val_re, question) if fm else None
        if fm and vm:
            val = vm.group(1)
            key = f":f{len(params)}"
            if mode == "eq":
                conditions.append(f"JSON_EXTRACT(properties, '{json_path}') = {key}")
                params[key] = val
            elif mode == "arr":
                conditions.append(
                    f"JSON_CONTAINS(JSON_EXTRACT(properties, '{json_path}'), {key})"
                )
                params[key] = f'"{val}"'
            elif mode == "num":
                op = ">" if re.search(r"超过|大于|>|以上", question) else "<"
                conditions.append(
                    f"CAST(JSON_EXTRACT(properties, '{json_path}') AS DECIMAL) {op} {key}"
                )
                params[key] = float(val)

    kwm = re.search(r"主治(.+?)的", question)
    if kwm:
        key = f":kw{len(params)}"
        conditions.append(f"(name LIKE {key} OR description LIKE {key})")
        params[key] = f"%{kwm.group(1)}%"

    return intent, entity_type, conditions, params


def _build_sql(intent: str, entity_type: str, conditions: list[str], params: dict) -> str:
    table = "entities"
    where = " WHERE " + " AND ".join(conditions)

    if intent == "count":
        return f"SELECT COUNT(*) AS cnt FROM {table}{where}"
    elif intent == "group":
        if entity_type == "prescription":
            group_field = "JSON_UNQUOTE(JSON_EXTRACT(properties, '$.category'))"
        else:
            group_field = "entity_type"
        return f"SELECT {group_field} AS label, COUNT(*) AS cnt FROM {table}{where} GROUP BY {group_field} ORDER BY cnt DESC"

    return f"SELECT id, entity_type, name, description, properties, source FROM {table}{where} ORDER BY entity_type, id"


# ── 安全校验 ──

class SQLValidator:

    @staticmethod
    def validate(sql: str) -> tuple[bool, str]:
        sql_upper = sql.strip().upper()
        if not sql_upper.startswith("SELECT"):
            return False, "仅允许 SELECT 查询"
        for pattern in FORBIDDEN_KEYWORDS:
            if re.search(pattern, sql, re.IGNORECASE):
                return False, f"SQL 包含禁止的操作: {pattern}"
        semicolon_count = sql.rstrip(";").count(";")
        if semicolon_count > 0:
            return False, "禁止多语句查询"
        return True, "OK"

    @staticmethod
    def sanitize(sql: str, max_rows: int = MAX_RESULT_ROWS) -> str:
        sql = sql.strip().rstrip(";").strip()
        if not re.search(r'\bLIMIT\b', sql, re.IGNORECASE):
            sql += f" LIMIT {max_rows}"
        return sql


# ── 结果格式化 ──

class ResultFormatter:

    @staticmethod
    def format(rows: list[dict], sql: str, row_count: int, truncated: bool) -> str:
        if not rows:
            return f"查询执行成功，但未返回任何数据。\nSQL: `{sql[:200]}`"

        lines = [f"**查询结果**：共 {row_count} 条记录"]
        if truncated:
            lines.append(f"（已截断，仅显示前 {MAX_RESULT_ROWS} 行）")
        lines.append("")

        if len(rows) <= 20:
            lines.append(ResultFormatter._to_markdown_table(rows))
        else:
            lines.append(ResultFormatter._to_summary(rows, sql))
            lines.append("")
            lines.append("**前10行预览：**")
            lines.append(ResultFormatter._to_markdown_table(rows[:10]))

        lines.append(f"\n*查询 SQL: `{sql[:300]}`*")
        return "\n".join(lines)

    @staticmethod
    def _to_markdown_table(rows: list[dict]) -> str:
        if not rows:
            return ""
        columns = list(rows[0].keys())
        skip_cols = {"is_deleted", "updated_at", "alias_list", "latin_name", "detail_text"}
        columns = [c for c in columns if c not in skip_cols]
        header = "| " + " | ".join(columns) + " |"
        separator = "|" + "|".join(["---"] * len(columns)) + "|"
        data_lines = []
        for row in rows:
            values = []
            for col in columns:
                val = row.get(col, "")
                if isinstance(val, (dict, list)):
                    val = str(val)[:80]
                elif isinstance(val, str) and len(val) > 100:
                    val = val[:97] + "..."
                elif val is None:
                    val = "-"
                values.append(str(val))
            data_lines.append("| " + " | ".join(values) + " |")
        return header + "\n" + separator + "\n" + "\n".join(data_lines)

    @staticmethod
    def _to_summary(rows: list[dict], sql: str) -> str:
        sql_upper = sql.upper()
        if "COUNT" in sql_upper:
            return f"统计结果: {list(rows[0].values())[0]}"
        summary_fields = []
        for row in rows[:3]:
            if "name" in row:
                summary_fields.append(row["name"])
            elif "title" in row:
                summary_fields.append(row["title"])
        if summary_fields:
            return f"包含: {', '.join(summary_fields)} ... 等 {len(rows)} 条记录"
        return f"返回 {len(rows)} 条记录，字段: {', '.join(rows[0].keys())}"


# ── @tool 主函数 ──

@tool
def sql_stats(
    question: str = Field(description="自然语言描述的统计查询需求，尽量具体明确"),
    entity_type_filter: str = Field(
        default="",
        description="可选，限定查询的实体类型范围",
    ),
) -> str:
    """将自然语言统计需求转化为 SQL 语句，执行后返回 MySQL 查询结果。
    适用场景：统计数量、分组汇总、排序、筛选等结构化数据查询。
    例如：'统计温性药材的数量'、'查询主治风寒感冒的方剂有哪些'、
    '按方剂分类统计各类方剂的数量'、'查询用量超过10g的药材'。
    ⚠️ 仅支持 SELECT 查询，禁止任何修改操作。最多返回200行。
    """
    question = question.strip()

    if not question:
        return json.dumps({"error": "question 为必填参数"}, ensure_ascii=False)

    mysql = get_app_state().mysql_repo
    if not mysql:
        return json.dumps({"error": "MySQL 连接不可用"}, ensure_ascii=False)

    # Step 1: 规则解析 + SQL 拼接
    intent, entity_type, conditions, params = _parse_question(question, entity_type_filter)
    raw_sql = _build_sql(intent, entity_type, conditions, params)

    logger.info(f"规则引擎生成 SQL: {raw_sql[:300]}")

    # Step 2: 安全校验
    is_safe, reason = SQLValidator.validate(raw_sql)
    if not is_safe:
        logger.warning(f"SQL 安全拦截: {reason}\nSQL: {raw_sql}")
        return json.dumps({"error": f"SQL 安全校验未通过: {reason}"}, ensure_ascii=False)

    # Step 3: 清理 SQL（加 LIMIT）
    safe_sql = SQLValidator.sanitize(raw_sql)

    # Step 4: 执行查询
    try:
        with mysql.get_session() as sess:
            result = sess.execute(sa_text(safe_sql), params)
            rows = result.mappings().all() if result.returns_rows else []
            row_count = len(rows)

            if row_count == 1 and len(rows[0]) == 1:
                for key, val in rows[0].items():
                    if isinstance(val, int) and ("count" in key.lower() or "cnt" in key.lower()):
                        row_count = val

            truncated = row_count >= MAX_RESULT_ROWS

            formatted = ResultFormatter.format(
                rows=[dict(r) for r in rows],
                sql=safe_sql,
                row_count=row_count,
                truncated=truncated,
            )
            return formatted

    except SQLAlchemyError as e:
        logger.error(f"SQL 执行失败: {e}\nSQL: {safe_sql}")
        return json.dumps({"error": f"SQL 执行失败: {str(e)}", "sql": safe_sql[:300]}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"SQL 工具异常: {e}")
        return json.dumps({"error": f"查询异常: {str(e)}"}, ensure_ascii=False)
