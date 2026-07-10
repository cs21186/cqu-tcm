"""
对话日志 / 操作日志 API

接口：
  GET    /api/v1/logs/sessions             会话列表
  GET    /api/v1/logs/sessions/{id}        会话详情（含消息）
  DELETE /api/v1/logs/sessions             批量删除会话
  GET    /api/v1/logs/sessions/stats       会话统计
  GET    /api/v1/logs/messages             消息列表（按会话）
  GET    /api/v1/logs/operations           操作日志列表
  GET    /api/v1/logs/operations/stats     操作日志统计
  GET    /api/v1/logs/imports              导入日志
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from typing import Optional

from db.session import get_db
from config.security import get_current_user, get_optional_user
from service.chat_log_service import (
    ChatSessionService, ChatMessageService,
    OperationLogService, ImportLogService,
)
from schemas.chat_log import (
    ChatSessionQuery, ChatSessionItem, ChatSessionDetail,
    ChatMessageItem, DeleteSession, OperationLogItem,
)
from api.response import success, fail, paginated, deleted, not_found

router = APIRouter(prefix="/api/v1/logs", tags=["日志管理"])


def get_session_svc(db: Session = Depends(get_db)) -> ChatSessionService:
    return ChatSessionService(db)


def get_message_svc(db: Session = Depends(get_db)) -> ChatMessageService:
    return ChatMessageService(db)


def get_oplog_svc(db: Session = Depends(get_db)) -> OperationLogService:
    return OperationLogService(db)


def get_import_svc(db: Session = Depends(get_db)) -> ImportLogService:
    return ImportLogService(db)


# ── 会话管理 ──

@router.get("/sessions", summary="会话列表")
async def list_sessions(
    user_id: Optional[int] = Query(None),
    session_type: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    svc: ChatSessionService = Depends(get_session_svc),
    current_user: dict = Depends(get_optional_user),
):
    """分页查询对话会话（管理员看全部，用户只看自己的）"""
    filters = {}
    # 非管理员只能看自己的
    if current_user and current_user.get("role") != "admin":
        filters["user_id"] = current_user["user_id"]
    elif user_id:
        filters["user_id"] = user_id
    if session_type:  filters["session_type"] = session_type
    items, total = svc.paginate(
        page=page, page_size=page_size,
        filters=filters, keyword=keyword,
        order_by="created_at", order_desc=True,
    )

    # 批量补充用户名
    user_ids = list(set(it.user_id for it in items if it.user_id))
    user_map = {}
    if user_ids:
        rows = svc.db.execute(
            text(f"SELECT id, username FROM users WHERE id IN ({','.join(map(str, user_ids))})")
        ).fetchall()
        user_map = {r[0]: r[1] for r in rows}

    result = []
    for it in items:
        d = ChatSessionItem.from_orm_obj(it).model_dump()
        d["username"] = user_map.get(it.user_id, "")
        result.append(d)

    return paginated(result, total, page, page_size)


@router.get("/sessions/stats", summary="会话统计")
async def session_stats(svc: ChatSessionService = Depends(get_session_svc)):
    """按类型统计会话数量"""
    return success(svc.get_stats_by_type())


@router.get("/sessions/users", summary="用户会话汇总")
async def user_summary(svc: ChatSessionService = Depends(get_session_svc)):
    """返回按用户分组的会话统计"""
    rows = svc.db.execute(text("""
        SELECT cs.user_id, COALESCE(u.username, '游客') AS username,
               COUNT(cs.id) AS session_count,
               SUM(cs.message_count) AS total_messages,
               MAX(cs.created_at) AS last_active
        FROM chat_sessions cs
        LEFT JOIN users u ON cs.user_id = u.id
        WHERE cs.is_deleted = 0
        GROUP BY cs.user_id, u.username
        ORDER BY last_active DESC
    """)).fetchall()
    result = [{"user_id": r[0], "username": r[1], "session_count": r[2],
               "total_messages": r[3], "last_active": str(r[4]) if r[4] else None}
              for r in rows]
    return success(result)


@router.get("/sessions/{session_id}", summary="会话详情")
async def get_session(
    session_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    svc: ChatSessionService = Depends(get_session_svc),
):
    """获取会话详情及其消息列表"""
    detail = svc.get_session_with_messages(session_id, page, page_size)
    if not detail:
        return not_found(f"会话不存在: id={session_id}")
    session_obj = svc.db.query(svc.model).get(session_id)
    return success({
        "session": ChatSessionItem.from_orm_obj(session_obj).model_dump() if session_obj else None,
        "messages": detail["messages"],
        "total_messages": detail["total_messages"],
    })


@router.delete("/sessions", summary="批量删除会话")
async def batch_delete_sessions(
    data: DeleteSession,
    svc: ChatSessionService = Depends(get_session_svc),
):
    """批量软删除会话"""
    count = svc.batch_delete_sessions(data.session_ids)
    return deleted(f"成功删除 {count} 个会话")


# ── 消息管理 ──

@router.get("/messages", summary="会话消息列表")
async def list_messages(
    session_id: int = Query(..., description="会话ID"),
    role: Optional[str] = Query(None, description="角色过滤: user/assistant"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    svc: ChatMessageService = Depends(get_message_svc),
):
    """获取指定会话的消息列表"""
    items, total = svc.get_session_messages(session_id, role, page, page_size)
    return paginated(
        [ChatMessageItem.from_orm_obj(m).model_dump() for m in items],
        total, page, page_size,
    )


# ── 操作日志 ──

@router.get("/operations", summary="操作日志")
async def list_operations(
    user_id: Optional[int] = Query(None),
    operation: Optional[str] = Query(None),
    target_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    svc: OperationLogService = Depends(get_oplog_svc),
):
    """分页查询操作日志"""
    items, total = svc.list_logs(user_id, operation, target_type, status, keyword, page, page_size)
    return paginated(
        [OperationLogItem.from_orm_obj(it).model_dump() for it in items],
        total, page, page_size,
    )


@router.get("/operations/stats", summary="操作日志统计")
async def operation_stats(svc: OperationLogService = Depends(get_oplog_svc)):
    """按操作类型统计"""
    rows = svc.db.query(
        svc.model.operation, func.count(svc.model.id)
    ).filter(svc.model.is_deleted == False).group_by(svc.model.operation).all()
    return success({r[0]: r[1] for r in rows})


# ── 导入日志 ──

@router.get("/imports", summary="导入日志")
async def list_imports(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    svc: ImportLogService = Depends(get_import_svc),
):
    """分页查询批量导入日志"""
    items, total = svc.get_import_history(page, page_size)
    return paginated([it.to_dict() for it in items], total, page, page_size)
