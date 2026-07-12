"""
举办方资格验证数据访问层 - 申请记录 CRUD

职责：
- 创建、查询、更新举办方资格验证申请
- 所有查询使用参数化查询，防止 SQL 注入
"""

from typing import Optional, List

from backend.database import execute_query, execute_single, execute_mutate


async def create(
    user_uid: str,
    organizer_name: str,
    contact_name: str = "",
    contact_info: str = "",
    qualification: str = "",
    id_card: str = ""
) -> int:
    """
    创建新的举办方资格验证申请

    Args:
        user_uid: 用户 UID
        organizer_name: 组织/机构名称
        contact_name: 联系人姓名
        contact_info: 联系方式
        qualification: 资质证明
        id_card: 身份证明

    Returns:
        新申请记录的 ID
    """
    return await execute_mutate(
        """INSERT INTO organizer_verifications (
            user_uid, organizer_name, contact_name, contact_info,
            qualification, id_card
        ) VALUES (?, ?, ?, ?, ?, ?)""",
        (user_uid, organizer_name, contact_name, contact_info, qualification, id_card)
    )


async def find_by_user(user_uid: str) -> Optional[dict]:
    """
    根据用户 UID 查询申请记录

    Args:
        user_uid: 用户 UID

    Returns:
        申请记录字典，不存在则返回 None
    """
    row = await execute_single(
        "SELECT * FROM organizer_verifications WHERE user_uid = ?",
        (user_uid,)
    )
    return dict(row) if row else None


async def find_by_id(vid: int) -> Optional[dict]:
    """
    根据申请 ID 查询申请记录

    Args:
        vid: 申请记录 ID

    Returns:
        申请记录字典，不存在则返回 None
    """
    row = await execute_single(
        "SELECT * FROM organizer_verifications WHERE id = ?",
        (vid,)
    )
    return dict(row) if row else None


async def list_by_status(status: str, page: int = 1, page_size: int = 20) -> List[dict]:
    """
    按状态分页查询申请列表

    Args:
        status: 申请状态（pending/approved/rejected）
        page: 页码
        page_size: 每页数量

    Returns:
        申请记录字典列表
    """
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT * FROM organizer_verifications
           WHERE status = ?
           ORDER BY created_at DESC
           LIMIT ? OFFSET ?""",
        (status, page_size, offset)
    )
    return [dict(r) for r in rows]


async def update_status(
    vid: int,
    status: str,
    review_note: str,
    handler_uid: str
) -> bool:
    """
    更新申请状态（审核操作）

    Args:
        vid: 申请记录 ID
        status: 新状态（approved/rejected）
        review_note: 审核意见
        handler_uid: 处理人 UID

    Returns:
        是否更新成功
    """
    rowid = await execute_mutate(
        """UPDATE organizer_verifications
           SET status = ?, review_note = ?, handler_uid = ?,
               updated_at = datetime('now', 'localtime')
           WHERE id = ?""",
        (status, review_note, handler_uid, vid)
    )
    return rowid > 0


async def count_by_status(status: str) -> int:
    """
    统计指定状态的申请数量

    Args:
        status: 申请状态

    Returns:
        申请数量
    """
    row = await execute_single(
        "SELECT COUNT(*) as cnt FROM organizer_verifications WHERE status = ?",
        (status,)
    )
    return row["cnt"] if row else 0


async def update_application(
    vid: int,
    organizer_name: str,
    contact_name: str,
    contact_info: str,
    qualification: str,
    id_card: str
) -> bool:
    """
    更新申请内容（用于重新提交）

    Args:
        vid: 申请记录 ID
        organizer_name: 组织/机构名称
        contact_name: 联系人姓名
        contact_info: 联系方式
        qualification: 资质证明
        id_card: 身份证明

    Returns:
        是否更新成功
    """
    rowid = await execute_mutate(
        """UPDATE organizer_verifications
           SET organizer_name = ?, contact_name = ?, contact_info = ?,
               qualification = ?, id_card = ?, status = 'pending',
               review_note = '', handler_uid = '',
               updated_at = datetime('now', 'localtime')
           WHERE id = ?""",
        (organizer_name, contact_name, contact_info, qualification, id_card, vid)
    )
    return rowid > 0
