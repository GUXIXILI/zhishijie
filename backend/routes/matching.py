"""
组队匹配路由 - 匹配池/条件/结果/队伍管理

职责：
- POST /api/matching/enter - 进入匹配池
- POST /api/matching/conditions - 设置匹配条件
- GET /api/matching/result - 获取匹配结果
- POST /api/matching/team/create - 创建队伍
- GET /api/matching/team/{id} - 获取队伍详情
- GET /api/matching/team/by_activity/{activity_id} - 按活动ID获取当前用户队伍
- POST /api/matching/team/{id}/leave - 退出队伍
- POST /api/matching/team/{id}/disband - 解散队伍

字段映射说明（前端 → 后端）：
- force_same_school → require_same_school
- force_985 → require_985
- score_min / min_reputation → 最低信誉分

响应统一采用 {"code": 0, "message": "...", "data": ...} 格式
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Union

from backend.services import matching_service, activity_service
from backend.middleware.auth import get_current_user
from backend.utils.response import success_response

router = APIRouter()


# ========== 请求模型 ==========

class EnterMatchingRequest(BaseModel):
    activity_id: int = Field(..., description="活动ID")


class MatchingConditionsRequest(BaseModel):
    """设置匹配条件请求体（同时兼容前端与后端字段名）"""
    model_config = ConfigDict(extra="ignore")

    activity_id: int = Field(..., description="活动ID")
    require_985: Optional[bool] = Field(default=None, description="是否强制要求985/C9（后端字段）")
    force_985: Optional[bool] = Field(default=None, description="是否仅限985院校（前端字段）")
    require_same_school: Optional[bool] = Field(default=None, description="是否强制要求同校（后端字段）")
    force_same_school: Optional[bool] = Field(default=None, description="是否强制同校（前端字段）")
    min_reputation: Optional[int] = Field(default=None, ge=0, le=100, description="最低信誉分要求（后端字段）")
    required_tags: Optional[Union[str, List[str]]] = Field(default=None, description="所需技能标签（列表或逗号分隔）")
    same_region: Optional[bool] = Field(default=None, description="是否同地区（前端字段，保留）")
    score_min: Optional[int] = Field(default=None, description="最低分数/信誉分（前端字段）")
    score_max: Optional[int] = Field(default=None, description="最高分数（前端字段，保留）")
    score_range: Optional[List[int]] = Field(default=None, description="分数范围（前端字段，保留）")


class CreateTeamRequest(BaseModel):
    activity_id: int = Field(..., description="活动ID")
    name: str = Field(..., min_length=1, max_length=50, description="队伍名称")
    max_members: int = Field(default=5, ge=2, le=20, description="最大成员数")


# ========== 路由端点 ==========

@router.post("/enter", summary="进入匹配池")
async def enter_matching(
    req: EnterMatchingRequest,
    user: dict = Depends(get_current_user)
):
    """进入指定活动的匹配池"""
    try:
        result = await matching_service.enter_matching(req.activity_id, user["uid"])
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/conditions", summary="设置匹配条件")
async def set_conditions(
    req: MatchingConditionsRequest,
    user: dict = Depends(get_current_user)
):
    """设置匹配条件（985/同校/信誉分/技能标签）"""
    try:
        result = await matching_service.set_conditions(
            activity_id=req.activity_id,
            user_uid=user["uid"],
            require_985=req.require_985,
            require_same_school=req.require_same_school,
            min_reputation=req.min_reputation,
            required_tags=req.required_tags,
            force_985=req.force_985,
            force_same_school=req.force_same_school,
            same_region=req.same_region,
            score_min=req.score_min,
            score_max=req.score_max,
            score_range=req.score_range
        )
        return success_response(data=result, message="匹配条件已保存")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/result", summary="获取匹配结果")
async def get_matching_result(
    activity_id: int = Query(..., description="活动ID"),
    limit: int = Query(default=50, ge=1, le=100, description="返回数量"),
    user: dict = Depends(get_current_user)
):
    """获取匹配结果（按信誉分差值排序）"""
    try:
        result = await matching_service.get_matching_result(
            activity_id=activity_id,
            user_uid=user["uid"],
            limit=limit
        )
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/activities", summary="获取可匹配活动列表")
async def list_matching_activities(
    start_date: str = Query(default="", description="开始日期"),
    end_date: str = Query(default="", description="结束日期"),
    activity_type: str = Query(default="", description="活动类型"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(get_current_user)
):
    """获取可供组队匹配的活动列表（复用活动服务查询逻辑）"""
    result = await activity_service.list_activities(
        start_date=start_date,
        end_date=end_date,
        activity_type=activity_type,
        page=page,
        page_size=page_size
    )
    return success_response(data=result)


@router.post("/team/create", summary="创建队伍")
async def create_team(
    req: CreateTeamRequest,
    user: dict = Depends(get_current_user)
):
    """创建队伍"""
    try:
        result = await matching_service.create_team(
            activity_id=req.activity_id,
            name=req.name,
            leader_uid=user["uid"],
            max_members=req.max_members
        )
        return success_response(data=result, message="队伍创建成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/team/{team_id}", summary="获取队伍详情")
async def get_team_detail(
    team_id: int,
    user: dict = Depends(get_current_user)
):
    """获取队伍详情（含成员列表）"""
    try:
        result = await matching_service.get_team_detail(team_id)
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/team/by_activity/{activity_id}", summary="按活动获取当前用户队伍")
async def get_team_by_activity(
    activity_id: int,
    user: dict = Depends(get_current_user)
):
    """根据活动ID获取当前用户所属的队伍（用于前端加载匹配页时自动显示已加入的队伍）"""
    try:
        result = await matching_service.get_team_by_activity(activity_id, user["uid"])
        if result is None:
            return success_response(data=None, message="未加入该活动的队伍")
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/team/{team_id}/leave", summary="退出队伍")
async def leave_team(
    team_id: int,
    user: dict = Depends(get_current_user)
):
    """退出队伍"""
    try:
        result = await matching_service.leave_team(team_id, user["uid"])
        return success_response(data=result, message="已退出队伍")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/team/{team_id}/disband", summary="解散队伍")
async def disband_team(
    team_id: int,
    user: dict = Depends(get_current_user)
):
    """解散队伍（仅队长）"""
    try:
        result = await matching_service.disband_team(team_id, user["uid"])
        return success_response(data=result, message="队伍已解散")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
