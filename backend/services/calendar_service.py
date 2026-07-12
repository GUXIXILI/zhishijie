"""
日历服务 - 默认日历与自选日历查询

职责：
- 默认日历查询（按时间范围或年月）
- 自选日历查询（用户收藏的活动）
- 按标签筛选
- 全年横向时间轴日历查询
"""

import calendar
from typing import Optional, List
from backend.dal import activity_dal, favorite_dal
from backend.database import execute_query


def _resolve_date_range(year: Optional[int] = None, month: Optional[int] = None,
                        start_date: str = "", end_date: str = "") -> tuple:
    """
    将前端传入的 year/month 转换为 start_date/end_date

    如果已经传了 start_date/end_date，则优先使用；
    否则根据 year/month 计算当月第一天和最后一天
    """
    if start_date and end_date:
        return start_date, end_date

    if year is not None and month is not None:
        # 构造当月第一天
        start = f"{year}-{month:02d}-01"
        # 构造当月最后一天
        last_day = calendar.monthrange(year, month)[1]
        end = f"{year}-{month:02d}-{last_day:02d}"
        return start, end

    return start_date, end_date


async def get_default_calendar(start_date: str = "", end_date: str = "",
                               year: Optional[int] = None, month: Optional[int] = None,
                               tag_id: int = None, page: int = 1, page_size: int = 50) -> dict:
    """
    获取默认日历（所有公开活动）

    Args:
        start_date: 开始日期（后端字段，优先级高）
        end_date: 结束日期（后端字段，优先级高）
        year: 年份（前端字段）
        month: 月份（前端字段）
        tag_id: 标签ID筛选
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": list, "total": int}
    """
    start, end = _resolve_date_range(year, month, start_date, end_date)

    # 默认日历需同时展示 manual 与 ai_search 来源的活动，包括 AI 生成的草稿
    items = await activity_dal.query_default_calendar(
        start_date=start,
        end_date=end,
        tag_id=tag_id,
        page=page,
        page_size=page_size
    )
    total = await activity_dal.count_default_calendar(
        start_date=start,
        end_date=end,
        tag_id=tag_id
    )
    return {"activities": items, "total": total}


async def get_favorite_calendar(user_uid: str, start_date: str = "", end_date: str = "",
                                year: Optional[int] = None, month: Optional[int] = None,
                                tag_id: int = None, page: int = 1, page_size: int = 50) -> dict:
    """
    获取用户自选日历（收藏的活动）

    Args:
        user_uid: 用户UID
        start_date: 开始日期（后端字段，优先级高）
        end_date: 结束日期（后端字段，优先级高）
        year: 年份（前端字段）
        month: 月份（前端字段）
        tag_id: 标签ID筛选
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": list, "total": int}
    """
    start, end = _resolve_date_range(year, month, start_date, end_date)

    # 先获取用户自选活动列表，再按时间范围过滤
    items = await favorite_dal.get_user_favorites(
        user_uid=user_uid,
        page=1,
        page_size=10000  # 先取大量，再内存过滤（数据量不大时足够）
    )

    # 按时间范围过滤
    if start:
        items = [a for a in items if a.get("end_date", "") >= start]
    if end:
        items = [a for a in items if a.get("start_date", "") <= end]

    total = len(items)

    # 分页
    offset = (page - 1) * page_size
    items = items[offset:offset + page_size]

    return {"activities": items, "total": total}


async def _attach_tags_to_activities(activities: List[dict]) -> List[dict]:
    """为活动列表批量附加 tags 字段（列表形式），避免 N+1 查询。"""
    if not activities:
        return activities

    activity_ids = [a["id"] for a in activities]
    placeholders = ", ".join("?" for _ in activity_ids)
    rows = await execute_query(
        f"""SELECT atg.activity_id, t.name
            FROM activity_tags atg
            INNER JOIN tags t ON atg.tag_id = t.id
            WHERE atg.activity_id IN ({placeholders})""",
        tuple(activity_ids)
    )

    tags_map = {}
    for row in rows:
        tags_map.setdefault(row["activity_id"], []).append(row["name"])

    for activity in activities:
        activity["tags"] = tags_map.get(activity["id"], [])

    return activities


def _activity_overlaps_year(activity: dict, year_start: str, year_end: str) -> bool:
    """判断单个活动是否与指定年份存在日期重叠。"""
    start = activity.get("start_date", "")
    end = activity.get("end_date", "")
    if not start or not end:
        return False
    return (
        (year_start <= start <= year_end)
        or (year_start <= end <= year_end)
        or (start <= year_end and end >= year_start)
    )


async def get_year_calendar(year: int, user_uid: Optional[str] = None) -> dict:
    """
    获取全年横向时间轴日历数据。

    Args:
        year: 年份（当前版本仅支持 2026）
        user_uid: 为 None 时查询默认日历（所有公开活动）；
                  否则查询该用户自选日历（通过 favorites 表关联）。

    Returns:
        {"activities": list, "total": int}
        每条活动包含 id、title、short_title、start_date、end_date、
        registration_start、registration_end、status、tags、activity_type、
        thumbnail_url、official_url 等完整字段。
    """
    year_start = f"{year}-01-01"
    year_end = f"{year}-12-31"

    if user_uid is None:
        # 默认日历：查询所有未取消且与当年有重叠的公开活动
        activities = await activity_dal.get_activities_by_year(year=year)
    else:
        # 自选日历：先查询用户全部收藏，再按年份重叠规则过滤
        favorites = await favorite_dal.get_user_favorites(
            user_uid=user_uid, page=1, page_size=10000
        )
        activities = [
            fav for fav in favorites
            if _activity_overlaps_year(fav, year_start, year_end)
        ]
        activities.sort(key=lambda x: x.get("start_date", ""))

    # 统一把 tags 处理为列表形式（默认日历返回的是逗号分隔字符串）
    for activity in activities:
        raw_tags = activity.get("tags")
        if isinstance(raw_tags, str) and raw_tags:
            activity["tags"] = [t.strip() for t in raw_tags.split(",") if t.strip()]
        elif raw_tags is None:
            activity["tags"] = []
        # 前端时间轴使用 category 字段，使用 activity_type 作为别名
        activity["category"] = activity.get("activity_type", "")

    # 为自选日历补充 tags 字段（默认日历已在 DAL 中聚合）
    if user_uid is not None:
        activities = await _attach_tags_to_activities(activities)

    return {"activities": activities, "total": len(activities)}
