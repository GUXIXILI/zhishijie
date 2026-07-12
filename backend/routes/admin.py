"""
后台管理路由 - 用户管理/活动管理/举报处理/信誉分查询

职责：
- GET /api/admin/users - 用户列表
- PUT /api/admin/users/{id} - 更新用户
- DELETE /api/admin/users/{id} - 删除用户（封禁）
- GET /api/admin/activities - 活动列表
- PUT /api/admin/activities/{id} - 更新活动
- DELETE /api/admin/activities/{id} - 删除活动
- POST /api/admin/calendar - 创建日历事件
- PUT /api/admin/calendar/{id} - 更新日历事件
- DELETE /api/admin/calendar/{id} - 删除日历事件
- GET /api/admin/reports - 举报列表
- PUT /api/admin/reports/{id} - 处理举报（旧接口兼容）
- POST /api/admin/reports/{id}/review - 审核举报（approved 扣减信誉分）
- GET /api/admin/reputation/{user_id} - 用户信誉分历史
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List

from backend.services import admin_service
from backend.middleware.auth import get_current_user, require_role
from backend.utils.response import success_response

router = APIRouter()


# ========== 请求模型 ==========

class UpdateUserRequest(BaseModel):
    is_banned: Optional[int] = Field(default=None, description="是否封禁（0/1）")
    reputation_score: Optional[int] = Field(default=None, ge=0, le=100, description="信誉分")
    school: Optional[str] = Field(default=None, description="学校")
    school_level: Optional[str] = Field(default=None, description="学校等级")
    province: Optional[str] = Field(default=None, description="省份")
    gaokao_score: Optional[int] = Field(default=None, ge=0, le=750, description="高考分数")


class UpdateActivityRequest(BaseModel):
    title: Optional[str] = Field(default=None, description="标题")
    description: Optional[str] = Field(default=None, description="描述")
    activity_type: Optional[str] = Field(default=None, description="类型")
    start_date: Optional[str] = Field(default=None, description="开始日期")
    end_date: Optional[str] = Field(default=None, description="结束日期")
    location: Optional[str] = Field(default=None, description="地点")
    max_participants: Optional[int] = Field(default=None, description="最大参与人数")
    status: Optional[str] = Field(default=None, description="状态")


class CreateCalendarRequest(BaseModel):
    """管理员创建日历事件请求体（忽略前端额外字段，避免前端旧字段导致校验失败）"""
    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=1, max_length=200, description="标题")
    description: str = Field(default="", description="描述")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    tag_ids: List[int] = Field(default=[], description="标签ID列表")


class UpdateCalendarRequest(BaseModel):
    """管理员更新日历事件请求体（忽略前端额外字段）"""
    model_config = ConfigDict(extra="ignore")

    title: Optional[str] = Field(default=None, description="标题")
    description: Optional[str] = Field(default=None, description="描述")
    start_date: Optional[str] = Field(default=None, description="开始日期")
    end_date: Optional[str] = Field(default=None, description="结束日期")
    tag_ids: Optional[List[int]] = Field(default=None, description="标签ID列表")


class HandleReportRequest(BaseModel):
    status: str = Field(..., description="处理结果：resolved/rejected/approved")


class ReviewReportRequest(BaseModel):
    status: str = Field(..., description="审核结果：approved/rejected")
    review_note: str = Field(default="", max_length=1000, description="审核意见")


# ========== 用户管理 ==========

@router.get("/users", summary="用户列表")
async def list_users(
    role: str = Query(default="", description="角色筛选"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(require_role("admin"))
):
    """管理员查询用户列表"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await admin_service.list_users(role=role, page=page, page_size=page_size)
    return success_response(data=result)


@router.put("/users/{uid}", summary="更新用户")
async def update_user(
    uid: str,
    req: UpdateUserRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员更新用户信息"""
    try:
        updates = {k: v for k, v in req.model_dump().items() if v is not None}
        result = await admin_service.update_user(uid, user["uid"], **updates)
        return success_response(data=result, message="用户信息更新成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/users/{uid}", summary="删除用户")
async def delete_user(
    uid: str,
    user: dict = Depends(require_role("admin"))
):
    """管理员删除用户（封禁）"""
    try:
        result = await admin_service.delete_user(uid, user["uid"])
        return success_response(data=result, message="用户已删除")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========== 活动管理 ==========

@router.get("/activities", summary="活动列表")
async def list_activities(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(require_role("admin"))
):
    """管理员查询所有活动"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await admin_service.list_all_activities(page=page, page_size=page_size)
    return success_response(data=result)


@router.put("/activities/{activity_id}", summary="更新活动")
async def update_activity(
    activity_id: int,
    req: UpdateActivityRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员更新活动"""
    try:
        updates = {k: v for k, v in req.model_dump().items() if v is not None}
        result = await admin_service.admin_update_activity(activity_id, **updates)
        return success_response(data=result, message="活动更新成功")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/activities/{activity_id}", summary="删除活动")
async def delete_activity(
    activity_id: int,
    user: dict = Depends(require_role("admin"))
):
    """管理员删除活动"""
    try:
        result = await admin_service.admin_delete_activity(activity_id)
        return success_response(data=result, message="活动已删除")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ========== 日历事件管理 ==========

@router.post("/calendar", summary="创建日历事件")
async def create_calendar(
    req: CreateCalendarRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员创建日历事件"""
    try:
        result = await admin_service.create_calendar_event(
            title=req.title,
            description=req.description,
            start_date=req.start_date,
            end_date=req.end_date,
            publisher_id=user["uid"],
            tag_ids=req.tag_ids
        )
        return success_response(data=result, message="日历事件创建成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/calendar/{activity_id}", summary="更新日历事件")
async def update_calendar(
    activity_id: int,
    req: UpdateCalendarRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员更新日历事件"""
    try:
        updates = {k: v for k, v in req.model_dump().items() if v is not None}
        result = await admin_service.update_calendar_event(activity_id, **updates)
        return success_response(data=result, message="日历事件更新成功")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/calendar/{activity_id}", summary="删除日历事件")
async def delete_calendar(
    activity_id: int,
    user: dict = Depends(require_role("admin"))
):
    """管理员删除日历事件"""
    try:
        result = await admin_service.delete_calendar_event(activity_id)
        return success_response(data=result, message="日历事件已删除")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ========== 举报处理 ==========

@router.get("/reports", summary="举报列表")
async def list_reports(
    status: str = Query(default="pending", description="状态筛选：pending/approved/rejected/resolved"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(require_role("admin"))
):
    """管理员查询举报列表"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await admin_service.list_reports(status=status, page=page, page_size=page_size)
    return success_response(data=result)


@router.put("/reports/{report_id}", summary="处理举报")
async def handle_report(
    report_id: int,
    req: HandleReportRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员处理举报（旧接口兼容）"""
    try:
        result = await admin_service.handle_report(report_id, user["uid"], req.status)
        return success_response(data=result, message="举报已处理")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reports/{report_id}/review", summary="审核举报")
async def review_report(
    report_id: int,
    req: ReviewReportRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员审核举报（approved 将扣除被举报人信誉分并记录日志）"""
    try:
        result = await admin_service.review_report(
            report_id=report_id,
            status=req.status,
            review_note=req.review_note,
            admin_user=user
        )
        return success_response(data=result, message="举报审核完成")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========== 信誉分查询 ==========

@router.get("/reputation/{user_uid}", summary="用户信誉分历史")
async def get_reputation_logs(
    user_uid: str,
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(require_role("admin"))
):
    """管理员查询用户信誉分变动历史"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await admin_service.get_user_reputation_logs(
        user_uid=user_uid,
        page=page,
        page_size=page_size
    )
    return success_response(data=result)