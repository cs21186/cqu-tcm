"""
Agent API 路由

  GET  /api/v1/agent/chat/stream   Agent 流式对话 (SSE)
  POST /api/v1/agent/tool/test     单独测试某个工具
"""

import json
import time
import logging
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from typing import Optional

from agents.tcm_agent.schemas import ToolTestRequest
from agents.tcm_agent.engine import AgentEngine
from common.state import get_app_state
from api.response import success, error, bad_request

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/agent", tags=["诊疗教学Agent"])


def get_agent_engine() -> AgentEngine:
    return get_app_state().agent_engine


@router.get("/chat/stream", summary="Agent 流式对话 (SSE)")
async def agent_chat_stream(
    question: str = Query(..., min_length=1, max_length=3000, description="用户问题"),
    session_id: Optional[str] = Query(None, description="会话ID"),
    max_rounds: int = Query(5, ge=1, le=10, description="最大工具轮次"),
    engine: AgentEngine = Depends(get_agent_engine),
):
    """
    Agent 流式对话，通过 Server-Sent Events 实时推送。

    事件流：
      thought     — 正在分析第 N 轮...
      tool_call   — 调用工具（工具名 + 参数）
      tool_result — 工具返回结果预览
      answer_chunk — 回答文本逐字输出
      done        — 完成（含 session_id 和统计）
      error       — 异常信息
    """
    # 调整配置
    engine.config.max_tool_rounds = max_rounds

    # 日志会话
    log_sid = None
    full_answer = ""
    tool_calls_log = []

    async def event_generator():
        nonlocal log_sid, full_answer, tool_calls_log
        try:
            async for event in engine.run(
                user_input=question,
                session_id=session_id,
            ):
                if event.type == 'answer_chunk':
                    full_answer += str(event.data)
                elif event.type == 'tool_call':
                    tool_calls_log.append(event.data.get('tool_name', ''))
                elif event.type == 'done' and event.data:
                    log_sid = event.data.get('session_id')
                event_data = json.dumps(event.data, ensure_ascii=False)
                yield f"event: {event.type}\ndata: {event_data}\n\n"

            # 记录日志
            try:
                clog = get_app_state().chat_logger
                if clog and full_answer:
                    mysql_sid = clog.create_session(session_type="agent", title=question)
                    clog.log_message(mysql_sid, "user", question)
                    clog.log_message(mysql_sid, "assistant", full_answer,
                                    tool_calls=str(tool_calls_log)[:2000])
            except Exception:
                pass
        except Exception as ex:
            logger.error(f"流式对话异常: {ex}")
            yield f"event: error\ndata: {json.dumps({'message': str(ex)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# 工具测试

@router.post("/tool/test", summary="单独测试工具")
async def test_tool(
    request: ToolTestRequest,
    engine: AgentEngine = Depends(get_agent_engine),
):
    """
    单独测试某个工具函数（不经过 ReAct 循环）。

    用于：
    - 调试工具实现
    - 验证 SQL 安全校验
    - 检查工具返回格式
    """
    tool_name = request.tool_name
    if tool_name not in engine.dispatcher.get_tool_names():
        return bad_request(f"未知工具: {tool_name}，可用: {engine.dispatcher.get_tool_names()}")

    start = time.time()
    try:
        result = engine.dispatcher.dispatch(tool_name, request.arguments)
        elapsed = (time.time() - start) * 1000
        return success({
            "tool_name": tool_name,
            "arguments": request.arguments,
            "result": result,
            "execution_time_ms": round(elapsed, 2),
        })
    except Exception as e:
        elapsed = (time.time() - start) * 1000
        return error(f"工具执行失败: {e}", code=500)


