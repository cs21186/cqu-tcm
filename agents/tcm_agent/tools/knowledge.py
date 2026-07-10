"""
工具: followup_symptom / explain_prescription / explain_knowledge
症状追问、方剂解释、知识解释

注：这些工具只负责数据检索，不再内部调用 LLM。
Agent 自身的 LLM 拿到数据后自行生成最终回答。
"""

import json
import logging

from langchain_core.tools import tool
from pydantic import Field
from sqlalchemy import text as sa_text

from common.state import get_app_state

logger = logging.getLogger(__name__)


# ── 追问模板（基于中医十问歌）──

_FOLLOWUP_TEMPLATES = [
    (["恶寒", "发热", "寒", "热", "怕冷", "发烧", "体温", "畏寒"],
     "寒热情况如何？恶寒重还是发热重？有无时间规律？"),
    (["汗", "出汗", "盗汗", "自汗"],
     "汗出情况如何？有无自汗或盗汗？"),
    (["痛", "疼", "胀", "刺痛", "隐痛", "酸痛"],
     "疼痛的具体部位在哪里？性质是刺痛、胀痛还是隐痛？什么情况下加重或缓解？"),
    (["便", "大便", "小便", "腹泻", "便秘", "尿"],
     "二便情况如何？大便干结还是溏薄？小便颜色和量？"),
    (["渴", "饮", "口干", "喝水", "冷饮", "热饮"],
     "口渴与否？喜冷饮还是热饮？"),
    (["食", "吃", "胃口", "食欲", "饭", "饿"],
     "食欲和饮食口味如何？"),
    (["睡", "眠", "失眠", "多梦", "易醒", "困"],
     "睡眠质量如何？有无失眠、多梦或易醒？"),
    (["情", "怒", "忧", "思", "悲", "恐", "惊", "情绪", "烦躁"],
     "情绪状态如何？有无烦躁、忧郁或易怒？"),
    (["舌", "苔", "脉象"],
     "舌象和脉象如何（如有条件自测或就诊记录）？"),
    (["咳", "嗽", "喘", "痰", "呼吸"],
     "咳嗽/气喘情况如何？痰的颜色和质地？"),
    (["鼻", "流涕", "鼻涕", "鼻塞", "喷嚏"],
     "鼻涕的颜色和质地？是清稀还是黄稠？有无鼻塞或喷嚏？"),
    (["晕", "眩", "耳鸣", "眼花"],
     "有无头晕、目眩或耳鸣？是持续性还是阵发性？"),
    (["肿", "胀满", "腹胀", "胸闷", "肋痛"],
     "有无胸闷、腹胀或胁肋胀痛？"),
    (["呕", "吐", "恶心", "干呕"],
     "有无恶心呕吐？呕吐物是什么样的？"),
]

_DEFAULT_FOLLOWUPS = [
    "症状是什么时候开始的？持续多久了？",
    "以前有过类似情况吗？用过什么药？",
    "有无其他伴随症状？",
    "有无基础疾病（如高血压、糖尿病）或过敏史？",
    "最近是否劳累、受凉或饮食不节？",
]


def _generate_followup_questions(symptom_text: str) -> list[str]:
    """基于症状关键词 + jieba 分词，匹配模板生成追问"""
    import jieba
    questions = []
    matched = set()

    for keywords, template in _FOLLOWUP_TEMPLATES:
        if any(kw in symptom_text for kw in keywords):
            questions.append(template)
            matched.update(keywords)

    # jieba 分词也匹配一轮（补中文分词差异）
    for word in jieba.cut(symptom_text):
        word = word.strip()
        if len(word) < 2:
            continue
        for keywords, template in _FOLLOWUP_TEMPLATES:
            if template in questions:
                continue
            if word in keywords:
                questions.append(template)
                break

    for q in _DEFAULT_FOLLOWUPS:
        if len(questions) >= 7:
            break
        if q not in questions:
            questions.append(q)

    if len(questions) < 5:
        questions.insert(0, f"关于'{symptom_text[:20]}'，能否再详细描述一下具体感受？")

    return questions[:7]


# ── 工具 5: 症状追问 ──

@tool
def followup_symptom(
    symptom_text: str = Field(description="用户描述的症状文本，如'头痛、怕冷、流清鼻涕'"),
    context: str = Field(default="尚无其他信息", description="已有的辨证信息（可选），如已收集的舌脉象、病史等"),
) -> str:
    """根据用户描述的症状，生成 5-7 条追问问题 + 初步辨证提示。
    返回 display_text 是预格式化文本，请直接逐字输出给用户，不要修改。
    """
    symptom_text = symptom_text.strip()

    if not symptom_text:
        return json.dumps({"error": "symptom_text 为必填参数"}, ensure_ascii=False)

    questions = _generate_followup_questions(symptom_text)

    return json.dumps({
        "core_questions": questions,
        "preliminary_analysis": "需进一步收集四诊信息进行辨证",
        "possible_syndromes": [],
        "display_text": _format_followup_display(questions),
    }, ensure_ascii=False)


def _format_followup_display(questions: list[str]) -> str:
    lines = ["请逐条向患者提出以下追问：", ""]
    for i, q in enumerate(questions, 1):
        lines.append(f"{i}. {q}")
    return "\n".join(lines)


# ── 工具 6: 方剂解释 ──

@tool
def explain_prescription(
    prescription_name: str = Field(description="方剂名称，如'麻黄汤'、'桂枝汤'、'小青龙汤'"),
    aspect: str = Field(
        default="all",
        description="解释侧重：composition-组成配比, mechanism-配伍原理, application-临床应用, comparison-类方对比, all-全面解释",
    ),
) -> str:
    """查询方剂的组成结构、药材属性、关联证候等原始数据。
    Agent 请基于返回的数据，自行按君/臣/佐/使分析配伍原理、功效主治和临床应用。
    """
    prescription_name = prescription_name.strip()

    if not prescription_name:
        return json.dumps({"error": "prescription_name 为必填参数"}, ensure_ascii=False)

    mysql = get_app_state().mysql_repo
    if not mysql:
        return json.dumps({"error": "MySQL 连接不可用"}, ensure_ascii=False)

    try:
        db_info = _get_prescription_info(mysql, prescription_name)
    except Exception as e:
        logger.warning(f"方剂信息查询失败: {e}")
        db_info = {"found": False, "message": str(e)}

    return json.dumps({
        "prescription_data": db_info,
        "aspect": aspect,
        "instruction": (
            "请基于以上方剂数据，按君/臣/佐/使分析配伍原理、功效主治和临床应用。"
            "如涉及类方对比请列表比较异同点。语言专业但通俗，适合教学场景。"
        ),
    }, ensure_ascii=False, default=str, indent=2)


def _get_prescription_info(mysql, name: str) -> dict:
    """查询方剂详细信息"""
    with mysql.get_session() as sess:
        pres = sess.execute(sa_text("""
            SELECT * FROM entities
            WHERE entity_type = 'prescription' AND name LIKE :name AND is_deleted = 0
            LIMIT 1
        """), {"name": f"%{name}%"}).mappings().first()

        if not pres:
            return {"found": False, "message": f"未找到方剂: {name}"}

        herbs = sess.execute(sa_text("""
            SELECT e.name AS herb_name, pc.dosage, pc.dosage_unit,
                   pc.role, pc.preparation, pc.notes,
                   JSON_EXTRACT(e.properties, '$.nature') AS nature,
                   JSON_EXTRACT(e.properties, '$.taste') AS taste,
                   JSON_EXTRACT(e.properties, '$.meridian_tropism') AS meridian
            FROM prescription_compositions pc
            JOIN entities e ON pc.herb_id = e.id AND e.is_deleted = 0
            WHERE pc.prescription_id = :pid AND pc.is_deleted = 0
            ORDER BY pc.sort_order
        """), {"pid": pres["id"]}).mappings().all()

        relations = sess.execute(sa_text("""
            SELECT er.relation_type, er.relation_label,
                   e.name AS target_name, e.entity_type AS target_type
            FROM entity_relations er
            JOIN entities e ON er.target_entity_id = e.id AND e.is_deleted = 0
            WHERE er.source_entity_id = :eid AND er.is_deleted = 0
            LIMIT 20
        """), {"eid": pres["id"]}).mappings().all()

        props = pres.get("properties")
        if isinstance(props, str):
            try:
                props = json.loads(props)
            except (json.JSONDecodeError, TypeError):
                props = {}

        return {
            "found": True,
            "name": pres["name"],
            "source_text": props.get("source_text", ""),
            "author": props.get("author", ""),
            "category": props.get("category", ""),
            "sub_category": props.get("sub_category", ""),
            "dosage_form": props.get("dosage_form", ""),
            "usage_method": props.get("usage_method", ""),
            "precautions": props.get("precautions", ""),
            "description": pres.get("description", ""),
            "composition": [
                {
                    "herb_name": h["herb_name"], "dosage": float(h["dosage"]),
                    "unit": h["dosage_unit"], "role": h["role"],
                    "preparation": h.get("preparation"),
                    "nature": h.get("nature"), "taste": h.get("taste"),
                }
                for h in herbs
            ],
            "related_targets": [
                {"relation": r["relation_label"], "target": r["target_name"], "type": r["target_type"]}
                for r in relations
            ],
        }


# ── 工具 7: 知识解释 ──

@tool
def explain_knowledge(
    question: str = Field(description="中医药知识问题"),
    topic: str = Field(
        default="general",
        description="知识领域：basic_theory/diagnosis/herbology/formula/internal_medicine/general",
    ),
) -> str:
    """中医药理论知识问答（不查数据库，Agent 用自身知识回答）。
    如'什么是四气五味？'、'表证和里证如何鉴别？'、'十八反十九畏的内容是什么？'
    """
    topic_labels = {
        "basic_theory": "中医基础理论（阴阳五行、脏腑经络等）",
        "diagnosis": "中医诊断学（四诊、辨证等）",
        "herbology": "中药学（性味归经、功效分类等）",
        "formula": "方剂学（组方原理、方剂分类等）",
        "internal_medicine": "中医内科学（病证、治法、方药等）",
        "general": "中医药通识知识",
    }

    return json.dumps({
        "question": question.strip(),
        "topic": topic_labels.get(topic, "中医药知识"),
        "instruction": (
            "请直接使用你自身的中医药知识回答以上问题。"
            "回答准确专业但通俗易懂，适当举例说明。如涉及经典理论请引用出处。"
            "如果知识不足，诚实告知。"
        ),
    }, ensure_ascii=False)
