"""
活动服务 - 活动CRUD业务逻辑

职责：
- 活动创建、查询、更新、删除
- 权限校验：举办方只能操作自己的活动，管理员可操作所有
"""

import re
from datetime import date
from typing import Optional, List
from backend.dal import activity_dal, tag_dal


# 允许使用的 URL 协议白名单，防止 javascript: 等危险协议导致 XSS/属性注入
# data: 用于头像/海报的 base64 内联图片；mailto: 用于联系方式链接
_ALLOWED_URL_SCHEMES = {"http", "https", "mailto", "data"}


def _sanitize_url(url: str) -> str:
    """
    过滤危险 URL 协议

    若 URL 使用非白名单协议（如 javascript:、data:、vbscript:），
    则返回空字符串，避免前端点击时触发恶意代码。
    """
    if not url:
        return ""
    url = url.strip()
    # 提取协议部分，不区分大小写
    match = re.match(r'^([a-zA-Z][a-zA-Z0-9+.-]*):', url)
    if match:
        scheme = match.group(1).lower()
        if scheme not in _ALLOWED_URL_SCHEMES:
            return ""
    return url


async def create_activity(title: str, description: str, activity_type: str,
                          start_date: str, end_date: str, publisher_id: str, location: str = "",
                          max_participants: int = 0, tag_ids: List[int] = None,
                          short_title: str = "",
                          registration_start: str = "", registration_end: str = "",
                          official_url: str = "", reward_description: str = "",
                          thumbnail_url: str = "", contact: str = "",
                          awards: str = "", winners_count: int = 0,
                          prize_description: str = "", poster_url: str = "",
                          registration_url: str = "", organizer_unit: str = "",
                          target_school_levels: str = "", source: str = "manual") -> dict:
    """
    创建活动

    Args:
        title: 活动标题
        description: 活动描述
        activity_type: 活动类型
        start_date: 开始日期（参赛开始）
        end_date: 结束日期（参赛结束）
        publisher_id: 发布者UID
        location: 地点
        max_participants: 最大参与人数
        tag_ids: 标签ID列表
        short_title: 活动短标题/简称（前端字段）
        registration_start: 报名开始日期（前端字段）
        registration_end: 报名结束日期（前端字段）
        official_url: 官方网址（前端字段）
        reward_description: 奖励说明（前端字段）
        thumbnail_url: 缩略图URL（前端字段）
        contact: 联系人（前端字段）
        awards: 奖项设置（前端字段）
        winners_count: 获奖人数（前端字段）
        prize_description: 奖品描述（前端字段）
        poster_url: 活动海报 URL（前端字段）
        registration_url: 报名链接（前端字段）
        organizer_unit: 主办单位（前端字段）
        target_school_levels: 适合学校等级，逗号分隔（前端字段）
        source: 活动来源（manual / ai_search）

    Returns:
        {"success": True, "id": int}
    """
    if not title or not title.strip():
        raise ValueError("活动标题不能为空")
    if not start_date:
        raise ValueError("活动开始日期不能为空")
    if not end_date:
        raise ValueError("活动结束日期不能为空")
    if winners_count is not None and winners_count < 0:
        raise ValueError("获奖人数不能为负数")

    activity_id = await activity_dal.create_activity(
        title=title.strip(),
        short_title=short_title.strip() if short_title else title.strip(),
        description=description,
        activity_type=activity_type,
        start_date=start_date,
        end_date=end_date,
        publisher_id=publisher_id,
        location=location,
        max_participants=max_participants,
        registration_start=registration_start,
        registration_end=registration_end,
        official_url=_sanitize_url(official_url),
        reward_description=reward_description,
        thumbnail_url=_sanitize_url(thumbnail_url),
        contact=contact,
        awards=awards,
        winners_count=winners_count,
        prize_description=prize_description,
        poster_url=_sanitize_url(poster_url),
        registration_url=_sanitize_url(registration_url),
        organizer_unit=organizer_unit,
        target_school_levels=target_school_levels,
        source=source
    )

    # 设置标签
    if tag_ids:
        await activity_dal.set_activity_tags(activity_id, tag_ids)

    return {"success": True, "id": activity_id}


async def get_activity(activity_id: int) -> dict:
    """
    获取活动详情

    Args:
        activity_id: 活动ID

    Returns:
        活动详情字典，包含标签信息
    """
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    # 获取关联标签
    tags = await activity_dal.get_activity_tags(activity_id)
    activity["tags"] = tags

    # 前端部分位置使用 reward 字段展示奖励，这里给 reward_description 增加别名保证兼容
    activity["reward"] = activity.get("reward_description", "")

    return dict(activity)


async def update_activity(activity_id: int, current_user: dict, **kwargs) -> dict:
    """
    更新活动

    权限校验：举办方只能更新自己的活动，管理员可更新所有

    Args:
        activity_id: 活动ID
        current_user: 当前用户信息
        **kwargs: 要更新的字段

    Returns:
        {"success": True}
    """
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    # 权限校验
    if current_user["role"] != "admin" and activity["publisher_id"] != current_user["uid"]:
        raise PermissionError("无权修改此活动")

    allowed_fields = {
        "title", "short_title", "description", "activity_type", "start_date", "end_date",
        "location", "max_participants", "status",
        "registration_start", "registration_end",
        "official_url", "reward_description", "thumbnail_url", "contact",
        "awards", "winners_count", "prize_description", "poster_url",
        "registration_url", "organizer_unit", "target_school_levels", "source"
    }
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

    # 对获奖人数进行非负校验
    if "winners_count" in updates and updates["winners_count"] < 0:
        raise ValueError("获奖人数不能为负数")

    # 对 URL 型字段进行安全过滤
    for url_field in ("official_url", "thumbnail_url", "poster_url", "registration_url"):
        if url_field in updates:
            updates[url_field] = _sanitize_url(updates[url_field])

    if updates:
        await activity_dal.update_activity(activity_id, **updates)

    # 更新标签
    if "tag_ids" in kwargs and kwargs["tag_ids"] is not None:
        await activity_dal.set_activity_tags(activity_id, kwargs["tag_ids"])

    return {"success": True}


async def delete_activity(activity_id: int, current_user: dict) -> dict:
    """
    删除活动（软删除）

    权限校验：举办方只能删除自己的活动，管理员可删除所有

    Args:
        activity_id: 活动ID
        current_user: 当前用户信息

    Returns:
        {"success": True}
    """
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    if current_user["role"] != "admin" and activity["publisher_id"] != current_user["uid"]:
        raise PermissionError("无权删除此活动")

    await activity_dal.delete_activity(activity_id)
    return {"success": True}


async def list_activities(start_date: str = "", end_date: str = "",
                          activity_type: str = "", tag_id: int = None,
                          page: int = 1, page_size: int = 20) -> dict:
    """
    查询活动列表（按时间范围）

    Args:
        start_date: 开始日期
        end_date: 结束日期
        activity_type: 活动类型筛选
        tag_id: 标签ID筛选
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": list, "total": int}
    """
    activity_type = activity_type if activity_type else None
    items = await activity_dal.query_by_time_range(
        start_date=start_date,
        end_date=end_date,
        activity_type=activity_type,
        tag_id=tag_id,
        page=page,
        page_size=page_size
    )
    total = await activity_dal.count_by_time_range(
        start_date=start_date,
        end_date=end_date,
        activity_type=activity_type,
        tag_id=tag_id
    )
    return {"items": items, "total": total}


async def get_all_tags() -> List[dict]:
    """获取所有标签"""
    return await tag_dal.list_all_tags()


async def search_activities(keyword: str = "",
                            activity_type: str = "",
                            status: str = "",
                            tag_id: int = None,
                            start_date: str = "",
                            end_date: str = "",
                            page: int = 1, page_size: int = 20) -> dict:
    """
    多维度搜索活动

    封装 DAL 搜索逻辑，返回分页结果。status 为空时默认排除已取消活动。
    """
    items = await activity_dal.search_activities(
        keyword=keyword,
        activity_type=activity_type if activity_type else None,
        status=status if status else None,
        tag_id=tag_id,
        start_date=start_date if start_date else None,
        end_date=end_date if end_date else None,
        page=page,
        page_size=page_size
    )
    total = await activity_dal.count_search_activities(
        keyword=keyword,
        activity_type=activity_type if activity_type else None,
        status=status if status else None,
        tag_id=tag_id,
        start_date=start_date if start_date else None,
        end_date=end_date if end_date else None
    )
    return {"items": items, "total": total}


async def get_hot_activities(limit: int = 10) -> List[dict]:
    """
    获取火热报名中活动

    规则：状态为 active 且报名截止日期 >= 今天，按报名截止日期升序排列，
    越早截止的活动越靠前，突出"火热报名中"的紧迫感。
    """
    today = date.today().isoformat()
    rows = await activity_dal.search_activities(
        status="active",
        page=1,
        page_size=limit * 3  # 多取一些，过滤后再限制
    )
    # 只保留有报名截止日期且未截止的活动，并按 registration_end 升序
    hot = [
        r for r in rows
        if r.get("registration_end") and r["registration_end"] >= today
    ]
    hot.sort(key=lambda x: x["registration_end"])
    return hot[:limit]


async def get_recommended_activities(limit: int = 10) -> List[dict]:
    """
    获取推荐活动

    推荐策略：优先返回即将开始（开始日期升序）的 active 活动，简单稳定，
    避免随机导致每次刷新结果不一致，便于前端缓存与展示。
    """
    today = date.today().isoformat()
    rows = await activity_dal.search_activities(
        status="active",
        start_date=today,
        page=1,
        page_size=limit
    )
    return rows[:limit]