"""
队伍数据访问层 - 队伍CRUD操作

职责：所有队伍相关的数据库操作，全部使用参数化查询
"""

from typing import List, Optional
from backend.database import execute_query, execute_single, execute_mutate


async def create_team(activity_id: int, name: str, leader_uid: str,
                      max_members: int = 5, required_tags: str = "") -> int:
    """创建队伍，返回队伍ID

    Args:
        activity_id: 活动ID
        name: 队伍名称
        leader_uid: 队长UID
        max_members: 最大成员数
        required_tags: 队伍所需技能标签（逗号分隔）
    """
    return await execute_mutate(
        "INSERT INTO teams (activity_id, name, leader_uid, max_members, required_tags) VALUES (?, ?, ?, ?, ?)",
        (activity_id, name, leader_uid, max_members, required_tags)
    )


async def find_by_id(team_id: int) -> Optional[dict]:
    """按ID查询队伍详情"""
    row = await execute_single(
        """SELECT t.*, u.username as leader_name, u.school as leader_school
           FROM teams t
           LEFT JOIN users u ON t.leader_uid = u.uid
           WHERE t.id = ?""",
        (team_id,)
    )
    return dict(row) if row else None


async def update_team(team_id: int, **kwargs) -> bool:
    """更新队伍信息"""
    if not kwargs:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
    values = list(kwargs.values()) + [team_id]
    rowid = await execute_mutate(
        f"UPDATE teams SET {set_clause} WHERE id = ?",
        tuple(values)
    )
    return rowid > 0


async def delete_team(team_id: int) -> bool:
    """删除队伍（软删除，改为disbanded）"""
    rowid = await execute_mutate(
        "UPDATE teams SET status = 'disbanded' WHERE id = ?",
        (team_id,)
    )
    return rowid > 0


async def query_by_activity(activity_id: int, page: int = 1, page_size: int = 20) -> List[dict]:
    """按活动查询队伍列表"""
    offset = (page - 1) * page_size
    rows = await execute_query(
        """SELECT t.*, u.username as leader_name, u.school as leader_school,
           (SELECT COUNT(*) FROM team_members WHERE team_id = t.id) as member_count
           FROM teams t
           LEFT JOIN users u ON t.leader_uid = u.uid
           WHERE t.activity_id = ? AND t.status = 'active'
           ORDER BY t.created_at DESC LIMIT ? OFFSET ?""",
        (activity_id, page_size, offset)
    )
    return [dict(r) for r in rows]


async def query_by_user(user_uid: str) -> List[dict]:
    """查询用户所在的所有队伍"""
    rows = await execute_query(
        """SELECT t.*, u.username as leader_name
           FROM teams t
           INNER JOIN team_members tm ON t.id = tm.team_id
           LEFT JOIN users u ON t.leader_uid = u.uid
           WHERE tm.user_uid = ? AND t.status = 'active'""",
        (user_uid,)
    )
    return [dict(r) for r in rows]


async def get_team_members(team_id: int) -> List[dict]:
    """获取队伍成员列表"""
    rows = await execute_query(
        """SELECT tm.*, u.username, u.school, u.school_level, u.reputation_score, u.avatar
           FROM team_members tm
           LEFT JOIN users u ON tm.user_uid = u.uid
           WHERE tm.team_id = ?
           ORDER BY tm.created_at ASC""",
        (team_id,)
    )
    return [dict(r) for r in rows]


async def get_member_count(team_id: int) -> int:
    """获取队伍成员数"""
    row = await execute_single(
        "SELECT COUNT(*) as cnt FROM team_members WHERE team_id = ?",
        (team_id,)
    )
    return row["cnt"] if row else 0