"""
工具注册中心 — 基于 LangChain @tool 的工具管理

所有工具通过 @tool 装饰器定义，自动生成 JSON Schema。
ToolDispatcher 保留用于 POST /tool/test 接口兼容。
"""

import logging
import traceback

from langchain_core.tools import BaseTool

from agents.tcm_agent.tools.entity import query_entity
from agents.tcm_agent.tools.sql import sql_stats
from agents.tcm_agent.tools.case import search_cases
from agents.tcm_agent.tools.literature import search_literature
from agents.tcm_agent.tools.knowledge import followup_symptom, explain_prescription, explain_knowledge
from agents.tcm_agent.tools.knowledge_search import search_knowledge

logger = logging.getLogger(__name__)

# ── 全部工具列表（供 create_react_agent 使用）──

ALL_TOOLS: list[BaseTool] = [
    query_entity,
    sql_stats,
    search_cases,
    search_literature,
    followup_symptom,
    explain_prescription,
    explain_knowledge,
    search_knowledge,
]


# ── ToolDispatcher（向后兼容 POST /tool/test）──

class ToolDispatcher:
    """
    工具分发器 — 根据 tool_name 路由到对应的 LangChain tool。

    用法：
        dispatcher = ToolDispatcher()
        result = dispatcher.dispatch("query_entity", {"entity_name": "麻黄"})
    """

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register_all(self) -> None:
        """从 ALL_TOOLS 自动注册全部工具"""
        for t in ALL_TOOLS:
            self._tools[t.name] = t
            logger.debug(f"工具已注册: {t.name}")
        logger.info(f"已注册 {len(self._tools)} 个工具: {list(self._tools.keys())}")

    def dispatch(self, tool_name: str, arguments: dict) -> str:
        """
        分发执行工具。

        Args:
            tool_name: 工具名称
            arguments: 工具参数字典

        Returns:
            str: 工具执行结果（JSON 字符串或 Markdown 文本）
        """
        tool = self._tools.get(tool_name)
        if not tool:
            return f'{{"error": "未知工具: {tool_name}"}}'

        try:
            result = tool.invoke(arguments)
            return result
        except Exception as e:
            logger.error(f"工具执行失败 [{tool_name}]: {e}")
            traceback.print_exc()
            return f'{{"error": "工具执行失败: {str(e)}"}}'

    def get_tool_names(self) -> list[str]:
        """获取所有工具名称"""
        return [t.name for t in ALL_TOOLS]
