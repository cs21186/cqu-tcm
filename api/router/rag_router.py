"""
RAG API 路由

  GET  /api/v1/rag/ask/stream           RAG 流式问答 (SSE)
  POST /api/v1/rag/documents/ingest     文档入库
  POST /api/v1/rag/entity-link          实体链接
"""

import os
import tempfile
import logging
import json
from fastapi import APIRouter, Depends, Query, UploadFile, File, Form
from fastapi.responses import StreamingResponse

from schemas.rag import EntityLinkRequest
from service.rag_service import RAGService
from common.state import get_app_state
from config.security import require_admin
from api.response import success, error, bad_request

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/rag", tags=["RAG 知识问答"])


def get_rag_service() -> RAGService:
    """获取 RAG 服务实例"""
    return get_app_state().rag_service


@router.get("/ask/stream", summary="流式 RAG 问答 (SSE)")
async def rag_ask_stream(
    question: str = Query(..., min_length=1, max_length=2000, description="用户问题"),
    vector_top_k: int = Query(5, ge=1, le=20),
    graph_depth: int = Query(1, ge=1, le=3),
    session_id: int = Query(None),
    service: RAGService = Depends(get_rag_service),
):
    log_sid = session_id
    full_answer = ""
    if not log_sid:
        try:
            clog = get_app_state().chat_logger
            if clog: log_sid = clog.create_session(session_type="qa", title=question)
        except: pass

    async def event_generator():
        nonlocal full_answer, log_sid
        try:
            async for event in service.ask_stream(
                question=question,
                vector_top_k=vector_top_k,
                graph_depth=graph_depth,
            ):
                if event['type'] == 'chunk':
                    full_answer += event['data']
                elif event['type'] == 'done':
                    event['data']['session_id'] = log_sid
                yield f"event: {event['type']}\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n"

            # 记录日志
            try:
                clog = get_app_state().chat_logger
                if clog and log_sid:
                    clog.log_message(log_sid, "user", question)
                    clog.log_message(log_sid, "assistant", full_answer)
            except: pass
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# 文档入库

@router.post("/documents/ingest", summary="文档入库")
async def ingest_document(
    file: UploadFile = File(..., description="文档文件 (.txt/.pdf/.docx)"),
    doc_type: str = Form("textbook", description="文档类型"),
    service: RAGService = Depends(get_rag_service),
    user: dict = Depends(require_admin),
):
    """
    上传文档并自动入库（文本分割 → 实体链接 → 向量化 → Milvus 存储）。

    支持的格式: .txt / .pdf / .docx

    处理流程：
    1. 加载文档（LangChain Loaders）
    2. 递归字符分割（chunk_size=500, overlap=100）
    3. 实体链接（Trie 词典匹配）
    4. Embedding 向量化
    5. 写入 Milvus Lite
    6. MySQL 记录元数据
    """
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".txt", ".pdf", ".docx"):
        return bad_request(f"不支持的文件格式: {ext}，仅支持 .txt / .pdf / .docx")

    # 保存到临时文件
    upload_dir = os.path.join(tempfile.gettempdir(), "tcm_rag_uploads")
    os.makedirs(upload_dir, exist_ok=True)
    temp_path = os.path.join(upload_dir, f"upload_{os.getpid()}_{file.filename}")

    try:
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)

        result = service.ingest_document(
            file_path=temp_path,
            doc_type=doc_type,
        )
        return success(result, msg=f"入库完成: {result['total_chunks']} 个文本片段")

    except Exception as e:
        logger.error(f"文档入库失败: {e}")
        return error(f"入库失败: {e}", code=500)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


# 实体链接

@router.post("/entity-link", summary="实体链接分析")
async def entity_link(
    request: EntityLinkRequest,
    service: RAGService = Depends(get_rag_service),
):
    try:
        linker = service.entity_linker
        if not linker.is_loaded:
            return bad_request("实体索引未加载")
        result = linker.link(request.text)
        return success(result)
    except Exception as e:
        return error(f"实体链接失败: {e}", code=500)
