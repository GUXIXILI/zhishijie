"""
统一错误处理中间件

职责：
- 统一FastAPI异常响应格式
- 处理常见HTTP异常：401/403/404/422/500
- 返回统一格式 {"code": int, "message": str, "data": any}
"""

import logging
import traceback

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException


# 统一错误处理器日志器
_error_logger = logging.getLogger(__name__)


def error_response(message: str, code: int = 500, data=None) -> dict:
    """
    生成统一错误响应格式

    与 backend.utils.response 保持一致，便于前端/移动端统一判断：
    - code: 非零业务错误码，HTTP 异常时取 HTTP 状态码
    - message: 错误描述
    - data: 附加数据，默认 None

    Args:
        message: 错误描述信息
        code: HTTP状态码或业务错误码
        data: 可选附加数据

    Returns:
        统一格式的错误字典 {"code": ..., "message": ..., "data": ...}
    """
    return {
        "code": code,
        "message": message,
        "data": data
    }


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """
    处理HTTP异常（401/403/404等）

    Args:
        request: 请求对象
        exc: HTTP异常

    Returns:
        JSONResponse统一格式错误响应
    """
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(str(exc.detail), exc.status_code)
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    处理请求参数校验异常（422）

    Args:
        request: 请求对象
        exc: 校验异常

    Returns:
        JSONResponse统一格式错误响应
    """
    errors = []
    for error in exc.errors():
        field = " -> ".join(str(loc) for loc in error["loc"])
        msg = error["msg"]
        errors.append(f"{field}: {msg}")

    message = "参数校验失败: " + "; ".join(errors)
    return JSONResponse(
        status_code=422,
        content=error_response(message, 422)
    )


async def general_exception_handler(request: Request, exc: Exception):
    """
    处理未捕获的通用异常（500）

    注意：
    - 对外统一返回固定提示，避免泄露异常细节
    - 对内记录完整异常堆栈，便于排查问题

    Args:
        request: 请求对象
        exc: 异常对象

    Returns:
        JSONResponse统一格式错误响应
    """
    # 记录完整异常堆栈与请求路径，便于后续排查
    _error_logger.error(
        f"未捕获异常 | 路径: {request.method} {request.url.path} | "
        f"类型: {type(exc).__name__} | 详情: {exc}\n"
        f"{traceback.format_exc()}"
    )

    return JSONResponse(
        status_code=500,
        content=error_response("服务器内部错误", 500)
    )


def register_error_handlers(app):
    """
    向FastAPI应用注册所有异常处理器

    Args:
        app: FastAPI应用实例
    """
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)