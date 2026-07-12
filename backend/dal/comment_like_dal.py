"""
评论点赞数据访问层 - 点赞/取消点赞操作

职责：所有评论点赞相关的数据库操作，全部使用参数化查询
"""

from typing import Optional
from backend.database import execute_query, execute_single, execute_mutate


async def like_comment(comment_id: int, user_uid: str) -> int:
    """点赞评论，返回插入行ID"""
    return await execute_mutate(
        "INSERT OR IGNORE INTO comment_likes (comment_id, user_uid) VALUES (?, ?)",
        (comment_id, user_uid)
    )


async def unlike_comment(comment_id: int, user_uid: str) -> bool:
    """取消点赞"""
    rowid = await execute_mutate(
        "DELETE FROM comment_likes WHERE comment_id = ? AND user_uid = ?",
        (comment_id, user_uid)
    )
    return rowid > 0


async def has_liked(comment_id: int, user_uid: str) -> bool:
    """查询用户是否已点赞某评论"""
    row = await execute_single(
        "SELECT id FROM comment_likes WHERE comment_id = ? AND user_uid = ?",
        (comment_id, user_uid)
    )
    return row is not None


async def get_like_count(comment_id: int) -> int:
    """获取评论点赞数"""
    row = await execute_single(
        "SELECT COUNT(*) as cnt FROM comment_likes WHERE comment_id = ?",
        (comment_id,)
    )
    return row["cnt"] if row else 0


async def get_user_likes(user_uid: str, comment_ids: list) -> list:
    """批量查询用户对多个评论的点赞状态"""
    if not comment_ids:
        return []
    placeholders = ",".join("?" for _ in comment_ids)
    rows = await execute_query(
        f"SELECT comment_id FROM comment_likes WHERE user_uid = ? AND comment_id IN ({placeholders})",
        (user_uid, *comment_ids)
    )
    return [row["comment_id"] for row in rows]