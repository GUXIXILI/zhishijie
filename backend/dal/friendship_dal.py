"""
好友关系数据访问层 - 好友请求CRUD

职责：所有好友关系相关的数据库操作，全部使用参数化查询
"""

from typing import List, Optional
from backend.database import execute_query, execute_single, execute_mutate


async def send_request(user_uid: str, friend_uid: str) -> int:
    """发送好友请求，返回插入行ID"""
    return await execute_mutate(
        "INSERT OR IGNORE INTO friendships (user_uid, friend_uid, status) VALUES (?, ?, 'pending')",
        (user_uid, friend_uid)
    )


async def accept_request(user_uid: str, friend_uid: str) -> bool:
    """
    接受好友请求

    注意：请求是 friend_uid 发给 user_uid 的，
    所以在 friendships 表中记录为 (friend_uid, user_uid, 'pending')
    """
    # 更新对方的请求状态
    rowid = await execute_mutate(
        "UPDATE friendships SET status = 'accepted', updated_at = datetime('now', 'localtime') WHERE ((user_uid = ? AND friend_uid = ?) OR (user_uid = ? AND friend_uid = ?)) AND status = 'pending'",
        (friend_uid, user_uid, user_uid, friend_uid)
    )
    # 同时创建反向关系（如果不存在）
    await execute_mutate(
        "INSERT OR IGNORE INTO friendships (user_uid, friend_uid, status) VALUES (?, ?, 'accepted')",
        (user_uid, friend_uid)
    )
    return rowid > 0


async def reject_request(user_uid: str, friend_uid: str) -> bool:
    """拒绝好友请求"""
    rowid = await execute_mutate(
        "UPDATE friendships SET status = 'rejected', updated_at = datetime('now', 'localtime') WHERE ((user_uid = ? AND friend_uid = ?) OR (user_uid = ? AND friend_uid = ?)) AND status = 'pending'",
        (friend_uid, user_uid, user_uid, friend_uid)
    )
    return rowid > 0


async def get_friends_list(user_uid: str) -> List[dict]:
    """获取好友列表"""
    rows = await execute_query(
        """SELECT u.uid, u.username, u.avatar, u.school, u.school_level, u.reputation_score
           FROM friendships f
           INNER JOIN users u ON f.friend_uid = u.uid
           WHERE f.user_uid = ? AND f.status = 'accepted' AND u.is_banned = 0""",
        (user_uid,)
    )
    return [dict(r) for r in rows]


async def get_pending_requests(user_uid: str) -> List[dict]:
    """获取待处理的好友请求（别人发给我的）"""
    rows = await execute_query(
        """SELECT u.uid, u.username, u.avatar, u.school, u.school_level, u.reputation_score, f.created_at as request_time
           FROM friendships f
           INNER JOIN users u ON f.user_uid = u.uid
           WHERE f.friend_uid = ? AND f.status = 'pending'""",
        (user_uid,)
    )
    return [dict(r) for r in rows]


async def get_sent_requests(user_uid: str) -> List[dict]:
    """获取已发送的好友请求"""
    rows = await execute_query(
        """SELECT u.uid, u.username, u.avatar, u.school, f.status, f.created_at
           FROM friendships f
           INNER JOIN users u ON f.friend_uid = u.uid
           WHERE f.user_uid = ? AND f.status != 'accepted'""",
        (user_uid,)
    )
    return [dict(r) for r in rows]


async def get_friendship_status(user_uid: str, friend_uid: str) -> Optional[str]:
    """查询两个用户之间的好友关系状态"""
    row = await execute_single(
        "SELECT status FROM friendships WHERE user_uid = ? AND friend_uid = ?",
        (user_uid, friend_uid)
    )
    return row["status"] if row else None


async def remove_friend(user_uid: str, friend_uid: str) -> bool:
    """删除好友"""
    # 双向删除
    await execute_mutate(
        "DELETE FROM friendships WHERE (user_uid = ? AND friend_uid = ?) OR (user_uid = ? AND friend_uid = ?)",
        (user_uid, friend_uid, friend_uid, user_uid)
    )
    return True