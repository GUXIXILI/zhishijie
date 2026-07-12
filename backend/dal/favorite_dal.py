"""
自选（收藏）数据访问层 - 收藏的添加/删除/查询

职责：所有收藏相关的数据库操作，全部使用参数化查询
"""

from typing import List, Optional
from backend.database import execute_query, execute_single, execute_mutate


async def add_favorite(user_uid: str, activity_id: int) -> int:
    """添加收藏，返回插入行ID"""
    return await execute_mutate(
        "INSERT OR IGNORE INTO favorites (user_uid, activity_id) VALUES (?, ?)",
        (user_uid, activity_id)
    )


async def remove_favorite(user_uid: str, activity_id: int) -> bool:
    """取消收藏"""
    rowid = await execute_mutate(
        "DELETE FROM favorites WHERE user_uid = ? AND activity_id = ?",
        (user_uid, activity_id)
    )
    return rowid > 0


async def is_favorited(user_uid: str, activity_id: int) -> bool:
    """检查是否已收藏"""
    row = await execute_single(
        "SELECT id FROM favorites WHERE user_uid = ? AND activity_id = ?",
        (user_uid, activity_id)
    )
    return row is not None


async def get_user_favorites(user_uid: str, page: int = 1, page_size: int = 20) -> List[dict]:
    """查询用户所有收藏的活动"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT a.*, f.created_at as favorited_at, u.username as publisher_name
           FROM favorites f
           INNER JOIN activities a ON f.activity_id = a.id
           LEFT JOIN users u ON a.publisher_id = u.uid
           WHERE f.user_uid = ? AND a.status = 'active'
           ORDER BY f.created_at DESC LIMIT ? OFFSET ?""",
        (user_uid, page_size, offset)
    )
    return [dict(r) for r in rows]


async def get_user_favorites_by_tag(user_uid: str, tag_id: int,
                                    page: int = 1, page_size: int = 20) -> List[dict]:
    """按标签筛选用户的收藏活动"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT a.*, f.created_at as favorited_at, u.username as publisher_name
           FROM favorites f
           INNER JOIN activities a ON f.activity_id = a.id
           INNER JOIN activity_tags atg ON a.id = atg.activity_id
           LEFT JOIN users u ON a.publisher_id = u.uid
           WHERE f.user_uid = ? AND atg.tag_id = ? AND a.status = 'active'
           ORDER BY f.created_at DESC LIMIT ? OFFSET ?""",
        (user_uid, tag_id, page_size, offset)
    )
    return [dict(r) for r in rows]


async def count_user_favorites(user_uid: str) -> int:
    """统计用户收藏数量"""
    row = await execute_single(
        "SELECT COUNT(*) as cnt FROM favorites WHERE user_uid = ?",
        (user_uid,)
    )
    return row["cnt"] if row else 0