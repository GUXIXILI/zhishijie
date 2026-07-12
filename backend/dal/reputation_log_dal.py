"""
信誉分变动日志数据访问层 - 信誉分增删改查

职责：所有信誉分变动记录相关的数据库操作，全部使用参数化查询。

设计说明：
- 新增 reputaion_log_dal 模块，与原有 reputation_dal 保持接口兼容，
  便于业务层平滑迁移。
- related_report_id 用于关联举报记录，实现处罚来源可追溯。
"""

from typing import List, Optional
from backend.database import execute_query, execute_single, execute_mutate


async def add_log(user_uid: str, change_amount: int, reason: str,
                  operator_uid: str, related_report_id: Optional[int] = None) -> int:
    """
    添加信誉分变动记录，返回日志 ID

    Args:
        user_uid: 被操作用户 UID
        change_amount: 变动值（正数为加分，负数为扣分）
        reason: 变动原因
        operator_uid: 操作人 UID
        related_report_id: 关联举报记录 ID（可选）

    Returns:
        新增日志的 ID
    """
    report_id = related_report_id if related_report_id is not None else 0
    return await execute_mutate(
        """INSERT INTO reputation_logs
           (user_uid, change_amount, reason, operator_uid, related_report_id)
           VALUES (?, ?, ?, ?, ?)""",
        (user_uid, change_amount, reason, operator_uid, report_id)
    )


async def get_logs_by_user(user_uid: str, limit: int = 20) -> List[dict]:
    """
    查询用户的最近信誉分变动日志

    Args:
        user_uid: 用户 UID
        limit: 返回条数上限

    Returns:
        信誉分变动记录列表
    """
    rows = await execute_query(
        """SELECT rl.*, ou.username as operator_name
           FROM reputation_logs rl
           LEFT JOIN users ou ON rl.operator_uid = ou.uid
           WHERE rl.user_uid = ?
           ORDER BY rl.created_at DESC LIMIT ?""",
        (user_uid, limit)
    )
    return [dict(r) for r in rows]


async def get_user_logs(user_uid: str, page: int = 1, page_size: int = 20) -> List[dict]:
    """
    分页查询用户的信誉分变动历史（管理后台用）

    Args:
        user_uid: 用户 UID
        page: 页码
        page_size: 每页数量

    Returns:
        信誉分变动记录列表
    """
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT rl.*, ou.username as operator_name
           FROM reputation_logs rl
           LEFT JOIN users ou ON rl.operator_uid = ou.uid
           WHERE rl.user_uid = ?
           ORDER BY rl.created_at DESC LIMIT ? OFFSET ?""",
        (user_uid, page_size, offset)
    )
    return [dict(r) for r in rows]


async def get_all_logs(page: int = 1, page_size: int = 20) -> List[dict]:
    """
    查询所有信誉分变动记录（管理员用）

    Args:
        page: 页码
        page_size: 每页数量

    Returns:
        信誉分变动记录列表
    """
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT rl.*, u.username as user_name, ou.username as operator_name
           FROM reputation_logs rl
           LEFT JOIN users u ON rl.user_uid = u.uid
           LEFT JOIN users ou ON rl.operator_uid = ou.uid
           ORDER BY rl.created_at DESC LIMIT ? OFFSET ?""",
        (page_size, offset)
    )
    return [dict(r) for r in rows]


async def count_logs(user_uid: Optional[str] = None) -> int:
    """
    统计信誉分变动记录数

    Args:
        user_uid: 用户 UID，为空时统计全部

    Returns:
        记录总数
    """
    if user_uid:
        row = await execute_single(
            "SELECT COUNT(*) as cnt FROM reputation_logs WHERE user_uid = ?",
            (user_uid,)
        )
    else:
        row = await execute_single("SELECT COUNT(*) as cnt FROM reputation_logs")
    return row["cnt"] if row else 0


async def count_user_logs(user_uid: str) -> int:
    """
    统计指定用户的信誉分变动记录数（管理后台分页用）

    Args:
        user_uid: 用户 UID

    Returns:
        记录总数
    """
    return await count_logs(user_uid=user_uid)
