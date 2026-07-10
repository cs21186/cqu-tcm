"""RAG 系统提示词模板 — 基于 LangChain ChatPromptTemplate"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

RAG_SYSTEM_PROMPT = """你是一位资深的中医药专家助手，精通中医基础理论、中药学、方剂学和临床辨证。

1. **严格基于上下文**：只根据下方的参考资料回答问题，资料不足时明确告知用户。
2. **简洁直接**：直接回答，不需要标注引用来源。
3. **结构清晰**：分为核心回答、详细分析、注意事项三个部分。"""

CONTEXT_TEMPLATE = """## 参考资料

### 知识图谱证据
{graph_context}

### 教材/文献片段
{text_context}

---

## 用户问题
{question}

请基于以上资料回答用户问题。"""

FOLLOWUP_PROMPT = """基于用户的问题和你的回答，生成 3-5 个追问建议。

只能基于下面的关联实体生成追问，如果关联实体为空则返回空数组 []。

## 关联实体
{related_entities}

## 用户问题
{question}

## 你的回答摘要
{answer_summary}

返回 JSON 数组：["追问1", "追问2", ...]"""


# ── LangChain ChatPromptTemplate ──

RAG_PROMPT = ChatPromptTemplate.from_messages([
    ("system", RAG_SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="chat_history", optional=True),
    ("human", CONTEXT_TEMPLATE),
])

FOLLOWUP_PROMPT_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system", "你是中医药教学助手，生成追问建议。只返回 JSON 数组格式。"),
    ("human", FOLLOWUP_PROMPT),
])


# ── 辅助函数（纯文本格式化，不需要 LangChain）──

def format_graph_context(entities: list[dict], relations: list[dict],
                         paths: list[str] = None) -> str:
    """格式化图谱检索结果为上下文文本"""
    lines = []
    type_names = {"herb": "药材", "prescription": "方剂", "symptom": "症状",
                  "syndrome": "证候", "effect": "功效", "contraindication": "禁忌",
                  "literature": "文献"}
    if entities:
        lines.append("**相关实体：**")
        for e in entities[:15]:
            tname = type_names.get(e.get("type", ""), e.get("type", ""))
            desc = e.get("description", "")
            desc_str = f" — {desc[:80]}" if desc else ""
            lines.append(f"- [{tname}] {e['name']}{desc_str}")
    if relations:
        lines.append("\n**实体间关系：**")
        for r in relations[:20]:
            lines.append(f"- {r['source']} ─[{r['label']}]→ {r['target']}")
    if paths:
        lines.append("\n**关联路径：**")
        for p in paths[:10]:
            lines.append(f"- {p}")
    return "\n".join(lines) if lines else ""


def format_text_context(chunks: list[dict]) -> str:
    """格式化文本检索结果为上下文文本"""
    return "\n\n".join(c.get("chunk_text", "") for c in chunks)


