"""
活动数据访问层 - 活动CRUD操作

职责：所有活动相关的数据库操作，全部使用参数化查询
"""

from typing import Optional, List
from backend.database import execute_query, execute_single, execute_mutate


async def create_activity(title: str, description: str, activity_type: str,
                          start_date: str, end_date: str, publisher_id: str, location: str = "",
                          max_participants: int = 0, status: str = "active",
                          short_title: str = "",
                          registration_start: str = "", registration_end: str = "",
                          official_url: str = "", reward_description: str = "",
                          thumbnail_url: str = "", contact: str = "",
                          awards: str = "", winners_count: int = 0,
                          prize_description: str = "", poster_url: str = "",
                          registration_url: str = "", organizer_unit: str = "",
                          target_school_levels: str = "", source: str = "manual") -> int:
    """
    创建活动，返回活动ID

    扩展字段说明（与前端发布页对齐）：
    - short_title: 活动短标题/简称，用于卡片、时间轴等位置展示
    - registration_start / registration_end: 报名开始/结束日期
    - official_url: 官方网址
    - reward_description: 奖励说明
    - thumbnail_url: 缩略图URL
    - contact: 联系人
    - awards: 奖项设置
    - winners_count: 获奖人数
    - prize_description: 奖品描述
    - poster_url: 活动海报 URL
    - registration_url: 报名链接
    - organizer_unit: 主办单位
    - target_school_levels: 适合学校等级（逗号分隔）
    - source: 活动来源（manual / ai_search）
    """
    return await execute_mutate(
        """INSERT INTO activities (
            title, short_title, description, activity_type, start_date, end_date,
            registration_start, registration_end, official_url,
            reward_description, thumbnail_url, contact,
            publisher_id, location, max_participants, status,
            awards, winners_count, prize_description, poster_url,
            registration_url, organizer_unit, target_school_levels, source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (title, short_title, description, activity_type, start_date, end_date,
         registration_start, registration_end, official_url,
         reward_description, thumbnail_url, contact,
         publisher_id, location, max_participants, status,
         awards, winners_count, prize_description, poster_url,
         registration_url, organizer_unit, target_school_levels, source)
    )


async def find_by_id(activity_id: int) -> Optional[dict]:
    """按ID查询活动详情（含发布者信息）"""
    row = await execute_single(
        """SELECT a.*, u.username as publisher_name, u.school as publisher_school
           FROM activities a
           LEFT JOIN users u ON a.publisher_id = u.uid
           WHERE a.id = ?""",
        (activity_id,)
    )
    return dict(row) if row else None


async def update_activity(activity_id: int, **kwargs) -> bool:
    """更新活动信息"""
    if not kwargs:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
    values = list(kwargs.values()) + [activity_id]
    rowid = await execute_mutate(
        f"UPDATE activities SET {set_clause}, updated_at = datetime('now', 'localtime') WHERE id = ?",
        tuple(values)
    )
    return rowid > 0


async def delete_activity(activity_id: int) -> bool:
    """删除活动（软删除，改为cancelled状态）"""
    rowid = await execute_mutate(
        "UPDATE activities SET status = 'cancelled', updated_at = datetime('now', 'localtime') WHERE id = ?",
        (activity_id,)
    )
    return rowid > 0


async def query_by_time_range(start_date: str, end_date: str,
                              activity_type: Optional[str] = None,
                              tag_id: Optional[int] = None,
                              page: int = 1, page_size: int = 20) -> List[dict]:
    """按时间范围查询活动，支持按类型和标签筛选"""
    offset = (page - 1) * page_size
    sql = """SELECT a.*, u.username as publisher_name
             FROM activities a
             LEFT JOIN users u ON a.publisher_id = u.uid"""
    params = []
    conditions = ["a.status = 'active'"]

    if start_date:
        conditions.append("a.end_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("a.start_date <= ?")
        params.append(end_date)
    if activity_type:
        conditions.append("a.activity_type = ?")
        params.append(activity_type)
    if tag_id:
        sql += " INNER JOIN activity_tags atg ON a.id = atg.activity_id"
        conditions.append("atg.tag_id = ?")
        params.append(tag_id)

    sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY a.start_date ASC LIMIT ? OFFSET ?"
    params.extend([page_size, offset])

    rows = await execute_query(sql, tuple(params))
    return [dict(r) for r in rows]


async def count_by_time_range(start_date: str, end_date: str,
                              activity_type: Optional[str] = None,
                              tag_id: Optional[int] = None) -> int:
    """统计时间范围内的活动数量"""
    sql = "SELECT COUNT(*) as cnt FROM activities a"
    params = []
    conditions = ["a.status = 'active'"]

    if start_date:
        conditions.append("a.end_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("a.start_date <= ?")
        params.append(end_date)
    if activity_type:
        conditions.append("a.activity_type = ?")
        params.append(activity_type)
    if tag_id:
        sql += " INNER JOIN activity_tags atg ON a.id = atg.activity_id"
        conditions.append("atg.tag_id = ?")
        params.append(tag_id)

    sql += " WHERE " + " AND ".join(conditions)
    row = await execute_single(sql, tuple(params))
    return row["cnt"] if row else 0


def _build_status_condition(status: Optional[str]) -> tuple:
    """
    构建状态过滤条件

    前端传入 registering/ongoing/ended 为语义状态，需要根据当前日期与报名/活动
    日期区间计算；其他值视为数据库 status 字段（active/draft/cancelled）精确匹配。
    返回 (sql条件, 参数列表)，参数列表已按顺序存放待绑定值。
    """
    if status == "registering":
        return (
            "a.status != 'cancelled' AND a.registration_start != '' "
            "AND a.registration_end != '' AND a.registration_start <= date('now') "
            "AND a.registration_end >= date('now')",
            []
        )
    if status == "ongoing":
        return (
            "a.status != 'cancelled' AND a.start_date != '' "
            "AND a.end_date != '' AND a.start_date <= date('now') "
            "AND a.end_date >= date('now')",
            []
        )
    if status == "ended":
        return (
            "a.status != 'cancelled' AND a.end_date != '' AND a.end_date < date('now')",
            []
        )
    if status:
        return ("a.status = ?", [status])
    return ("a.status != 'cancelled'", [])


async def search_activities(keyword: str = "",
                            activity_type: Optional[str] = None,
                            status: Optional[str] = None,
                            tag_id: Optional[int] = None,
                            start_date: Optional[str] = None,
                            end_date: Optional[str] = None,
                            page: int = 1, page_size: int = 20) -> List[dict]:
    """
    多维度搜索活动，支持关键词、类型、状态、标签、时间范围筛选

    关键词会同时匹配活动标题、短标题、描述以及主办单位，所有查询均使用参数化
    方式，避免 SQL 注入。status 支持语义状态 registering/ongoing/ended。
    """
    offset = (page - 1) * page_size
    sql = """SELECT a.*, u.username as publisher_name
             FROM activities a
             LEFT JOIN users u ON a.publisher_id = u.uid"""
    params = []
    conditions = []

    # 关键词搜索：标题、短标题、描述、主办单位
    if keyword and keyword.strip():
        like_value = f"%{keyword.strip()}%"
        conditions.append("""(
            a.title LIKE ? OR a.short_title LIKE ? OR
            a.description LIKE ? OR a.organizer_unit LIKE ?
        )""")
        params.extend([like_value, like_value, like_value, like_value])

    if activity_type:
        conditions.append("a.activity_type = ?")
        params.append(activity_type)

    # 状态过滤：语义状态按日期区间计算，其他值按数据库字段精确匹配
    status_sql, status_params = _build_status_condition(status)
    conditions.append(status_sql)
    params.extend(status_params)

    if start_date:
        conditions.append("a.end_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("a.start_date <= ?")
        params.append(end_date)

    if tag_id:
        sql += " INNER JOIN activity_tags atg ON a.id = atg.activity_id"
        conditions.append("atg.tag_id = ?")
        params.append(tag_id)

    sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY a.start_date ASC LIMIT ? OFFSET ?"
    params.extend([page_size, offset])

    rows = await execute_query(sql, tuple(params))
    return [dict(r) for r in rows]


async def count_search_activities(keyword: str = "",
                                  activity_type: Optional[str] = None,
                                  status: Optional[str] = None,
                                  tag_id: Optional[int] = None,
                                  start_date: Optional[str] = None,
                                  end_date: Optional[str] = None) -> int:
    """多维度搜索活动的分页计数"""
    sql = "SELECT COUNT(*) as cnt FROM activities a"
    params = []
    conditions = []

    if keyword and keyword.strip():
        like_value = f"%{keyword.strip()}%"
        conditions.append("""(
            a.title LIKE ? OR a.short_title LIKE ? OR
            a.description LIKE ? OR a.organizer_unit LIKE ?
        )""")
        params.extend([like_value, like_value, like_value, like_value])

    if activity_type:
        conditions.append("a.activity_type = ?")
        params.append(activity_type)

    # 状态过滤：语义状态按日期区间计算，其他值按数据库字段精确匹配
    status_sql, status_params = _build_status_condition(status)
    conditions.append(status_sql)
    params.extend(status_params)

    if start_date:
        conditions.append("a.end_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("a.start_date <= ?")
        params.append(end_date)

    if tag_id:
        sql += " INNER JOIN activity_tags atg ON a.id = atg.activity_id"
        conditions.append("atg.tag_id = ?")
        params.append(tag_id)

    sql += " WHERE " + " AND ".join(conditions)
    row = await execute_single(sql, tuple(params))
    return row["cnt"] if row else 0


async def query_default_calendar(start_date: str, end_date: str,
                                 tag_id: Optional[int] = None,
                                 page: int = 1, page_size: int = 50) -> List[dict]:
    """
    默认日历查询：同时返回 manual 与 ai_search 来源的活动

    默认日历需要展示平台内置活动（source='manual'）以及 AI 搜索生成的活动
    （source='ai_search'），因此状态放宽为 active 或 draft。
    """
    offset = (page - 1) * page_size
    sql = """SELECT a.*, u.username as publisher_name
             FROM activities a
             LEFT JOIN users u ON a.publisher_id = u.uid"""
    params = []
    conditions = [
        "a.status IN ('active', 'draft')",
        "a.source IN ('manual', 'ai_search')"
    ]

    if start_date:
        conditions.append("a.end_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("a.start_date <= ?")
        params.append(end_date)
    if tag_id:
        sql += " INNER JOIN activity_tags atg ON a.id = atg.activity_id"
        conditions.append("atg.tag_id = ?")
        params.append(tag_id)

    sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY a.start_date ASC LIMIT ? OFFSET ?"
    params.extend([page_size, offset])

    rows = await execute_query(sql, tuple(params))
    return [dict(r) for r in rows]


async def count_default_calendar(start_date: str, end_date: str,
                                 tag_id: Optional[int] = None) -> int:
    """统计默认日历中的活动数量（包含 manual 与 ai_search 来源）"""
    sql = "SELECT COUNT(*) as cnt FROM activities a"
    params = []
    conditions = [
        "a.status IN ('active', 'draft')",
        "a.source IN ('manual', 'ai_search')"
    ]

    if start_date:
        conditions.append("a.end_date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("a.start_date <= ?")
        params.append(end_date)
    if tag_id:
        sql += " INNER JOIN activity_tags atg ON a.id = atg.activity_id"
        conditions.append("atg.tag_id = ?")
        params.append(tag_id)

    sql += " WHERE " + " AND ".join(conditions)
    row = await execute_single(sql, tuple(params))
    return row["cnt"] if row else 0


async def query_by_publisher(publisher_id: str, page: int = 1, page_size: int = 20) -> List[dict]:
    """按发布者查询活动"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        "SELECT * FROM activities WHERE publisher_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (publisher_id, page_size, offset)
    )
    return [dict(r) for r in rows]


async def list_all_activities(page: int = 1, page_size: int = 20) -> List[dict]:
    """管理员查询所有活动（含已取消）"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT a.*, u.username as publisher_name
           FROM activities a
           LEFT JOIN users u ON a.publisher_id = u.uid
           ORDER BY a.created_at DESC LIMIT ? OFFSET ?""",
        (page_size, offset)
    )
    return [dict(r) for r in rows]


async def count_all_activities() -> int:
    """统计所有活动数量"""
    row = await execute_single("SELECT COUNT(*) as cnt FROM activities")
    return row["cnt"] if row else 0


async def get_activity_tags(activity_id: int) -> List[dict]:
    """获取活动关联的标签"""
    rows = await execute_query(
        "SELECT t.* FROM tags t INNER JOIN activity_tags atg ON t.id = atg.tag_id WHERE atg.activity_id = ?",
        (activity_id,)
    )
    return [dict(r) for r in rows]


async def set_activity_tags(activity_id: int, tag_ids: List[int]):
    """设置活动标签（先删后插）"""
    await execute_mutate("DELETE FROM activity_tags WHERE activity_id = ?", (activity_id,))
    for tag_id in tag_ids:
        await execute_mutate(
            "INSERT OR IGNORE INTO activity_tags (activity_id, tag_id) VALUES (?, ?)",
            (activity_id, tag_id)
        )


async def get_activities_by_year(year: int, status: Optional[str] = None,
                                 tags: Optional[List[str]] = None) -> List[dict]:
    """
    查询某一年内的所有活动（状态为 active，非 cancelled），按 start_date 升序。

    过滤规则：
    - 默认仅返回 status = 'active' 的活动（非 cancelled）
    - 活动的 start_date 在当年内；或
    - 活动的 end_date 在当年内；或
    - 活动跨度覆盖当年（start_date <= 当年最后一天 AND end_date >= 当年第一天）
    - 可选按 status 和 tags 进一步过滤

    返回的活动字典包含标签聚合字段 tags（逗号分隔字符串，可在业务层拆分为列表）。
    """
    year_start = f"{year}-01-01"
    year_end = f"{year}-12-31"

    sql = """SELECT a.*, u.username as publisher_name,
                     GROUP_CONCAT(t.name) as tags
             FROM activities a
             LEFT JOIN users u ON a.publisher_id = u.uid
             LEFT JOIN activity_tags atg ON a.id = atg.activity_id
             LEFT JOIN tags t ON atg.tag_id = t.id"""
    params = []
    conditions = [
        "a.status = ?",
        "a.start_date != ''",
        "a.end_date != ''"
    ]
    # 默认查询 active 活动；调用方也可传入其他 status 值覆盖
    params.append(status if status else "active")

    # 年与活动区间存在重叠的三种情况（参数化查询）
    conditions.append("""(
        (a.start_date >= ? AND a.start_date <= ?)
        OR (a.end_date >= ? AND a.end_date <= ?)
        OR (a.start_date <= ? AND a.end_date >= ?)
    )""")
    params.extend([year_start, year_end, year_start, year_end, year_end, year_start])

    # 如果调用方显式传入 status，则使用传入值（已在上文统一处理为 a.status = ?）

    # tags 过滤：按标签名匹配，仅返回包含任一指定标签的活动
    if tags:
        tag_placeholders = ", ".join("?" for _ in tags)
        conditions.append(f"""a.id IN (
            SELECT atg2.activity_id
            FROM activity_tags atg2
            INNER JOIN tags t2 ON atg2.tag_id = t2.id
            WHERE t2.name IN ({tag_placeholders})
        )""")
        params.extend(tags)

    sql += " WHERE " + " AND ".join(conditions)
    sql += " GROUP BY a.id ORDER BY a.start_date ASC"

    rows = await execute_query(sql, tuple(params))
    return [dict(r) for r in rows]