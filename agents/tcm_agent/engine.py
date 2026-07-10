"""
Agent 核心调度引擎 — 基于 LangGraph create_react_agent

核心流程：
1. create_react_agent + state_modifier（系统提示词）+ MemorySaver（自动记忆）
2. LLM 自动判断是否需要调用工具 → 自动执行 → 自动循环
3. 全程通过 astream_events(v2) 实时推送 SSE 事件

支持：多轮对话、工具链式调用、SSE 流式输出、最大轮次控制
"""

import logging
import time
import uuid
from typing import Optional, Any, AsyncGenerator
from dataclasses import dataclass, field

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage

from agents.tcm_agent.tools.registry import ToolDispatcher, ALL_TOOLS
from agents.tcm_agent.prompts import build_system_prompt

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """Agent 配置"""
    max_tool_rounds: int = 2          # 最大工具调用轮次
    temperature: float = 0.3          # LLM 温度
    max_tokens: int = 2048            # 最大输出 token
    stream: bool = True               # 是否流式输出


@dataclass
class AgentEvent:
    """Agent 执行事件（SSE 推送）"""
    type: str                         # thought / tool_call / tool_result / answer_chunk / done / error
    data: Any
    round_num: int = 0
    timestamp: float = field(default_factory=time.time)


class AgentEngine:
    """
    LangGraph Agent 核心引擎。

    用法：
        engine = AgentEngine(llm_client, tool_dispatcher)
        async for event in engine.run("统计温性药材的数量"):
            print(event.type, event.data)
    """

    def __init__(
        self,
        llm_client,
        tool_dispatcher: ToolDispatcher,
        config: AgentConfig = None,
    ):
        self.llm_client = llm_client
        self.dispatcher = tool_dispatcher
        self.config = config or AgentConfig()

        # ChatOpenAI（复用原有配置）
        self.chat_model = ChatOpenAI(
            base_url=llm_client.api_base,
            api_key=llm_client.api_key,
            model=llm_client.chat_model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        # LangGraph ReAct Agent
        # prompt → 自动注入系统提示词，无需手动拼 SystemMessage
        # checkpointer=MemorySaver → 自动以 thread_id 持久化对话，无需手动 add_message
        self.agent = create_react_agent(
            model=self.chat_model,
            tools=ALL_TOOLS,
            prompt=build_system_prompt(),
            checkpointer=MemorySaver(),
        )

        # 统计
        self.total_tool_calls = 0
        self.total_sessions = 0

    async def run(
        self,
        user_input: str,
        session_id: Optional[str] = None,
    ) -> AsyncGenerator[AgentEvent, None]:
        """
        ReAct 执行循环（异步生成器 → SSE）。

        Args:
            user_input: 用户输入
            session_id: 会话 ID（None 则自动创建；复用 thread_id 实现多轮对话）

        Yields:
            AgentEvent: 每个步骤的事件
        """
        if not session_id:
            session_id = str(uuid.uuid4())[:8]
            self.total_sessions += 1

        # LangGraph config：thread_id = 会话 ID，MemorySaver 自动管理历史
        recursion_limit = max(self.config.max_tool_rounds * 2 + 2, 4)
        langgraph_config = {
            "configurable": {"thread_id": session_id},
            "recursion_limit": recursion_limit,
        }

        full_answer = ""
        tool_calls_this_run = 0

        try:
            async for event in self.agent.astream_events(
                {"messages": [HumanMessage(content=user_input)]},
                config=langgraph_config,
                version="v2",
            ):
                event_type = event.get("event", "")

                if event_type == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        content = chunk.content
                        if isinstance(content, str):
                            full_answer += content
                            yield AgentEvent(type="answer_chunk", data=content)

                elif event_type == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    tool_input = event.get("data", {}).get("input", {})
                    self.total_tool_calls += 1
                    tool_calls_this_run += 1
                    yield AgentEvent(
                        type="tool_call",
                        data={"tool_name": tool_name, "arguments": tool_input},
                    )

                elif event_type == "on_tool_end":
                    tool_name = event.get("name", "unknown")
                    output = event.get("data", {}).get("output", "")
                    # ToolMessage 需要提取 .content，纯字符串直接使用
                    if hasattr(output, "content"):
                        output_text = output.content
                    elif isinstance(output, str):
                        output_text = output
                    else:
                        output_text = str(output)
                    yield AgentEvent(
                        type="tool_result",
                        data={"tool_name": tool_name, "result": output_text[:500]},
                    )

        except Exception as e:
            logger.error(f"Agent 执行异常: {e}")
            yield AgentEvent(type="error", data=str(e))
            return

        yield AgentEvent(
            type="done",
            data={
                "session_id": session_id,
                "total_tool_calls": tool_calls_this_run,
                "answer": full_answer,
            },
        )
