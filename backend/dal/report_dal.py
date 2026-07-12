"""
举报记录数据访问层 - 举报CRUD操作

职责：所有举报记录相关的数据库操作，全部使用参数化查询

设计说明：
- 保留 target_type / target_id 以支持评论/用户/活动等多种举报对象。
- 新增 target_uid（被举报人 UID）与 activity_id（关联活动 ID），
  便于管理员审核时直接定位被处罚用户。
- review_note 与 handler_note 并存，review_note 为新业务首选字段。
"""

from typing import List, Optional
from backend.database import execute_query, execute_single, execute_mutate


async def create_report(reporter_uid: str, target_type: str, target_id: int,
                        reason: str, evidence: str = "",
                        target_uid: str = "", activity_id: int = 0) -> int:
    """
    创建举报记录，返回记录ID

    Args:
        reporter_uid: 举报人 UID
        target_type: 被举报对象类型（comment/user/activity）
        target_id: 被举报对象 ID
        reason: 举报原因
        evidence: 举报证据/补充说明
        target_uid: 被举报人 UID（可选，用于处罚定位）
        activity_id: 关联活动 ID（可选）

    Returns:
        新增举报记录的 ID
    """
    return await execute_mutate(
        """INSERT INTO reports (
            reporter_uid, target_type, target_id, target_uid, activity_id,
            reason, evidence, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (reporter_uid, target_type, target_id, target_uid, activity_id,
         reason, evidence, "pending")
    )


async def find_by_id(report_id: int) -> Optional[dict]:
    """按ID查询举报记录"""
    row = await execute_single(
        """SELECT r.*, ru.username as reporter_name, hu.username as handler_name
           FROM reports r
           LEFT JOIN users ru ON r.reporter_uid = ru.uid
           LEFT JOIN users hu ON r.handler_uid = hu.uid
           WHERE r.id = ?""",
        (report_id,)
    )
    return dict(row) if row else None


async def query_by_status(status: str = "pending", page: int = 1, page_size: int = 20) -> List[dict]:
    """按状态查询举报列表"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT r.*, ru.username as reporter_name
           FROM reports r
           LEFT JOIN users ru ON r.reporter_uid = ru.uid
           WHERE r.status = ?
           ORDER BY r.created_at DESC LIMIT ? OFFSET ?""",
        (status, page_size, offset)
    )
    return [dict(r) for r in rows]


async def query_all_reports(page: int = 1, page_size: int = 20) -> List[dict]:
    """查询所有举报记录"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT r.*, ru.username as reporter_name, hu.username as handler_name
           FROM reports r
           LEFT JOIN users ru ON r.reporter_uid = ru.uid
           LEFT JOIN users hu ON r.handler_uid = hu.uid
           ORDER BY r.created_at DESC LIMIT ? OFFSET ?""",
        (page_size, offset)
    )
    return [dict(r) for r in rows]


async def handle_report(report_id: int, handler_uid: str, status: str,
                        review_note: str = "") -> bool:
    """
    处理举报（更新状态、处理人和审核意见）

    Args:
        report_id: 举报 ID
        handler_uid: 处理人 UID
        status: 处理状态
        review_note: 审核意见（同时写入 handler_note 保持兼容）

    Returns:
        是否更新成功
    """
    rowid = await execute_mutate(
        """UPDATE reports
           SET status = ?, handler_uid = ?, review_note = ?, handler_note = ?,
               updated_at = datetime('now', 'localtime')
           WHERE id = ?""",
        (status, handler_uid, review_note, review_note, report_id)
    )
    return rowid > 0


async def review_report(report_id: int, handler_uid: str, status: str,
                        review_note: str = "") -> bool:
    """
    审核举报（handle_report 的语义化别名）

    Args:
        report_id: 举报 ID
        handler_uid: 处理人 UID
        status: 处理状态
        review_note: 审核意见

    Returns:
        是否更新成功
    """
    return await handle_report(report_id, handler_uid, status, review_note)


async def count_by_status(status: str = None) -> int:
    """统计举报数量"""
    if status:
        row = await execute_single(
            "SELECT COUNT(*) as cnt FROM reports WHERE status = ?",
            (status,)
        )
    else:
        row = await execute_single("SELECT COUNT(*) as cnt FROM reports")
    return row["cnt"] if row else 0


async def check_duplicate(reporter_uid: str, target_type: str, target_id: int) -> bool:
    """检查是否已举报过同一目标"""
    row = await execute_single(
        "SELECT id FROM reports WHERE reporter_uid = ? AND target_type = ? AND target_id = ? AND status = 'pending'",
        (reporter_uid, target_type, target_id)
    )
    return row is not None
