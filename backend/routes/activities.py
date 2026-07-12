"""
活动路由 - 活动CRUD与标签查询

职责：
- GET /api/activities - 按时间范围查询活动
- GET /api/activities/{id} - 获取活动详情
- POST /api/activities - 举办方创建活动
- PUT /api/activities/{id} - 更新活动
- DELETE /api/activities/{id} - 删除活动
- GET /api/activities/tags - 获取所有标签

字段映射说明（前端 → 后端）：
- type → activity_type
- tags → tag_ids（按名称匹配，不存在则自动创建）
- registration_start / registration_end → 同名字段
- official_url / reward_description / thumbnail_url / contact → 同名字段

响应统一采用 {"code": 0, "message": "...", "data": ...} 格式
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List

from backend.services import activity_service
from backend.dal import tag_dal
from backend.middleware.auth import get_current_user, require_role
from backend.utils.role import has_role
from backend.utils.response import success_response, success_json, error_response

router = APIRouter()


# ========== 请求模型 ==========

class CreateActivityRequest(BaseModel):
    """创建活动请求体（兼容前端字段名）"""
    model_config = ConfigDict(extra="ignore")  # 忽略未知字段，保持健壮性

    title: str = Field(..., min_length=1, max_length=200, description="活动标题")
    short_title: Optional[str] = Field(default="", description="活动短标题/简称")
    description: str = Field(default="", description="活动描述")
    # 同时兼容前端字段 type 与后端字段 activity_type
    type: Optional[str] = Field(default=None, description="活动类型（前端字段）")
    activity_type: Optional[str] = Field(default=None, description="活动类型（后端字段）")
    start_date: str = Field(..., description="参赛开始日期")
    end_date: str = Field(..., description="参赛结束日期")
    registration_start: Optional[str] = Field(default="", description="报名开始日期")
    registration_end: Optional[str] = Field(default="", description="报名结束日期")
    location: Optional[str] = Field(default="", description="地点")
    official_url: Optional[str] = Field(default="", description="官方网址")
    reward_description: Optional[str] = Field(default="", description="奖励说明")
    thumbnail_url: Optional[str] = Field(default="", description="缩略图URL")
    contact: Optional[str] = Field(default="", description="联系人")
    # 活动内容增强字段
    awards: Optional[str] = Field(default="", description="奖项设置")
    winners_count: Optional[int] = Field(default=0, description="获奖人数")
    prize_description: Optional[str] = Field(default="", description="奖品描述")
    poster_url: Optional[str] = Field(default="", description="活动海报URL")
    registration_url: Optional[str] = Field(default="", description="报名链接")
    organizer_unit: Optional[str] = Field(default="", description="主办单位")
    target_school_levels: Optional[str] = Field(default="", description="适合学校等级，逗号分隔")
    source: Optional[str] = Field(default="manual", description="来源：manual 或 ai_search")
    max_participants: Optional[int] = Field(default=0, description="最大参与人数")
    # 同时兼容前端字段 tags（名称列表）与后端字段 tag_ids（ID列表）
    tags: Optional[List[str]] = Field(default=None, description="标签名称列表（前端字段）")
    tag_ids: Optional[List[int]] = Field(default=None, description="标签ID列表（后端字段）")


class UpdateActivityRequest(BaseModel):
    """更新活动请求体"""
    model_config = ConfigDict(extra="ignore")

    title: Optional[str] = Field(default=None, max_length=200, description="活动标题")
    short_title: Optional[str] = Field(default=None, description="活动短标题/简称")
    description: Optional[str] = Field(default=None, description="活动描述")
    type: Optional[str] = Field(default=None, description="活动类型（前端字段）")
    activity_type: Optional[str] = Field(default=None, description="活动类型（后端字段）")
    start_date: Optional[str] = Field(default=None, description="开始日期")
    end_date: Optional[str] = Field(default=None, description="结束日期")
    registration_start: Optional[str] = Field(default=None, description="报名开始日期")
    registration_end: Optional[str] = Field(default=None, description="报名结束日期")
    location: Optional[str] = Field(default=None, description="地点")
    official_url: Optional[str] = Field(default=None, description="官方网址")
    reward_description: Optional[str] = Field(default=None, description="奖励说明")
    thumbnail_url: Optional[str] = Field(default=None, description="缩略图URL")
    contact: Optional[str] = Field(default=None, description="联系人")
    # 活动内容增强字段
    awards: Optional[str] = Field(default=None, description="奖项设置")
    winners_count: Optional[int] = Field(default=None, description="获奖人数")
    prize_description: Optional[str] = Field(default=None, description="奖品描述")
    poster_url: Optional[str] = Field(default=None, description="活动海报URL")
    registration_url: Optional[str] = Field(default=None, description="报名链接")
    organizer_unit: Optional[str] = Field(default=None, description="主办单位")
    target_school_levels: Optional[str] = Field(default=None, description="适合学校等级，逗号分隔")
    source: Optional[str] = Field(default=None, description="来源：manual 或 ai_search")
    max_participants: Optional[int] = Field(default=None, description="最大参与人数")
    status: Optional[str] = Field(default=None, description="状态")
    tags: Optional[List[str]] = Field(default=None, description="标签名称列表（前端字段）")
    tag_ids: Optional[List[int]] = Field(default=None, description="标签ID列表（后端字段）")


# ========== 辅助函数 ==========

async def _resolve_tag_ids(tags: Optional[List[str]], tag_ids: Optional[List[int]]) -> List[int]:
    """
    将前端传入的标签名称列表转换为标签ID列表

    如果同时传入 tags 和 tag_ids，会合并去重
    对于不存在的标签名称，自动创建新标签（避免前端选择后无法保存）
    """
    result_ids = set()

    # 直接传入 ID 的情况
    if tag_ids:
        result_ids.update(tag_ids)

    # 传入名称的情况：查询或创建
    if tags:
        for name in tags:
            name = name.strip()
            if not name:
                continue
            tag = await tag_dal.find_by_name(name)
            if tag:
                result_ids.add(tag["id"])
            else:
                # 自动创建缺失标签，保证前端发布页可用
                new_id = await tag_dal.create_tag(name)
                result_ids.add(new_id)

    return list(result_ids)


# ========== 路由端点 ==========

@router.get("", summary="查询活动列表")
async def list_activities(
    start_date: str = Query(default="", description="开始日期"),
    end_date: str = Query(default="", description="结束日期"),
    activity_type: str = Query(default="", description="活动类型"),
    tag_id: Optional[int] = Query(default=None, description="标签ID"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量")
):
    """按时间范围查询活动列表"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await activity_service.list_activities(
        start_date=start_date,
        end_date=end_date,
        activity_type=activity_type,
        tag_id=tag_id,
        page=page,
        page_size=page_size
    )
    return success_response(data=result)


@router.get("/search", summary="搜索活动")
async def search_activities(
    keyword: str = Query(default="", description="关键词，匹配标题/短标题/描述/主办单位"),
    q: str = Query(default="", description="关键词别名，与 keyword 等价（前端搜索页使用）"),
    activity_type: str = Query(default="", description="活动类型"),
    status: str = Query(default="", description="活动状态"),
    tag_id: Optional[int] = Query(default=None, description="标签ID"),
    start_date: str = Query(default="", description="开始日期"),
    end_date: str = Query(default="", description="结束日期"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量")
):
    """多维度搜索活动：关键词 + 类型 + 状态 + 标签 + 时间范围"""
    # 兼容前端 URL 参数 q 与后端 keyword
    effective_keyword = keyword or q
    result = await activity_service.search_activities(
        keyword=effective_keyword,
        activity_type=activity_type,
        status=status,
        tag_id=tag_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size
    )
    return success_response(data=result)


@router.get("/hot", summary="火热报名中活动")
async def get_hot_activities(
    limit: int = Query(default=10, ge=1, le=50, description="返回数量")
):
    """返回火热报名中活动，按报名截止日期升序"""
    items = await activity_service.get_hot_activities(limit=limit)
    return success_response(data={"items": items})


@router.get("/recommended", summary="推荐活动")
async def get_recommended_activities(
    limit: int = Query(default=10, ge=1, le=50, description="返回数量")
):
    """返回推荐活动，按开始日期升序"""
    items = await activity_service.get_recommended_activities(limit=limit)
    return success_response(data={"items": items})


@router.get("/tags", summary="获取所有标签")
async def get_tags():
    """获取所有活动标签"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    tags = await activity_service.get_all_tags()
    return success_response(data={"items": tags})


@router.get("/{activity_id}", summary="获取活动详情")
async def get_activity(activity_id: int):
    """获取活动详情（含标签）"""
    try:
        result = await activity_service.get_activity(activity_id)
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("", summary="创建活动")
async def create_activity(
    req: CreateActivityRequest,
    user: dict = Depends(require_role("organizer", "admin"))
):
    """创建活动（举办方或管理员）"""
    # 二次校验当前用户是否具备举办方资格（roles 中包含 organizer 或为 admin）
    if not has_role(user, "organizer", "admin"):
        raise HTTPException(status_code=403, detail="仅活动举办方可发布活动")

    try:
        # 字段映射：前端 type / 后端 activity_type
        activity_type = req.activity_type or req.type or "default"

        # 标签名称 → 标签ID
        resolved_tag_ids = await _resolve_tag_ids(req.tags, req.tag_ids)

        result = await activity_service.create_activity(
            title=req.title,
            short_title=req.short_title or "",
            description=req.description,
            activity_type=activity_type,
            start_date=req.start_date,
            end_date=req.end_date,
            publisher_id=user["uid"],
            location=req.location,
            max_participants=req.max_participants,
            tag_ids=resolved_tag_ids,
            registration_start=req.registration_start or "",
            registration_end=req.registration_end or "",
            official_url=req.official_url or "",
            reward_description=req.reward_description or "",
            thumbnail_url=req.thumbnail_url or "",
            contact=req.contact or "",
            awards=req.awards or "",
            winners_count=req.winners_count or 0,
            prize_description=req.prize_description or "",
            poster_url=req.poster_url or "",
            registration_url=req.registration_url or "",
            organizer_unit=req.organizer_unit or "",
            target_school_levels=req.target_school_levels or "",
            source=req.source or "manual"
        )
        return success_json(data=result, message="活动创建成功", status_code=201)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.put("/{activity_id}", summary="更新活动")
async def update_activity(
    activity_id: int,
    req: UpdateActivityRequest,
    user: dict = Depends(get_current_user)
):
    """更新活动（举办方只能更新自己的，管理员可更新所有）"""
    try:
        updates = {}
        raw = req.model_dump()

        # 收集非空更新字段，并做字段名映射
        for k, v in raw.items():
            if v is None:
                continue
            if k == "type":
                # 前端字段 type 映射为后端 activity_type
                updates["activity_type"] = v
            elif k in ("tags", "tag_ids"):
                continue  # 标签单独处理
            else:
                updates[k] = v

        # 处理标签
        if req.tags is not None or req.tag_ids is not None:
            resolved_tag_ids = await _resolve_tag_ids(req.tags, req.tag_ids)
            updates["tag_ids"] = resolved_tag_ids

        result = await activity_service.update_activity(activity_id, user, **updates)
        return success_response(data=result, message="活动更新成功")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.delete("/{activity_id}", summary="删除活动")
async def delete_activity(
    activity_id: int,
    user: dict = Depends(get_current_user)
):
    """删除活动（举办方只能删除自己的，管理员可删除所有）"""
    try:
        result = await activity_service.delete_activity(activity_id, user)
        return success_response(data=result, message="活动删除成功")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
