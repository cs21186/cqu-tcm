"""
全局异常处理中间件

捕获所有未处理异常，统一返回 {"code": xxx, "msg": "...", "data": null} 格式。
"""

import logging
import traceback
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import ValidationError as PydanticValidationError

logger = logging.getLogger(__name__)


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    捕获所有未处理异常。

    分类处理：
    - HTTPException → 透传状态码和消息
    - RequestValidationError → 422 + 字段级错误详情
    - PydanticValidationError → 422 + 验证错误
    - 其他异常 → 500 + 简要描述
    """
    # 1. Starlette HTTPException
    if isinstance(exc, StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": exc.status_code,
                "msg": exc.detail,
                "data": None,
            },
        )

    # 2. FastAPI 参数校验异常
    if isinstance(exc, RequestValidationError):
        errors = []
        for err in exc.errors():
            field = ".".join(str(loc) for loc in err["loc"])
            errors.append({
                "field": field,
                "message": err["msg"],
                "type": err["type"],
            })
        logger.warning(f"参数校验失败: {errors}")
        return JSONResponse(
            status_code=422,
            content={
                "code": 422,
                "msg": "请求参数校验失败",
                "data": errors,
            },
        )

    # 3. Pydantic 验证异常
    if isinstance(exc, PydanticValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "code": 422,
                "msg": "数据验证失败",
                "data": str(exc),
            },
        )

    # 4. 业务异常（自定义 BusinessException）
    if isinstance(exc, BusinessException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": exc.code,
                "msg": exc.message,
                "data": exc.detail,
            },
        )

    # 5. 未知异常 → 500
    logger.error(f"未处理异常 [{request.method} {request.url.path}]: {exc}")
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "msg": "服务器内部错误",
            "data": None,
        },
    )


class BusinessException(Exception):
    """
    业务异常（抛出后由 global_exception_handler 统一处理）。

    用法：
        raise BusinessException(code=404, message="药材不存在", detail={"id": 1})
    """

    def __init__(self, code: int = 400, message: str = "业务异常",
                 detail: any = None, status_code: int = None):
        self.code = code
        self.message = message
        self.detail = detail
        self.status_code = status_code or (code if code >= 400 else 400)
        super().__init__(message)
