"""
统一 API 响应格式工具模块

职责：
- 为移动端及前端 SPA 提供一致的响应结构
- 成功响应：{"code": 0, "message": "success", "data": ...}
- 错误响应：{"code": 非0, "message": "错误描述", "data": null}

说明：
- code=0 表示业务成功，HTTP 状态码仍保持原有语义（200/201 等）
- code!=0 表示业务失败，HTTP 状态码仍保持原有语义（400/401/403/404/422 等）
- 该格式主要面向未来移动端 APP / 小程序预留，便于前端统一判断
"""

from typing import Any, Optional
from fastapi import Response
from fastapi.responses import JSONResponse


def success_response(data: Any = None, message: str = "success") -> dict:
    """
    构造成功响应

    Args:
        data: 响应数据（任意类型）
        message: 提示信息，默认 "success"

    Returns:
        统一格式字典 {"code": 0, "message": ..., "data": ...}
    """
    return {
        "code": 0,
        "message": message,
        "data": data
    }


def error_response(code: int = 1, message: str = "操作失败", data: Optional[Any] = None) -> dict:
    """
    构造错误响应

    Args:
        code: 非零业务错误码，默认 1
        message: 错误描述
        data: 可选的附加数据，默认 None

    Returns:
        统一格式字典 {"code": ..., "message": ..., "data": ...}
    """
    return {
        "code": code,
        "message": message,
        "data": data
    }


def success_json(data: Any = None, message: str = "success", status_code: int = 200) -> JSONResponse:
    """
    构造成功 JSONResponse

    在需要显式控制 HTTP 状态码时使用（如创建资源返回 201）
    """
    return JSONResponse(
        status_code=status_code,
        content=success_response(data=data, message=message)
    )


def error_json(code: int = 1, message: str = "操作失败", status_code: int = 400, data: Optional[Any] = None) -> JSONResponse:
    """
    构造错误 JSONResponse

    在需要显式控制 HTTP 状态码时使用（如参数错误返回 422）
    """
    return JSONResponse(
        status_code=status_code,
        content=error_response(code=code, message=message, data=data)
    )
