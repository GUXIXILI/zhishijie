"""
消息数据访问层 - 消息插入/查询/标记已读

职责：所有消息相关的数据库操作，全部使用参数化查询
"""

from typing import List
from backend.database import execute_query, execute_single, execute_mutate


async def insert_message(channel_type: str, channel_id: str, sender_uid: str, content: str) -> dict:
    """
    插入消息，返回完整消息记录（含 created_at、发送者名称/头像）

    通过 last_insert_rowid() 回查，确保广播时 created_at 为数据库真实值，
    避免前端收到空时间戳。
    """
    rowid = await execute_mutate(
        "INSERT INTO messages (channel_type, channel_id, sender_uid, content) VALUES (?, ?, ?, ?)",
        (channel_type, channel_id, sender_uid, content)
    )
    row = await execute_single(
        """SELECT m.*, u.username as sender_name, u.avatar as sender_avatar
           FROM messages m
           LEFT JOIN users u ON m.sender_uid = u.uid
           WHERE m.id = ?""",
        (rowid,)
    )
    return dict(row) if row else None


async def get_channel_history(channel_type: str, channel_id: str,
                              limit: int = 50, before_id: int = None) -> List[dict]:
    """
    查询频道历史消息

    Args:
        channel_type: 频道类型（world/team/private）
        channel_id: 频道ID
        limit: 返回数量
        before_id: 在此消息ID之前的消息（用于翻页）
    """
    if before_id:
        rows = await execute_query(
            """SELECT m.*, u.username as sender_name, u.avatar as sender_avatar
               FROM messages m
               LEFT JOIN users u ON m.sender_uid = u.uid
               WHERE m.channel_type = ? AND m.channel_id = ? AND m.id < ?
               ORDER BY m.id DESC LIMIT ?""",
            (channel_type, channel_id, before_id, limit)
        )
    else:
        rows = await execute_query(
            """SELECT m.*, u.username as sender_name, u.avatar as sender_avatar
               FROM messages m
               LEFT JOIN users u ON m.sender_uid = u.uid
               WHERE m.channel_type = ? AND m.channel_id = ?
               ORDER BY m.id DESC LIMIT ?""",
            (channel_type, channel_id, limit)
        )
    return [dict(r) for r in rows]


async def mark_as_read(message_ids: List[int]) -> bool:
    """批量标记消息为已读"""
    if not message_ids:
        return False
    placeholders = ",".join("?" for _ in message_ids)
    rowid = await execute_mutate(
        f"UPDATE messages SET is_read = 1 WHERE id IN ({placeholders})",
        tuple(message_ids)
    )
    return rowid > 0


async def get_unread_count(channel_type: str, channel_id: str, user_uid: str) -> int:
    """获取未读消息数"""
    row = await execute_single(
        "SELECT COUNT(*) as cnt FROM messages WHERE channel_type = ? AND channel_id = ? AND sender_uid != ? AND is_read = 0",
        (channel_type, channel_id, user_uid)
    )
    return row["cnt"] if row else 0


async def get_last_message(channel_type: str, channel_id: str) -> dict:
    """获取频道最后一条消息"""
    row = await execute_single(
        """SELECT m.*, u.username as sender_name
           FROM messages m
           LEFT JOIN users u ON m.sender_uid = u.uid
           WHERE m.channel_type = ? AND m.channel_id = ?
           ORDER BY m.id DESC LIMIT 1""",
        (channel_type, channel_id)
    )
    return dict(row) if row else None