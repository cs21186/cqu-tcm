"""
统一响应格式

输出格式：{"code": 200, "msg": "success", "data": ...}

用法：
    from api.response import success, fail, paginated

    @router.get("/items")
    def list_items():
        return success(items, msg="查询成功")

    @router.get("/items/{id}")
    def get_item(id: int):
        item = service.get(id)
        if not item:
            return fail(404, "资源不存在")
        return success(item)
"""

from typing import Any


def success(data: Any = None, msg: str = "success", code: int = 200) -> dict:
    """成功响应"""
    return {"code": code, "msg": msg, "data": data}


def fail(code: int = 400, msg: str = "error", data: Any = None) -> dict:
    """失败响应"""
    return {"code": code, "msg": msg, "data": data}


# 兼容 rag/agent 模块调用
def error(msg: str = "error", code: int = 400, data: Any = None) -> dict:
    """错误响应（兼容 rag/agent 模块）"""
    return {"code": code, "msg": msg, "data": data}


def paginated(
    items: list,
    total: int,
    page: int = 1,
    page_size: int = 20,
    msg: str = "success",
) -> dict:
    """分页响应"""
    return {
        "code": 200,
        "msg": msg,
        "data": {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, (total + page_size - 1) // page_size),
        },
    }


def created(data: Any = None, msg: str = "创建成功") -> dict:
    """创建成功（201）"""
    return {"code": 201, "msg": msg, "data": data}


def updated(data: Any = None, msg: str = "更新成功") -> dict:
    """更新成功"""
    return {"code": 200, "msg": msg, "data": data}


def deleted(msg: str = "删除成功") -> dict:
    """删除成功"""
    return {"code": 200, "msg": msg, "data": None}


def not_found(msg: str = "资源不存在") -> dict:
    """404"""
    return {"code": 404, "msg": msg, "data": None}


def bad_request(msg: str = "请求参数错误") -> dict:
    """400"""
    return {"code": 400, "msg": msg, "data": None}
