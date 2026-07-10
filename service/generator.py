"""
答案生成器 — LangChain LCEL 链式生成 + 流式输出 + 引用标注

核心职责：
1. 将检索上下文通过 ChatPromptTemplate 组装为结构化 Prompt
2. 通过 LCEL chain.astream() 流式调用 LLM 生成回答
3. 后处理：提取引用标注、关联实体、推荐追问
"""

import logging
from typing import AsyncGenerator

from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from langchain_core.messages import HumanMessage, AIMessage

from core.llm.llm_client import LLMClient
from config.prompt_config import (
    RAG_PROMPT,
    FOLLOWUP_PROMPT_TEMPLATE,
    format_graph_context,
    format_text_context,
)

logger = logging.getLogger(__name__)


class AnswerGenerator:
    """
    答案生成器 — 基于 LangChain LCEL 链。

    用法：
        gen = AnswerGenerator(llm_client)
        async for event in gen.generate_stream("麻黄汤的组成", merged_context):
            print(event["type"], event["data"])
    """

    def __init__(self, llm_client: LLMClient):
        # 创建 ChatOpenAI（复用原有配置）
        self.chat_model = ChatOpenAI(
            base_url=llm_client.api_base,
            api_key=llm_client.api_key,
            model=llm_client.chat_model,
            temperature=0.3,
        )

        # 主回答链：prompt → llm → 字符串
        self.answer_chain = RAG_PROMPT | self.chat_model | StrOutputParser()

        # 追问链：prompt → llm → JSON
        self.followup_chain = FOLLOWUP_PROMPT_TEMPLATE | self.chat_model | JsonOutputParser()

    # ── 流式生成 ──

    async def generate_stream(
        self,
        query: str,
        merged_context: dict,
        chat_history: list[dict] = None,
    ) -> AsyncGenerator[dict, None]:
        """流式生成回答（SSE 友好），事件格式不变。"""
        # 格式化上下文
        graph_ctx = format_graph_context(
            entities=merged_context.get("entities", []),
            relations=merged_context.get("relations", []),
            paths=merged_context.get("paths", []),
        )
        text_ctx = format_text_context(
            chunks=merged_context.get("chunks", []),
        )

        # 转换 chat_history dict → LangChain messages
        history_msgs = self._convert_history(chat_history)

        # 流式输出正文（LCEL astream）
        full_answer = ""
        try:
            async for chunk in self.answer_chain.astream({
                "graph_context": graph_ctx,
                "text_context": text_ctx,
                "question": query,
                "chat_history": history_msgs,
            }):
                full_answer += chunk
                yield {"type": "chunk", "data": chunk}

        except Exception as e:
            logger.error(f"流式生成失败: {e}")
            yield {"type": "error", "data": str(e)}
            return

        # 发送引用和实体（逻辑不变）
        citations = self._extract_citations(merged_context)
        yield {"type": "citation", "data": citations}

        entities = merged_context.get("entities", [])[:10]
        yield {"type": "entity", "data": [
            {"id": e["id"], "name": e["name"], "type": e["type"]} for e in entities
        ]}

        # 生成追问建议（通过 LCEL followup 链）
        try:
            entities_str = ", ".join(
                e.get("name", "") + "(" + e.get("type", "") + ")" for e in entities[:10]
            )
            followup_result = await self.followup_chain.ainvoke({
                "question": query,
                "answer_summary": full_answer[:300],
                "related_entities": entities_str or "无",
            })
            if isinstance(followup_result, list):
                yield {"type": "followup", "data": followup_result[:5]}
            elif isinstance(followup_result, dict):
                # JsonOutputParser 可能返回 dict，尝试提取数组
                vals = [v for v in followup_result.values() if isinstance(v, list)]
                if vals:
                    yield {"type": "followup", "data": vals[0][:5]}
        except Exception as e:
            logger.warning(f"追问生成失败: {e}")

        yield {"type": "done", "data": {"full_answer": full_answer}}

    # ── 引用提取 ──

    def _extract_citations(self, merged_context: dict) -> list[dict]:
        """从上下文提取引用信息。"""
        citations = []
        for chunk in merged_context.get("chunks", []):
            text = chunk.get("chunk_text", "")
            preview = text[:120] + "..." if len(text) > 120 else text
            citations.append({
                "chunk_id": chunk.get("id"),
                "source": chunk.get("source", ""),
                "page": chunk.get("page", ""),
                "doc_type": chunk.get("doc_type", ""),
                "text_preview": preview,
                "similarity": chunk.get("similarity", 0),
            })
        return citations

    # ── 辅助方法 ──

    @staticmethod
    def _convert_history(chat_history: list[dict] | None) -> list:
        """将 {role, content} dict 列表转为 LangChain BaseMessage 列表"""
        if not chat_history:
            return []
        messages = []
        for m in chat_history[-6:]:  # 最近 6 条
            if m.get("role") == "user":
                messages.append(HumanMessage(content=m["content"]))
            elif m.get("role") == "assistant":
                messages.append(AIMessage(content=m["content"]))
        return messages
