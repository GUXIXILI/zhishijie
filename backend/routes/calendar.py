"""
日历路由 - 默认日历与自选日历

职责：
- GET /api/calendar/default - 获取默认日历
- GET /api/calendar/favorites - 获取自选日历
- GET /api/calendar/year/{year} - 获取全年横向时间轴日历

字段说明：
- 后端原字段 start_date / end_date 仍可使用
- 前端字段 year / month 会被自动转换为当月日期范围

响应统一采用 {"code": 0, "message": "...", "data": ...} 格式
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials
from typing import Literal, Optional

from backend.services import calendar_service
from backend.middleware.auth import get_current_user, security
from backend.utils.response import success_response

router = APIRouter()


@router.get("/default", summary="获取默认日历")
async def get_default_calendar(
    start_date: str = Query(default="", description="开始日期（后端字段，优先级高）"),
    end_date: str = Query(default="", description="结束日期（后端字段，优先级高）"),
    year: Optional[int] = Query(default=None, description="年份（前端字段）"),
    month: Optional[int] = Query(default=None, ge=1, le=12, description="月份（前端字段）"),
    tag_id: Optional[int] = Query(default=None, description="标签ID"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=100, description="每页数量")
):
    """获取默认日历（所有公开活动）"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await calendar_service.get_default_calendar(
        start_date=start_date,
        end_date=end_date,
        year=year,
        month=month,
        tag_id=tag_id,
        page=page,
        page_size=page_size
    )
    return success_response(data=result)


@router.get("/favorites", summary="获取自选日历")
async def get_favorite_calendar(
    start_date: str = Query(default="", description="开始日期（后端字段，优先级高）"),
    end_date: str = Query(default="", description="结束日期（后端字段，优先级高）"),
    year: Optional[int] = Query(default=None, description="年份（前端字段）"),
    month: Optional[int] = Query(default=None, ge=1, le=12, description="月份（前端字段）"),
    tag_id: Optional[int] = Query(default=None, description="标签ID"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=100, description="每页数量"),
    user: dict = Depends(get_current_user)
):
    """获取当前用户的自选日历（收藏的活动）"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await calendar_service.get_favorite_calendar(
        user_uid=user["uid"],
        start_date=start_date,
        end_date=end_date,
        year=year,
        month=month,
        tag_id=tag_id,
        page=page,
        page_size=page_size
    )
    return success_response(data=result)


async def _get_optional_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[dict]:
    """
    可选登录依赖：未提供 token 时返回 None，token 无效时仍抛出 401。

    用于 /api/calendar/year/{year} 接口，默认日历无需登录，
    自选日历（type=favorites）需要登录。
    """
    if credentials is None:
        return None
    return await get_current_user(request, credentials)


@router.get("/year/{year}", summary="获取全年横向时间轴日历")
async def get_year_calendar(
    year: int,
    type: Literal["default", "favorites"] = Query(
        default="default",
        description="日历类型：default 默认日历，favorites 自选日历"
    ),
    user: Optional[dict] = Depends(_get_optional_user)
):
    """获取指定年份的全年横向时间轴日历数据（当前版本仅支持 2026）"""
    # 当前版本仅支持 2026 年，其他年份返回空列表
    if year != 2026:
        return success_response(
            data={"activities": [], "total": 0},
            message="当前仅支持 2026 年"
        )

    # 自选日历必须登录
    if type == "favorites":
        if user is None:
            raise HTTPException(status_code=401, detail="请先登录")
        result = await calendar_service.get_year_calendar(
            year=year, user_uid=user["uid"]
        )
    else:
        # 默认日历：公开访问，无需登录
        result = await calendar_service.get_year_calendar(year=year, user_uid=None)

    return success_response(data=result)
