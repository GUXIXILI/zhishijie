"""
队伍成员数据访问层 - 成员加入/退出/角色管理

职责：所有队伍成员相关的数据库操作，全部使用参数化查询
"""

from typing import Optional
from backend.database import execute_single, execute_mutate
from backend.dal.team_dal import get_member_count


async def add_member(team_id: int, user_uid: str, role: str = "member") -> int:
    """添加成员到队伍，返回插入行ID"""
    return await execute_mutate(
        "INSERT OR IGNORE INTO team_members (team_id, user_uid, role) VALUES (?, ?, ?)",
        (team_id, user_uid, role)
    )


async def remove_member(team_id: int, user_uid: str) -> bool:
    """从队伍移除成员"""
    rowid = await execute_mutate(
        "DELETE FROM team_members WHERE team_id = ? AND user_uid = ?",
        (team_id, user_uid)
    )
    return rowid > 0


async def is_member(team_id: int, user_uid: str) -> bool:
    """检查用户是否为队伍成员"""
    row = await execute_single(
        "SELECT id FROM team_members WHERE team_id = ? AND user_uid = ?",
        (team_id, user_uid)
    )
    return row is not None


async def get_member_role(team_id: int, user_uid: str) -> Optional[str]:
    """获取用户在队伍中的角色"""
    row = await execute_single(
        "SELECT role FROM team_members WHERE team_id = ? AND user_uid = ?",
        (team_id, user_uid)
    )
    return row["role"] if row else None


async def update_member_role(team_id: int, user_uid: str, role: str) -> bool:
    """更新成员角色"""
    rowid = await execute_mutate(
        "UPDATE team_members SET role = ? WHERE team_id = ? AND user_uid = ?",
        (role, team_id, user_uid)
    )
    return rowid > 0


async def clear_team_members(team_id: int):
    """清空队伍所有成员"""
    await execute_mutate("DELETE FROM team_members WHERE team_id = ?", (team_id,))