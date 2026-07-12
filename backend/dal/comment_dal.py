"""
评论数据访问层 - 评论CRUD操作

职责：所有评论相关的数据库操作，全部使用参数化查询
"""

from typing import List, Optional
from backend.database import execute_query, execute_single, execute_mutate


async def create_comment(activity_id: int, user_uid: str, content: str, parent_id: int = 0) -> int:
    """创建评论，返回评论ID"""
    return await execute_mutate(
        "INSERT INTO comments (activity_id, user_uid, content, parent_id) VALUES (?, ?, ?, ?)",
        (activity_id, user_uid, content, parent_id)
    )


async def find_by_id(comment_id: int) -> Optional[dict]:
    """按ID查询评论"""
    row = await execute_single(
        """SELECT c.*, u.username, u.avatar, u.school, u.reputation_score
           FROM comments c
           LEFT JOIN users u ON c.user_uid = u.uid
           WHERE c.id = ?""",
        (comment_id,)
    )
    return dict(row) if row else None


async def delete_comment(comment_id: int, user_uid: str) -> bool:
    """删除评论（软删除，只能删除自己的）"""
    rowid = await execute_mutate(
        "UPDATE comments SET is_deleted = 1 WHERE id = ? AND user_uid = ?",
        (comment_id, user_uid)
    )
    return rowid > 0


async def admin_delete_comment(comment_id: int) -> bool:
    """管理员删除评论（软删除）"""
    rowid = await execute_mutate(
        "UPDATE comments SET is_deleted = 1 WHERE id = ?",
        (comment_id,)
    )
    return rowid > 0


async def query_by_activity(activity_id: int, sort: str = "latest",
                            page: int = 1, page_size: int = 20) -> List[dict]:
    """
    按活动查询评论

    Args:
        activity_id: 活动ID
        sort: 排序方式 - "latest"（最新）或 "hot"（最热，按点赞数）
        page: 页码
        page_size: 每页数量
    """
    offset = (page - 1) * page_size
    order_clause = "c.created_at DESC" if sort == "latest" else "c.likes DESC, c.created_at DESC"

    rows = await execute_query(
        f"""SELECT c.*, u.username, u.avatar, u.school, u.reputation_score
            FROM comments c
            LEFT JOIN users u ON c.user_uid = u.uid
            WHERE c.activity_id = ? AND c.is_deleted = 0
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?""",
        (activity_id, page_size, offset)
    )
    return [dict(r) for r in rows]


async def count_by_activity(activity_id: int) -> int:
    """统计活动评论数"""
    row = await execute_single(
        "SELECT COUNT(*) as cnt FROM comments WHERE activity_id = ? AND is_deleted = 0",
        (activity_id,)
    )
    return row["cnt"] if row else 0


async def search_comments(keyword: str, page: int = 1, page_size: int = 20) -> List[dict]:
    """搜索评论内容"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT c.*, u.username, u.avatar
           FROM comments c
           LEFT JOIN users u ON c.user_uid = u.uid
           WHERE c.content LIKE ? AND c.is_deleted = 0
           ORDER BY c.created_at DESC LIMIT ? OFFSET ?""",
        (f"%{keyword}%", page_size, offset)
    )
    return [dict(r) for r in rows]


async def increment_likes(comment_id: int) -> bool:
    """增加评论点赞数"""
    rowid = await execute_mutate(
        "UPDATE comments SET likes = likes + 1 WHERE id = ?",
        (comment_id,)
    )
    return rowid > 0


async def decrement_likes(comment_id: int) -> bool:
    """减少评论点赞数"""
    rowid = await execute_mutate(
        "UPDATE comments SET likes = MAX(0, likes - 1) WHERE id = ?",
        (comment_id,)
    )
    return rowid > 0


async def increment_reports(comment_id: int) -> bool:
    """增加评论举报数"""
    rowid = await execute_mutate(
        "UPDATE comments SET reports_count = reports_count + 1 WHERE id = ?",
        (comment_id,)
    )
    return rowid > 0